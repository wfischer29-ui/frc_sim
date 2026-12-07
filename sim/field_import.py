"""Field import: turn official field CAD (GLB) into a draft field file (format_version 1).

How it works (PLAN.md Phase 2, docs/KICKOFF.md):
1. Read every mesh with sim/glb.py and group them by top-level CAD assembly (HUB, TRENCH, ...).
2. Put the CAD into field coordinates: the field center is the middle of the perimeter, the long
   side becomes x, and the field is turned 180 degrees if needed so blue-colored parts end up at
   x = 0 (FIRST convention). Turning (never mirroring) keeps the scoring table on the y = 0 side
   automatically; the report checks it.
3. Lay a grid over the field (4 cm cells). In each cell, for each assembly, find the lowest and
   highest surface. That decides what a robot meets there:
     solid    lowest point near the floor and taller than a bump  -> obstacle (wall if perimeter)
     overhead nothing near the floor, something above            -> passage, clearance = lowest
     low      everything below 0.20 m                             -> bump (a ramp to review)
     flat     everything below 3 cm                               -> drivable, ignored
4. Each connected patch of one kind becomes one element; its shape is the convex hull of the
   patch. Tape strips become painted lines.

Everything it writes is a DRAFT: names, types and climbs must be reviewed by a person against the
drawings and the manual (the report lists what to check).
"""

import math
import re
from collections import defaultdict

import numpy as np
from scipy import ndimage

from sim.geometry import convex_hull
from sim.glb import mesh_instances

CELL_M = 0.04
FLOOR_M = 0.008      # below this a surface is the carpet itself
FLAT_M = 0.03        # all surfaces below this: drivable plate or tape
LOW_M = 0.20         # all surfaces below this: bump / ramp candidate (taller blocks robots)
OVERHEAD_M = 0.10    # lowest surface above this: robots may pass underneath
PERIMETER_INSET_M = 0.06  # perimeter parts this close to the field edge are the edge itself
MIN_CELLS = 4        # smaller patches are noise (bolts, brackets)
CLEARANCE_BAND_M = 0.10  # passages are grouped by clearance in steps this size
TAPE_CELL_M = 0.02   # tape is 2-3 in wide: a finer grid
TABLE_RE = r"scoring table(?![- ]side)"
TAPE_MAX_M2 = 20.0   # a "tape" piece bigger than this is the carpet

DEFAULT_RULES = {
    "perimeter": r"perimeter|guardrail|border|alliance wall|driver station|field wall",
    "skip": r"carpet|drivetrain|robot|scoring table(?![- ]side)|field management|fuel|cargo|cone|cube|note|coral(?! station)|algae|ball|game piece|staged|coral holder|gamed pieces|seaming",
    "tape": r"tape",
}


def _color_kind(color) -> str | None:
    if not color:
        return None
    r, g, b = color
    if b > 0.6 and r < 0.35 and g < 0.45:
        return "blue"
    if r > 0.6 and g < 0.3 and b < 0.3:
        return "red"
    return None


def _clean_name(name: str) -> str:
    name = re.sub(r"^occurrence of\s+", "", name, flags=re.I)
    name = re.sub(r"\s*<\d+>\s*$", "", name)
    name = re.sub(r"^[A-Z]{2,3}-[\d-]+:\s*", "", name)  # part numbers like GE-26300: or FE-2026-02:
    return name.strip() or "part"


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_") or "part"


