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
| Speed cap at every 2 cm | lowest of: top speed × speed mode (Slow 50%, Normal 75%, Max 100%); curves √(grip ÷ curvature); sharp corners at Reach points (rounded with a 0.15 m corner cut); spinning (module speed = robot speed + turn rate × 0.46 m); BUMP safe speed; defense zone cap; 0 at the start, end and Stop points | corner cut 0.15 m; BUMP 2.0 m/s for a 10 in CG, lower for higher CG (both ESTIMATES in `parts/defaults.json`) |
| Forward pass | speed up as hard as allowed: motor torque falls with speed, weight transfer, and grip shared with turning (√(a_forward² + a_sideways²) ≤ min(μg, tipping)) | |
| Backward pass | the same going backwards, braking with full current-limited torque | |
| Result | the lower of the two at each point; the switches are the green "stop speeding up" and red "start braking" bars on the path | |
| Time | Δs ÷ average speed, summed; plus each defense zone's delay | |

Checks: `tests/test_profile.py` (trapezoid and triangle by hand, circle, 90° corner, Stop vs
Reach, spinning, matches the Phase 3 sprint, spacing halved changes < 0.5%, speed modes, bump,
defense zone, heavier never faster).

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
