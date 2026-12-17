"""What an auto achieves: where time runs out, which actions finish, points, laps and rule checks.

Works on a simulated path (sim/profile.py) and a season's match_rules.json (sim/match_rules.py).
Everything here only reads the finished timeline, so match mode can reuse the pieces.

How it counts (on the safe side):
- An action counts only if it finishes before the buzzer. The manuals also count pieces that score up
  to 3 s later; that is left out.
- A climb checked at the end of auto counts only if the robot doesn't drive again afterwards, and
  points marked per "robot" count once.
- The robot outline is the frame plus bumpers. Arms that reach further out are not modeled.
- When time runs out the robot is taken to stop right there (really it coasts a little).

- The robot can't score more pieces than it has: a full preload, plus what it picks up, minus what it
  scored before. A pick up without a count stops this check (older plans).
- A climb counts only where the robot can reach what it climbs ("at" in match_rules.json).

Not checked: whether the robot is close enough to pick up or score, and contact with opponents.
The alliance is the half of the field the path starts on.
"""

import bisect
import math

from sim.geometry import IN, footprint, robot_size
from sim.match_rules import climb_elements, for_alliance, to_alliance
from sim.path import MAX_LAPS

EPS = 1e-6
EDGE_M = 0.001  # 1 mm: a robot drawn exactly against a wall or a line counts as inside


# ---------- Geometry: the robot's outline against any simple polygon (zones can be L-shaped) ----------

def _on_edge(p, a, b, tol=EDGE_M) -> bool:
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / max(dx * dx + dy * dy, 1e-12)))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy) <= tol


def _edges(polygon):
    return zip(polygon, polygon[1:] + polygon[:1])


def _strictly_inside(p, polygon) -> bool:
    if any(_on_edge(p, a, b) for a, b in _edges(polygon)):
        return False
    result = False
    for (xa, ya), (xb, yb) in _edges(polygon):
        if (ya > p[1]) != (yb > p[1]) and p[0] < xa + (xb - xa) * (p[1] - ya) / (yb - ya):
            result = not result
    return result


def _cross(a, b, c, d) -> bool:
    """Do segments a-b and c-d properly cross (not just touch)?"""
    def side(p, q, r):
        value = (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
        return 0.0 if abs(value) < 1e-9 else value
    return side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0


def contained(box: list, polygon: list) -> bool:
    """Is the whole robot outline inside the polygon (its edge included)?"""
    corners_in = all(_strictly_inside(p, polygon) or any(_on_edge(p, a, b) for a, b in _edges(polygon)) for p in box)
    return corners_in and not any(_strictly_inside(p, box) for p in polygon)


def touches(box: list, polygon: list) -> bool:
    """Does the robot outline cover any part of the polygon?"""
    center = (sum(p[0] for p in box) / len(box), sum(p[1] for p in box) / len(box))
    return (_strictly_inside(center, polygon) or any(_strictly_inside(p, polygon) for p in box)
            or any(_strictly_inside(p, box) for p in polygon)
            or any(_cross(a, b, c, d) for a, b in _edges(box) for c, d in _edges(polygon)))


def gap(box: list, polygon: list) -> float:
    """Shortest distance between two polygons (0 when they overlap)."""
    if touches(box, polygon):
        return 0.0

    def to_edges(points, other):
        return min(math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)
                   for p in points for a, b in _edges(other) for dx, dy in [(b[0] - a[0], b[1] - a[1])]
                   for t in [max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / max(dx * dx + dy * dy, 1e-12)))])
    return min(to_edges(box, polygon), to_edges(polygon, box))


def climb_gap(state: dict, at: dict, robot: dict, field: dict, alliance: str) -> float | None:
    """How far (m) the robot is from being able to climb there; None = it can."""
    shapes = [[tuple(p) for p in e["shape"]["polygon"]] for e in climb_elements(at, field, alliance)]
    if not shapes:
        return None  # the field file doesn't have it: can't tell
    if at["mode"] == "over":
        if any(_strictly_inside((state["x"], state["y"]), s) for s in shapes):
            return None
        far = min(gap([(state["x"], state["y"])] * 2, s) for s in shapes)
        return far if far > EDGE_M else None
    frame = footprint(state["x"], state["y"], state["heading_deg"], robot["frame_length_in"] * IN, robot["frame_width_in"] * IN)
    far = min(gap(frame, s) for s in shapes)
    return far if far > at["reach_m"] + EDGE_M else None


