# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## ⚠️ Core rule: privacy (always applies, never skip)

This repository is **public** on GitHub (github.com/wfischer29-ui/frc_sim). Anything committed can
be read by anyone, forever, even after it is deleted in a later commit.

- **Never commit or push personal information** about the user or anyone else: real names, email
  addresses, phone numbers, home or school addresses, age or grade, photos, account IDs other than
  the GitHub username, or computer paths that contain a name (`/Users/<name>/...`).
- **Team information is fine:** team number 5924, Golden Gate Robotics, the GitHub username
  `wfischer29-ui`.
- **Commits** are authored as `wfischer29-ui` with GitHub's private address
  `262215077+wfischer29-ui@users.noreply.github.com` (set in this repo's git config). Never change
  it to a personal email.
- **Personal notes for Claude** go in `CLAUDE.local.md` (gitignored), never in tracked files.
  Other files that must stay local and may hold personal data: add them to `.gitignore` first.
- **Before every commit and push:** check the staged changes (`git diff --cached`) and new files
  for personal information. The local hooks `.git/hooks/pre-commit` and `.git/hooks/pre-push` also
  block known personal details; never bypass them (`--no-verify`). If they're missing (new
  computer), run `sh tools/install_git_hooks.sh` first. Pushing and recovery: `docs/GITHUB.md`.
- **Screenshots, uploaded files and pasted text** can contain personal details: never commit them
  unless the user confirms they're clean.
- If personal information was committed by mistake and not yet pushed, fix the history before
  pushing; if it was pushed, tell the user right away.

## Project

**5924 Simulator** — a website for FRC team 5924 (Golden Gate Robotics). The first tool simulates a
swerve robot driving across the game field. Requirements: `REQUIREMENTS.md`. Plan: `PLAN.md`. How we work: `docs/GUIDE.md`.
Where things stand and what's next: `docs/STATUS.md` (read it when resuming; update it at the end of a session).

Architecture (decided): a local FastAPI server runs the physics (Python package `sim/`) and
serves a plain-JavaScript page (three.js, vendored, no build step). Phones are not a target.
Plan approved 2026-12-06; build phase by phase per `PLAN.md`.

## How to work with the user

- The user is a team member new to Claude Code (personal notes: `CLAUDE.local.md`, not in git). Coach
  as described at the top of `docs/GUIDE.md`: one step at a time, explain techniques briefly, tick off its Progress list.
- The repository is public: never put personal details (names, emails) in tracked files or commits.
- Do not skip requirements → architecture → plan, even if asked for code early.
- Every physics result needs a hand calculation or a comparison with ReCalc / WPILib.
- Units: SI inside the code; inches and pounds only in the UI.

## Expert sub-agents

Skills in `.claude/skills/` include `field-import` (kickoff field from CAD) and `add-metric`. `.claude/agents/` defines `architect`, `physics-expert`, `test-engineer`, `rules-lawyer` and
`ux-reviewer`; each reads its matching skill in `.claude/skills/` first. Use them for reviews and
independent checks (see `PLAN.md` §9), not for routine edits.

## Constraints

- Do not decompile or extract code from MoSim (closed source, no license found). Use it only as a
  benchmark the user drives by hand.

## Code map

- `server/app.py`: FastAPI app. JSON API under `/api/...`; serves `web/` as static files with
  `Cache-Control: no-cache`.
- `web/`: the page. Plain JS modules, no build step; `three` and `three/addons/` resolve via the
  import map in `index.html` to `web/vendor/three/` (vendored three.js 0.187.0, works offline).
  `js/field_view.js` draws the field: one three.js scene in field coordinates (z up); 2D is an
  orthographic camera straight down, 3D a perspective camera with OrbitControls; the toggle
  tweens the perspective camera between overhead and tilted, then swaps cameras.
- `sim/`: physics and data checks, pure Python, SI units. `sim/field.py` validates field files;
  `sim/parts.py` loads/validates `parts/` (cached: restart the server after editing parts);
  `sim/drivetrain.py` turns robot settings (API keys carry units: `_in`, `_lb`) into limits.
- `parts/`: one JSON per motor/module with sources and a `verified` map; `parts/defaults.json`
  holds starting values with a `why` for each. Add parts with the `add-component` skill.
  Never put a spec number in from memory: mark it unverified instead.
