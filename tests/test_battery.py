"""Battery and motor current (sim/battery.py) checked against hand calculations written out below.

Hand-calc motor: Kraken X60 FOC from parts/motors/kraken_x60.json (5800 rpm free, 2 A free,
9.37 N·m and 483 A stall, at 12 V).
  R  = 12 / 483                          = 0.024845 ohm
  free speed = 5800 * 2 pi / 60          = 607.37 rad/s
  ke = (12 - 2 * R) / 607.37             = 0.019675 V/(rad/s)
  kt = 9.37 / (483 - 2)                  = 0.019480 N·m/A
"""

import math

import pytest

from sim.battery import MotorElectrical, motor_draw, solve_bus
from sim.drivetrain import MotorCurve, compute_limits
from sim.parts import load_parts

R = 12 / 483
W_FREE = 5800 * 2 * math.pi / 60
KE = (12 - 2 * R) / W_FREE
KT = 9.37 / 481


@pytest.fixture
def kraken():
    curve = MotorCurve.from_part(load_parts()["motors"]["kraken_x60"], "foc")
    return MotorElectrical.from_curve(curve, 12.0)


def test_motor_constants_by_hand(kraken):
    assert kraken.resistance_ohm == pytest.approx(0.024845, abs=1e-6)
    assert kraken.ke_v_s_rad == pytest.approx(0.019675, abs=1e-6)
    assert kraken.kt_nm_a == pytest.approx(0.019480, abs=1e-6)


def test_free_spin_uses_full_voltage(kraken):
    # No torque at free speed: 2 A, and the controller must put all 12 V on the motor.
    d = motor_draw(kraken, W_FREE, 0.0, 12.0, 80)
    assert d["stator_a"] == pytest.approx(2.0)
    assert d["motor_v"] == pytest.approx(12.0)
    assert d["supply_a"] == pytest.approx(2.0)


def test_stall_pulls_little_from_the_battery(kraken):
    # At a standstill with 80 A in the motor: V_m = 80 * 0.024845 = 1.988 V,
    # supply = 1.988 * 80 / 12 = 13.25 A. Torque = (80 - 2) * kt = 1.519 N·m.
    d = motor_draw(kraken, 0.0, 99.0, 12.0, 80)
    assert d["limit"] == "stator"
    assert d["stator_a"] == pytest.approx(80)
    assert d["motor_v"] == pytest.approx(1.98758, abs=1e-4)
    assert d["supply_a"] == pytest.approx(13.2505, abs=1e-3)
    assert d["torque_nm"] == pytest.approx(1.51945, abs=1e-4)


def test_voltage_limit_near_top_speed(kraken):
    # At 90% of free speed the back-EMF is 0.9 * 11.9503 = 10.755 V, leaving 1.245 V across the
    # winding: I_s = 1.245 / 0.024845 = 50.10 A, below the 80 A stator limit.
    d = motor_draw(kraken, 0.9 * W_FREE, 99.0, 12.0, 80)
    assert d["limit"] == "voltage"
    assert d["stator_a"] == pytest.approx((12 - 0.9 * KE * W_FREE) / R, rel=1e-9)
    assert d["stator_a"] == pytest.approx(50.10, abs=0.01)
    assert d["supply_a"] == pytest.approx(d["stator_a"])  # duty cycle 1: supply = stator


def test_supply_limit(kraken):
    # Half free speed, 80 A stator: V_m = 1.988 + 5.975 = 7.963 V, supply 53.1 A > 40 A limit.
    # Limited: V_m * I_s = 40 A * 12 V = 480 W.
    unlimited = motor_draw(kraken, 0.5 * W_FREE, 99.0, 12.0, 80)
    assert unlimited["supply_a"] == pytest.approx(53.08, abs=0.01)
    d = motor_draw(kraken, 0.5 * W_FREE, 99.0, 12.0, 80, supply_limit_a=40)
    assert d["limit"] == "supply"
    assert d["supply_a"] == pytest.approx(40)
    assert d["motor_v"] * d["stator_a"] == pytest.approx(480, rel=1e-9)
    assert d["torque_nm"] < unlimited["torque_nm"]


