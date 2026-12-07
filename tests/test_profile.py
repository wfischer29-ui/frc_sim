"""Phase 5 motion profile: hand calculations and the checks from the physics-validation skill."""

import json
import math
from pathlib import Path

import pytest

from sim.drivetrain import compute_limits
from sim.path import sample_path
from sim.parts import load_parts
from sim.path import segment_points
from sim.profile import build_model, curvatures, simulate_path, solve_profile, turn_time

FIELD = json.loads((Path(__file__).resolve().parent.parent / "seasons/2026/field.json").read_text())
NO_SAG = {"motor_mode": "trapezoidal", "drive_ratio": 6.03}  # match the Phase 3 hand calculation


def wp(x, y, stop=True, heading=None):
    return {"id": f"w{x}{y}", "x": x, "y": y, "stop": stop, "heading_deg": heading}


def seg(kind="straight", mode="max", control=None):
    return {"type": kind, "speed_mode": mode, "control": control}


CORNER_CUT = load_parts()["defaults"]["motion"]["corner_cut_m"]


def run(path, settings=None, field=None, zones=None, spacing=0.02):
    sampled = sample_path(path, spacing, corner_cut=CORNER_CUT)
    result = simulate_path(sampled, path, settings or {}, field, zones)
    return result, sampled["samples"]


def straight_profile(length, cap, accel, brake, ds=0.01):
    n = round(length / ds) + 1
    s = [i * ds for i in range(n)]
    caps = [cap] * n
    caps[0] = caps[-1] = 0.0
    return solve_profile(s, caps, lambda v: accel, lambda v: brake, {"k": [0.0] * n, "a_grip": 1e9})


def test_trapezoid_by_hand():
    # a = 2, brake = 3, cap 4 m/s over 20 m:
    #   speeding up: 4^2 / (2*2) = 4 m in 2 s; braking: 16 / 6 = 2.667 m in 1.333 s;
    #   cruise: 13.333 m at 4 m/s = 3.333 s; total 6.667 s.
    r = straight_profile(20, 4, 2, 3)
    assert r["t"][-1] == pytest.approx(6.667, rel=0.01)
    assert max(r["v"]) == pytest.approx(4.0)


def test_triangle_by_hand():
    # 4 m with a = b = 2 and no cap reached: peak sqrt(2 * 2 * 2) = 2.828 m/s at 2 m, total 2.828 s.
    r = straight_profile(4, 10, 2, 2)
    assert max(r["v"]) == pytest.approx(math.sqrt(8), rel=0.01)
    assert r["t"][-1] == pytest.approx(2 * math.sqrt(2), rel=0.01)
    assert r["phase"][50] == "accel" and r["phase"][-50] == "brake"


def test_circle_curvature_and_speed():
    # Points on a 2 m radius circle: curvature 0.5 /m, cap sqrt(a_grip * 2).
    samples = [{"x": 2 * math.cos(a / 100), "y": 2 * math.sin(a / 100), "s": 2 * a / 100, "segment": 0} for a in range(300)]
    k = curvatures(samples)
    assert k[150] == pytest.approx(0.5, rel=0.01)
    model = build_model({})
    assert math.sqrt(model.a_grip / k[150]) == pytest.approx(math.sqrt(model.a_grip * 2), rel=0.01)


def test_stop_vs_reach():
    reach = {"waypoints": [wp(1, 1), wp(4, 1, stop=False), wp(7, 1)], "segments": [seg(), seg()]}
    stop = {**reach, "waypoints": [wp(1, 1), wp(4, 1, stop=True), wp(7, 1)]}
    r_reach, s_reach = run(reach)
    r_stop, s_stop = run(stop)
    middle = len(s_reach) // 2
    assert s_stop[middle]["v"] == pytest.approx(0.0, abs=1e-9)
    assert s_reach[middle]["v"] > 3.0  # rolls through at speed
    assert r_stop["time_s"] > r_reach["time_s"]


