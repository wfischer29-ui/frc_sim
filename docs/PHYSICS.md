# Physics in 5924 Simulator (plain words)

Code: `sim/drivetrain.py`. Tests with the hand calculations written out: `tests/test_drivetrain.py`.
Checks against other tools and reviews: `docs/VALIDATION.md`.

## Phase 3: drivetrain limits

| Quantity | Formula | Notes |
| --- | --- | --- |
| Theoretical top speed | motor free speed ÷ drive ratio × wheel circumference | from the motor's spec table |
| Top speed | where full throttle only covers the losses: motor free current + *drive friction current* (10 A per motor, no-load friction), with the battery sagging under that current (Phase 6). Drivetrain efficiency (0.95, gear mesh only) applies to the torque under load | ESTIMATE friction; default robot: 93.6% of theoretical. *Top speed calibration* (default 1.0) scales the spec-sheet free speed if a measured top speed disagrees |
| Motor torque | min(stall torque, kt × (current limit − free current)), kt = stall torque ÷ (stall current − free current) | straight-line motor model |
| Motor acceleration | 4 × torque × ratio × *drivetrain efficiency* ÷ wheel radius ÷ mass | at a standstill, where torque is highest |
| Grip acceleration | μ × g | ESTIMATE μ ≈ 1.1 |
| Tipping acceleration | g × (half the distance between wheel contact points) ÷ CG height | checked front–back and side–side |
| Max acceleration (real) | weight transfer: accelerating by *a* moves m·a·h/L of weight from the front wheels to the back. Each wheel pushes at most min(motor force, μ × its share of the weight). Solve for the largest *a* the wheels can still provide. | Lower than all three limits above. Checked forward and sideways; the lower one is shown. |
| 5 m sprint | step through time (0.5 ms): wheel force at each speed from the motors and the sagging battery (`sim/powertrain.py`), and each step uses the weight-transfer limit; the battery is checked every 10 ms | lowest voltage and peak current are reported |

Mass includes bumpers and battery. Units are SI inside the code; the settings window uses
inches and pounds.

**Why top speed no longer uses a fixed factor (Phase 6):** until the battery model existed, top
speed was 90% of theoretical by assumption. Now it comes from two real causes: friction in the
modules (each drive motor spends about 10 A on it while the wheels turn, an ESTIMATE) and the
battery voltage drop that current causes. Cruising: 4 × (2 + 10) A + 3 A other loads = 51 A, so
the battery sits at 12.5 − 51 × 0.020 = 11.48 V and the motors reach 93.6% of free speed.
Drivetrain efficiency still reduces the *force* at the wheel while accelerating.

## Phase 5: driving a path (`sim/profile.py`)

| Step | What happens | Estimates used |
| --- | --- | --- |
| Rounded corners | at a Reach point where the direction changes, the path is rounded into an arc that starts 0.15 m before the corner (radius = 0.15 m ÷ tan(turn ÷ 2); a 90° corner gets 0.15 m). The robot really drives the arc, so collisions and playback use it too. Almost-180° reversals stay sharp and need a stop. | corner cut 0.15 m (ESTIMATE; corner speed grows with √cut) |
| Speed cap at every 2 cm | lowest of: top speed × speed mode (Slow 50%, Normal 75%, Max 100%); curves √(grip ÷ curvature), curvature exact (Bezier formula, arcs 1 ÷ R); spinning (module speed = robot speed + turn rate × 0.386 m, the center-to-wheel distance of a 27 × 27 in frame); BUMP safe speed; defense zone cap; 0 at the start, end and Stop points | BUMP 2.0 m/s for a 10 in CG, lower for a higher CG (ESTIMATE) |
| Forward pass | speed up as hard as allowed: motor torque falls with speed, weight transfer, grip shared with turning (√(a_forward² + a_sideways²) ≤ min(μg, tipping)), and spinning up takes torque: a = F ÷ (m + I·(dheading/ds) ÷ r) | sideways limit set exactly at tipping, no safety margin (ESTIMATE); spinning cap uses the motor curve at robot speed, not the fastest wheel's (ESTIMATE) |
| Backward pass | braking with full current-limited torque; gearbox friction helps slow down, so force = torque × ratio ÷ (efficiency × radius) | |
| Turning time | a heading change takes at least a trapezoid turn: top turn rate v_top ÷ 0.386 m, turn acceleration 4 × wheel force × 0.386 m ÷ I. If the drive would be quicker, that stretch is driven slower; a heading change within 5 cm is a turn in place (stop, turn, go). | I = m·(L² + W²) ÷ 12 with the bumpers' size (ESTIMATE: uniform box) |
| Time | Δs ÷ average speed, summed (a step at rest at both ends: 2√(Δs ÷ a)); plus pauses | |
| Pauses | actions at a point (pick up, score, climb, wait), turns in place and a defense zone's delay: the robot stands still and only the electronics draw current (3 A) | a real turn in place uses some motor power too, so its energy is slightly low |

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

