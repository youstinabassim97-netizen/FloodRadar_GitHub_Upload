@echo off
chcp 65001 >nul
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo [1/2] Creating Python environment...
  py -3.13 -m venv .venv
  if errorlevel 1 (
    echo Python 3.13 not found. Install it from https://www.python.org/downloads/
    pause
    exit /b 1
  )
  ".venv\Scripts\python.exe" -m pip install --upgrade pip --quiet
  echo [2/2] Installing requirements...
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
)

echo.
echo   FloodRadar is starting...
echo   Open:  http://127.0.0.1:8000
echo   Stop:  press Ctrl+C in this window
echo.

start "" cmd /c "timeout /t 4 >nul & start "" http://127.0.0.1:8000"
".venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
pause
