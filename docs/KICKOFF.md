# Kickoff runbook: a new field in about an hour

Draft from the Phase 2 rehearsal (2023 CHARGED UP as the practice game; the importer was first
checked on 2026 against the hand-built field). Write down how long each step really took.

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

## 4. Review (30–40 min)

Open `http://localhost:8000/?season=<year>`, turn on Gray areas, and compare with the drawings:
- Each obstacle in the right place and size (the report flags shapes that are mostly empty).
- Passages: is the clearance the drawing's number?
- Bumps and ramps: height, and add a `profile` if robots drive over them at an angle.
- Things the importer can't know: **climbs** and **zones** (starting lines, scoring areas) come
  from the manual; rename elements to the manual's words (HUB, TRENCH, ...).
- A field that isn't a rectangle (e.g. angled corners): add `perimeter.boundary`.
- When an element is checked, change `review: auto` to `review: checked`.

## 5. Rules (a few hours, later)

`rules-lawyer` agent and the `rules-extraction` skill: robot limits and driving rules with rule numbers.