# ---------- The timeline up to the buzzer ----------

def state_at(samples: list, t: float) -> dict:
    """Where the robot is at time t (between two samples: in proportion)."""
    if t >= samples[-1]["t"]:
        return dict(samples[-1])
    j = max(1, bisect.bisect_right([s["t"] for s in samples], t))
    a, b = samples[j - 1], samples[j]
    f = (t - a["t"]) / (b["t"] - a["t"]) if b["t"] > a["t"] else 0.0
    turn = (b["heading_deg"] - a["heading_deg"] + 540) % 360 - 180
    mixed = {k: a[k] + (b[k] - a[k]) * f for k in ("s", "x", "y", "v")}
    return {**a, **mixed, "t": t, "heading_deg": a["heading_deg"] + turn * f}


def action_list(motion: dict, samples: list, length_s: float | None, rules: dict | None, loop: dict | None,
                robot: dict, field: dict) -> list[dict]:
    """Every action on the path in order, with when it happens, its points and whether it counts."""
    options = {(kind, o["id"]): o for kind, found in ((rules or {}).get("actions") or {}).items() for o in found}
    end = math.inf if length_s is None else length_s
    out = []
    for p in motion["pauses"]:
        if p["kind"] != "action":
            continue
        a = p["action"]
        option = options.get((a["kind"], a.get("option")))
        status = "done" if p["t_end"] <= end + EPS else "cut off" if p["t_start"] < end - EPS else "not reached"
        worth = each = 0
        if a["kind"] in ("score", "climb"):
            each = option["points"] if option else a.get("points") or 0
            worth = each * (a.get("count", 1) if a["kind"] == "score" else 1)
        at = option.get("at") if option and a["kind"] == "climb" else None
        far = climb_gap(state_at(samples, p["t_start"]), at, robot, field, alliance_of(samples, field)) if at else None
        if far is not None:
            worth = 0
        out.append({"id": a.get("id"), "kind": a["kind"], "option": a.get("option"), "label": option["label"] if option else a.get("label"),
                    "count": a.get("count", 1), "t_start": p["t_start"], "t_end": p["t_end"], "x": p["x"], "y": p["y"],
                    "lap": _lap(p["waypoint"], loop), "status": status, "worth": worth,
                    "points": worth if status == "done" else 0, "each": each, "known_count": "count" in a, "gap_m": far,
                    "why_not": f"too far from the {at['name']}" if far is not None else None,
                    "unknown_option": bool(a.get("option")) and option is None})
    count_pieces(out, (rules or {}).get("preload_max"))
    # Climbs: one per robot, and the robot must still be up when the season checks it.
    judged_at_end = ((rules or {}).get("climb_judged") or {}).get("when") == "end"
    stop = min(end, samples[-1]["t"])
    counted = False
    for item in reversed([i for i in out if i["kind"] == "climb" and i["points"]]):
        drives_on = any(s["v"] > EPS and item["t_end"] + EPS < s["t"] <= stop + EPS for s in samples)
        if counted or (judged_at_end and drives_on):
            item["points"] = 0
            item["why_not"] = "only one climb counts" if counted else "the robot drives off before the climb is checked"
        else:
            counted = True
    return out


def count_pieces(actions: list, preload: dict | None) -> None:
    """Follow the pieces the robot has; a score only earns points for the ones it has (short = missing)."""
    has = preload["value"] if preload else None
    for a in actions:
        if has is None or a["status"] == "not reached":
            return
        if a["kind"] == "pickup":
            has = has + a["count"] if a["known_count"] else None
        elif a["kind"] == "score":
            if a["count"] > has:
                a.update(short=a["count"] - has, had=has, why_not=f"the robot has only {has}" if has else "the robot has none left")
                if a["status"] == "done":
                    a["points"] = a["each"] * has
            has = max(0, has - a["count"])


