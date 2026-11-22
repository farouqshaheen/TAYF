#!/usr/bin/env bash
# ============================================================
#  TAYF - one-command launcher for WSL / Linux / macOS
#  Usage:  bash run.sh
#  Creates a private virtual environment once (~/.tayf-venv),
#  installs the requirements into it, then starts the app.
# ============================================================
set -e
cd "$(dirname "$0")"

VENV="${TAYF_VENV:-$HOME/.tayf-venv}"

if ! command -v python3 >/dev/null 2>&1; then
    echo "[TAYF] python3 is not installed. Run: sudo apt install python3 python3-venv"
    exit 1
fi

if [ ! -x "$VENV/bin/python" ]; then
    echo "[TAYF] Creating virtual environment in $VENV (first run only)..."
    if ! python3 -m venv "$VENV"; then
        echo "[TAYF] venv is missing. Run: sudo apt install python3-venv   then run this script again."
        exit 1
    fi
fi

if ! "$VENV/bin/python" -c "import streamlit, plotly, numpy, pandas, scipy" >/dev/null 2>&1; then
    echo "[TAYF] Installing requirements (first run only)..."
    "$VENV/bin/python" -m pip install --upgrade pip >/dev/null
    "$VENV/bin/python" -m pip install -r requirements.txt
fi

echo "[TAYF] Starting... open http://localhost:8501 in your browser (Ctrl+C to stop)."
exec "$VENV/bin/python" -m streamlit run app.py "$@"
