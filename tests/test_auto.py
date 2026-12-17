"""Auto mode, step 3: hand calculations for the buzzer, points, laps and the rules of each season."""

import pytest
from fastapi.testclient import TestClient

from server.app import app
from sim.auto import contained, touches

client = TestClient(app)


def act(kind="score", seconds=1.0, **extra):
    return {"id": f"{kind}{seconds}", "kind": kind, "seconds": seconds, **extra}


def wp(x, y, actions=None, stop=True, heading=0):
    return {"id": f"w{x}-{y}", "x": x, "y": y, "stop": stop, "heading_deg": heading, "actions": actions or []}


def analyze(*waypoints, season="2026", auto=None, cycle=None, zones=None, status=200):
    n = len(waypoints) if cycle else max(0, len(waypoints) - 1)
    path = {"waypoints": list(waypoints), "segments": [{"type": "straight", "speed_mode": "max", "control": None}] * n}
    if cycle:
        path["cycle"] = cycle
    r = client.post(f"/api/path/analyze?season={season}", json={"path": path, "auto": auto or {}, "zones": zones or []})
    assert r.status_code == status, r.text
    return r.json()


def check(body, id_):
    return next((c for c in body["auto"]["checks"] if c["id"] == id_), None)


def half():
    """Half the outside length of the default robot (frame + bumpers), in meters."""
    from sim.drivetrain import resolve_robot
    from sim.geometry import robot_size
    size = robot_size(resolve_robot({}))
    assert size["length"] == size["width"]  # square: the same at 0, 90 and 180 degrees
    return size["length"] / 2


def test_free_drive_has_no_auto_result():
    body = client.post("/api/path/analyze", json={"path": {"waypoints": [wp(4, 4), wp(6, 4)], "segments": [
        {"type": "straight", "speed_mode": "max", "control": None}]}}).json()
    assert "auto" not in body


def test_unfinished_paths_have_no_result_yet():
    assert analyze()["auto"] is None
    assert analyze(wp(4, 4, [act(seconds=25)]))["auto"] is None
    assert analyze(wp(4, 4), wp(4, 4))["auto"] is None


# ---------- Time ----------

def test_a_drive_that_fits():
    a = analyze(wp(4, 4, [act(seconds=2)]), wp(6, 4, [act("pickup", 3)]))["auto"]
    assert a["fits"] and a["stop"] is None and a["missed"] == 0
    assert a["left_s"] == pytest.approx(20 - a["time_s"])
    assert a["action_s"] == pytest.approx(5) and a["drive_s"] == pytest.approx(a["time_s"] - 5)


def test_the_buzzer_cuts_an_action_off():
    # 15 s of waiting first, a short drive, then 10 s of scoring: the buzzer comes during the scoring.
    a = analyze(wp(4, 4, [act("wait", 15)]), wp(3, 4, [act(seconds=10, option="fuel", count=8), act("wait", 1)]))["auto"]
    assert not a["fits"] and a["left_s"] < 0
    assert [x["status"] for x in a["actions"]] == ["done", "cut off", "not reached"]
    assert a["missed"] == 2 and a["points"] == 0 and a["actions"][1]["worth"] == 8
    assert (a["stop"]["t"], a["stop"]["v"]) == (20, 0) and a["stop"]["x"] == pytest.approx(3, abs=0.02)


def test_the_buzzer_stops_a_moving_robot():
    # Steady acceleration from rest: 0.2 s after a 19.8 s wait it has gone v x t / 2.
    a = analyze(wp(4, 4, [act("wait", 19.8)]), wp(7, 4))["auto"]
    stop = a["stop"]
    assert stop["v"] > 0
    assert stop["x"] - 4 == pytest.approx(stop["v"] * 0.2 / 2, rel=0.05)


def test_defense_is_its_own_time():
    zone = {"id": "z", "polygon": [[5, 3], [6, 3], [6, 5], [5, 5]], "speed_cap_fraction": 1.0, "delay_s": 1.5}
    a = analyze(wp(4, 4), wp(7, 4), zones=[zone])["auto"]
    assert a["defense_s"] == pytest.approx(1.5)
    assert a["drive_s"] + a["defense_s"] == pytest.approx(a["time_s"])


# ---------- Points ----------