def _lap(waypoint: int, loop: dict | None):
    """Lap an action belongs to: 0 = before lap 1, 1.. = lap, None = no loop or after it."""
    if not loop:
        return None
    m, repeat = loop["loop_points"], loop["repeat"]
    return None if waypoint > repeat * m else (waypoint + m - 1) // m


# ---------- Rules ----------

def rule_checks(samples: list, actions: list, size: dict, rules: dict, field: dict, length_s: float) -> tuple[list, dict | None]:
    """(checks, leave). Checks: [{id, level: "ok" | "note" | "foul" | "warn", text, rule, page, penalty?, t?}]."""
    alliance = alliance_of(samples, field)
    sides = for_alliance(rules, field, alliance)
    checks = []

    def box(s):
        return footprint(s["x"], s["y"], s["heading_deg"], size["length"], size["width"])

    def add(id_, level, text, source, **extra):
        checks.append({"id": id_, "level": level, "text": text, "rule": source.get("rule"), "page": source.get("page"), **extra})

    end = min(length_s, samples[-1]["t"])
    driven = [s for s in samples if s["t"] <= end + EPS] + [state_at(samples, end)]
    boxes = [box(s) for s in driven]

    # Start.
    start = rules["start"]
    zone = sides["start_polygon"]
    in_place = contained(boxes[0], zone) if start["mode"] == "inside" else touches(boxes[0], zone)
    blocked = any(touches(boxes[0], [tuple(p) for p in e["shape"]["polygon"]])
                  for e in field["elements"] if e["type"] == start.get("not_touching"))
    at = {"x": samples[0]["x"], "y": samples[0]["y"], "note": start["text"]}
    if in_place and not blocked:
        add("start", "ok", f"Legal start ({start['area']})", start)
    if not in_place:
        # On a line: how far to move (+ = toward larger x, the red wall).
        xs, line_xs = [x for x, _ in boxes[0]], [x for x, _ in zone]
        move = min(line_xs) - max(xs) if max(xs) < min(line_xs) else max(line_xs) - min(xs)
        problem = f"the robot isn't on your {start['area']}" if start["mode"] == "overlap" else f"part of the robot is outside your {start['area']}"
        add("start", "foul", f"Illegal start: {problem}", start, **at, move_x_m=move if start["mode"] == "overlap" else None)
    if blocked:
        add("start_touch", "foul", f"Illegal start: the robot touches the {start['not_touching_name']}", start, **at)

    # Crossing the middle: d turns "across" into "larger" for both alliances.
    crossing, line, d = rules["crossing"], sides["crossing_x"] * sides["crossing_dir"], sides["crossing_dir"]
    reach = max if crossing["mode"] == "any" else min
    first = next((s for s, b in zip(driven, boxes) if reach(d * x for x, _ in b) > line + EPS), None)
    if first:
        does, fix = ("reaches", "Keep the whole robot") if crossing["mode"] == "any" else ("fully crosses", "Keep part of the BUMPERS")
        text = f"The robot {does} the {crossing['line']}"
        text += f". {fix} on your side" if crossing["verdict"] == "foul" else f": {crossing['text']}"
        add("crossing", crossing["verdict"], text, crossing, t=first["t"], x=first["x"], y=first["y"], penalty=crossing.get("penalty"),
            note=" ".join(x for x in (crossing["text"][0].upper() + crossing["text"][1:] + ".", crossing.get("note")) if x))

    # Places a score must be made from.
    for option in rules["actions"].get("score", []):
        place = option.get("from")
        if not place:
            continue
        area = to_alliance(place["blue_polygon"], rules, field, alliance)
        fits = contained if place["mode"] == "inside" else touches
        wrong = [a for a in actions if a["kind"] == "score" and a["option"] == option["id"] and a["status"] != "not reached"
                 and not fits(box(state_at(samples, a["t_start"])), area)]
        if wrong:
            add("score_from", "foul", f"Scores {option['label']} from outside your {place['area']}. Move that point until the BUMPERS are "
                f"{'inside it' if place['mode'] == 'inside' else 'at least partly inside it'}", place, note=place["text"], t=wrong[0]["t_start"], x=wrong[0]["x"],
                y=wrong[0]["y"], times=len(wrong), penalty=place.get("penalty"))

    # Climbs where the robot can't reach what it climbs.
    for option in rules["actions"].get("climb", []):
        wrong = [a for a in actions if a["option"] == option["id"] and a["kind"] == "climb" and a["gap_m"] is not None and a["status"] != "not reached"]
        if wrong:
            at, a = option["at"], wrong[0]
            text = (f"Too far from your {at['name']} to climb" if at["mode"] == "reach" else f"The robot climbs, but it isn't on your {at['name']}")
            add("climb_at", "warn", text, at, note=at["text"], t=a["t_start"], x=a["x"], y=a["y"], gap_m=a["gap_m"], reach_m=at.get("reach_m"))

    # More pieces scored than the robot has (count_pieces).
    short = next((a for a in actions if a.get("short")), None)
    if short:
        most = rules["preload_max"]
        has = f"has only {short['had']}" if short["had"] else "has none left"
        add("pieces", "warn", f"Scores {short['count']}, but the robot {has}. It starts with at most {most['value']}: pick up more first, "
            "or score fewer", most, t=short["t_start"], x=short["x"], y=short["y"])

    for label in sorted({a["label"] or a["option"] for a in actions if a["unknown_option"]}):
        add("option", "warn", f"\"{label}\" isn't a way to score in {rules['season']}: pick another", {})

    leave = None
    if rules.get("leave"):
        rule = rules["leave"]
        away = [not touches(b, zone) for b in boxes]
        done = not away[0] and (away[-1] if rule["judged"] == "end" else any(away))
        leave = {"label": rule["label"], "done": done, "points": rule["points"] if done else 0, "worth": rule["points"],
                 "text": rule["text"], "rule": rule.get("rule"), "page": rule["page"]}
    return checks, leave


