# Field import report: 2024 CRESCENDO

CAD: `cad/2024/field_2024.glb`. Size 16.5418 x 8.2105 m.

## How the CAD was placed

- field center = middle of the perimeter assembly
- blue assemblies average x 14.43 m (3), red 2.11 m (3) before turning: turned 180 degrees so blue is at x = 0
- floor (largest level surface, 226 m² of triangles) at z = 0.005 m in the CAD
- scoring table at y = -1.77 m: OK (y = 0 side)

## Review file: CAD vs manual

- OK   STAGE (Stage (GE-24200) <1>): clearance CAD 0.711 m, manual 0.708 m
- OK   STAGE (Stage (GE-24200) <2>): clearance CAD 0.711 m, manual 0.708 m
- OK   SPEAKER and SUBWOOFER (Speaker (GE-24300) <1>): x_len CAD 0.942 m, manual 0.918 m
- OK   SPEAKER and SUBWOOFER (Speaker (GE-24300) <1>): from_wall CAD 0.000 m, manual 0.000 m
- OK   SPEAKER and SUBWOOFER (Speaker (GE-24300) <2>): x_len CAD 0.920 m, manual 0.918 m
- OK   SPEAKER and SUBWOOFER (Speaker (GE-24300) <2>): from_wall CAD 0.000 m, manual 0.000 m
- OK   AMP (Amp (GE-24100) <1>): from_wall CAD 1.222 m, manual 1.257 m
- OK   AMP (Amp (GE-24100) <2>): from_wall CAD 1.240 m, manual 1.257 m

## Assemblies

| CAD assembly | Used as | Elements made |
| --- | --- | --- |
| Amp (GE-24100) <1> | element | red_amp_ge_24100_1 |
| Amp (GE-24100) <2> | element | blue_amp_ge_24100_1 |
| Audience Side Field Wall (FE-2024-02) <1> | perimeter | - |
| Blue Alliance Driver Stations (FE-2024-03) <1> | perimeter | - |
| Carpet & Tape <1> | tape | carpet_tape_1, carpet_tape_2, carpet_tape_3, carpet_tape_4, carpet_tape_5, carpet_tape_6 (+436) (not tape, skipped: FE-00003-01, FE-00003-02, FE-2024-01, GE-24130, Scoring Table) |
| Drivetrain <1> | skip | - |
| Note Holder (GE-24400) <1> | skip | - |
| Note Holder (GE-24400) <2> | skip | - |
| Red Alliance Driver Stations (FE-2024-05) <1> | perimeter | - |
| Scoring Table Side Field Wall (FE-2024-04) <1> | perimeter | - |
| Source (GE-24000) <1> | element | red_source_ge_24000_1, red_source_ge_24000_passage_1, red_source_ge_24000_passage_2, red_source_ge_24000_passage_3, red_source_ge_24000_passage_4, red_source_ge_24000_passage_5 (+1) |
| Source (GE-24000) <2> | element | blue_source_ge_24000_1, blue_source_ge_24000_passage_1, blue_source_ge_24000_passage_2, blue_source_ge_24000_passage_3, blue_source_ge_24000_passage_4, blue_source_ge_24000_passage_5 (+2) |
| Speaker (GE-24300) <1> | element | red_speaker_ge_24300_1, red_speaker_ge_24300_passage_1, red_speaker_ge_24300_passage_2 |
| Speaker (GE-24300) <2> | element | blue_speaker_ge_24300_1, blue_speaker_ge_24300_passage_1, blue_speaker_ge_24300_passage_2 |
| Stage (GE-24200) <1> | element | red_stage_ge_24200_1, red_stage_ge_24200_2, red_stage_ge_24200_3, red_stage_ge_24200_passage_1, red_stage_ge_24200_passage_2, red_stage_ge_24200_passage_3 (+44) |
| Stage (GE-24200) <2> | element | blue_stage_ge_24200_1, blue_stage_ge_24200_2, blue_stage_ge_24200_3, blue_stage_ge_24200_passage_1, blue_stage_ge_24200_passage_2, blue_stage_ge_24200_passage_3 (+43) |
| occurrence of High Note | skip | - |
| occurrence of Note | skip | - |

## Check each element

Every element says `review: auto`. Check it against the drawings and the manual, fix its
type and name (climbs and zones are never detected automatically), then change it to
`review: checked`.

| id | type | height m | clearance m | note |
| --- | --- | --- | --- | --- |
| red_stage_1 | obstacle | 2.0348 |  |  |
| red_stage_2 | obstacle | 2.0348 |  | shape is only 80% filled (L-shaped or hollow?): check |
| red_stage_3 | obstacle | 2.0348 |  |  |
| blue_stage_1 | obstacle | 2.0348 |  |  |
| blue_stage_2 | obstacle | 2.0348 |  |  |
| blue_stage_3 | obstacle | 2.0348 |  | shape is only 80% filled (L-shaped or hollow?): check |
| red_stage_passage_1 | passage | 2.242 | 0.708 | Under the core: 2 ft 3 7/8 in at the gusset plates (p27); chains droop to 2 ft 4 1/4 in. Legs are separate obstacles. |
| blue_stage_passage_1 | passage | 2.242 | 0.708 | Under the core: 2 ft 3 7/8 in at the gusset plates (p27); chains droop to 2 ft 4 1/4 in. Legs are separate obstacles. |
| red_speaker_and_subwoofer_1 | obstacle | 2.5042 |  |  |
| blue_speaker_and_subwoofer_1 | obstacle | 2.522 |  |  |
| red_amp_1 | obstacle | 1.2126 |  |  |
| blue_amp_1 | obstacle | 1.2126 |  |  |
| blue_source_1 | obstacle | 1.6952 |  | Each alliance's SOURCE is at the opponent's end. |
| red_source_1 | obstacle | 1.6952 |  | Each alliance's SOURCE is at the opponent's end. |
