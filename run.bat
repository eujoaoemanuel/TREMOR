@echo off
REM Tremor launcher (Windows). Double-click to run.
REM Sets up .venv on the first run, reinstalls when requirements.txt changes,
REM creates .env if missing, then starts the bot.
setlocal
cd /d "%~dp0"

set "VENV=.venv"
set "PY=%VENV%\Scripts\python.exe"
set "LOCK=%VENV%\requirements.lock"

if not exist "%PY%" (
  where python >nul 2>nul || (
    echo Python 3.11+ not found. Install it from https://www.python.org/downloads/
    echo and tick "Add python.exe to PATH" during setup.
    pause & exit /b 1
  )
  echo ==^> Creating %VENV%
  python -m venv "%VENV%"
)

fc /b requirements.txt "%LOCK%" >nul 2>nul
if errorlevel 1 (
  echo ==^> Installing dependencies
  "%PY%" -m pip install --upgrade pip >nul
  "%PY%" -m pip install -r requirements.txt || (pause & exit /b 1)
  copy /y requirements.txt "%LOCK%" >nul
)

if not exist ".env" (
  copy /y .env.example .env >nul
  echo.
  echo ==^> Created .env. Fill in DISCORD_TOKEN and ALERT_CHANNEL_ID, then run this file again.
  pause & exit /b 0
)

echo ==^> Starting Tremor (close this window to stop)
set "PYTHONPATH=src"
"%PY%" -m tremor
pause