def test_sag_lowers_free_speed(kraken):
    # omega_free = (V - 2 R) / ke, so 10 V gives (10 - 0.0497) / (12 - 0.0497) of the 12 V speed.
    assert kraken.free_speed(12.0) == pytest.approx(W_FREE, rel=1e-9)
    assert kraken.free_speed(10.0) / kraken.free_speed(12.0) == pytest.approx((10 - 2 * R) / (12 - 2 * R), rel=1e-9)


def test_battery_sag_four_motors_at_stall_by_hand(kraken):
    # Four motors at 80 A stall: power into motors P = 4 * 80 * 1.98758 = 636.0 W.
    # V = 12.5 - 0.02 * P / V  ->  V^2 - 12.5 V + 0.02 P = 0  ->  V = (12.5 + sqrt(156.25 - 0.08 P)) / 2
    #   = (12.5 + 10.265) / 2 = 11.38 V, total current P / V = 55.9 A.
    p = 4 * 80 * 80 * R
    expected = (12.5 + math.sqrt(12.5 ** 2 - 4 * 0.02 * p)) / 2
    load = {"motor": kraken, "count": 4, "omega": 0.0, "torque": 99.0, "stator_limit_a": 80}
    result = solve_bus([load], rest_v=12.5, resistance_ohm=0.02)
    assert not result["collapsed"]
    assert result["bus_v"] == pytest.approx(expected, abs=1e-6)
    assert result["bus_v"] == pytest.approx(11.38, abs=0.01)
    assert result["total_a"] == pytest.approx(p / expected, rel=1e-6)
    # Same answer as WPILib's BatterySim formula, V = V_rest - R * sum(currents):
    assert result["bus_v"] == pytest.approx(12.5 - 0.02 * result["total_a"], abs=1e-6)


def test_other_loads_add_to_the_drop(kraken):
    # 4 motors free-spinning at 12 V-ish draw ~2 A each; 20 A of other loads, R = 0.02:
    # V = 12.5 - 0.02 * (8 + 20) = 11.94 V (approximately; the motor currents shift slightly).
    load = {"motor": kraken, "count": 4, "omega": 0.0, "torque": 0.0, "stator_limit_a": 80}
    quiet = solve_bus([load], rest_v=12.5, resistance_ohm=0.02)
    busy = solve_bus([load], rest_v=12.5, resistance_ohm=0.02, other_a=20.0)
    assert quiet["bus_v"] - busy["bus_v"] == pytest.approx(0.02 * 20.0, abs=0.005)


def test_braking_at_speed_charges_the_battery(kraken):
    # Braking at 80% of free speed: back-EMF 9.56 V is bigger than the winding drop, so the motor
    # works as a generator: supply current is negative and the bus rises above the resting voltage.
    load = {"motor": kraken, "count": 4, "omega": 0.8 * W_FREE, "torque": -1.5, "stator_limit_a": 80}
    result = solve_bus([load], rest_v=12.5, resistance_ohm=0.02)
    assert result["total_a"] < 0
    assert result["bus_v"] > 12.5


def test_motors_cant_pull_the_bus_below_their_back_emf(kraken):
    # With 1 ohm of wiring the bus sags hard, but once it falls to the back-EMF (5.975 V at half
    # free speed) the controller can't push current in any more: the motors limit themselves.
    load = {"motor": kraken, "count": 4, "omega": 0.5 * W_FREE, "torque": 99.0, "stator_limit_a": 80}
    result = solve_bus([load], rest_v=12.5, resistance_ohm=1.0)
    assert not result["collapsed"]
    assert 0.5 * KE * W_FREE < result["bus_v"] < 12.5
    assert result["draws"][0]["limit"] == "voltage"


