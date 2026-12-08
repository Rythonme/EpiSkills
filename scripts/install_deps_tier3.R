#!/usr/bin/env Rscript
# EpiSkills Tier-3 依赖补装：card_audit + update_dependencies 新发现的 9 个包
# 使用清华 CRAN 镜像；结果写入 reports/deps_tier3_result.csv
options(repos = c(CRAN = "https://mirrors.tuna.tsinghua.edu.cn/CRAN/"))

pkgs <- c("EpiEstim", "fastshap", "geepack", "ipw", "mgwr",
          "mstate", "rmda", "sae4health", "surveyPrev")
rows <- list()

for (p in pkgs) {
  before <- requireNamespace(p, quietly = TRUE)
  if (before) {
    rows[[length(rows) + 1]] <- data.frame(package = p, status = "already_installed",
                                          version = as.character(packageVersion(p)),
                                          stringsAsFactors = FALSE)
    cat(sprintf("[SKIP] %s %s\n", p, packageVersion(p)))
    next
  }
  ok <- tryCatch({
    suppressWarnings(install.packages(p, dependencies = NA, quiet = TRUE))
    requireNamespace(p, quietly = TRUE)
  }, error = function(e) {
    cat(sprintf("  ERROR %s: %s\n", p, conditionMessage(e)))
    FALSE
  })
  if (ok) {
    v <- as.character(packageVersion(p))
    rows[[length(rows) + 1]] <- data.frame(package = p, status = "installed",
                                          version = v, stringsAsFactors = FALSE)
    cat(sprintf("[ OK ] %s %s\n", p, v))
  } else {
    rows[[length(rows) + 1]] <- data.frame(package = p, status = "failed",
                                          version = "", stringsAsFactors = FALSE)
    cat(sprintf("[FAIL] %s\n", p))
  }
}

result <- do.call(rbind, rows)
write.csv(result, "reports/deps_tier3_result.csv", row.names = FALSE)
cat(sprintf("\nTOTAL: %d installed, %d failed\n",
            sum(result$status != "failed"), sum(result$status == "failed")))
