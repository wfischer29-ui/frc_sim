"""Drivetrain limits checked against hand calculations written out below.

Hand-calc inputs: Kraken X60 trapezoidal (6000 rpm, 7.09 N·m stall, 366 A stall, 2 A free),
6.0:1 ratio, 4 in wheel, 4 modules.
"""

import math

import pytest

from sim.drivetrain import G, IN, LB, compute_limits

BASE = {
    "module": "custom", "drive_ratio": 6.0, "wheel_diameter_in": 4.0, "drive_motor": "kraken_x60",
    "motor_mode": "trapezoidal", "robot_weight_lb": 110.0, "bumper_weight_lb": 15.0,
    "battery_weight_lb": 13.0, "frame_length_in": 28.0, "frame_width_in": 28.0, "wheel_inset_in": 2.75,
    "cg_height_in": 10.0, "stator_current_limit_a": 80, "wheel_cof": 1.1,
    "drivetrain_efficiency": 0.9, "speed_efficiency": 0.9,
    # Ideal battery (12 V, no resistance, no drag): gives exactly the straight-line motor curve the
    # hand calculations use. The battery's effect is tested in tests/test_battery.py.
    "battery_voltage_v": 12.0, "battery_resistance_ohm": 0.0, "wiring_resistance_ohm": 0.0,
    "other_loads_a": 0.0, "drive_drag_current_a": 0.0, "supply_current_limit_a": 0,
}
IDEAL = {k: BASE[k] for k in ("battery_voltage_v", "battery_resistance_ohm", "wiring_resistance_ohm",
                              "other_loads_a", "drive_drag_current_a", "supply_current_limit_a", "speed_efficiency",
                              "drivetrain_efficiency")}


def limits(**changes):
    return compute_limits({**BASE, **changes})


def test_theoretical_top_speed_by_hand():
    # 6000 rpm / 6 = 1000 rpm at the wheel = 16.667 rev/s; circumference pi * 4 in = 0.31919 m
    expected = 6000 / 6.0 / 60 * math.pi * 4 * IN  # = 5.3198 m/s (17.45 ft/s)
    r = limits()
    assert r["theoretical_top_speed_m_s"] == pytest.approx(expected, rel=1e-9)
    assert r["theoretical_top_speed_m_s"] == pytest.approx(5.3198, abs=1e-3)
    assert r["top_speed_m_s"] == pytest.approx(0.9 * expected)


def test_motor_limited_acceleration_by_hand():
    # kt = 7.09 / (366 - 2) = 0.019478 N·m/A; at 80 A stator: (80 - 2) * kt = 1.5193 N·m
    # per-module force = 1.5193 * 6 * 0.9 / 0.0508 m = 161.50 N; x4 = 646.0 N
    # mass = 138 lb = 62.596 kg  ->  a = 10.32 m/s^2
    torque = 7.09 / 364 * 78
    force = 4 * torque * 6.0 * 0.9 / (2 * IN)
    mass = 138 * LB
    r = limits()
    assert r["motor_torque_nm"] == pytest.approx(1.5193, abs=1e-4)
    assert r["accel_limits_m_s2"]["motor"] == pytest.approx(force / mass, rel=1e-9)
    assert r["accel_limits_m_s2"]["motor"] == pytest.approx(10.32, abs=0.01)


def test_traction_limit_is_mu_g():
    # Very strong motors, light robot, very low CG: every wheel is grip-limited.
    r = limits(stator_current_limit_a=400, robot_weight_lb=40, cg_height_in=0.5)
    assert r["accel_limits_m_s2"]["traction"] == pytest.approx(1.1 * G)
    assert r["limiting_factor"] == "traction"
    assert r["max_accel_m_s2"] == pytest.approx(1.1 * G, rel=1e-6)


def test_weight_transfer_by_hand():
    # Front pair grip-limited, back pair motor-limited:
    #   m a = 2 F + mu (m g / 2 - m a h / L)  ->  a = (2 F + mu m g / 2) / (m (1 + mu h / L))
    # with L = 28 - 2 * 2.75 = 22.5 in between contact points, h = 10 in.
    r = limits()
    m, F, mu, h, L = r["mass_kg"], r["wheel_force_n"], 1.1, 10.0, 22.5
    expected = (2 * F + mu * m * G / 2) / (m * (1 + mu * h / L))
    assert r["limiting_factor"] == "front_grip"
    assert r["max_accel_m_s2"] == pytest.approx(expected, rel=1e-6)
    assert r["max_accel_m_s2"] < min(r["accel_limits_m_s2"].values())


