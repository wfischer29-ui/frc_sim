from fastapi.testclient import TestClient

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
