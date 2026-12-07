# Field import report: 2023 CHARGED UP

CAD: `cad/2023/field_2023.glb`. Size 16.5418 x 8.0137 m.

## How the CAD was placed

- field center = middle of the perimeter assembly
- blue assemblies average x 12.18 m (5), red 4.35 m (5) before turning: turned 180 degrees so blue is at x = 0
- floor (largest level surface, 220 m² of triangles) at z = 0.005 m in the CAD
- scoring table at y = -1.87 m: OK (y = 0 side)

## Review file: CAD vs manual

- OK   GRID (Blue Grid (GE-23000) <1>): x_len CAD 1.400 m, manual 1.429 m
- OK   GRID (Blue Grid (GE-23000) <1>): y_len CAD 5.520 m, manual 5.486 m
- OK   GRID (Blue Grid (GE-23000) <1>): height CAD 1.227 m, manual 1.168 m
- OK   GRID (Red Grid (GE-23000) <1>): x_len CAD 1.382 m, manual 1.429 m
- OK   GRID (Red Grid (GE-23000) <1>): y_len CAD 5.520 m, manual 5.486 m
- OK   GRID (Red Grid (GE-23000) <1>): height CAD 1.227 m, manual 1.168 m
- DIFF CHARGE STATION (Charging Station (GE-23300) <1>): x_len CAD 1.640 m, manual 1.934 m
- OK   CHARGE STATION (Charging Station (GE-23300) <1>): y_len CAD 2.520 m, manual 2.470 m
- OK   CHARGE STATION (Charging Station (GE-23300) <2>): x_len CAD 1.880 m, manual 1.934 m
- OK   CHARGE STATION (Charging Station (GE-23300) <2>): y_len CAD 2.520 m, manual 2.470 m
- OK   BARRIER (Barrier (GE-23400) <1>): x_len CAD 2.240 m, manual 2.235 m
- OK   BARRIER (Barrier (GE-23410) <1>): x_len CAD 2.280 m, manual 2.235 m
- OK   DOUBLE SUBSTATION (Double Substation (GE-23100) <1>): x_len CAD 0.400 m, manual 0.356 m
- OK   DOUBLE SUBSTATION (Double Substation (GE-23100) <1>): y_len CAD 2.520 m, manual 2.438 m
- OK   DOUBLE SUBSTATION (Double Substation (GE-23100) <1>): height CAD 1.984 m, manual 1.981 m
- OK   DOUBLE SUBSTATION (Double Substation (GE-23100) <2>): x_len CAD 0.382 m, manual 0.356 m
- OK   DOUBLE SUBSTATION (Double Substation (GE-23100) <2>): y_len CAD 2.520 m, manual 2.438 m
- OK   DOUBLE SUBSTATION (Double Substation (GE-23100) <2>): height CAD 1.984 m, manual 1.981 m

## Assemblies

