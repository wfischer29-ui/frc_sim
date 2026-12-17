"""Actions and other pauses in the timeline: hand calculations (auto mode, step 2)."""

import math

import pytest
from fastapi.testclient import TestClient

from server.app import app
from sim.path import action_problems, expand_cycle, sample_path, stop_for_actions, validate_plan
from sim.profile import build_model, simulate_path, turn_time

client = TestClient(app)
IDLE_A, REST_V = 3.0, 12.5  # parts/defaults.json: other_loads_a, battery_voltage_v


def act(kind="score", seconds=2.0, **extra):
    return {"id": f"{kind}{seconds}", "kind": kind, "seconds": seconds, **extra}


def wp(x, y=1.0, stop=True, actions=None):
    return {"id": f"w{x}{y}", "x": x, "y": y, "stop": stop, "heading_deg": None, **({"actions": actions} if actions else {})}


def path(*waypoints, **extra):
    n = len(waypoints) if "cycle" in extra else len(waypoints) - 1
    return {"waypoints": list(waypoints), "segments": [{"type": "straight", "speed_mode": "max", "control": None}] * n, **extra}


def run(p, zones=None):
    driven = expand_cycle(stop_for_actions(p))
    sampled = sample_path(driven, 0.02, corner_cut=0.15)
    return simulate_path(sampled, driven, {}, None, zones), sampled["samples"]


def test_actions_add_exactly_their_seconds():
    plain, _ = run(path(wp(1), wp(6)))
    busy, samples = run(path(wp(1, actions=[act("score", 2)]), wp(6, actions=[act("pickup", 3)])))
    assert busy["time_s"] == pytest.approx(plain["time_s"] + 5, abs=1e-9)
    assert busy["action_time_s"] == pytest.approx(5)
    first, last = busy["pauses"]
    assert (first["t_start"], first["t_end"]) == (0.0, 2.0)
    assert last["t_start"] == pytest.approx(plain["time_s"] + 2) and last["t_end"] == pytest.approx(samples[-1]["t"])


def test_waiting_uses_only_the_electronics():
    # 12.5 V x 3 A x 5 s = 187.5 J = 0.0521 Wh on top of the drive.
    plain, _ = run(path(wp(1), wp(6)))
    busy, samples = run(path(wp(1, actions=[act("score", 2)]), wp(6, actions=[act("pickup", 3)])))
    extra = busy["battery"]["energy_wh"] - plain["battery"]["energy_wh"]
    assert extra == pytest.approx(REST_V * IDLE_A * 5 / 3600, abs=2e-4)
    still = [s for s in samples if s["phase"] == "pause"]
    assert still and all(s["v"] == 0 and s["current_a"] == pytest.approx(IDLE_A, abs=1e-6) for s in still)


def test_two_actions_at_one_point_happen_in_order():
    result, _ = run(path(wp(1), wp(3, actions=[act("pickup", 1), act("score", 2)]), wp(6)))
    a, b = result["pauses"]
    assert [p["action"]["kind"] for p in (a, b)] == ["pickup", "score"]
    assert b["t_start"] == pytest.approx(a["t_end"]) and b["t_end"] - a["t_start"] == pytest.approx(3)
    assert a["waypoint"] == 1 and a["x"] == pytest.approx(3, abs=0.02)


def test_an_action_makes_a_reach_point_stop():
    _, samples = run(path(wp(1), wp(3, stop=False, actions=[act()]), wp(6)))
    assert min(s["v"] for s in samples if abs(s["x"] - 3) < 0.011) == 0


def test_loop_actions_happen_every_lap():
    # 3 laps. The far point: 3 times. The first point: after each lap, and before lap 1 unless at_start is false.
    def count(first, far):
        result, samples = run(path(wp(1, actions=[first]), wp(4, actions=[far]), cycle={"repeat": 3, "loop_points": 2}))
        assert samples[-1]["t"] == pytest.approx(result["time_s"])
        kinds = [p["action"]["kind"] for p in result["pauses"]]
        return kinds.count("score"), kinds.count("pickup")
    assert count(act("score", 1), act("pickup", 1)) == (4, 3)
    assert count(act("score", 1, at_start=False), act("pickup", 1)) == (3, 3)


