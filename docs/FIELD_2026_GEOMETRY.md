# 2026 REBUILT field: simplified 2D geometry

Everything you need to hand-build a top-down (2D) model of the 2026 REBUILT field for the
5924 Simulator, with the height information that decides whether a robot can pass.

**Sources.**

- "sheet N" = page N of `cad/2026/2026-field-dimension-dwgs.pdf` (drawing FE-2026 Rev B,
  2026-02-26, plus the element drawings). Drawing dimensions are in inches.
- "p N" = page N of `rules/past/2026GameManual.pdf` (Version TU22).
- Numbers in brackets on the drawings, e.g. (182.11), are "reference dimensions" with no
  tolerance (sheet 3 note). Numbers with ± are "controlled dimensions" (sheets 7-8).

**INFERRED** marks values we worked out ourselves (arithmetic from several dimensions, measuring
the drawing's linework, or assuming symmetry) instead of reading them directly.

All positions are for the **Welded field** (used at all US regionals, FIRST California and the
Championship, p19-20). The AndyMark field is about 1 in smaller in each direction (see section 6).

---

## 1. Coordinate system (origin convention)

We use **FIRST's own AprilTag coordinate system** from sheet 11, which says:

> "An X coordinate of 0 is aligned with the Blue Alliance Station diamond plate ... A Y coordinate
> of 0 is aligned with the Scoring Table side guardrail polycarbonate ... A Z coordinate of 0 is
> on the surface of the carpet. ... +X is toward the red alliance station ... and +Y is away from
> the scoring table."

So:

- **Origin (0, 0)**: the field corner where the **blue alliance wall** meets the **scoring-table
  side guardrail**.
- **+x**: along the long side, from the blue wall toward the red wall (0 to 651.22 in).
- **+y**: across the field, away from the scoring table, toward the audience side (0 to
  317.69 in).
- **+z**: up. Angles are counter-clockwise seen from above: 0° faces red, 90° faces the
  audience side, 180° faces blue (sheet 11).

This is a right-handed frame with the blue alliance wall at x = 0, like WPILib's field frame. It
is **INFERRED** (not checked here) that WPILib's 2026 AprilTag layout file uses exactly these
numbers. Check that file before relying on it.

**Note about the drawings:** sheets 3, 4, 7 and 8 are drawn with **red on the left** and the
scoring table at the **top** (sheet 7 labels the tape colours). To read them in our frame:
x = 651.22 − (distance from the left/red wall), and y = distance down from the top
(scoring-table) guardrail.

**Symmetry:** the red half is the blue half **rotated 180°** about the field centre
(325.61, 158.845). To get a red point from a blue point: **x' = 651.22 − x, y' = 317.69 − y**.
This is confirmed by the AprilTag table (sheet 11), for example:

- Blue TOWER tag 31 at y = 147.47 and red TOWER tag 15 at y = 170.22 = 317.69 − 147.47.
- Blue OUTPOST tag 29 at y = 26.22 and red OUTPOST tag 13 at y = 291.47.

---

## 2. Overall field

| Item | Inches | Meters | Source |
| --- | --- | --- | --- |
| Field length (blue diamond plate to red diamond plate) | 651.22 | 16.541 | sheet 3 "(651.22) TO DIAMOND PLATE"; p18 "~651.2in" |
| Field width (guardrail to guardrail, inside) | 317.69 (317.688) | 8.069 | sheet 3 (317.69); sheet 4 "(317.688) INSIDE"; p18 "~317.7in" |
| Field centre | (325.61, 158.845) | (8.271, 4.035) | sheet 3 (2x 325.61, 2x 158.84) |
| CENTER LINE tape (2 in wide, white) | x 324.61 – 326.61 | 8.245 – 8.296 | sheet 7 "2x 324.61 +6/−2 FROM EDGE OF TAPE LINE TO DIAMOND PLATE"; p21 |
| Field shape | rectangle; OUTPOSTS and TOWER WALLS sit in the alliance wall line | | p18 (boundary = inward faces of ALLIANCE WALLS, OUTPOSTS, TOWER WALLS, guardrails); sheet 7 (outpost plastic at 324.56 vs diamond plate 324.61 from the centre tape: 0.05 in difference) |
| Guardrail height | 20.0 | 0.508 | p19 |
| Carpet | Shaw "Neyland II 20, 66561 Medallion" | | p19; sheet 12 |

Walls for collision: the rectangle x ∈ [0, 651.22], y ∈ [0, 317.69]. The four guardrail gates
(38.0 in wide, p19) are "closed and shielded during the MATCH", so they do not change the
boundary. The open-gate dimensions on sheet 3 (4x 42.00, 26.94, 11.47) only apply during setup.

---

## 3. Zones and lines

| Zone / line | x (in) | y (in) | x (m) | y (m) | Source |
| --- | --- | --- | --- | --- | --- |
| Blue ALLIANCE ZONE (includes the starting line) | 0 – 158.61 | 0 – 317.69 | 0 – 4.029 | 0 – 8.069 | p21 ("158.6in deep"); sheet 3 |
| Blue ROBOT STARTING LINE (2-in blue tape) | 156.61 – 158.61 | 0 – 317.69 | 3.978 – 4.029 | 0 – 8.069 | sheet 3 (156.61), (2.00); p21; sheet 7 "BLUE (AGAINST THE TRENCH AND HUB)" |
| NEUTRAL ZONE | 205.61 – 445.61 (**240 in deep**) | 0 – 317.69 | 5.223 – 11.319 | 0 – 8.069 | **INFERRED** from sheet 3: (120.00) from the centre line to each HUB/TRENCH far face. **The manual says 283 in deep (p21, p164). This disagrees; see open questions** |
| Red ROBOT STARTING LINE | 492.61 – 494.61 | 0 – 317.69 | 12.512 – 12.563 | 0 – 8.069 | rotation |
| Red ALLIANCE ZONE | 492.61 – 651.22 | 0 – 317.69 | 12.512 – 16.541 | 0 – 8.069 | rotation |

Rules tied to these zones (all from the 2026 manual):

- **Start:** BUMPERS overlap your ROBOT STARTING LINE and do not touch a BUMP (G303-D, E p63).
- **AUTO:** you may not have your BUMPERS completely across the CENTER LINE (G403 p64).
- **Scoring:** you may only launch FUEL into your HUB with your BUMPERS at least partly in your
  ALLIANCE ZONE (G407 p65).
- **Contact:** the accidental-damage rule G415 only applies to robots completely outside their
  own ALLIANCE ZONE (p69).
- **TOWER protection:** a robot touching its own TOWER may not be contacted by opponents in the
  last 30 s (G420 p73).

Behind the walls (not part of the driving area): the ALLIANCE AREA is about 360 x 134 in, the
OUTPOST AREA 71.0 x 134 in, and the HUMAN STARTING LINE is 24.0 in behind the wall (p21).

---

## 4. Field elements (footprints as axis-aligned rectangles)

Each row is a rectangle x0–x1 by y0–y1. "Height" says how tall the element is, or how much clear
space is under it.

### Blue half (x from 0 to the centre line)

| Element | x (in) | y (in) | x (m) | y (m) | Height | Source | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ALLIANCE ZONE | 0.00 – 158.61 | 0.00 – 317.69 | 0.000 – 4.029 | 0.000 – 8.069 | zone | 5.3 p21 (158.6 deep); sheet 3 (156.61 + 2.00) | includes the ROBOT STARTING LINE |
| ROBOT STARTING LINE (2-in tape) | 156.61 – 158.61 | 0.00 – 317.69 | 3.978 – 4.029 | 0.000 – 8.069 | tape | sheet 3 (156.61), (2.00) | start: BUMPERS must overlap it (G303-D) |
| HUB | 158.61 – 205.61 | 135.34 – 182.34 | 4.029 – 5.222 | 3.438 – 4.631 | solid; opening front edge 72 in, overall 120.36 in | 5.4 p22-23; sheet 3 (182.11, 143.50, 47.00); sheet 4 (47.00, 72.00, 120.36); sheet 11 tags 18-21, 24-27 | centre (182.11, 158.84). Upper hopper is 58.41 in wide, starting well above 30 in (sheet 4; start height **INFERRED** from scale, about 50 in) |
| BUMP, scoring-table side | 159.91 – 204.31 | 62.34 – 135.34 | 4.062 – 5.189 | 1.583 – 3.438 | 6.513 in peak, 15° ramps | 5.5 p25; sheet 4 (73.00); sheet 8 (4x 73.00 ±1); sheet 20 (44.40, 6.51, 15°, 0.61) | x position **INFERRED** (centred on HUB, from drawing linework) |
| BUMP, audience side | 159.91 – 204.31 | 182.34 – 255.34 | 4.062 – 5.189 | 4.631 – 6.486 | 6.513 in peak, 15° ramps | same | same |
| TRENCH post, scoring-table side (solid) | 158.61 – 205.61 | 50.34 – 62.34 | 4.029 – 5.222 | 1.279 – 1.583 | solid to 40.25 in | sheet 4 (12.00); 5.6 p25 | post depth in x **INFERRED** = full 47 in (conservative) |
| TRENCH opening, scoring-table side (drive under) | 158.61 – 205.61 | 0.00 – 50.34 | 4.029 – 5.222 | 0.000 – 1.279 | clear height 22.25 in; arm top 40.25 in | 5.6 p25 (50.34 x 22.25); sheet 8 (4x 50.34 ±2, 2x 22.25 ±0.25); sheet 3 (47.00) | contains extra electronics (5.6 p25) |
| TRENCH post, audience side (solid) | 158.61 – 205.61 | 255.34 – 267.34 | 4.029 – 5.222 | 6.486 – 6.790 | solid to 40.25 in | sheet 4 (12.00) | as above |
| TRENCH opening, audience side (drive under) | 158.61 – 205.61 | 267.34 – 317.69 | 4.029 – 5.222 | 6.790 – 8.069 | clear height 22.25 in | 5.6 p25; sheet 4 (50.35); sheet 8 | hinged arm, locked down in a match (5.6 p25) |
| TOWER BASE (plate on floor) | 0.00 – 45.18 | 127.97 – 166.97 | 0.000 – 1.148 | 3.250 – 4.241 | edges 0.2–0.3 in | 5.8 p27 (39.0 x 45.18); sheet 3 (11.38); sheet 11 tag 31 y=147.47; sheet 7 (46.88 base-to-DEPOT) | centre y = 147.47 |
| TOWER UPRIGHT, scoring-table side | 40.00 – 43.51 | 129.85 – 131.35 | 1.016 – 1.105 | 3.298 – 3.336 | solid, 72.1 in | 5.8 p27 (1.5 thick, 32.25 apart); sheet 28 (40.000 ±1, 3.510, 32.250) | cross-check: 158.61 − 115.05 = 43.56 (sheet 3 "TO UPRIGHTS") |
| TOWER UPRIGHT, audience side | 40.00 – 43.51 | 163.59 – 165.09 | 1.016 – 1.105 | 4.155 – 4.193 | solid, 72.1 in | same |  |
| TOWER RUNGS (overhead bars) | 40.00 – 43.51 | 123.97 – 170.97 | 1.016 – 1.105 | 3.149 – 4.343 | centres at 27.0 / 45.0 / 63.0 in, 1.66 in OD; LOW RUNG bottom ≈ 26.17 in (**INFERRED** 27 − 0.83) | 5.8 p27; sheet 28 (47.000, 3x 5.875, 63/45/27 ±0.25) | x band **INFERRED** = upright depth |
| TOWER support arms (overhead) | 0.00 – 40.00 | 129.85 – 165.09 | 0.000 – 1.016 | 3.298 – 4.193 | about 28.40 – 43.38 in off the floor | 5.8 p27; sheet 28 side view (35.125, 43.375) | plan-view footprint **INFERRED**; arms run from the wall to each upright, the box shown is their outer envelope |
| TOWER envelope (whole structure) | 0.00 – 45.00 | 122.85 – 172.10 | 0.000 – 1.143 | 3.120 – 4.371 | 78.25 in | 5.8 p27 (49.25 wide x 45.0 deep x 78.25 tall) | y placement **INFERRED** (centred on tower centre) |
| DEPOT | 0.00 – 27.00 | 213.85 – 255.85 | 0.000 – 0.686 | 5.432 – 6.499 | about 1.125 in (1.0 in steel + hook fastener) | 5.7 p26 (42.0 x 27.0); sheet 3 (82.84, 87.38, 42.00, 27.00); sheet 7 (27.00 ±2, 46.88 ±2) | centre y = 234.85; 24 FUEL staged here (6.3.4 p43) |

### Red half (generated: x' = 651.22 − x, y' = 317.69 − y; side labels swapped because the rotation moves each piece to the other guardrail)

| Element | x (in) | y (in) | x (m) | y (m) | Height | Source | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ALLIANCE ZONE | 492.61 – 651.22 | 0.00 – 317.69 | 12.512 – 16.541 | 0.000 – 8.069 | zone | rotation of the blue row; check: sheet 11 red tags |  |
| ROBOT STARTING LINE (2-in tape) | 492.61 – 494.61 | 0.00 – 317.69 | 12.512 – 12.563 | 0.000 – 8.069 | tape | rotation of the blue row; check: sheet 11 red tags |  |
| HUB | 445.61 – 492.61 | 135.35 – 182.35 | 11.318 – 12.512 | 3.438 – 4.632 | solid; opening front edge 72 in, overall 120.36 in | rotation of the blue row; check: sheet 11 red tags |  |
| BUMP, audience side | 446.91 – 491.31 | 182.35 – 255.35 | 11.352 – 12.479 | 4.632 – 6.486 | 6.513 in peak, 15° ramps | rotation of the blue row; check: sheet 11 red tags |  |
| BUMP, scoring-table side | 446.91 – 491.31 | 62.35 – 135.35 | 11.352 – 12.479 | 1.584 – 3.438 | 6.513 in peak, 15° ramps | rotation of the blue row; check: sheet 11 red tags |  |
| TRENCH post, audience side (solid) | 445.61 – 492.61 | 255.35 – 267.35 | 11.318 – 12.512 | 6.486 – 6.791 | solid to 40.25 in | rotation of the blue row; check: sheet 11 red tags |  |
| TRENCH opening, audience side (drive under) | 445.61 – 492.61 | 267.35 – 317.69 | 11.318 – 12.512 | 6.791 – 8.069 | clear height 22.25 in; arm top 40.25 in | rotation of the blue row; check: sheet 11 red tags |  |
| TRENCH post, scoring-table side (solid) | 445.61 – 492.61 | 50.35 – 62.35 | 11.318 – 12.512 | 1.279 – 1.584 | solid to 40.25 in | rotation of the blue row; check: sheet 11 red tags |  |
| TRENCH opening, scoring-table side (drive under) | 445.61 – 492.61 | 0.00 – 50.35 | 11.318 – 12.512 | 0.000 – 1.279 | clear height 22.25 in | rotation of the blue row; check: sheet 11 red tags |  |
| TOWER BASE (plate on floor) | 606.04 – 651.22 | 150.72 – 189.72 | 15.393 – 16.541 | 3.828 – 4.819 | edges 0.2–0.3 in | rotation of the blue row; check: sheet 11 red tags |  |
| TOWER UPRIGHT, audience side | 607.71 – 611.22 | 186.34 – 187.84 | 15.436 – 15.525 | 4.733 – 4.771 | solid, 72.1 in | rotation of the blue row; check: sheet 11 red tags |  |
| TOWER UPRIGHT, scoring-table side | 607.71 – 611.22 | 152.60 – 154.10 | 15.436 – 15.525 | 3.876 – 3.914 | solid, 72.1 in | rotation of the blue row; check: sheet 11 red tags |  |
| TOWER RUNGS (overhead bars) | 607.71 – 611.22 | 146.72 – 193.72 | 15.436 – 15.525 | 3.727 – 4.920 | centres at 27.0 / 45.0 / 63.0 in, 1.66 in OD; LOW RUNG bottom ≈ 26.17 in (**INFERRED** 27 − 0.83) | rotation of the blue row; check: sheet 11 red tags |  |
| TOWER support arms (overhead) | 611.22 – 651.22 | 152.60 – 187.84 | 15.525 – 16.541 | 3.876 – 4.771 | about 28.40 – 43.38 in off the floor | rotation of the blue row; check: sheet 11 red tags |  |
| TOWER envelope (whole structure) | 606.22 – 651.22 | 145.59 – 194.84 | 15.398 – 16.541 | 3.698 – 4.949 | 78.25 in | rotation of the blue row; check: sheet 11 red tags |  |
| DEPOT | 624.22 – 651.22 | 61.84 – 103.84 | 15.855 – 16.541 | 1.571 – 2.638 | about 1.125 in (1.0 in steel + hook fastener) | rotation of the blue row; check: sheet 11 red tags |  |

### 4.1 Things that are flush with the wall (no footprint on the field)

| Element | Where | Source |
| --- | --- | --- |
| Blue OUTPOST | in the blue wall line (x = 0) at the scoring-table corner. CHUTE and floor openings centred at y = 26.22 in [0.666 m]. Floor opening ("push FUEL into the CORRAL"): 32.0 in wide x 7.0 in tall, bottom 1.88 in off the floor, split by a 1.66-in pipe. CHUTE opening: 31.8 x 7.0 in, bottom 28.1 in off the floor | p31; sheet 3 (26.22, 121.25); sheet 11 tag 29 (0.30, 26.22) |
| Red OUTPOST | x = 651.22, y = 291.47 in [7.403 m] | sheet 11 tag 13 |
| TOWER WALL | part of the alliance wall, between DRIVER STATION 2 and 3 | p27 |
| DRIVER STATIONS 1-3 | the rest of each alliance wall | p27-29 |

### 4.2 FUEL staging (game pieces at the start)

| What | Position | Source |
| --- | --- | --- |
| NEUTRAL ZONE FUEL | inside a bounding box "approximately 206.0in (5.23m) wide and 72.0in (1.83m) deep", with a 2.0-in divider removed before the match. Centred on the field centre (**INFERRED** from the figure). The drawing shows the ball grid as x 289.66 – 361.56, y 67.89 – 249.80 in [x 7.357 – 9.184, y 1.724 – 6.345 m] (centre ±35.95 in x, ±90.95 in y). 360 to 408 FUEL, ±24 | p43; sheet 3 (2x 35.95, 2x 90.95) |
| DEPOT FUEL | 24 in each DEPOT | p43 |
| OUTPOST CHUTE FUEL | 24 in each CHUTE | p43 |
| Preload | up to 8 per robot | p43, G303-I p63 |

---

## 5. Heights that matter for driving

| Feature | Height | Meters | What it means | Source |
| --- | --- | --- | --- | --- |
| Robot max height (rules) | 30.0 in | 0.762 | always, measured as if on a flat floor | R104 p79, R107 p81 |
| TRENCH clear height | 22.25 in (±0.25 controlled) | 0.565 | robot must be shorter than this to drive under | p25; sheet 8 |
| TRENCH arm top | 40.25 in | 1.022 | | p25 |
| BUMP peak | 6.513 in | 0.1654 | 15° ramps on both sides; ramp toes sit 0.61 in [15.5 mm] off the floor | p25; sheet 20 |
| TOWER LOW / MID / HIGH RUNG centres | 27.0 / 45.0 / 63.0 in (±0.25) | 0.686 / 1.143 / 1.600 | LOW RUNG bottom ≈ 26.17 in (**INFERRED**), so robots taller than that hit it | p27; sheet 28 |
| TOWER support arms | about 28.40 – 43.38 in | 0.721 – 1.102 | lower than the 30-in robot limit | p27 |
| DEPOT barrier | 1.0 in (about 1.125 with hook fastener) | 0.025 (0.029) | low obstacle; whether robots may drive over it is not stated | p26 |
| TOWER BASE edges | 0.2 – 0.3 in | 0.005 – 0.008 | small lip | p27 |
| HUB opening front edge | 72 in | 1.83 | scoring height | p23; sheet 4 |
| BUMPER ZONE | 2.5 – 5.75 in above the surface the robot is on | 0.0635 – 0.1461 | bumpers must not be lifted out of it by mechanisms pushing on the carpet, BUMPS or TOWER BASE (G410 p66, R108 p81) | R405 p89 |

---

## 6. AndyMark field differences (reference only)

The AndyMark field is used at many district events and some regionals (Table 5-1 and 5-2,
p19-20). Its reference sizes:

- 650.12 x 316.64 in [16.513 x 8.043 m].
- Starting line edge 156.06 in from the wall.
- TRENCH openings 49.86 in (sheets 5-6), controlled 49.82 ±2 (sheet 10).

Its AprilTag coordinates are listed separately on sheet 11 and differ from the welded field by
about 0.5 in. If we want to support both builds, the field file should allow one set of numbers
per build.

---

## 7. How each number was checked

- **HUB**
  - Centre x = 182.11 (sheet 3). 158.61 = 182.11 − 47/2 matches the manual's "158.6in" (p22).
    143.50 + 182.11 = 325.61 = half the length.
  - AprilTags: blue HUB tags at x = 158.34 and 205.87, y = 135.09 and 182.60 (sheet 11), about
    0.27 in outside the 47-in box (tag panels).
- **BUMP and TRENCH in y**
  - 23.5 (half HUB) + 73.00 (BUMP) + 12.00 (TRENCH post) + 50.35 (opening) = 158.85 ≈ half
    width 158.845 (sheet 4, right side).
  - The left side of sheet 4 shows 50.67 instead of 50.35 (0.33 in disagreement).
- **BUMP in x** (**INFERRED**)
  - Measured from the drawing's vector lines on sheet 3: BUMP faces at 159.9 and 204.3 in from
    the blue wall. The HUB and TRENCH faces are at 158.6 and 205.6.
- **TOWER**
  - Centre y = 158.84 − 11.38 = 147.46 (sheet 3), the same as tag 31 at 147.47 (sheet 11).
  - Base-to-DEPOT gap: DEPOT near edge 213.85 − base edge 166.97 = 46.88. This matches the
    controlled 46.88 ±2 on sheet 7.
  - UPRIGHT front at 43.51 (sheet 28) vs 158.61 − 115.05 = 43.56 (sheet 3).
- **DEPOT**
  - Centre y = 317.69 − 82.84 = 234.85 (sheet 3), and 147.47 + 87.38 = 234.85.
  - The red-side figure (75.93 from the centre line) gives 234.77 for the mirrored value, a
    0.08 in difference.

## 8. Open questions for this geometry

Checked against the official CAD (`cad/2026/field_2026.glb`, imported with
`tools/import_field.py`) on 2026-12-06. Answers in **bold**.

1. NEUTRAL ZONE depth: manual 283 in (p21, p164) vs drawings 240 in. Which is right?
   **The CAD can't settle it: the NEUTRAL ZONE has no tape line. 240 in is the gap between the
   HUB/BUMP/TRENCH faces (what the zone is "formed by"); 283 in matches no CAD edge. Kept 240 in;
   ask the official Q&A before this matters for rules.**
2. TRENCH opening: 50.34 (manual, controlled) vs 50.67 / 50.35 (sheet 4). The 65.65-in overall
   TRENCH width (p25) does not fit inside 50.34 + 12.00 = 62.34 on the field side.
   **CAD: both openings 1.2788 m = 50.35 in, posts exactly 12.00 in. 50.67 is a drawing error.
   (The CAD TRENCH runs from y -0.22 to 8.15 m, i.e. into the guardrail: that explains 65.65.)**
3. BUMP x position: centred on the HUB (**INFERRED**), leaving about 1.3 in between the starting
   line and the BUMP. **Confirmed: CAD 4.0618-5.1894 m, ours 4.062-5.189 m. The CAD BUMP is
   87.9 in long, not 73: the extra runs under the TRENCH post and the HUB (not drivable either way).**
4. Exact plan-view footprint of the TOWER support arms and rungs (**INFERRED** above).
   **CAD: two 1.75-in tubes at 35.12 in, gussets at the wall to 28.39 in, braces to 35.0 in;
   open between the tubes. Rungs x 40.98-42.64 in, LOW RUNG bottom 26.18 in (ours 26.17).
   tools/build_field_2026.py now uses these (robots up to 30 in fit between the tubes).**
5. Can robots drive over the DEPOT barriers (about 1.125 in) on purpose? **CAD: 1.14-in tubes,
   footprint as drawn. The rule question stays open.**
6. Confirm that WPILib's 2026 AprilTag layout uses the same origin and numbers as sheet 11.

Also checked: HUB footprint is the 47-in box; nothing outside it is lower than the ball
deflectors (0.762 m = 30 in) and net poles (1.31 m). After the TOWER fix, what blocks a 22 in or
29.5 in robot in the CAD and in this file differs only by slivers under 5 cm along shared faces
(grid rounding and TRENCH hinge hardware).
