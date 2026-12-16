@echo off
setlocal
cd /d "%~dp0"
set "RUNTIME=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if exist "%RUNTIME%" (
  "%RUNTIME%" -B -m planner --open
) else (
  where py >nul 2>&1
  if errorlevel 1 (
    python -B -m planner --open
  ) else (
    py -3 -B -m planner --open
  )
)
if errorlevel 1 (
  echo Start failed. Use Python 3.10 or newer. See README.md.
  pause
)
