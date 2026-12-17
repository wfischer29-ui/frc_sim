"""Metrics (sim/metrics/, one file each): format checks and hand calculations."""

import math
from pathlib import Path

import pytest

from sim.metrics import compute_metrics, context_for, load_metrics, validate_metric
from sim.path import sample_path
from sim.parts import load_parts
from sim.profile import simulate_path

CORNER_CUT = load_parts()["defaults"]["motion"]["corner_cut_m"]
METRICS_DIR = Path(__file__).resolve().parent.parent / "sim" / "metrics"


def wp(x, y, stop=True):
    return {"id": f"w{x}{y}", "x": x, "y": y, "stop": stop, "heading_deg": None}


def seg(kind="straight", control=None):
    return {"type": kind, "speed_mode": "max", "control": control}


def analyze(path, settings=None, zones=None):
    sampled = sample_path(path, 0.02, corner_cut=CORNER_CUT)
    sampled["motion"] = simulate_path(sampled, path, settings or {}, None, zones or [])
    metrics = compute_metrics(context_for(sampled, path, settings or {}, None, zones or []))
    return sampled, {m["id"]: m for m in metrics}


STRAIGHT = {"waypoints": [wp(1, 1), wp(6, 1)], "segments": [seg()]}


def test_every_metric_file_is_valid():
    metrics = load_metrics()
    ids = [meta["id"] for meta, _ in metrics]
    assert len(ids) == len(set(ids))
    files = {p.stem for p in METRICS_DIR.glob("*.py") if p.stem != "__init__"}
    assert set(ids) == files, "every file in sim/metrics/ is one metric, named after its id"
    for meta, _ in metrics:
        assert validate_metric(meta) == []


def test_time_and_top_speed_match_the_profile():
    sampled, m = analyze(STRAIGHT)
    motion = sampled["motion"]
    assert m["path_time"]["value"] == motion["time_s"]
    assert m["top_speed"]["value"] == motion["top_speed_reached_m_s"]


def test_straight_path_is_limited_by_speeding_up_and_braking():
    # 5 m from rest to rest never reaches top speed: all the time is speeding up or braking.
    _, m = analyze(STRAIGHT)
    assert m["limiting_factor"]["value"].split()[0] in ("speeding", "braking")
    assert "curves" not in m["limiting_factor"]["detail"]


def test_tipping_margin_by_hand():
    # Straight line: the hardest push is the launch (no curves). Default robot: tips at
    # g x 10.75 in / 10 in = 10.54 m/s²; margin = 1 - peak / 10.54.
    sampled, m = analyze(STRAIGHT)
    tip = sampled["motion"]["model"]["tip_accel_m_s2"]
    assert tip == pytest.approx(9.80665 * (27 / 2 - 2.75) / 10, rel=1e-9)
    samples = sampled["samples"]
    peak = max(abs((q["v"] ** 2 - p["v"] ** 2) / (2 * (q["s"] - p["s"]))) for p, q in zip(samples, samples[1:]))
    assert m["tipping_margin"]["value"] == pytest.approx(100 * (1 - peak / tip), abs=1e-6)


def test_grip_never_exceeded_in_curves():
    # A tight curve driven at the limit: the profile keeps total acceleration within the grip
    # circle at both ends of every 2 cm step, so peak grip use is 100% at most.
    curve = {"waypoints": [wp(1, 1), wp(3, 1, stop=False), wp(3, 3)], "segments": [seg(), seg()]}
    _, m = analyze(curve)
    peak = float(m["wheel_slip"]["detail"].split()[1].rstrip("%"))
    assert peak <= 100.0
    assert m["tipping_margin"]["value"] >= 0


def test_defense_cost_by_hand():
    # A zone that doesn't slow the robot (cap 100%) but costs a 1.0 s delay: cost = 1.0 s.
    zone = {"id": "z", "polygon": [[3, 0], [4, 0], [4, 2], [3, 2]], "speed_cap_fraction": 1.0, "delay_s": 1.0}
    _, m = analyze(STRAIGHT, zones=[zone])
    assert m["defense_cost"]["value"] == pytest.approx(1.0, abs=1e-6)
    _, none = analyze(STRAIGHT)
    assert "defense_cost" not in none


def test_brownout_warning_only_when_it_happens():
    _, good = analyze(STRAIGHT, {"battery_resistance_ohm": 0.010})
    assert "brownout" not in good
    _, bad = analyze(STRAIGHT, {"battery_resistance_ohm": 0.05, "wiring_resistance_ohm": 0.01})
    assert bad["brownout"]["kind"] == "warning" and bad["brownout"]["level"] == "bad"
    assert bad["lowest_voltage"]["level"] == "bad"
    assert bad["brownout"]["settings"] == bad["lowest_voltage"]["settings"] == "battery"  # link to the settings


def test_energy_is_the_battery_total():
    sampled, m = analyze(STRAIGHT)
    assert m["energy"]["value"] == pytest.approx(sampled["motion"]["battery"]["energy_wh"])
    assert m["energy"]["value"] > 0


def test_charts_point_at_sample_fields():
    sampled, m = analyze(STRAIGHT)
    for key in ("speed_chart", "voltage_chart"):
        chart = m[key]
        assert chart["kind"] == "chart"
        assert all(chart["x"] in s and chart["y"] in s for s in sampled["samples"])
    lines = {line["label"]: line["value"] for line in m["voltage_chart"]["lines"]}
    battery = sampled["motion"]["battery"]
    assert lines == {"Resting": battery["rest_v"], "Brownout": battery["brownout_v"]}
    assert "upper bound" in m["voltage_chart"]["note"]  # the regen peaks are explained under the chart


def test_a_broken_metric_does_not_hide_the_others(monkeypatch):
    import sim.metrics as metrics

    def broken(ctx):
        raise ZeroDivisionError("oops")

    original = metrics.load_metrics
    monkeypatch.setattr(metrics, "load_metrics", lambda: original() + [({"id": "broken", "label": "Broken",
                        "kind": "number", "unit": "", "help": "x"}, broken)])
    sampled = sample_path(STRAIGHT, 0.02, corner_cut=CORNER_CUT)
    sampled["motion"] = simulate_path(sampled, STRAIGHT, {}, None, [])
    out = {r["id"]: r for r in metrics.compute_metrics(context_for(sampled, STRAIGHT, {}, None, []))}
    assert "Metric error" in out["broken"]["detail"] and "path_time" in out
    assert not math.isnan(out["path_time"]["value"])