def _sample_triangles(tris: np.ndarray, spacing: float) -> np.ndarray:
    """Points on every triangle, no farther apart than `spacing` (so vertical walls count too)."""
    if not len(tris):
        return np.zeros((0, 3))
    a, b, c = tris[:, 0], tris[:, 1], tris[:, 2]
    longest = np.max([np.linalg.norm(b - a, axis=1), np.linalg.norm(c - b, axis=1), np.linalg.norm(a - c, axis=1)], axis=0)
    steps = np.clip(np.ceil(longest / spacing), 1, 400).astype(int)
    # A triangle no bigger than the spacing (bolts, nuts: most of a field's triangles) needs
    # only one corner; bigger ones get all corners plus points across them.
    small = steps == 1
    out = [a[small], tris[~small].reshape(-1, 3)]
    for n in np.unique(steps[~small]):
        pick = steps == n
        i, j = np.meshgrid(np.arange(n + 1), np.arange(n + 1), indexing="ij")
        keep = i + j <= n
        u, v = i[keep] / n, j[keep] / n
        pa, pb, pc = a[pick], b[pick], c[pick]
        pts = pa[:, None, :] + u[None, :, None] * (pb - pa)[:, None, :] + v[None, :, None] * (pc - pa)[:, None, :]
        out.append(pts.reshape(-1, 3))
    return np.concatenate(out)


def load_groups(path, rules=None) -> dict:
    """CAD meshes grouped by top-level assembly: {name: {"tris": (n,3,3) array, "colors": {...}, "instances": [...]}}."""
    rules = {**DEFAULT_RULES, **(rules or {})}
    groups: dict = defaultdict(lambda: {"tris": [], "colors": defaultdict(int), "instances": []})
    instances = mesh_instances(path)
    # Skip wrapper assemblies (one child each): group at the first level where names differ.
    depth = 0
    while all(len(i["path"]) > depth for i in instances) and len({i["path"][depth] for i in instances}) == 1:
        depth += 1
    for inst in instances:
        key = inst["path"][depth] if len(inst["path"]) > depth else inst["name"]
        tris = np.asarray(inst["triangles"], dtype=float).reshape(-1, 3, 3)
        g = groups[key]
        g["tris"].append(tris)
        g["colors"][inst["color"]] += len(tris)
        g["instances"].append({"name": inst["name"], "tris": tris, "color": inst["color"], "group": key})
    for name, g in groups.items():
        g["tris"] = np.concatenate(g["tris"]) if g["tris"] else np.zeros((0, 3, 3))
        g["role"] = ("tape" if re.search(rules["tape"], name, re.I)
                     else "perimeter" if re.search(rules["perimeter"], name, re.I)
                     else "skip" if re.search(rules["skip"], name, re.I)
                     else "element")
    return dict(groups)