def test_rounded_corner_by_hand():
    # 90 degree Reach corner, corner cut 0.15 m -> an arc of radius 0.15 / tan(45 deg) = 0.15 m,
    # driven at sqrt(a_grip * 0.15) = 1.258 m/s. The physics-expert's independent hand
    # calculation of the whole 3 m + 3 m path (FOC default robot): 2.4503 s
    # (docs/VALIDATION.md, Phase 5 review, case b; it used braking with efficiency, as before
    # the braking fix, so allow 2%).
    path = {"waypoints": [wp(1, 1), wp(4, 1, stop=False), wp(4, 4)], "segments": [seg(), seg()]}
    result, samples = run(path)
    model = build_model({})
    on_arc = [s for s in samples if s["k"] > 0]
    assert on_arc and max(s["k"] for s in on_arc) == pytest.approx(1 / 0.15, rel=0.01)
    assert max(s["v"] for s in on_arc) == pytest.approx(math.sqrt(model.a_grip * 0.15), rel=0.02)
    assert result["time_s"] == pytest.approx(2.4503, rel=0.02)


def test_exact_bezier_curvature():
    # 2 m Bezier with its control point at (1, c): sharpest curvature is c (at the middle).
    for c in (2.0, 6.0, 12.0):
        pts = segment_points({"x": 0, "y": 0}, {"x": 2, "y": 0}, {"type": "curve", "control": [1, c]})
        assert max(p[2] for p in pts) == pytest.approx(c, rel=1e-6)


def test_five_meter_stop_to_stop_by_hand():
    # physics-expert case (a): 1.7598 s with braking force x efficiency; braking is now helped by
    # gearbox friction (force / efficiency), which the reviewer estimated at 1.726 s.
    path = {"waypoints": [wp(1, 1), wp(6, 1)], "segments": [seg()]}
    result, _ = run(path)
    assert result["time_s"] == pytest.approx(1.726, rel=0.01)


def test_turn_in_place_takes_turning_time():
    # Heading 0 -> 180 within 1 cm: the robot has to pause and turn. A trapezoid turn of pi rad:
    # turn_time is 2 sqrt(pi / alpha) or pi / w + w / alpha (hand formula in turn_time).
    straight = {"waypoints": [wp(1, 1, heading=0), wp(3, 1)], "segments": [seg()]}
    turn = {**straight, "heading_points": [{"id": "h", "segment": 0, "u": 0.005, "heading_deg": 180}]}
    plain, _ = run(straight)
    turning, _ = run(turn)
    model = build_model({})
    assert turning["time_s"] >= plain["time_s"] + 0.9 * turn_time(math.pi, model)


def test_quick_turn_slows_a_short_drive():
    path = {"waypoints": [wp(1, 1, heading=0), wp(1.4, 1, heading=180)], "segments": [seg()]}
    result, _ = run(path)
    assert result["time_s"] >= turn_time(math.pi, build_model({})) - 1e-6


def test_one_sample_path_takes_time():
    # 1 cm: speed up half way, brake half way: t = 2 sqrt(d / a) (reviewer: 0.076 s with a = 6.88).
    path = {"waypoints": [wp(1, 1), wp(1.01, 1)], "segments": [seg()]}
    result, _ = run(path)
    assert result["time_s"] > 0.05


