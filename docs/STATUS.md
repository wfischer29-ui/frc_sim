# Status: where the project stands

A handoff note so work can pick up after a break, a new computer, or a fresh Claude session.
Update it at the end of each working session. Detailed phase plans are in `PLAN.md`.

*Last updated: 2026-12-06 (evening).*

## Working now

- **The site:** run `./start.command` (Mac) or `start.bat`, then open http://localhost:8000.
  - Fields: 2023, 2024, 2025 imported from the official CAD; 2026 hand-built from the drawings
    and checked against the CAD.
  - 2D and 3D views, Imperial and Metric units.
  - Drawing tools: Point to point, Curved, Stop / Reach, Zone, Orientation, Speed, **Cycle**
    (loops with laps), Gray areas, undo and redo.
  - Plans are saved automatically to `plans/` (gitignored).
- **Physics:** a motion profile for every path (`sim/profile.py`), with:
  - Speed caps from the motors, traction, tipping, curves, BUMPs and defense zones.
  - Turning in place, and rounded corners at Reach points.
  - Lap times for loops.
  - Every check is in `docs/VALIDATION.md`.
- **Kickoff:**
  - Runbook `docs/KICKOFF.md`, also shown as a checklist page at `/kickoff.html`.
  - The `field-import` skill.
  - Rehearsed on three seasons: 20–30 minutes from field CAD to a reviewed field.
- **GitHub:** public at https://github.com/wfischer29-ui/frc_sim, first pushed 2026-12-06 (37
  commits). Pushing, privacy and recovery are covered in `docs/GITHUB.md`.
- **Tests:** `.venv/bin/python -m pytest` (78 passing on 2026-12-06), including a browser test of
  the drawing tools.

## Phase status (PLAN.md)

| Phase | Status |
| --- | --- |
| 0 Foundations | Mostly done. `docs/ARCHITECTURE.md` not written yet (GUIDE Step 10). |
| 1 Skeleton site | Done |
| 2 Field from CAD (kickoff rehearsal) | Done |
| 3 Parts and robot settings | Done |
| 4 Drawing tools | Done |
| 5 Physics engine | Engine and review done. Waiting on a MoSim recording and a BLine curved-path time from a teammate |
| 6 Data window (charts, battery model, metrics) | **Next.** Completes the first version |
| 7 Kickoff day | 2027 kickoff: follow `docs/KICKOFF.md` |
| 8 Cycles and match modes | Cycle tool done early; auto mode and match mode later |

## Next steps, in order

1. **Phase 6: the data window.**
   - Speed and battery-voltage charts.
   - A battery model, then lower `speed_efficiency` so voltage loss isn't counted twice.
   - Metrics: energy, wheel slip, tipping margin, brownout warning, defense cost.
2. **Show it to teammates.**
   - Rename the demo plan first (File → Rename). The local plans still have developer names
     ("Phase4 check", "Phase5 example").
   - Ask a teammate for one BLine curved-path time and one MoSim recording.
3. **Smaller items:**
   - Robot drawn on top of BUMPs and the CHARGE STATION during Play.
   - A warning when the same plan is open in two tabs.
   - Optionally move the Kickoff button into the File menu (it's for the kickoff team, not drivers).
   - `docs/ARCHITECTURE.md`.

## Open questions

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
