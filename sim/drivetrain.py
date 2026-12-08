"""Swerve drivetrain limits: how fast the robot can go and how hard it can accelerate.

Inputs are the robot settings from the Robot settings window (inches/pounds, as the user
types them); everything is converted to SI right away. The physics is explained in
docs/PHYSICS.md and the frc-physics skill. Every ESTIMATE input has a default in
parts/defaults.json with the reason for its value.
"""

from sim.motor import MotorCurve  # noqa: F401  (re-exported for older imports)
from sim.parts import load_parts
from sim.powertrain import MODULES, Powertrain

G = 9.80665  # m/s^2
IN = 0.0254  # m per inch
LB = 0.45359237  # kg per pound


def resolve_robot(settings: dict | None = None) -> dict:
    """Fill in anything missing from the defaults and pick module-dependent values."""
    parts = load_parts()
    defaults = parts["defaults"]
    robot = {**defaults["robot"], **(settings or {})}
    module = parts["modules"].get(robot["module"])
    if module is None:
        raise ValueError(f"Unknown swerve module '{robot['module']}'")
    robot.setdefault("drive_ratio", None)
    if robot["drive_ratio"] is None:
        robot["drive_ratio"] = module["default_drive_ratio"]
    if robot.get("steer_motor") not in module["steer_motors"]:
        robot["steer_motor"] = module["default_steer_motor"]
    if robot.get("drive_motor") not in module["drive_motors"]:
        robot["drive_motor"] = module["drive_motors"][0]
    if not module.get("custom_wheel") or not robot.get("wheel_diameter_in"):
        robot["wheel_diameter_in"] = module["wheel_diameter_in"]
    if robot.get("cg_height_in") is None:
        robot["cg_height_in"] = defaults["height_profiles"][robot["height_profile"]]["cg_height_in"]
    if (settings or {}).get("wheel_inset_in") is None:
        # Not typed by the user: the module's measured inset if known, else the default estimate.
        robot["wheel_inset_in"] = module.get("wheel_inset_in") or defaults["robot"]["wheel_inset_in"]
    return robot


def compute_limits(settings: dict | None = None) -> dict:
    """Return the robot's speed and acceleration limits (SI) and which one is in control."""
    parts = load_parts()
    robot = resolve_robot(settings)
    module = parts["modules"][robot["module"]]
    motor = MotorCurve.from_part(parts["motors"][robot["drive_motor"]], robot["motor_mode"])

    ratio = float(robot["drive_ratio"])
    wheel_radius = robot["wheel_diameter_in"] * IN / 2
    mass = (robot["robot_weight_lb"] + robot["bumper_weight_lb"] + robot["battery_weight_lb"]) * LB
    cg_height = robot["cg_height_in"] * IN
    eta = robot["drivetrain_efficiency"]
    _check_inputs(ratio, wheel_radius, mass, cg_height, robot)

    # Top speed: the spec-sheet number, and the real one: with friction (drag current) and the
    # battery sagging under the current that takes (sim/powertrain.py).
    theoretical_top_speed = motor.free_speed_rad_s / ratio * wheel_radius
    powertrain = Powertrain.from_robot(robot, parts)
    top_speed = powertrain.top_speed()
    cruise = powertrain.demand(top_speed, 0.0)

    # Acceleration limits (from a stop, where the motor torque is highest).
    launch = powertrain.drive(0.0)
    torque = launch["torque_nm"]
    wheel_force = launch["force_n"]  # per module
    motor_accel = MODULES * wheel_force / mass
    traction_accel = robot["wheel_cof"] * G

    # Tipping: the robot tips when a * h > g * d, with d = half the distance between the
    # wheel contact points in the direction of the acceleration.
    half_wheelbase = (robot["frame_length_in"] / 2 - robot["wheel_inset_in"]) * IN
    half_trackwidth = (robot["frame_width_in"] / 2 - robot["wheel_inset_in"]) * IN
    tip_accel_length = G * half_wheelbase / cg_height
    tip_accel_width = G * half_trackwidth / cg_height
    tip_accel = min(tip_accel_length, tip_accel_width)

    # Each idealized limit on its own (what the bars show) ...
    candidates = {"motor": motor_accel, "traction": traction_accel, "tipping": tip_accel}
    # ... and the real combined limit: accelerating shifts weight onto the back wheels, so the
    # front wheels lose grip long before "mu * g". Checked driving forward and sideways;
    # a swerve robot drives both ways, so the lower one is the robot's max.
    forward = axle_limited_accel(mass, half_wheelbase, cg_height, robot["wheel_cof"], wheel_force)
    sideways = axle_limited_accel(mass, half_trackwidth, cg_height, robot["wheel_cof"], wheel_force)
    combined = min(forward, sideways, key=lambda r: r["accel"])

    sprint = sprint_profile(5.0, mass, half_wheelbase, cg_height, robot["wheel_cof"], powertrain, top_speed)

    return {
        "robot": robot,
        "mass_kg": mass,
        "wheel_radius_m": wheel_radius,
        "theoretical_top_speed_m_s": theoretical_top_speed,
        "top_speed_m_s": top_speed,
        "motor_torque_nm": torque,
        "wheel_force_n": wheel_force,
        "accel_limits_m_s2": candidates,
        "tip_accel_m_s2": {"front_back": tip_accel_length, "side_to_side": tip_accel_width},
        "accel_forward_m_s2": forward["accel"],
        "accel_sideways_m_s2": sideways["accel"],
        "max_accel_m_s2": combined["accel"],
        "limiting_factor": combined["limit"],
        "sprint_5m_s": sprint["time_s"],
        "time_to_95pct_s": sprint["time_to_95pct_s"],
        "battery": {
            "launch_bus_v": launch["bus_v"],
            "cruise_bus_v": cruise["bus_v"],
            "cruise_current_a": cruise["total_a"],
            "sprint_min_bus_v": sprint["min_bus_v"],
            "sprint_peak_current_a": sprint["peak_current_a"],
            "full_throttle_min_bus_v": sprint["full_throttle_min_bus_v"],
            "full_throttle_peak_current_a": sprint["full_throttle_peak_current_a"],
            "brownout_v": robot["brownout_v"],
        },
        "unverified": _unverified(module, ratio),
    }


