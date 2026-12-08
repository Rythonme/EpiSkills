#!/usr/bin/env Rscript
# missing_profile.R — 缺失数据画像与机制提示（确定性）
# 对应决策卡 MC-006-missing-data-method
#
# 输入 CSV：任意列（自动逐列统计）
#
# 输出 JSON：verdict + risk_flags + summary + details（逐列缺失率/缺失模式）+ recommendation
# 注意：本脚本只描述缺失模式，不替用户决定插补方法（MCAR/MAR/MNAR 需专业判断）
#
# 用法：
#   Rscript missing_profile.R --input data.csv --output result.json
#   Rscript missing_profile.R --demo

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
  # 合成数据：一列高缺失、一列中度缺失、一列完整、一列常量
  set.seed(20261207)
  n <- 300
  d <- data.frame(
    id = seq_len(n),
    age = round(rnorm(n, 50, 12)),
    biomarker = rnorm(n, 10, 3),
    income = rnorm(n, 8, 2),
    site = rep("A", n)
  )
  d$biomarker[sample(n, 180)] <- NA       # 60% 缺失
  d$income[sample(n, 60)] <- NA           # 20% 缺失
  d
}

audit <- function(df) {
  n <- nrow(df)
  if (n == 0) stop("空数据框")
  flags <- character(0)
  details <- list()

  for (v in names(df)) {
    x <- df[[v]]
    n_miss <- sum(is.na(x))
    pct <- round(100 * n_miss / n, 2)
    n_unique <- length(unique(x[!is.na(x)]))
    details[[v]] <- list(
      n_missing = n_miss,
      pct_missing = pct,
      n_unique = n_unique,
      class = class(x)[1]
    )
    if (pct > 50) flags <- c(flags, paste0("HIGH_MISSING:", v))
    else if (pct >= 5) flags <- c(flags, paste0("MODERATE_MISSING:", v))
    if (n_unique <= 1 && n_miss == 0) flags <- c(flags, paste0("CONSTANT_COLUMN:", v))
  }

  complete_cases <- stats::complete.cases(df)
  n_complete <- sum(complete_cases)
  pct_complete <- round(100 * n_complete / n, 2)
  if (pct_complete < 80) flags <- c(flags, "LOW_COMPLETE_CASE_RATE")

  # 缺失模式：用每列 NA 指示拼成字符串，统计最常见模式
  if (ncol(df) > 0) {
    pattern <- apply(is.na(df), 1, function(row) paste0(as.integer(row), collapse = ""))
    tab <- sort(table(pattern), decreasing = TRUE)
    top_patterns <- list()
    for (i in seq_len(min(5, length(tab)))) {
      pname <- names(tab)[i]
      idx <- which(pattern == pname)[1]
      missing_vars <- names(df)[is.na(df[idx, ])]
      top_patterns[[paste0("pattern_", i)]] <- list(
        count = as.integer(tab[i]),
        pct = round(100 * as.integer(tab[i]) / n, 2),
        missing_vars = if (length(missing_vars) == 0) "none" else missing_vars
      )
    }
    max_pattern_pct <- round(100 * as.integer(tab[1]) / n, 2)
  } else {
    top_patterns <- list()
    max_pattern_pct <- 100
  }

  high_vars <- sub("^HIGH_MISSING:", "", flags[grepl("^HIGH_MISSING:", flags)])
  mod_vars <- sub("^MODERATE_MISSING:", "", flags[grepl("^MODERATE_MISSING:", flags)])
  const_vars <- sub("^CONSTANT_COLUMN:", "", flags[grepl("^CONSTANT_COLUMN:", flags)])

  verdict <- if (length(high_vars) > 0 || pct_complete < 50) "FAIL" else if (length(flags) > 0) "WARN" else "PASS"

  rec_parts <- c()
  if (length(high_vars) > 0) rec_parts <- c(rec_parts,
    paste0("变量 ", paste(high_vars, collapse = "、"), " 缺失 >50%：优先考虑删除该变量或重新定义；若保留必须做敏感性分析。"))
  if (length(mod_vars) > 0) rec_parts <- c(rec_parts,
    paste0("变量 ", paste(mod_vars, collapse = "、"), " 缺失 5-50%：评估 MCAR/MAR 假设后考虑多重插补（mice），禁止简单均值填补。"))
  if ("LOW_COMPLETE_CASE_RATE" %in% flags) rec_parts <- c(rec_parts,
    paste0("完整案例仅 ", pct_complete, "%：完整案例分析会引入严重选择偏倚，需评估插补或加权。"))
  if (length(const_vars) > 0) rec_parts <- c(rec_parts,
    paste0("常量列 ", paste(const_vars, collapse = "、"), " 无变异，不能作为分析变量，可删除。"))
  if (length(rec_parts) == 0) rec_parts <- c("缺失比例低，完整案例分析通常可接受；仍需结合缺失机制判断。")

  list(
    verdict = verdict,
    risk_flags = I(flags),
    summary = list(
      n_rows = n,
      n_cols = ncol(df),
      n_complete_cases = n_complete,
      pct_complete_cases = pct_complete,
      max_pattern_pct = max_pattern_pct,
      n_high_missing_vars = length(high_vars),
      n_moderate_missing_vars = length(mod_vars)
    ),
    details = list(
      per_column = details,
      top_missing_patterns = top_patterns
    ),
    recommendation = paste(rec_parts, collapse = " ")
  )
}

opts <- parse_args()
if (opts$demo) {
  df <- make_demo()
  cat("# 内置示例：合成缺失数据（60%/20%/0%/常量列）\n")
} else if (!is.null(opts$input)) {
  df <- read.csv(opts$input, stringsAsFactors = FALSE, fileEncoding = "UTF-8", na.strings = c("NA", "", "NA", "null"))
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
