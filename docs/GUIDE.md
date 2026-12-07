# Getting Started with Claude Code: Robot Design & Simulation Workbench

> **For Claude (read this first).** The person using this file is a high school FIRST Robotics
> Competition (FRC) team member, new to Claude Code and AI agents.
>
> Act as their coach and guide them through this file **one step at a time**:
> - Start by asking which step they're on (or start at Step 0) and what computer they use (Mac or Windows).
> - Explain each step briefly in plain words, do what you can yourself (run checks, create files),
>   and tell them exactly what they must do themselves (install programs, sign in, answer questions).
> - Wait for them to confirm a step worked before moving on. Tick it off in the **Progress** list
>   at the bottom of this file.
> - Teach as you go: when you use a technique from Section 1 (plan mode, `@` files, compaction,
>   sub-agents), say what it is and why in one or two sentences.
> - Never skip the requirements and planning steps (Section 3), even if they ask for code right away;
>   explain why it saves time.
> - Physics must be checked: every simulation gets a hand calculation or comparison (Section 5).
> - Never ask for or store passwords, API keys or personal information in project files.

You will build a robot design workbench: a web page on your own computer that loads robot CAD, the
season's rules and part spec sheets, then runs mechanical and electrical "what if" scenarios and
shows the results as 3D views and charts. Claude Code, an AI coding agent that works inside a folder
on your computer, writes most of the code with you directing it.

Work through it in order. Setup takes an afternoon; a first working version takes a few evenings.

- **You can start before kickoff.** The game and rules arrive in early January, but motors,
  batteries, gearboxes, swerve modules and wiring rules are known now. Build the tool around them,
  then plug the rules in on kickoff day.
- **You are the engineer; Claude is the fast builder.** You decide what to simulate and judge
  whether results make sense. Claude writes, runs and fixes the code.

---

## 1. How to work with an AI agent

Claude does its best work when it knows what you know. Treat it like a very fast new teammate who
just joined: smart, but missing all your context.

### Give it context

- **Say the goal and the why**, not just the task: "We need to know if the battery browns out when
  all four swerve modules accelerate at once, because we lost a match to that last year."
- **Point at files** with `@`: `@specs/neo-vortex.pdf` or `@cad/drivetrain.step`. Claude reads them directly.
- **Paste images.** Screenshots of CAD, a wiring diagram, a whiteboard sketch or an error message.
  Drag them into the terminal or paste with Ctrl+V. A picture of what's wrong beats a paragraph about it.
- **Give numbers and units.** "Robot weighs 120 lb with bumpers, 6.75:1 drive ratio, 4 in wheels"
  is something Claude can compute with; "a normal robot" is not.
- **Say what done looks like.** "Show a chart of battery voltage over a 2-second sprint, with the
  6.8 V brownout line marked."

### Write a good prompt

A strong prompt has four parts:

1. **Goal:** what you want and why.
2. **Context:** files, images, numbers, what you already tried.
3. **Constraints:** "runs offline", "Python 3.12", "don't change the viewer".
4. **Check:** how Claude should prove it works ("add a test", "run it and show me the chart").

Weak: "make a battery sim."

Strong: "Add a battery simulation to the workbench. Model a 12 V FRC battery with about 0.015 ohm
internal resistance plus wiring resistance. Input: a list of motors and their current draw over time
from the drivetrain scenario. Output: a voltage-over-time chart with the 6.8 V brownout line. Add a
test with two motors stalled for 1 second, and show me the chart."

When unsure, ask Claude to ask you: "Before writing code, ask me any questions you need answered."

### Plan mode

Press **Shift+Tab** to switch to plan mode before big changes. Claude researches and writes a plan
without touching files; you read it, correct it, then let it build. Use it for anything bigger than
a small fix.

### Long sessions and compaction

Claude has a limited working memory (its context window). In a long session, Claude Code
automatically **compacts**: it summarizes the conversation so far and keeps going. Details can get
lost in a summary, so:

- **Keep important facts in files, not just in chat.** Decisions, specs and the plan belong in
  Markdown files in the project (below).
- Start a **fresh session per task** with `/clear` when switching topics.
- Before a big change, ask Claude to "update PLAN.md with where we are" so the next session can pick up.
- You can compact on purpose with `/compact` and tell it what to keep: `/compact keep the battery model decisions`.
- `/resume` reopens an earlier session.

