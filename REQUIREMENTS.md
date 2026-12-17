# 5924 Simulator — Requirements (draft 2)

Drafted from the project lead's plan (team 5924, Golden Gate Robotics) and two review rounds.
How these get built: `PLAN.md`. Items marked **[?]** are still open.

## What it is

A website called **5924 Simulator** that will grow to hold several tools. The first tool
simulates a swerve robot driving across the FRC game field.

## Who uses it, and where

- Team 5924 members planning drive paths, autos and cycles.
- Runs on the project lead's Mac with a local Python server; portable so teammates can run it on
  their own Mac or Windows laptop (one start command), or open the lead's laptop over shop Wi-Fi.
- Phones are not required (decided in review 3).
- Works with no internet.
- No accounts required. Plans are **saved automatically** and are still there after closing
  the browser. Plans can be exported as files and shared.

## Tool 1: Drive simulator

### Robot setup

- Starts from **defaults based on past seasons** (wheel size, bumper thickness, weight, etc.),
  so a user can begin without knowing every number.
- Swerve modules: SDS MK5n (5924's planned 2027 module, the default), SDS MK4i, SDS MK4n,
  WCP Swerve X2 family, and custom.
- Gear ratio: chosen from the selected module's real ratios. 5924 will likely run MK5n **R2 (6.03:1)**, the default.
- Motors: Kraken ecosystem by default (Kraken X60 drive). The steer motor comes from the module
  variant, which can be X44 or X60 for some modules. 5924's MK5n uses a **Kraken X44** to steer (default).
- Robot height / center of gravity: choose a profile (short like 1690 Orbit 2024, medium like
  1114 Simbotics 2026, tall/top-heavy like many 2025 robots) or enter an exact value.
- Weight and frame size; limits come from the season's rules file.
- All settings can be changed live without reloading the page or losing paths.

### Screen layout

1. **Field window (main):** field, paths, toolbar.
2. **Robot specs window:** editable live.
3. **Data window:** energy and efficiency, tipping risk, and other metrics. Starting list:
   time, top speed, speed chart, limiting factor, tipping margin, wheel slip, current, energy,
   lowest battery voltage, brownout warning, defense cost. **Adding new metrics must be easy.**

Windows are docked, resizable and collapsible on laptop/desktop screens.

### View modes

- Top-down 2D and 3D, with a toggle, like Google/Apple Maps.
- Drawing works only in 2D; in 3D the paths are painted onto the field.

### Toolbar

- Straight tool, curve tool.
- Speed modes shown in colors.
- Per waypoint, **Stop / Reach**: Stop = slow to a stop at the point, then accelerate to the next; Reach = roll through the point carrying speed into the next segment.
- **Drag along a drawn path** to see where the robot is at that point and set which way it faces.
- Heading set independently of travel direction (swerve).
- Cycle tool: loop + repeat count.
- **Defense zones:** drawable areas that slow driving.

### Physics

- From the robot setup: top speed, motor and traction acceleration limits, tipping, battery.
- Optimal acceleration/braking points along each path.
- Gray areas from the robot's size and heading; the path is the robot's center.
- Field features: walls, obstacles, bumps/ramps (slow robots realistically), height-limited
  passages, **climbs**.
- Validated against hand calculations, ReCalc, Choreo/PathPlanner, WPILib, and MoSim (as a
  benchmark).
- Accepts real robot data later (logs), but must work without it.

### Modes

- Free drive, auto mode (later: auto code export), full match mode, game piece mode.
- **Auto mode** (decided 2026-12-16):
  - Named actions at points (Pick up, Score, Climb, Wait), each with the robot's own seconds. The robot stops for them.
  - When time runs out the robot stops there, the rest of the path is faded, and missed actions are listed.
  - The user sets the laps of a loop; the simulator says how many would fit.
  - Rules follow the game: auto length, starting line or zone, center line warning, official auto points from the
    game manual. Where there is no official value, the user types it.

### Kickoff

- Field import accepts STEP, glTF/GLB, STL and OBJ. Primary source: FIRST's official STEP files
  and drawings (https://www.firstinspires.org/resources/library/frc/playing-field); backup:
  Onshape export.
- Manual read once on kickoff day (with Claude Code) into a rules file; official Q&A checked
  regularly afterwards; a regular check for when the new game is released.
- The kickoff runbook is available **on the site** as a checklist.

### Before kickoff: learn from past games

- Download and study the 2024, 2025 and 2026 manuals for trends affecting driving and robot
  parameters → `docs/PAST_GAMES.md`.

## Later (keep in mind, don't build yet)

- **1000-match kickoff simulation:** low/medium/high play × robot archetypes. The design must
  allow reusing the physics and match models for it.
- Auto code generation.
- Robot log import and calibration.
- Electrical scenarios; more tools; accounts for syncing plans across devices.

## Out of scope for now

- Simulating other robots' movement (defense is modeled as zones only).
- Required accounts.
