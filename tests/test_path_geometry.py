"""Hand-checkable tests for path sampling, headings, gray areas and collisions."""

import math

import pytest

from sim.geometry import clip_to_box, convex_hull, find_collisions, footprint, gray_areas, grow
from sim.path import sample_path, validate_plan, wrap_deg

IN = 0.0254


def wp(x, y, heading=None, stop=True, id_="w"):
    return {"id": id_, "x": x, "y": y, "stop": stop, "heading_deg": heading}


def straight(mode="normal"):
    return {"type": "straight", "speed_mode": mode, "control": None}


def test_straight_345_triangle_length():
    path = {"waypoints": [wp(1, 1), wp(4, 5)], "segments": [straight()]}
    r = sample_path(path)
    assert r["length_m"] == pytest.approx(5.0)
    assert r["samples"][-1]["s"] == pytest.approx(5.0)
    spacing = [b["s"] - a["s"] for a, b in zip(r["samples"], r["samples"][1:])]
    assert max(spacing) <= 0.02 + 1e-9


def test_curve_length_matches_numeric_integral():
    # Quadratic Bezier (0,0) -> control (1,2) -> (2,0). Length by fine numeric integration.
    path = {"waypoints": [wp(0, 0), wp(2, 0)],
            "segments": [{"type": "curve", "speed_mode": "normal", "control": [1, 2]}]}
    n, length = 100000, 0.0
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        p = lambda t: (2 * (1 - t) * t * 1 + t * t * 2, 2 * (1 - t) * t * 2)
        (xa, ya), (xb, yb) = p(t0), p(t1)
        length += math.hypot(xb - xa, yb - ya)
    assert sample_path(path)["length_m"] == pytest.approx(length, rel=1e-4)


