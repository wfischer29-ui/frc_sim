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
| Max acceleration (real) | weight transfer: accelerating by *a* moves m·a·h/L of weight from the front wheels to the back. Each wheel pushes at most min(motor force, μ × its share of the weight). Solve for the largest *a* the wheels can still provide. | Lower than all three limits above. Checked forward and sideways; the lower one is shown. |
| 5 m sprint | step through time (0.5 ms): motor torque falls as speed rises (curve scaled so it reaches zero at the realistic top speed), and each step uses the weight-transfer limit | best case: no battery sag yet |

Mass includes bumpers and battery. Units are SI inside the code; the settings window uses
inches and pounds.

**Why top speed uses its own efficiency factor:** drivetrain efficiency reduces the *force* at
the wheel. Real robots also fall about 10% short of free speed, mostly from battery sag and
friction that grows with speed. Explaining that 10% with drag alone would take about 300 N, which
isn't realistic, so it gets its own factor until the battery model exists.

## Phase 5: driving a path (`sim/profile.py`)

| Step | What happens | Estimates used |
| --- | --- | --- |
| Rounded corners | at a Reach point where the direction changes, the path is rounded into an arc that starts 0.15 m before the corner (radius = 0.15 m ÷ tan(turn ÷ 2); a 90° corner gets 0.15 m). The robot really drives the arc, so collisions and playback use it too. Almost-180° reversals stay sharp and need a stop. | corner cut 0.15 m (ESTIMATE; corner speed grows with √cut) |
| Speed cap at every 2 cm | lowest of: top speed × speed mode (Slow 50%, Normal 75%, Max 100%); curves √(grip ÷ curvature), curvature exact (Bezier formula, arcs 1 ÷ R); spinning (module speed = robot speed + turn rate × 0.386 m, the center-to-wheel distance of a 27 × 27 in frame); BUMP safe speed; defense zone cap; 0 at the start, end and Stop points | BUMP 2.0 m/s for a 10 in CG, lower for a higher CG (ESTIMATE) |
| Forward pass | speed up as hard as allowed: motor torque falls with speed, weight transfer, grip shared with turning (√(a_forward² + a_sideways²) ≤ min(μg, tipping)), and spinning up takes torque: a = F ÷ (m + I·(dheading/ds) ÷ r) | sideways limit set exactly at tipping, no safety margin (ESTIMATE); spinning cap uses the motor curve at robot speed, not the fastest wheel's (ESTIMATE) |
| Backward pass | braking with full current-limited torque; gearbox friction helps slow down, so force = torque × ratio ÷ (efficiency × radius) | |
| Turning time | a heading change takes at least a trapezoid turn: top turn rate v_top ÷ 0.386 m, turn acceleration 4 × wheel force × 0.386 m ÷ I. If the drive would be quicker, that stretch is driven slower; a heading change within 5 cm is a turn in place (stop, turn, go). | I = m·(L² + W²) ÷ 12 with the bumpers' size (ESTIMATE: uniform box) |
| Time | Δs ÷ average speed, summed (a step at rest at both ends: 2√(Δs ÷ a)); plus each defense zone's delay | |

Checks: `tests/test_profile.py` (trapezoid and triangle by hand, exact Bezier curvature, the
reviewer's hand calculations for a 5 m sprint and a 90° corner, Stop vs Reach, spinning, turn in
place, Phase 3 sprint, spacing halved changes < 0.5%, speed modes, bump, defense zone, heavier
never faster). Review: `docs/VALIDATION.md`, Phase 5.

## Phase 6: battery and motor current (`sim/battery.py`)

| Quantity | Formula | Notes |
| --- | --- | --- |
| Motor winding resistance | R = 12 V ÷ stall current | Kraken X60 FOC: 0.0248 Ω |
| Back-EMF constant | ke = (12 V − free current × R) ÷ free speed | volts per rad/s |
| Stator current (in the motor) | torque ÷ kt + free current | capped by the stator current limit |
| Motor voltage | V_m = stator current × R + ke × motor speed | can't be more than the battery voltage |
| Supply current (from the battery) | V_m × stator current ÷ battery voltage | power in = power out; capped by the supply current limit |
| Battery voltage | V = resting voltage − total current × (battery + wiring resistance) | same formula as WPILib BatterySim; solved together with the supply currents |

**Why the standstill is easy on the battery:** at a stop, 80 A in a Kraken needs only about 2 V
across the motor, so the controller pulls about 13 A from the battery (it works like an electrical
gearbox). The battery current peaks *partway* through a sprint, when the motors still push hard
and already spin fast.

Braking at speed sends current back into the battery (regen), so the voltage briefly rises.
Every battery number is an ESTIMATE in `parts/defaults.json`; the brownout voltage must
be checked at kickoff for the 2027 control system (roboRIO 2 default: 6.75 V). Not modeled: the
battery recovering after a load or draining over a match, wire resistance between the PDH and each
motor, steering-motor current peaks. Real numbers to replace the estimates: the Data to collect
page (`docs/DATA_TO_COLLECT.md`). Tests with hand calculations:
`tests/test_battery.py`.

**Not modeled yet (later phases):**
- Battery sag (Phase 6). When it arrives, lower or remove *top speed efficiency*, or the voltage
  loss gets counted twice. Near top speed, four drive motors at 80 A can pull about 320 A from
  the battery.
- How fast the robot can *change* its turning speed, and the time to steer the modules.
- A center of gravity that isn't centered. A CG 2 in off-center lowers the tipping limit by
  about 19%.

**How sure we are:** the three limits are often within about 10% of each other, and grip,
tipping and CG height are estimates. So the "limited by" label can flip with small changes
(for example, μ = 1.0 makes grip the limit). Treat it as a hint, not a fact.
