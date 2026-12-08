#!/usr/bin/env Rscript
# survey_describe.R — 复杂抽样加权描述统计（基础 R 实现，零 survey 包依赖）
# 对应决策卡 MC-005-complex-survey-weights
#
# 输入 CSV：
#   必需：至少一列待描述变量（数值型）
#   可选：weight（抽样权重）、strata（分层）、psu（初级抽样单元）
#   默认列名可用 --weight-col / --strata-col / --psu-col 指定
#   除以上列外所有数值列自动识别为分析变量
#
# 输出 JSON：verdict + risk_flags + summary（含 Kish 有效样本量与设计效应）+ details + recommendation
# 注意：本脚本只产出点估计与设计效应，不产出标准误/CI（复杂抽样方差需 survey 包或重复方法）
#
# 用法：
#   Rscript survey_describe.R --input data.csv --output result.json
#   Rscript survey_describe.R --input data.csv --weight-col wt
#   Rscript survey_describe.R --demo

suppressPackageStartupMessages(library(jsonlite))

parse_args <- function() {
  args <- commandArgs(trailingOnly = TRUE)
  opts <- list(input = NULL, output = NULL, demo = FALSE,
               weight_col = "weight", strata_col = "strata", psu_col = "psu")
  if (length(args) == 0) return(opts)
  i <- 1
  while (i <= length(args)) {
    if (args[i] == "--input") { opts$input <- args[i + 1]; i <- i + 2 }
    else if (args[i] == "--output") { opts$output <- args[i + 1]; i <- i + 2 }
    else if (args[i] == "--weight-col") { opts$weight_col <- args[i + 1]; i <- i + 2 }
    else if (args[i] == "--strata-col") { opts$strata_col <- args[i + 1]; i <- i + 2 }
    else if (args[i] == "--psu-col") { opts$psu_col <- args[i + 1]; i <- i + 2 }
    else if (args[i] == "--demo") { opts$demo <- TRUE; i <- i + 1 }
    else i <- i + 1
  }
  opts
}

make_demo <- function() {
  # 合成复杂抽样数据：分层 + 整群 + 不等概率权重
  set.seed(20261207)
  n <- 600
  strata <- sample(c("urban", "rural"), n, replace = TRUE, prob = c(0.4, 0.6))
  psu <- paste0(strata, "-", sample(1:20, n, replace = TRUE))
  weight <- ifelse(strata == "urban", rnorm(n, 1.2, 0.3), rnorm(n, 2.0, 0.6))
  weight <- pmax(weight, 0.1)
  data.frame(
    id = seq_len(n),
    strata = strata,
    psu = psu,
    weight = weight,
    age = round(pmax(18, rnorm(n, 45, 15))),
    bmi = round(rnorm(n, 24, 4), 1),
    hypertension = rbinom(n, 1, ifelse(strata == "urban", 0.25, 0.35))
  )
}