def test_spinning_is_never_faster():
    straight = {"waypoints": [wp(1, 1, heading=0), wp(6, 1)], "segments": [seg()]}
    spinning = {"waypoints": [wp(1, 1, heading=0), wp(6, 1, heading=180)], "segments": [seg()]}
    # Hand check of the cap: turning 180 deg over 5 m = 0.628 rad/m; module 0.459 m from center
    # (10.75 in each way, 0.386 m); v <= v_top / (1 + 0.628 * 0.386) = 3.706 m/s.
    r1, _ = run(straight)
    r2, s2 = run(spinning)
    assert r2["time_s"] > r1["time_s"]
    model = build_model({})
    mid = s2[len(s2) // 2]
    # module 0.386 m from the center: 27 / 2 - 2.75 = 10.75 in each way.
    expected = model.top_speed / (1 + math.pi / 5 * math.hypot(10.75, 10.75) * 0.0254)
    assert mid["v"] == pytest.approx(expected, rel=0.01)


def test_matches_the_phase3_sprint():
    # The first 5 m of a long straight should take the Phase 3 "5 m sprint" time.
    path = {"waypoints": [wp(0.6, 1), wp(15.6, 1)], "segments": [seg()]}
    _, samples = run(path, NO_SAG)
    at5 = min(samples, key=lambda s: abs(s["s"] - 5.0))
    assert at5["t"] == pytest.approx(compute_limits(NO_SAG)["sprint_5m_s"], rel=0.01)


def test_result_does_not_depend_on_sample_spacing():
    path = {"waypoints": [wp(1, 1), wp(5, 1, stop=False), wp(9, 4)],
            "segments": [seg(), seg("curve", control=[8, 0.5])]}
    fine, _ = run(path, spacing=0.01)
    normal, _ = run(path, spacing=0.02)
    assert normal["time_s"] == pytest.approx(fine["time_s"], rel=0.005)


def test_speed_modes_cap_speed():
    path = {"waypoints": [wp(1, 1), wp(15, 1)], "segments": [seg(mode="slow")]}
    result, _ = run(path)
    assert result["top_speed_reached_m_s"] == pytest.approx(0.5 * build_model({}).top_speed, rel=1e-6)


def test_bump_slows_the_robot():
    # Straight across the blue scoring-table BUMP (x 4.06-5.19 m, y 1.58-3.44 m).
    path = {"waypoints": [wp(1.0, 2.5, heading=0), wp(8.0, 2.5)], "segments": [seg()]}
    result, samples = run(path, field=FIELD)
    on_bump = [s for s in samples if 4.3 < s["x"] < 4.9]
    assert max(s["v"] for s in on_bump) <= 2.0 + 1e-9
    flat, _ = run(path)
    assert result["time_s"] > flat["time_s"]


def test_defense_zone_caps_speed_and_adds_delay():
    path = {"waypoints": [wp(1, 1), wp(12, 1)], "segments": [seg()]}
    zone = {"id": "z", "type": "defense", "polygon": [[5, 0], [8, 0], [8, 2], [5, 2]],
            "speed_cap_fraction": 0.5, "delay_s": 1.5}
    free, _ = run(path)
    defended, samples = run(path, zones=[zone])
    assert max(s["v"] for s in samples if 5.5 < s["x"] < 7.5) <= 0.5 * build_model({}).top_speed + 1e-9
    assert defended["zone_delay_s"] == 1.5
    assert defended["time_s"] > free["time_s"] + 1.5


def test_heavier_is_never_faster():
    path = {"waypoints": [wp(1, 1), wp(9, 1)], "segments": [seg()]}
    light, _ = run(path, {"robot_weight_lb": 90})
    heavy, _ = run(path, {"robot_weight_lb": 125})
    assert heavy["time_s"] >= light["time_s"]


def test_starts_and_ends_at_rest():
    path = {"waypoints": [wp(1, 1), wp(3, 2)], "segments": [seg()]}
    _, samples = run(path)
    assert samples[0]["v"] == 0 and samples[-1]["v"] == 0


def test_cycle_is_its_legs_added_up():
    # Out 5 m and back, Stop at both ends, 3 laps = six 5 m stop-to-stop drives of 1.726 s each
    # (test_five_meter_stop_to_stop_by_hand): 10.36 s.
    from sim.path import expand_cycle, validate_plan

    loop = {"waypoints": [wp(1, 1), wp(6, 1)], "segments": [seg(), seg()], "cycle": {"repeat": 3}}
    assert validate_plan({"format_version": 1, "name": "c", "paths": [loop]}) == []
    flat = expand_cycle(loop)
    assert len(flat["waypoints"]) == 7 and len(flat["segments"]) == 6 and "cycle" not in flat
    assert (flat["waypoints"][-1]["x"], flat["waypoints"][-1]["y"]) == (1, 1)
    result, samples = run(flat)
    assert result["time_s"] == pytest.approx(6 * 1.726, rel=0.01)
    assert samples[-1]["x"] == pytest.approx(1)


def test_cycle_rules():
    from sim.path import validate_plan

    def problems(path):
        return validate_plan({"format_version": 1, "name": "c", "paths": [path]})

    open_path = {"waypoints": [wp(1, 1), wp(6, 1)], "segments": [seg()]}
    assert problems({**open_path, "cycle": {"repeat": 2}})  # no segment back to the start
    closed = {**open_path, "segments": [seg(), seg()]}
    assert problems({**closed, "cycle": {"repeat": 0}}) and problems({**closed, "cycle": {"repeat": 21}})
    assert problems({**closed, "cycle": {"repeat": 2.5}})