def test_tipping_limit_by_hand():
    # half wheelbase = 28/2 - 2.75 = 11.25 in; CG 30 in -> a_tip = g * 11.25 / 30 = 3.678 m/s^2
    r = limits(cg_height_in=30.0)
    assert r["accel_limits_m_s2"]["tipping"] == pytest.approx(G * 11.25 / 30.0)
    assert r["limiting_factor"] == "tipping"
    assert r["max_accel_m_s2"] == pytest.approx(G * 11.25 / 30.0)


def test_narrow_robot_tips_sideways_first():
    r = limits(frame_length_in=32.0, frame_width_in=22.0, cg_height_in=20.0)
    assert r["tip_accel_m_s2"]["side_to_side"] < r["tip_accel_m_s2"]["front_back"]
    assert r["accel_limits_m_s2"]["tipping"] == r["tip_accel_m_s2"]["side_to_side"]


def test_current_limit_above_stall_gives_stall_torque():
    assert limits(stator_current_limit_a=1000)["motor_torque_nm"] == pytest.approx(7.09)


def test_heavier_robot_never_accelerates_faster():
    light, heavy = limits(robot_weight_lb=90), limits(robot_weight_lb=125)
    assert heavy["accel_limits_m_s2"]["motor"] < light["accel_limits_m_s2"]["motor"]


def test_foc_trades_free_speed_for_stall_torque():
    # FOC: lower free speed, higher stall torque. Torque per amp is the same motor property
    # (7.09/364 vs 9.37/481 N·m/A, within 0.1%), so under a current limit FOC adds ~no torque.
    trap, foc = limits(), limits(motor_mode="foc")
    assert foc["theoretical_top_speed_m_s"] < trap["theoretical_top_speed_m_s"]
    assert foc["motor_torque_nm"] == pytest.approx(trap["motor_torque_nm"], rel=1e-3)
    assert limits(motor_mode="foc", stator_current_limit_a=1000)["motor_torque_nm"] == pytest.approx(9.37)


def test_bad_inputs_are_rejected_with_a_message():
    with pytest.raises(ValueError, match="weight"):
        limits(robot_weight_lb=-200)


def test_default_robot_matches_independent_hand_calculation():
    """Numbers from the physics-expert's hand calculation (docs/VALIDATION.md, Phase 3)."""
    r = compute_limits({**IDEAL, "drive_ratio": 6.03, "motor_mode": "trapezoidal"})
    assert r["mass_kg"] == pytest.approx(64.86, abs=0.01)
    assert r["theoretical_top_speed_m_s"] == pytest.approx(5.293, abs=0.001)
    assert r["top_speed_m_s"] == pytest.approx(4.764, abs=0.001)
    assert r["accel_limits_m_s2"]["motor"] == pytest.approx(10.01, abs=0.01)
    assert r["accel_limits_m_s2"]["traction"] == pytest.approx(10.79, abs=0.01)
    assert r["accel_limits_m_s2"]["tipping"] == pytest.approx(10.54, abs=0.01)
    assert r["max_accel_m_s2"] == pytest.approx(6.88, abs=0.02)  # with weight transfer


def test_sprint_without_weight_transfer_matches_hand_integration():
    # The physics-expert integrated a 5 m sprint with torque falling with speed and no weight
    # transfer: 1.298 s. A near-zero CG height turns weight transfer off here.
    r = compute_limits({**IDEAL, "drive_ratio": 6.03, "cg_height_in": 0.01, "motor_mode": "trapezoidal"})
    assert r["sprint_5m_s"] == pytest.approx(1.298, abs=0.01)


def test_weight_transfer_slows_the_sprint():
    with_transfer = compute_limits({**IDEAL, "drive_ratio": 6.03, "motor_mode": "trapezoidal"})["sprint_5m_s"]
    assert 1.35 < with_transfer < 1.55  # physics-expert's estimate: 1.40-1.50 s
