# Physics in 5924 Simulator (plain words)

Code: `sim/drivetrain.py`. Tests with the hand calculations written out: `tests/test_drivetrain.py`.
Checks against other tools and reviews: `docs/VALIDATION.md`.

## Phase 3: drivetrain limits

| Quantity | Formula | Notes |
| --- | --- | --- |
| Theoretical top speed | motor free speed ÷ drive ratio × wheel circumference | from the motor's spec table |
| Top speed | theoretical × *top speed efficiency* (default 0.90) | ESTIMATE: real robots reach 80–90% |
| Motor torque | min(stall torque, kt × (current limit − free current)), kt = stall torque ÷ (stall current − free current) | straight-line motor model |
| Motor acceleration | 4 × torque × ratio × *drivetrain efficiency* ÷ wheel radius ÷ mass | at a standstill, where torque is highest |
| Grip acceleration | μ × g | ESTIMATE μ ≈ 1.1 |
| Tipping acceleration | g × (half the distance between wheel contact points) ÷ CG height | checked front–back and side–side |
| Max acceleration | the smallest of the three | the data window says which one |

Mass includes bumpers and battery. Units are SI inside the code; the settings window uses
inches and pounds.

**Not modeled yet (later phases):** torque falling as speed rises along a path (Phase 5),
battery voltage sag (Phase 6), rotation sharing module speed (Phase 5), weight transfer
reducing grip before tipping.
