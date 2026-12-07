---
name: frc-physics
description: Physics models, assumptions and pitfalls for FRC swerve driving in 5924 Simulator. Use when writing, deriving, or reviewing any drivetrain, motion-profile, traction, tipping, bump or battery calculation.
---

# FRC swerve physics for 5924 Simulator

## Ground rules

- SI units everywhere in code (m, kg, s, N, N·m, rad, A, V). Convert at the UI only.
- Every motor/module number comes from a parts file with a source link; never type a spec
  number into physics code.
- State every assumption in a comment and in `docs/PHYSICS.md`. Mark estimates as estimates.
- Prefer a simple model that can be checked by hand over a complex one that can't.

## Models

**DC motor (per motor):** linear torque–speed curve.
τ(ω) = τ_stall · (1 − ω/ω_free) at nominal voltage, scaled by actual voltage V/V_nom.
Current I = I_free + (I_stall − I_free) · τ/τ_stall. Apply stator current limits by capping τ
(τ_max = k_t · (I_limit − I_free), k_t = τ_stall / (I_stall − I_free)). FOC and non-FOC
are different parts entries.

**Drive module:** wheel speed v = ω_motor / G · r_wheel. Wheel force F = τ · G · η / r_wheel.
Use a drivetrain efficiency η (typical estimate 0.85–0.95; document the value used).
Real free speed is lower than theoretical; expose a calibration factor.

**Traction:** total tractive force ≤ μ · m · g (μ from tread data, estimate ~1.0–1.2 for common
FRC treads on carpet). Combined acceleration uses the friction circle:
√(a_long² + a_lat²) ≤ μ · g. Lateral acceleration in a curve a_lat = v² · κ.

**Tipping:** with CG height h and half track/wheelbase d (to the wheel contact patch), the
robot tips when a > g · d / h. Check front–back and side–side separately, and the combined
direction for diagonal acceleration. Weight transfer also unloads wheels, which lowers available
traction before tipping; note it.

**Swerve rotation:** the module velocity is v_module = v_robot + ω × r_module. Every module must
stay ≤ v_max, so rotation reduces available translation speed. The same applies to acceleration.

**Time-optimal profile along a path:** sample the path by arc length. At each sample, compute
the max speed (speed mode cap, curvature limit √(μg/κ), bump/zone caps, module speed limit with
rotation). Forward pass with the max acceleration available at the current speed; backward pass
with the max braking; take the minimum. Boundary conditions: v = 0 at stop waypoints and at the
start; Reach waypoints impose only their curvature limit. The crossing of the forward and
backward curves is the "stop accelerating / start braking" point.

**Bumps / ramps:** modeled as a max safe crossing speed (lower for higher CG) plus the time to
slow down and speed back up. Values are estimates until calibrated (MoSim benchmark, real logs).
Don't claim more precision than that.

**Battery:** V = V_oc − I_total · (R_internal + R_wiring), R_internal ≈ 0.015 Ω (estimate).
Feed the sagged voltage back into the motor model. Flag brownout against the season's control
system threshold (from the rules or parts file; confirm for the 2027 control system).

## Pitfalls to check every time

- Using theoretical free speed without efficiency or voltage sag (too optimistic).
- Forgetting that the traction limit applies to braking too.
- Ignoring rotation's share of module speed.
- Curvature from a coarse sample of the path (noisy κ → fake speed limits).
- Mixing wheel radius and diameter; rpm vs rad/s; per-motor vs total force.
- Current limit applied to supply current when it should be stator current (or the reverse).
- Results that change with the time step or sample spacing (convergence check).

## Hand-calculation template

1. Inputs with units and sources.
2. Theoretical free speed → realistic top speed.
3. Max acceleration: min(motor at low speed, traction, tipping).
4. Straight sprint over distance d: time with a trapezoid or triangle profile.
5. Compare with the simulator; report % difference.