def test_heading_turns_the_short_way():
    # 170 deg -> -170 deg should pass through 180, not through 0.
    path = {"waypoints": [wp(0, 0, 170), wp(2, 0, -170)], "segments": [straight()]}
    samples = sample_path(path)["samples"]
    middle = samples[len(samples) // 2]["heading_deg"]
    assert abs(wrap_deg(middle - 180)) < 1.0


def test_heading_point_in_the_middle_of_a_segment():
    path = {"waypoints": [wp(0, 0, 0), wp(4, 0)], "segments": [straight()],
            "heading_points": [{"id": "h", "segment": 0, "u": 0.5, "heading_deg": 90}]}
    samples = sample_path(path)["samples"]
    at = lambda s: min(samples, key=lambda p: abs(p["s"] - s))["heading_deg"]
    assert at(1.0) == pytest.approx(45, abs=0.5)
    assert at(2.0) == pytest.approx(90, abs=0.5)
    assert at(4.0) == pytest.approx(90, abs=0.5)  # holds the last heading


def test_grown_square_at_0_and_45_degrees():
    square = [(0, 0), (1, 0), (1, 1), (0, 1)]
    grown = grow(square, 0, 0.8, 0.6)  # robot 0.8 long (x), 0.6 wide (y)
    xs, ys = [p[0] for p in grown], [p[1] for p in grown]
    assert (min(xs), max(xs), min(ys), max(ys)) == pytest.approx((-0.4, 1.4, -0.3, 1.3))
    # A square robot turned 45 deg reaches half its diagonal: 0.5 * sqrt(2) for a 1 m robot.
    grown45 = grow(square, 45, 1.0, 1.0)
    assert max(p[0] for p in grown45) == pytest.approx(1 + math.sqrt(2) / 2)


def test_convex_hull_drops_inner_points():
    assert len(convex_hull([(0, 0), (2, 0), (2, 2), (0, 2), (1, 1)])) == 4


def _field(*elements):
    return {"size": {"length": 10.0, "width": 5.0}, "elements": list(elements)}


ROBOT = {"frame_length_in": 27, "frame_width_in": 27, "bumper_thickness_in": 3.25, "robot_height_in": 30}
SIZE = (27 + 6.5) * IN  # 0.8509 m


def test_wall_band_width_is_half_the_robot():
    g = gray_areas(_field(), ROBOT, 0)
    assert g["wall_reach"]["x"] == pytest.approx(SIZE / 2)
    g45 = gray_areas(_field(), ROBOT, 45)
    assert g45["wall_reach"]["x"] == pytest.approx(SIZE / 2 * math.sqrt(2))


def test_collisions_with_a_block_and_the_wall():
    block = {"id": "b", "name": "Block", "type": "obstacle", "shape": {"polygon": [[4, 2], [5, 2], [5, 3], [4, 3]]}}
    # Drive along y = 2.5 from x = 1 to x = 8: hits the block from x = 4 - SIZE/2 to 5 + SIZE/2.
    path = {"waypoints": [wp(1, 2.5, 0), wp(8, 2.5)], "segments": [straight()]}
    samples = sample_path(path)["samples"]
    hits = find_collisions(_field(block), ROBOT, samples)
    assert [h["element"] for h in hits] == ["Block"]
    assert hits[0]["s_start"] == pytest.approx(4 - SIZE / 2 - 1, abs=0.03)
    assert hits[0]["s_end"] == pytest.approx(5 + SIZE / 2 - 1, abs=0.03)
    # Too close to the wall: center 0.3 m from y = 0, robot reaches 0.425 m.
    wall_path = {"waypoints": [wp(2, 0.3, 0), wp(3, 0.3)], "segments": [straight()]}
    assert find_collisions(_field(), ROBOT, sample_path(wall_path)["samples"])[0]["element"] == "field wall"


def test_short_robot_fits_under_a_passage_tall_robot_does_not():
    trench = {"id": "t", "name": "Trench", "type": "passage", "clearance": 22.25 * IN,
              "shape": {"polygon": [[4, 2], [5, 2], [5, 3], [4, 3]]}}
    path = {"waypoints": [wp(1, 2.5, 0), wp(8, 2.5)], "segments": [straight()]}
    samples = sample_path(path)["samples"]
    hits = find_collisions(_field(trench), ROBOT, samples)
    assert hits[0]["reason"] == "too_tall" and hits[0]["clearance_m"] == pytest.approx(22.25 * IN)
    assert not find_collisions(_field(trench), {**ROBOT, "robot_height_in": 22}, samples)
    assert len(gray_areas(_field(trench), {**ROBOT, "robot_height_in": 22}, 0)["polygons"]) == 0


def test_footprint_turns_with_heading():
    corners = footprint(0, 0, 90, 2.0, 1.0)  # facing +y: long side along y
    assert max(c[1] for c in corners) == pytest.approx(1.0)
    assert max(c[0] for c in corners) == pytest.approx(0.5)


def test_plan_validation():
    good = {"format_version": 1, "name": "Auto 1", "paths": [
        {"waypoints": [wp(0, 0), wp(1, 1)], "segments": [straight()], "heading_points": []}], "zones": []}
    assert validate_plan(good) == []
    bad = {**good, "name": "../etc/passwd"}
    assert validate_plan(bad)
    missing = {**good, "paths": [{"waypoints": [wp(0, 0), wp(1, 1)], "segments": []}]}
    assert validate_plan(missing)


def test_clip_to_box():
    # A 2 x 2 square centered on the box corner keeps one quarter.
    clipped = clip_to_box([(-1, -1), (1, -1), (1, 1), (-1, 1)], 0, 0, 10, 10)
    xs, ys = [p[0] for p in clipped], [p[1] for p in clipped]
    assert (min(xs), max(xs), min(ys), max(ys)) == pytest.approx((0, 1, 0, 1))
    assert clip_to_box([(20, 20), (21, 20), (21, 21)], 0, 0, 10, 10) == []


def test_gray_areas_stay_on_the_field():
    block = {"id": "b", "name": "Block", "type": "obstacle", "shape": {"polygon": [[0, 0], [1, 0], [1, 1], [0, 1]]}}
    g = gray_areas(_field(block), ROBOT, 30)
    for x, y in g["polygons"][0]["polygon"]:
        assert 0 <= x <= 10 and 0 <= y <= 5


def test_default_robot_drives_under_the_2026_trench():
    """Team request (2026-12-06): the TRENCH must not count as a wall for the default robot.
    Only the solid TRENCH posts block it; the arms overhead let it through."""
    import json
    from pathlib import Path

    from sim.drivetrain import resolve_robot

    field = json.loads((Path(__file__).resolve().parent.parent / "seasons/2026/field.json").read_text())
    names = {p["name"] for p in gray_areas(field, resolve_robot({}), 0)["polygons"]}
    assert not any("TRENCH arm" in n for n in names)
    assert any("TRENCH post" in n for n in names)
    # Driving straight under the scoring-table TRENCH (y = 0.64 m, between the wall and the post).
    path = {"waypoints": [wp(2.0, 0.64, 0), wp(7.0, 0.64)], "segments": [straight()]}
    assert find_collisions(field, resolve_robot({}), sample_path(path)["samples"]) == []