def field_transform(groups: dict, length: float, width: float) -> tuple:
    """A function CAD xyz -> field xyz, plus notes on how it was decided."""
    notes = []
    perimeter = [g["tris"] for g in groups.values() if g["role"] == "perimeter"]
    if perimeter:
        pts = np.concatenate(perimeter).reshape(-1, 3)
        notes.append("field center = middle of the perimeter assembly")
    else:
        pts = np.concatenate([g["tris"] for g in groups.values() if g["role"] != "skip"]).reshape(-1, 3)
        notes.append("WARNING: no perimeter assembly found; field center = middle of everything")
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    center = (lo + hi) / 2
    swap = (hi[1] - lo[1]) > (hi[0] - lo[0])
    if swap:
        notes.append("the CAD's long side is along y; turned 90 degrees")

    def turn(p, flip):
        x, y = p[..., 0] - center[0], p[..., 1] - center[1]
        if swap:
            x, y = y, -x
        if flip:
            x, y = -x, -y
        return np.stack([x + length / 2, y + width / 2, p[..., 2] - lo[2] * 0], axis=-1)

    # Which end is blue? Each assembly that is clearly one alliance color (90% of its red/blue
    # triangles) votes once with its average x; assemblies with both colors (2025 BARGE, tape) don't.
    side = {"blue": [], "red": []}
    for g in groups.values():
        if g["role"] == "skip":
            continue
        count = {"blue": 0, "red": 0}
        for inst in g["instances"]:
            kind = _color_kind(inst["color"])
            if kind:
                count[kind] += len(inst["tris"])
        total = count["blue"] + count["red"]
        for kind in ("blue", "red"):
            if total and count[kind] >= 0.9 * total:
                side[kind].append(turn(g["tris"].reshape(-1, 3), False)[:, 0].mean())
    blue = np.mean(side["blue"]) if side["blue"] else None
    red = np.mean(side["red"]) if side["red"] else None
    if blue is not None and red is not None:
        flip = blue > red
        notes.append(f"blue assemblies average x {blue:.2f} m ({len(side['blue'])}), red {red:.2f} m ({len(side['red'])}) before turning: "
                     + ("turned 180 degrees so blue is at x = 0" if flip else "already blue at x = 0"))
    else:
        flip = False
        notes.append("WARNING: couldn't find red and blue colored parts; check which end is blue")
    # The floor is the biggest flat, level surface in the model (the carpet), whatever it's called:
    # area of level triangles, summed per millimeter of height.
    heights, areas = [], []
    for g in groups.values():
        t = g["tris"]
        if not len(t):
            continue
        normal = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        area = np.linalg.norm(normal, axis=1) / 2
        level = (np.abs(normal[:, 2]) > 0.999 * np.linalg.norm(normal, axis=1)) & (area > 1e-4)
        heights.append(np.round(t[level, 0, 2], 3))
        areas.append(area[level])
    heights, areas = np.concatenate(heights), np.concatenate(areas)
    levels, inverse = np.unique(heights, return_inverse=True)
    totals = np.bincount(inverse, weights=areas)
    floor = float(levels[totals.argmax()])
    notes.append(f"floor (largest level surface, {totals.max():.0f} m² of triangles) at z = {floor:.3f} m in the CAD")

    def transform(p):
        q = turn(p, flip)
        q[..., 2] = p[..., 2] - floor
        return q

    return transform, notes


