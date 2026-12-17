# 5924 Simulator — Project Plan (draft 3, approved)

Status: **approved; implementation started 2026-12-06.** Draft 3 returns to the local Python
server (draft 1) and keeps the other review-2 additions.

Requirements: `REQUIREMENTS.md`. How we work: `docs/GUIDE.md`. Expert helpers: §9.

---

## 1. The big picture

5924 Simulator is a web page you open in your browser. A small Python program on your Mac (the
**server**) runs the physics and sends the page its files. Phones are not a target (decided in
review 2). Teammates run it on their own Mac or PC with one start command, or open your laptop's
address on the shop Wi-Fi.

```text
  BROWSER (Mac / PC)                                 THE SERVER (Python, on your Mac)
 ┌──────────────────────────────────────────┐    ┌───────────────────────────────────┐
 │  Field window (2D ⇄ 3D)   │ Robot specs  │    │  Physics engine                   │
 │   - draw paths (2D)       │  window      │◀──▶│   motor + swerve + battery models │
 │   - paths painted in 3D   ├──────────────┤    │   fastest-motion profile          │
 │   - robot playback        │ Data window  │    │   tipping, slip, energy           │
 │  Toolbar                  │  charts      │    │  Field + rules loader, plan saving│
 └──────────────────────────────────────────┘    └───────────────────────────────────┘
                                                          ▲            ▲
                                            data files ───┘            └─── kickoff tools
                                            parts/  seasons/  plans/        (CAD import,
                                                                             manual reading)
```

When you change a path or a robot setting, the page sends the plan to the server, which
simulates it in a few hundredths of a second and sends back the results. No reload, and the
drawing stays put.

**Why this split:** the physics in Python can be tested with hand calculations, and the same
code can later run the **1000-match kickoff simulation** (kept in mind, not built yet). The
browser only draws.

**Plans are never lost:** the server saves every plan to `plans/` as a `.json` file as you work
(auto-save), so closing the browser or restarting the server keeps them. Plans can be exported,
and you can send the file to a teammate.

## 2. Technology choices

| Part | Choice | Why |
| --- | --- | --- |
| Server | Python + **FastAPI** | Simple; the physics stays in Python |
| 3D and 2D views | **three.js**, one scene, two cameras | The 2D view is the field seen straight down with a flat camera, so paths, robot and field line up in both views; the toggle animates like Maps |
| Page code | Plain JavaScript modules, no build tools | No Node.js or compiler needed; three.js is copied into the project so it works offline |
| Charts | Our own small canvas drawing code (`web/js/charts_view.js`), no library | Works offline; matches the site's look. Changed from "a small chart library" in Phase 6.4 because two line charts didn't need one |
| Physics | Python package `sim/` with no web code in it | Testable with pytest; reusable for batch simulations |
| Saving | JSON files in `plans/`, auto-saved by the server | Survives closing the browser; easy to share |
| Field from CAD | STEP (official), glTF/GLB, STL, OBJ → import tool → simplified `.glb` + `field.json` | |
| Version history | Git (installed); GitHub later (decision D) | |

**Portability:** code targets **Python 3.12+**. `start.command` (Mac) and `start.bat` (Windows)
create the environment if needed and start the server.

## 3. Screens

Field window large, robot specs and data windows docked beside it; resizable and collapsible.
Works on laptop and desktop screens (and a tablet browser on the same Wi-Fi as a bonus, not a goal).

## 4. Robot setup with smart defaults

You shouldn't have to know every number to start. The robot specs window starts from
**defaults based on past seasons** and only asks for what really changes between robots.

