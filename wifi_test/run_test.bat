@echo off
cd /d "%~dp0"
if not exist "app\python\python.exe" (
  echo Please extract the whole ZIP file first, then open run_test.bat again.
  pause
  exit /b
)
"app\python\python.exe" -s -E "app\server.py"
pause
