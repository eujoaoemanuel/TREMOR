#!/usr/bin/env bash
# Tremor launcher (Linux / macOS).
# First run: creates a virtualenv and installs dependencies.
# Later runs: detects the install and starts the bot automatically.
set -e
cd "$(dirname "$0")"

VENV=".venv"
MARK="$VENV/.tremor-installed"
PY="$VENV/bin/python"

if [ ! -f "$MARK" ]; then
  echo "==> First run: setting up Tremor…"
  if ! command -v python3 >/dev/null 2>&1; then
    echo "Python 3 not found. Install Python 3.11+ first (see the README)."
    exit 1
  fi
  python3 -m venv "$VENV"
  "$PY" -m pip install --upgrade pip
  "$PY" -m pip install -r requirements.txt
  touch "$MARK"
  echo "==> Dependencies installed."
fi

if [ ! -f ".env" ]; then
  cp .env.example .env
  echo
  echo "==> Created .env — open it and fill in DISCORD_TOKEN and ALERT_CHANNEL_ID,"
  echo "    then run this script again to start the bot."
  exit 0
fi

echo "==> Starting Tremor…"
exec env PYTHONPATH=src "$PY" -m tremor