audit <- function(df, opts) {
  wcol <- opts$weight_col
  has_weight <- wcol %in% names(df)
  reserved <- c("id", wcol, opts$strata_col, opts$psu_col)
  vars <- setdiff(names(df), reserved)
  vars <- vars[vapply(df[vars], is.numeric, logical(1))]
  if (length(vars) == 0) stop("未发现可描述的数值变量")

  if (has_weight) {
    w <- df[[wcol]]
    if (anyNA(w)) stop(paste("权重列", wcol, "含缺失值"))
    if (any(!is.finite(w)) || any(w <= 0)) {
      return(list(
        verdict = "FAIL",
        risk_flags = I(c("INVALID_WEIGHT")),
        summary = list(n_total = nrow(df), weight_used = TRUE, reason = "权重含非正或非有限值"),
        details = list(invalid_weight_rows = sum(is.na(w) | !is.finite(w) | w <= 0)),
        recommendation = "权重含非正或非有限值：必须先检查权重构造，禁止直接加权。"
      ))
    }
  } else {
    w <- rep(1, nrow(df))
  }

  # Kish 有效样本量与设计效应
  n_eff <- (sum(w)^2) / sum(w^2)
  deff <- nrow(df) / n_eff

  flags <- character(0)
  if (!has_weight) flags <- c(flags, "NO_WEIGHT_COLUMN")
  if (has_weight && deff > 2) flags <- c(flags, "HIGH_DESIGN_EFFECT")
  if (has_weight && (max(w) / min(w)) > 10) flags <- c(flags, "EXTREME_WEIGHT_RATIO")
  if (!(opts$strata_col %in% names(df))) flags <- c(flags, "NO_STRATA_COLUMN")
  if (!(opts$psu_col %in% names(df))) flags <- c(flags, "NO_PSU_COLUMN")

  details <- list()
  large_shift <- character(0)
  for (v in vars) {
    x <- df[[v]]
    ok <- !is.na(x)
    xw <- x[ok]; ww <- w[ok]
    if (length(xw) == 0) next
    wmean <- sum(ww * xw) / sum(ww)
    umean <- mean(xw)
    wsd <- sqrt(sum(ww * (xw - wmean)^2) / sum(ww))
    is_binary <- all(xw %in% c(0, 1))
    shift <- if (umean != 0) abs(wmean - umean) / abs(umean) else 0
    if (has_weight && shift > 0.10) large_shift <- c(large_shift, v)
    details[[v]] <- list(
      type = if (is_binary) "proportion" else "mean",
      weighted_estimate = round(wmean, 4),
      unweighted_estimate = round(umean, 4),
      weighted_sd = round(wsd, 4),
      n_used = length(xw),
      relative_shift = round(shift, 4)
    )
  }
  if (length(large_shift) > 0) flags <- c(flags, "WEIGHTING_CHANGES_ESTIMATE")

  verdict <- if ("INVALID_WEIGHT" %in% flags) "FAIL" else if (length(flags) > 0) "WARN" else "PASS"

  rec_parts <- c()
  if (!has_weight) rec_parts <- c(rec_parts, "未提供权重列：当前仅为未加权描述，不可推广到总体。")
  if ("HIGH_DESIGN_EFFECT" %in% flags) rec_parts <- c(rec_parts,
    "设计效应 >2：权重极不均衡，点估计虽可算，但方差被明显放大，需用 survey 包或 bootstrap 计算 CI。")
  if ("EXTREME_WEIGHT_RATIO" %in% flags) rec_parts <- c(rec_parts,
    "权重最大/最小比 >10：检查极端权重，考虑截断或稳定性处理。")
  if (length(large_shift) > 0) rec_parts <- c(rec_parts,
    paste0("变量 ", paste(large_shift, collapse = "、"), " 加权与未加权估计差异 >10%：必须使用权重并报告设计信息。"))
  if ("NO_STRATA_COLUMN" %in% flags || "NO_PSU_COLUMN" %in% flags) rec_parts <- c(rec_parts,
    "缺少分层/PSU 信息：无法正确估计复杂抽样方差，仅提供点估计。")
  if (length(rec_parts) == 0) rec_parts <- c("加权描述完成；方差估计仍需结合分层/PSU 用专门方法。")

  list(
    verdict = verdict,
    risk_flags = I(flags),
    summary = list(
      n_total = nrow(df),
      n_effective_kish = round(n_eff, 1),
      design_effect = round(deff, 3),
      weight_used = has_weight,
      n_variables = length(vars),
      strata_levels = if (opts$strata_col %in% names(df)) length(unique(df[[opts$strata_col]])) else 0,
      n_psu = if (opts$psu_col %in% names(df)) length(unique(df[[opts$psu_col]])) else 0
    ),
    details = details,
    recommendation = paste(rec_parts, collapse = " ")
  )
}

opts <- parse_args()
if (opts$demo) {
  df <- make_demo()
  cat("# 内置示例：合成分层整群抽样数据（不等概率权重）\n")
} else if (!is.null(opts$input)) {
  df <- read.csv(opts$input, stringsAsFactors = FALSE, fileEncoding = "UTF-8")
} else {
  stop("请提供 --input data.csv 或使用 --demo")
}

result <- audit(df, opts)
out <- toJSON(result, auto_unbox = TRUE, pretty = TRUE, force = TRUE, null = "null")
if (!is.null(opts$output)) {
  writeLines(out, opts$output, useBytes = TRUE)
  cat("结果已写入:", opts$output, "\n")
} else {
  cat(out, "\n")
}