| Input | Default | Notes |
| --- | --- | --- |
| Swerve module | **SDS MK5n** (5924's plan for 2027) | Also MK4i, MK4n, WCP Swerve X2 family, and "custom" |
| Drive ratio | The module's most common ratio | Dropdown lists only that module's real ratios |
| Drive motor | Kraken X60 | Team uses the Kraken ecosystem; changeable under "Advanced" |
| Steer motor | Module's standard option | **Correction:** the module alone doesn't decide it. SDS lists both X44 and X60 as steering options for the MK5 family, so it's a variant choice with a default (5924 uses X44, confirmed) |
| Wheel diameter, tread grip | The module's stock wheel and typical tread | From the module's spec sheet |
| Bumper thickness, frame size limits | From the most recent game's rules | Updated automatically from the rules file at kickoff |
| Weight | Typical competition weight (robot + battery + bumpers) | Max allowed comes from the rules file |
| Current limits | Typical team values | Under "Advanced" |
| **Robot height / CG** | **Pick a profile:** Short (like 1690 Orbit, 2024), Medium (like 1114 Simbotics, 2026), Tall/top-heavy (like many 2025 elevator robots) | Each profile has an estimated center-of-gravity height; you can type an exact one. Later: a CG that changes during the match (e.g. elevator up while driving to score) |

Every default comes from a data file with its source, so it's easy to check and update.

## 5. How the physics works

Checked against hand calculations, ReCalc, Choreo/PathPlanner, WPILib, **MoSim** (§5.6), and
your robot's real data.

### 5.1 From specs to limits

- **Top speed:** motor free speed ÷ gear ratio × wheel circumference, reduced for friction and
  battery voltage (real robots reach roughly 80–90% of "theoretical").
- **Max acceleration from the motors:** torque × ratio ÷ wheel radius × 4 ÷ mass. Torque drops as
  speed rises; current limits cap it.
- **Max acceleration from grip (traction):** about μ × g. Grip is shared between speeding up,
  braking and turning (the "friction circle").
- **Tipping limit:** the robot tips when acceleration × CG height > g × (half the wheelbase),
  checked front-back and side-to-side.

The lowest limit wins, and the data window says which one it is ("traction-limited").

### 5.2 Fastest way along a path

Forward pass (accelerate as hard as allowed) + backward pass (brake as hard as allowed). Where
they cross is **the point to stop accelerating and start braking**, marked on the path. Curves
limit speed (speed² ÷ radius uses grip). A **stop** waypoint forces speed 0; a **Reach** waypoint
lets the speed flow through. **Speed modes** cap top speed and color the path. Spinning while
driving uses some of each module's wheel speed, so it's modeled too.

### 5.3 Scrubbing along the path and setting heading (your 3.2)

- **Drag along the path:** grab the ghost robot (or the timeline slider under the field) and slide
  it along the drawn line. It shows exactly where the robot is, its speed and its heading at that
  moment, in both views.
- **Set the heading at any point:** at any spot on the path, drag the ghost robot's rotation ring
  to set which way it should face there. That adds a **heading point** without breaking the path
  into a new segment. The physics plans the rotation between heading points. (This is how
  Choreo and PathPlanner do it, so teams already know it.)

### 5.4 Gray areas, field features, climbs and defense

- **Gray areas:** wherever the robot's center can't go because its corners would hit something,
  drawn for the heading set at that point. Every path is checked step by step, and collisions
  show red.
- **Height-limited passages** (like the 2026 trench): grayed out only if your robot is too tall.
- **Bumps and ramps (your 3.4), honestly:** yes, they really slow robots, but not because of the
  slope's gravity, which is small. Robots slow down to stay in control, wheels briefly lose
  contact (losing traction), and fast crossings can bounce or tip a tall robot. We model each
  bump as a **maximum safe crossing speed**, lowered for tall robots, plus the extra time to
  slow down and speed back up. The safe speeds start as estimates and get **calibrated** with
  MoSim and your team's real data, rather than being made up. A full suspension simulation is
  not planned (it would be slow and not more accurate without real measurements).
- **Climbs (your 2.0):** yes. The field file includes climb structures (position, levels, which
  side to approach from). In match mode, a climb is an **action** at the end of a path: drive to
  the climb's approach point, then a climb time per level (you enter it, or it comes from a
  robot archetype). The drive sim doesn't simulate climbing mechanics themselves.