### Markdown (.md) files: the project's memory

Markdown is plain text with simple formatting (`#` headings, `-` bullets). Claude reads and writes it
easily, so it's how you give Claude lasting memory:

| File | What goes in it |
| --- | --- |
| `CLAUDE.md` | Rules Claude reads at the start of every session: what the project is, how to run it, coding rules, "always do X" |
| `REQUIREMENTS.md` | What the tool must do and the numbers it must handle |
| `PLAN.md` | The build plan: phases, what's done, what's next |
| `docs/DECISIONS.md` | Decisions and why ("we use three.js for 3D because...") |

This guide is itself one of these files: keep it in the project folder (for example as
`docs/GUIDE.md`) and start a session with "Read @docs/GUIDE.md and guide me through the next step."

### Keep CLAUDE.md up to date

Run `/init` once in a new project and Claude drafts a `CLAUDE.md`. Then keep it current:

- When you correct Claude twice about the same thing, add it as a rule: "Units are SI inside the
  code; show inches and pounds only in the UI."
- Keep it short (one page). Point to other files for detail.
- At the end of a work session, ask: "Update CLAUDE.md with anything a new session needs to know."

### Create a skill for repeated jobs

A **skill** is a saved set of instructions for a task you repeat, like "add a new component from a
spec sheet". It lives in `.claude/skills/<name>/SKILL.md`: a short description at the top (so Claude
knows when to use it), then the steps. Example uses here:

- **add-component:** read a PDF spec sheet, pull out stall torque, free speed, stall current and
  free current, add it to the parts library, and add a test.
- **run-scenario:** run a named scenario and save the charts to `results/`.

The easiest way to make one: after doing a task well with Claude, say "Turn what we just did into a
skill called add-component."

---

## 2. Set up your computer

You need four things: a Claude account, Claude Code, Python, and a project folder. Commands go in the
**Terminal** app on a Mac, or **PowerShell** on Windows. If any step fails, copy the error into Claude
(claude.ai works fine before Claude Code is installed) and ask what to do.

1. **Get a Claude account.** Claude Code needs a paid plan (Pro or higher) or an API account. Ask
   whoever is paying before you sign up.
2. **Install Claude Code.**
    - Mac: `curl -fsSL https://claude.ai/install.sh | bash`
    - Windows (PowerShell): `irm https://claude.ai/install.ps1 | iex`
    - Check it: `claude --version`. Current install steps are always at
      <https://docs.claude.com/en/docs/claude-code/setup>.
3. **Install Python 3.12 or newer** from <https://www.python.org/downloads/>. On Windows, tick
   **"Add python.exe to PATH"** in the installer. Check it: `python3 --version` (Mac) or
   `python --version` (Windows).
4. **Make the project folder** and open it:
    - `mkdir ~/robot-workbench` then `cd ~/robot-workbench`
    - Inside it, make folders for your inputs: `cad/`, `specs/`, `rules/`, `results/`, `docs/`.
    - Copy this guide into `docs/GUIDE.md`.
5. **Create a Python virtual environment** (a private set of libraries for this project):
    - Mac: `python3 -m venv .venv` then `source .venv/bin/activate`
    - Windows: `python -m venv .venv` then `.venv\Scripts\activate`
    - Run the activate command each time you open a new terminal for this project.
6. **Install the starter libraries:**
    - `pip install numpy scipy pandas matplotlib trimesh pymupdf fastapi uvicorn pytest`
    - What they're for: math (numpy, scipy), tables (pandas), quick charts (matplotlib), loading and
      measuring 3D meshes (trimesh), reading PDF spec sheets and the game manual (pymupdf), a small
      local web server for the page (fastapi, uvicorn), and tests (pytest).
    - Claude will suggest more as the plan firms up (for example a STEP-file converter or a physics
      engine). Let it add them to a `requirements.txt` so the setup can be repeated on another computer.
7. **Install Git** (version history, so you can undo anything): <https://git-scm.com/downloads>, then
   `git init` in the project folder. Ask Claude to commit after each working step.
8. **Start Claude Code** in the folder: `claude`. Sign in when asked, then run `/init`.

First test: ask Claude "Check my setup: Python version, the virtual environment, and that every
library imports. Fix anything missing." It will run the checks itself.

