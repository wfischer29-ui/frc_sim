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
