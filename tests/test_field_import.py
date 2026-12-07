"""Field import from CAD (sim/glb.py, sim/field_import.py).

A tiny GLB is built here by hand, so the answers are known exactly: a carpet, a perimeter, a
solid box (blue), an arch you can drive under (red), and a low ramp. The 2026 test compares
an import of the real CAD with the hand-built 2026 field, when the GLB is on this computer.
"""

import json
import struct
from pathlib import Path

import numpy as np
import pytest

from sim.field import validate_field
from sim.field_import import blocked_map, import_field

ROOT = Path(__file__).resolve().parent.parent
L, W = 16.0, 8.0


def box(x0, y0, z0, x1, y1, z1):
    """12 triangles of a box, as an (n, 3) float array of corners."""
    c = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    tris = []
    for a, b, cc, d in faces:
        tris += [c[a], c[b], c[cc], c[a], c[cc], c[d]]
    return np.array(tris, dtype=np.float32)


def write_glb(path, parts):
    """parts: [(name, triangles, rgb)]. CAD style: field center at the origin, z up, red at -x."""
    doc = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}],
           "nodes": [{"name": "Field", "children": list(range(1, len(parts) + 1))}],
           "meshes": [], "accessors": [], "bufferViews": [], "materials": [], "buffers": []}
    binary = b""
    for i, (name, tris, rgb) in enumerate(parts):
        data = tris.astype(np.float32).tobytes()
        doc["bufferViews"].append({"buffer": 0, "byteOffset": len(binary), "byteLength": len(data)})
        doc["accessors"].append({"bufferView": i, "componentType": 5126, "count": len(tris), "type": "VEC3"})
        doc["materials"].append({"pbrMetallicRoughness": {"baseColorFactor": [*rgb, 1]}})
        doc["meshes"].append({"primitives": [{"attributes": {"POSITION": i}, "material": i}]})
        doc["nodes"].append({"name": name, "mesh": i})
        binary += data
    doc["buffers"].append({"byteLength": len(binary)})
    js = json.dumps(doc).encode()
    js += b" " * (-len(js) % 4)
    body = struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(binary), 0x004E4942) + binary
    Path(path).write_bytes(struct.pack("<III", 0x46546C67, 2, 12 + len(body)) + body)


@pytest.fixture
def tiny_field(tmp_path):
    gray, blue, red = (0.5, 0.5, 0.5), (0, 0, 1), (1, 0, 0)
    perimeter = np.concatenate([box(-8.05, -4.05, 0, -8.0, 4.05, 0.5), box(8.0, -4.05, 0, 8.05, 4.05, 0.5),
                                box(-8.05, -4.05, 0, 8.05, -4.0, 0.5), box(-8.05, 4.0, 0, 8.05, 4.05, 0.5)])
    # CAD +x is the BLUE end here, so the importer has to turn it 180 degrees.
    parts = [
        ("Carpet", box(-9, -5, -0.01, 9, 5, 0), gray),
        ("Perimeter Assy", perimeter, gray),
        ("Scoring Table", box(-1, 4.6, 0, 1, 5.5, 0.9), gray),  # CAD +y: after turning 180 it is at field y < 0
        ("GE-1: Blue Block", box(5.0, 1.0, 0, 6.0, 2.0, 1.2), blue),           # field x 2..3, y 2..3
        ("GE-2: Red Arch", np.concatenate([box(-5.0, -1.0, 0.6, -4.0, 1.0, 0.7),  # roof 0.6 m up
                                          box(-5.0, -1.0, 0, -4.9, -0.9, 0.7), box(-5.0, 0.9, 0, -4.9, 1.0, 0.7)]), red),
        ("GE-3: Ramp", box(-1.0, 2.0, 0, 1.0, 3.0, 0.15), gray),                 # field x 7..9, y 1..2
    ]
    path = tmp_path / "tiny.glb"
    write_glb(path, parts)
    return path


