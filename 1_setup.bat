@echo off
rem === Step 1: create the Python environment and install libraries (run once, ~5-15 min) ===
cd /d "%~dp0"
echo Creating the Python environment in .venv ...
where py >nul 2>nul && (py -m venv .venv) || (python -m venv .venv)
if not exist ".venv\Scripts\python.exe" (
  echo.
  echo ERROR: Python was not found. Install Python 3.12+ from https://www.python.org/downloads/
  echo and tick "Add python.exe to PATH" during installation. Then run this file again.
  pause
  exit /b 1
)
echo Installing libraries (this can take a while) ...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install --retries 10 --timeout 60 -r requirements.txt
if errorlevel 1 (
  echo.
  echo ERROR: installation failed. Check the internet connection and run this file again.
  pause
  exit /b 1
)
echo.
echo Done! Now double-click 2_run_dashboard.bat
pause
