import math
from fastapi.testclient import TestClient
import pytest

from server.app import app

client = TestClient(app)


def test_health():
    assert client.get("/api/health").json() == {"status": "ok"}


def test_seasons_include_2026():
    assert "2026" in client.get("/api/seasons").json()


def test_field_2026_is_served():
    field = client.get("/api/seasons/2026/field").json()
    assert field["season"] == 2026
    assert field["elements"]


def test_missing_season_is_404():
    assert client.get("/api/seasons/1999/field").status_code == 404


def test_bad_season_is_400():
    assert client.get("/api/seasons/abc/field").status_code == 400


def test_page_and_offline_libraries_are_served():
    assert "5924" in client.get("/").text
    assert client.get("/vendor/three/three.module.js").status_code == 200
    assert client.get("/vendor/three/addons/controls/OrbitControls.js").status_code == 200
    assert client.get("/js/main.js").status_code == 200


def test_parts_endpoint_lists_modules_and_motors():
    parts = client.get("/api/parts").json()
    assert "sds_mk5n" in parts["modules"]
    assert "kraken_x44" in parts["motors"]


def test_limits_endpoint_with_defaults():
    result = client.post("/api/robot/limits", json={}).json()
    assert result["limiting_factor"] in {"motor", "traction", "front_grip", "tipping"}
    assert result["rule_warnings"] == []  # the defaults are legal in 2026


def test_limits_endpoint_flags_rule_breaks():
    result = client.post("/api/robot/limits", json={"frame_length_in": 32, "frame_width_in": 32}).json()
    assert any(w["rule"] == "R104" for w in result["rule_warnings"])


def test_limits_endpoint_rejects_bad_input():
    assert client.post("/api/robot/limits", json={"module": "nope"}).status_code == 400


def test_match_rules_endpoint():
    assert client.get("/api/seasons/2026/match-rules").json()["auto"]["length_s"] == 20
    assert client.get("/api/seasons/1999/match-rules").status_code == 404


def test_plans_round_trip(tmp_path, monkeypatch):
    from sim import plans
    monkeypatch.setattr(plans, "PLANS_DIR", tmp_path)
    plan = {"format_version": 3, "name": "Test plan", "paths": [], "zones": []}
    assert client.put("/api/plans/Test plan", json=plan).status_code == 200
    assert client.get("/api/plans").json()[0]["name"] == "Test plan"
    assert client.get("/api/plans/Test plan").json() == plan
    # Older plans (1: before loops could continue, 2: before actions) load as version 3.
    for version in (1, 2):
        old = {**plan, "format_version": version}
        assert client.put("/api/plans/Test plan", json=old).status_code == 200
        assert client.get("/api/plans/Test plan").json() == plan
    assert client.put("/api/plans/Other", json=plan).status_code == 400  # name mismatch
    assert client.get("/api/plans/..%2Fsecrets").status_code in (400, 404)
    assert client.delete("/api/plans/Test plan").json() == {"deleted": True}
    assert client.get("/api/plans/Test plan").status_code == 404


def test_an_old_tab_cannot_overwrite_a_newer_plan(tmp_path, monkeypatch):
    from sim import plans
    monkeypatch.setattr(plans, "PLANS_DIR", tmp_path)
    url = "/api/plans/Shared"
    plan = {"format_version": 3, "name": "Shared", "paths": [], "zones": []}
    new = {"If-None-Match": "*"}
    first = client.put(url, json=plan, headers=new).headers["etag"]
    assert client.put(url, json=plan, headers=new).status_code == 412  # the name is taken
    # Two tabs open the same version; tab A saves twice, each time from its own last version.
    assert client.get(url).headers["etag"] == first
    second = client.put(url, json={**plan, "season": 2025}, headers={"If-Match": first}).headers["etag"]
    newer = {**plan, "season": 2026}
    third = client.put(url, json=newer, headers={"If-Match": second}).headers["etag"]
    assert len({first, second, third}) == 3
    # Tab B still has the first version: it can't save or delete, and A's work is untouched.
    assert client.put(url, json=plan, headers={"If-Match": first}).status_code == 412
    assert client.delete(url, headers={"If-Match": first}).status_code == 412
    assert client.get(url).json() == newer
    # After a delete, an old tab can't bring the plan back by auto-saving.
    assert client.delete(url, headers={"If-Match": third}).json() == {"deleted": True}
    assert client.put(url, json=newer, headers={"If-Match": third}).status_code == 412
    assert client.get(url).status_code == 404


def test_analyze_path_through_the_hub():
    # Blue HUB is around x = 4.6 m, y = 4.0 m: driving straight across the field hits it.
    path = {"waypoints": [{"id": "a", "x": 2.0, "y": 4.03, "stop": True, "heading_deg": 0},
                          {"id": "b", "x": 7.0, "y": 4.03, "stop": True, "heading_deg": None}],
            "segments": [{"type": "straight", "speed_mode": "normal", "control": None}]}
    body = client.post("/api/path/analyze", json={"path": path, "robot": {}}).json()
    assert body["length_m"] == pytest.approx(5.0)
    assert any("HUB" in h["element"].upper() for h in body["collisions"])
    assert body["motion"]["time_s"] > 0 and body["samples"][-1]["v"] == 0


