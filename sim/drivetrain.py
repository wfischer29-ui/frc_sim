"""Swerve drivetrain limits: how fast the robot can go and how hard it can accelerate.

Inputs are the robot settings from the Robot settings window (inches/pounds, as the user
types them); everything is converted to SI right away. The physics is explained in
docs/PHYSICS.md and the frc-physics skill. Every ESTIMATE input has a default in
parts/defaults.json with the reason for its value.
"""

import math
from dataclasses import dataclass

from sim.parts import load_parts

G = 9.80665  # m/s^2
IN = 0.0254  # m per inch
LB = 0.45359237  # kg per pound
MODULES = 4


@dataclass(frozen=True)
class MotorCurve:
    """Straight-line DC motor model at nominal voltage."""

    free_speed_rad_s: float
    stall_torque_nm: float
    stall_current_a: float
    free_current_a: float

    @classmethod
    def from_part(cls, motor: dict, mode: str) -> "MotorCurve":
        m = motor["modes"][mode]
        return cls(
            free_speed_rad_s=m["free_speed_rpm"] * 2 * math.pi / 60,
            stall_torque_nm=m["stall_torque_nm"],
            stall_current_a=m["stall_current_a"],
            free_current_a=m["free_current_a"],
        )

    @property
    def kt(self) -> float:
        """Torque per amp (N·m/A), from the stall and free points."""
        return self.stall_torque_nm / (self.stall_current_a - self.free_current_a)

    def torque_cap(self, stator_current_limit_a: float) -> float:
        """Most torque the motor gives with a stator current limit (never above stall torque)."""
        return min(self.stall_torque_nm, max(0.0, self.kt * (stator_current_limit_a - self.free_current_a)))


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

    # Top speed: wheel surface speed at motor free speed, then the real-world fraction.
    theoretical_top_speed = motor.free_speed_rad_s / ratio * wheel_radius
    top_speed = theoretical_top_speed * robot["speed_efficiency"]

    # Acceleration limits (from a stop, where the motor torque is highest).
    torque = motor.torque_cap(robot["stator_current_limit_a"])
    wheel_force = torque * ratio * eta / wheel_radius  # per module
    motor_accel = MODULES * wheel_force / mass
    traction_accel = robot["wheel_cof"] * G

    # Tipping: the robot tips when a * h > g * d, with d = half the distance between the
    # wheel contact points in the direction of the acceleration.
    half_wheelbase = (robot["frame_length_in"] / 2 - robot["wheel_inset_in"]) * IN
    half_trackwidth = (robot["frame_width_in"] / 2 - robot["wheel_inset_in"]) * IN
    tip_accel_length = G * half_wheelbase / cg_height
    tip_accel_width = G * half_trackwidth / cg_height
    tip_accel = min(tip_accel_length, tip_accel_width)

    candidates = {"motor": motor_accel, "traction": traction_accel, "tipping": tip_accel}
    limiting = min(candidates, key=candidates.get)

    return {
        "robot": robot,
        "mass_kg": mass,
        "wheel_radius_m": wheel_radius,
        "theoretical_top_speed_m_s": theoretical_top_speed,
        "top_speed_m_s": top_speed,
        "motor_torque_nm": torque,
        "accel_limits_m_s2": candidates,
        "tip_accel_m_s2": {"front_back": tip_accel_length, "side_to_side": tip_accel_width},
        "max_accel_m_s2": candidates[limiting],
        "limiting_factor": limiting,
        # Simple estimate (constant acceleration, then cruise) until the Phase 5 profile exists.
        "time_to_top_speed_s": top_speed / candidates[limiting],
        "unverified": _unverified(module, ratio),
    }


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
    if problems:
        raise ValueError("; ".join(problems))


def _unverified(module: dict, ratio: float) -> list[str]:
    names = {"wheel_diameter_in": "wheel diameter", "steer_ratio": "steering ratio", "drive_ratios": "drive ratios"}
    notes = [f"{module['name']} {names.get(key, key)}" for key, ok in module.get("verified", {}).items() if not ok]
    for r in module.get("drive_ratios", []):
        if abs(r["ratio"] - ratio) < 1e-9 and not r.get("verified", False):
            notes.append(f"drive ratio {r['name']}")
    return notes