def import_field(path, *, season: int, game: str, length: float, width: float, rules=None, source=None) -> tuple[dict, dict]:
    """Draft field file + a report for the person reviewing it."""
    groups = load_groups(path, rules)
    transform, notes = field_transform(groups, length, width)
    nx, ny = int(math.ceil(length / CELL_M)), int(math.ceil(width / CELL_M))
    elements, report_groups = [], []

    for name, g in sorted(groups.items()):
        entry = {"name": name, "role": g["role"], "triangles": int(len(g["tris"])), "made": []}
        report_groups.append(entry)
        if g["role"] == "skip" or not len(g["tris"]):
            continue
        if g["role"] == "tape":
            # Tape: trace the strips themselves (one tape piece can be L-shaped or a frame), as
            # rectangles on a 2 cm grid. A bounding box would paint the whole area inside.
            for inst in g["instances"]:
                pts = transform(_sample_triangles(inst["tris"], TAPE_CELL_M / 2))
                area = np.linalg.norm(np.cross(inst["tris"][:, 1] - inst["tris"][:, 0], inst["tris"][:, 2] - inst["tris"][:, 0]), axis=1).sum() / 2
                if not len(pts) or pts[:, 2].max() > FLAT_M or area > TAPE_MAX_M2:
                    entry.setdefault("not_tape", []).append(inst["name"])  # carpet, table... in a tape assembly
                    continue
                color = inst["color"] or (1, 1, 1)
                for x0, y0, x1, y1 in _tape_rectangles(pts, length, width):
                    element = {
                        "id": "", "type": "line", "name": _clean_name(name),
                        "color": "#%02x%02x%02x" % tuple(int(255 * c) for c in color),
                        "source": f"CAD: {name}", "review": "auto",
                        "shape": {"polygon": _rect(x0, y0, x1, y1)},
                    }
                    elements.append(element)
                    entry["made"].append(element)
            continue

        pts = transform(_sample_triangles(g["tris"], CELL_M / 2))
        pts = pts[pts[:, 2] > FLOOR_M]
        inset = PERIMETER_INSET_M if g["role"] == "perimeter" else 0.0
        inside = ((pts[:, 0] >= inset) & (pts[:, 0] < length - inset) & (pts[:, 1] >= inset) & (pts[:, 1] < width - inset))
        pts = pts[inside]
        if not len(pts):
            entry["note"] = "outside the field"
            continue
        ix = np.clip((pts[:, 0] / CELL_M).astype(int), 0, nx - 1)
        iy = np.clip((pts[:, 1] / CELL_M).astype(int), 0, ny - 1)
        low = np.full((nx, ny), np.inf)
        top = np.full((nx, ny), -np.inf)
        np.minimum.at(low, (ix, iy), pts[:, 2])
        np.maximum.at(top, (ix, iy), pts[:, 2])
        has = np.isfinite(low)
        kinds = {
            "flat": has & (top < FLAT_M),
            "low": has & (top >= FLAT_M) & (top < LOW_M),
            "overhead": has & (low >= OVERHEAD_M) & (top >= LOW_M),
            "solid": has & (low < OVERHEAD_M) & (top >= LOW_M),
        }
        base = _clean_name(name)
        # Areas to drive under are split into clearance bands (10 cm), so a low beam doesn't set
        # the clearance of a whole structure (2024 STAGE: sloped legs 0.45 m, core 0.71 m).
        masks = [("solid", kinds["solid"]), ("low", kinds["low"])]
        band = np.where(kinds["overhead"], np.floor(np.where(np.isfinite(low), low, 0) / CLEARANCE_BAND_M), -1)
        masks += [("overhead", band == b) for b in np.unique(band[band >= 0])]
        for kind, mask in masks:
            labels, count = ndimage.label(mask, structure=np.ones((3, 3)))
            for region in range(1, count + 1):
                cells = labels == region
                n = int(cells.sum())
                if n < MIN_CELLS:
                    continue
                cx, cy = np.nonzero(cells)
                corners = [(x * CELL_M + dx, y * CELL_M + dy) for x, y in zip(cx, cy) for dx in (0, CELL_M) for dy in (0, CELL_M)]
                hull = [[round(min(max(x, 0), length), 4), round(min(max(y, 0), width), 4)] for x, y in convex_hull(corners)]
                fill = n * CELL_M * CELL_M / max(_area(hull), 1e-9)
                height = round(float(top[cells].max()), 4)
                mid_x = float(np.mean(cx)) * CELL_M
                element = {
                    "id": "", "name": base,
                    "type": {"solid": "wall" if g["role"] == "perimeter" else "obstacle", "overhead": "passage", "low": "bump"}[kind],
                    "height": height,
                    "alliance": "blue" if mid_x < length / 2 - 0.5 else "red" if mid_x > length / 2 + 0.5 else None,
                    "source": f"CAD: {name}", "review": "auto",
                    "shape": {"polygon": hull},
                }
                if kind == "overhead":
                    element["clearance"] = round(float(low[cells].min()), 4)
                if fill < 0.8:
                    element["note"] = f"shape is only {fill:.0%} filled (L-shaped or hollow?): check"
                elements.append(element)
                entry["made"].append(element)
        flat_cells = int(kinds["flat"].sum())
        if flat_cells:
            entry["flat_m2"] = round(flat_cells * CELL_M * CELL_M, 2)

    elements = _drop_enclosed(elements)

    # Unique ids: alliance + name + kind, numbered when there's more than one.
    counts = defaultdict(int)
    for e in elements:
        if e["id"]:
            continue
        kind = "" if e["type"] in ("obstacle", "line") else e["type"]
        stem = "_".join(filter(None, [e.get("alliance"), _slug(e["name"]), kind]))
        counts[stem] += 1
        e["id"] = f"{stem}_{counts[stem]}"
        if e.get("alliance") is None:
            e.pop("alliance", None)
    for entry in report_groups:
        entry["made"] = [m if isinstance(m, str) else m["id"] for m in entry["made"] if isinstance(m, str) or m["id"]]

    # The scoring table may be its own assembly or a part inside another one (2024).
    table = [inst["tris"] for g in groups.values() for inst in g["instances"]
             if re.search(TABLE_RE, inst["name"], re.I) or re.search(TABLE_RE, inst.get("group", ""), re.I)]
    if table:
        ty = transform(np.concatenate(table).reshape(-1, 3))[:, 1].mean()
        notes.append(f"scoring table at y = {ty:.2f} m: " + ("OK (y = 0 side)" if ty < width / 2 else "WRONG SIDE: check the turn"))

    field = {
        "format_version": 1, "season": season, "game": game, "build": "draft from CAD", "units": "m",
        "coordinates": "Origin at the blue alliance wall / scoring-table guardrail corner; +x toward red, +y away from the scoring table, +z up.",
        "size": {"length": length, "width": width},
        "perimeter": {"wall_height": 0.508, "wall_thickness": 0.05},
        "sources": {"cad": str(source or path), "notes": "Imported by tools/import_field.py; every element has review: auto until a person checks it."},
        "elements": elements,
    }
    return field, {"notes": notes, "groups": report_groups}