**A code editor helps but isn't required.** VS Code (<https://code.visualstudio.com/>) is free and has
a Claude Code extension, so you can see files change as Claude works.

---

## 3. Start the project the right way

The biggest mistake with AI agents is asking for code before the requirements are clear. An hour
spent on requirements and a plan saves days of rework. Follow these steps in order.

1. **Write the requirements first, yourself.** Make `REQUIREMENTS.md` with: who uses the tool (you,
   your team), what goes in (CAD formats, PDFs, rules), what comes out (charts, 3D views, pass/fail
   checks), the scenarios you care about most, and what's out of scope. Rough bullets are fine.
   Section 5 has a starting list.
2. **Have Claude interview you.** "Read @REQUIREMENTS.md. Ask me questions until the requirements are
   complete and testable. Then rewrite the file." Answer honestly, including "I don't know yet" (the
   game rules, for now).
3. **Ask for an architecture, not code.** In plan mode: "Propose an architecture: the parts of the
   system, the data format for robots, parts and scenarios, and the libraries you'd use. Give two
   options with trade-offs and a recommendation." Save the choice in `docs/ARCHITECTURE.md`.
4. **Get a phased plan.** "Write PLAN.md: small phases, each ending in something I can run and see.
   Mark what can be built before kickoff." Each phase should take one or two sessions.
5. **Build one phase at a time.** Start each session with "Read @PLAN.md and do the next phase." End
   it with "Run the tests, commit, and update PLAN.md."
6. **Check results against reality.** For every simulation, compare against a hand calculation or a
   known calculator before trusting it (Section 5 lists some).

### An opening prompt you can adapt

```markdown
I'm on a FIRST Robotics Competition team. I want a local web page (runs on my
laptop, works offline at competitions) that:
- loads robot CAD (STEP/STL from Onshape or SolidWorks) and shows it in 3D,
  with mass, center of gravity and frame size;
- keeps a library of parts (motors, gearboxes, swerve modules, battery,
  breakers, wires) built from PDF spec sheets and data files;
- loads the season's game manual (PDF) after kickoff and pulls out the robot
  limits (size, weight, power rules) as checks;
- runs mechanical and electrical scenarios and shows results as charts and
  3D overlays.
Before writing any code: read @REQUIREMENTS.md, ask me questions until the
requirements are complete, then propose an architecture with options and a
phased plan. Use plan mode. Units: SI inside the code.
```

---

## 4. Use sub-agents to raise quality

Claude Code can start **sub-agents**: separate helpers with fresh context that do one job and report
back. They don't share the main session's assumptions, which makes them good critics. You just ask
for them in plain words.

**Parallel research.** "Use three sub-agents in parallel: one finds how to load STEP files in a
browser, one compares physics libraries for Python, one lists common FRC motor specs with sources.
Summarize what they find."

**Adversarial review: make them argue.** An agent that wrote the code tends to defend it. A fresh one
told to attack it finds real problems:

- **The skeptic:** "Start a sub-agent to review the battery model as a skeptical electrical engineer.
  Its job is to find what's physically wrong or missing. Don't let it see my explanation, only the
  code and the results."
- **Red team vs. blue team:** "One sub-agent argues our drivetrain sim overestimates acceleration;
  another argues it underestimates. Then judge who is right using the numbers."
- **The rules lawyer (after kickoff):** "A sub-agent reads the game manual and tries to find any rule
  our robot design breaks. Cite the rule number for each."
- **The new user:** "A sub-agent tries to use the workbench from the README only, and reports every
  place it got stuck."

**Independent checking.** "Have a sub-agent compute the drivetrain's top speed by hand from the motor
curve and gear ratio, without looking at our code. Compare it to the simulation." If the two
disagree, one of them has a bug.

**Tips:**

- Give a reviewer a clear role and a standard: "Would a mentor who's an engineer sign off on this?"
- Ask for findings ranked by severity, each with evidence.
- You decide what to fix. Reviewers are sometimes wrong too; ask Claude to check a finding before acting on it.
- Sub-agents use more of your plan's usage. Save the adversarial reviews for things that matter: the
  physics models, rule checks, and anything you'll show the team.

---

## 5. The robot workbench

The workbench has four parts: inputs you load, a robot model built from them, scenarios that run on
the model, and results you can see. Everything before kickoff uses parts and limits already known;
the game manual plugs in on kickoff day.