- **Defense zones (new):** a drawing tool for areas where you expect defense. Each zone has
  settings: a speed cap, an extra delay, and later a chance of contact. Paths through the zone
  get slower, and the data window shows how much defense costs you per cycle.

### 5.5 Energy, battery and other metrics

- Battery: V = V₀ − I × R (internal resistance ~0.015 Ω plus wiring). Current, energy (Wh) per path
  and per cycle, lowest voltage, and a brownout warning. **[check]** The 2027 control system
  (SystemCore) may use a different brownout voltage; confirm at kickoff.
- **Adding metrics is easy by design:** each metric (time, top speed, energy, tipping margin,
  slip...) is one small file that says what it measures and how to show it (number, chart or
  warning). Adding a metric means adding one file. There will be an `add-metric` skill so
  Claude does it the same way every time.

### 5.6 How we prove it's right

| Check | Compared against |
| --- | --- |
| Straight sprint: time, top speed | Hand calculation + ReCalc |
| Accel/brake profile | Hand calculation (trapezoid speed profile) |
| Curved path time | Choreo / PathPlanner on the same path |
| Tipping limit | Hand calculation per CG profile |
| Battery sag | WPILib battery model |
| **Whole-path times, bump crossings** | **MoSim** (see below) |
| Real robot | Your robot's logs (when you add them) |

**About MoSim.** I looked at what's on your Mac: MoSim is a Unity game by Green Machine Studios,
and you have several versions (Steam, itch.io, and v4.0.0 PreRelease 2 in Downloads). Its physics
code is compiled into the game. I didn't find an open-source license, and its developers
haven't published the source; on its itch.io page they point people only to a separate open
project (MoSimBuilder, shared on their Discord). **I won't decompile it**, because that's their
work and taking their code apart without permission isn't OK. Two good ways to use it instead:

1. **Use MoSim as a benchmark.** Drive the same paths in MoSim (a straight sprint, a curve, a
   bump crossing) with a 2025/2026 robot similar to the one in our simulator, time them, and
   compare. Calibrate the bump crossing speeds this way. You do the driving; we write down the
   numbers in `docs/VALIDATION.md`.
2. **Ask the MoSim developers.** Through their Discord or itch.io, ask how they model swerve
   traction, bumps and robot weight, or whether they'd share parameters. FRC developers are
   often happy to help another team. Claude can draft the message for you.

### 5.7 Real robot data (your answer 6)

The physics doesn't need it, but there will be a **data import adapter**: a single place that
reads robot logs (WPILib `.wpilog` or a CSV export) and turns them into "what really happened"
for a path. When you add the files later, it compares real vs. simulated speed and
voltage, and suggests calibration values. Nothing else depends on it.

## 6. Kickoff day

### 6.1 The kickoff guide lives on the site

The site gets a **Kickoff** page with the step-by-step runbook as a checklist: links to the FIRST
pages, the commands to run, what "done" looks like, and how long each step took in practice.
Checkboxes remember your progress. It's written from the Phase 2 rehearsal, so it's tested.

### 6.2 Field CAD: which files work (your 2.0)

The import tool accepts **STEP** (`.step`/`.stp`), **glTF/GLB**, **STL** and **OBJ**, not only glTF.

- FIRST publishes the official field as **STEP files and Onshape documents** on its
  [playing field page](https://www.firstinspires.org/resources/library/frc/playing-field).
  For 2026 that's a full-field STEP, a per-element STEP for each field element (BUMP, DEPOT, HUB,
  OUTPOST, TOWER, TRENCH), PDF dimension drawings, and a field photo album.
- **Plan: use the STEP files directly** (download link, no Onshape export needed). Onshape glTF
  export is the backup. STEP needs one more Python library (a STEP reader); we'll add it in Phase 2.
- The PDF **dimension drawings** are used to check the imported shapes (e.g. the field length is
  within 1 cm of the drawing).
- The full-field STEP is large, so the tool simplifies it into a small web file the browser can
  load quickly.