- `seasons/<year>/robot_limits.json`: robot rules (rule numbers) used for warnings.
- `web/js/robot_settings.js` (settings window) → POST `/api/robot/limits`
  → `web/js/robot_limits_view.js` (Charts & data window). localStorage keeps only settings the
  user changed (`5924sim.robot.v2`), so changed defaults still reach everyone.
- `web/js/units.js`: Imperial/Metric toggle is display-only. Settings stay in inches/pounds
  (what the API takes) and results come back in SI; convert only in the UI.
- Link options: `?view=3d`, `?look=x,y,distance[,azimuth,tilt]`, `?units=metric`, `?gray=1`, `?season=2023`, `?plan=NAME`, `?theme=light`, `?team=1`. Free drive / Auto is saved in the plan (`mode`).
- Colors: every color is a CSS variable in `web/css/app.css` (dark default, `[data-theme="light"]`,
  `[data-team="on"]` = 5924 red #C4322B highlights and `--frame` outlines). `web/js/theme_boot.js` (plain script in `<head>`)
  applies the saved choice before the page draws; `web/js/theme.js` changes it (⚙ menu) and gives
  canvas/three.js code `cssColor()`. Never hard-code a UI color: add a variable for both modes.
  The ⚙ menu (top bar) also holds the Plan picker, Units, Kickoff and Data to collect.
- Drawing (Phase 4): `web/js/plan_editor.js` holds the plan, tools, undo/redo and auto-save
  (PUT `/api/plans/{name}` → gitignored `plans/`). It draws its own shapes on
  `FieldView.overlay` for instant dragging; the server is the source of truth for samples,
  headings and collisions (`sim/path.py`, `sim/geometry.py`, POST `/api/path/analyze`,
  POST `/api/gray-areas`). Plan format is documented at the top of `sim/path.py`.
  In 2D the left button belongs to the tools; right-drag pans.
- Plan versions: GET/PUT `/api/plans/{name}` return an `ETag`; the page sends it back as `If-Match`
  (`If-None-Match: *` for a new plan) and 412 means another tab changed the plan (`PlanConflict` in
  `sim/plans.py`; `findConflict`, `leavePlan`, `loadNewer`, `keepAsCopy` in `plan_editor.js`). Saves are
  chained on `editor.saving`; always go through `put()` / `remove()` so the version stays right.
- Cycles: a path with `cycle: {repeat, loop_points: m}` starts with a closed loop (waypoints 0..m-1,
  driven `repeat` times) and may continue after it (the exit: waypoints m.., leaving from waypoint 0).
  Plan format_version 2 (`sim/path.upgrade_plan` reads version 1). Segment j does NOT always join
  waypoint j to j+1 on a loop: use `sim/path.segment_ends` / `segmentStart`, `segmentEnd` and
  `servedSegment` in `plan_editor.js`, never index waypoints by segment number. The server unrolls it
  (`sim/path.expand_cycle`, with `segment_lap`) so the normal profile drives every lap; samples get
  `lap` (= repeat on the exit), the response gets `cycle.laps`, `cycle.exit`, `cycle.lap_length_m`.
  Client: Cycle tool (L); Point to point / Curved on the gold ring draws the exit.
- Motion (Phase 5): `sim/profile.py` (forward/backward passes over the path samples) runs inside
  `/api/path/analyze` (`motion` + per-sample `v`, `t`, `phase`, `limit`); `web/js/playback.js` is the
  Play bar (`?t=1.5` opens at 1.5 s). Motion estimates live in `parts/defaults.json` → `motion`.
- Play robot on ramps: `web/js/ground.js` gives the surface height of `bump` elements (their `profile`,
  turned by the live angle of a `tilt` platform) and rests the robot's four wheels on it. Drawing only;
  `sim/profile.py` still uses one safe BUMP speed.
- Battery (Phase 6): `sim/battery.py` (motor stator/supply current, battery sag solved with the
  supply currents); its settings are in `parts/defaults.json` → `robot` (`battery_*`, `supply_*`,
  `other_loads_a`, `brownout_v`).
- Auto mode (Phase 8): `seasons/<year>/match_rules.json` (format at the top of `sim/match_rules.py`; written for blue,
  red is computed; every value has its manual page; `crossing.blue_x` is the tape edge that decides) →
  `sim/auto.py` (time limit, finished / missed actions, points, laps that fit, rule checks) → `auto` in
  `/api/path/analyze` when the request has `auto` → `web/js/auto_view.js` (Auto box). A season without the file
  works with a typed length (`plan.auto_length_s`) and typed points.
- Actions: plan format_version 3, `waypoints[j].actions` (top of `sim/path.py`), edited by `web/js/action_editor.js`
  through `editor.changeActions`; names in `web/js/actions.js`. Actions, turns in place and defense delays are real
  pauses in the samples (`insert_pauses` in `sim/profile.py`: phase "pause", several samples at the same `s`),
  listed in `motion.pauses`. On a loop's first point they also happen before lap 1 unless `at_start` is false.
- Metrics (Phase 6): one file per metric in `sim/metrics/` (format at the top of its `__init__.py`);
  `/api/path/analyze` returns `metrics`; `web/js/plan_summary_view.js` shows them generically. Add
  one with the `add-metric` skill. Chart metrics (`kind: chart`, `{x, y, lines}` naming sample fields)
  are drawn by `web/js/charts_view.js` (plain canvas, no library); the marker follows the Play bar
  (`onPath`/`onTime` hooks in `playback.js`) and clicking a chart seeks.
- Checklist pages: `web/js/kickoff.js` renders a `docs/*.md` file named by the page's
  `<article data-src>`: Kickoff (`docs/KICKOFF.md`) and Data to collect (`web/collect.html`,
  `docs/DATA_TO_COLLECT.md`, the measurements that replace estimates).
- `server/app.py`: the static mount at `/` must stay last, or it swallows API routes.
- Browser test: `tests/test_browser.py` runs `web/tests/plan_editor_test.html` in headless
  Chrome (fake field + fake server); skipped without Chrome.
- `seasons/<year>/field.json`: the field (format_version 1). Element types are listed in both
  `sim/field.py` (ELEMENT_TYPES) and `web/js/field_view.js` (ELEMENT_STYLE): change both together.
  2026 is generated by `tools/build_field_2026.py` from `docs/FIELD_2026_GEOMETRY.md`; edit the
  script, not the JSON.
- Field import (Phase 2): `tools/import_field.py` → `sim/field_import.py` (grid of lowest/highest
  surface per CAD assembly → obstacle / passage / bump drafts) using `sim/glb.py` (plain GLB reader).
  Review decisions live in `seasons/<year>/field_review.json` (re-applied on every import; never
  hand-edit an imported field.json). Runbook: `docs/KICKOFF.md`; procedure: the `field-import` skill. `blocked_map` compares two field files.
- Kickoff page: `web/kickoff.html` + `web/js/kickoff.js` render `docs/KICKOFF.md` (GET `/api/docs/kickoff`)
  as a checklist with stopwatches (localStorage `5924sim.kickoff.v1`).
- Seasons 2023–2025 are imported from CAD (`tools/import_field.py`); 2026 is hand-built.
- Field coordinates: origin at the blue alliance wall / scoring-table guardrail corner, +x toward
  red, +y away from the scoring table (FIRST AprilTag drawing convention).
- Layout follows the user's sketch: `docs/LAYOUT.md`.

## Commands

- Run: `./start.command` (Mac) / `start.bat`, or `.venv/bin/python -m uvicorn server.app:app --reload`
  → http://localhost:8000 (`?view=3d` opens in 3D).
- Tests: `.venv/bin/python -m pytest`; one test: `.venv/bin/python -m pytest tests/test_field_files.py::test_2026_field_matches_drawings`.
- Rebuild 2026 field: `.venv/bin/python tools/build_field_2026.py`.
- Visual check without a person: headless Chrome screenshot, e.g.
  `"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --use-angle=swiftshader --enable-unsafe-swiftshader --window-size=1440,860 --virtual-time-budget=6000 --user-data-dir=<fresh temp dir> --screenshot=<out.png> http://localhost:8000/`

## Folders

`cad/` field and robot CAD · `specs/` part spec sheets · `rules/` game manual and extracted rules ·
`results/` outputs · `docs/` guide and decisions.

## Environment

- Python 3.15 venv at `.venv` (`source .venv/bin/activate`). Packages pinned in `requirements.txt`.
