# Status: where the project stands

A handoff note so work can pick up after a break, a new computer, or a fresh Claude session.
Update it at the end of each working session. Detailed phase plans are in `PLAN.md`.

*Last updated: 2026-12-16.*

## Working now

- **The site:** run `./start.command` (Mac) or `start.bat`, then open http://localhost:8000.
  - Fields: 2023, 2024, 2025 imported from the official CAD; 2026 hand-built from the drawings
    and checked against the CAD.
  - 2D and 3D views, Imperial and Metric units.
  - Drawing tools: Point to point, Curved, Stop / Reach, Zone, Orientation, Speed, **Cycle**
    (loops with laps), Gray areas, undo and redo.
  - Plans are saved automatically to `plans/` (gitignored).
  - Imported fields: an element made of many CAD cells (2025 BARGE: 113) is drawn as one
    see-through block; collisions still use every cell (`displayElements` in `field_view.js`).
  - Play bar stays visible at any window size (status and help have their own row under it) and
    greys out instead of hiding when there is nothing to play.
- **Physics:** a motion profile for every path (`sim/profile.py`), with:
  - Speed caps from the motors, traction, tipping, curves, BUMPs and defense zones.
  - Turning in place, and rounded corners at Reach points.
  - Lap times for loops.
  - Every check is in `docs/VALIDATION.md`.
- **Data to collect** page (`/collect.html`, from `docs/DATA_TO_COLLECT.md`): measurements that
  replace estimates (Battery Beak resistance, current limits, BLine time, MoSim, robot logs...).
- **Battery model** (Phase 6, Steps 6.1–6.2, both reviewed): `sim/battery.py`, `sim/powertrain.py`.
  Battery sag slows the robot; every path sample has voltage and current; brownout warning at full
  throttle (default robot: 6.84 V, just above the 6.75 V brownout: needs real Battery Beak numbers).
- **Kickoff:**
  - Runbook `docs/KICKOFF.md`, also shown as a checklist page at `/kickoff.html`.
  - The `field-import` skill.
  - Rehearsed on three seasons: 20–30 minutes from field CAD to a reviewed field.
- **GitHub:** public at https://github.com/wfischer29-ui/frc_sim, first pushed 2026-12-06 (37
  commits). Pushing, privacy and recovery are covered in `docs/GITHUB.md`.
- **Tests:** `.venv/bin/python -m pytest` (196 passing on 2026-12-16), including a browser test of
  the drawing tools.

- **Colors and the ⚙ menu (2026-12-10):** Dark / Light mode and a 5924 colors switch (team red
  #C4322B instead of gold), in the ⚙ menu with the Plan picker, Kickoff and Data to collect.
  Robot settings has a visible Reset button at its bottom.
- **Loops that continue (2026-12-10):** after a loop's laps the robot can drive on (e.g. 2 cycles,
  then go climb): click the loop's gold ring with Point to point or Curved. Plan format_version 2
  (`cycle.loop_points`); old plans upgrade on load. Designed with the architect; tested in Python
  (laps + exit add up to the hand-checked legs) and in the browser test (drawing, deleting, opening).
  Units moved into the ⚙ menu too.
- **Joining paths (2026-12-10):** with Select, drag a path's start onto another path's end (or an
  end onto a start): it snaps, and they become one path (`findMergeTarget` / `mergePaths` in
  `plan_editor.js`). A path dropped on a loop's end becomes more of its exit.
- **Two-tab warning (2026-12-16):** a save based on an older version of a plan is refused, and a
  yellow box above the field offers "Load the newer version" or "Save this version as a copy".
  Also covers plans deleted or renamed in another tab. Tabs opened before this change still run the
  old code: refresh them.
- **Chart cleanup (2026-12-16):** lap names and lines on the charts of a loop, time and top speed
  shown once, "Battery settings" links next to the voltage numbers.
- **The Play robot climbs (2026-12-16):** its four wheels rest on BUMPs and the 2023 CHARGE STATION
  (`web/js/ground.js`, hand-checked in the browser test), and it tips with the platform. It has wheels
  now. Drawing only: path times did not change.
- **Paths fade behind objects in 3D (2026-12-16):** where the HUB or another part is in front, only a faint
  copy of the line shows (`fadeBehind` in `plan_editor.js`). Over BUMPs lines follow the surface (`drape`). 2D is unchanged.