def test_points_add_up():
    # 2026: 8 FUEL x 1 + TOWER LEVEL 1 x 15 = 23. 2025: LEAVE 3 + L4 7 + L1 3 = 13.
    a = analyze(wp(4, 4, [act(option="fuel", count=8)]), wp(1.7, 4, [act("climb", 3, option="tower_l1")]))["auto"]
    assert a["points"] == 23 and a["leave"] is None
    a = analyze(wp(7.4, 4, [act(option="coral_l4")]), wp(5.9, 1.5, [act("pickup")]), wp(5.9, 1.4, [act(option="coral_l1")]),
                season="2025")["auto"]
    assert a["points"] == 13


def test_own_points_without_an_official_value():
    assert analyze(wp(4, 4, [act(points=2.5, count=2)]), wp(3, 4))["auto"]["points"] == 5


def test_climb_must_still_be_up_at_the_end():
    climb = act("climb", 2, option="tower_l1")
    assert analyze(wp(4, 4), wp(1.7, 4, [climb, act("wait", 1)]))["auto"]["points"] == 15
    left = analyze(wp(4, 4), wp(1.7, 4, [climb]), wp(3, 4))["auto"]
    assert left["points"] == 0 and "drives off" in left["actions"][0]["why_not"]


def test_two_climbs_count_once():
    climb = act("climb", 2, option="tower_l1")
    assert analyze(wp(4, 4), wp(1.7, 4, [climb, climb]))["auto"]["points"] == 15


UPRIGHT_X = 1.105  # front of the blue TOWER UPRIGHTS (docs/FIELD_2026_GEOMETRY.md)


@pytest.mark.parametrize("past_m, counts", [(-0.01, True), (0.01, False)])
def test_2026_climb_must_be_within_reach_of_the_tower(past_m, counts):
    # 27 in frame: 0.3429 m from its center to its edge, then at most 12 in (0.3048 m) of reach (R105).
    x = UPRIGHT_X + 0.3048 + 27 * 0.0254 / 2 + past_m
    # y = 3.6 puts the frame straight in front of the UPRIGHT at y = 3.298 to 3.336 m.
    body = analyze(wp(4, 3.6), wp(x, 3.6, [act("climb", 2, option="tower_l1")]))
    assert body["auto"]["points"] == (15 if counts else 0)
    found = check(body, "climb_at")
    assert (found is None) == counts
    if not counts:
        assert found["gap_m"] == pytest.approx(0.3148, abs=0.002) and found["rule"] == "6.5.2, R105"


def test_2026_climb_on_the_wrong_tower():
    climb = act("climb", 1, option="tower_l1")
    assert analyze(wp(12.5, 4.3), wp(14.9, 4.3, [climb]))["auto"]["points"] == 15  # red on the red TOWER
    assert analyze(wp(4, 4.3), wp(14.9, 4.3, [climb]))["auto"]["points"] == 0  # blue on the red TOWER


@pytest.mark.parametrize("x, points", [(3.1, 12), (2.9, 0)])
def test_2023_docked_means_on_the_charge_station(x, points):
    # The blue CHARGE STATION starts at x = 3.013 m; the robot's center must be over it.
    body = analyze(wp(1.5, 2.7), wp(x, 2.7, [act("climb", 1, option="engaged")]), season="2023")
    assert body["auto"]["actions"][0]["points"] == points


# ---------- Laps ----------

@pytest.mark.parametrize("repeat", [1, 3, 12])
def test_laps_that_fit_is_the_most_that_fits(repeat):
    def run(n):
        return analyze(wp(4, 4, [act(seconds=1)]), wp(6, 4, [act("pickup", 1)]), cycle={"repeat": n, "loop_points": 2})["auto"]
    fit = run(repeat)["laps_fit"]
    assert fit["laps"] >= 2
    assert run(fit["laps"])["fits"] and not run(fit["laps"] + 1)["fits"]
    assert run(fit["laps"])["left_s"] == pytest.approx(fit["left_s"], abs=1e-9)


def test_no_lap_fits():
    a = analyze(wp(4, 4, [act("wait", 15)]), wp(6, 4, [act("wait", 15)]), cycle={"repeat": 2, "loop_points": 2})["auto"]
    assert a["laps_fit"]["laps"] == 0


