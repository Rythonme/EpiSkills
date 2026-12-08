#!/usr/bin/env Rscript
# tte_audit.R — 不朽时间偏倚（immortal time bias）确定性审计器
# 对应决策卡 MC-003-immortal-time-bias
#
# 输入 CSV 必需列：
#   id              个体标识
#   time_zero       共同索引日（数值，如天数）
#   treatment_time  治疗开始时间（数值；未治疗者设 NA 或 Inf）
#   outcome_time    结局/删失时间（数值）
#   event           结局指示（0/1）
#
# 输出 JSON：risk_flags（风险标志）+ summary（描述统计）+ verdict（判定）
#
# 用法：
#   Rscript tte_audit.R --input data.csv --output result.json
#   Rscript tte_audit.R --demo            # 运行内置合成示例

suppressPackageStartupMessages(library(jsonlite))

parse_args <- function() {
  args <- commandArgs(trailingOnly = TRUE)
  opts <- list(input = NULL, output = NULL, demo = FALSE)
  if (length(args) == 0) return(opts)
  i <- 1
  while (i <= length(args)) {
    if (args[i] == "--input") { opts$input <- args[i + 1]; i <- i + 2 }
    else if (args[i] == "--output") { opts$output <- args[i + 1]; i <- i + 2 }
    else if (args[i] == "--demo") { opts$demo <- TRUE; i <- i + 1 }
    else i <- i + 1
  }
  opts
}

make_demo <- function() {
  # 合成示例：治疗组治疗时间晚于 time_zero，制造不朽时间
  set.seed(20261204)
  n <- 200
  data.frame(
    id = seq_len(n),
    time_zero = rep(0, n),
    treatment_time = c(rep(NA_real_, 100), sample(5:40, 100, replace = TRUE)),
    outcome_time = c(rexp(100, 0.03), rexp(100, 0.02) + 20),
    event = c(rbinom(100, 1, 0.6), rbinom(100, 1, 0.4))
  )
}

validate <- function(df) {
  needed <- c("id", "time_zero", "treatment_time", "outcome_time", "event")
  miss <- setdiff(needed, names(df))
  if (length(miss) > 0) stop(paste("缺少必需列:", paste(miss, collapse = ", ")))
  if (anyNA(df$time_zero) || anyNA(df$outcome_time) || anyNA(df$event))
    stop("time_zero / outcome_time / event 不得含缺失值")
  invisible(TRUE)
}

audit <- function(df) {
  validate(df)
  flags <- character(0)
  details <- list()

  treated <- !is.na(df$treatment_time) & is.finite(df$treatment_time)
  n_treated <- sum(treated)
  n_control <- sum(!treated)

  # 检测 1：治疗时间是否晚于 time_zero（不朽时间的直接来源）
  late_start <- treated & df$treatment_time > df$time_zero
  n_late <- sum(late_start)
  if (n_late > 0) {
    flags <- c(flags, "IMMORTAL_TIME_LATE_START")
    details$immortal_time_days <- summary(df$treatment_time[late_start] - df$time_zero[late_start])
  }

  # 检测 2：随访起点不一致（治疗组中位起点 vs 对照组中位起点）
  treated_start <- if (n_treated > 0) median(df$time_zero[treated]) else NA_real_
  control_start <- if (n_control > 0) median(df$time_zero[!treated]) else NA_real_
  if (n_treated > 0 && n_control > 0 && treated_start != control_start) {
    flags <- c(flags, "FOLLOWUP_START_MISMATCH")
  }

  # 检测 3：治疗前已发生结局（若治疗时间晚于结局时间，暴露定义有逻辑错误）
  post_outcome <- treated & df$treatment_time > df$outcome_time
  n_post <- sum(post_outcome)
  if (n_post > 0) flags <- c(flags, "TREATMENT_AFTER_OUTCOME")

  # 检测 4：朴素 HR 的假保护效应（粗略事件率比）
  rate_treated <- if (n_treated > 0) mean(df$event[treated]) else NA_real_
  rate_control <- if (n_control > 0) mean(df$event[!treated]) else NA_real_
  crude_rr <- if (!is.na(rate_treated) && !is.na(rate_control) && rate_control > 0)
    rate_treated / rate_control else NA_real_
  if (!is.na(crude_rr) && crude_rr < 0.7 && n_late > 0) {
    flags <- c(flags, "SUSPICIOUS_PROTECTIVE_EFFECT")
  }

  verdict <- if (length(flags) == 0) "PASS" else "FAIL"

  list(
    verdict = verdict,
    risk_flags = flags,
    summary = list(
      n_total = nrow(df),
      n_treated = n_treated,
      n_control = n_control,
      n_late_treatment_start = n_late,
      n_treatment_after_outcome = n_post,
      crude_event_rate_treated = round(rate_treated, 4),
      crude_event_rate_control = round(rate_control, 4),
      crude_risk_ratio = round(crude_rr, 4)
    ),
    details = details,
    recommendation = if (verdict == "FAIL")
      "检出不朽时间偏倚风险：重构 time zero 或改用目标试验/时变暴露设计，禁止直接报告当前分组效应。"
    else
      "未检出明确的不朽时间偏倚信号；仍需结合 DAG 与临床知识判断。"
  )
}

opts <- parse_args()
if (opts$demo) {
  df <- make_demo()
  cat("# 内置合成示例（200 例，治疗组起始时间系统性延后）\n")
} else if (!is.null(opts$input)) {
  df <- read.csv(opts$input, stringsAsFactors = FALSE, fileEncoding = "UTF-8")
} else {
  stop("请提供 --input data.csv 或使用 --demo")
}

result <- audit(df)
out <- toJSON(result, auto_unbox = TRUE, pretty = TRUE, force = TRUE, null = "null")
if (!is.null(opts$output)) {
  writeLines(out, opts$output, useBytes = TRUE)
  cat("结果已写入:", opts$output, "\n")
} else {
  cat(out, "\n")
}
