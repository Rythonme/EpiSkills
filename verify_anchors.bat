@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================================
echo  EpiSkills - Anchor truth verification (SAFE resumable)
echo  Run this in YOUR OWN terminal, not inside an agent session.
echo  Baseline: reports\anchor_verification_baseline.json (320 records)
echo  Step 1/3: seed cache from baseline (protects batch results)
echo  Step 2/3: retry only network-failed anchors
echo  Step 3/3: merge increments back, keep page_mismatch flags
echo ============================================================
echo.
python scripts\verification_merge.py --root . --seed
if errorlevel 1 goto fail
python scripts\anchor_verify.py --root . --workers 2 --retry-failed --cache reports\anchor_verify_cache.json --out reports\verification_peranchor_draft.yaml --json reports\anchor_verification_peranchor.json
if errorlevel 1 goto fail
python scripts\verification_merge.py --root . --merge --current reports\anchor_verification_peranchor.json
if errorlevel 1 goto fail
echo.
echo Done. Re-run any time; baseline stays intact.
goto end
:fail
echo FAILED. Check the messages above; authoritative files were NOT overwritten.
:end
pause