```text
  LOAD                  MODEL                SIMULATE              SEE
  CAD layouts      ─┐
  Sub-assemblies   ─┼─▶ Robot model     ──▶  Mechanical       ──▶  3D view
                    │   (mass, CG, frame) ─▶  Electrical       ──▶  Charts
  Spec sheets      ───▶ Parts library ─▲
  Game manual      ───▶ Rule limits     ──▶  Rule checks      ──▶  Pass / fail list
  (after kickoff)                                                  (with rule numbers)
```

Parts feed the robot model, the model feeds every scenario, and the game manual adds rule checks
from kickoff on.

### What it loads

| Input | Typical source | What the tool pulls out |
| --- | --- | --- |
| Robot layouts (CAD) | Onshape or SolidWorks export: STEP for exact geometry, STL or glTF for display | Frame size, mass and center of gravity (with material densities or a mass you enter), mechanism positions |
| Sub-assemblies | CAD of a swerve module, elevator, arm, intake | Same as above, swappable between layouts |
| Spec sheets | Vendor PDFs and data tables for motors, gearboxes, battery, breakers, wire | Free speed, stall torque, stall and free current, ratios, resistance, weight |
| Game rules (from kickoff) | The game manual PDF | Robot limits: size, weight, height, power and wiring rules, as automatic checks |
| Scenarios | Files you write (or ask Claude to write) in plain YAML or JSON | Which robot, which mechanisms run, for how long, and what to measure |

Keep every input as a file in the project (`cad/`, `specs/`, `rules/`, `scenarios/`), never only in
chat. Store each part as a small data file with its numbers and a link to the spec sheet it came from.

### Scenarios worth building first

**Mechanical**

- **Drivetrain sprint:** time to cross the field, top speed and acceleration for a given motor, gear
  ratio, wheel size and robot weight.
- **Arm or elevator move:** time to reach a height, torque needed to hold it, and whether the motor
  overheats when holding.
- **Center of gravity and tipping:** how far the robot can tilt or how hard it can brake with an
  elevator raised before it tips.
- **Layout comparison:** load two CAD layouts and compare weight, CG height, frame perimeter and the
  scenario results side by side.

**Electrical** (your area this year)

- **Battery sag and brownout:** battery voltage while several motors accelerate at once, against the
  roboRIO brownout threshold. This is the scenario most teams discover the hard way.
- **Breaker and wire check:** current through each branch over a scenario, against the breaker
  rating and the wire gauge's voltage drop and heating.
- **Match energy budget:** charge used over a 2.5-minute match profile, and voltage at the end.
- **Current limits:** how a per-motor current limit trades speed for no brownouts.

### Build it in phases

1. **Viewer (before kickoff):** load an STL or glTF in the browser, orbit and measure. Then STEP
   files, through a converter Claude sets up.
2. **Parts library (before kickoff):** add motors, gearboxes, battery and wire from spec sheets, each
   with a test against its sheet. Make this a skill (Section 1).
3. **First scenarios (before kickoff):** drivetrain sprint and battery sag, each with a chart and a
   hand-calculation check.
4. **Robot model:** combine a CAD layout with parts into one robot file; show mass, CG and frame size in 3D.
5. **Rules (kickoff day):** load the game manual, extract the robot limits into a checklist with rule
   numbers, and flag any layout that breaks one. Use the rules-lawyer review from Section 4.
6. **Season mode:** compare layouts, run scenarios for the actual game tasks, export a one-page
   summary for team meetings.

### Check your physics against known tools

FRC already has trusted calculators. Use them to catch bugs, not as replacements:

