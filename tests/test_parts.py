from sim.parts import load_parts, validate_parts


def test_parts_library_is_valid():
    assert validate_parts(load_parts()) == []


def test_kraken_numbers_match_wcp_tables():
    """Spot-check against the WCP motor-performance pages linked in each file."""
    motors = load_parts()["motors"]
    x60 = motors["kraken_x60"]["modes"]
    assert (x60["trapezoidal"]["free_speed_rpm"], x60["trapezoidal"]["stall_torque_nm"]) == (6000, 7.09)
    assert (x60["foc"]["free_speed_rpm"], x60["foc"]["stall_torque_nm"]) == (5800, 9.37)
    x44 = motors["kraken_x44"]["modes"]
    assert (x44["trapezoidal"]["free_speed_rpm"], x44["trapezoidal"]["stall_torque_nm"]) == (7758, 4.11)
    assert (x44["foc"]["free_speed_rpm"], x44["foc"]["stall_torque_nm"]) == (7368, 5.01)


def test_5924_default_is_mk5n_with_x44_steering():
    parts = load_parts()
    assert parts["defaults"]["robot"]["module"] == "sds_mk5n"
    assert parts["modules"]["sds_mk5n"]["default_steer_motor"] == "kraken_x44"


def test_default_motor_control_is_foc():
    assert load_parts()["defaults"]["robot"]["motor_mode"] == "foc"


def test_mk5n_ratios_from_team_check():
    """R1/R2/R3 and 287:11 steering from the team's screenshots (2026-12-06)."""
    mk5n = load_parts()["modules"]["sds_mk5n"]
    assert [r["ratio"] for r in mk5n["drive_ratios"]] == [7.03, 6.03, 5.27]
    assert mk5n["steer_ratio"] == round(287 / 11, 4)
    assert mk5n["wheel_diameter_in"] == 4.0
