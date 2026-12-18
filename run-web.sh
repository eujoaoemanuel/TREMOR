#!/usr/bin/env bash
# Tremor's dashboard on this computer (Linux / macOS).
# Same .venv as the bot; needs no Discord token. Opens http://127.0.0.1:8780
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

echo "==> Opening Tremor in your browser (Ctrl+C to stop)"
exec env PYTHONPATH=src "$PY" -m tremor web "$@"