def test_actions_know_their_lap():
    # 2 laps and an exit: before lap 1, far point, back home (lap 1), far, home (lap 2), then after the loop.
    body = analyze(wp(4, 4, [act(seconds=0.5)]), wp(5, 4, [act("pickup", 0.5)]), wp(4, 5, [act("wait", 0.5)]),
                   cycle={"repeat": 2, "loop_points": 2})
    assert [a["lap"] for a in body["auto"]["actions"]] == [0, 1, 1, 2, 2, None]


# ---------- Starting position: a legal and an illegal one per season, both alliances ----------

@pytest.mark.parametrize("season, x, y, legal", [
    ("2023", 1.9, 1.0, True), ("2023", 4.6, 1.0, False),  # past the COMMUNITY's edge at 4.909 m
    ("2023", 3.2, 5.0, False),  # past the L's inner step: x stops at 3.362 m up there
    ("2024", 1.0, 4.0, True), ("2024", 1.7, 4.0, False), ("2024", 0.5, 1.2, False),  # the slanted corner
    ("2025", 7.58, 4.0, True), ("2025", 6.0, 4.0, False),
    ("2026", 4.0, 4.0, True), ("2026", 2.0, 4.0, False)])
def test_start(season, x, y, legal):
    assert (check(analyze(wp(x, y), wp(x - 0.3, y), season=season), "start")["level"] == "ok") == legal
    size = client.get(f"/api/seasons/{season}/field").json()["size"]
    red_y = size["width"] - y if season in ("2025", "2026") else y
    red = analyze(wp(size["length"] - x, red_y), wp(size["length"] - x + 0.3, red_y), season=season)
    assert red["auto"]["alliance"] == "red"
    assert (check(red, "start")["level"] == "ok") == legal


def test_start_touching_a_bump_is_illegal():
    field = client.get("/api/seasons/2026/field").json()
    bump = next(e for e in field["elements"] if e["type"] == "bump" and e["alliance"] == "blue")["shape"]["polygon"]
    y = sum(p[1] for p in bump) / len(bump)
    edge = min(p[0] for p in bump)
    assert check(analyze(wp(edge - half() + 0.02, y), wp(1.5, y)), "start_touch")["level"] == "foul"


# ---------- Crossing the middle ----------

LINE_2026 = 8.2959


@pytest.mark.parametrize("past_m, foul", [(-0.01, False), (0.01, True)])
def test_2026_fully_across_the_center_line(past_m, foul):
    # Blue drives right: fully across when its back bumper passes the line's far edge.
    body = analyze(wp(4, 4), wp(LINE_2026 + half() + past_m, 4))
    found = check(body, "crossing")
    assert (found is not None and found["level"] == "foul") == foul
    if foul:
        assert found["rule"] == "G403" and found["penalty"] == "MAJOR FOUL"
        assert found["t"] == pytest.approx(body["auto"]["time_s"], abs=0.2)


def test_2026_red_is_the_mirror_image():
    length = 16.541
    assert check(analyze(wp(length - 4, 4), wp(length - LINE_2026 - half() + 0.01, 4)), "crossing") is None
    assert check(analyze(wp(length - 4, 4), wp(length - LINE_2026 - half() - 0.01, 4)), "crossing")["level"] == "foul"


@pytest.mark.parametrize("past_m, foul", [(-0.01, False), (0.01, True)])
def test_2023_reaching_the_center_line_is_enough(past_m, foul):
    body = analyze(wp(1.9, 1), wp(8.2455 - half() + past_m, 1), season="2023")
    assert (check(body, "crossing") is not None) == foul


def test_2024_crossing_is_only_a_note():
    assert check(analyze(wp(1, 4), wp(9.5, 4), season="2024"), "crossing")["level"] == "note"


def test_crossing_after_the_buzzer_does_not_count():
    assert check(analyze(wp(4, 4, [act("wait", 20)]), wp(10, 4)), "crossing") is None


# ---------- Leaving, shooting zones, preload ----------

