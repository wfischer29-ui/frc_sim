"""Every season's field file must pass the field checks."""

from pathlib import Path

import pytest

from sim.field import load_field, validate_field

SEASONS = sorted(Path(__file__).resolve().parent.parent.joinpath("seasons").glob("*/field.json"))


@pytest.mark.parametrize("path", SEASONS, ids=lambda p: p.parent.name)
def test_field_file_is_valid(path):
    load_field(path)  # raises with a list of problems if anything is wrong


def test_validator_catches_problems():
    bad = {
        "format_version": 1, "season": 2026, "game": "X", "size": {"length": 16.5, "width": 8.1},
        "elements": [
            {"id": "a", "type": "spaceship", "shape": {"polygon": [[0, 0], [1, 0], [1, 1]]}},
            {"id": "a", "type": "obstacle", "height": 0.5, "shape": {"polygon": [[0, 0], [50, 0], [1, 1]]}},
            {"id": "t", "type": "passage", "height": 0.5, "clearance": 0.7,
             "shape": {"polygon": [[0, 0], [1, 0], [1, 1]]}},
        ],
    }
    problems = " | ".join(validate_field(bad))
    assert "unknown type" in problems
    assert "duplicate id" in problems
    assert "outside the field" in problems
    assert "clearance" in problems


def _element(field, element_id):
    return next(e for e in field["elements"] if e["id"] == element_id)


def _center(element):
    xs = [p[0] for p in element["shape"]["polygon"]]
    ys = [p[1] for p in element["shape"]["polygon"]]
    return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2


def test_2026_field_matches_drawings():
    """Spot-check the 2026 field against the official drawings (sheet numbers in the docs)."""
    field = load_field(Path(__file__).resolve().parent.parent / "seasons/2026/field.json")
    inch = 0.0254
    assert field["size"]["length"] == pytest.approx(651.22 * inch, abs=0.005)
    assert field["size"]["width"] == pytest.approx(317.69 * inch, abs=0.005)

    # Blue HUB centre at (182.11, 158.84) in (sheet 3).
    bx, by = _center(_element(field, "blue_hub"))
    assert bx == pytest.approx(182.11 * inch, abs=0.01)
    assert by == pytest.approx(158.84 * inch, abs=0.01)

    # Red HUB is the blue HUB rotated 180 degrees about the field centre.
    rx, ry = _center(_element(field, "red_hub"))
    assert rx == pytest.approx(field["size"]["length"] - bx, abs=0.001)
    assert ry == pytest.approx(field["size"]["width"] - by, abs=0.001)

    # TRENCH: robots must be under 22.25 in to drive through (p25).
    assert _element(field, "blue_trench_table")["clearance"] == pytest.approx(22.25 * inch, abs=0.001)
