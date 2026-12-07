# Past games study: 2024 CRESCENDO, 2025 REEFSCAPE, 2026 REBUILT

Phase 0 of the 5924 Simulator plan. This file compares the last three FRC games so we can choose
good default values and make sure our data files can describe any field FIRST might build next.

**Sources.** Every number comes from these PDFs (page = the PDF page, which matches the printed
"N of M" page number in all three manuals):

- 2024: `rules/past/2024GameManual.pdf` (CRESCENDO; section revision labels V0 to V13)
- 2025: `rules/past/2025GameManual.pdf` (REEFSCAPE; section revision labels V0 to V13)
- 2026: `rules/past/2026GameManual.pdf` (REBUILT; "Version: TU22")
- 2026 drawings: `cad/2026/2026-field-dimension-dwgs.pdf` (FE-2026 Rev B and element drawings)

**How to read this file.**

- "R103 p78" means rule R103 on page 78 of that year's manual.
- Metric values in brackets are our conversions (1 in = 0.0254 m, 1 lb = 0.45359 kg).
- Anything marked **INFERRED** is our own calculation or reading of a drawing, not a number
  printed in the rule text.
- The 2026 field geometry in detail (coordinates for every obstacle) is in
  [`FIELD_2026_GEOMETRY.md`](FIELD_2026_GEOMETRY.md).

---

## 1. The field

### 1.1 Size of the carpet (inside the walls)

| | 2024 CRESCENDO | 2025 REEFSCAPE | 2026 REBUILT |
| --- | --- | --- | --- |
| Width (side to side) | 26 ft 11¼ in = 323.25 in [8.21 m] | 26 ft 5 in = 317 in [8.05 m] | 317.7 in [8.07 m] (drawing: 317.69 in) |
| Length (wall to wall) | 54 ft 3¼ in = 651.25 in [16.54 m] | 57 ft 6⅞ in = 690.875 in [17.55 m] | 651.2 in [16.54 m] (drawing: 651.22 in) |
| What bounds it | alliance walls, SOURCES, AMPS and AMP pocket walls, guardrails | alliance walls, CORAL STATIONS, PROCESSORS and their openings, guardrails | alliance walls, OUTPOSTS, TOWER WALLS, guardrails |
| Shape | not a plain rectangle: SOURCES cut the corners (SOURCE ZONE is a "parallelogram", p24) and the AMP has a pocket | not a plain rectangle: a CORAL STATION sits in each corner (p32) | a rectangle (OUTPOSTS and TOWER WALLS are flush with the alliance wall, drawing sheet 3) |
| Source | 5.1 p21 | 5.1 p19 | 5.2 p18; drawing FE-2026 sheet 3 |

Things that stayed the same every year:

- Guardrails 20 in [0.51 m] tall (2024 p22, 2025 p20, 2026 p19).
- Four gates, 38 in [0.97 m] wide (same pages).
- The same carpet ("Shaw ... Neyland II 20", 2024 p22, 2025 p20, 2026 p19).
- 2-in tape lines (2024 p23, 2025 p21, 2026 p20).
- Each year there are two field builds, "Welded" and AndyMark, with "slightly different" designs
  (2025 p21, 2026 p19). For 2026 the drawings give AndyMark reference sizes of 650.12 x 316.64 in
  (drawing sheet 5), about 1 in smaller than the welded field.

### 1.2 Field pieces that change how you drive