def alliance_of(samples: list, field: dict) -> str:
    return "blue" if samples[0]["x"] < field["size"]["length"] / 2 else "red"


# ---------- All of it ----------

def auto_result(samples: list, motion: dict, robot: dict, field: dict, rules: dict | None,
                length_s: float | None = None, loop: dict | None = None) -> dict:
    """The auto box. rules: the season's match rules or None; length_s: typed by the user, used
    without rules; loop: {"repeat", "loop_points"} for a path that starts with a loop."""
    length = rules["auto"]["length_s"] if rules else length_s
    time_s = motion["time_s"]
    actions = action_list(motion, samples, length, rules, loop, robot, field)
    checks, leave = [], None
    if rules and len(samples) > 1:
        checks, leave = rule_checks(samples, actions, robot_size(robot), rules, field, length)
    late = length is not None and time_s > length + EPS
    stop = None
    if late:
        s = state_at(samples, length)
        stop = {k: s[k] for k in ("t", "s", "x", "y", "heading_deg", "v")}
    return {
        "length_s": length, "has_rules": rules is not None, "time_s": time_s,
        "fits": None if length is None else not late,
        "left_s": None if length is None else length - time_s,  # negative = too long
        "stop": stop,
        "action_s": motion["action_time_s"], "defense_s": motion["zone_delay_s"],
        "drive_s": time_s - motion["action_time_s"] - motion["zone_delay_s"],  # turning in place included
        "actions": actions, "missed": sum(a["status"] != "done" for a in actions),
        "points": sum(a["points"] for a in actions) + (leave["points"] if leave else 0),
        "leave": leave, "checks": checks, "reminders": (rules or {}).get("reminders", []),
        "alliance": alliance_of(samples, field),
    }


def laps_that_fit(time_for, repeat: int, length_s: float, lap_s: float) -> dict:
    """Most laps whose whole drive (and exit) fits. time_for(n) = simulated time with n laps.

    lap_s only gives the first guess; the answer is simulated, and so is one lap more.
    """
    times = {}

    def fits(n):
        if n not in times:
            times[n] = time_for(n)
        return times[n] <= length_s + EPS

    n = repeat + math.floor((length_s - time_for(repeat)) / max(lap_s, 0.1))
    n = max(1, min(MAX_LAPS, n))
    while n > 1 and not fits(n):
        n -= 1
    while n < MAX_LAPS and fits(n) and fits(n + 1):
        n += 1
    return {"laps": n, "left_s": length_s - times[n]} if fits(n) else {"laps": 0, "left_s": None}
