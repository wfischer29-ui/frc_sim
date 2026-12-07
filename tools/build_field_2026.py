"""Build seasons/2026/field.json (REBUILT) from the hand-checked numbers in
docs/FIELD_2026_GEOMETRY.md.

Every blue-half element is written once, in inches, with its source. The red half is the
blue half rotated 180 degrees about the field centre (x' = L - x, y' = W - y), as checked
against the AprilTag table (drawing sheet 11). Run:

    .venv/bin/python tools/build_field_2026.py
"""

import json
from pathlib import Path

IN = 0.0254
L_IN, W_IN = 651.22, 317.69  # welded field, inside the walls (sheet 3/4, p18)
OUT = Path(__file__).resolve().parent.parent / "seasons" / "2026" / "field.json"


def rect(x0, x1, y0, y1):
    return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]


def to_m(points):
    return [[round(x * IN, 4), round(y * IN, 4)] for x, y in points]


def rotate_red(points):
    return [[round(L_IN - x, 3), round(W_IN - y, 3)] for x, y in points]


# Cross-sections ("profiles"): points (distance along x from the element's start, height),
# in inches. The shape is extruded across the element's y-range.
BUMP_PROFILE = [[0, 0], [0, 0.61], [22.20, 6.51], [44.40, 0.61], [44.40, 0]]
ARM_TOP_IN = 26.25  # 22.25 in clearance + 4 in arm (INFERRED from the scaled elevation)
TRENCH_POST_PROFILE = [[0, 0], [47.0, 0], [30.5, ARM_TOP_IN], [16.5, ARM_TOP_IN]]

# Blue-half elements, inches. Heights in inches; converted below.
BLUE = [
    dict(id="alliance_zone", type="zone", name="ALLIANCE ZONE", poly=rect(0, 158.61, 0, W_IN),
         source="p21; sheet 3"),
    dict(id="starting_line", type="line", name="ROBOT STARTING LINE", poly=rect(156.61, 158.61, 0, W_IN),
         source="sheet 3; p21"),
    dict(id="hub", type="obstacle", name="HUB", poly=rect(158.61, 205.61, 135.34, 182.34),
         height=72.0, source="p22-23; sheets 3-4",
         note="Height set to the 72 in opening edge; the true top is taller (INFERRED, display only)"),
    # BUMP cross-section along x (sheet 20, GE-26100): ramp toes 0.61 in high at each end of the
    # 44.40 in base, 15 degree ramps up to the 6.51 in peak in the middle.
    dict(id="bump_table", type="bump", name="BUMP (scoring-table side)", poly=rect(159.91, 204.31, 62.34, 135.34),
         height=6.513, ramp_angle_deg=15, profile_in=BUMP_PROFILE,
         source="p25; sheets 4, 8, 20", note="x position INFERRED"),
    dict(id="bump_audience", type="bump", name="BUMP (audience side)", poly=rect(159.91, 204.31, 182.34, 255.34),
         height=6.513, ramp_angle_deg=15, profile_in=BUMP_PROFILE,
         source="p25; sheets 4, 8, 20", note="x position INFERRED"),
    # TRENCH post: 47 x 12 in footprint on the floor (GE-26201/26202 top views), tapering up to
    # the block that holds the arm. The taper shape is INFERRED from the isometric (sheet 21).
    dict(id="trench_post_table", type="obstacle", name="TRENCH post (scoring-table side, fixed)",
         poly=rect(158.61, 205.61, 50.34, 62.34), height=ARM_TOP_IN, profile_in=TRENCH_POST_PROFILE,
         source="sheet 4; GE-26202 (game-specific dwgs p45)", note="taper INFERRED"),
    # TRENCH arm: one tube across the opening, centred on the post. Fixed arm 6.00 in wide
    # (GE-26202), hinged arm 4.00 in (GE-26201). Underside at the 22.25 in clearance (p25,
    # sheet 8); 4 in tall (INFERRED from the scaled elevation view).
    dict(id="trench_table", type="passage", name="TRENCH arm (scoring-table side, fixed)",
         poly=rect(182.11 - 3.0, 182.11 + 3.0, 0, 50.34), height=ARM_TOP_IN, clearance=22.25,
         source="p25; sheet 8; GE-26202 (game-specific dwgs p45)", note="arm height INFERRED"),
    dict(id="trench_post_audience", type="obstacle", name="TRENCH post (audience side, hinged)",
         poly=rect(158.61, 205.61, 255.34, 267.34), height=ARM_TOP_IN, profile_in=TRENCH_POST_PROFILE,
         source="sheet 4; GE-26201 (game-specific dwgs p43)", note="taper INFERRED"),
    dict(id="trench_audience", type="passage", name="TRENCH arm (audience side, hinged)",
         poly=rect(182.11 - 2.0, 182.11 + 2.0, 267.34, W_IN), height=ARM_TOP_IN, clearance=22.25,
         source="p25; sheets 4, 8; GE-26201 (game-specific dwgs p43)", note="arm height INFERRED"),
    dict(id="tower_base", type="zone", name="TOWER BASE (floor plate, 0.2-0.3 in edges)",
         poly=rect(0, 45.18, 127.97, 166.97), source="p27; sheets 3, 7, 11"),
    # TOWER support arms, measured in the official CAD (Phase 2 check, 2026-12-06): two 1.75-in
    # tubes (GE-26510) from the wall to the UPRIGHTS, bottom 35.12 in; small gussets at the wall
    # end (GE-26509) reach down to 28.39 in; two diagonal braces near the wall (GE-26507), bottom
    # 35.0 in. Between the tubes it is open. (Before: one 28.40-in ceiling over the whole TOWER.)
    dict(id="tower_arm_table", type="passage", name="TOWER support tube (scoring-table side)",
         poly=rect(0, 40.0, 129.61, 131.57), height=36.89, clearance=35.12,
         source="CAD GE-26510; p27; sheet 28"),
    dict(id="tower_arm_audience", type="passage", name="TOWER support tube (audience side)",
         poly=rect(0, 40.0, 163.35, 165.35), height=36.89, clearance=35.12,
         source="CAD GE-26510; p27; sheet 28"),
    dict(id="tower_gusset_table", type="passage", name="TOWER support gussets (scoring-table side)",
         poly=rect(0, 8.07, 129.49, 131.69), height=36.89, clearance=28.39, source="CAD GE-26509"),
    dict(id="tower_gusset_audience", type="passage", name="TOWER support gussets (audience side)",
         poly=rect(0, 8.07, 163.23, 165.35), height=36.89, clearance=28.39, source="CAD GE-26509"),
    dict(id="tower_braces", type="passage", name="TOWER braces (near the wall)",
         poly=rect(0, 15.59, 129.72, 165.24), height=37.0, clearance=35.0, source="CAD GE-26507"),
    dict(id="tower_upright_table", type="obstacle", name="TOWER UPRIGHT (scoring-table side)",
         poly=rect(40.0, 43.51, 129.85, 131.35), height=72.1, source="p27; sheet 28"),
    dict(id="tower_upright_audience", type="obstacle", name="TOWER UPRIGHT (audience side)",
         poly=rect(40.0, 43.51, 163.59, 165.09), height=72.1, source="p27; sheet 28"),
    dict(id="tower_rungs", type="climb", name="TOWER RUNGS (LOW 27 / MID 45 / HIGH 63 in)",
         poly=rect(40.98, 42.64, 123.97, 170.97), z_base=26.17, height=63.83,
         levels_in=[27.0, 45.0, 63.0], source="p27; sheet 28; CAD GE-26503 (rungs x 40.98-42.64 in, LOW bottom 26.18 in)"),
    dict(id="depot", type="zone", name="DEPOT (1 in barrier; drive-over unclear)", poly=rect(0, 27.0, 213.85, 255.85),
         source="p26; sheets 3, 7; CAD GE-26601 tubes 1.14 in tall, same footprint",
         note="Treated as a zone until we know if robots may drive over the barrier"),
]