| Kind of feature | 2024 CRESCENDO | 2025 REEFSCAPE | 2026 REBUILT |
| --- | --- | --- | --- |
| Big solid obstacles on the floor | **STAGE**: 3 truss legs plus a centre core, one per alliance, "10 ft. 1 in." from its alliance wall (5.5 p27). **SUBWOOFER** against the wall below the SPEAKER, sticking out 3 ft ⅛ in [0.92 m] (5.6.1 p32) | **REEF**: a hexagon 5 ft 5½ in [1.66 m] across, one per alliance, "located 12 ft. away from the ALLIANCE WALL" (5.3 p23) | **HUB**: 47 x 47 in [1.19 m] box, one per alliance, 158.6 in [4.03 m] from its alliance wall (5.4 p22) |
| Bumps or ramps | none | none | **BUMP**: 4 of them, 73.0 in wide x 44.4 in deep x 6.513 in tall [1.854 x 1.128 x 0.165 m], two 15-degree ramps (5.5 p25) |
| Passages with a height limit | under the STAGE core: lowest clearance 2 ft 3⅞ in = 27.875 in [0.71 m] (5.5 p27) | under the BARGE truss: 5 ft 2 in = 62 in [1.57 m] above the carpet (5.4 p25). Hanging CAGES also block the floor: the bottom of a deep CAGE is only 3⅛ in [79 mm] up, a shallow one 2 ft 6⅛ in [0.77 m] (5.4.1 p26) | **TRENCH**: 4 of them, from the guardrail to the BUMP. Space under each arm is 50.34 in wide x 22.25 in tall [1.279 x 0.565 m] (5.6 p25) |
| Long barriers across the field | none | the **BARGE** spans the field at midfield: 29 ft 2 in wide, 3 ft 8 in deep, 8 ft 5 in tall [8.89 x 1.12 x 2.57 m], held up by legs outside the guardrail (5.4 p25) | the HUB, two BUMPS and two TRENCHES form a line across the field at each end of the NEUTRAL ZONE (5.3 p21; drawing sheet 4) |
| Low things on the floor | none mentioned | none mentioned | **DEPOT**: steel barriers 1.0 in tall (about 1.125 in [2.86 cm] with hook fastener), 42 x 27 in footprint (5.7 p26). **TOWER BASE**: a plate with edges about 0.2 to 0.3 in tall (5.8 p27) |
| Climb / endgame structure | STAGE: 3 chains per STAGE, whose lowest points are 2 ft 4¼ in [0.72 m] off the carpet, plus TRAPS and MICROPHONES (5.5 p27-29) | BARGE with 3 CAGES per alliance at 3 ft 5½ in, 7 ft ⅜ in and 10 ft 7⅜ in from midfield to CAGE centre (5.4 p25). Each team picks a shallow or deep CAGE (6.3.5 p46) | TOWER built into each alliance wall: 3 RUNGS centred 27.0, 45.0 and 63.0 in [0.686, 1.143, 1.600 m] off the floor (5.8 p27) |

### 1.3 Climbs and endgame scoring

| | 2024 | 2025 | 2026 |
| --- | --- | --- | --- |
| Park | PARK (BUMPERS partly in STAGE ZONE) = 1 pt (6.5.2 p46, Table 6-2 p49) | PARK in BARGE ZONE = 2 pts (6.5.2 p48, Table 6-2 p50) | none |
| Climb levels and points | ONSTAGE 3 pts, SPOTLIT 4, HARMONY +2 per extra robot on the same chain, TRAP 5 (p49) | shallow CAGE 6, deep CAGE 12 (p50) | LEVEL 1 = 15 pts in AUTO (max 2 robots) or 10 in TELEOP; LEVEL 2 = 20; LEVEL 3 = 30 (Table 6-4 p47) |
| What counts as climbed | only touching the allowed STAGE parts, a single chain, etc. (6.5.2 p46) | touching one and only one own CAGE, not touching the carpet or ANCHORS (6.5.2 p49) | L1: off the carpet and TOWER BASE. L2: BUMPER covers fully above the LOW RUNG. L3: fully above the MID RUNG (6.5.2 p46) |
| Climb in AUTO? | no | no | yes, LEVEL 1 only (6.5.2 p46) |

---

## 2. Match timing

| | 2024 | 2025 | 2026 |
| --- | --- | --- | --- |
| AUTO | 15 s (6.4 p45) | 15 s (6.4 p46) | 20 s (6.4 p44) |
| TELEOP | 2:15 = 135 s (6.4 p45) | 2:15 = 135 s (6.4 p47) | 2:20 = 140 s (6.4 p44) |
| Whole match | 2:30 (6.1 p41) | 2:30 (6.1 p41) | 2:40 (6.1 p39) |
| Pause between AUTO and TELEOP | "3-second delay ... for scoring purposes" (p45) | same (p47) | same (p44) |
| Endgame | not a named period; "Final 20 seconds" audio cue at 0:20 (Table p40) and rules that start in the last 20 s (G422, G424, G430) | not a named period; "Final 20 seconds" cue at 0:20 (Table p40); BARGE lights flash at 20 s left (p25); G428 | **END GAME** is a named period: last 30 s (Table 6-2 p44) |
| Shifts or transition periods | none (the AMP gives a 10-s "AMPLIFIED" window, 6.5.3 p47; Coopertition only in the first 45 s of TELEOP, p48) | none | TELEOP = TRANSITION SHIFT 10 s (2:20 to 2:10), then SHIFTS 1-4 of 25 s each (2:10 to 0:30), then END GAME 30 s (Table 6-2 p44). In the SHIFTS only one alliance's HUB is active, and it alternates; the alliance that scored more FUEL in AUTO is *inactive* in SHIFT 1 (6.4.1 p44-45) |
| Scoring counted after time ends | SPEAKER notes up to 5 s after TELEOP; STAGE judged 5 s after (6.5 p46) | 3 s (6.5 p47) | 3 s; FUEL also counts for 3 s after a HUB turns off (6.5 p45-46) |