def _selected(e: dict, select) -> bool:
    """Optional rule filter inside one assembly: {"types": [...], "max_size": m, "clearance_max": m}."""
    if not select:
        return True
    if "types" in select and e["type"] not in select["types"]:
        return False
    xs = [p[0] for p in e["shape"]["polygon"]]
    ys = [p[1] for p in e["shape"]["polygon"]]
    if "max_size" in select and max(max(xs) - min(xs), max(ys) - min(ys)) > select["max_size"]:
        return False
    if "clearance_max" in select and e.get("clearance", 0.0) > select["clearance_max"]:
        return False
    return True


def _set_alliance(e: dict, how, length: float) -> None:
    if how is None:
        return
    if how == "none":
        e.pop("alliance", None)
    elif how in ("red", "blue"):
        e["alliance"] = how
    elif how == "opposite":
        mid = sum(p[0] for p in e["shape"]["polygon"]) / len(e["shape"]["polygon"])
        e["alliance"] = "red" if mid < length / 2 else "blue"


def _drop_enclosed(elements: list) -> list:
    """A passage or bump fully inside an obstacle of the same assembly is its hollow inside:
    robots can't get there, so it's dropped (the obstacle's outline already covers it)."""
    from sim.geometry import _overlap  # noqa: PLC0415 (SAT polygon test)
    solids = [e for e in elements if e["type"] in ("obstacle", "wall")]
    keep = []
    for e in elements:
        inside = e["type"] in ("passage", "bump") and any(
            s["source"] == e["source"] and all(_inside(p, s["shape"]["polygon"]) for p in e["shape"]["polygon"])
            for s in solids)
        if not inside:
            keep.append(e)
    return keep


def _inside(p, poly, eps=1e-6):
    """Point inside (or on the edge of) a convex polygon, either winding."""
    signs = set()
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        cross = (x1 - x0) * (p[1] - y0) - (y1 - y0) * (p[0] - x0)
        if abs(cross) > eps:
            signs.add(cross > 0)
    return len(signs) <= 1


def blocked_map(field: dict, robot_height: float, cell: float = 0.05) -> np.ndarray:
    """True where an element blocks a robot of this height (used to compare two field files)."""
    length, width = field["size"]["length"], field["size"]["width"]
    xs = (np.arange(int(length / cell)) + 0.5) * cell
    ys = (np.arange(int(width / cell)) + 0.5) * cell
    gx, gy = np.meshgrid(xs, ys, indexing="ij")
    out = np.zeros(gx.shape, bool)
    for e in field["elements"]:
        t = e["type"]
        if t in ("zone", "line", "bump") or (t == "passage" and e.get("clearance", 0) >= robot_height):
            continue
        poly = np.array(e["shape"]["polygon"])
        inside = np.zeros(gx.shape, bool)
        j = len(poly) - 1
        for i in range(len(poly)):  # even-odd ray casting
            xi, yi = poly[i]
            xj, yj = poly[j]
            cross = ((yi > gy) != (yj > gy)) & (gx < (xj - xi) * (gy - yi) / ((yj - yi) or 1e-12) + xi)
            inside ^= cross
            j = i
        out |= inside
    return out


