# 5924 Simulator

**A drive simulator for FRC swerve robots, built by Team 5924 (Golden Gate Robotics).**

Draw a path on the real game field, and the simulator tells you how long your robot takes to
drive it, where it has to brake, and whether it fits. It uses real physics from the motors,
gearing, weight and traction you pick.

![The Drive Simulator: a looped path on the 2026 REBUILT field, with braking marks, a defense zone and lap times](docs/images/drive-simulator-2d.png)

> **Early version.** The simulator works and its physics is checked by hand calculation, but
> it's still being built: battery voltage sag and charts are next, and the timings haven't yet
> been compared with match video. Treat the times as good estimates, not final numbers.

## What it does

- **Real fields, 2D and 3D.** It has the 2026 REBUILT field, built by hand from the official drawings,
  plus 2023 CHARGED UP, 2024 CRESCENDO and 2025 REEFSCAPE, imported from FIRST's official
  field CAD. Switch views with one click.
- **Draw paths like a drive coach.**
  - Point-to-point and curved segments.
  - **Stop / Reach** points: come to rest at the point, or roll through it.
  - Heading control for swerve: the robot can face any way while it drives.
  - Speed modes and defense zones.
- **Cycles.** Close a path into a loop and drive it several laps (for example intake → score
  → intake) to get lap times.
- **Physics, not guesses.** Every path gets a motion profile:
  - **Speed limits:** the motor torque curve, gear ratio, wheel traction, tipping, top speed, and
    slowing down for curves and bumps.
  - **On the field:** green and red marks show where to stop speeding up and where to start
    braking.
  - **Play:** watches the robot drive the path in real time or slow motion.
- **Will it fit?**
  - **Gray areas** show where the robot's center can't go at its current heading, from its
    frame size and bumpers.
  - **Warnings** come up when a path hits a wall, or when the robot is too tall to drive under
    something like the 2026 TRENCH.
- **Your robot.** Pick the swerve module, gear ratio, motors and motor control mode. Set the
  weight, frame size, height and center of gravity.
  - Part data comes from manufacturer spec sheets, with the source of each number.
  - Imperial or metric.
- **Kickoff ready.** A tested import process turns a new game's official field CAD into a
  reviewed simulator field in under an hour on kickoff day.

![The 2025 REEFSCAPE field in 3D, imported from the official CAD](docs/images/field-3d-2025.png)

## Try it

You need **Python 3.12 or newer** ([python.org/downloads](https://www.python.org/downloads/)) and a
laptop or desktop (Mac or Windows; phones aren't supported).

1. Download this repository: the green **Code** button → **Download ZIP**, then unzip it.
   (Or `git clone` it.)
2. Start it:
   - **Mac:** double-click `start.command`. The first time, right-click → **Open** if macOS warns you.
   - **Windows:** double-click `start.bat`.
   - If double-clicking does nothing, open a terminal in the folder and run `bash start.command`
     (Mac) or `start.bat` (Windows).
3. Your browser opens **http://localhost:8000**. The first start installs what it needs (about a
   minute); after that it works with no internet.

Plans you draw are saved on your own computer, in the `plans/` folder.

**Sharing one copy at a meeting:** start it with
`.venv/bin/python -m uvicorn server.app:app --host 0.0.0.0 --port 8000`, and teammates on the
same Wi-Fi open `http://<your computer's IP>:8000`. Everyone then shares the same plans, so
make your own plan first (**File → New plan**) before drawing.

## How to use it

| Do this | How |
| --- | --- |
| Draw a path | Pick **Point to point** (P) or **Curved** (C), click on the field to add points, press **Enter** or click the last point again to finish |
| Move things | **Select** (V), then drag points, curve handles (◆) and zone corners |
| Stop or roll through a point | **Stop / Reach** (S), then click the point: ■ = Stop, ○ = Reach |
| Set which way the robot faces | **Orientation** (O): move along the path to see the robot, click-drag to turn it (Shift snaps to 15°) |
| Change a segment's speed | **Speed** (D), then click the segment: Slow → Normal → Max |
| Make a loop with laps | **Cycle** (L), then click a path and type the number of laps (0 opens it again) |
| Add defense | **Zone** (Z): click the corners of an area where robots drive slower |
| See where the robot fits | **Gray areas** (G) |
| Watch it drive | **Play** (K) under the field; pick the playback speed |
| Delete | Select something and press **Delete**. Click a path's line to select the whole path. **Shift+Delete** removes a point's whole path |
| Undo / redo | **Cmd/Ctrl+Z**, **Shift+Cmd/Ctrl+Z** |
| Pan and zoom (2D) | Two-finger scroll or right-drag to pan, pinch or mouse wheel to zoom, double-click (with Select) to reset |
| Look around (3D) | Drag to orbit, right-drag to pan, scroll to zoom. Drawing works in 2D |

The **Robot settings** window changes the robot. **Charts & data** shows the path times, lap
times, top speed and collision warnings.

## How it's built

- **Python** (FastAPI) runs the physics and the field checks: `sim/` and `server/`.
- **Plain JavaScript** with [three.js](https://threejs.org/) draws the field in the browser:
  `web/`. There's no build step, and three.js is included so it works offline.
- **Data files:**
  - Fields: `seasons/<year>/field.json`.
  - Robot parts with their spec-sheet sources: `parts/`.
- **Tests:** `.venv/bin/python -m pytest`. They include hand-calculated physics checks and a
  browser test of the drawing tools.

More detail:
- `REQUIREMENTS.md`: what the simulator should do.
- `PLAN.md`: the phases and what's done.
- `docs/PHYSICS.md`, `docs/VALIDATION.md`: the physics model and how it's checked.
- `docs/KICKOFF.md`: the kickoff-day field import.
- `CLAUDE.md`: how the code is organized. The project is built with
  [Claude Code](https://claude.com/claude-code) as a coding partner.

## Credits

Team 5924 Golden Gate Robotics. Field geometry comes from FIRST's official game manuals,
field drawings and field CAD. Motor and module data comes from the manufacturers' published
specs. This project isn't affiliated with or endorsed by *FIRST*.
