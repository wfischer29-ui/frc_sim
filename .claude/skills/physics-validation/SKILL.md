---
name: physics-validation
description: How to test and validate 5924 Simulator physics against hand calculations and trusted references (ReCalc, WPILib, Choreo/PathPlanner, MoSim, robot logs). Use when writing physics tests or checking a result.
---

# Physics validation for 5924 Simulator

## Rules

- Every physics function gets at least one test with a value derived **outside** the code (hand
  calculation or reference tool), with its source written in the test.
- Tolerance: within 10% of a reference tool; within 1% of an exact hand calculation of the same
  simplified model. Larger gaps must be explained before anyone trusts the result.
- Never edit the physics to make a test pass without explaining the physical reason.
- Record every reference comparison in `docs/VALIDATION.md`: date, inputs, reference, simulator
  value, % difference, pass/fail.

## Standard test cases

1. **Units/sanity:** zero distance → zero time; doubling mass never increases acceleration;
   results don't change by more than 0.5% when the time step or sample spacing is halved.
2. **Top speed:** compare with the hand calculation and ReCalc for the same motor, ratio, wheel.
3. **Straight sprint** (e.g. 5 m and the full field length): trapezoid/triangle hand calculation.
4. **Traction limit:** with very strong motors, acceleration must equal μ·g (not more).
5. **Tipping:** with a high CG, the acceleration must be capped at g·d/h.
6. **Curve:** a constant-radius arc reaches √(μ·g·R) and not more; compare a full path with
   Choreo or PathPlanner.
7. **Stop vs Reach:** speed is 0 at stop waypoints, and > 0 through a gentle Reach waypoint.
8. **Rotation:** driving while spinning is never faster than driving without spinning.
9. **Battery:** compare voltage sag with the WPILib battery model for the same current.
10. **MoSim benchmark:** times recorded by a person driving MoSim (sprint, curve, bump), with the
    robot settings written down. Treat as approximate (human driving); look for big gaps.
11. **Robot logs (when available):** compare real vs. simulated speed and voltage on the same path.

## Tools

- Everything: `.venv/bin/pytest` (physics in `sim/`, tests in `tests/`).

## Output

A table: test, expected (source), actual, % diff, pass/fail; then the failures explained.