def test_tiny_field_import(tiny_field):
    field, report = import_field(tiny_field, season=2099, game="TEST", length=L, width=W)
    assert validate_field(field) == []
    assert any("turned 180" in n for n in report["notes"])
    assert any("OK (y = 0 side)" in n for n in report["notes"])
    by_name = {}
    for e in field["elements"]:
        by_name.setdefault(e["name"], []).append(e)
    block = by_name["Blue Block"][0]
    xs = [p[0] for p in block["shape"]["polygon"]]
    ys = [p[1] for p in block["shape"]["polygon"]]
    assert block["type"] == "obstacle" and block["alliance"] == "blue"
    assert (min(xs), max(xs), min(ys), max(ys)) == pytest.approx((2, 3, 2, 3), abs=0.05)
    assert block["height"] == pytest.approx(1.2, abs=0.01)
    roof = [e for e in by_name["Red Arch"] if e["type"] == "passage"]
    assert roof and roof[0]["clearance"] == pytest.approx(0.6, abs=0.01) and roof[0]["alliance"] == "red"
    assert sum(e["type"] == "obstacle" for e in by_name["Red Arch"]) == 2  # its two legs
    ramp = by_name["Ramp"][0]
    assert ramp["type"] == "bump" and ramp["height"] == pytest.approx(0.15, abs=0.01)
    assert "Perimeter Assy" not in by_name  # the perimeter is the field edge itself


GLB_2026 = ROOT / "cad/2026/field_2026.glb"


@pytest.mark.skipif(not GLB_2026.exists(), reason="2026 field GLB not on this computer (gitignored)")
def test_2026_import_matches_hand_built_field():
    """Kickoff rehearsal check: what blocks a 22 in robot in the import vs the hand-built file."""
    field, _ = import_field(GLB_2026, season=2026, game="REBUILT", length=16.541, width=8.0693)
    hand = json.loads((ROOT / "seasons/2026/field.json").read_text())
    a, b = blocked_map(hand, 0.56), blocked_map(field, 0.56)
    cell_m2 = 0.05 ** 2
    assert (a & ~b).sum() * cell_m2 < 0.3  # the import misses almost nothing the hand file blocks
    assert (a & b).sum() / a.sum() > 0.95
    trench = [e for e in field["elements"] if e["type"] == "passage" and "Trench" in e["name"]]
    assert trench and all(e["clearance"] == pytest.approx(0.5651, abs=0.005) for e in trench)


def test_review_file_decisions(tiny_field):
    from sim.field_import import apply_review

    field, _ = import_field(tiny_field, season=2099, game="TEST", length=L, width=W)
    checks = apply_review(field, {"assemblies": [
        {"match": "Blue Block", "merge": True, "name": "TOWER", "alliance": "opposite",
         "expect": {"x_len": 1.0, "height": 1.5, "from_wall": 2.0}},
        {"match": "Red Arch", "merge": "passage", "name": "ARCH", "clearance": 0.61, "expect": {"clearance": 0.6}},
        {"match": "Ramp", "drop": True},
        {"match": "Nothing like this", "drop": True},
    ], "add": [{"id": "z", "type": "zone", "name": "ZONE", "shape": {"polygon": [[0, 0], [1, 0], [1, 1]]}}]})
    assert validate_field(field) == []
    names = {e["name"] for e in field["elements"]}
    assert "Ramp" not in names and {"TOWER", "ARCH", "ZONE"} <= names
    tower = next(e for e in field["elements"] if e["name"] == "TOWER")
    assert tower["alliance"] == "red" and tower["review"] == "checked"  # blue end, opponent's element
    arch = [e for e in field["elements"] if e["name"] == "ARCH"]
    assert {e["type"] for e in arch} == {"passage", "obstacle"}  # legs stay obstacles, renamed
    assert next(e for e in arch if e["type"] == "passage")["clearance"] == 0.61
    assert any(c.startswith("OK") and "x_len" in c for c in checks)
    assert any(c.startswith("DIFF") and "height" in c for c in checks)  # 1.2 m vs 1.5 m
    assert any(c.startswith("OK") and "clearance" in c for c in checks)
    assert any("matched no CAD assembly" in c for c in checks)


def test_hanging_parts_never_block():
    """2025 CAGES hang on chains and swing aside (team experience): drawn, never a wall."""
    from sim.geometry import blocks_robot

    cage = {"type": "climb", "hanging": True, "z_base": 0.0794, "height": 0.689,
            "shape": {"polygon": [[0, 0], [0.2, 0], [0.2, 0.2]]}}
    assert not blocks_robot(cage, 0.9)
    assert blocks_robot({**cage, "hanging": False}, 0.9)
    bad = {"format_version": 1, "season": 1, "game": "x", "size": {"length": 16, "width": 8},
           "elements": [{"id": "t", "type": "bump", "height": 0.2, "tilt": {"axis": "z", "max_deg": 15},
                         "shape": {"polygon": [[1, 1], [2, 1], [2, 2]]}}]}
    assert any("tilt" in p for p in validate_field(bad))
