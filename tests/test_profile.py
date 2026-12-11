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
# The hand calculations here are about the motion profile, so they use an ideal battery: 12 V,
# no resistance, no drag current, no supply limit, the old 90% top-speed factor and 0.9 efficiency. With these
# the battery model gives exactly the straight-line motor curve the hand calculations used.
# The battery's own effect is tested in tests/test_battery.py and test_profile_battery_*.
IDEAL = {"battery_voltage_v": 12.0, "battery_resistance_ohm": 0.0, "wiring_resistance_ohm": 0.0,
         "other_loads_a": 0.0, "drive_drag_current_a": 0.0, "supply_current_limit_a": 0,
         "speed_efficiency": 0.9, "drivetrain_efficiency": 0.9}
NO_SAG = {**IDEAL, "motor_mode": "trapezoidal", "drive_ratio": 6.03}  # match the Phase 3 hand calculation


def wp(x, y, stop=True, heading=None):
    return {"id": f"w{x}{y}", "x": x, "y": y, "stop": stop, "heading_deg": heading}


def seg(kind="straight", mode="max", control=None):
    return {"type": kind, "speed_mode": mode, "control": control}


CORNER_CUT = load_parts()["defaults"]["motion"]["corner_cut_m"]


def run(path, settings=None, field=None, zones=None, spacing=0.02):
    sampled = sample_path(path, spacing, corner_cut=CORNER_CUT)
    result = simulate_path(sampled, path, {**IDEAL, **(settings or {})}, field, zones)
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
    model = build_model(IDEAL)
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
    # (docs/VALIDATION.md, Phase 5 review, case b). Phase 6 changed braking (motor friction now
    # helps: 82 x kt instead of 78 x kt at 80 A, divided by efficiency); the physics-expert redid
    # the hand calculation with that braking: 2.3887 s (docs/VALIDATION.md, Phase 6.2 review).
    path = {"waypoints": [wp(1, 1), wp(4, 1, stop=False), wp(4, 4)], "segments": [seg(), seg()]}
    result, samples = run(path)
    model = build_model(IDEAL)
    on_arc = [s for s in samples if s["k"] > 0]
    assert on_arc and max(s["k"] for s in on_arc) == pytest.approx(1 / 0.15, rel=0.01)
    assert max(s["v"] for s in on_arc) == pytest.approx(math.sqrt(model.a_grip * 0.15), rel=0.02)
    assert result["time_s"] == pytest.approx(2.3887, rel=0.005)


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
    model = build_model(IDEAL)
    assert turning["time_s"] >= plain["time_s"] + 0.9 * turn_time(math.pi, model)


def test_quick_turn_slows_a_short_drive():
    path = {"waypoints": [wp(1, 1, heading=0), wp(1.4, 1, heading=180)], "segments": [seg()]}
    result, _ = run(path)
    assert result["time_s"] >= turn_time(math.pi, build_model(IDEAL)) - 1e-6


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
    model = build_model(IDEAL)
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
    assert result["top_speed_reached_m_s"] == pytest.approx(0.5 * build_model(IDEAL).top_speed, rel=1e-6)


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
    assert max(s["v"] for s in samples if 5.5 < s["x"] < 7.5) <= 0.5 * build_model(IDEAL).top_speed + 1e-9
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


# ---------- Phase 6: the battery in the profile (default battery settings) ----------