You mentioned examples of the kickoff files, but none came through with your message. Paste them
again or drop them into `rules/` or `cad/`.

### 6.3 Steps

1. **Waiting for kickoff:** a scheduled check watches FIRST's season materials page and tells you
   when the 2027 files are posted.
2. **Field (target ~1 hour):** download the STEP + drawings → run `import_field` → review the
   detected walls, obstacles, bumps, passages and climbs on the overlay → fix → save.
3. **Manual (target a few hours, with Claude):** extract driving rules, match timing, zones, robot
   limits, game piece positions and climb rules into `driving_rules.json`, each with its rule
   number. The rules-lawyer agent (§9) checks it.
4. **Share** the new season folder with teammates (Git pull, or copy the folder).
5. **After kickoff:** a regular check of the official Q&A and manual updates; rule changes get
   applied with the Q&A number noted.

## 7. Phases

Kickoff is in early January (~4–5 weeks). **★ = goal before kickoff.** Sizes are in evening
sessions.

### Phase 0 — Foundations ★ (2 sessions, no app code) — mostly done 2026-12-06
- Git ✅ installed 2026-12-06. GitHub ✅ public repository, first push 2026-12-06 (`docs/GITHUB.md`).
- Download the 2024, 2025 and 2026 game manuals and 2026 field files into `rules/past/` and `cad/2026/`.
- **Past games study** → `docs/PAST_GAMES.md`: field sizes, auto/match length, robot limits,
  bumpers, obstacle types (bumps, trenches, stages), climbs, zones, game pieces, driving penalties,
  plus the default values for §4.
- Design the data file formats (field, rules, robot, plan, parts, metric) → `docs/ARCHITECTURE.md`.
  **Architect** and **rules-lawyer** agents review them against all three past games.
- **Done when:** you've read and agreed to `PAST_GAMES.md` and the formats.
- Status: manuals downloaded; `docs/PAST_GAMES.md` and `docs/FIELD_2026_GEOMETRY.md` written by
  the rules-lawyer agent. **Still to do:** your review of PAST_GAMES.md, and `docs/ARCHITECTURE.md`
  (field format v1 is in use; robot/plan/parts formats come with Phases 3-4).

### Phase 1 — Skeleton site ★ (2 sessions) — ✅ done 2026-12-06
- Server starts with one command; page at `http://localhost:8000`; works with no internet.
- Three-window layout (field, robot specs, data), resizable and collapsible.
- Simple 2026 field from a hand-made field file; **2D ⇄ 3D toggle**.
- **Done when:** you can toggle views and orbit in 3D, and a teammate can start it from the README.

### Phase 2 — Real field from CAD ★ (2 sessions) — ✅ done 2026-12-06
- `import_field` from GLB (Onshape export; STEP would need an extra library). Checked on 2026:
  matches the hand-built field (>95% of blocked area, TRENCH clearance to 1 mm). Rehearsal game: 2023.
- Walls, obstacles, bump, trench, climb structure detected and reviewed in the overlay.
- Kickoff runbook written and put on the site's **Kickoff** page.
- **Done when:** a full field import from scratch takes under an hour using only the runbook.
  ✅ Rehearsed on 2023, 2024, 2025: 20–30 min from GLB to a reviewed field. Kickoff page at
  `/kickoff.html` (checklist + stopwatches from docs/KICKOFF.md); `field-import` skill. 2026 hand
  field checked against the CAD (TOWER arms corrected; NEUTRAL ZONE 283 vs 240 needs the Q&A).

### Phase 3 — Parts, defaults and robot specs window ★ (2 sessions) — ✅ done 2026-12-06
- Parts files: Kraken X60/X44 (with and without FOC), SDS MK5n/MK4i/MK4n, WCP X2 family, with
  spec sheet sources and a test per part. Create the `add-component` skill.
- Defaults (§4), including the three CG profiles.
- Specs window with live updates; calculated limits shown.
- **Done when:** top speed and acceleration match hand calculations and ReCalc within 10%,
  confirmed by the **physics** and **test** agents.