# Field-wide elements (not mirrored).
SHARED = [
    dict(id="neutral_zone", type="zone", name="NEUTRAL ZONE", poly=rect(205.61, 445.61, 0, W_IN),
         color="#9aa4b2", source="sheet 3 (INFERRED 240 in deep; manual says 283 in)"),
    dict(id="center_line", type="line", name="CENTER LINE", poly=rect(324.61, 326.61, 0, W_IN),
         color="#ffffff", source="sheet 7; p21"),
]


def convert(element, alliance=None, red=False):
    e = {k: v for k, v in element.items() if k != "poly"}
    poly = rotate_red(element["poly"]) if red else element["poly"]
    if alliance:
        e["alliance"] = alliance
        e["id"] = f"{alliance}_{element['id']}"
    e["shape"] = {"polygon": to_m(poly)}
    for key in ("height", "clearance", "z_base"):
        if key in e:
            e[key] = round(e[key] * IN, 4)
    if "profile_in" in e:
        profile = e.pop("profile_in")
        e["profile"] = {"along": "x", "reversed": red,
                        "points": [[round(u * IN, 4), round(z * IN, 4)] for u, z in profile]}
    if "levels_in" in e:
        e["levels"] = [round(v * IN, 4) for v in e.pop("levels_in")]
    return e


def build():
    elements = [convert(e) for e in SHARED]
    elements += [convert(e, "blue") for e in BLUE]
    elements += [convert(e, "red", red=True) for e in BLUE]
    return {
        "format_version": 1,
        "season": 2026,
        "game": "REBUILT",
        "build": "welded",
        "units": "m",
        "coordinates": "Origin at the blue alliance wall / scoring-table guardrail corner; +x toward red, "
                       "+y away from the scoring table, +z up (drawing sheet 11).",
        "size": {"length": round(L_IN * IN, 4), "width": round(W_IN * IN, 4)},
        "perimeter": {"wall_height": round(20.0 * IN, 4), "wall_thickness": 0.05},
        "symmetry": "rotational_180",
        "sources": {
            "manual": "rules/past/2026GameManual.pdf (TU22); 'pN' = page",
            "drawings": "cad/2026/2026-field-dimension-dwgs.pdf (FE-2026 Rev B); 'sheet N' = page",
            "notes": "docs/FIELD_2026_GEOMETRY.md",
        },
        "elements": elements,
    }


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(build(), indent=2) + "\n")
    print(f"Wrote {OUT} with {len(build()['elements'])} elements")
