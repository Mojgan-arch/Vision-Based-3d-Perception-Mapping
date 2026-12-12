@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Create the local Python environment as described in README.md.
  exit /b 1
)
".venv\Scripts\python.exe" -B run_pipeline.py %*
exit /b %errorlevel%
