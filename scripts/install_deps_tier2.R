#!/usr/bin/env Rscript
# Tier-2 dependency installer for EpiSkills
# Packages that need an external toolchain or system software.
# IMPORTANT: run this from your own terminal / double-click install_deps_tier2.bat,
# not from inside an agent session (Stan model compilation can take a long time).

options(repos = c(CRAN = "https://mirrors.tuna.tsinghua.edu.cn/CRAN/"))

cat("== EpiSkills Tier-2 dependencies ==\n")
cat("R:", R.version.string, "\n")

gcc <- Sys.which("gcc")
make <- Sys.which("make")
cat("gcc:", ifelse(nzchar(gcc), gcc, "NOT FOUND"), "\n")
cat("make:", ifelse(nzchar(make), make, "NOT FOUND"), "\n")
if (!nzchar(gcc) || !nzchar(make)) {
  cat("\nERROR: Rtools not found in PATH. Install Rtools45 first:\n")
  cat("  https://cran.r-project.org/bin/windows/Rtools/rtools45/rtools.html\n")
  quit(status = 1)
}

if (!requireNamespace("remotes", quietly = TRUE)) {
  cat("Installing 'remotes' from CRAN...\n")
  install.packages("remotes", dependencies = NA)
}

if (requireNamespace("geostan", quietly = TRUE)) {
  cat("geostan already installed:", as.character(utils::packageVersion("geostan")), "\n")
} else {
  cat("\nInstalling geostan from GitHub ...\n")
  cat("(CRAN removed geostan on 2026-11-01; GitHub is the current source)\n")
  cat("This compiles Stan models and may take 10+ minutes. Please wait.\n")
  flush.console()
  ok <- tryCatch({
    remotes::install_github("ConnorDonegan/geostan", dependencies = NA)
    TRUE
  }, error = function(e) {
    cat("ERROR:", conditionMessage(e), "\n")
    FALSE
  })
  if (isTRUE(ok)) {
    cat("geostan installed:", as.character(utils::packageVersion("geostan")), "\n")
  } else {
    cat("geostan installation FAILED.\n")
  }
}

jags <- Sys.which("jags")
cat("\nJAGS executable:", ifelse(nzchar(jags), jags, "NOT FOUND"), "\n")
if (!nzchar(jags)) {
  cat("rjags (used by gemtc / MC-016) requires JAGS system software at runtime.\n")
  cat("Download JAGS-4.3.2.exe for Windows from:\n")
  cat("  https://sourceforge.net/projects/mcmc-jags/files/JAGS/4.x/Windows/\n")
  cat("After installation, re-open a terminal and re-run this script to verify.\n")
}

cat("\n== Tier-2 summary ==\n")
for (p in c("geostan", "rjags")) {
  cat(sprintf("%-10s %s\n", p,
    if (requireNamespace(p, quietly = TRUE)) as.character(utils::packageVersion(p)) else "NOT INSTALLED"))
}
cat(sprintf("%-10s %s\n", "JAGS", ifelse(nzchar(Sys.which("jags")), Sys.which("jags"), "NOT FOUND")))
