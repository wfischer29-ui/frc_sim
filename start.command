#!/bin/bash
# Double-click this file on a Mac to start 5924 Simulator.
cd "$(dirname "$0")" || exit 1
if [ ! -x .venv/bin/python ]; then
  echo "First run: setting up Python environment (takes a minute)..."
  python3 -m venv .venv || { echo "Python 3.12+ is required: https://www.python.org/downloads/"; exit 1; }
  .venv/bin/pip install -r requirements.txt || exit 1
fi
echo "5924 Simulator is running at http://localhost:8000  (close this window to stop it)"
(sleep 2 && open http://localhost:8000) &
# --reload: the server restarts by itself when the Python code changes.
exec .venv/bin/python -m uvicorn server.app:app --port 8000 --reload --reload-dir sim --reload-dir server
