#!/usr/bin/env Rscript
# ph_diagnose.R — Cox 比例风险（PH）假设确定性诊断器
# 对应决策卡 MC-008-ph-assumption-violation
#
# 输入 CSV 必需列：
#   id       个体标识
#   time     随访时间（数值）
#   event    结局指示（0/1）
#   其余数值列自动识别为协变量（建议 2-8 个）
#
# 输出 JSON：verdict + risk_flags + summary + details（每变量 p 值）+ recommendation
# 判定：全局检验 p<0.05 -> FAIL；个别变量 p<0.05 -> WARN；否则 PASS
#
# 用法：
#   Rscript ph_diagnose.R --input data.csv --output result.json
#   Rscript ph_diagnose.R --demo

suppressPackageStartupMessages({ library(jsonlite); library(survival) })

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
  # survival 包经典真实数据集 lung（NCCTG 肺癌研究）
  d <- survival::lung
  data.frame(
    id = seq_len(nrow(d)),
    time = d$time,
    event = as.integer(d$status == 2),
    age = d$age,
    sex = d$sex,
    ph_ecog = d$ph.ecog
  )
}

audit <- function(df) {
  needed <- c("id", "time", "event")
  miss <- setdiff(needed, names(df))
  if (length(miss) > 0) stop(paste("缺少必需列:", paste(miss, collapse = ", ")))

  # 清理：丢弃时间/结局缺失行
  df <- df[!is.na(df$time) & !is.na(df$event), , drop = FALSE]
  df$event <- as.integer(df$event)
  if (nrow(df) < 20) stop("有效样本不足 20 例，无法诊断")

  covars <- setdiff(names(df), c("id", "time", "event"))
  covars <- covars[vapply(df[covars], is.numeric, logical(1))]
  if (length(covars) == 0) stop("未发现数值协变量；PH 诊断需要至少 1 个协变量")
  if (length(covars) > 12) {
    covars <- covars[1:12]
  }

  f <- as.formula(paste("Surv(time, event) ~", paste(covars, collapse = " + ")))
  fit <- tryCatch(coxph(f, data = df), error = function(e) stop(paste("Cox 模型拟合失败:", conditionMessage(e))))
  zp <- tryCatch(cox.zph(fit), error = function(e) stop(paste("cox.zph 检验失败:", conditionMessage(e))))

  tab <- as.data.frame(zp$table)
  var_names <- rownames(tab)
  global_row <- which(var_names == "GLOBAL")
  var_rows <- setdiff(seq_len(nrow(tab)), global_row)
  pvals <- round(tab[var_rows, "p"], 4)
  names(pvals) <- var_names[var_rows]
  chisq <- round(tab[var_rows, "chisq"], 4)
  names(chisq) <- var_names[var_rows]
  global_p <- round(tab[global_row, "p"], 4)

  flags <- character(0)
  if (global_p < 0.05) flags <- c(flags, "PH_GLOBAL_VIOLATION")
  viol <- names(pvals)[pvals < 0.05]
  if (length(viol) > 0) flags <- c(flags, "PH_VARIABLE_VIOLATION")

  n_events <- sum(df$event)
  if (n_events < 30) flags <- c(flags, "LOW_EVENT_COUNT")

  verdict <- if (!is.na(global_p) && global_p < 0.05) "FAIL" else if (length(viol) > 0) "WARN" else "PASS"

  rec <- if (verdict == "FAIL") {
    "全局 PH 检验显著：禁止直接报告单一 HR。改用时变系数模型、分层 Cox 或分段估计，并在报告中说明处理方式。"
  } else if (verdict == "WARN") {
    paste0("变量 ", paste(viol, collapse = "、"), " 的 PH 检验显著：对该变量考虑时变效应或分段 HR；其余变量可暂按 PH 解释。")
  } else {
    "未检出 PH 违反信号；仍需结合 Schoenfeld 残差图与临床知识判断，不可仅凭 p 值下结论。"
  }

  list(
    verdict = verdict,
    risk_flags = I(flags),
    summary = list(
      n_used = nrow(df),
      n_events = n_events,
      n_covariates = length(covars),
      global_p = global_p
    ),
    details = list(
      per_variable_p = as.list(pvals),
      per_variable_chisq = as.list(chisq),
      violated_variables = viol,
      test = "cox.zph (Schoenfeld residuals)",
      covariates = covars
    ),
    recommendation = rec
  )
}

opts <- parse_args()
if (opts$demo) {
  df <- make_demo()
  cat("# 内置示例：survival::lung 真实数据集（PH 诊断）\n")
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