def _tape_rectangles(pts: np.ndarray, length: float, width: float) -> list[tuple]:
    """Cover the tape's cells with as few rectangles as a simple greedy pass finds."""
    c = TAPE_CELL_M
    nx, ny = int(math.ceil(length / c)), int(math.ceil(width / c))
    keep = (pts[:, 0] >= 0) & (pts[:, 0] < length) & (pts[:, 1] >= 0) & (pts[:, 1] < width)
    pts = pts[keep]
    mask = np.zeros((nx, ny), bool)
    mask[(pts[:, 0] / c).astype(int), (pts[:, 1] / c).astype(int)] = True
    mask = ndimage.binary_closing(mask, np.ones((2, 2)))  # fill 1-cell gaps between samples
    rects = []
    for i, j in zip(*np.nonzero(mask)):
        if not mask[i, j]:
            continue
        j1 = j
        while j1 + 1 < ny and mask[i, j1 + 1]:
            j1 += 1
        i1 = i
        while i1 + 1 < nx and mask[i1 + 1, j:j1 + 1].all():
            i1 += 1
        mask[i:i1 + 1, j:j1 + 1] = False
        if (i1 - i + 1) * (j1 - j + 1) >= 2:
            rects.append((i * c, j * c, min((i1 + 1) * c, length), min((j1 + 1) * c, width)))
    return rects


def _rect(x0, y0, x1, y1):
    return [[round(x0, 4), round(y0, 4)], [round(x1, 4), round(y0, 4)], [round(x1, 4), round(y1, 4)], [round(x0, 4), round(y1, 4)]]


def _area(poly):
    return abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]))) / 2


# ---------- Review file: a person's decisions, applied after every import ----------
#
# seasons/<year>/field_review.json keeps the review, so importing again never loses it:
#   {"assemblies": [ {"match": "<regex on the CAD assembly name>",
#                     "drop": true}                              -> remove its elements
#                  | {"match": ..., "merge": true,               -> one element per assembly
#                     ("merge": "passage" merges only that type; clearance = the lowest)
#                     "alliance": "opposite" | "red" | "blue" | "none" (default: the end it's at)
#                     "select": {"types", "max_size", "clearance_max"} -> only some elements of it
#                     "z_base", "hanging", "open", "tilt"           -> element flags (sim/field.py)
#                     "type", "name", "height", "clearance", "profile", "note", "source",
#                     "size": [x_len, y_len],                    -> rectangle of this size at the CAD center
#                     "expect": {"x_len", "y_len", "height", "clearance", "from_wall"}}
#                                                                -> compare the CAD with the manual
#                  ],
#    "add": [ full elements, e.g. zones from the manual ]}
# Every element a rule touches becomes review: "checked"; the rest stay "auto".

MERGE_MIN_FILL = 0.25  # below this, merging probably joined separate pieces
EXPECT_TOLERANCE_M = 2 * CELL_M + 0.01  # the grid can add up to one cell on each side


