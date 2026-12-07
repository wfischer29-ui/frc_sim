# 5924 Simulator

Team 5924 (Golden Gate Robotics) simulator website. The first tool is the **Drive Simulator**:
plan swerve robot paths on the FRC field in 2D and 3D, with real physics.

## Start it

- **Mac:** double-click `start.command`. (First time: right-click → Open, if macOS warns you.)
- **Windows:** double-click `start.bat`.
- Then open http://localhost:8000 (it opens automatically).

The first start sets up Python automatically. It needs Python 3.12 or newer
(https://www.python.org/downloads/). No internet is needed after that.

Teammates on the same Wi-Fi can open your copy too: start it with
`.venv/bin/python -m uvicorn server.app:app --host 0.0.0.0 --port 8000` and share
`http://<your-computer's-IP>:8000`.

## Controls

- **2D / 3D** buttons (top right) switch views.
- 2D: drag to pan, scroll to zoom, double-click to reset.
- 3D: drag to orbit, right-drag to pan, scroll to zoom.
- Hover over the field to see coordinates (meters and inches).

## For developers

See `CLAUDE.md` (how the project is organized), `PLAN.md` (phases), `REQUIREMENTS.md`.
Run the tests with `.venv/bin/python -m pytest`.
