@echo off
setlocal
cd /d "%~dp0"
if "%~1"=="" (
  echo Usage: launch_viewer.cmd path-to-gaussians.ply
  exit /b 1
)
if not exist "tools\brush-0.3.0\brush_app.exe" (
  echo Place the official Brush executable as described in README.md.
  exit /b 1
)
"tools\brush-0.3.0\brush_app.exe" "%~1" --with-viewer
exit /b %errorlevel%