def apply_review(field: dict, review: dict) -> list[str]:
    """Apply review decisions to the field (in place). Returns check lines for the report."""
    checks = []
    elements = field["elements"]
    for rule in review.get("assemblies", []):
        pattern = re.compile(rule["match"], re.I)
        sources = sorted({e["source"] for e in elements if pattern.search(e["source"].removeprefix("CAD: "))})
        if not sources:
            checks.append(f"WARNING: review rule {rule['match']!r} matched no CAD assembly")
            continue
        for source in sources:
            mine = [e for e in elements if e["source"] == source and _selected(e, rule.get("select"))]
            only = None
            if rule.get("drop"):
                elements[:] = [e for e in elements if e not in mine]
                continue
            if rule.get("merge"):
                only = rule["merge"] if isinstance(rule["merge"], str) else None
                solid = [e for e in mine if e["type"] != "line" and (only is None or e["type"] == only)]
                if not solid:
                    continue
                corners = [tuple(p) for e in solid for p in e["shape"]["polygon"]]
                merged = {
                    "id": "", "name": rule.get("name", solid[0]["name"]), "type": rule.get("type", only or "obstacle"),
                    "height": max(e["height"] for e in solid), "alliance": solid[0].get("alliance"),
                    "source": source, "review": "checked",
                    "shape": {"polygon": [list(p) for p in convex_hull(corners)]},
                }
                parts_area = sum(_area(e["shape"]["polygon"]) for e in solid)
                hull_area = _area(merged["shape"]["polygon"])
                if hull_area > 0 and parts_area / hull_area < MERGE_MIN_FILL:
                    checks.append(f"CHECK merged {merged['name']} ({source.removeprefix('CAD: ')}): the parts fill only "
                                  f"{parts_area / hull_area:.0%} of the merged outline; separate pieces may have been joined")
                if merged["type"] == "passage":
                    merged["clearance"] = min(e.get("clearance", merged["height"]) for e in solid)
                elements[:] = [e for e in elements if e not in solid]
                elements.append(merged)
                mine = [merged] + [e for e in mine if e not in solid]
            for e in mine:
                if e["type"] == "line":
                    continue
                xs = [p[0] for p in e["shape"]["polygon"]]
                ys = [p[1] for p in e["shape"]["polygon"]]
                if only and e["type"] != only:
                    e["review"] = "checked"
                    if "name" in rule:
                        e["name"] = rule["name"]
                    continue
                found = {"x_len": max(xs) - min(xs), "y_len": max(ys) - min(ys), "height": e["height"],
                         "clearance": e.get("clearance", 0.0),
                         "from_wall": min(min(xs), field["size"]["length"] - max(xs))}
                for key, want in rule.get("expect", {}).items():
                    ok = abs(found[key] - want) <= EXPECT_TOLERANCE_M
                    checks.append(f"{'OK  ' if ok else 'DIFF'} {e['name']} ({source.removeprefix('CAD: ')}): {key} CAD {found[key]:.3f} m, manual {want:.3f} m")
                if "size" in rule:
                    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
                    lx, ly = rule["size"]
                    e["shape"]["polygon"] = _rect(cx - lx / 2, cy - ly / 2, cx + lx / 2, cy + ly / 2)
                for key in ("type", "name", "height", "clearance", "profile", "note", "z_base", "hanging", "open", "tilt"):
                    if key in rule:
                        e[key] = rule[key]
                if e["type"] == "climb" and "clearance" in e:
                    e.setdefault("z_base", e.pop("clearance"))  # a climb part above the floor starts there
                _set_alliance(e, rule.get("alliance"), field["size"]["length"])
                if "source" in rule:
                    e["source"] = f"{source}; {rule['source']}"
                e["review"] = "checked"
    # Fresh ids for merged elements and anything renamed.
    counts: dict = defaultdict(int)
    for e in elements:
        kind = "" if e["type"] in ("obstacle", "line") else e["type"]
        stem = "_".join(filter(None, [e.get("alliance"), _slug(e["name"]), kind]))
        counts[stem] += 1
        e["id"] = f"{stem}_{counts[stem]}"
        if e.get("alliance") is None:
            e.pop("alliance", None)
    for extra in review.get("add", []):
        elements.append({**extra, "review": "checked"})
    return checks
