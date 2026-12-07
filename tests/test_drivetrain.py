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
}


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
    r = limits(stator_current_limit_a=400, robot_weight_lb=40)  # very strong motors, light robot
    assert r["accel_limits_m_s2"]["traction"] == pytest.approx(1.1 * G)
    assert r["limiting_factor"] == "traction"
    assert r["max_accel_m_s2"] == pytest.approx(1.1 * G)


def test_tipping_limit_by_hand():
    # half wheelbase = 28/2 - 2.75 = 11.25 in; CG 30 in -> a_tip = g * 11.25 / 30 = 3.678 m/s^2
    r = limits(cg_height_in=30.0)
    assert r["accel_limits_m_s2"]["tipping"] == pytest.approx(G * 11.25 / 30.0)
    assert r["limiting_factor"] == "tipping"


def test_narrow_robot_tips_sideways_first():
    r = limits(frame_length_in=32.0, frame_width_in=22.0, cg_height_in=20.0)
    assert r["tip_accel_m_s2"]["side_to_side"] < r["tip_accel_m_s2"]["front_back"]
    assert r["accel_limits_m_s2"]["tipping"] == r["tip_accel_m_s2"]["side_to_side"]


def test_current_limit_above_stall_gives_stall_torque():
    assert limits(stator_current_limit_a=1000)["motor_torque_nm"] == pytest.approx(7.09)


def test_heavier_robot_never_accelerates_faster():
    light, heavy = limits(robot_weight_lb=90), limits(robot_weight_lb=125)
    assert heavy["accel_limits_m_s2"]["motor"] < light["accel_limits_m_s2"]["motor"]


def test_foc_trades_speed_for_torque():
    trap, foc = limits(), limits(motor_mode="foc")
    assert foc["theoretical_top_speed_m_s"] < trap["theoretical_top_speed_m_s"]
    assert foc["motor_torque_nm"] > trap["motor_torque_nm"]  # same current, more torque per amp


def test_bad_inputs_are_rejected_with_a_message():
    with pytest.raises(ValueError, match="weight"):
        limits(robot_weight_lb=-200)
