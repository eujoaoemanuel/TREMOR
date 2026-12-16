#!/usr/bin/env bash
# Tremor launcher (Linux / macOS).
# Sets up .venv on the first run, reinstalls when requirements.txt changes,
# creates .env if missing, then starts the bot.
set -e
cd "$(dirname "$0")"

VENV=".venv"
PY="$VENV/bin/python"
LOCK="$VENV/requirements.lock"

if [ ! -x "$PY" ]; then
  command -v python3 >/dev/null 2>&1 || { echo "Python 3.11+ not found — see the README."; exit 1; }
  echo "==> Creating $VENV"
  python3 -m venv "$VENV"
fi

if ! cmp -s requirements.txt "$LOCK"; then
  echo "==> Installing dependencies"
  "$PY" -m pip install --upgrade pip >/dev/null
  "$PY" -m pip install -r requirements.txt
  cp requirements.txt "$LOCK"
fi

if [ ! -f .env ]; then
  cp .env.example .env
  echo
  echo "==> Created .env. Fill in DISCORD_TOKEN and ALERT_CHANNEL_ID, then run ./run.sh again."
  exit 0
fi

echo "==> Starting Tremor (Ctrl+C to stop)"
exec env PYTHONPATH=src "$PY" -m tremor
