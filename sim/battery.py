"""Battery and motor current (Phase 6): how much current the motors pull and how far the
battery voltage drops.

Motor (brushed-DC equivalent, the same straight-line model as sim/drivetrain.MotorCurve):
- winding resistance  R  = V_nominal / I_stall
- back-EMF constant   ke = (V_nominal - I_free * R) / free speed   (V per rad/s)
- torque constant     kt = stall torque / (I_stall - I_free)       (N·m per A, as in drivetrain)
- stator current      I_s = torque / kt + I_free  (I_free stands for the motor's own friction)
- voltage the controller must put on the motor:  V_m = I_s * R + ke * omega
- duty cycle d = V_m / V_bus (at most 1), and power in = power out (controller losses ignored):
  battery-side ("supply") current I_sup = d * I_s = V_m * I_s / V_bus.
  So at a standstill a motor can push its full stator current while pulling only a little from
  the battery: the controller works like an electrical gearbox.
- Limits: |I_s| <= stator current limit; I_sup <= supply current limit; V_m <= V_bus.
  With less bus voltage the free speed drops: omega_free = (V_bus - I_free * R) / ke.

Battery: V_bus = V_rest - I_total * (R_battery + R_wiring), I_total = all supply currents plus
other loads. This is the same formula as WPILib's BatterySim. Because the supply currents depend
on V_bus, we solve for V_bus (see solve_bus).

Signs: omega >= 0 is the direction of travel; torque > 0 drives forward, torque < 0 brakes.
Braking at speed sends current back into the battery (negative supply current, regen).
Not modeled here: the supply limit's time-based lower limit (it needs time, so the path
simulation applies it), controller losses, wire resistance between the PDH and each motor,
steering-motor current peaks (part of "other loads" as a steady current), the battery's voltage
recovering after a load or dropping over a match as charge is used, temperature.
"""

import math
from dataclasses import dataclass

from sim.drivetrain import MotorCurve


@dataclass(frozen=True)
class MotorElectrical:
    """One motor's electrical constants, from its spec table."""

    resistance_ohm: float
    ke_v_s_rad: float
    kt_nm_a: float
    free_current_a: float
    nominal_v: float

    @classmethod
    def from_curve(cls, curve: MotorCurve, nominal_v: float) -> "MotorElectrical":
        r = nominal_v / curve.stall_current_a
        ke = (nominal_v - curve.free_current_a * r) / curve.free_speed_rad_s
        return cls(r, ke, curve.kt, curve.free_current_a, nominal_v)

    def free_speed(self, bus_v: float) -> float:
        """Motor free speed (rad/s) at a given bus voltage."""
        return max(0.0, (bus_v - self.free_current_a * self.resistance_ohm) / self.ke_v_s_rad)


def motor_draw(motor: MotorElectrical, omega: float, torque_request: float, bus_v: float,
               stator_limit_a: float, supply_limit_a: float | None = None) -> dict:
    """What one motor actually does at speed omega when asked for torque_request at bus_v.

    Returns the torque it delivers, its stator and supply currents, and which limit applied
    ("none", "stator", "voltage", "generator" or "supply").
    Note: the stator limit includes the free (friction) current, so braking torque at the limit
    is about 5% more than driving torque (friction helps braking).
    """
    if omega < 0:
        raise ValueError("omega must be >= 0 (speed along the direction of travel)")
    r, ke = motor.resistance_ohm, motor.ke_v_s_rad
    emf = ke * omega
    i_s = torque_request / motor.kt_nm_a + motor.free_current_a
    limit = "none"
    if abs(i_s) > stator_limit_a:
        i_s = math.copysign(stator_limit_a, i_s)
        limit = "stator"
    v_m = i_s * r + emf
    if abs(v_m) > bus_v:  # the controller can't put more than the bus voltage on the motor
        v_m = math.copysign(bus_v, v_m)
        i_s = (v_m - emf) / r
        # Braking with a back-EMF above the bus: the motor generates more current than the
        # stator limit asks for (no controller can stop it). Real, but the regen numbers are rough.
        limit = "generator" if abs(i_s) > stator_limit_a else "voltage"
    supply = v_m * i_s / bus_v if bus_v > 0 else 0.0
    if supply_limit_a is not None and supply > supply_limit_a:
        # Largest I_s with V_m * I_s = limit * V_bus:  R I^2 + emf I - limit V_bus = 0.
        i_s = (-emf + math.sqrt(emf * emf + 4 * r * supply_limit_a * bus_v)) / (2 * r)
        v_m = i_s * r + emf
        supply = supply_limit_a
        limit = "supply"
    return {
        "torque_nm": (i_s - motor.free_current_a) * motor.kt_nm_a,
        "stator_a": i_s,
        "supply_a": supply,
        "motor_v": v_m,
        "limit": limit,
    }


def solve_bus(loads: list[dict], rest_v: float, resistance_ohm: float, other_a: float = 0.0) -> dict:
    """Battery voltage with every motor's demand and the other loads.

    loads: [{"motor": MotorElectrical, "count": n, "omega": rad/s, "torque": N·m request,
             "stator_limit_a": A, "supply_limit_a": A or None}, ...]
    Finds the highest V_bus with V_bus = rest_v - resistance * I_total(V_bus) (the physical
    answer; a lower one also exists mathematically). If the motors ask for more power than the
    battery can give, there is no answer: "collapsed" is True and bus_v is None (a certain
    brownout; there is no real voltage to report).
    """

    def total(bus_v):
        draws = [motor_draw(l["motor"], l["omega"], l["torque"], bus_v, l["stator_limit_a"], l.get("supply_limit_a"))
                 for l in loads]
        current = other_a + sum(l["count"] * d["supply_a"] for l, d in zip(loads, draws))
        return current, draws

    def gap(bus_v):  # positive when the battery could hold a voltage above bus_v
        return rest_v - resistance_ohm * total(bus_v)[0] - bus_v

    # Search down from above the resting voltage (regen can lift the bus) for the first crossing.
    high = 1.5 * rest_v
    step = 0.1
    low = high - step
    while gap(low) < 0:
        high, low = low, low - step
        if low <= 0.01:
            # Coarse search found nothing: look finely for a narrow window near the edge.
            fine = [0.01 * i for i in range(1, int(high / 0.01) + 2)]
            best = max(fine, key=gap)
            if gap(best) < 0:
                current, draws = total(0.01)
                return {"bus_v": None, "total_a": current, "draws": draws, "collapsed": True}
            low = best
            high = min(v for v in fine if v > best and gap(v) < 0)
            break
    for _ in range(50):
        mid = (low + high) / 2
        if gap(mid) >= 0:
            low = mid
        else:
            high = mid
    current, draws = total(low)
    return {"bus_v": low, "total_a": current, "draws": draws, "collapsed": False}


def battery_settings(robot: dict) -> dict:
    """The battery numbers from resolved robot settings (sim/drivetrain.resolve_robot)."""
    supply = robot.get("supply_current_limit_a")
    return {
        "rest_v": robot["battery_voltage_v"],
        "resistance_ohm": robot["battery_resistance_ohm"] + robot["wiring_resistance_ohm"],
        "other_a": robot["other_loads_a"],
        "stator_limit_a": robot["stator_current_limit_a"],
        "supply_limit_a": supply if supply else None,  # 0 or empty means no supply limit
        "supply_lower_limit_a": robot.get("supply_lower_limit_a"),
        "supply_lower_time_s": robot.get("supply_lower_time_s") or 0.0,  # time-based: applied along a path
        "brownout_v": robot["brownout_v"],
    }