def axle_limited_accel(mass, half_base, cg_height, mu, wheel_force_cap):
    """Most acceleration with weight transfer between the front and back wheel pairs.

    Accelerating by a moves m*a*h/L of weight from the front pair to the back pair (L is the
    distance between their contact points). Each wheel pushes at most the smaller of its motor
    force and mu x its share of the weight. Find the largest a where the wheels can still make
    m*a, by bisection (the push available minus m*a only goes down as a goes up).
    Returns the acceleration and what limits each pair ("motor" or "grip"), or "tipping".
    """
    weight = mass * G
    wheelbase = 2 * half_base
    tip = G * half_base / cg_height

    def pair_forces(a):
        shift = mass * a * cg_height / wheelbase
        front_normal = max(0.0, weight / 2 - shift)
        back_normal = weight / 2 + shift
        front = 2 * min(wheel_force_cap, mu * front_normal / 2)
        back = 2 * min(wheel_force_cap, mu * back_normal / 2)
        return front, back

    def surplus(a):
        front, back = pair_forces(a)
        return front + back - mass * a

    if surplus(tip) >= 0:
        return {"accel": tip, "limit": "tipping"}
    low, high = 0.0, tip
    for _ in range(60):
        mid = (low + high) / 2
        if surplus(mid) >= 0:
            low = mid
        else:
            high = mid
    a = low
    shift = mass * a * cg_height / wheelbase
    front_grip = mu * max(0.0, weight / 2 - shift) / 2 < wheel_force_cap
    back_grip = mu * (weight / 2 + shift) / 2 < wheel_force_cap
    if front_grip and back_grip:
        limit = "traction"
    elif front_grip:
        limit = "front_grip"  # front wheels slip as weight shifts back; back wheels at motor limit
    else:
        limit = "motor"
    return {"accel": a, "limit": limit}