---

## 3. Robot limits

| | 2024 | 2025 | 2026 |
| --- | --- | --- | --- |
| Name of the outline | FRAME PERIMETER (R101 p77) | ROBOT PERIMETER (R101 p77) | ROBOT PERIMETER (R101 p78) |
| Weight without BUMPERS and battery | 125.5 lb [56.9 kg] (R103 p78) | 115 lb [52.2 kg] (R103 p78) | 115.0 lb [52.16 kg] (R103 p78) |
| What is left out of that weight | BUMPERS; battery and its half of the Anderson connector (no more than 12 in of cable per leg); event location tags (R103) | same as 2024 (R103) | same, but the battery cable wording is "including wire" with no 12-in limit (R103 p79) |
| Weight with BUMPERS | no combined rule. BUMPERS alone ≤ 15 lb [6.8 kg] (R407 p86), so up to 140.5 lb [63.7 kg] is possible (**INFERRED**: 125.5 + 15) | 135 lb [61 kg] (R408 p88) | 135.0 lb [61.23 kg] (R408 p90) |
| Max perimeter (string around the frame) | 120 in [3.05 m] (R104 p78) | 120 in [3.05 m] (R104 p78) | 110.0 in [2.794 m] (R104 p79) |
| Max height at the start | 4 ft = 48 in [1.22 m] (R104 p78) | 3 ft 6 in = 42 in [1.07 m] (R104 p78) | 30 in [0.762 m] (R104 p79) |
| Max height during the match | 4 ft [1.22 m], measured as if on a flat floor (G413-A p66) | **none found.** Only the 42-in start limit. G415 (p68) limits horizontal extension only (see open question Q6) | 30.0 in [0.762 m], measured as if on a flat floor (R107 p81; enforced by G413 p67) |
| How far parts may reach out | 12 in [0.30 m] beyond the FRAME PERIMETER (R105 p78, G413-B p66) | 1 ft 6 in = 18 in [0.457 m] (R105 p78, G415 p68) | 12 in [0.3048 m] (R105 p79) **and only over one side at a time** (R106 p79) |
| Bumpers lifted by mechanisms | covered by R402 Example 2 (p85) | (G414: BUMPERS must be in the BUMPER ZONE, p68) | extensions may not push on the carpet, BUMPS or TOWER BASE so that BUMPERS leave the BUMPER ZONE (R108 p81, G410 p66) |

### 3.1 Bumpers

| | 2024 | 2025 | 2026 |
| --- | --- | --- | --- |
| BUMPER ZONE (where the bumper must sit) | from the floor up to 7½ in [0.19 m], measured as if on a flat floor (R402 p85) | 2½ to 5¾ in [63 to 146 mm] off the floor; padding plus backing must fill it, measured as if on a flat floor (R405 p86-87) | 2.5 to 5.75 in [6.35 to 14.61 cm], measured "relative to whatever surface the ROBOT is currently driving on" (R405 p89) |
| How they are built | fixed recipe: ¾ in plywood backing, 5 ± ½ in tall, plus a stacked pair of 2½ in pool noodles, covered in cloth (R408 p86-88) | flexible: padding at least 2¼ in deep and 4½ in tall, made of pool noodles (hollow or solid), backer rod, polyethylene or EVA foam, or foam floor tiles; backing at least 4½ in tall; cloth cover (R402 p84-85) | same as 2025, but pool noodles must be **solid** (R402 p86) |
| How far bumpers may stick out | not stated as one number. About 3¼ in (**INFERRED**: ¾ in wood + 2½ in noodle, before cloth). Hard parts ≤ 1 in past the frame (R408-B p87) | ≤ 4 in [101 mm] from the ROBOT PERIMETER (R403 p86). Hard parts ≤ 1¼ in (R404); padding ≥ 2 in past hard parts | ≤ 4.0 in [10.16 cm] (R403 p88). Hard parts ≤ 1.25 in (R404); hard parts may sit any distance *inside* the perimeter (R404 p88) |
| Gaps allowed | < ½ in between segments (R401 p85) | < 1¼ in (R401 p84) | < 1.25 in, plus ONE bigger gap if at least 5.0 in of perimeter on each side of every corner is covered (R401 p85) |
| Weight | ≤ 15 lb per set (R407 p86) | counted in the 135 lb total (R408) | counted in the 135 lb total (R408) |
| Inspection tolerance | n/a | ±¼ in on all bumper sizes (8.4 p84) | ±0.25 in (8.4 p85) |

