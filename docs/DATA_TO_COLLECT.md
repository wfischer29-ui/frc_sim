# Data to collect

Real measurements that replace the simulator's ESTIMATE values. Every number below has a
starting guess in `parts/defaults.json`; the closer these are to our robot, the more the
simulator's times, battery warnings and limits can be trusted. Tick an item when the number is
in. Write the numbers down with the date and which robot or battery they came from, then put
them into the simulator (Robot settings) or give them to whoever maintains it.

Never put names or other personal details in the shared files: "battery 3", "the 2026 robot".

## 1. Battery Beak readings (resistance)

- **Who:** anyone who tests batteries (electrical).
- **How:** test each competition battery with the Battery Beak and write down its **internal
  resistance** (Rint, usually shown in milliohms). The percentage on the screen is not the same
  number. Note the battery's label and its voltage.
- **Replaces:** Battery resistance (estimate 0.015 ohm). Old or weak batteries read higher:
  use a typical competition battery, and the worst one to see the worst case.

## 2. Battery voltage at the start of a match

- **Who:** drive team.
- **How:** the Driver Station shows battery voltage; note it with the robot enabled but not
  moving, at the start of a few practice matches.
- **Replaces:** Battery resting voltage (estimate 12.5 V).

## 3. Drive motor current limits from the robot code

- **Who:** software lead.
- **How:** in the drive code (Phoenix 6 TalonFX config, CurrentLimits), copy the **stator
  current limit**, the **supply current limit**, the **supply lower limit** and the **supply
  lower time**, and whether each is enabled.
- **Replaces:** stator 80 A, supply 70 A (estimates); lower limit 40 A after 1.0 s (Phoenix 6
  defaults).

## 4. One BLine curved-path time

- **Who:** a programmer who uses BLine.
- **How:** pick one auto path with a curve. Send its waypoints (field coordinates) and the time
  BLine predicts for it, plus the robot settings used in BLine (max speed, max acceleration).
  If the path was driven on the real robot, the real time too.
- **Checks:** the curved-path time of the simulator (Phase 5 validation).

## 5. A MoSim recording

- **Who:** anyone with MoSim and a few minutes.
- **How:** follow `docs/MOSIM_BENCHMARK.md` (straight sprint, a turn, a BUMP crossing).
- **Checks:** whole-path times and BUMP crossing speeds.

## 6. Robot logs of a sprint and a stop

- **Who:** software lead, at a practice session with the real robot.
- **How:** record a log (WPILib DataLog `.wpilog` or AdvantageKit) while the robot drives a
  straight full-speed sprint of a few meters, then brakes to a stop. The useful signals:
  battery voltage, each drive motor's stator and supply current, and wheel or robot speed.
  A **coast-down** is useful too: get to top speed, then let go of the stick with the motors in
  coast mode and log how fast the robot slows.
- **Replaces / checks:** wiring resistance (voltage drop ÷ current), real top speed, Drive friction
  current (the steady current at top speed, or from the coast-down), acceleration, and the
  battery-sag model, including how close full throttle gets to brownout.
- **Also log a hard stop with active braking:** drive at top speed, then stop with the robot code
  (closed loop, like an auto path), not by letting go of the stick. Log the battery voltage for
  about 1 s. The simulator predicts a short rise to about 14.4 V; this checks that number (it's
  probably 0.3–1 V too high).

## 7. Wheel grip push test

- **Who:** mechanical.
- **How:** on carpet, pull the robot sideways with a luggage scale until the wheels slide (modules
  locked). Grip = pull force ÷ robot weight. Repeat three times.
- **Replaces:** Wheel grip μ (estimate 1.1).

## 8. Robot weight

- **Who:** mechanical.
- **How:** weigh the robot alone, the bumpers, and the battery.
- **Replaces:** the three weight settings (estimates 115, 15 and 13 lb).

## 9. Center of gravity height and wheel positions from CAD

- **Who:** CAD.
- **How:** in Onshape, the mass properties of the whole robot give the center of gravity height
  above the floor. Also measure the distance from the frame edge to each wheel's contact point.
- **Replaces:** CG height (height profile estimate) and Wheel inset (estimate 2.75 in).

## 10. Current of the other mechanisms

- **Who:** software or electrical, from the same logs as item 6.
- **How:** while driving, how much current do the shooter, intake, compressor and steering motors
  draw together? A steady average is enough.
- **Replaces:** Other loads (estimate 3 A).
