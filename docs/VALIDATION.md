# Validation and physics reviews

This page checks the simulator against hand calculations and outside tools. Physics formulas are
in `docs/PHYSICS.md`. Code: `sim/drivetrain.py`. Tests: `tests/test_drivetrain.py`.

---

## Phase 3: independent hand calculation (physics-expert)

I did this calculation **before** reading any code in `sim/` or `tests/`, using only the inputs
below and first principles. I checked the arithmetic with a short throwaway script (not part of
the project). Constants: g = 9.80665 m/s², 1 in = 0.0254 m, 1 lb = 0.45359237 kg.

### 1. Inputs

| Input | Value | SI | Source |
| --- | --- | --- | --- |
| Motor | Kraken X60, trapezoidal | | `parts/motors/kraken_x60.json` (verified) |
| Free speed | 6000 rpm | ω_free = 6000 × 2π / 60 = **628.32 rad/s** | same |
| Stall torque | 7.09 N·m | | same |
| Stall / free current | 366 A / 2 A | | same |
| Drive ratio G | 6.03 : 1 | | MK5n, *reported, not verified by SDS* |
| Wheel diameter | 4.0 in | radius r = 2.0 in = **0.0508 m** | |
| Mass | 115 + 15 + 13 = 143 lb | m = **64.86 kg**, weight m·g = **636.1 N** | robot + bumpers + battery |
| Frame | 27 × 27 in | | |
| Wheel contact inset | 2.75 in from frame edge | | ESTIMATE |
| CG height h | 10 in | **0.254 m** | ESTIMATE, CG assumed centered |
| Stator current limit | 80 A per drive motor | | ESTIMATE |
| Wheel friction μ | 1.1 | | ESTIMATE |
| Drivetrain efficiency η | 0.90 | | ESTIMATE (torque loss) |
| Real top speed | 0.90 × theoretical | | ESTIMATE |

### 2. Top speed

Wheel surface speed = motor speed ÷ gear ratio × wheel radius.

    v_free = ω_free / G × r = 628.32 / 6.03 × 0.0508 = 5.293 m/s  (17.37 ft/s)   <- theoretical
    v_top  = 0.90 × 5.293                              = 4.764 m/s  (15.63 ft/s)   <- realistic

### 3. Acceleration limits (from a standstill)

**a) Motors, with the 80 A stator current limit.**
A motor's torque is proportional to the current that does work. The free current (2 A) only
overcomes the motor's own friction, so the torque constant is

    k_t = τ_stall / (I_stall − I_free) = 7.09 / (366 − 2) = 0.019478 N·m/A
    τ_limit = k_t × (I_limit − I_free) = 0.019478 × 78 = 1.519 N·m   (21% of stall torque)

Force at each wheel = motor torque × gear ratio × efficiency ÷ wheel radius:

    F_module = 1.519 × 6.03 × 0.90 / 0.0508 = 162.3 N
    F_total  = 4 × 162.3                     = 649.2 N
    a_motor  = 649.2 / 64.86                 = 10.01 m/s²   (32.8 ft/s², 1.02 g)

(For comparison: without a current limit the motors could push 4 × 7.09 × 6.03 × 0.9 / 0.0508 =
3029 N, i.e. 46.7 m/s². The current limit, not the motor, sets this number.)

**b) Traction (grip).** The carpet can push back at most μ × weight:

    a_traction = μ × g = 1.1 × 9.80665 = 10.79 m/s²

**c) Tipping.** Think of the robot as a box standing on its four wheel contact points. When it
accelerates forward, the "push" at the CG tries to rotate it backwards about the rear wheels. It
tips when the turning effect of that push (m·a·h) beats the turning effect of gravity (m·g·d),
where d is the horizontal distance from the CG to the wheels it pivots about.

    d = 27/2 − 2.75 = 10.75 in = 0.273 m   (same front-back and side-side: square frame)
    a_tip = g × d / h = 9.80665 × 10.75 / 10 = 10.54 m/s²   (front-back AND side-side)
    diagonal: d = 10.75 × √2 = 15.2 in -> 14.91 m/s²  (safer; the worst direction for a
              rectangle is straight at an edge, so front-back/side-side is enough)

Bumpers do not change this: they are outside the frame and do not touch the carpet.

**d) Which limit wins (simple "smallest of three" rule):**

| Limit | m/s² | ft/s² |
| --- | --- | --- |
| Motors (80 A) | **10.01** | 32.8 |
| Tipping | 10.54 | 34.6 |
| Traction | 10.79 | 35.4 |

Motors win, **but only by 5% over tipping and 8% over traction.** See the review below: this is
a near-tie between three estimated numbers, and weight transfer makes the real answer lower.

