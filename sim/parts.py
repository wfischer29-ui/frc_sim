"""Parts library: motors, swerve modules and default robot values, loaded from parts/.

Each part is one JSON file with its numbers and the source they came from. To add a part,
add a file (see the add-component skill); nothing else needs to change.
"""

import json
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PARTS_DIR = ROOT / "parts"
SEASONS_DIR = ROOT / "seasons"

MOTOR_MODE_KEYS = ("free_speed_rpm", "free_current_a", "stall_torque_nm", "stall_current_a")


def _load_dir(folder: Path) -> dict[str, dict]:
    parts = {}
    for path in sorted(folder.glob("*.json")):
        part = json.loads(path.read_text())
        if part.get("id") != path.stem:
            raise ValueError(f"{path}: 'id' must match the file name ({path.stem})")
        parts[part["id"]] = part
    return parts


@lru_cache(maxsize=1)
def load_parts() -> dict:
    """All parts plus defaults, as one dictionary (cached; restart the server after edits)."""
    return {
        "motors": _load_dir(PARTS_DIR / "motors"),
        "modules": _load_dir(PARTS_DIR / "modules"),
        "defaults": json.loads((PARTS_DIR / "defaults.json").read_text()),
    }


def load_robot_limits(season: str) -> dict | None:
    path = SEASONS_DIR / str(season) / "robot_limits.json"
    return json.loads(path.read_text()) if path.is_file() else None


def validate_parts(parts: dict) -> list[str]:
    """Return human-readable problems with the parts library; empty means OK."""
    problems = []
    for motor_id, motor in parts["motors"].items():
        if not motor.get("source", {}).get("url"):
            problems.append(f"motor {motor_id}: needs source.url")
        for mode_id, mode in motor.get("modes", {}).items():
            missing = [k for k in MOTOR_MODE_KEYS if not mode.get(k, 0) > 0]
            if missing:
                problems.append(f"motor {motor_id} mode {mode_id}: missing/zero {missing}")
            elif mode["stall_current_a"] <= mode["free_current_a"]:
                problems.append(f"motor {motor_id} mode {mode_id}: stall current must exceed free current")
    for module_id, module in parts["modules"].items():
        if not module.get("wheel_diameter_in", 0) > 0:
            problems.append(f"module {module_id}: needs wheel_diameter_in")
        for motor_id in module.get("drive_motors", []) + module.get("steer_motors", []):
            if motor_id not in parts["motors"]:
                problems.append(f"module {module_id}: unknown motor {motor_id}")
        if module.get("default_steer_motor") not in module.get("steer_motors", []):
            problems.append(f"module {module_id}: default_steer_motor must be one of steer_motors")
        ratios = [r["ratio"] for r in module.get("drive_ratios", [])]
        if not ratios and not module.get("custom_ratio"):
            problems.append(f"module {module_id}: needs drive_ratios or custom_ratio")
        if ratios and module.get("default_drive_ratio") not in ratios:
            problems.append(f"module {module_id}: default_drive_ratio must be one of drive_ratios")
        for r in module.get("drive_ratios", []):
            if not 3 < r["ratio"] < 15:
                problems.append(f"module {module_id}: drive ratio {r['ratio']} looks wrong")
    robot = parts["defaults"]["robot"]
    if robot["module"] not in parts["modules"]:
        problems.append(f"defaults: unknown module {robot['module']}")
    if robot["height_profile"] not in parts["defaults"]["height_profiles"]:
        problems.append(f"defaults: unknown height_profile {robot['height_profile']}")
    return problems