- **Auto mode (2026-12-16, Phase 8):** Free drive | Auto switch, Action tool (A), Auto box at the top of Charts &
  data, countdown on the Play bar, rules and points for 2023–2026. Rules checked by the rules-lawyer against the
  manuals and official Q&A; page tried by the ux-reviewer and its main findings fixed. Saved plans are now
  format_version 3: teammates with their own copy need the latest code to open them.

## Phase status (PLAN.md)

| Phase | Status |
| --- | --- |
| 0 Foundations | Mostly done. `docs/ARCHITECTURE.md` not written yet (GUIDE Step 10). |
| 1 Skeleton site | Done |
| 2 Field from CAD (kickoff rehearsal) | Done |
| 3 Parts and robot settings | Done |
| 4 Drawing tools | Done |
| 5 Physics engine | Engine and review done. Waiting on a MoSim recording and a BLine curved-path time from a teammate |
| 6 Data window (charts, battery model, metrics) | Done (2026-12-10); a few small ux items left (below) |
| 7 Kickoff day | 2027 kickoff: follow `docs/KICKOFF.md` |
| 8 Cycles and match modes | Cycle tool and auto mode done; match mode later |

## Next steps, in order

Teammates are already using the simulator and sending requests through the user (most of the
2026-12-10 work came from them). Their requests come first; this list is for when there are none.

1. **Leftovers from the Phase 6 ux-review:**
   - "Path too short" for paths under ~10 cm.
   - "Energy used" has no sense of scale (needs the battery's capacity from a spec sheet).
2. **Try auto mode with a real team auto:** draw one with the robot's own times and see if the result looks right
   (the user does this).
3. **Auto mode leftover:** name the starting line on the field. (Climbs out of reach and scoring more pieces than the
   robot has: done 2026-12-16.)
4. **Phase 8: match mode: start here next session.** Nothing built yet. Proposed to the user, not confirmed: first one robot
   and one strategy (how many cycles fit, what would it score?), then comparing strategies, whole alliances later. Begin
   with questions and a plan to approve, as for auto mode. `sim/auto.py` is the base; keep cycles and actions in a form
   that times measured from video can fill in.
5. **Kickoff prep** (early January): read through `docs/KICKOFF.md` once.
6. **After all the stages above: match video analysis** from livestreams, for scouting and for checking the simulator
   against real matches (`PLAN.md`, Later). Don't start it earlier.
7. **Maybe:** a `docs/FEEDBACK.md` list of teammates' requests (roles only, no names: the repo is
   public); `docs/ARCHITECTURE.md`.

Phase 6 is done: 6.1 battery model, 6.2 sag, 6.3 metrics, 6.4 charts, 6.5 review (regen peak
checked by the physics-expert, ux-review and its fixes; `docs/VALIDATION.md`, Phase 6.5).

## Open questions

- **Moving away from a local server** (user asked, 2026-12-16): possible later, not decided. Options: run the Python physics
  inside the browser (a plain website, could still work offline), or host the server online (shared plans, but needs
  logins, upkeep and internet).

- **Old server still running:** if new features don't show up, a server started before the
  change (without auto-reload) may still be running old code. Restart it. On 2026-12-10 one from
  a previous session was still serving Phase 5 code, so the charts were empty.

- **2026 NEUTRAL ZONE depth:** 283 in (manual) vs 240 in (drawings). The CAD can't settle it, so
  this needs the official Q&A. Details in `docs/FIELD_2026_GEOMETRY.md` §8.
- **2026 CENTER LINE edge (G403):** the manual doesn't say which edge of the tape counts. We use the far edge, as the
  official 2024 Q&A (Q43) did for the same wording.
- **Mouse-wheel zoom** on a real mouse can't be tested headless. A person needs to try it.

## Things that live only on this computer (not in git)

| What | Where | If lost |
| --- | --- | --- |
| Personal notes for Claude | `CLAUDE.local.md` | Re-create (see `docs/GITHUB.md`) |
| Privacy checks and their pattern list | `.git/hooks/` | `sh tools/install_git_hooks.sh`, then refill `personal_patterns` |
| Drawn plans | `plans/*.json` | Export them with File → Export to keep a copy |
| Field CAD and game manuals | `cad/`, `rules/` | Re-download (`docs/SOURCES.md`) |
| Python environment | `.venv/` | Rebuilt automatically by `start.command` |
| Claude's memory | `~/.claude/projects/…/memory/` | Facts that matter are in this repo |