def test_battery_that_cant_keep_up_is_flagged(kraken):
    # 20 A of other loads through 1 ohm would need a 20 V drop from a 12.5 V battery.
    load = {"motor": kraken, "count": 4, "omega": 0.0, "torque": 0.0, "stator_limit_a": 80}
    result = solve_bus([load], rest_v=12.5, resistance_ohm=1.0, other_a=20.0)
    assert result["collapsed"]
    assert result["bus_v"] is None


def test_default_robot_has_valid_battery_settings():
    assert compute_limits({})["robot"]["brownout_v"] == 6.75
    with pytest.raises(ValueError, match="brownout"):
        compute_limits({"battery_voltage_v": 6.0})


def test_braking_above_the_bus_voltage_is_labeled_generator(kraken):
    # At 95% of free speed the back-EMF is 11.35 V. Braking at 80 A needs V_m = 11.35 - 80 * 0.024845
    # = 9.36 V; with a 9 V bus that doesn't fit, so the motor sits at 9 V and generates
    # (9 - 11.35) / 0.024845 = -94.7 A, more than the 80 A limit.
    d = motor_draw(kraken, 0.95 * W_FREE, -9.0, 9.0, 80)
    assert d["limit"] == "generator"
    assert d["stator_a"] == pytest.approx((9.0 - 0.95 * KE * W_FREE) / R, rel=1e-9)
    assert d["stator_a"] == pytest.approx(-94.7, abs=0.05)


def test_negative_speed_is_rejected(kraken):
    with pytest.raises(ValueError):
        motor_draw(kraken, -1.0, 1.0, 12.0, 80)


def test_friction_helps_braking(kraken):
    # At the 80 A stator limit the motor's own friction (2 A worth) adds to the braking torque:
    # driving gives (80 - 2) * kt = 1.519 N·m, braking gives (80 + 2) * kt = 1.597 N·m.
    drive = motor_draw(kraken, 100.0, 99.0, 12.0, 80)
    brake = motor_draw(kraken, 100.0, -99.0, 12.0, 80)
    assert drive["torque_nm"] == pytest.approx(78 * KT, rel=1e-9)
    assert brake["torque_nm"] == pytest.approx(-82 * KT, rel=1e-9)


def test_drag_counts_when_pushing_from_a_standstill():
    # Static friction: pushing from rest at 80 A with 10 A of drag leaves (80 - 2 - 10) x kt = 1.325 N·m.
    # A robot at rest that is asked for nothing has no drag (2 A free current only).
    curve = MotorCurve.from_part(load_parts()["motors"]["kraken_x60"], "foc")
    dragged = MotorElectrical.from_curve(curve, 12.0, drag_current_a=10.0)
    assert motor_draw(dragged, 0.0, 99.0, 12.0, 80)["torque_nm"] == pytest.approx(68 * KT, rel=1e-9)
    assert motor_draw(dragged, 0.0, 0.0, 12.0, 80)["stator_a"] == pytest.approx(2.0)


# ---------- Regen peak while braking (Phase 6.5 physics review) ----------
# The voltage chart jumps to about 14.4 V when hard braking starts. The physics-expert's hand
# calculation for the default robot (143 lb with bumpers and battery, Kraken X60 FOC, 6.03:1,
# 4 in wheels, 95% efficiency, 12.5 V battery, 0.020 ohm battery + wiring, 3 A other loads),
# braking at 8.14 m/s^2 (0.83 g, inside the grip limit) from 4.092 m/s:
#   force per wheel  F = 64.86 kg x 8.14 / 4                 = 132.06 N
#   motor torque     F x 0.0508 x 0.95 / 6.03                = 1.057 N·m  -> 54.26 A of torque current
#   stator current   -54.26 + 12 (free 2 A + drag 10 A help)  = -42.26 A
#   motor speed      4.092 / 0.0508 x 6.03                   = 485.7 rad/s, back-EMF 9.557 V
#   motor voltage    -42.26 x 0.024845 + 9.557               = 8.507 V (below the EMF: a generator)
#   power back       4 x 8.507 x 42.26                       = 1438 W
#   battery          V = 12.5 + 0.020 x (1438 / V - 3)       -> 14.43 V at -96.6 A
# Real robots probably see 0.3-1 V less (battery polarization, controller losses, a controller
# that ramps into braking). And only with active (closed-loop) braking: neutral brake mode turns
# the energy into heat in the motor, so the battery barely rises. So this is an upper bound.
BRAKE_V, BRAKE_F = 4.092, -132.06