- ReCalc (<https://www.reca.lc/>) covers drivetrain, arm, elevator, flywheel and linear mechanism
  calculations for FRC motors.
- WPILib (<https://docs.wpilib.org/>) includes physics simulation classes for drivetrains, arms and
  elevators, plus battery sag modeling.
- Your team's mentors and last year's robot: measured lap times and voltage logs are the best test
  data you have.

If your workbench and one of these disagree by more than about 10%, have a sub-agent find out why
before you trust either.

### Starter prompts for this project

- "Read @specs/ and build a parts library: one JSON file per motor with free speed, stall torque,
  stall current, free current and the source PDF. Add a test per motor that checks the numbers
  against the PDF text."
- "Add a drivetrain sprint scenario. Inputs: robot mass, motor, count, gear ratio, wheel diameter,
  current limit. Show distance, speed and battery voltage over time on one page. Compare top speed
  with a hand calculation."
- "Load @cad/layout-a.step and @cad/layout-b.step. Show both in 3D side by side with mass, CG and
  frame perimeter, and highlight the differences."
- "(Kickoff) Read @rules/game-manual.pdf. Extract every robot construction rule with a number or
  limit into rules/limits.json with rule IDs. Then check all layouts against it and list violations."

---

## 6. Cheat sheet

| Do this | How |
| --- | --- |
| Start Claude in your project | `cd ~/robot-workbench`, activate `.venv`, then `claude` |
| Plan before a big change | Shift+Tab into plan mode |
| Point at a file | `@path/to/file` in your message |
| Show a picture | Drag it in, or paste with Ctrl+V |
| Stop Claude mid-task | Esc (press twice to go back to an earlier message) |
| New topic, clean slate | `/clear` |
| Shrink a long session | `/compact` plus what to keep |
| Reopen an earlier session | `/resume` |
| Draft or refresh project rules | `/init`, then edit `CLAUDE.md` |
| See every command | `/help` |

### Habits that pay off

- One task per session; write decisions into files before you stop.
- Ask Claude to run and test what it builds, and to show you the result.
- Commit to Git after every working step, so any mistake is one undo away.
- Read what Claude changed before you accept big edits. Ask "explain this like I'm new to it"
  whenever something is unclear: it's a great way to learn the physics and the code.

### When things go wrong

- **It's going in circles:** stop it (Esc), say what's wrong in one sentence, and ask for a different
  approach. Or `/clear` and start the task again with a better prompt.
- **It forgot something important:** it got lost in compaction. Put the fact in `CLAUDE.md` or the plan file.
- **Results look wrong:** ask for a hand calculation and a sub-agent review (Section 4) before changing code.
- **Setup errors:** paste the full error message and ask Claude to fix it; it can run commands to check.

Never put passwords, API keys or personal information in prompts or project files.

---

## Progress

Claude: tick these off as each one is confirmed working, and add the date.

- [ ] Step 0: Read Section 1 together; try a first prompt with an `@` file and an image
- [x] Step 1: Claude account ready (2026-12-06)
- [x] Step 2: Claude Code installed (`claude --version` works) (2026-12-06)
- [x] Step 3: Python 3.12+ installed (2026-12-06)
- [x] Step 4: Project folder with `cad/`, `specs/`, `rules/`, `results/`, `docs/` (this guide in `docs/GUIDE.md`) (2026-12-06)
- [x] Step 5: Virtual environment created and activated (2026-12-06)
- [x] Step 6: Starter libraries installed and checked; `requirements.txt` written (2026-12-06)
- [x] Step 7: Git installed; first commit (2026-12-06)
- [x] Step 8: `/init` run; `CLAUDE.md` reviewed (2026-12-06)
- [x] Step 9: `REQUIREMENTS.md` written and refined through Claude's interview (2026-12-06)
- [ ] Step 10: Architecture chosen (`docs/ARCHITECTURE.md`)
- [x] Step 11: `PLAN.md` written with phases (2026-12-06)
- [x] Phase 1: 3D viewer (2026-12-06: 2026 field in 2D and 3D; PLAN.md Phase 1)
- [x] Phase 2: Parts library (and the add-component skill) (2026-12-06; PLAN.md Phase 3)
- [x] Drawing tools and motion profile (2026-12-06; PLAN.md Phases 4 and 5, Phase 5 waiting on MoSim/BLine checks)
- [x] GitHub: public repository, privacy checks, first push (2026-12-06; docs/GITHUB.md)
- [x] Kickoff rehearsal: field import from CAD for 2023–2025, Kickoff page (2026-12-06; PLAN.md Phase 2)
- [ ] Phase 3: Drivetrain sprint and battery sag scenarios, each checked by hand and against ReCalc or WPILib
- [ ] Phase 4: Robot model (mass, CG, frame size in 3D)
- [ ] Phase 5: Kickoff: game manual loaded, rule checks working, rules-lawyer review done
- [ ] Phase 6: Season mode: layout comparisons and one-page summaries