Braking at speed sends current back into the battery (regen), so the voltage briefly rises:
about 14.4 V for the default robot braking at full grip (0.83 g) from 4.1 m/s. Read it as an
**upper bound**. It assumes active braking (the robot code drives the motors to a stop, as in an
auto path). A driver letting go of the stick with the motors in neutral brake mode turns the
energy into heat in the motors instead, so the battery barely rises. Not modeled, each lowering
the real peak a little (ESTIMATE, 0.3–1 V in all): the battery's voltage staying low for a moment
after a hard sprint, controller losses, and a controller ramping into braking instead of switching
at once. The supply current limit caps only current drawn from the battery, not regen (CTRE
doesn't say whether it caps regen). Review: `docs/VALIDATION.md`, Phase 6.5.
Every battery number is an ESTIMATE in `parts/defaults.json`; the brownout voltage must
be checked at kickoff for the 2027 control system (roboRIO 2 default: 6.75 V). Not modeled: the
battery recovering after a load or draining over a match, wire resistance between the PDH and each
motor, steering-motor current peaks. Real numbers to replace the estimates: the Data to collect
page (`docs/DATA_TO_COLLECT.md`). Tests with hand calculations:
`tests/test_battery.py`.

**The battery in the motion profile (`sim/powertrain.py`, `sim/profile.py`):**
- The speed tables (accelerating and braking at every speed) are solved with the battery, so a
  sagging battery means less push and a lower top speed.
- After the profile is found, every sample gets its battery voltage and current: the wheels push
  mass × acceleration along the path. Sideways grip in curves comes from the tires, not the drive
  motors, so it costs no current. Energy = voltage × current summed over time.
- Motor friction helps braking: at the 80 A limit, braking torque is (80 + 2) × kt, driving
  (80 − 2) × kt.
- Phoenix 6's supply lower limit: when full throttle has been supply-limited for 1.0 s, the limit
  drops to 40 A until the robot stops pushing at full throttle. With the default 70 A limit it never
  starts (the default robot peaks near 62 A per motor).
- Default robot: 5 m sprint 1.48 s (was 1.43 s without sag). The battery sag makes the second
  half of a sprint slower: 95% of top speed after 1.14 s (was 0.66 s). Why: the battery can give at
  most V²/(4R) ≈ 1950 W, so above about 1.7 m/s the wheel force falls almost linearly to zero at top
  speed (time constant ≈ 0.35 s instead of 0.075 s).
- **Brownout warning uses full throttle.** Following the profile, the front wheels slip as weight
  shifts back, so the motors use less than they could (lowest 8.3 V). A driver at full stick runs
  every motor at its limit anyway: 6.84 V and 283 A near 1.7–2.2 m/s for the default robot, only
  0.09 V above brownout. Both are reported; the warning uses full throttle.
- Energy is what the battery gives up: resting voltage × current (its own heat included). Energy
  put back while braking (regen) is reported separately.
- Friction (drag current) also counts when pushing from a standstill (static friction).
- Grip is checked at both ends of every 2 cm step (the faster end needs more sideways grip), so
  total acceleration never goes past the grip circle; before Phase 6.3 it could by up to 3.5% when
  braking into a curve.
- Metrics (`sim/metrics/`): time, top speed reached, limited by (share of time speeding up,
  braking or at each speed cap), tipping margin (1 − hardest push ÷ tipping push), time at the grip
  limit (≥ 98% of μ·g), peak battery current, energy, lowest voltage (full throttle), brownout
  warning, defense cost (with zones − without). Tests: `tests/test_metrics.py`.
- Not modeled: while spinning, some modules turn faster than the robot (their current is a bit
  underestimated); turning in place uses no drive current.
- The hand-calculation tests of the profile use an "ideal battery" (12 V, no resistance, no
  friction): with those settings the model gives exactly the straight-line motor curve.

**Not modeled yet (later phases):**
- How fast the robot can *change* its turning speed, and the time to steer the modules.
- A center of gravity that isn't centered. A CG 2 in off-center lowers the tipping limit by
  about 19%.

**How sure we are:** the three limits are often within about 10% of each other, and grip,
tipping and CG height are estimates. So the "limited by" label can flip with small changes
(for example, μ = 1.0 makes grip the limit). Treat it as a hint, not a fact.