---

## 4. Zones and driving rules

### 4.1 Where robots start

| | 2024 | 2025 | 2026 |
| --- | --- | --- | --- |
| Start rule | BUMPERS fully inside the ROBOT STARTING ZONE (G303-D p63) | BUMPERS overlap the ROBOT STARTING LINE (G303-D p64) | BUMPERS overlap the ROBOT STARTING LINE **and** the robot does not touch a BUMP (G303-D, E p63) |
| Where that is | ROBOT STARTING ZONE: 6 ft 4⅛ in x 23 ft 8⅛ in [1.93 x 7.21 m], against the alliance wall (5.2 p24) | a black line across the field between the REEF and the BARGE, 7 ft 4 in [2.24 m] from the REEF (5.2 p22) | an alliance-coloured line across the field at the edge of the ALLIANCE ZONE, in front of the two BUMPS and the HUB (5.3 p21). Its outer edge is 156.61 in from the alliance wall (drawing sheet 3) |
| Pre-loaded game pieces | 1 NOTE (G303-H p63) | 1 CORAL (G303-H p64) | up to 8 FUEL (G303-I p63) |
| Points for leaving | LEAVE 2 pts: BUMPERS completely clear the starting zone at any time in AUTO (6.5.2 p46) | LEAVE 3 pts: BUMPERS no longer touch the line at the end of AUTO (6.5.2 p48) | no LEAVE points (Table 6-4 p47) |

### 4.2 Limits in AUTO

| 2024 | 2025 | 2026 |
| --- | --- | --- |
| G405 (p64): with BUMPERS fully across the CENTER LINE, may not touch an opponent or a NOTE in the opponent's WING. TECH FOUL. G403: only 1 NOTE at a time. G404: no long shots into own WING from outside it | G403 (p65): with BUMPERS fully across the BARGE ZONE, may not touch an opponent. MAJOR FOUL. G405: may not touch the opponent's CAGES | G403 (p64): may not *completely* cross the CENTER LINE. MAJOR FOUL, plus 1 more for each contact with an opponent |

### 4.3 Protected areas (opponents may not touch you there)

| 2024 | 2025 | 2026 |
| --- | --- | --- |
| G422 PODIUM, *before* the last 20 s (p71). G423 SOURCE ZONE / AMP ZONE (p71). G424 STAGE: a robot off the carpet in its STAGE ZONE, or anyone in the opponent's STAGE ZONE in the last 20 s; 2 TECH FOULS + ENSEMBLE RP (p71-72) | G427 BARGE ZONE and REEF ZONE at all times (p72). G428 a robot touching its CAGE in the last 20 s; MAJOR FOUL + BARGE RP (p72) | G420 a robot touching its TOWER in the last 30 s (p73). MAJOR FOUL, and LEVEL 3 points for the opponent if it is off the ground. No other protected zone. Note G415 (p69): the accidental-damage rule only applies to a robot whose BUMPERS are completely *outside* its own ALLIANCE ZONE, so a defender inside its own ALLIANCE ZONE is exempt from G415 (G416, intentional or reckless damage, still applies everywhere) |

### 4.4 Other rules that change where or how you drive

