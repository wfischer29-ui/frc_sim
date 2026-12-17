"""Plans and paths: the drawn routes, sampled into small steps with the robot's heading.

A plan (plans/<name>.json, format_version 3) holds paths and defense zones:

    paths[i].waypoints[j]  = {id, x, y, stop, heading_deg}   (heading_deg may be null)
    paths[i].waypoints[j].actions = [{id, kind, seconds, option, label, count, points, at_start}] (optional)
                             what the robot does there, in order; it always stops for them.
                             kind: "pickup" | "score" | "climb" | "wait". option: id of a scoring
                             option in the season's match_rules.json, or null with the user's own
                             points (per piece). count: pieces scored or picked up (a pick up without it
                             = unknown, so pieces aren't counted from there on). label: the option's name, for when the plan is opened
                             in another season. at_start: only used on a loop's first point, see below
    paths[i].segments[j]   = {type: "straight" | "curve", speed_mode, control: [x, y] | null}
                             segment j joins waypoint j to waypoint j+1; a curve is a
                             quadratic Bezier bent toward its control point
    paths[i].heading_points = [{id, segment, u, heading_deg}]   u = 0..1 of the segment length
    paths[i].cycle         = {repeat: N, loop_points: m} or absent   (1 <= N <= MAX_LAPS, 2 <= m <= W)
    zones[k]               = {id, type: "defense", polygon, speed_cap_fraction, delay_s}

Cycles: a path with "cycle" starts with a closed loop, driven N times, and may then continue.
With W waypoints, waypoints 0..m-1 are the loop: segments 0..m-1, segment m-1 runs back to
waypoint 0. Waypoints m..W-1 are the exit, driven once after the last lap: segment m runs from
waypoint 0 to waypoint m, and each later segment j from waypoint j-1 to waypoint j. So a cycle
path always has as many segments as waypoints (W), and m = W means there is no exit. This is the
only exception to "segment j joins waypoint j to waypoint j+1"; segment_ends() knows the rule
(in JS: segmentStart / segmentEnd in plan_editor.js). expand_cycle unrolls it into one ordinary
path. Whether the robot stops at waypoint 0 between laps, and before the exit, follows that
point's Stop / Reach; the path ends at rest at waypoint 0 (no exit) or at the last exit point.

Actions on a loop's first point happen every time the robot comes back to it, and also before lap 1
(scoring the preload) unless the action says at_start: false.

    mode                   = "free" (default) | "auto"   auto: time limit, points and auto rules
    auto_length_s          = seconds (optional), only used when the season has no match_rules.json

Format versions: 1 had no loop_points (the whole path was the loop); 2 had no actions and no mode.
upgrade_plan() turns older plans into version 3; validate_plan accepts them all (from 2 on, loops
need loop_points).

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
MAX_LAPS = 20
ACTION_KINDS = {"pickup", "score", "climb", "wait"}
MAX_ACTION_S = 160
PLAN_MODES = {"free", "auto"}
PLAN_FORMAT = 3  # format_version written by the editor (see the top of this file)


def upgrade_plan(plan: dict) -> dict:
    """An older plan as the current version (version 1: a loop's loop_points = all its waypoints).
    Returns a copy; a current plan is returned unchanged."""
    if plan.get("format_version") == 2:
        return {**plan, "format_version": PLAN_FORMAT}
    if plan.get("format_version") != 1:
        return plan
    paths = []
    for path in plan.get("paths", []):
        if isinstance(path.get("cycle"), dict) and "loop_points" not in path["cycle"]:
            path = {**path, "cycle": {**path["cycle"], "loop_points": len(path.get("waypoints", []))}}
        paths.append(path)
    return {**plan, "format_version": PLAN_FORMAT, "paths": paths}


def loop_points(path: dict) -> int:
    """How many waypoints form the loop of a cycle path (0 for an ordinary path)."""
    cycle = path.get("cycle")
    if not cycle:
        return 0
    return cycle.get("loop_points", len(path.get("waypoints", [])))


def segment_ends(path: dict, j: int) -> tuple[int, int]:
    """Waypoint indexes where segment j of a drawn path starts and ends (cycle rule above)."""
    m = loop_points(path)
    if not m:
        return j, j + 1
    if j < m - 1:
        return j, j + 1
    if j == m - 1:
        return j, 0
    return (0 if j == m else j - 1), j


def validate_plan(plan: dict) -> list[str]:
    problems = []
    version = plan.get("format_version")
    if version not in (1, 2, PLAN_FORMAT):
        problems.append(f"format_version must be 1, 2 or {PLAN_FORMAT}")
    if plan.get("mode", "free") not in PLAN_MODES:
        problems.append(f"mode must be one of {sorted(PLAN_MODES)}")
    if plan.get("auto_length_s") is not None and not _number(plan["auto_length_s"], 1, MAX_ACTION_S):
        problems.append(f"auto_length_s must be from 1 to {MAX_ACTION_S}")
    if not NAME_PATTERN.match(str(plan.get("name", ""))):
        problems.append("name must be 1-60 letters, numbers, spaces, - or _")
    for p, path in enumerate(plan.get("paths", [])):
        waypoints, segments = path.get("waypoints", []), path.get("segments", [])
        cycle = path.get("cycle")
        if cycle is not None:
            repeat = cycle.get("repeat") if isinstance(cycle, dict) else None
            if not isinstance(repeat, int) or not 1 <= repeat <= MAX_LAPS:
                problems.append(f"path {p}: cycle repeat must be a whole number from 1 to {MAX_LAPS}")
            if len(waypoints) < 2 or len(segments) != len(waypoints):
                problems.append(f"path {p}: a cycle needs 2+ waypoints and one segment back to the first")
            m = cycle.get("loop_points") if isinstance(cycle, dict) else None
            if m is None and version == 1:
                m = len(waypoints)
            if not isinstance(m, int) or isinstance(m, bool) or not 2 <= m <= len(waypoints):
                problems.append(f"path {p}: cycle loop_points must be a whole number from 2 to the number of points")
        elif waypoints and len(segments) != len(waypoints) - 1:
            problems.append(f"path {p}: needs exactly one segment between each pair of waypoints")
        for w in waypoints:
            if not all(isinstance(w.get(k), (int, float)) for k in ("x", "y")):
                problems.append(f"path {p}: waypoint {w.get('id')} needs numeric x and y")
            problems += [f"path {p}: waypoint {w.get('id')}: {text}" for a in w.get("actions") or [] for text in action_problems(a)]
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


def _number(value, low, high) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and low <= value <= high


def action_problems(action: dict) -> list[str]:
    problems = []
    if action.get("kind") not in ACTION_KINDS:
        problems.append(f"action kind must be one of {sorted(ACTION_KINDS)}")
    if not _number(action.get("seconds"), 0, MAX_ACTION_S):
        problems.append(f"action seconds must be from 0 to {MAX_ACTION_S}")
    if "count" in action and (not isinstance(action["count"], int) or not _number(action["count"], 1, 999)):
        problems.append("action count must be a whole number from 1 to 999")
    if action.get("label") is not None and not (isinstance(action["label"], str) and len(action["label"]) <= 80):
        problems.append("action label must be text of at most 80 characters")
    if action.get("points") is not None and not _number(action["points"], 0, 999):
        problems.append("action points must be from 0 to 999")
    return problems


def stop_for_actions(path: dict) -> dict:
    """The path with Stop on every point that has actions (the robot stands still to do them)."""
    if not any(w.get("actions") for w in path.get("waypoints", [])):
        return path
    return {**path, "waypoints": [{**w, "stop": True} if w.get("actions") else w for w in path["waypoints"]]}


def expand_cycle(path: dict) -> dict:
    """A cycle path unrolled into one ordinary path: its loop N times, then the exit (if any).

    Lap k's loop segment j becomes segment k*m + j (m = loop points = segments per lap); exit
    segment j becomes N*m + (j - m). Heading points move with their segment. The result also
    has "segment_lap": for each unrolled segment its lap (0..N-1), or N for the exit.
    A path without "cycle" is returned unchanged.
    """
    cycle = path.get("cycle")
    if not cycle:
        return path
    waypoints, segments = path["waypoints"], path["segments"]
    m, repeat = loop_points(path), cycle["repeat"]
    first = {**waypoints[0], "stop": bool(waypoints[0].get("stop"))}
    heading_points = path.get("heading_points", [])
    # Before lap 1, only the actions that also happen at the very start.
    out_w = [{**first, "actions": [a for a in first.get("actions") or [] if a.get("at_start", True)]}]
    out_s, out_h, laps = [], [], []
    for lap in range(repeat):
        out_w += [dict(w) for w in waypoints[1:m]] + [dict(first)]
        out_s += [dict(seg) for seg in segments[:m]]
        out_h += [{**h, "segment": h["segment"] + lap * m} for h in heading_points if h["segment"] < m]
        laps += [lap] * m
    out_w += [dict(w) for w in waypoints[m:]]
    out_s += [dict(seg) for seg in segments[m:]]
    out_h += [{**h, "segment": repeat * m + h["segment"] - m} for h in heading_points if h["segment"] >= m]
    laps += [repeat] * (len(segments) - m)
    return {**{k: v for k, v in path.items() if k != "cycle"}, "waypoints": out_w, "segments": out_s,
            "heading_points": out_h, "segment_lap": laps}


def segment_points(start: dict, end: dict, segment: dict, steps: int = CURVE_STEPS) -> list[tuple]:
    """Dense points (x, y, curvature) along one segment (not evenly spaced for curves).

    Curves are quadratic Beziers B(t) = (1-t)^2 P0 + 2(1-t)t C + t^2 P1; their curvature is
    exact: |B' x B''| / |B'|^3, with B' = 2(1-t)(C-P0) + 2t(P1-C) and B'' = 2(P0 - 2C + P1).
    """
    x0, y0, x1, y1 = start["x"], start["y"], end["x"], end["y"]
    if segment["type"] == "straight":
        return [(x0, y0, 0.0), (x1, y1, 0.0)]
    cx, cy = segment["control"]
    ddx, ddy = 2 * (x0 - 2 * cx + x1), 2 * (y0 - 2 * cy + y1)
    pts = []
    for i in range(steps + 1):
        t = i / steps
        a, b, c = (1 - t) ** 2, 2 * (1 - t) * t, t * t
        dx = 2 * (1 - t) * (cx - x0) + 2 * t * (x1 - cx)
        dy = 2 * (1 - t) * (cy - y0) + 2 * t * (y1 - cy)
        speed = math.hypot(dx, dy)
        k = abs(dx * ddy - dy * ddx) / speed ** 3 if speed > 1e-9 else 0.0
        pts.append((a * x0 + b * cx + c * x1, a * y0 + b * cy + c * y1, k))
    return pts


def _length(points: list[tuple]) -> float:
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(points, points[1:]))


def _trim_start(points: list[tuple], cut: float) -> list[tuple]:
    """Remove the first `cut` meters of a polyline."""
    for i, (a, b) in enumerate(zip(points, points[1:])):
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        if cut <= d:
            f = cut / d if d else 0.0
            return [(a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1]), a[2] + f * (b[2] - a[2]))] + points[i + 1:]
        cut -= d
    return points[-1:]


def _trim_end(points: list[tuple], cut: float) -> list[tuple]:
    return list(reversed(_trim_start(list(reversed(points)), cut)))


def _direction(a: tuple, b: tuple) -> tuple:
    d = math.hypot(b[0] - a[0], b[1] - a[1])
    return ((b[0] - a[0]) / d, (b[1] - a[1]) / d) if d > 1e-12 else (0.0, 0.0)


def round_corners(polylines: list[list], waypoints: list[dict], corner_cut: float) -> None:
    """At each Reach point where the direction changes, replace the sharp corner with an arc.

    A robot rolling through a corner can't change direction instantly; path-following code
    starts turning `corner_cut` meters before the corner. The arc touches both lines that far
    from the corner, so its radius is R = cut / tan(turn / 2) (a 90 degree corner with a 0.15 m
    cut has R = 0.15 m). Reversals (almost 180 degrees) are left sharp: the robot must stop.
    Half of the arc goes to each of the two segments.
    """
    for j in range(1, len(waypoints) - 1):
        if waypoints[j].get("stop"):
            continue
        before, after = polylines[j - 1], polylines[j]
        if len(before) < 2 or len(after) < 2:
            continue
        d1 = _direction(before[-2], before[-1])
        d2 = _direction(after[0], after[1])
        turn = math.atan2(d1[0] * d2[1] - d1[1] * d2[0], d1[0] * d2[0] + d1[1] * d2[1])
        if abs(turn) < math.radians(2) or abs(turn) > math.radians(179):
            continue
        cut = min(corner_cut, 0.45 * _length(before), 0.45 * _length(after))
        if cut <= 1e-6:
            continue
        radius = cut / math.tan(abs(turn) / 2)
        cx, cy = before[-1][0], before[-1][1]
        p1 = (cx - d1[0] * cut, cy - d1[1] * cut)
        side = 1 if turn > 0 else -1  # left turn: center on the left of the travel direction
        center = (p1[0] - side * d1[1] * radius, p1[1] + side * d1[0] * radius)
        a0 = math.atan2(p1[1] - center[1], p1[0] - center[0])
        steps = max(8, math.ceil(radius * abs(turn) / 0.005))
        arc = [(center[0] + radius * math.cos(a0 + turn * i / steps),
                center[1] + radius * math.sin(a0 + turn * i / steps), 1 / radius) for i in range(steps + 1)]
        half = steps // 2
        # Keep the line's own end point where the arc starts (same place as the arc's first point,
        # but with the line's curvature). Without it, a straight between two rounded corners runs
        # from one arc point to the next and _resample gives the whole straight the arc's curvature.
        polylines[j - 1] = _trim_end(before, cut) + arc[: half + 1]
        polylines[j] = arc[half:] + _trim_start(after, cut)


def _resample(points: list[tuple], spacing: float) -> tuple[list[tuple], float]:
    """Evenly spaced points (x, y, curvature) along a polyline; returns (points, length)."""
    cumulative = [0.0]
    for (xa, ya, _), (xb, yb, _) in zip(points, points[1:]):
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
        (xa, ya, ka), (xb, yb, kb) = points[j], points[j + 1]
        # Curvature between two points: the smaller one. A piece from a straight point to the
        # first arc point is still straight; inside an arc (or a dense curve) both are equal.
        out.append((xa + f * (xb - xa), ya + f * (yb - ya), min(ka, kb) if 0 < f < 1 else (ka if f == 0 else kb)))
    return out, length


def wrap_deg(angle: float) -> float:
    """Angle in (-180, 180]."""
    a = math.fmod(angle + 180.0, 360.0)
    if a <= 0:
        a += 360.0
    return a - 180.0


def sample_path(path: dict, spacing: float = SAMPLE_SPACING_M, corner_cut: float = 0.0) -> dict:
    """Sample a path every `spacing` meters with heading and curvature ("k", 1/m).

    With corner_cut > 0, sharp corners at Reach points are rounded first (round_corners); the
    robot really drives the rounded path, so collisions and playback use it too. A waypoint's
    distance along the path ("waypoint_s") is then the middle of its arc.
    """
    waypoints, segments = path.get("waypoints", []), path.get("segments", [])
    if not waypoints:
        return {"length_m": 0.0, "samples": [], "segment_start_s": [], "waypoint_s": [], "heading_keys": []}

    polylines = [segment_points(waypoints[i], waypoints[i + 1], seg) for i, seg in enumerate(segments)]
    if corner_cut > 0:
        round_corners(polylines, waypoints, corner_cut)
    samples, segment_start, s0 = [], [], 0.0
    for i, line in enumerate(polylines):
        pts, length = _resample(line, spacing)
        segment_start.append(s0)
        for k, (x, y, curv) in enumerate(pts):
            if samples and k == 0:
                samples[-1]["k"] = max(samples[-1]["k"], curv)
                continue  # shared with the previous segment's last point
            s = s0 + (length * k / (len(pts) - 1) if len(pts) > 1 else 0.0)
            samples.append({"x": x, "y": y, "s": s, "segment": i, "k": curv})
        s0 += length
    if not samples:
        samples.append({"x": waypoints[0]["x"], "y": waypoints[0]["y"], "s": 0.0, "segment": 0, "k": 0.0})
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
    return {"length_m": s0, "samples": samples, "segment_start_s": segment_start, "waypoint_s": waypoint_s,
            "heading_keys": keys}


def _heading_at(keys: list[tuple], s: float) -> float:
    if s <= keys[0][0]:
        return wrap_deg(keys[0][1])
    for (sa, ha), (sb, hb) in zip(keys, keys[1:]):
        if s <= sb:
            f = 0.0 if sb == sa else (s - sa) / (sb - sa)
            return wrap_deg(ha + f * wrap_deg(hb - ha))
    return wrap_deg(keys[-1][1])
