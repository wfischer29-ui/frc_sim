"""Match rules per season (seasons/<year>/match_rules.json): what auto mode needs to know.

Auto length, where robots must start, the line they may not cross in auto, points for leaving,
and what scores how many points in auto. Every value names its rule or manual page. Positions are
written once, for the blue alliance; "symmetry" says how the red half of the field follows:

    mirror_x    red is blue flipped end to end: (x, y) -> (length - x, y)
    rotate_180  red is blue turned half way round: (x, y) -> (length - x, width - y)

    start.mode        "inside" = bumpers fully in the area, "overlap" = bumpers touch the line
    start.not_touching  a field element type the robot may not touch at the start (optional)
    crossing.blue_x   the edge of the tape that decides: for "any" the near edge, for "fully" the far one
    crossing.mode     "any" = not even partly over the line, "fully" = only completely across counts
    crossing.verdict  "foul" = crossing breaks the rule, "note" = only contact over there does
    leave.judged      "any_time" during auto, or at the "end" of auto; leave is null without such points
    actions.score / actions.climb  = [{id, label, points, per: "piece" | "robot", page}]
                      "from" (optional) = where the robot must be to score it: {area, mode, blue_polygon, ...}
                      "at" (optional, climbs) = what the robot must be at: {name, elements: field element names
                      (or how they begin), mode: "reach" = frame within reach_m of one of them,
                      "over" = the robot's center above one of them, text, rule, page}
    climb_judged      when a climb is checked (optional)
    reminders         rules the simulator can't check, shown as text: [{text, rule, page}]

A season without this file still works: the user types the auto length and the points.
"""

import json
from pathlib import Path

SEASONS_DIR = Path(__file__).resolve().parent.parent / "seasons"
CHOICES = {("start", "mode"): ("inside", "overlap"), ("crossing", "mode"): ("any", "fully"),
           ("crossing", "verdict"): ("foul", "note"), ("leave", "judged"): ("any_time", "end")}


def load_match_rules(season: str | int) -> dict | None:
    path = SEASONS_DIR / str(season) / "match_rules.json"
    return json.loads(path.read_text()) if path.is_file() else None


def validate_match_rules(rules: dict, field: dict) -> list[str]:
    """Human-readable problems; an empty list means the file is OK."""
    problems = []
    if rules.get("format_version") != 1:
        problems.append("format_version must be 1")
    if rules.get("season") != field["season"]:
        problems.append("season doesn't match the field")
    if rules.get("symmetry") not in ("mirror_x", "rotate_180"):
        problems.append("symmetry must be mirror_x or rotate_180")
    if not rules.get("auto", {}).get("length_s", 0) > 0:
        problems.append("auto.length_s must be a number of seconds")
    for (part, key), allowed in CHOICES.items():
        if rules.get(part) and rules[part].get(key) not in allowed:
            problems.append(f"{part}.{key} must be one of {allowed}")
    for part in ("auto", "start", "crossing", "leave", "preload_max"):
        if rules.get(part) and not rules[part].get("page"):
            problems.append(f"{part}: needs the manual page it comes from")
    length, width = field["size"]["length"], field["size"]["width"]
    polygon = rules.get("start", {}).get("blue_polygon", [])
    if len(polygon) < 3 or any(not (0 <= x <= length / 2 and 0 <= y <= width + 0.01) for x, y in polygon):
        problems.append("start.blue_polygon needs 3+ points on the blue half of the field")
    for r in rules.get("reminders", []):
        if not (r.get("text") and r.get("rule") and r.get("page")):
            problems.append("reminders need text, rule and page")
    for kind, options in rules.get("actions", {}).items():
        if len({o.get("id") for o in options}) != len(options):
            problems.append(f"actions.{kind}: ids must be different")
        for o in options:
            if not (o.get("label") and o.get("page") and o.get("points", 0) > 0 and o.get("per") in ("piece", "robot")):
                problems.append(f"actions.{kind} {o.get('id')}: needs label, points, per and page")
            at = o.get("at")
            if at:
                if at.get("mode") not in ("reach", "over") or not at.get("page") or (at["mode"] == "reach" and not at.get("reach_m", 0) > 0):
                    problems.append(f"actions.{kind} {o.get('id')}: at needs mode, page and (for reach) reach_m")
                for alliance in ("blue", "red"):
                    if not climb_elements(at, field, alliance):
                        problems.append(f"actions.{kind} {o.get('id')}: the field has no {alliance} {at.get('elements')}")
            place = o.get("from")
            if place and (place.get("mode") not in ("inside", "overlap") or len(place.get("blue_polygon", [])) < 3 or not place.get("page")):
                problems.append(f"actions.{kind} {o.get('id')}: from needs mode, blue_polygon and page")
    return problems


def climb_elements(at: dict, field: dict, alliance: str) -> list[dict]:
    """The field elements of one alliance that a climb's "at" names."""
    return [e for e in field["elements"] if e.get("alliance") == alliance and e.get("name", "").startswith(tuple(at.get("elements", [])))]


def to_alliance(polygon: list, rules: dict, field: dict, alliance: str) -> list[tuple]:
    """A polygon written for blue, moved to the given alliance's side."""
    if alliance == "blue":
        return [tuple(p) for p in polygon]
    length, width = field["size"]["length"], field["size"]["width"]
    turned = rules["symmetry"] == "rotate_180"
    return [(length - x, width - y if turned else y) for x, y in polygon]


def for_alliance(rules: dict, field: dict, alliance: str) -> dict:
    """Where one alliance must start and which line it may not cross.

    crossing_x is the line; crossing_dir is +1 when "across" means larger x (blue), -1 for red.
    """
    polygon = to_alliance(rules["start"]["blue_polygon"], rules, field, alliance)
    x = rules["crossing"]["blue_x"]
    if alliance == "red":
        return {"start_polygon": polygon, "crossing_x": field["size"]["length"] - x, "crossing_dir": -1}
    return {"start_polygon": polygon, "crossing_x": x, "crossing_dir": 1}
