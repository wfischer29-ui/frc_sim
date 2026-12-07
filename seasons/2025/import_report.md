# Field import report: 2025 REEFSCAPE

CAD: `cad/2025/field_2025.glb`. Size 17.5482 x 8.0518 m.

## How the CAD was placed

- field center = middle of the perimeter assembly
- blue assemblies average x 4.49 m (1), red 13.06 m (1) before turning: already blue at x = 0
- floor (largest level surface, 217 m² of triangles) at z = 0.000 m in the CAD
- scoring table at y = -1.85 m: OK (y = 0 side)

## Review file: CAD vs manual

- OK   REEF (REEF (GE-25300) <1>): from_wall CAD 3.628 m, manual 3.658 m
- OK   REEF (REEF (GE-25300) <1>): x_len CAD 1.720 m, manual 1.664 m
- OK   REEF (REEF (GE-25300) <1>): y_len CAD 1.960 m, manual 1.921 m
- OK   REEF (REEF (GE-25300) <2>): from_wall CAD 3.640 m, manual 3.658 m
- OK   REEF (REEF (GE-25300) <2>): x_len CAD 1.720 m, manual 1.664 m
- OK   REEF (REEF (GE-25300) <2>): y_len CAD 1.960 m, manual 1.921 m

## Assemblies

| CAD assembly | Used as | Elements made |
| --- | --- | --- |
| BARGE (GE-25200) <1> | element | barge_ge_25200_1, barge_ge_25200_2, barge_ge_25200_3, barge_ge_25200_4, barge_ge_25200_5, barge_ge_25200_passage_1 (+114) |
| CORAL HOLDER (GE-25410) <1> | skip | - |
| CORAL HOLDER (GE-25410) <2> | skip | - |
| CORAL HOLDER (GE-25410) <3> | skip | - |
| CORAL HOLDER (GE-25410) <4> | skip | - |
| CORAL STATION (GE-25000) <1> | element | red_coral_station_ge_25000_1, red_coral_station_ge_25000_passage_1, red_coral_station_ge_25000_passage_2, red_coral_station_ge_25000_passage_3, red_coral_station_ge_25000_passage_4, red_coral_station_ge_25000_passage_5 (+1) |
| CORAL STATION (GE-25000) <2> | element | red_coral_station_ge_25000_2, red_coral_station_ge_25000_passage_7, red_coral_station_ge_25000_passage_8, red_coral_station_ge_25000_passage_9, red_coral_station_ge_25000_passage_10, red_coral_station_ge_25000_passage_11 |
| CORAL STATION (GE-25000) <3> | element | blue_coral_station_ge_25000_1, blue_coral_station_ge_25000_passage_1, blue_coral_station_ge_25000_passage_2, blue_coral_station_ge_25000_passage_3, blue_coral_station_ge_25000_passage_4, blue_coral_station_ge_25000_passage_5 (+1) |
| CORAL STATION (GE-25000) <4> | element | blue_coral_station_ge_25000_2, blue_coral_station_ge_25000_passage_7, blue_coral_station_ge_25000_passage_8, blue_coral_station_ge_25000_passage_9, blue_coral_station_ge_25000_passage_10, blue_coral_station_ge_25000_passage_11 (+1) |
| Carpet & Tape Markings <1> | tape | carpet_tape_markings_1, carpet_tape_markings_2, carpet_tape_markings_3, carpet_tape_markings_4, carpet_tape_markings_5, carpet_tape_markings_6 (+297) (not tape, skipped: CARPET (FE-2024-01), Scoring Table) |
| DRIVER STATIONS (FE-2025-03) <1> | perimeter | - |
| DRIVER STATIONS (FE-2025-03) <2> | perimeter | - |
| FIELD WALL (FE-2025-02) <1> | perimeter | - |
| FIELD WALL (FE-2025-02) <2> | perimeter | - |
| PROCESSOR (GE-25100) <1> | element | red_processor_ge_25100_1 |
| PROCESSOR (GE-25100) <2> | element | blue_processor_ge_25100_1 |
| REEF (GE-25300) <1> | element | red_reef_ge_25300_1 |
| REEF (GE-25300) <2> | element | blue_reef_ge_25300_1 |
| occurrence of ALGAE (GE-25501) | skip | - |
| occurrence of CORAL (GE-25500) | skip | - |

