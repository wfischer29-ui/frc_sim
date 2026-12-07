# Kickoff runbook: a new field in about an hour

Rehearsed on 2023 CHARGED UP, 2024 CRESCENDO and 2025 REEFSCAPE (2026-12-06); the importer was
first checked on 2026 against the hand-built field.

## Kickoff day: what to say to Claude

1. "Read the 2027 game manual" (drop the PDF in `rules/past/` or give the link). Claude uses the
   `field-import` skill (`.claude/skills/field-import/SKILL.md`) and the `rules-extraction` skill.
2. "Here is the field GLB: <path>" (Onshape export, settings below).
3. Look at the screenshots Claude shows and tell it what robots could really do in this game.

Onshape GLB export settings: file name `field_<year>`; format GLB; "Y axis up" unchecked;
resolution custom: distance tolerance 0.001 m, angular tolerance 10°, maximum chord 0.5 m;
compress unchecked; one file (not unique parts); export the main full-field assembly.

## Rehearsal timings

| Step | 2023 | 2024 | 2025 |
| --- | --- | --- | --- |
| Onshape GLB export (you) | a few min | a few min | a few min |
| Import (computer) | 36 s (32 M triangles) | 16 s | 23 s |
| Review file written (Claude, manual open) | ~25 min (first time, new tooling) | ~30 min | ~20 min |

Kickoff day target: about 30 minutes from GLB to a reviewed field.

## 1. Download (10 min)

| What | Where | Put it in |
| --- | --- | --- |
| Game manual PDF | FIRST season materials page | `rules/past/` (add the link to `docs/SOURCES.md`) |
| Field drawings PDFs | FIRST playing field page | `cad/<year>/` |
| Full field CAD as **GLB** | the official Onshape document → right-click the assembly tab → Export → GLB (same settings as 2026) | `cad/<year>/field_<year>.glb` |

Past games: https://www.firstinspires.org/resources/library/frc/archived-games

## 2. Field size from the manual (5 min)

Section 5.1 "FIELD" gives the carpet size in feet and inches. Turn it into inches
(2023: 54 ft 3¼ in = 651.25 in, 26 ft 3½ in = 315.5 in).

## 3. Import (2 min)

    .venv/bin/python tools/import_field.py cad/2023/field_2023.glb --season 2023 \
        --game "CHARGED UP" --length-in 651.25 --width-in 315.5

It writes `seasons/<year>/field.json` (every element marked `review: auto`) and
`seasons/<year>/import_report.md`. Read the report's first section: blue must be at x = 0 and the
scoring table on the y = 0 side.

## 4. Review (20–30 min): write `seasons/<year>/field_review.json`

Decisions go in the review file, never into field.json by hand: the importer applies the review
file every time, so importing again (a CAD update, an importer fix) keeps every decision. One rule
per CAD assembly (`match` is a regex on its name): `merge`, `type`, `name`, `height`,
`clearance`, `size`, `profile`, `alliance`, `note`, `source` (manual page), `expect` (manual
numbers to check: `x_len`, `y_len`, `height`, `clearance`, `from_wall`), or `drop`. Format at
the bottom of `sim/field_import.py`; examples in `seasons/2023`, `2024`, `2025`.

Then re-run the import with `--force` and read the report's "CAD vs manual" lines: **DIFF**
means look again, **CHECK merged** means a merge probably joined separate pieces.

Open `http://localhost:8000/?season=<year>`, turn on Gray areas, and compare with the drawings:
- Each obstacle in the right place and size (the report flags shapes that are mostly empty).
- Passages: is the clearance the drawing's number?
- Bumps and ramps: height, and add a `profile` if robots drive over them at an angle.
- Things the importer can't know: **climbs** and **zones** (starting lines, scoring areas) come
  from the manual; rename elements to the manual's words (HUB, TRENCH, ...).
- A field that isn't a rectangle (e.g. angled corners): add `perimeter.boundary`.
- When an element is checked, change `review: auto` to `review: checked`.

## Lessons from the rehearsal (what went wrong, so it won't on kickoff day)

- CAD trees differ every year: extra wrapper assemblies (2023), carpet + scoring table + tape in
  one assembly (2024), robots left in the CAD (2024). The importer now handles all of these.
- The floor is found as the largest level surface (2024 put the scoring table top in the "carpet").
- Red/blue end: each one-color assembly votes; mixed ones (2025 BARGE) don't.
- Passages are split by clearance (2024 STAGE: legs 0.45 m, core 0.71 m = manual 0.708 m).
- Elements at one end can belong to the other alliance (2023 SINGLE SUBSTATION, 2024 SOURCE):
  `"alliance": "opposite"`.
- Never `merge` separate pieces (2025 BARGE supports): the merged outline blocked the whole
  center line. The report now flags it.
- Check manual numbers mean what you think: a hexagon's size is across the flats (2025 REEF).
- Hanging parts on chains (2025 CAGES) swing aside: `"type": "climb", "hanging": true` (drawn,
  never blocking). Open trusses (2024 STAGE): `"open": true`. Tilting platforms (2023 CHARGE
  STATION): `"tilt"`, drawing only. Ask the team: they know what robots really did.
- Restart the server after Python changes, or the page shows old results.
- Things the importer can't know: climbs, zones, tilting or moving parts (2023 CHARGE STATION is
  modeled as a fixed bump, marked ESTIMATE), game-dependent positions (2025 CAGE depth).

## 5. Rules (a few hours, later)

`rules-lawyer` agent and the `rules-extraction` skill: robot limits and driving rules with rule numbers.