| Topic | 2024 | 2025 | 2026 |
| --- | --- | --- | --- |
| Pinning | 5-second count; ends after 6 ft [1.83 m] apart or moved 6 ft (G420 p70-71) | 3-second count; 6 ft (G425 p71) | 3-second count; 72.0 in [1.83 m] (G418 p72) |
| Defenders | no limit | **only 1 robot** may be fully on the opponent's side past the BARGE ZONES (G421 p70) | no limit |
| Where you may score from | G414: no full-court shots from the opponent's WING (p68) | G412: CORAL may only be launched with BUMPERS partly in own REEF ZONE (p67) | G407: may only launch into the HUB with BUMPERS partly or fully in own ALLIANCE ZONE (p65) |
| How many game pieces you may carry | 1 NOTE (G409 p65) | 1 CORAL + 1 ALGAE (G409 p66) | **any number** (5.10 p32) |
| Teamwork blocking | 2 robots may not close off major parts of the game (G421 p71) | same (G426 p72) | same; examples include blocking both TRENCHES or both BUMPS (G419 p72) |
| Climbing on partners | allowed (HARMONY) | allowed (another ROBOT qualified for CAGE points, p49) | robots may not fully support a partner to climb (G414 p69) |
| Catching from the goal | n/a | n/a | may not catch FUEL coming out of the HUB, e.g. sitting under the HUB (G408 p65-66) |
| Foul values | FOUL 2, TECH FOUL 5 (Table 6-3 p49) | MINOR 2, MAJOR 6 (Table 6-3 p50) | MINOR 5, MAJOR 15 (Table 6-6 p49) |
| Time words | MOMENTARY < ~3 s, CONTINUOUS > ~10 s (6.8 p53) | same (6.8 p55) | same (6.8 p53) |

---

## 5. Game pieces

| | 2024 | 2025 | 2026 |
| --- | --- | --- | --- |
| Type | NOTE: orange foam ring, 14 in outer / 10 in inner diameter, 2 in thick, 8.3 ± 0.2 oz [235 g] (5.7 p34). HIGH NOTE: same, with white tape | CORAL: PVC pipe 11⅞ in long, 4½ in outside diameter, 1.1 to 1.8 lb (5.7.1 p33). ALGAE: rubber ball 16.25 in [413 mm] (5.7.2 p34) | FUEL: foam ball 5.91 in [15.0 cm], 0.448 to 0.500 lb [0.203 to 0.227 kg] (5.10.1 p32-33) |
| How many | 107 NOTES + 6 HIGH NOTES (3 on each AMP) (6.3.4 p45) | 126 CORAL + 18 ALGAE (6.3.4 p45) | 504 FUEL, can rise to 600 at championships (6.3.4 p43) |
| Where they start | 45 in each SOURCE AREA; 3 on WING SPIKE MARKS per alliance; 5 on CENTER LINE SPIKE MARKS; 1 preload per robot (p45) | 1 on each of 6 CORAL MARKS; 1 preload per robot; 57 to 60 behind each CORAL STATION. ALGAE: 6 per REEF on branches, plus 1 on top of each marked CORAL (p45) | 24 in each DEPOT; 24 in each OUTPOST CHUTE; up to 8 preloaded per robot; 360 to 408 in the NEUTRAL ZONE inside a box about 206 x 72 in [5.23 x 1.83 m], split by a 2-in divider (6.3.4 p43) |
| Fed in during the match | through the SOURCE (G429 p73) | CORAL through the CORAL STATION; ALGAE by the HUMAN PLAYER in the PROCESSOR AREA (G433 p73) | through the CHUTE, the bottom OUTPOST opening, or thrown over the wall from the OUTPOST AREA (G425 p74); the HUB also throws scored FUEL back into the NEUTRAL ZONE (5.4 p22-23) |

---

## 6. Trends and what they mean for the simulator

### 6.1 What stayed the same (safe defaults)

- **Carpet**: the same Neyland II low-pile carpet every year, so one grip (friction) value for
  the carpet is reasonable.
- **Field size**: always about 26 to 27 ft wide and 54 to 58 ft long. The 2024 and 2026 lengths
  are almost the same (651.25 and 651.22 in).
- **Weight limit without bumpers and battery**: 115 lb in 2025 and 2026 (125.5 lb in 2024).
- **Weight with bumpers**: 135 lb in 2025 and 2026.
- **BUMPER ZONE** 2.5 to 5.75 in, and bumpers no more than 4 in past the perimeter: the same in
  2025 and 2026.
- **Pin release distance**: 6 ft = 72 in every year.
- **Pause between AUTO and TELEOP**: 3 seconds every year.
- **Endgame protection**: every year an alliance's climbers are protected at the end (20 s, 20 s,
  then 30 s).
