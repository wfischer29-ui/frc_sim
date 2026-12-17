"""Match rules files: format, and spot checks against the manuals and the CAD tape lines."""

import pytest

from sim.field import load_field
from sim.match_rules import SEASONS_DIR, for_alliance, load_match_rules, validate_match_rules

SEASONS = ["2023", "2024", "2025", "2026"]


def both(season):
    return load_match_rules(season), load_field(SEASONS_DIR / season / "field.json")


def box(polygon):
    xs, ys = [p[0] for p in polygon], [p[1] for p in polygon]
    return min(xs), max(xs), min(ys), max(ys)


@pytest.mark.parametrize("season", SEASONS)
def test_file_is_valid(season):
    assert validate_match_rules(*both(season)) == []


def test_season_without_rules_is_none():
    assert load_match_rules("2027") is None


def test_auto_numbers_from_the_manuals():
    points = {s: {o["id"]: o["points"] for kind in load_match_rules(s)["actions"].values() for o in kind} for s in SEASONS}
    assert points["2023"] == {"bottom_row": 3, "middle_row": 4, "top_row": 6, "docked": 8, "engaged": 12}
    assert points["2024"] == {"amp": 2, "speaker": 5}
    assert points["2025"] == {"coral_l1": 3, "coral_l2": 4, "coral_l3": 6, "coral_l4": 7, "processor": 6, "net": 4}
    assert points["2026"] == {"fuel": 1, "tower_l1": 15}
    assert [load_match_rules(s)["auto"]["length_s"] for s in SEASONS] == [15, 15, 15, 20]
    assert [(load_match_rules(s)["leave"] or {}).get("points") for s in SEASONS] == [3, 2, 3, None]


# The red side is computed, never typed in. The CAD (2026: the drawings) has red tape of its own.
@pytest.mark.parametrize("season, red_tape_x", [("2023", (11.62, 11.70)), ("2024", (14.60, 14.66)),
                                                ("2025", (9.94, 10.00)), ("2026", (12.512, 12.563))])
def test_red_start_edge_lands_on_the_red_tape(season, red_tape_x):
    rules, field = both(season)
    x0 = box(for_alliance(rules, field, "red")["start_polygon"])[0]
    assert red_tape_x[0] - 0.015 <= x0 <= red_tape_x[1]


def test_2024_zone_length_matches_the_manual():
    # p24: 23 ft 8 1/8 in = 7.217 m along the black tape (x = 1.934 m).
    zone = load_match_rules("2024")["start"]["blue_polygon"]
    assert zone[2][1] - zone[1][1] == pytest.approx((23 * 12 + 8.125) * 0.0254, abs=0.02)


def test_2025_line_is_7_ft_4_in_from_the_reef():
    rules, field = both("2025")
    reef = max(x for e in field["elements"] if e["type"] == "obstacle" and "reef" in e["name"].lower()
               for x, _ in e["shape"]["polygon"] if x < field["size"]["length"] / 2)
    assert rules["start"]["blue_polygon"][0][0] - reef == pytest.approx(88 * 0.0254, abs=0.05)


@pytest.mark.parametrize("season, edge_in", [("2023", -1), ("2024", 1), ("2026", 1)])
def test_crossing_uses_the_edge_of_the_tape_that_decides(season, edge_in):
    # 2 in tape on the middle of the field: reaching it (near edge, -1 in) or being fully past it (+1 in).
    rules, field = both(season)
    blue, red = for_alliance(rules, field, "blue"), for_alliance(rules, field, "red")
    middle = field["size"]["length"] / 2
    assert blue["crossing_x"] == pytest.approx(middle + edge_in * 0.0254, abs=1e-3)
    assert red["crossing_x"] == pytest.approx(middle - edge_in * 0.0254, abs=1e-3)
    assert (blue["crossing_dir"], red["crossing_dir"]) == (1, -1)


def test_2026_fuel_is_scored_from_the_alliance_zone():
    rules, field = both("2026")
    zone = rules["actions"]["score"][0]["from"]
    drawn = next(e for e in field["elements"] if e.get("name") == "ALLIANCE ZONE" and e["alliance"] == "blue")
    assert box(zone["blue_polygon"]) == pytest.approx(box(drawn["shape"]["polygon"]), abs=0.005)