- **Follow-ups (not blocking):**
  - Compare with an outside calculator. ReCalc has no swerve/drivetrain calculator, and the
    4481 drivetrain calculator didn't take our inputs. Candidates: WPILib's swerve simulation, Choreo's
    time-optimal paths (Phase 5), MoSim benchmark, and the team's robot logs. So far only the
    physics-expert's independent hand calculation confirms the numbers (docs/VALIDATION.md).
  - Get true SDS sourcing for MK5n/MK4i/MK4n (ratios, steering, wheel, wheel inset). Current
    values are "secondary" (team-checked search summaries); read them on SDS's own pages or PDFs
    and mark them `verified: true`.

### Phase 4 — Drawing tools ★ (3 sessions) — ✅ done 2026-12-06 (ux-reviewer fixes in)
- Straight, curve, waypoint settings (Stop/Reach, speed mode), heading points via the rotation
  ring, **drag-along-path scrubbing**, defense zones, delete, undo/redo.
- Paths painted on the 3D field.
- Gray areas and collision warnings.
- Auto-save to `plans/`, export/import.
- **Done when:** you can draw a 3-segment path with a curve, a stop and a heading change, close the
  browser, reopen it, and find it still there.

### Phase 5 — Physics engine ★ (3 sessions) — engine + physics review done 2026-12-06; waiting on MoSim recordings and a curved-path reference
- Fastest-motion profile with all limits, bumps, defense zones and rotation.
- Accel/brake points on the path; **Play** button with real-time and slow motion.
- All §5.6 checks pass; MoSim benchmark recorded; skeptic review done.
- **Done when:** a sprint, a curved path and a bump crossing match the references within 10%.

### Phase 6 — Data window ★ (1–2 sessions)
- Metric system (one file per metric) + the `add-metric` skill.
- Battery model: then lower/remove `speed_efficiency` so voltage loss isn't counted twice
  (physics review, docs/VALIDATION.md).
- First metrics: time, top speed, speed chart, limiting factor, tipping margin, wheel slip,
  current, energy, lowest voltage, brownout warning, defense cost.
- **This completes the first version.** First to trim if time runs short: defense zones and
  pop-out windows move after kickoff.

### Phase 7 — Kickoff day (~1 day)
- Follow the runbook: 2027 field, rules file, rules-lawyer review, publish.

### Phase 8 — Cycles and match modes (after kickoff, 3 sessions)
- ✅ Cycle tool (loop + repeat count), built early on request (2026-12-06): `cycle: {repeat}` in the
  plan format, unrolled by `sim/path.expand_cycle`; lap times in Charts & data.
- ✅ Loops that continue (2026-12-10): `cycle.loop_points`, plan format_version 2; after the laps
  the robot drives on from the loop's start (architect review: format, edge cases, tests).
- ✅ Auto mode (2026-12-16): actions at points with seconds (plan format_version 3), the game's auto rules and points
  (`match_rules.json`), time limit, laps that fit, Auto box (`sim/auto.py`).
- Full match mode with endgame/climb actions, game piece mode.
- Built as reusable "match model" pieces so the 1000-match simulation can use them later.