- **Fields have two halves** (red and blue). In 2026 the red half is the blue half **rotated
  180 degrees** around the field centre (confirmed with the AprilTag table, drawing sheet 11).

### 6.2 Ranges our data files must handle

| Value | Lowest | Highest |
| --- | --- | --- |
| Field length | 650.12 in [16.51 m] (2026 AndyMark) | 690.875 in [17.55 m] (2025) |
| Field width | 316.64 in [8.04 m] (2026 AndyMark) | 323.25 in [8.21 m] (2024) |
| AUTO length | 15 s | 20 s |
| TELEOP length | 135 s | 140 s |
| Endgame window | 20 s | 30 s |
| Max perimeter | 110 in | 120 in |
| Max height (start) | 30 in | 48 in |
| Max height (in match) | 30 in | 48 in, or no limit (2025) |
| Extension past the perimeter | 12 in (one side only in 2026) | 18 in |
| Overhead clearance of passages | 22.25 in (2026 TRENCH) | 62 in (2025 BARGE truss) |
| Ramp height and angle | 0 (no ramps 2024-25) | 6.513 in, 15 degrees (2026) |
| Game pieces on the field | 113 (2024) | 504 to 600 (2026) |
| Pieces a robot may carry | 1 | unlimited |

### 6.3 New kinds of features each year (things the data format must describe)

- **2024**:
  - A field boundary that is **not a rectangle** (angled SOURCE corners, AMP pocket).
  - A **structure you can drive under** only if you are short enough (STAGE, 27.875 in).
  - **Chains** as climbing targets.
  - Zones with odd shapes (hexagonal STAGE ZONE, parallelogram SOURCE ZONE).
  - **Shot-location rules** (WING).
- **2025**:
  - An overhead **barrier spanning the whole field** with gaps underneath.
  - **Hanging objects** (CAGES) with two possible heights picked by each team before the match.
  - A **limit on how many defenders** can be on one side.
  - **No in-match height limit**.
  - Angled corner stations.
- **2026**:
  - **Bumps you drive over** (15-degree ramps, 6.5 in tall).
  - **Height-limited tunnels** (TRENCH, 22.25 in).
  - **Low barriers** you might drive over (DEPOT 1.125 in, TOWER BASE edges 0.2-0.3 in).
  - **Time-based scoring windows** (HUB active/inactive shifts that depend on the AUTO result).
  - **Unlimited game pieces** carried.
  - Climbing in **AUTO**.
  - The BUMPER ZONE is now measured **relative to the surface the robot is on**.

So the field file needs (at least):

1. A boundary given as a **polygon**, not just length x width.
2. Obstacles given as polygons, each with a **height range**. A robot can pass if its height is
   below the bottom of the obstacle. Robots are always blocked by solid parts that reach the floor.
