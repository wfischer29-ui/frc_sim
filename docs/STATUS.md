# Status: where the project stands

A handoff note so work can pick up after a break, a new computer, or a fresh Claude session.
Update it at the end of each working session. Detailed phase plans are in `PLAN.md`.

*Last updated: 2026-12-10.*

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
- **Tests:** `.venv/bin/python -m pytest` (117 passing on 2026-12-10), including a browser test of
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

## Phase status (PLAN.md)

| Phase | Status |
| --- | --- |
| 0 Foundations | Mostly done. `docs/ARCHITECTURE.md` not written yet (GUIDE Step 10). |
| 1 Skeleton site | Done |
| 2 Field from CAD (kickoff rehearsal) | Done |
| 3 Parts and robot settings | Done |
| 4 Drawing tools | Done |
| 5 Physics engine | Engine and review done. Waiting on a MoSim recording and a BLine curved-path time from a teammate |
| 6 Data window (charts, battery model, metrics) | **Nearly done.** 6.1–6.4 done; 6.5 review done (regen check, ux-review, its fixes); a few ux items left (below) |
| 7 Kickoff day | 2027 kickoff: follow `docs/KICKOFF.md` |
| 8 Cycles and match modes | Cycle tool done early; auto mode and match mode later |

## Next steps, in order

1. **Phase 6: the data window.** Steps: 6.1 battery model ✅ · 6.2 sag slows the robot ✅ · 6.3 metrics ✅,
   one file each, plus the `add-metric` skill · 6.4 speed and voltage charts ✅ · 6.5 review: the regen peak
   (14.4 V when braking) was checked by the physics-expert ✅ (correct, an upper bound; tests and
   docs added, `docs/VALIDATION.md` Phase 6.5). The ux-review found a bug (straights between
   two rounded corners were driven as curves: fixed and tested) and wording problems (fixed:
   clearer metric names, a Resting line and a note under the voltage chart, units on chart labels,
   "This robot (any path)" heading, Reset asks first; a first visit starts
   with Robot settings collapsed so the charts fit on a laptop). Left from the ux-review:
   - Time and top speed show twice (the ⏱ line and the metrics).
   - Lap marks on the charts for loops; "Path too short" for paths under ~10 cm.
   - "Energy used" has no sense of scale (needs the battery's capacity from a spec sheet).
   - A link from the voltage numbers to the battery settings.
2. **Show it to teammates.**
   - The local demo plans are renamed ("Demo drive", "Long winding drive").
   - Hand out the Data to collect page (`/collect.html`).
3. **Smaller items:**
   - The Play robot is a 3D box now (frame + bumpers, sizes from Robot settings, 2026-12-10) and
     field parts in front of it hide it; it still drives at floor height, so it sinks into BUMPs
     and the CHARGE STATION instead of climbing them.
   - A warning when the same plan is open in two tabs.
   - Optionally move the Kickoff button into the File menu (it's for the kickoff team, not drivers).
   - `docs/ARCHITECTURE.md`.

## Open questions

- **Old server still running:** if new features don't show up, a server started before the
  change (without auto-reload) may still be running old code. Restart it. On 2026-12-10 one from
  a previous session was still serving Phase 5 code, so the charts were empty.

- **2026 NEUTRAL ZONE depth:** 283 in (manual) vs 240 in (drawings). The CAD can't settle it, so
  this needs the official Q&A. Details in `docs/FIELD_2026_GEOMETRY.md` §8.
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