### Later (ideas list)
- **1000-match kickoff simulation** (low/medium/high play × robot archetypes).
- Auto code export in PathPlanner/Choreo format.
- Robot log import and automatic calibration (§5.7).
- **Match video analysis** (user's idea, 2026-12-16; starts only after the remaining stages): follow robots in event
  livestreams, (1) for scouting and (2) to check the simulator against real driving: speeds, accelerations, cycle times,
  seconds per action. Needs its own requirements → architecture → plan. Match mode should keep cycles and actions in a
  form that measured ones can fill in too. To settle first: which videos we may use, and how accurate positions from
  video are (test with our own robot, whose logs give the true answer). Video can't show currents, weight or gearing.
  Starting point: Team 2102's **Parallax** (the user's inspiration) already tracks all six robots from event video and exports
  JSON: [post](https://www.chiefdelphi.com/t/2102-build-thread-2026-2027-open-alliance/521559/79),
  [results](https://parallax.team2102.org), [code](https://github.com/Paradox2102/frc-vision-scorer) (AGPL-3.0: copying its
  code into ours would put our project under that license too; check before reusing any). First question then: use or
  work with Parallax, or build our own?
- Electrical scenarios; more tools on the site; accounts for syncing plans across devices.

## 8. Risks

| Risk | Plan |
| --- | --- |
| 2027 field has something our formats can't describe | Past-games study; extendable formats; architect review |
| Full field too heavy for the browser | Import tool simplifies the model; 2D view uses a flat image |
| Physics looks right but isn't | §5.6 checks, physics and test agents, MoSim benchmark, real data |
| Bump/defense effects are guesses | Clearly labeled "estimate" in the UI until calibrated |
| Too much before kickoff | Phases ordered by value; trim list in Phase 6 |
| Plans lost | Server auto-saves every change to `plans/`; Git history |
| Learning to code at the same time | Claude explains every change; you test each phase yourself |

## 9. Expert sub-agents

A **sub-agent** is a separate Claude helper that starts with a fresh mind, does one job, and
reports back. It doesn't share the main session's assumptions, so it catches mistakes the main
session would defend. Each one below has a **persona** (who it acts as) and a **skill** (its
expert checklist), stored in `.claude/agents/` and `.claude/skills/`.

| Agent | Persona | Used when | Skill |
| --- | --- | --- | --- |
| `architect` | Senior software architect | Designing formats and structure; reviewing a phase plan before building | `architecture-review` |
| `physics-expert` | FRC mechanical engineer / vehicle dynamics expert | Writing or reviewing any physics; hand calculations | `frc-physics` |
| `test-engineer` | QA engineer who distrusts results until proven | Writing tests; independent checks against ReCalc/WPILib/MoSim | `physics-validation` |
| `rules-lawyer` | FRC head referee and robot inspector | Past-games study; kickoff manual extraction; Q&A updates | `rules-extraction` |
| `ux-reviewer` | Drive coach and new-user tester | End of each phase: tries the site like a teammate would | `ux-review` |

You can ask for any of them in plain words, e.g. "Have the physics-expert review the bump
model," or "Ask the test-engineer to check top speed against ReCalc without reading our code."
Sub-agents use more of your plan's usage, so we save them for decisions and reviews that matter.

## 10. Decisions

- **A.** ✅ Local Python server (draft 1 design); phones not required.
- **B.** ✅ 5924's MK5n steer motor is the **Kraken X44** (confirmed 2026-12-06); default for the MK5n.
- **C.** Contact the MoSim developers? (open)
  - 2026-12-06: MoSim publishes its Unity source at github.com/MoSimulator/MoSimulator-Public under the
    "MoSimulator Public Repository License" (Cascade Studios LLP): use and modify **only to create
    custom robots**; reverse engineering forbidden. So we still do **not** read its code to copy
    physics. Its modding docs (docs.mosimulator.com) document no drivetrain parameters (mass,
    ratio, speed), scripted driving routes or logging, so a mod can't yet run automatic tests.
    Plan: benchmark by **screen recordings** of scripted-by-hand scenarios (Phase 5), and ask the
    developers (this decision) whether a drivetrain-tuning or logging API exists.
  - CloSim (justsethhl.itch.io/closim, built on MoSim Builder) says its robots "are not supposed to
    replicate their real-world equivalents": **not used** for physics checks.
  - Best physics reference: the team's own **robot logs** (WPILog/AdvantageKit), then structured
    MoSim recordings (fixed distances, repeated runs), not free play.
- **D.** GitHub account / sharing: later.
- **MoSim:** the Reefscape (2025) build is also a compiled Unity game (`Reefscape.dll`,
  `MoSimCore.dll`, `RobotFramework.dll`) with no license allowing decompiling. Used only as a
  hand-driven benchmark.