**e) Weight transfer (not in the simple rule, but important here).**
While accelerating, load shifts from the front wheels to the rear wheels:

    ΔN (front pair -> rear pair) = m × a × h / L,   L = wheelbase = 21.5 in

At a = 10.01 m/s²: ΔN = 649.2 × 10 / 21.5 = 302 N. The front pair started with 636.1 / 2 = 318 N,
so it keeps only **16 N** (2.5% of the robot's weight). Those front wheels can only grip with
1.1 × 16 = 18 N, but the motors are asking them for 2 × 162 = 325 N. They spin.

Swerve code normally sends the **same** command to all four modules, so the front modules slip
first. The front pair starts to slip when F_module = μ × (front load per module):

    F ≤ (μ/2) × (m g / 2 − 4F h / L)   ->   a_slip = μ g / (1 + 2 μ h / L)
    a_slip = 10.79 / (1 + 2 × 1.1 × 10 / 21.5) = 10.79 / 2.023 = 5.33 m/s²

If the slipping front wheels still drag with the full μ (best case) and the rear wheels give
their full 162 N each:

    m a = 2 × 162.3 + μ (m g / 2 − m a h / L)  ->  a = 6.88 m/s²
    (check: rear pair load 526 N, grip 578 N > 325 N asked, so the rears do not slip)

So the realistic straight-line acceleration for this robot is about **5.3 to 6.9 m/s²**, not 10.
(Kinetic friction is usually a bit lower than static, which pushes it toward the low end.)

### 4. Straight 5 m sprint, from a stop

**Model 1: constant acceleration, then cruise (trapezoid).**

    t_accel = v_top / a = 4.764 / 10.01 = 0.476 s
    d_accel = v_top² / (2a) = 4.764² / (2 × 10.01) = 1.134 m
    t_cruise = (5 − 1.134) / 4.764 = 0.812 s
    t_total = 1.288 s

**Model 2: motor torque falls with speed (numerical).**
Motor torque falls in a straight line from stall torque at 0 speed to zero at free speed:
τ(ω) = τ_stall (1 − ω/ω_free). With the current limit, torque = min(1.519, τ(ω)). The curve drops
below 1.519 N·m only when ω/ω_free > 1 − 1.519/7.09 = **0.786**. So the robot gets the full
current-limited push up to 79% of the motor curve's free speed, then the push fades to zero.

To make the robot stop speeding up at the realistic 4.764 m/s, I put the curve's free speed at
4.764 m/s (model 2A). The "knee" is then at 0.786 × 4.764 = 3.74 m/s. Acceleration is capped at
min(traction, tipping) = 10.54 m/s² (never reached, since the motors give 10.01). Integrated with
semi-implicit Euler at dt = 1 ms and 0.1 ms (same answer to 1 ms, so converged).

| Model | 5 m time | time to 95% top speed | speed at 1 m |
| --- | --- | --- | --- |
| 1: trapezoid, a = 10.01 | **1.288 s** | 0.45 s | 4.38 m/s |
| 2A: torque falls with speed, top 4.764 | **1.298 s** | 0.52 s | 4.27 m/s |
| 2B: same, but top speed = theoretical 5.293 (η only) | 1.221 s | 0.58 s | 4.44 m/s |
| 2A + weight transfer, front wheels sliding (a ≤ 6.88) | 1.403 s | 0.70 s | 3.71 m/s |
| 2A + weight transfer, slip onset (a ≤ 5.33) | 1.502 s | 0.88 s | 3.27 m/s |

**What this tells a student:**
- With an 80 A current limit, the motor is "flat-out pushing" for most of the speed range, so the
  simple trapezoid is only 0.8% off the better model (1.288 vs 1.298 s). Good news for Phase 3.
- The big uncertainty is not the motor model; it is **weight transfer and grip**: 1.29 s vs
  1.40-1.50 s (+8 to +17%).
- In the falling-torque model the robot never *exactly* reaches top speed (it creeps up to it).
  "Time to 95% of top speed" is a fair number; "time to top speed" is not.

---

## Phase 3: physics review

### Code vs hand calculation

`compute_limits({'drive_ratio': 6.03})` with the default robot:

| Quantity | Hand | Code | Diff |
| --- | --- | --- | --- |
| Mass | 64.86 kg | 64.8637 kg | 0% |
| Theoretical top speed | 5.293 m/s | 5.29330 m/s | 0% |
| Top speed | 4.764 m/s | 4.76397 m/s | 0% |
| Motor torque at 80 A | 1.519 N·m | 1.51929 N·m | 0% |
| Motor accel | 10.01 m/s² | 10.0091 m/s² | 0% |
| Traction accel | 10.79 m/s² | 10.7873 m/s² | 0% |
| Tipping accel (both axes) | 10.54 m/s² | 10.5421 m/s² | 0% |
| Limiting factor | motor | motor | same |
| "Time to top speed" | 0.476 s (trapezoid) | 0.47596 s | same; see finding 3 |

The code does what it claims, and its formulas match first principles. `pytest tests/test_drivetrain.py`:
9 passed. The findings below are about what the model **leaves out** or **claims too precisely**.

### Findings, most serious first

**1. HIGH: Weight transfer makes the reported max acceleration about 1.5-1.9× too high.**
Evidence: section 3e above. At the reported 10.01 m/s² the front wheels carry 16 N out of 636 N
(the robot is 95% of the way to tipping: 10.01 / 10.54). With equal torque on all modules the
front modules start slipping at **5.33 m/s²**; even with sliding fronts the robot reaches only
**6.88 m/s²**. The rule "traction = μ g" is only true if each wheel pushes in proportion to the
load on it, which swerve code does not do by default.
Formula: a_slip = μ g / (1 + 2 μ h / L).
Effect: 5 m sprint 1.29 s -> 1.40-1.50 s.
`docs/PHYSICS.md` already lists this as "not modeled", which is honest, but the window shows
10.0 m/s² as *the* max. Suggest: add a fourth limit "grip with weight transfer" using the formula
above (simple, hand-checkable), or at least show the number as an upper bound.

**2. HIGH (for later phases): 80 A stator × 4 motors near top speed draws about 320 A from the
battery.** At standstill the supply current is small (the controller only applies about
80 A × 0.033 Ω = 2.6 V, so supply ≈ 80 × 2.6/12 ≈ 17 A per motor). But at the knee speed
(3.7 m/s) the motor needs back-EMF 9.4 V + I·R 2.6 V = 12.05 V, i.e. full duty, so the supply
current equals the stator current: **4 × 80 = 321 A** for the drive alone. With
R_battery + R_wiring ≈ 0.025 Ω (estimate) that is an 8 V sag, which the robot cannot actually
sustain. So the motor-limited acceleration is optimistic above roughly half of top speed. This is
also *why* real robots only reach about 90% of free speed. Phase 6 (battery) must fix this, and
then the `speed_efficiency` factor must be lowered or removed, or the voltage loss is counted twice.

**3. MEDIUM: "Time to top speed ≈ 0.48 s" is misleading.**
- With falling torque, top speed is approached and never exactly reached; time to 95% is 0.52 s.
- It uses max_accel, which finding 1 says is optimistic. Realistic time to 95% is 0.70-0.88 s.
- Drivers think in "how long to cross the field", not "time to top speed".
Suggest: show "5 m sprint ≈ 1.3 s (best case)" or "time to 95% of top speed", and the distance
needed to reach top speed (1.13 m here), with the label "estimate".

**4. MEDIUM: The "limited by" label claims more than the inputs support.**
The three limits are 10.01 / 10.54 / 10.79 m/s², within 8%, and two of them come from estimates.
Small changes flip the winner (checked with the code):

| Change | motor | traction | tipping | Winner |
| --- | --- | --- | --- | --- |
| defaults | 10.01 | 10.79 | 10.54 | motor |
| μ = 1.0 (worn tread) | 10.01 | **9.81** | 10.54 | traction |
| CG 12 in instead of 10 | 10.01 | 10.79 | **8.79** | tipping |
| CG 8 in | 10.01 | 10.79 | 13.18 | motor |
| 60 A limit | **7.44** | 10.79 | 10.54 | motor |

Suggest: when the two smallest limits are within about 15%, say "motor and tipping are close"
instead of naming one, and show accelerations to 1 decimal place at most.

**5. LOW-MEDIUM: Efficiency and top-speed factor: correct to keep separate, but say why.**
The code applies η = 0.90 to force only, and a separate 0.90 to top speed. That is the right
choice. A gear loss that is a fixed fraction of torque does not lower free speed. If instead we
explained the 10% speed loss with a constant drag force, that drag would have to be
0.10 × 3029 N = 303 N, which would cut standstill acceleration from 10.0 to 5.3 m/s². That is
clearly not what real robots show. The real speed loss is mostly battery sag and controller
headroom (finding 2). Write this reasoning into PHYSICS.md so nobody later "fixes" it by applying
η to top speed as well.

**6. LOW: The FOC test asserts something that is not physically true.**
`test_foc_trades_speed_for_torque` says "same current, more torque per amp". But
k_t(FOC) = 9.37 / 481 = 0.019480 N·m/A and k_t(trap) = 7.09 / 364 = 0.019478 N·m/A, which is the
same within 0.01%. At 80 A the torques are 1.51946 vs 1.51929 N·m. The test passes only because of
rounding in WCP's table, and it would fail if a spec number were rounded differently. Torque per
amp is a property of the motor's magnets and windings; FOC raises the *available* stall
torque/current, not k_t. Under an 80 A stator limit, FOC gives essentially **no** extra
acceleration (it only matters if the limit is above about 360 A). Suggest: assert equal torque
within 0.1% at 80 A, and that FOC torque is higher only when the limit is above the trapezoidal
stall current.

**7. LOW: The stator-limit to torque mapping is correct.**
τ = k_t × (I_limit − I_free) with k_t = τ_stall / (I_stall − I_free) is consistent with the
straight-line motor model. The simpler k_t × I_limit would give 1.558 N·m (+2.6%), which is
within the uncertainty of the spec table anyway. The cap at stall torque is correct. No change
needed. Note in PHYSICS.md that the Talon's stator limit controls motor (phase) current, which is
what makes torque, so this is the right current to use.

**8. LOW: Tipping geometry is right, but assumes a centered CG.**
d = frame/2 − inset to the wheel contact points is correct, and checking the two axes is enough
for a rectangular wheel layout (the diagonal is safer: 14.9 m/s²). But a CG 2 in off-center
changes d from 10.75 to 8.75 in, which drops the tipping limit by 19% (to 8.58 m/s²) in that
direction. Also, braking forward tips about the front wheels, which matters if the CG is not
centered. Suggest: a "CG offset" input later, or a note in the window.

**9. LOW: Defaults are reasonable for FRC, with notes.**
- 80 A stator: common (teams use 60-100 A). OK.
- μ = 1.1: right for new tread on carpet. Worn tread is 0.9-1.0, and that flips the limit to
  traction (finding 4).
- CG 10 in "medium": reasonable for a 2026-style robot. Most robots are 6-14 in; elevator robots
  higher.
- η 0.90, speed 0.90, 13 lb battery: typical.
- 2.75 in inset: plausible for MK4/MK5-class corner modules; marked ESTIMATE. Good.
- 6.03:1 is unverified (the code already flags it). Every number on this page depends on it
  linearly (top speed ∝ 1/G, motor accel ∝ G).

**10. LOW: Tests do not cover the default robot, and some "hand" values are the code's formula.**
`test_motor_limited_acceleration_by_hand` rebuilds the force with the same expression the code
uses. The written number (10.32) is the real independent check, which is good. Suggest one test
pinned to this page's default-robot numbers: top speed 4.764 m/s, motor 10.009, traction 10.787,
tipping 10.542 m/s² (rel 1e-3).

**Also missing (known, documented as later phases):** rotation sharing module speed, rolling
resistance and wheel scrub, braking (same limits apply), voltage sag (finding 2). These are
correctly listed in PHYSICS.md and are not errors in Phase 3.

### Bottom line

The Phase 3 numbers are computed correctly, and the formulas, units and parts data match an
independent hand calculation exactly. The physics risk is in what the window *claims*. It shows
10.0 m/s² "limited by motor", but for this robot the realistic straight-line acceleration is
about 5.3-6.9 m/s², because weight transfer unloads the front wheels. The winner of the three
limits is also not robust to the estimated μ and CG. Fix findings 1, 3 and 4 before teams use the
number to compare designs.


## Phase 3: outside comparison (open)

2026-12-06: ReCalc has no swerve/drivetrain calculator, and the Team Rembrandts (4481) drivetrain
calculator didn't offer the inputs we need. Phase 3 was closed on the physics-expert's
independent hand calculation alone. **More comparison is still wanted:** WPILib swerve sim,
Choreo (Phase 5), MoSim benchmark, team robot logs.

## Phase 5 review (motion profile)

2026-12-06, physics-expert (independent; my own script, no `sim` imports). Default robot (FOC):
m = 64.86 kg, v_top = 4.605 m/s, 162.3 N/wheel at 80 A (falls linearly above 3.86 m/s),
launch = brake = 6.879 m/s² (weight transfer), a_grip = min(10.79, 10.54) = 10.54 m/s²,
r_module = 0.386 m.

Worked example (a), 5 m stop-to-stop: speed up 0→3.86 m/s at 6.879 m/s² (t = v/a = 0.561 s,
d = v²/2a = 1.082 m); brake from 4.60 m/s (d = 4.60²/(2·6.879) = 1.541 m, 0.669 s); the middle
2.38 m at about 4.5 m/s takes 0.53 s. Total about 1.76 s.

| Case | Hand | Sim (2 cm) | Diff |
| --- | --- | --- | --- |
| (a) straight 5 m | 1.7598 s | 1.7596 s | −0.01% PASS |
| (b) 90° Reach 3+3 m, fillet arc R = 0.15 m, v = √(10.54·0.15) = 1.258 m/s | 2.4503 s | 2.3302 s | **−4.9% FAIL** |
| (b′) same, capped at a single point (what the code does) | 2.3305 s | 2.3302 s | −0.01% |
| (c) 5 m, heading 180°: v ≤ 4.605/(1 + 0.628·0.386) = 3.706 m/s | 1.8879 s | 1.8879 s | 0.00% PASS |
| (c′) same + rotational inertia (I ≈ 7.8 kg·m², ESTIMATE) | ≤ 1.994 s | 1.8879 s | up to −5.3% |
| 180° Reach reversal, 3 m out and 2 m back | 2.4006 s | 2.4005 s | 0.00% PASS |

With spacing 4/2/1/0.5 cm, (a)–(c) change < 0.03%. These pass: forward pass from v = 0 at a 180°
corner (cap 0, no NaN); zero-length segments; friction circle never locks (room > 0 at v = 0);
Δs ÷ average speed is exact for constant acceleration; braking at full current (the motor can
brake at any speed).

**1. HIGH: The corner cap acts at one sample, so the corner costs almost no time.** A real
0.15 m fillet is a 0.236 m arc driven at 1.258 m/s with all grip sideways (0.187 s). Fix: put the
fillet arc (setback c, R = c/tan(θ/2)) into the sampled path so the curve cap and friction
circle act along it. Effect: about +0.12 s per 90° corner (+5% on (b)).

**2. MEDIUM: No angular acceleration limit; quick heading changes depend on spacing.** A turn in
place (two waypoints in the same spot): 2.207 → 2.277 s from 4 → 0.5 cm (+3.2%). A heading jump:
2.462 → 2.532 s. 180° then takes about π·r/v_top = 0.26 s. Real: α ≈ 4·162·0.386/7.8 ≈ 31 rad/s²
(ESTIMATE), so 2√(π/α) ≈ 0.63 s. Fix: give each heading interval at least its trapezoid rotation
time (α, ω_max = v_top/r). Effect: +0.3–0.4 s per quick 180°.

**3. MEDIUM: Spinning up takes no drive force.** Torque I·α with α = a·|dθ/ds| is ignored. Fix:
a_eff = a·m/(m + I·|dθ/ds|/r). Effect: up to +5.6% on (c).

**4. MEDIUM: The ±10 cm curvature window underestimates tight Bezier peaks.** True κ 6 → 5.55
(−7.5%), 12 → 9.59 (−20%, speed cap 12% too high). Fix: exact Bezier curvature |B′×B″|/|B′|³.

**5. LOW: A path one sample long takes 0 s.** A 1 cm path at 2 cm spacing gives 0 s (expected
2√(d/a) = 0.076 s). Fix: when both ends are at 0, use t = 2√(Δs/a).

**6. LOW: Braking multiplies by η.** When the wheels back-drive the gearbox, its friction helps
braking: F = τG/(η·r). Effect: 1.760 → 1.726 s on (a) (−1.9%). Document it.

**7. LOW: PHYSICS.md says r_module = 0.46 m; the code computes 0.386 m.** Fix the text.

**8. LOW: Unlabeled estimates.** The lateral cap sits exactly at the tipping limit (no margin).
The rotation cap uses the motor curve at robot speed, not at the fastest module's speed.
Corner speed ∝ √(corner_cut), and 0.15 m is a guess. Label all three as estimates.

Bottom line: straight lines, reversals and gradual turns match the hand calculation within
0.03% and converge. Corners (1) and fast turns (2, 3) are optimistic by about 5% each. Fix 1
before comparing routes.

### Phase 5 review: what was changed (2026-12-06)

| Finding | Fix | Result now |
| --- | --- | --- |
| 1 HIGH corner costs almost no time | Reach corners are rounded into real arcs in the sampled path (`round_corners`) | case (b) 2.4025 s vs hand 2.4503 s (−1.9%; the hand value used the old braking, see 6) |
| 2 MEDIUM no turning-time limit | trapezoid turn time between heading keys; slower drive, or stop-and-turn within 5 cm | turn in place mid-path: 2.112 s at 4, 2, 1 and 0.5 cm spacing |
| 3 MEDIUM spinning up uses no drive force | a = F ÷ (m + I·dθ/ds ÷ r) | case (c) 1.961 s (reviewer's range 1.888–1.994 s) |
| 4 MEDIUM curvature over ±10 cm | exact Bezier curvature; arcs 1 ÷ R | κ = 2, 6, 12 exact (test) |
| 5 LOW one-sample path = 0 s | 2√(Δs ÷ a) for a step at rest at both ends | 1 cm path > 0.05 s (test) |
| 6 LOW braking × efficiency | braking force ÷ efficiency | case (a) 1.7256 s vs reviewer's 1.726 s |
| 7 LOW r_module text | PHYSICS.md now says 0.386 m | |
| 8 LOW unlabeled guesses | labeled ESTIMATE in PHYSICS.md | |

Open: an independent recheck of case (b) with the new braking.

## Phase 6, Step 6.1: battery and motor current (2026-12-07)

Model: `sim/battery.py`; hand calculations: `tests/test_battery.py` (14 tests). Reviewed by the
physics-expert sub-agent, which reproduced the hand calculations independently:

| Check | Hand / reviewer | Code |
| --- | --- | --- |
| Kraken X60 FOC: R, ke, kt | 0.02485 Ω, 0.019675 V·s/rad, 0.019480 N·m/A | same |
| 4 motors at 80 A, standstill, 12.5 V, 0.02 Ω | 11.38 V, 55.9 A (quadratic) | same; equals WPILib BatterySim's V = V_rest − R·ΣI |
| Supply current, half free speed, 80 A | 53.08 A | same |
| Default robot, full torque (reviewer) | 11.32 V at 0, 8.84 V at ¼, **7.51 V at ½**, 9.79 V at ¾ of free speed | (used in Step 6.2) |

The worst sag comes at about half speed, not at a standstill.

| Finding | What we did |
| --- | --- |
| The 70 A supply limit never applies to the default robot; the time-based lower limit is what matters | Added `supply_lower_limit_a` 40 A and `supply_lower_time_s` 1.0 s (Phoenix 6 defaults, checked in CTRE's CurrentLimitsConfigs docs). Applied along the path in Step 6.2. The 70 A default isn't confirmed: ask the software lead (Data to collect, item 3). |
| Brownout 6.8 V is the wrong threshold | Changed to 6.75 V: roboRIO 2 default (Stage 2), adjustable; roboRIO 1 is 6.3 V (WPILib docs, "roboRIO Brownout and Understanding Current Draw"). Check SystemCore at kickoff. |
| Braking with back-EMF above the bus generates more than the stator limit | Labeled `generator` and tested; regen numbers are rough. |
| Voltage search could skip a narrow window; "collapsed" returned an invented voltage | Finer search near the edge; a collapse returns no voltage (certain brownout). |
| Free current as friction is wrong for negative speed | Negative speed is rejected. |
| Steering peaks, per-motor branch wiring, battery recovery and drain not modeled | Listed in PHYSICS.md; wiring resistance is calibrated from robot logs (Data to collect, item 6). |
| For Step 6.2: sag alone makes top speed too high (cruise current is small) | Plan: replace `speed_efficiency` with a drag current per motor (ESTIMATE ~10–15 A, calibrated from logs); keep efficiency on torque. |

## Phase 6, Step 6.2: the battery in the profile (2026-12-07)

Code: `sim/motor.py`, `sim/powertrain.py`, `sim/drivetrain.py` (sprint), `sim/profile.py`
(tables, `SupplyTimer`, `electrical_pass`). `speed_efficiency` became a calibration factor (1.0);
a per-motor drag current (10 A, ESTIMATE) replaces the old 90% top-speed factor. The profile's
hand-calculation tests use an "ideal battery" (12 V, no resistance, no drag, 0.9 efficiencies),
which reproduces the straight-line motor curve exactly.

The physics-expert hand-calculated from the parts files before reading the code:

| Check (default robot, η 0.9 as reviewed) | Reviewer | Code |
| --- | --- | --- |
| Top speed (51 A, 11.47 V on the bus) | 4.788 m/s | 4.788 m/s |
| Half of top speed, full throttle | 65.3 A per motor, 264 A, 7.21 V | (drive table) |
| 5 m sprint / time to 95% of top speed | 1.4965 s / 1.189 s | 1.496 s / 1.188 s |
| Rounded 90° corner with the new braking | 2.3887 s | 2.3906 s (test: ±0.5%) |
| Full throttle, worst point | 6.84 V, 283 A | 6.84 V, 283 A (test) |

| Finding | What we did |
| --- | --- |
| HIGH: lowest voltage optimistic. Following the profile the front wheels slip, so the motors were asked for less than a driver at full stick asks for | Report both; the brownout warning uses full throttle. Default robot: 6.84 V, 0.09 V above brownout (shown orange in Charts & data). |
| MEDIUM: energy counted V_bus·I (misses the battery's own heat) and netted regen | Energy = V_rest·I; regen reported separately (test). |
| MEDIUM: efficiency and drag both described gear/bearing losses | Efficiency = gear mesh under load, default 0.90 → 0.95; drag = no-load friction. |
| LOW-MED: no drag at a standstill (launch accel ~7% high) | Drag counts whenever the motor pushes (static friction); test. Max accel now 0.67 g. |
| Braking test tolerance widened to 2.5% | Back to ±0.5% around the reviewer's 2.3887 s. |
| SupplyTimer counted curve-grip-limited steps as full throttle | Full throttle only when the motors set the pace. Open: whether Phoenix resets its timer after a short dip (not in CTRE's docs). In a default sprint the supply limit would bind only ~0.1 s, so the 1 s lower limit rarely starts. |
| A collapsed sample stored a meaningless current | Stored as none; peaks skip it. |
| Spinning modules faster than the robot; turning in place draws no drive current | Listed in PHYSICS.md as not modeled. |

Default robot after the fixes: top speed 4.788 m/s (15.7 ft/s), max accel 0.67 g, 5 m sprint
1.483 s, 95% of top speed after 1.14 s, full throttle lowest 6.84 V / 283 A.

## Phase 6, Step 6.3: metrics, and a grip fix in the profile (2026-12-07)

The new grip metric found that the profile could go past its own grip circle by up to 3.5%
(braking into a curve) and 0.7% (where a curve tightens): each 2 cm step checked grip only at the
slower end. Fix: each step finds the fastest speed with grip holding at both ends (bisection only
when the far end is short). Peak grip use on the curved test plan: 105% → 100.0%; its time
16.57 s → 16.57 s (no change: the overshoot was brief). Test: `test_grip_never_exceeded_in_curves`.

Hand calculations in `tests/test_metrics.py`: tipping margin (tips at g × 10.75 in ÷ 10 in), a
1.0 s defense delay costs exactly 1.0 s, energy equals the battery total, brownout only with a bad
battery.

## Phase 6, Step 6.4: speed and battery voltage charts (2026-12-10)

Display only: the charts plot the per-sample `v` and `bus_v` the server already computes (checked
in 6.2 and 6.3); no new physics.

| Check | How | Result |
|---|---|---|
| Chart values match the samples | Browser test: 5 fake samples, marker at 2.5 s reads the interpolated 9.50 V | Pass |
| Tick spacing | `ticks(0, 3.82, 6)` = 0,1,2,3 s; `ticks(6.2, 15.5, 5)` = 8,10,12,14 V | Pass |
| Clicking a chart seeks | Click halfway across the plot of a 4 s path seeks to 2.0 s (±0.05) | Pass |
| Demo drive plan by eye | Speed peaks at the 4.5 m/s top-speed line; lowest voltage 8.3 V matches the "Lowest battery voltage" metric | Pass |
| Open question | Voltage rises to about 14.5 V when hard braking starts (regen into a 20 mΩ battery + wiring) | Closed in 6.5 below |

## Phase 6, Step 6.5: the regen voltage peak (2026-12-10)

Physics-expert review of the 14.5 V jump on the voltage chart when hard braking starts.
**Verdict: correct, and an upper bound.** No code change.

Hand calculation (default robot, 143 lb, braking at 8.14 m/s² = 0.83 g from 4.092 m/s, the peak
sample of the Demo drive plan):

| Step | Value |
|---|---|
| Force per wheel: 64.86 kg × 8.14 ÷ 4 | 132.1 N |
| Motor torque: 132.1 × 0.0508 × 0.95 ÷ 6.03 | 1.057 N·m = 54.3 A of torque current |
| Stator current (friction 2 A + drag 10 A helps braking) | −42.3 A |
| Motor speed, back-EMF | 485.7 rad/s, 9.557 V |
| Motor voltage: −42.3 × 0.02485 + 9.557 | 8.507 V (below the EMF: the motor generates) |
| Power back: 4 × 8.507 × 42.3 | 1438 W |
| Energy check: 2162 W at the wheels − 108 gearbox − 459 friction − 177 winding heat | 1418 W (1.4% off: the spec sheet's kt and ke differ by ~1%) |
| Battery: V = 12.5 + 0.020 × (1438 ÷ V − 3) | **14.43 V** at −96.6 A; the code gives 14.43 V |

| Check | How | Result |
|---|---|---|
| Hand calculation | `test_regen_peak_hand_calc` | Pass |
| Energy balance (no sign error) | `test_regen_energy_balance` | Pass |
| Battery resistance | 0.016 Ω → 14.09 V; 0 Ω → exactly 12.5 V (`test_regen_resistance_sensitivity`) | Pass |
| Supply limit doesn't cap regen | Pins today's behavior (`test_regen_ignores_supply_limit`) | Pass |
| 6 m sprint and stop | Peak 14.70 V, while braking (`test_profile_battery_regen_peak`) | Pass |

Why the peak is an upper bound (confidence in brackets):
- Regen happens with active braking: the controller puts less voltage on the motor than its
  back-EMF (high). Neutral brake mode shorts the windings, so the energy becomes heat in the motor
  and the battery barely rises (medium-high: physics, not a CTRE statement).
- Not modeled, each lowering a real peak by about 0.1–0.4 V (ESTIMATE): the battery's voltage
  staying low for a moment after a hard sprint; controller switching losses; wiring from the
  PDH to each motor; a controller ramping into braking over 10–50 ms (the robot is already
  slower when braking peaks: about 14.3 V after 25 ms).
- The jump looks instant on the chart because the profile switches straight from full
  acceleration to full braking. A real robot ramps between them.
- Whether Phoenix 6 supply limits also cap regen isn't documented (no source found). It doesn't
  matter here: regen is −24.9 A per motor, below both supply limits.

Still open: compare with a real robot log of a hard stop (Data to collect, item 6).

### Bug found by the 6.5 ux-review: straights between two rounded corners

A straight piece between two Reach corners got the corners' curvature (1 / 0.15 m = 6.67 1/m), so
the robot crawled along it at the curve speed. Cause: `round_corners` (`sim/path.py`) dropped the
line's own end point where each arc starts, and `_resample` gives a piece the smaller curvature of
its two end points: between two arc points that is the arc's. Fix: keep the line's end points.

| Check | How | Result |
|---|---|---|
| U path (5 m up, 4 m across, 5 m down, Reach corners) | Middle straight: curvature 0 (was 6.67 1/m), top speed on it 4.41 m/s (was 1.26 m/s) | Pass |
| Path length by hand | 14 − 4 × 0.15 + π × 0.15 = 13.871 m; code 13.8712 m; samples still 2 cm apart | Pass |
| Corners still arcs | Peak curvature 6.67 1/m = 1 / 0.15 m | Pass |
| Regression test | `test_straight_between_two_rounded_corners_is_straight` fails before the fix, passes after | Pass |
| Long winding drive plan | 16.57 s → 12.24 s (it has six such straights). Demo drive: no change (5.96 s) | — |

## Phase 8: auto mode (2026-12-16)

Tests: `tests/test_match_rules.py`, `tests/test_actions.py`, `tests/test_auto.py`, and the browser test.

| Check | How | Result |
|---|---|---|
| Rules and points, 2023–2026 | rules-lawyer read the manuals on its own, then compared; official Q&A for the line edges | Points, lengths and starts right. Center line was 1 in off (middle of the tape, not the edge that counts): fixed |
| Red side | Computed from blue; its start edge lands on the red tape of the CAD (2026: the drawings) | Pass |
| Action time | 2 s + 3 s of actions make the path exactly 5 s longer | Pass |
| Energy while waiting | 12.5 V × 3 A × 5 s = 187.5 J = 0.0521 Wh | Pass, after two fixes: the last braking current was dropped, and motor drag was charged at standstill |
| Old paths | Six sample drives before and after: same times | Pass. Energy changed only with a defense delay (0.570 → 0.585 Wh) and a turn in place (0.725 → 0.691 Wh) |
| Points | 2026: 8 × 1 + 15 = 23. 2025: LEAVE 3 + L4 7 + L1 3 = 13 | Pass |
| Laps that fit | The suggested number fits and one more does not, both simulated | Pass |
| Center line, 2026 | Back bumper 1 cm short of and 1 cm past x = 8.2959 m, both alliances | No foul / MAJOR FOUL |
| Pieces, 2026 | Start with 8 FUEL: score 9 → 8 points and a warning; score 8, pick up 12, score 20 → 8 + 12 = 20 | Pass |
| Climb within reach, 2026 | Frame edge 0.3048 m (12 in, R105) from the UPRIGHT, ± 1 cm: 15 / 0 points; blue at the red TOWER: 0 | Pass |
| Climb, 2023 | Robot's center 9 cm inside / 11 cm outside the CHARGE STATION's edge: 12 / 0 points | Pass |
| Starting position | A legal and an illegal start per season, both alliances | Pass |

Not modeled: the power a real turn in place takes (it counts as electronics only, so energy is slightly low), the robot
coasting after time runs out, pieces that score in the 3 s after auto, and whether the robot is close enough to pick up or score.