def test_profile_battery_cruise_by_hand():
    # Cruising at top speed every drive motor only covers its losses: 2 A free + 10 A drag.
    # Battery: 4 x 12 A + 3 A other loads = 51 A; 12.5 V - 51 A x 0.020 ohm = 11.48 V.
    # Top speed: full bus on the motor, V = 12 A x R + ke x omega
    #   omega = (11.48 - 12 x 0.024845) / 0.019675 = 568.3 rad/s, i.e. 93.6% of 607.4 rad/s.
    from sim.drivetrain import resolve_robot
    robot = resolve_robot({})
    path = {"waypoints": [wp(1, 1), wp(15, 1)], "segments": [seg()]}
    sampled = sample_path(path, 0.02, corner_cut=CORNER_CUT)
    result = simulate_path(sampled, path, {}, None, None)
    # Top speed is approached gradually; take the samples within 0.05% of it, before braking.
    top_reached = result["top_speed_reached_m_s"]
    samples = sampled["samples"]
    cruising = [s for s, nxt in zip(samples, samples[1:])
                if s["phase"] != "brake" and nxt["phase"] != "brake" and s["v"] > 0.9995 * top_reached]
    assert cruising, "a 14 m path gets close to top speed"
    assert all(s["bus_v"] == pytest.approx(11.48, abs=0.02) for s in cruising)
    assert all(s["current_a"] == pytest.approx(51.0, abs=1.0) for s in cruising)
    assert top_reached > 0.995 * result["model"]["top_speed_m_s"]
    r = 12 / 483
    ke = (12 - 2 * r) / (5800 * 2 * math.pi / 60)
    omega = (11.48 - 12 * r) / ke
    top = omega / robot["drive_ratio"] * robot["wheel_diameter_in"] * 0.0254 / 2
    assert result["model"]["top_speed_m_s"] == pytest.approx(top, rel=1e-4)
    # Energy while cruising = 11.48 V x 51 A x cruise time.
    battery = result["battery"]
    assert battery["energy_wh"] > 0
    assert battery["min_bus_v"] < 11.48 and battery["peak_current_a"] > 51
    assert not battery["brownout"]


def test_profile_battery_sag_slows_the_robot():
    path = {"waypoints": [wp(1, 1), wp(6, 1)], "segments": [seg()]}
    strong, _ = run(path, {"speed_efficiency": 1.0})  # ideal battery, no drag
    weak, _ = run(path, {"speed_efficiency": 1.0, "battery_resistance_ohm": 0.015, "wiring_resistance_ohm": 0.005})
    assert weak["time_s"] > strong["time_s"]
    assert weak["battery"]["min_bus_v"] < 12.0 == pytest.approx(strong["battery"]["min_bus_v"])


def test_profile_flags_brownout():
    # An old battery with bad wiring: 0.06 ohm. Mid-sprint the motors pull 200+ A -> under 6.75 V.
    path = {"waypoints": [wp(1, 1), wp(8, 1)], "segments": [seg()]}
    sampled = sample_path(path, 0.02, corner_cut=CORNER_CUT)
    result = simulate_path(sampled, path, {"battery_resistance_ohm": 0.05, "wiring_resistance_ohm": 0.01,
                                          "supply_current_limit_a": 0}, None, None)
    assert result["battery"]["brownout"]
    assert result["battery"]["full_throttle_min_bus_v"] < 6.75


def test_supply_lower_limit_kicks_in_after_its_time():
    # Supply limit 30 A per motor with a lower limit of 20 A: after 0.3 s of being limited the
    # limit drops, so the sprint gets slower than with the lower limit turned off (time 0).
    path = {"waypoints": [wp(1, 1), wp(9, 1)], "segments": [seg()]}
    base = {"supply_current_limit_a": 30, "supply_lower_limit_a": 20}
    sampled = sample_path(path, 0.02, corner_cut=CORNER_CUT)
    off = simulate_path(sampled, path, {**base, "supply_lower_time_s": 0}, None, None)["time_s"]
    sampled = sample_path(path, 0.02, corner_cut=CORNER_CUT)
    on = simulate_path(sampled, path, {**base, "supply_lower_time_s": 0.3}, None, None)["time_s"]
    assert on > off + 0.01
    # The default 70 A limit is never reached, so the lower limit changes nothing.
    sampled = sample_path(path, 0.02, corner_cut=CORNER_CUT)
    default = simulate_path(sampled, path, {}, None, None)["time_s"]
    sampled = sample_path(path, 0.02, corner_cut=CORNER_CUT)
    assert simulate_path(sampled, path, {"supply_lower_time_s": 0}, None, None)["time_s"] == pytest.approx(default, rel=1e-9)


