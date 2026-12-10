@echo off
rem Double-click this file on Windows to start 5924 Simulator.
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo First run: setting up Python environment, takes a minute...
  python -m venv .venv || (echo Python 3.12+ is required: https://www.python.org/downloads/ & pause & exit /b 1)
  .venv\Scripts\pip install -r requirements.txt || (pause & exit /b 1)
)
echo 5924 Simulator is running at http://localhost:8000  (close this window to stop it)
start "" http://localhost:8000
rem --reload: the server restarts by itself when the Python code changes.
.venv\Scripts\python -m uvicorn server.app:app --port 8000 --reload --reload-dir sim --reload-dir server
