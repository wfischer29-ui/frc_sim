---
name: field-import
description: How to turn a new FRC game's official field CAD (GLB from Onshape) plus its game manual into a reviewed 5924 Simulator field (seasons/<year>/field.json) with tools/import_field.py and a field_review.json. Use on kickoff day, or whenever the user gives a field GLB or asks to add a season's field.
---

# Field import (kickoff day)

Rehearsed on 2023, 2024 and 2025 (2026-12-06). Target: GLB to a reviewed field in ~30 minutes.
The full runbook, timings and lessons are in `docs/KICKOFF.md`; read its "Lessons" section first.

## Steps

1. **Manual first.** Extract text once: `pymupdf` (installed) → one text file with `=== p N`
   page markers in the scratchpad; grep it. Section 5 ("ARENA"/"FIELD") has every element's size.
   Field size: §5.1 "Each FIELD for <GAME> is an approximately A by B carpeted area": convert
   both to inches exactly as printed (e.g. 57 ft 6⅞ in = 690.875).
2. **Copy the GLB** (export settings: the table in `docs/KICKOFF.md`) to `cad/<year>/field_<year>.glb` (gitignored). Add links to `docs/SOURCES.md`.
3. **Import:** `.venv/bin/python tools/import_field.py cad/<year>/field_<year>.glb --season <year>
   --game "<GAME>" --length-in L --width-in W`. Read the placement notes: blue at x = 0 (decided by
   one-color assemblies), floor = largest level surface (~200+ m²), scoring table "OK (y = 0 side)".
   Any WARNING there: stop and look before reviewing.
4. **List assemblies with their bounds** (`sim.field_import.load_groups`) and compare every one
   with the manual: what is it, is it a field element, a game piece (skip), part of the wall?
5. **Write `seasons/<year>/field_review.json`** (format at the bottom of `sim/field_import.py`;
   copy the structure of `seasons/2025/field_review.json`). Per assembly: name it with the
   manual's word, the manual page in `source`, and `expect` checks for every number the manual
   gives (`x_len`, `y_len`, `height`, `clearance`, `from_wall`). Re-import with `--force`.
6. **Read the CAD-vs-manual lines.** DIFF: find out why (CAD extras like hardware, cell rounding
   up to 9 cm, or a misread manual number) and write the reason in a `note`. CHECK merged: undo the
   merge. Never hand-edit the imported field.json.
7. **Look at it:** restart the server (it caches nothing, but Python code changes need a
   restart), screenshot `?season=<year>&gray=1` and `?season=<year>&view=3d`. Gray must match what
   robots could really do in that game. Ask the user about game knowledge (they played it).
8. **Commit** field.json, import_report.md, field_review.json; tests must pass.

## Decisions that need the manual or the team (the importer can't know)

- Which alliance owns an element at the other end (`"alliance": "opposite"`).
- Climb structures and hanging parts (`"type": "climb"`, `"hanging": true` doesn't block).
- Open trusses (`"open": true`, drawn as a frame), tilting platforms (`"tilt"`, drawing only).
- Zones and lines with rules (starting lines, scoring areas): `add` them, with rule numbers,
  together with the `rules-extraction` skill.
- Anything moving or chosen per match (CAGE depth, tilting stations): mark the note ESTIMATE.

## Pitfalls seen

- Wrapper assemblies, tape + carpet + table in one assembly, robots left in the CAD (handled).
- A "low" part under a structure sets the clearance of all of it: passages are split into 10 cm
  bands, then `"merge": "passage"` in the review gives one element with the lowest clearance.
- Merging separate pieces (2025 BARGE supports) blocked the whole center line.
- Manual sizes of hexagons are across the flats.