def sprint_profile(distance, mass, half_base, cg_height, mu, powertrain, top_speed, dt=0.0005):
    """Straight-line sprint from a stop, full throttle, with the battery.

    The wheel force at each speed comes from the powertrain (motor torque falls as speed rises
    and as the battery sags); each step uses the weight-transfer limit. Every 10 ms the battery
    is checked with the force really used. Returns the time to cover `distance`, the time to
    reach 95% of top speed, the lowest battery voltage and highest current on the way, and the
    same at full throttle (every motor at its limit even while the front wheels slip: the worst
    case, used for the brownout warning).
    """
    steps = 100
    table, full, guess = [], [], None
    for i in range(steps + 1):
        r = powertrain.drive(top_speed * i / steps, guess=guess)
        guess = r["bus_v"]
        table.append(r["force_n"])
        full.append((r["bus_v"], r["total_a"]))

    def force_at(v):
        x = min(steps, max(0.0, v / top_speed * steps))
        i = min(steps - 1, int(x))
        return table[i] + (table[i + 1] - table[i]) * (x - i)

    t = x = v = 0.0
    t95 = None
    min_v, peak_a = None, 0.0
    check_every = round(0.01 / dt)
    n = 0
    while x < distance and t < 30:
        a = axle_limited_accel(mass, half_base, cg_height, mu, force_at(v))["accel"]
        if n % check_every == 0:
            r = powertrain.demand(v, mass * a / MODULES, guess=guess)
            guess = r["bus_v"]
            min_v = r["bus_v"] if min_v is None else min(min_v, r["bus_v"])
            peak_a = max(peak_a, r["total_a"])
        v += a * dt
        x += v * dt
        t += dt
        n += 1
        if t95 is None and v >= 0.95 * top_speed:
            t95 = t
    # Full throttle (every motor at its limit, as a driver at full stick asks): the worst case.
    return {"time_s": t, "time_to_95pct_s": t95, "min_bus_v": min_v, "peak_current_a": peak_a,
            "full_throttle_min_bus_v": min(b for b, _ in full), "full_throttle_peak_current_a": max(a for _, a in full)}


def check_rules(robot: dict, season: str, limits_file: dict | None) -> list[dict]:
    """Compare the robot with the season's robot rules; return warnings with rule numbers."""
    if not limits_file:
        return []
    rules = limits_file["limits"]
    warnings = []

    def warn(key, actual, text):
        rule = rules.get(key)
        if rule and actual > rule["value"] + 1e-9:
            warnings.append({"rule": rule.get("rule"), "message": text.format(actual=actual, limit=rule["value"])})

    perimeter = 2 * (robot["frame_length_in"] + robot["frame_width_in"])
    warn("max_frame_perimeter_in", perimeter, "Frame perimeter {actual:.1f} in is over the {limit:.0f} in limit")
    warn("max_weight_no_bumpers_battery_lb", robot["robot_weight_lb"],
         "Robot weight {actual:.1f} lb is over the {limit:.0f} lb limit (no bumpers, no battery)")
    warn("max_weight_with_bumpers_lb", robot["robot_weight_lb"] + robot["bumper_weight_lb"],
         "Robot + bumpers {actual:.1f} lb is over the {limit:.0f} lb limit")
    warn("bumper_max_past_frame_in", robot["bumper_thickness_in"],
         "Bumpers stick out {actual:.2f} in, more than the {limit:.1f} in allowed")
    return warnings


def _check_inputs(ratio, wheel_radius, mass, cg_height, robot):
    problems = []
    if ratio <= 0:
        problems.append("drive ratio must be positive")
    if wheel_radius <= 0:
        problems.append("wheel diameter must be positive")
    if mass <= 0:
        problems.append("weight must be positive")
    if cg_height <= 0:
        problems.append("center of gravity height must be positive")
    if min(robot["frame_length_in"], robot["frame_width_in"]) <= 2 * robot["wheel_inset_in"]:
        problems.append("frame is too small for the wheel inset")
    for key in ("drivetrain_efficiency", "speed_efficiency"):
        if not 0 < robot[key] <= 1:
            problems.append(f"{key} must be between 0 and 1")
    if not robot["battery_voltage_v"] > robot["brownout_v"]:
        problems.append("battery voltage must be above the brownout voltage")
    if robot["battery_resistance_ohm"] < 0 or robot["wiring_resistance_ohm"] < 0:
        problems.append("resistances can't be negative")
    if robot["other_loads_a"] < 0 or robot["drive_drag_current_a"] < 0 or (robot.get("supply_current_limit_a") or 0) < 0:
        problems.append("currents can't be negative")
    if problems:
        raise ValueError("; ".join(problems))


def _unverified(module: dict, ratio: float) -> list[str]:
    names = {"wheel_diameter_in": "wheel diameter", "steer_ratio": "steering ratio", "drive_ratios": "drive ratios"}
    # verified: True = maker's own page, "secondary" = team-checked other source, False = not checked
    notes = [f"{module['name']} {names.get(key, key)}" for key, ok in module.get("verified", {}).items() if ok is False]
    for r in module.get("drive_ratios", []):
        if abs(r["ratio"] - ratio) < 1e-9 and r.get("verified", False) is False:
            notes.append(f"drive ratio {r['name']}")
    return notes