3. **Ramps/bumps** with a profile (height, angle, which way they slope).
4. **Low floor features**, with a "drivable?" flag.
5. **Zones** (polygons) with **rules that can depend on time** (e.g. "protected only in the last
   30 s").
6. **Climb structures** with levels and heights.
7. **Game piece staging points**.
8. **Alliance symmetry** (rotation or mirror), so we only describe one half.

### 6.4 Recommended default values

| Setting | Recommended default | Why |
| --- | --- | --- |
| Bumper thickness (how far past the frame) | **3.25 in [0.083 m]** | **INFERRED**/our choice. It equals the 2024 fixed build (¾ in wood + 2½ in noodle). It sits inside the 2025-26 allowed range: padding at least 2.25 in, total at most 4.0 in (R402, R403). Users can change it |
| Max robot weight | **115 lb without bumpers and battery; 135 lb [61.23 kg] with bumpers** | 2025 and 2026 R103 and R408. The battery is extra and its weight is not in the manual text (see Q9) |
| Default sim mass | 135 lb + battery | **INFERRED**: most competitive robots are built near the limit. The real number should come from the robot file |
| Max frame perimeter | 110 in (2026), allow up to 120 in | R104 in each year |
| Default frame | 27 x 27 in (perimeter 108 in) | **INFERRED**/our choice: fits the 110-in limit of 2026 and the 120-in limit of 2024-25 |
| Max height | 30 in (2026) | R107 2026. Show a warning if the robot is too tall for a passage (2026 TRENCH needs ≤ 22.25 in) |
| Extension limit | 12 in, one side | R105/R106 2026 (2025 was 18 in) |
| BUMPER ZONE | 2.5 to 5.75 in | R405 2025 and 2026 |
| Match timing | AUTO 20 s, TELEOP 140 s, END GAME 30 s | 2026 Table 6-2. Kept per season in the rules file |

---

## 7. Open questions

These are places where the manuals are unclear, disagree with the drawings, or leave out
something the simulator needs. Each one could be asked in the official Q&A or checked at kickoff.

1. **2026 NEUTRAL ZONE depth.** The manual says "283in deep" (5.3 p21 and the glossary p164). The
   drawings put the HUB/TRENCH far faces 120.00 in from the centre line on each side (sheet 3),
   which makes the zone 240 in deep (205.61 to 445.61 in from the blue wall). These cannot both
   be right. We use the drawing (240 in) and flag the manual number.
2. **2026 TRENCH opening width.**
   - Manual: 50.34 in (5.6 p25).
   - Drawing sheet 4: 50.67 in on one side, 50.35 in on the other.
   - Controlled dimension: 50.34 in, +2/−2 (sheet 8).
   - AndyMark field: 49.86 in (sheet 6) and 49.82 in (sheet 10).

   The manual's "65.65in wide" TRENCH is wider than the 50.34 + 12.00 = 62.34 in we can find on
   the field side. The rest is probably at the guardrail.
3. **2026 BUMP position.** The BUMP is 44.4 in deep and the HUB/TRENCH line is 47.0 in deep.
   From the drawing's linework the BUMP is centred on the HUB (**INFERRED**). That leaves about
   1.3 in of carpet between the starting line and the BUMP toe, and G303-E forbids touching the
   BUMP at the start.
4. **2026 BUMPER ZONE on a ramp.** R405 (p89) now measures "relative to whatever surface the
   ROBOT is currently driving on". How is that judged while a robot is half on a 15-degree BUMP?
   This matters for tall robots and G409-E/G410 calls.
5. **2026 DEPOT and TOWER BASE: can robots drive over them?** DEPOT barriers are about 1.125 in
   tall and TOWER BASE edges are 0.2-0.3 in (p26-27). No rule says whether driving over them is
   allowed or expected. For now we treat the DEPOT as drivable-with-care and the TOWER BASE as
   drivable.
6. **2025 in-match height limit.** R105's note (p79) says "See section 7.4.3 ROBOT for height and
   extension restrictions", but the only expansion rule there (G415 p68) is horizontal (18 in).
   We found no vertical limit during the 2025 match. Confirm it was intentional.
7. **2024 total weight.** There is no "with bumpers" limit in 2024. The 140.5 lb is our sum of
   R103 (125.5 lb) and R407 (bumpers ≤ 15 lb).
8. **Reference points for distances.** "STAGE ... 10 ft. 1 in. from its corresponding ALLIANCE
   WALL" (2024 p27) and "REEF ... located 12 ft. away from the ALLIANCE WALL" (2025 p23) do not
   say whether they mean the centre or the nearest face. We need the 2024 and 2025 drawings to
   place them exactly.
9. **Battery weight.** It is excluded from the weight limit every year, but no weight is given in
   the rule text we read. Take it from the battery spec sheet in `specs/`.
10. **2026 TOWER support arms.** The support arms run from the UPRIGHTS back to the TOWER WALL
    "between approximately 28.40in and 43.38in off the floor" (p27). That is lower than the
    30-in robot height limit, so a full-height robot cannot drive fully under them. Their
    top-view footprint is not dimensioned. We drew it as INFERRED in the geometry file.
11. **Small drawing differences (2026).**
    - The red DEPOT centre is 75.93 in from the field centre line (sheet 3, left side).
      Rotational symmetry from the blue side (82.84 + 87.38 in) gives 76.01 in, a 0.08 in
      difference.
    - The centre line to HUB far face is 120.00 in (sheet 3 reference) but 119.16 + 1.00 =
      120.16 in (sheet 7 controlled).

    Both are within the stated tolerances.
12. **Manual versions.** We used the PDFs as downloaded. 2026 is "TU22". The 2024 and 2025 files
    have mixed section revision labels (e.g. 2024 section 5 "V8", 2025 section 5 "V4"). Team
    Updates after these versions could change numbers.