def test_gray_areas_endpoint():
    body = client.post("/api/gray-areas?heading=0", json={}).json()
    assert body["polygons"] and len(body["wall_bands"]) == 4


def test_kickoff_page_and_runbook():
    """The Kickoff page reads docs/KICKOFF.md through the API (one copy of the runbook)."""
    runbook = client.get("/api/docs/kickoff")
    assert runbook.status_code == 200 and "## 1. Download" in runbook.text
    page = client.get("/kickoff.html")
    assert page.status_code == 200 and "/js/kickoff.js" in page.text


def test_cycle_lap_times():
    """A loop driven 3 times: lap times add up to the total, every lap after the first is the same."""
    w = lambda i, x, y: {"id": f"w{i}", "x": x, "y": y, "stop": True, "heading_deg": 0}
    s = {"type": "straight", "speed_mode": "max", "control": None}
    path = {"waypoints": [w(0, 2, 2), w(1, 5, 2), w(2, 5, 4)], "segments": [s, s, s], "heading_points": [],
            "cycle": {"repeat": 3, "loop_points": 3}}
    r = client.post("/api/path/analyze?season=2026", json={"path": path, "robot": {}})
    assert r.status_code == 200
    body = r.json()
    laps = body["cycle"]["laps"]
    assert [lap["lap"] for lap in laps] == [1, 2, 3]
    assert sum(lap["time_s"] for lap in laps) == pytest.approx(body["motion"]["time_s"], abs=1e-6)
    assert laps[1]["time_s"] == pytest.approx(laps[2]["time_s"], rel=1e-3)
    assert {smp["lap"] for smp in body["samples"]} == {0, 1, 2}
    assert body["cycle"]["exit"] is None
    assert body["cycle"]["lap_length_m"] == pytest.approx(3 + 2 + math.hypot(3, 2), abs=1e-6)
    no_points = {**path, "cycle": {"repeat": 3}}  # format 2 needs loop_points
    assert client.post("/api/path/analyze?season=2026", json={"path": no_points, "robot": {}}).status_code == 400
    bad = client.post("/api/path/analyze?season=2026", json={"path": {**path, "cycle": {"repeat": 99}}, "robot": {}})
    assert bad.status_code == 400


def test_data_to_collect_page():
    """The Data to collect page reads docs/DATA_TO_COLLECT.md through the API, without stopwatches."""
    text = client.get("/api/docs/data-to-collect")
    assert text.status_code == 200 and "Battery Beak" in text.text and "BLine" in text.text
    page = client.get("/collect.html")
    assert page.status_code == 200 and 'data-src="/api/docs/data-to-collect"' in page.text
    assert 'data-stopwatch="off"' in page.text


def test_cycle_with_exit_times_and_laps():
    """2 laps of a triangle, then drive on: lap times + exit time = total, exit samples are lap 2."""
    w = lambda i, x, y: {"id": f"w{i}", "x": x, "y": y, "stop": True, "heading_deg": 0}
    s = {"type": "straight", "speed_mode": "max", "control": None}
    path = {"waypoints": [w(0, 2, 2), w(1, 5, 2), w(2, 5, 4), w(3, 2, 6), w(4, 3, 7)], "segments": [s] * 5,
            "heading_points": [], "cycle": {"repeat": 2, "loop_points": 3}}
    body = client.post("/api/path/analyze?season=2026", json={"path": path, "robot": {}}).json()
    cycle = body["cycle"]
    assert [lap["lap"] for lap in cycle["laps"]] == [1, 2]
    exit_ = cycle["exit"]
    assert exit_ is not None and exit_["t_start"] == pytest.approx(cycle["laps"][-1]["t_end"])
    assert sum(lap["time_s"] for lap in cycle["laps"]) + exit_["time_s"] == pytest.approx(body["motion"]["time_s"], abs=1e-6)
    assert exit_["length_m"] == pytest.approx(4 + math.hypot(1, 1), abs=1e-6)  # (2,2)->(2,6)->(3,7)
    assert cycle["lap_length_m"] == pytest.approx(3 + 2 + math.hypot(3, 2), abs=1e-6)
    assert {smp["lap"] for smp in body["samples"]} == {0, 1, 2}
    assert (body["samples"][-1]["x"], body["samples"][-1]["y"]) == pytest.approx((3, 7))


def test_cycle_exit_is_checked_for_collisions():
    """A wall hit only on the exit is found (laps 3+ are skipped, the exit never is)."""
    w = lambda i, x, y: {"id": f"w{i}", "x": x, "y": y, "stop": True, "heading_deg": 0}
    s = {"type": "straight", "speed_mode": "max", "control": None}
    path = {"waypoints": [w(0, 2, 2), w(1, 3, 2), w(2, 2, 0.1)], "segments": [s] * 3,
            "heading_points": [], "cycle": {"repeat": 4, "loop_points": 2}}
    body = client.post("/api/path/analyze?season=2026", json={"path": path, "robot": {}}).json()
    hits = body["collisions"]
    assert hits and all(h["reason"] == "wall" for h in hits)
    exit_start = body["cycle"]["exit"]
    assert any(h["s_start"] >= body["length_m"] - exit_start["length_m"] - 1e-6 for h in hits)
