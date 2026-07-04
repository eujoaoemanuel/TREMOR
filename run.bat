@echo off
REM Tremor launcher (Windows). Double-click to run.
REM First run installs dependencies; later runs start the bot automatically.
setlocal
cd /d "%~dp0"

set "VENV=.venv"
set "MARK=%VENV%\.tremor-installed"
set "PY=%VENV%\Scripts\python.exe"

if not exist "%MARK%" (
  echo ==^> First run: setting up Tremor...
  where python >nul 2>nul
  if errorlevel 1 (
    echo Python not found. Install Python 3.11+ from https://www.python.org/downloads/
    echo and make sure "Add python.exe to PATH" is checked during setup.
    pause
    exit /b 1
  )
  python -m venv "%VENV%"
  "%PY%" -m pip install --upgrade pip
  "%PY%" -m pip install -r requirements.txt
  echo installed> "%MARK%"
  echo ==^> Dependencies installed.
)

if not exist ".env" (
  copy /y .env.example .env >nul
  echo.
  echo ==^> Created .env - open it and fill in DISCORD_TOKEN and ALERT_CHANNEL_ID,
  echo     then run this file again to start the bot.
  pause
  exit /b 0
)

echo ==^> Starting Tremor...
set "PYTHONPATH=src"
"%PY%" -m tremor
pause
