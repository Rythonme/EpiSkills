#!/usr/bin/env Rscript
# EpiSkills Tier-4：3 个已从 CRAN 归档的依赖包（fastshap / mgwr / rmda）
# 这些包需要 GitHub 源码编译，可能耗时 10+ 分钟，请在本机终端运行：
#   "D:\R\bin\x64\Rscript.exe" scripts\install_deps_tier4.R
# 若仓库已迁移导致安装失败，不影响判断卡使用；对应卡片标注"无本地计算脚本"即可。

options(repos = c(CRAN = "https://mirrors.tuna.tsinghua.edu.cn/CRAN/"))
if (!requireNamespace("remotes", quietly = TRUE)) {
  install.packages("remotes", quiet = TRUE)
}

targets <- c(
  fastshap = "ModelOriented/fastshap",
  mgwr     = "pysal/mgwr",
  rmda     = " cran/rmda"   # 归档包可能仅存 CRAN Archive，见下方说明
)

for (p in names(targets)) {
  if (requireNamespace(p, quietly = TRUE)) {
    cat(sprintf("[SKIP] %s %s\n", p, packageVersion(p)))
    next
  }
  repo <- trimws(targets[[p]])
  cat(sprintf("[TRY ] %s <- %s\n", p, repo))
  ok <- tryCatch({
    suppressWarnings(remotes::install_github(repo, quiet = TRUE, upgrade = "never"))
    requireNamespace(p, quietly = TRUE)
  }, error = function(e) {
    cat(sprintf("  ERROR: %s\n", conditionMessage(e)))
    FALSE
  })
  cat(sprintf("[%s] %s\n", if (isTRUE(ok)) " OK " else "FAIL", p))
}

cat("\n若仍失败：这 3 个包均已从 CRAN 归档，可在 https://cran.r-project.org/src/contrib/Archive/ 下载源码本地安装；\n")
cat("祖父包 rmda 的替代方案：用 base R 的 metafor / meta 或手工 ROSE 敏感性分析。\n")
