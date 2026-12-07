"""Plans and paths: the drawn routes, sampled into small steps with the robot's heading.

A plan (plans/<name>.json, format_version 1) holds paths and defense zones:

    paths[i].waypoints[j]  = {id, x, y, stop, heading_deg}   (heading_deg may be null)
    paths[i].segments[j]   = {type: "straight" | "curve", speed_mode, control: [x, y] | null}
                             segment j joins waypoint j to waypoint j+1; a curve is a
                             quadratic Bezier bent toward its control point
    paths[i].heading_points = [{id, segment, u, heading_deg}]   u = 0..1 of the segment length
    zones[k]               = {id, type: "defense", polygon, speed_cap_fraction, delay_s}

Stop / Reach: stop=True means the robot slows to a stop at that waypoint; stop=False (Reach)
means it rolls through. The first waypoint starts at rest and the last one always ends at rest.
Heading: the robot faces heading_deg (0 = toward the red wall, 90 = away from the scoring
table, counter-clockwise). Between heading keys it turns the short way, evenly with distance.
"""

import math
import re

SAMPLE_SPACING_M = 0.02
CURVE_STEPS = 200
NAME_PATTERN = re.compile(r"^[A-Za-z0-9 _-]{1,60}$")
SPEED_MODES = {"slow", "normal", "max"}


def validate_plan(plan: dict) -> list[str]:
    problems = []
    if plan.get("format_version") != 1:
        problems.append("format_version must be 1")
    if not NAME_PATTERN.match(str(plan.get("name", ""))):
        problems.append("name must be 1-60 letters, numbers, spaces, - or _")
    for p, path in enumerate(plan.get("paths", [])):
        waypoints, segments = path.get("waypoints", []), path.get("segments", [])
        if waypoints and len(segments) != len(waypoints) - 1:
            problems.append(f"path {p}: needs exactly one segment between each pair of waypoints")
        for w in waypoints:
            if not all(isinstance(w.get(k), (int, float)) for k in ("x", "y")):
                problems.append(f"path {p}: waypoint {w.get('id')} needs numeric x and y")
        for s, seg in enumerate(segments):
            if seg.get("type") not in ("straight", "curve"):
                problems.append(f"path {p} segment {s}: type must be straight or curve")
            if seg.get("speed_mode") not in SPEED_MODES:
                problems.append(f"path {p} segment {s}: unknown speed mode {seg.get('speed_mode')!r}")
            if seg.get("type") == "curve" and not (isinstance(seg.get("control"), list) and len(seg["control"]) == 2):
                problems.append(f"path {p} segment {s}: a curve needs a control point")
        for h in path.get("heading_points", []):
            if not 0 <= h.get("segment", -1) < len(segments) or not 0 <= h.get("u", -1) <= 1:
                problems.append(f"path {p}: heading point {h.get('id')} is not on the path")
    for z in plan.get("zones", []):
        if len(z.get("polygon", [])) < 3:
            problems.append(f"zone {z.get('id')}: needs a polygon")
        if not 0 < z.get("speed_cap_fraction", 1) <= 1:
            problems.append(f"zone {z.get('id')}: speed cap must be between 0 and 1")
    return problems


def segment_points(start: dict, end: dict, segment: dict, steps: int = CURVE_STEPS) -> list[tuple]:
    """Dense points along one segment (not evenly spaced for curves)."""
    x0, y0, x1, y1 = start["x"], start["y"], end["x"], end["y"]
    if segment["type"] == "straight":
        return [(x0, y0), (x1, y1)]
    cx, cy = segment["control"]
    pts = []
    for i in range(steps + 1):
        t = i / steps
        a, b, c = (1 - t) ** 2, 2 * (1 - t) * t, t * t
        pts.append((a * x0 + b * cx + c * x1, a * y0 + b * cy + c * y1))
    return pts


def _resample(points: list[tuple], spacing: float) -> tuple[list[tuple], float]:
    """Evenly spaced points along a polyline; returns (points, length)."""
    cumulative = [0.0]
    for (xa, ya), (xb, yb) in zip(points, points[1:]):
        cumulative.append(cumulative[-1] + math.hypot(xb - xa, yb - ya))
    length = cumulative[-1]
    if length == 0:
        return [points[0]], 0.0
    count = max(1, math.ceil(length / spacing))
    out, j = [], 0
    for i in range(count + 1):
        target = length * i / count
        while j < len(cumulative) - 2 and cumulative[j + 1] < target:
            j += 1
        span = cumulative[j + 1] - cumulative[j]
        f = 0.0 if span == 0 else (target - cumulative[j]) / span
        (xa, ya), (xb, yb) = points[j], points[j + 1]
        out.append((xa + f * (xb - xa), ya + f * (yb - ya)))
    return out, length


def wrap_deg(angle: float) -> float:
    """Angle in (-180, 180]."""
    a = math.fmod(angle + 180.0, 360.0)
    if a <= 0:
        a += 360.0
    return a - 180.0


def sample_path(path: dict, spacing: float = SAMPLE_SPACING_M) -> dict:
    """Sample a path every `spacing` meters with heading. Returns samples and segment starts."""
    waypoints, segments = path.get("waypoints", []), path.get("segments", [])
    if not waypoints:
        return {"length_m": 0.0, "samples": [], "segment_start_s": [], "waypoint_s": []}

    samples, segment_start, s0 = [], [], 0.0
    for i, seg in enumerate(segments):
        pts, length = _resample(segment_points(waypoints[i], waypoints[i + 1], seg), spacing)
        segment_start.append(s0)
        for k, (x, y) in enumerate(pts):
            if samples and k == 0:
                continue  # shared with the previous segment's last point
            s = s0 + (length * k / (len(pts) - 1) if len(pts) > 1 else 0.0)
            samples.append({"x": x, "y": y, "s": s, "segment": i})
        s0 += length
    if not samples:
        samples.append({"x": waypoints[0]["x"], "y": waypoints[0]["y"], "s": 0.0, "segment": 0})
    waypoint_s = segment_start + [s0]

    # Heading keys along the path (distance s, heading), sorted by s.
    keys = [(waypoint_s[j], w["heading_deg"]) for j, w in enumerate(waypoints[: len(waypoint_s)])
            if w.get("heading_deg") is not None]
    seg_lengths = [b - a for a, b in zip(waypoint_s, waypoint_s[1:])]
    for h in path.get("heading_points", []):
        if 0 <= h["segment"] < len(seg_lengths):
            keys.append((waypoint_s[h["segment"]] + h["u"] * seg_lengths[h["segment"]], h["heading_deg"]))
    keys.sort(key=lambda k: k[0])
    if not keys:
        keys = [(0.0, 0.0)]

    for sample in samples:
        sample["heading_deg"] = _heading_at(keys, sample["s"])
    return {"length_m": s0, "samples": samples, "segment_start_s": segment_start, "waypoint_s": waypoint_s}


def _heading_at(keys: list[tuple], s: float) -> float:
    if s <= keys[0][0]:
        return wrap_deg(keys[0][1])
    for (sa, ha), (sb, hb) in zip(keys, keys[1:]):
        if s <= sb:
            f = 0.0 if sb == sa else (s - sa) / (sb - sa)
            return wrap_deg(ha + f * wrap_deg(hb - ha))
    return wrap_deg(keys[-1][1])
