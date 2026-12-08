"""Motor models: the straight-line torque curve (MotorCurve) and its electrical constants
(MotorElectrical). Both come from a motor's spec table in parts/motors/.

Electrical model (brushed-DC equivalent of the same straight line):
- winding resistance  R  = V_nominal / I_stall
- back-EMF constant   ke = (V_nominal - I_free * R) / free speed   (V per rad/s)
- torque constant     kt = stall torque / (I_stall - I_free)       (N·m per A)
With a perfect 12 V battery this gives exactly the MotorCurve line (torque falls linearly from
stall torque at rest to zero at free speed).
"""

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class MotorCurve:
    """Straight-line DC motor model at nominal voltage."""

    free_speed_rad_s: float
    stall_torque_nm: float
    stall_current_a: float
    free_current_a: float

    @classmethod
    def from_part(cls, motor: dict, mode: str) -> "MotorCurve":
        m = motor["modes"][mode]
        return cls(
            free_speed_rad_s=m["free_speed_rpm"] * 2 * math.pi / 60,
            stall_torque_nm=m["stall_torque_nm"],
            stall_current_a=m["stall_current_a"],
            free_current_a=m["free_current_a"],
        )

    @property
    def kt(self) -> float:
        """Torque per amp (N·m/A), from the stall and free points."""
        return self.stall_torque_nm / (self.stall_current_a - self.free_current_a)

    def torque_cap(self, stator_current_limit_a: float) -> float:
        """Most torque the motor gives with a stator current limit (never above stall torque)."""
        return min(self.stall_torque_nm, max(0.0, self.kt * (stator_current_limit_a - self.free_current_a)))


@dataclass(frozen=True)
class MotorElectrical:
    """One motor's electrical constants.

    drag_current_a: extra current lost to friction in the module while the wheel turns
    (bearings, gears, tread). It acts like the motor's own free current: it costs torque, and it
    is why a real robot doesn't reach free speed. ESTIMATE, calibrated from robot logs.
    speed_calibration scales the free speed (1.0 = trust the spec sheet).
    """

    resistance_ohm: float
    ke_v_s_rad: float
    kt_nm_a: float
    free_current_a: float
    nominal_v: float
    drag_current_a: float = 0.0

    @classmethod
    def from_curve(cls, curve: MotorCurve, nominal_v: float, drag_current_a: float = 0.0,
                   speed_calibration: float = 1.0) -> "MotorElectrical":
        r = nominal_v / curve.stall_current_a
        ke = (nominal_v - curve.free_current_a * r) / (curve.free_speed_rad_s * speed_calibration)
        return cls(r, ke, curve.kt, curve.free_current_a, nominal_v, drag_current_a)

    def loss_current(self, omega: float, pushing: bool = True) -> float:
        """Current that makes no torque at the wheel: motor friction, plus module drag while the
        wheel turns or is pushed (static friction). A robot at rest asked for nothing has no drag."""
        return self.free_current_a + (self.drag_current_a if omega > 1e-9 or pushing else 0.0)

    def free_speed(self, bus_v: float) -> float:
        """Speed (rad/s) where the full bus voltage only covers the losses (no torque left)."""
        return max(0.0, (bus_v - (self.free_current_a + self.drag_current_a) * self.resistance_ohm) / self.ke_v_s_rad)
