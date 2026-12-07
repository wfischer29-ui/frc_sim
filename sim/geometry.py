"""Robot footprint geometry: gray "can't go here" areas and collision checks.

The drawn path is the robot's center. The robot's footprint is its frame plus bumpers, a
rectangle turned by its heading. A field element blocks the robot if the robot can't drive
over it (bumps can be driven over) or under it (a passage or climb bar higher than the robot).

Gray area for one heading = every center position where the footprint would overlap
something: each blocking element "grown" by the turned footprint (a Minkowski sum; elements
are treated as their convex outline), plus a band along the walls.
"""

import math

IN = 0.0254
BLOCKING_TYPES = {"obstacle", "wall", "climb", "passage"}


def robot_size(robot: dict) -> dict:
    """Outer footprint (frame + bumpers) and height, in meters."""
    bumper = robot["bumper_thickness_in"]
    return {
        "length": (robot["frame_length_in"] + 2 * bumper) * IN,
        "width": (robot["frame_width_in"] + 2 * bumper) * IN,
        "height": robot["robot_height_in"] * IN,
    }


def footprint(x: float, y: float, heading_deg: float, length: float, width: float) -> list[tuple]:
    """Corners of the robot rectangle centered at (x, y), length along the heading."""
    c, s = math.cos(math.radians(heading_deg)), math.sin(math.radians(heading_deg))
    hl, hw = length / 2, width / 2
    return [(x + c * dx - s * dy, y + s * dx + c * dy) for dx, dy in ((hl, hw), (-hl, hw), (-hl, -hw), (hl, -hw))]


def blocks_robot(element: dict, robot_height: float) -> bool:
    kind = element["type"]
    if kind not in BLOCKING_TYPES:
        return False
    if element.get("hanging"):
        return False  # hangs on a chain and swings out of the way (2025 CAGES)
    if kind == "passage":
        return robot_height > element["clearance"]
    if kind == "climb" and element.get("z_base", 0) > 0:
        return robot_height > element["z_base"]
    return True


def convex_hull(points: list[tuple]) -> list[tuple]:
    pts = sorted(set(points))
    if len(pts) <= 2:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def grow(polygon: list, heading_deg: float, length: float, width: float) -> list[tuple]:
    """Minkowski sum of a convex polygon and the robot footprint centered at the origin."""
    corners = footprint(0.0, 0.0, heading_deg, length, width)
    return convex_hull([(px + cx, py + cy) for px, py in polygon for cx, cy in corners])


def clip_to_box(polygon: list, x0: float, y0: float, x1: float, y1: float) -> list[tuple]:
    """Cut a polygon to the rectangle x0..x1, y0..y1 (Sutherland-Hodgman, one edge at a time)."""
    edges = [
        (lambda p: p[0] >= x0, lambda a, b: (x0, a[1] + (b[1] - a[1]) * (x0 - a[0]) / (b[0] - a[0]))),
        (lambda p: p[0] <= x1, lambda a, b: (x1, a[1] + (b[1] - a[1]) * (x1 - a[0]) / (b[0] - a[0]))),
        (lambda p: p[1] >= y0, lambda a, b: (a[0] + (b[0] - a[0]) * (y0 - a[1]) / (b[1] - a[1]), y0)),
        (lambda p: p[1] <= y1, lambda a, b: (a[0] + (b[0] - a[0]) * (y1 - a[1]) / (b[1] - a[1]), y1)),
    ]
    out = list(polygon)
    for inside, cross in edges:
        if not out:
            break
        points, out = out, []
        for i, current in enumerate(points):
            previous = points[i - 1]
            if inside(current):
                if not inside(previous):
                    out.append(cross(previous, current))
                out.append(current)
            elif inside(previous):
                out.append(cross(previous, current))
    return out


def gray_areas(field: dict, robot: dict, heading_deg: float) -> dict:
    """Polygons where the robot's center can't be, for one heading."""
    size = robot_size(robot)
    L, W = field["size"]["length"], field["size"]["width"]
    polygons = []
    for element in field["elements"]:
        if blocks_robot(element, size["height"]):
            hull = convex_hull([tuple(p) for p in element["shape"]["polygon"]])
            grown = clip_to_box(grow(hull, heading_deg, size["length"], size["width"]), 0, 0, L, W)
            if len(grown) >= 3:
                polygons.append({"id": element["id"], "name": element.get("name", element["id"]), "polygon": grown})

    # Walls: how far the turned footprint reaches in x and y from its center.
    c, s = abs(math.cos(math.radians(heading_deg))), abs(math.sin(math.radians(heading_deg)))
    reach_x = size["length"] / 2 * c + size["width"] / 2 * s
    reach_y = size["length"] / 2 * s + size["width"] / 2 * c
    bands = [
        [(0, 0), (L, 0), (L, reach_y), (0, reach_y)],
        [(0, W - reach_y), (L, W - reach_y), (L, W), (0, W)],
        [(0, 0), (reach_x, 0), (reach_x, W), (0, W)],
        [(L - reach_x, 0), (L, 0), (L, W), (L - reach_x, W)],
    ]
    return {"heading_deg": heading_deg, "polygons": polygons, "wall_bands": bands,
            "wall_reach": {"x": reach_x, "y": reach_y}}


def _axes(polygon):
    for (xa, ya), (xb, yb) in zip(polygon, polygon[1:] + polygon[:1]):
        yield (-(yb - ya), xb - xa)


def _overlap(poly_a, poly_b) -> bool:
    """Separating-axis test for two convex polygons (touching counts as not overlapping)."""
    for ax, ay in list(_axes(poly_a)) + list(_axes(poly_b)):
        pa = [ax * x + ay * y for x, y in poly_a]
        pb = [ax * x + ay * y for x, y in poly_b]
        if max(pa) <= min(pb) + 1e-9 or max(pb) <= min(pa) + 1e-9:
            return False
    return True


def find_collisions(field: dict, robot: dict, samples: list[dict]) -> list[dict]:
    """Stretches of the path where the robot hits a wall or a blocking element."""
    size = robot_size(robot)
    L, W = field["size"]["length"], field["size"]["width"]
    blockers = [(e, convex_hull([tuple(p) for p in e["shape"]["polygon"]]))
                for e in field["elements"] if blocks_robot(e, size["height"])]
    hits = []
    for sample in samples:
        box = footprint(sample["x"], sample["y"], sample["heading_deg"], size["length"], size["width"])
        found = []
        if any(not (0 <= x <= L and 0 <= y <= W) for x, y in box):
            found.append(("field wall", {"reason": "wall"}))
        found += [(e.get("name", e["id"]), _reason(e, size["height"])) for e, hull in blockers if _overlap(box, hull)]
        for name, reason in found:
            last = hits[-1] if hits else None
            if last and last["element"] == name and sample["s"] - last["s_end"] < 0.05:
                last["s_end"] = sample["s"]
            else:
                hits.append({"element": name, "s_start": sample["s"], "s_end": sample["s"], **reason})
    return hits


def _reason(element: dict, robot_height: float) -> dict:
    """Why the robot hits this element: too tall to pass under it, or it's simply in the way."""
    if element["type"] == "passage":
        return {"reason": "too_tall", "clearance_m": element["clearance"], "robot_height_m": robot_height}
    if element["type"] == "climb" and element.get("z_base", 0) > 0:
        return {"reason": "too_tall", "clearance_m": element["z_base"], "robot_height_m": robot_height}
    return {"reason": "blocked"}
