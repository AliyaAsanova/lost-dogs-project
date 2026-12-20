@echo off
rem === Optional: run the whole pipeline again (clean, database, SQL, charts, model) ===
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Run 1_setup.bat first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" run_all.py
pause