| CAD assembly | Used as | Elements made |
| --- | --- | --- |
| Barrier (GE-23400) <1> | element | red_barrier_ge_23400_1, red_barrier_ge_23400_bump_1, red_barrier_ge_23400_bump_2, red_barrier_ge_23400_bump_3 (flat parts 0.25 m², ignored) |
| Barrier (GE-23410) <1> | element | blue_barrier_ge_23410_1, blue_barrier_ge_23410_bump_1, blue_barrier_ge_23410_bump_2, blue_barrier_ge_23410_bump_3 (flat parts 0.25 m², ignored) |
| Blue Grid (GE-23000) <1> | element | blue_blue_grid_ge_23000_1, blue_blue_grid_ge_23000_2, blue_blue_grid_ge_23000_3, blue_blue_grid_ge_23000_4, blue_blue_grid_ge_23000_5, blue_blue_grid_ge_23000_6 (+7) |
| Blue Grid Front Tape <1> | tape | blue_grid_front_tape_1, blue_grid_front_tape_2 |
| Blue Scoring Zone Tape Line <1> | tape | blue_scoring_zone_tape_line_1, blue_scoring_zone_tape_line_2, blue_scoring_zone_tape_line_3, blue_scoring_zone_tape_line_4 |
| Blue Single Substation (GE-23200) <1> | element | red_blue_single_substation_ge_23200_passage_1 |
| Blue Staged Game Pieces <1> | skip | - |
| Charging Station (GE-23300) <1> | element | blue_charging_station_ge_23300_1, blue_charging_station_ge_23300_bump_1, blue_charging_station_ge_23300_bump_2 (flat parts 0.37 m², ignored) |
| Charging Station (GE-23300) <2> | element | red_charging_station_ge_23300_1, red_charging_station_ge_23300_bump_1, red_charging_station_ge_23300_bump_2, red_charging_station_ge_23300_passage_1, red_charging_station_ge_23300_passage_2, red_charging_station_ge_23300_passage_3 (+1) (flat parts 0.1 m², ignored) |
| Double Substation (GE-23100) <1> | element | blue_double_substation_ge_23100_1, blue_double_substation_ge_23100_bump_1, blue_double_substation_ge_23100_bump_2, blue_double_substation_ge_23100_passage_1, blue_double_substation_ge_23100_passage_2, blue_double_substation_ge_23100_passage_3 (+2) |
| Double Substation (GE-23100) <2> | element | red_double_substation_ge_23100_1, red_double_substation_ge_23100_bump_1, red_double_substation_ge_23100_bump_2, red_double_substation_ge_23100_passage_1, red_double_substation_ge_23100_passage_2, red_double_substation_ge_23100_passage_3 (+1) |
| Driver Station Wall (FE-2023-03) <1> | perimeter | - |
| Driver Station Wall (FE-2023-03) <2> | perimeter | - |
| FE-00300 (1) <1> | element | - (flat parts 0.26 m², ignored) |
| FE-00300 <1> | element | - (flat parts 0.26 m², ignored) |
| GE-23500 (1) <1> | element | - (flat parts 0.09 m², ignored) |
| GE-23500 <1> | element | - (flat parts 0.09 m², ignored) |
| Loading Station Zone Tape Line <1> | tape | loading_station_zone_tape_line_1, loading_station_zone_tape_line_2, loading_station_zone_tape_line_3, loading_station_zone_tape_line_4 |
| Red Grid (GE-23000) <1> | element | red_red_grid_ge_23000_1, red_red_grid_ge_23000_2, red_red_grid_ge_23000_3, red_red_grid_ge_23000_4, red_red_grid_ge_23000_5, red_red_grid_ge_23000_6 (+5) (flat parts 0.01 m², ignored) |
| Red Grid Front Tape <1> | tape | red_grid_front_tape_1, red_grid_front_tape_2 |
| Red Loading Station Zone Tape Line <1> | tape | red_loading_station_zone_tape_line_1, red_loading_station_zone_tape_line_2, red_loading_station_zone_tape_line_3, red_loading_station_zone_tape_line_4 |
| Red Scoring Zone Tape Line <1> | tape | red_scoring_zone_tape_line_1, red_scoring_zone_tape_line_2, red_scoring_zone_tape_line_3, red_scoring_zone_tape_line_4 |
| Red Single Substation (GE-23270) <1> | element | blue_red_single_substation_ge_23270_passage_1, blue_red_single_substation_ge_23270_passage_2, blue_red_single_substation_ge_23270_passage_3, blue_red_single_substation_ge_23270_passage_4 |
| Red Stage Gamed Pieces <1> | skip | - |
| Scoring Table-side Field Wall (FE-2023-02) <1> | perimeter | - |
| Staging Mark Tape <1> | tape | staging_mark_tape_1, staging_mark_tape_2 |
| Staging Mark Tape <2> | tape | staging_mark_tape_3, staging_mark_tape_4 |
| Staging Mark Tape <3> | tape | staging_mark_tape_5, staging_mark_tape_6 |
| Staging Mark Tape <4> | tape | staging_mark_tape_7, staging_mark_tape_8 |
| Staging Mark Tape <5> | tape | staging_mark_tape_9, staging_mark_tape_10 |
| Staging Mark Tape <6> | tape | staging_mark_tape_11, staging_mark_tape_12 |
| Staging Mark Tape <7> | tape | staging_mark_tape_13, staging_mark_tape_14 |
| Staging Mark Tape <8> | tape | staging_mark_tape_15, staging_mark_tape_16 |
| Substation-side Field Wall (FE-2023-04) <1> | perimeter | - |
| occurrence of Carpet (FE-2023-01) | skip | - |
| occurrence of Centerline Tape | tape | centerline_tape_1 |
| occurrence of Cube v3 | skip | - |
| occurrence of FE-00307 | element | blue_fe_00307_1, red_fe_00307_1 |
| occurrence of Scoring Table | skip | - |
| occurrence of Tape_AllianceAreaFront | tape | - |
| occurrence of Tape_AllianceSubstationDivider | tape | - |
| occurrence of Tape_StartingLine | tape | - |
| occurrence of Tape_SubstationAreaOuter | tape | - |
| occurrence of Traffic Cone v2 | skip | - |

## Check each element

Every element says `review: auto`. Check it against the drawings and the manual, fix its
type and name (climbs and zones are never detected automatically), then change it to
`review: checked`.

| id | type | height m | clearance m | note |
| --- | --- | --- | --- | --- |
| blue_grid_1 | obstacle | 1.1684 |  |  |
| red_grid_1 | obstacle | 1.1684 |  |  |
| blue_charge_station_bump_1 | bump | 0.2318 |  | ESTIMATE: the motion profile treats it as a fixed bump with its top LEVEL; in playback the top tips up to 15 deg toward the robot and sways back (drawing only). |
| red_charge_station_bump_1 | bump | 0.2318 |  | ESTIMATE: the motion profile treats it as a fixed bump with its top LEVEL; in playback the top tips up to 15 deg toward the robot and sways back (drawing only). |
| red_barrier_1 | obstacle | 0.3112 |  |  |
| blue_barrier_1 | obstacle | 0.3112 |  |  |
| blue_double_substation_1 | obstacle | 1.9836 |  |  |
| red_double_substation_1 | obstacle | 1.9836 |  |  |
