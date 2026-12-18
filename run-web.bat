@echo off
REM Tremor's dashboard on this computer (Windows). Double-click to run.
REM Same .venv as the bot; needs no Discord token. Opens http://127.0.0.1:8780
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

echo ==^> Opening Tremor in your browser (close this window to stop)
set "PYTHONPATH=src"
"%PY%" -m tremor web %*
pause
