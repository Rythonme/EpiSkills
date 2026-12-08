@echo off
cd /d "%~dp0"
echo ============================================
echo  EpiSkills Tier-2 dependency installer
echo ============================================
echo.
echo  [1/2] geostan from GitHub
echo        Stan model compilation may take 10+ minutes.
echo        Rtools45 was detected in PATH, so no extra setup is needed.
echo.
"D:\R\bin\x64\Rscript.exe" "scripts\install_deps_tier2.R"
echo.
echo  [2/2] JAGS system software (needed by rjags / gemtc, MC-016)
echo        If the summary above says JAGS NOT FOUND, download JAGS-4.3.2.exe from:
echo        https://sourceforge.net/projects/mcmc-jags/files/JAGS/4.x/Windows/
echo.
echo  After installing JAGS, re-run this script to verify.
echo.
pause