def test_full_throttle_is_the_worst_case():
    # Following the profile, the front wheels slip as weight shifts back, so the motors use less
    # than they could. A driver at full stick runs every motor at its limit anyway: the reviewer's
    # hand calculation gives about 6.84 V and 283 A for the default robot near 1.7-2.2 m/s.
    path = {"waypoints": [wp(1, 1), wp(8, 1)], "segments": [seg()]}
    sampled = sample_path(path, 0.02, corner_cut=CORNER_CUT)
    battery = simulate_path(sampled, path, {"drivetrain_efficiency": 0.9}, None, None)["battery"]
    assert battery["full_throttle_min_bus_v"] < battery["min_bus_v"]
    assert battery["full_throttle_min_bus_v"] == pytest.approx(6.84, abs=0.1)
    assert battery["full_throttle_peak_current_a"] == pytest.approx(283, abs=6)
    assert 1.5 < battery["full_throttle_min_at_m_s"] < 2.4


def test_energy_counts_battery_losses_and_regen_separately():
    path = {"waypoints": [wp(1, 1), wp(8, 1)], "segments": [seg()]}
    sampled = sample_path(path, 0.02, corner_cut=CORNER_CUT)
    battery = simulate_path(sampled, path, {}, None, None)["battery"]
    samples = sampled["samples"]
    # Energy = resting voltage x current over time (trapezoid), drawn and regen apart.
    used = sum(12.5 * (max(p["current_a"], 0) + max(q["current_a"], 0)) / 2 * (q["t"] - p["t"])
               for p, q in zip(samples, samples[1:])) / 3600
    assert battery["energy_wh"] == pytest.approx(used, rel=1e-6)
    assert battery["regen_wh"] >= 0


def test_profile_battery_regen_peak():
    # A 6 m sprint and stop with the default robot: the battery voltage peaks as hard braking
    # starts, near the physics review's hand calculation (14.43 V braking at 0.83 g from 4.09 m/s,
    # tests/test_battery.py::test_regen_peak_hand_calc). This sprint is a bit faster (4.67 m/s),
    # so a bit higher: 14.70 V. An upper bound for a real robot (see sim/battery.py).
    path = {"waypoints": [wp(1, 1), wp(7, 1)], "segments": [seg()]}
    sampled = sample_path(path, 0.02, corner_cut=CORNER_CUT)
    simulate_path(sampled, path, {}, None, None)
    peak = max(sampled["samples"], key=lambda s: s["bus_v"])
    assert peak["phase"] == "brake"
    assert 14.0 < peak["bus_v"] < 15.0


def test_straight_between_two_rounded_corners_is_straight():
    # Found by the Phase 6.5 ux-review: a U path (up 5 m, across 4 m, down 5 m, Reach corners).
    # The 4 m straight between the two rounded corners used to get the arc's curvature
    # (1 / 0.15 m = 6.67 1/m) and the robot crawled along it at 1.26 m/s.
    # Length by hand: 14 m of lines, each 90 degree corner cuts 2 x 0.15 m and adds a
    # quarter circle of radius 0.15 m: 14 - 2 x 0.30 + 2 x (pi / 2) x 0.15 = 13.871 m.
    path = {"waypoints": [wp(2, 1.5), wp(2, 6.5, stop=False), wp(6, 6.5, stop=False), wp(6, 1.5)],
            "segments": [seg(), seg(), seg()]}
    result, samples = run(path)
    assert samples[-1]["s"] == pytest.approx(14 - 4 * CORNER_CUT + math.pi * CORNER_CUT, abs=1e-3)
    middle = [s for s in samples if abs(s["y"] - 6.5) < 1e-9 and 2 + CORNER_CUT < s["x"] < 6 - CORNER_CUT]
    assert middle and all(s["k"] == 0 for s in middle)
    assert max(s["k"] for s in samples) == pytest.approx(1 / CORNER_CUT)  # the corners are still arcs
    assert max(s["v"] for s in middle) > 3.5  # the robot speeds up on the straight


