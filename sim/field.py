"""Field files: loading and checking seasons/<year>/field.json.

A field file describes the field in meters, using the WPILib convention: origin at the
blue alliance wall corner, x along the long side toward red, y across the field, z up.
The format is documented in docs/ARCHITECTURE.md (format_version 1, draft).
"""

import json
from pathlib import Path

# Kinds of field element the simulator understands. The web page draws the same kinds
# (web/js/field_view.js); add a new kind in both places.
ELEMENT_TYPES = {
    "obstacle",  # robots can't drive through it
    "wall",      # extra wall pieces inside the field
    "bump",      # drivable, but slows robots down
    "passage",   # drivable underneath only if the robot is shorter than "clearance"
    "climb",     # climbing structure (robots can't drive through its footprint)
    "zone",      # an area painted on the carpet with rules attached (starting zone, ...)
    "line",      # a painted line, e.g. a starting line
}
ALLIANCES = {"red", "blue", None}

# Optional element flags (format_version 1 additions, all optional):
#   "z_base": m       a climb or obstacle that starts above the floor (drawn from there up)
#   "hanging": true   a climb part hanging on a chain (2025 CAGE): swings aside, doesn't block driving
#   "open": true      an open truss: drawn as a frame, not a solid block (2024 STAGE)
#   "tilt": {"axis": "y", "max_deg": 15, "pivot_z": 0.23}
#                     tips toward a robot driving on it, drawn only (2023 CHARGE STATION);
#                     the motion profile still treats it as a fixed bump
TOLERANCE_M = 0.01


def load_field(path: Path) -> dict:
    field = json.loads(Path(path).read_text())
    problems = validate_field(field)
    if problems:
        raise ValueError(f"{path} has problems:\n- " + "\n- ".join(problems))
    return field


def validate_field(field: dict) -> list[str]:
    """Return a list of human-readable problems; an empty list means the file is OK."""
    problems = []
    if field.get("format_version") != 1:
        problems.append("format_version must be 1")
    for key in ("season", "game", "size", "elements"):
        if key not in field:
            problems.append(f"missing '{key}'")
    if problems:
        return problems

    length = field["size"].get("length", 0)
    width = field["size"].get("width", 0)
    if not (0 < length < 30 and 0 < width < 20):
        problems.append(f"field size {length} x {width} m doesn't look like an FRC field (meters?)")

    ids = set()
    for i, element in enumerate(field["elements"]):
        label = f"element {i} ({element.get('id', 'no id')})"
        element_id = element.get("id")
        if not element_id:
            problems.append(f"{label}: missing 'id'")
        elif element_id in ids:
            problems.append(f"{label}: duplicate id")
        ids.add(element_id)

        if element.get("type") not in ELEMENT_TYPES:
            problems.append(f"{label}: unknown type {element.get('type')!r}")
        if element.get("alliance") not in ALLIANCES:
            problems.append(f"{label}: alliance must be 'red', 'blue' or absent")

        polygon = element.get("shape", {}).get("polygon", [])
        if len(polygon) < 3:
            problems.append(f"{label}: shape.polygon needs at least 3 points")
        for x, y in polygon:
            if not (-TOLERANCE_M <= x <= length + TOLERANCE_M and -TOLERANCE_M <= y <= width + TOLERANCE_M):
                problems.append(f"{label}: point ({x}, {y}) is outside the field")
                break

        if element.get("type") in {"obstacle", "wall", "bump", "passage", "climb"}:
            if not element.get("height", 0) > 0:
                problems.append(f"{label}: needs a positive 'height' in meters")
        if "profile" in element:
            problems += _check_profile(label, element, polygon)
        if element.get("hanging") and element.get("type") != "climb":
            problems.append(f"{label}: only a climb can be 'hanging'")
        tilt = element.get("tilt")
        if tilt is not None and (tilt.get("axis") not in ("x", "y") or not 0 < tilt.get("max_deg", 0) <= 45):
            problems.append(f"{label}: tilt needs axis 'x' or 'y' and 0 < max_deg <= 45")
        if element.get("type") == "passage":
            clearance = element.get("clearance", 0)
            if not 0 < clearance < element.get("height", 0):
                problems.append(f"{label}: passage needs 0 < clearance < height")
    return problems


def _check_profile(label: str, element: dict, polygon: list) -> list[str]:
    """A profile is a cross-section: points (distance along the axis, height) that are
    extruded across the element's rectangle in the other direction."""
    profile = element["profile"]
    axis = profile.get("along")
    if axis not in ("x", "y"):
        return [f"{label}: profile.along must be 'x' or 'y'"]
    points = profile.get("points", [])
    if len(points) < 3:
        return [f"{label}: profile needs at least 3 points"]
    i = 0 if axis == "x" else 1
    span = max(p[i] for p in polygon) - min(p[i] for p in polygon)
    problems = []
    if any(not (-TOLERANCE_M <= u <= span + TOLERANCE_M) for u, _ in points):
        problems.append(f"{label}: profile goes past the element's {span:.3f} m length along {axis}")
    if any(z < 0 for _, z in points):
        problems.append(f"{label}: profile goes below the floor")
    top = max(z for _, z in points)
    if abs(top - element.get("height", top)) > TOLERANCE_M:
        problems.append(f"{label}: profile peak {top:.3f} m doesn't match height {element.get('height')}")
    return problems
