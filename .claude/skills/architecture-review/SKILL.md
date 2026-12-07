---
name: architecture-review
description: Architecture principles and review checklist for 5924 Simulator. Use when designing or reviewing data formats, code structure, or a phase plan.
---

# Architecture review for 5924 Simulator

## Principles this project is built on

1. **Local Python server + browser page, works offline.** FastAPI serves the page and runs the
   physics; the browser only draws and edits. Targets Mac and Windows laptops (not phones).
   No internet needed at runtime (all libraries vendored).
2. **New season = new data files, not new code.** Field, rules, game pieces and timing live in
   data files under a season folder. Kickoff day should need zero code changes.
3. **Physics has no screen code.** The physics module takes plain data (robot, field, plan) and
   returns plain data (profile, metrics). It is a Python package (`sim/`) usable from the
   server, from tests, and later in batch for the 1000-match simulation.
4. **Extension by adding files.** New metrics, swerve modules, motors and field feature types
   are added as one file each and registered in one place.
5. **Plans are never lost.** The server auto-saves plans to `plans/` as JSON; export/import.
   Every saved format has a `version` field and a migration path.
6. **SI units inside;** inches/pounds only at the UI edge.
7. **Simple over clever.** Plain JavaScript modules and no build step for the page; Python for
   the server, physics and kickoff tools. The maintainer is learning to code.

## Review checklist

- [ ] Does it break any principle above? Which one, and what is the cost?
- [ ] Could each of the 2024, 2025 and 2026 games be described by these data formats without
      code changes? (Check `docs/PAST_GAMES.md`.) Name any feature that can't be.
- [ ] Is every data format versioned, documented in `docs/ARCHITECTURE.md`, and validated on load
      with a clear error message?
- [ ] Is there a single source of truth for each value (no number copied into two places)?
- [ ] Does the page stay fast with the full field loaded? (Asset sizes, draw calls.)
- [ ] Can the physics/match code run headless and fast enough for 1000 matches?
- [ ] Is anything here hard for a beginner to change? Suggest the simpler alternative.

## Output

Findings ranked by severity (blocker / should fix / nice to have), each with evidence and a
concrete fix, then a one-line overall verdict.