def test_defense_delay_is_on_the_timeline():
    zone = {"id": "z", "polygon": [[3, 0], [4, 0], [4, 2], [3, 2]], "speed_cap_fraction": 1.0, "delay_s": 1.5}
    free, _ = run(path(wp(1), wp(6)))
    held, samples = run(path(wp(1), wp(6)), [zone])
    assert held["time_s"] == pytest.approx(free["time_s"] + 1.5, abs=1e-6)
    assert samples[-1]["t"] == pytest.approx(held["time_s"])  # Play ends when the path time does
    assert held["pauses"][0]["kind"] == "defense" and held["pauses"][0]["x"] == pytest.approx(3, abs=0.03)


def test_turn_in_place_stands_still_then_faces_the_new_way():
    # Before, the whole turn was charged at driving current. Now: electronics only.
    turn = {**path(wp(1), wp(6)), "heading_points": [
        {"id": "a", "segment": 0, "u": 0.5, "heading_deg": 0}, {"id": "b", "segment": 0, "u": 0.505, "heading_deg": 180}]}
    stop, _ = run(path(wp(1), wp(3.5), wp(6)))
    result, samples = run(turn)
    seconds = turn_time(math.pi, build_model({}))
    pause = result["pauses"][0]
    assert pause["kind"] == "turning" and pause["t_end"] - pause["t_start"] == pytest.approx(seconds)
    after = next(s for s in samples if s["t"] >= pause["t_end"] and s["v"] > 0)
    assert abs(after["heading_deg"]) == pytest.approx(180)
    turning = [s for s in samples if s["phase"] == "pause"]  # it turns during the pause, not while driving on
    assert turning[0]["heading_deg"] == pytest.approx(0) and abs(turning[1]["heading_deg"]) == pytest.approx(180)
    extra = result["battery"]["energy_wh"] - stop["battery"]["energy_wh"]
    assert extra == pytest.approx(REST_V * IDLE_A * seconds / 3600, abs=0.01)


def test_running_twice_gives_the_same_pauses():
    driven = stop_for_actions(path(wp(1), wp(3, actions=[act()]), wp(6)))
    sampled = sample_path(driven, 0.02, corner_cut=0.15)
    one = simulate_path(sampled, driven, {}, None, None)["time_s"]
    count = len(sampled["samples"])
    assert simulate_path(sampled, driven, {}, None, None)["time_s"] == pytest.approx(one)
    assert len(sampled["samples"]) == count


def test_bad_actions_are_refused():
    assert action_problems(act()) == [] and action_problems(act(count=8, points=1.5)) == []
    for bad in (act("dance"), act(seconds=-1), act(seconds=None), act(count=0), act(count=2.5), act(points=-3)):
        assert len(action_problems(bad)) == 1, bad
    plan = {"format_version": 3, "name": "a", "mode": "auto", "paths": [path(wp(1), wp(2, actions=[act("dance")]))]}
    assert len(validate_plan(plan)) == 1
    assert validate_plan({"format_version": 3, "name": "a", "mode": "x", "paths": []}) != []


def test_server_refuses_a_bad_action():
    for bad in (act(seconds=-5), {"id": "a"}):
        body = client.post("/api/path/analyze", json={"path": path(wp(1), wp(3, actions=[bad]))})
        assert body.status_code == 400 and "action" in body.json()["detail"]


def test_server_laps_add_up_with_actions():
    loop = path(wp(1.5, 5.2, actions=[act("score", 1)]), wp(3.2, 5.2, actions=[act("pickup", 1)]), cycle={"repeat": 3, "loop_points": 2})
    body = client.post("/api/path/analyze", json={"path": loop}).json()
    laps = body["cycle"]["laps"]
    assert sum(lap["time_s"] for lap in laps) == pytest.approx(body["motion"]["time_s"], abs=1e-6)
    assert laps[0]["time_s"] - laps[1]["time_s"] == pytest.approx(1, abs=0.01)  # the preload, before lap 1
