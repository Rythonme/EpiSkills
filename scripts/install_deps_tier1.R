#!/usr/bin/env Rscript
# Tier-1 dependency installer for EpiSkills
# Pure CRAN packages that can be installed without system-level software.
# Usage: Rscript scripts/install_deps_tier1.R
# Note: geostan is archived on CRAN (2026-11-01) and requires Rtools + GitHub;
#       it is handled by the Tier-2 script, not here.

# netmeta pulls Rhdf5lib from Bioconductor, so both repos are needed.
options(repos = c(
  CRAN = "https://mirrors.tuna.tsinghua.edu.cn/CRAN/",
  Bioconductor = "https://mirrors.tuna.tsinghua.edu.cn/bioconductor/"
))

pkgs <- c(
  "survey",        # MC-005 complex survey weights
  "mice",          # MC-006 multiple imputation
  "rms",           # MC-008 / MC-010 regression modeling strategies
  "survRM2",       # MC-008 restricted mean survival time
  "cmprsk",        # MC-009 competing risks
  "netmeta",       # MC-016 network meta-analysis
  "TrialEmulation",# MC-001 / MC-002 / MC-013 target trial emulation
  "inlabru",       # MC-012 INLA-based small area estimation
  "gemtc"          # MC-016 Bayesian network meta-analysis
)

cat("Tier-1 dependency installation\n")
cat("R:", R.version.string, "\n")
cat("repo:", getOption("repos")[1], "\n")
cat("packages:", length(pkgs), "\n\n")

results <- data.frame(
  package = pkgs,
  status = NA_character_,
  version = NA_character_,
  stringsAsFactors = FALSE
)

for (i in seq_along(pkgs)) {
  p <- pkgs[i]
  if (requireNamespace(p, quietly = TRUE)) {
    results$status[i] <- "SKIP_INSTALLED"
    results$version[i] <- as.character(utils::packageVersion(p))
    cat(sprintf("[%d/%d] %-16s SKIP (already %s)\n", i, length(pkgs), p, results$version[i]))
    next
  }
  cat(sprintf("[%d/%d] %-16s INSTALLING ...\n", i, length(pkgs), p))
  flush.console()
  ok <- tryCatch({
    install.packages(p, dependencies = NA, quiet = TRUE)
    requireNamespace(p, quietly = TRUE)
  }, error = function(e) {
    cat("  ERROR:", conditionMessage(e), "\n")
    FALSE
  })
  if (isTRUE(ok)) {
    results$status[i] <- "INSTALLED"
    results$version[i] <- as.character(utils::packageVersion(p))
    cat(sprintf("  -> OK %s\n", results$version[i]))
  } else {
    results$status[i] <- "FAILED"
    cat("  -> FAILED\n")
  }
  flush.console()
}

cat("\n== Summary ==\n")
print(results, row.names = FALSE)
out <- file.path("reports", "deps_tier1_result.csv")
dir.create("reports", showWarnings = FALSE, recursive = TRUE)
write.csv(results, out, row.names = FALSE, fileEncoding = "UTF-8")
cat("\nResult written to", out, "\n")