## Check each element

Every element says `review: auto`. Check it against the drawings and the manual, fix its
type and name (climbs and zones are never detected automatically), then change it to
`review: checked`.

| id | type | height m | clearance m | note |
| --- | --- | --- | --- | --- |
| barge_1 | obstacle | 2.5669 |  | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_2 | obstacle | 1.9246 |  | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_3 | obstacle | 1.925 |  | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_4 | obstacle | 1.9247 |  | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_5 | obstacle | 1.9249 |  | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_1 | passage | 1.9252 | 0.7652 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_2 | passage | 1.9254 | 0.7652 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_3 | passage | 2.2621 | 1.5763 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_4 | passage | 2.2621 | 1.5763 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_5 | passage | 1.9967 | 1.644 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_6 | passage | 1.9961 | 1.644 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_7 | passage | 1.9227 | 1.6012 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_8 | passage | 2.0035 | 1.6483 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_9 | passage | 2.0035 | 1.6483 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_10 | passage | 2.2621 | 1.7008 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_11 | passage | 2.2621 | 1.7008 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_12 | passage | 2.1389 | 1.7008 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_13 | passage | 2.1388 | 1.7008 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_14 | passage | 2.1389 | 1.7008 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_15 | passage | 2.1388 | 1.7008 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_16 | passage | 2.1559 | 1.7077 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_17 | passage | 2.1053 | 1.7077 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_18 | passage | 2.1559 | 1.7077 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| blue_barge_passage_1 | passage | 2.2621 | 1.8536 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| blue_barge_passage_2 | passage | 2.2621 | 1.8254 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| blue_barge_passage_3 | passage | 2.2621 | 1.8525 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_19 | passage | 2.2621 | 1.8814 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_20 | passage | 2.5669 | 1.8814 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_21 | passage | 2.2621 | 1.8814 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_22 | passage | 2.2621 | 1.8811 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_23 | passage | 1.9224 | 1.8811 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_24 | passage | 1.9224 | 1.8811 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_25 | passage | 1.9226 | 1.8811 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_26 | passage | 1.9228 | 1.8811 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_27 | passage | 1.9229 | 1.8811 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_28 | passage | 1.9231 | 1.8811 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_29 | passage | 1.9233 | 1.8811 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_30 | passage | 1.923 | 1.8811 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_31 | passage | 1.9228 | 1.8811 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_32 | passage | 1.9227 | 1.8811 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_33 | passage | 1.9225 | 1.8811 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_34 | passage | 1.9224 | 1.8811 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_35 | passage | 1.9225 | 1.8811 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_36 | passage | 1.9225 | 1.8811 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_37 | passage | 1.9227 | 1.8811 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_38 | passage | 1.9229 | 1.8811 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_39 | passage | 1.923 | 1.8811 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_40 | passage | 1.9233 | 1.8811 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_41 | passage | 1.9231 | 1.8811 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_42 | passage | 1.9228 | 1.8811 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_43 | passage | 1.9226 | 1.8811 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_44 | passage | 1.9225 | 1.8811 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_45 | passage | 2.2621 | 1.8811 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_46 | passage | 2.2621 | 1.8843 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_47 | passage | 2.2621 | 1.8843 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_48 | passage | 2.2621 | 1.8004 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_49 | passage | 2.2621 | 1.8047 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_50 | passage | 2.2621 | 1.8047 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| blue_barge_passage_4 | passage | 2.2621 | 1.9218 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| blue_barge_passage_5 | passage | 2.2621 | 1.9219 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_51 | passage | 2.2621 | 1.9051 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_52 | passage | 2.5669 | 1.9073 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_53 | passage | 2.5669 | 1.9054 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_54 | passage | 2.2621 | 1.9055 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_55 | passage | 2.0222 | 1.9393 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_56 | passage | 2.0222 | 1.9394 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_57 | passage | 2.0222 | 1.9393 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_58 | passage | 2.0222 | 1.9394 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_59 | passage | 2.2621 | 1.9006 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_60 | passage | 2.0035 | 1.9433 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_61 | passage | 2.0035 | 1.9432 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_62 | passage | 2.5669 | 1.903 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_63 | passage | 2.5669 | 1.9013 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_64 | passage | 2.0037 | 1.9433 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_65 | passage | 2.004 | 1.9431 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_66 | passage | 2.2621 | 1.9004 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| red_barge_passage_1 | passage | 1.9963 | 1.9437 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| red_barge_passage_2 | passage | 1.9963 | 1.9437 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| blue_barge_passage_6 | passage | 2.2621 | 2.0083 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| blue_barge_passage_7 | passage | 2.2621 | 2.0088 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_67 | passage | 2.1388 | 2.0196 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_68 | passage | 2.139 | 2.0194 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_69 | passage | 2.1389 | 2.0192 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_70 | passage | 2.1388 | 2.0191 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_71 | passage | 2.1389 | 2.0196 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_72 | passage | 2.139 | 2.0194 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_73 | passage | 2.1389 | 2.0192 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_74 | passage | 2.1407 | 2.0188 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_75 | passage | 2.1055 | 2.0012 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_76 | passage | 2.1054 | 2.0012 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_77 | passage | 2.1053 | 2.001 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_78 | passage | 2.1053 | 2.0009 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_79 | passage | 2.1055 | 2.0012 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_80 | passage | 2.1054 | 2.0011 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_81 | passage | 2.1053 | 2.001 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_82 | passage | 2.1064 | 2.0009 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| blue_barge_passage_8 | passage | 2.2387 | 2.1348 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| blue_barge_passage_9 | passage | 2.2387 | 2.1348 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| blue_barge_passage_10 | passage | 2.2387 | 2.1348 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| blue_barge_passage_11 | passage | 2.2387 | 2.1348 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| blue_barge_passage_12 | passage | 2.2387 | 2.1351 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| blue_barge_passage_13 | passage | 2.2387 | 2.135 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| blue_barge_passage_14 | passage | 2.2387 | 2.1347 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| blue_barge_passage_15 | passage | 2.2387 | 2.1347 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_83 | passage | 2.2385 | 2.1018 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_84 | passage | 2.2385 | 2.102 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_85 | passage | 2.2385 | 2.1021 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_86 | passage | 2.2385 | 2.1023 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_87 | passage | 2.2385 | 2.1016 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_88 | passage | 2.2385 | 2.1016 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_89 | passage | 2.2385 | 2.1017 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| barge_passage_90 | passage | 2.2385 | 2.1016 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| red_barge_passage_3 | passage | 2.2387 | 2.2092 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| red_barge_passage_4 | passage | 2.2387 | 2.2092 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| red_barge_passage_5 | passage | 2.2387 | 2.2092 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| red_barge_passage_6 | passage | 2.2387 | 2.2092 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| red_barge_passage_7 | passage | 2.2387 | 2.2092 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| red_barge_passage_8 | passage | 2.2387 | 2.2092 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| red_barge_passage_9 | passage | 2.2387 | 2.2092 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| red_barge_passage_10 | passage | 2.2387 | 2.2092 | Truss 5 ft 2 in above the carpet; CAGES hang to 2 ft 6 1/8 in (shallow) or 3 1/8 in (deep). ESTIMATE: CAGE positions and depths as in the CAD; in a match teams choose them. |
| red_reef_1 | obstacle | 1.8287 |  | Hexagon: 5 ft 5 1/2 in across the flats (along x); across the corners (along y) 1.6637 / cos 30 = 1.9211 m. |
| blue_reef_1 | obstacle | 1.8287 |  | Hexagon: 5 ft 5 1/2 in across the flats (along x); across the corners (along y) 1.6637 / cos 30 = 1.9211 m. |
| red_processor_1 | obstacle | 0.8065 |  |  |
| blue_processor_1 | obstacle | 0.8065 |  |  |
| red_coral_station_1 | obstacle | 1.6993 |  | The angled station wall closes the corner; robots can't get behind it. |
| red_coral_station_2 | obstacle | 1.6993 |  | The angled station wall closes the corner; robots can't get behind it. |
| blue_coral_station_1 | obstacle | 1.6993 |  | The angled station wall closes the corner; robots can't get behind it. |
| blue_coral_station_2 | obstacle | 1.6993 |  | The angled station wall closes the corner; robots can't get behind it. |
