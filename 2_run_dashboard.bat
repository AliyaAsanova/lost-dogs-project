@echo off
rem === Step 2: open the dashboard in the browser (close this window to stop it) ===
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Run 1_setup.bat first.
  pause
  exit /b 1
)
echo Starting the dashboard... it will open in the browser at http://localhost:8501
echo To stop it, close this window.
".venv\Scripts\python.exe" -m streamlit run app\dashboard.py
pause