def test_leave_is_judged_any_time_or_at_the_end():
    def leave(season, *points):
        return analyze(*points, season=season)["auto"]["leave"]
    assert leave("2024", wp(1, 4), wp(3.5, 4), wp(1, 4))["points"] == 2  # went out and came back: counts
    assert leave("2025", wp(7.58, 4), wp(6, 4), wp(7.58, 4))["points"] == 0  # back on the line at the end
    assert leave("2025", wp(7.58, 4), wp(6, 4))["points"] == 3


def test_2026_fuel_must_be_shot_from_the_alliance_zone():
    shoot = act(option="fuel", count=8)
    assert check(analyze(wp(4, 4), wp(3, 4, [shoot])), "score_from") is None
    start = check(analyze(wp(2, 4), wp(1.5, 4)), "start")  # line's near edge 3.978 m, front bumper at 2 m + half
    assert start["move_x_m"] == pytest.approx(3.978 - 2 - half(), abs=1e-6)
    found = check(analyze(wp(4, 4), wp(6, 4, [shoot])), "score_from")
    assert found["level"] == "foul" and found["rule"] == "G407"


def test_a_robot_cannot_score_more_than_it_has():
    # 2026: starts with at most 8 FUEL. Each case: what it does -> points by hand.
    def score(n):
        return act(option="fuel", count=n)

    def run(*actions):
        body = analyze(wp(4, 4, list(actions)), wp(3, 4))
        return body["auto"]["points"], check(body, "pieces")
    assert run(score(8)) == (8, None)
    points, found = run(score(9))
    assert points == 8 and found["level"] == "warn" and "has only 8" in found["text"]
    assert run(score(5), score(3)) == (8, None)
    assert run(score(8), act("pickup", count=12), score(12)) == (20, None)
    assert run(score(8), act("pickup", count=12), score(20))[0] == 8 + 12
    assert run(score(8), score(1))[0] == 8  # none left
    assert run(act("pickup"), score(30)) == (30, None)  # an older plan: how many is unknown


def test_pieces_on_a_loop():
    # 2025: preload 1, scored before lap 1; then 1 picked up and 1 scored per lap: 3 x L4 = 21. Without picking
    # up on the way, only the preload counts.
    def points(far):
        body = analyze(wp(7.4, 4, [act(seconds=0.2, option="coral_l4", count=1)]), wp(6.4, 4, [far]), season="2025",
                       cycle={"repeat": 2, "loop_points": 2})
        return sum(a["points"] for a in body["auto"]["actions"])
    assert points(act("pickup", 0.2, count=1)) == 21
    assert points(act("wait", 0.2)) == 7


def test_an_option_from_another_game_is_pointed_out():
    body = analyze(wp(4, 4, [act(option="coral_l4", label="CORAL on L4")]), wp(3, 4))
    assert check(body, "option")["level"] == "warn" and "CORAL on L4" in check(body, "option")["text"]
    assert body["auto"]["points"] == 0


# ---------- A season without rules ----------

def test_without_rules_the_typed_length_counts(monkeypatch):
    monkeypatch.setattr("server.app.load_match_rules", lambda season: None)
    a = analyze(wp(4, 4, [act(seconds=8, points=4)]), wp(6, 4, [act(seconds=8, points=4)]), auto={"length_s": 15})["auto"]
    assert (a["length_s"], a["fits"], a["points"], a["checks"], a["has_rules"]) == (15, False, 4, [], False)
    a = analyze(wp(4, 4), wp(6, 4))["auto"]
    assert a["length_s"] is None and a["fits"] is None
    analyze(wp(4, 4), wp(6, 4), auto={"length_s": -1}, status=400)
    analyze(wp(4, 4), wp(6, 4), auto={"length_s": True}, status=400)


# ---------- Outline against an L-shaped zone ----------

def test_l_shaped_zone():
    zone = [(0, 0), (4, 0), (4, 2), (2, 2), (2, 4), (0, 4)]

    def square(x, y, h=0.5):
        return [(x + h, y + h), (x - h, y + h), (x - h, y - h), (x + h, y - h)]
    assert contained(square(1, 1), zone) and contained(square(0.5, 0.5), zone)  # exactly in the corner
    assert not contained(square(2, 2), zone) and touches(square(2, 2), zone)  # over the inner corner
    assert not touches(square(3.2, 3.2), zone)  # in the notch
    assert not touches(square(4.5, 1), zone)  # side by side