@pytest.fixture
def default_powertrain():
    from sim.drivetrain import resolve_robot
    from sim.powertrain import Powertrain
    return Powertrain.from_robot(resolve_robot(), load_parts())


def with_resistance(powertrain, ohm):
    import dataclasses
    return dataclasses.replace(powertrain, battery={**powertrain.battery, "resistance_ohm": ohm})


def test_regen_peak_hand_calc(default_powertrain):
    r = default_powertrain.demand(BRAKE_V, BRAKE_F)
    assert r["stator_a"] == pytest.approx(-42.26, abs=0.1)
    assert r["total_a"] == pytest.approx(-96.6, abs=0.5)
    assert r["bus_v"] == pytest.approx(14.43, abs=0.02)


def test_regen_energy_balance(default_powertrain):
    # Braking power at the wheels = power back to the battery + every loss on the way:
    # gearbox (5%), motor friction (12 A x EMF), winding heat (I^2 R). Within 2%: kt comes from the
    # stall torque and ke from the free speed, and the spec sheet's two don't match exactly (~1%).
    pt = default_powertrain
    r = pt.demand(BRAKE_V, BRAKE_F)
    motor, omega = pt.motor, pt.omega(BRAKE_V)
    emf = motor.ke_v_s_rad * omega
    i_s = r["stator_a"]
    returned = -4 * (i_s * motor.resistance_ohm + emf) * i_s  # 4 x V_m x I_s, W (positive = into the battery)
    wheels = 4 * -BRAKE_F * BRAKE_V
    gearbox = wheels * (1 - pt.eta)
    friction = 4 * motor.loss_current(omega, pushing=True) * emf
    copper = 4 * i_s ** 2 * motor.resistance_ohm
    assert returned == pytest.approx(1438, abs=5)
    assert returned == pytest.approx(wheels - gearbox - friction - copper, rel=0.02)


def test_regen_resistance_sensitivity(default_powertrain):
    # A good battery (0.011 ohm) with 0.005 ohm of wiring: V = 12.5 + 0.016 x (P / V - 3) -> 14.09 V.
    assert with_resistance(default_powertrain, 0.016).demand(BRAKE_V, BRAKE_F)["bus_v"] == pytest.approx(14.09, abs=0.02)
    # No resistance at all: the battery holds its resting voltage, regen or not.
    assert with_resistance(default_powertrain, 0.0).demand(BRAKE_V, BRAKE_F)["bus_v"] == pytest.approx(12.5, abs=1e-9)


def test_regen_ignores_supply_limit(kraken):
    # Pins today's behavior: the supply current limit only caps current drawn FROM the battery.
    # CTRE doesn't document whether Phoenix 6 supply limits also cap regen. If someone makes the
    # limit work both ways, update this test, sim/battery.py's docstring and docs/PHYSICS.md, with a source.
    free = motor_draw(kraken, 0.8 * W_FREE, -1.5, 12.5, 80)
    limited = motor_draw(kraken, 0.8 * W_FREE, -1.5, 12.5, 80, supply_limit_a=20)
    assert free["supply_a"] < -20
    assert limited["supply_a"] == free["supply_a"]