# ---------- Loops that continue: N laps, then the exit (plan format 2) ----------

def test_cycle_with_exit_is_its_legs_added_up():
    # Out 5 m and back, Stop at both ends, 2 laps, then 3 m up to (1, 4) and stop:
    # four 5 m stop-to-stop drives (1.726 s each, test_five_meter_stop_to_stop_by_hand)
    # plus one 3 m stop-to-stop drive. The robot is at rest at every Stop, so the legs add up.
    from sim.path import expand_cycle, validate_plan

    loop = {"waypoints": [wp(1, 1), wp(6, 1), wp(1, 4)], "segments": [seg(), seg(), seg()],
            "heading_points": [{"id": "h0", "segment": 0, "u": 0.5, "heading_deg": 90},
                               {"id": "h2", "segment": 2, "u": 0.5, "heading_deg": 45}],
            "cycle": {"repeat": 2, "loop_points": 2}}
    assert validate_plan({"format_version": 2, "name": "c", "paths": [loop]}) == []
    flat = expand_cycle(loop)
    # laps: (1,1) -> (6,1) -> (1,1), twice; exit: (1,1) -> (1,4)
    assert [(w["x"], w["y"]) for w in flat["waypoints"]] == [(1, 1), (6, 1), (1, 1), (6, 1), (1, 1), (1, 4)]
    assert len(flat["segments"]) == 5 and flat["segment_lap"] == [0, 0, 1, 1, 2]
    assert sorted(h["segment"] for h in flat["heading_points"]) == [0, 2, 4]  # loop key per lap, exit key once
    three, _ = run({"waypoints": [wp(1, 1), wp(1, 4)], "segments": [seg()]})
    result, samples = run(flat)
    assert three["time_s"] == pytest.approx(1.28, abs=0.05)  # sanity: shorter than the 5 m drive
    assert result["time_s"] == pytest.approx(4 * 1.726 + three["time_s"], rel=0.01)
    assert (samples[-1]["x"], samples[-1]["y"]) == pytest.approx((1, 4))


def test_cycle_loop_points_rules():
    from sim.path import upgrade_plan, validate_plan

    def problems(cycle, version=2):
        path = {"waypoints": [wp(1, 1), wp(6, 1), wp(1, 4)], "segments": [seg(), seg(), seg()], "cycle": cycle}
        return validate_plan({"format_version": version, "name": "c", "paths": [path]})

    assert not problems({"repeat": 2, "loop_points": 2}) and not problems({"repeat": 2, "loop_points": 3})
    for bad in (1, 4, 2.5, True, None):
        assert problems({"repeat": 2, "loop_points": bad}), bad
    assert problems({"repeat": 2})  # version 2 must say which points are the loop
    assert not problems({"repeat": 2}, version=1)  # version 1: the whole path is the loop
    old = {"format_version": 1, "name": "c", "paths": [
        {"waypoints": [wp(1, 1), wp(6, 1)], "segments": [seg(), seg()], "cycle": {"repeat": 3}}]}
    new = upgrade_plan(old)
    assert new["format_version"] == 2 and new["paths"][0]["cycle"] == {"repeat": 3, "loop_points": 2}
    assert validate_plan(new) == [] and "loop_points" not in old["paths"][0]["cycle"]  # a copy


def test_segment_ends_follow_the_cycle_rule():
    from sim.path import segment_ends

    path = {"waypoints": [wp(1, 1), wp(6, 1), wp(6, 4), wp(1, 4), wp(1, 6)], "segments": [seg()] * 5,
            "cycle": {"repeat": 2, "loop_points": 3}}
    # loop 0->1, 1->2, 2->0; exit 0->3, 3->4
    assert [segment_ends(path, j) for j in range(5)] == [(0, 1), (1, 2), (2, 0), (0, 3), (3, 4)]
    plain = {"waypoints": [wp(1, 1), wp(6, 1)], "segments": [seg()]}
    assert segment_ends(plain, 0) == (0, 1)
