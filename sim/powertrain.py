"""The drive powertrain with the battery (Phase 6): how hard the wheels can push at a given
speed, and what that costs the battery.

Four drive motors, each through the drive ratio to a wheel. Every question is answered by
solving the battery together with the motors (sim/battery.solve_bus), so a sagging battery
means less torque and a lower top speed:
- drive(v):  full throttle forward at speed v (stator, voltage and supply limits all apply),
- brake(v):  full braking at speed v,
- demand(v, force): the current and voltage when each wheel pushes `force` newtons,
- top_speed(): where full throttle only just covers the friction (drag current) at the wheel.

Wheel force per module: driving  F = torque x ratio x efficiency / radius;
                         braking  F = torque x ratio / (efficiency x radius)
(gearbox friction helps braking). Steering motors are part of "other loads".
"""

from dataclasses import dataclass

from sim.battery import battery_settings, solve_bus
from sim.motor import MotorCurve, MotorElectrical

MODULES = 4
FULL = 1e3  # torque request (N·m) that always hits a limit: "full throttle"
DEFAULT = object()


@dataclass(frozen=True)
class Powertrain:
    motor: MotorElectrical
    ratio: float
    radius: float  # wheel radius, m
    eta: float  # drivetrain efficiency (torque)
    battery: dict  # sim.battery.battery_settings

    @classmethod
    def from_robot(cls, robot: dict, parts: dict) -> "Powertrain":
        """robot: resolved settings (sim/drivetrain.resolve_robot)."""
        motor_part = parts["motors"][robot["drive_motor"]]
        curve = MotorCurve.from_part(motor_part, robot["motor_mode"])
        motor = MotorElectrical.from_curve(curve, motor_part.get("nominal_voltage", 12.0),
                                           drag_current_a=robot["drive_drag_current_a"],
                                           speed_calibration=robot["speed_efficiency"])
        radius = robot["wheel_diameter_in"] * 0.0254 / 2
        return cls(motor, float(robot["drive_ratio"]), radius, robot["drivetrain_efficiency"], battery_settings(robot))

    def omega(self, v: float) -> float:
        """Motor speed (rad/s) at robot speed v (m/s)."""
        return max(0.0, v) / self.radius * self.ratio

    def solve(self, v: float, torque: float, supply_limit=DEFAULT, guess: float | None = None) -> dict:
        """Battery and one drive motor when every drive motor is asked for `torque` at speed v."""
        b = self.battery
        load = {"motor": self.motor, "count": MODULES, "omega": self.omega(v), "torque": torque,
                "stator_limit_a": b["stator_limit_a"],
                "supply_limit_a": b["supply_limit_a"] if supply_limit is DEFAULT else supply_limit}
        result = solve_bus([load], b["rest_v"], b["resistance_ohm"], b["other_a"], guess)
        draw = result["draws"][0]
        return {"bus_v": result["bus_v"], "total_a": result["total_a"], "collapsed": result["collapsed"],
                "torque_nm": draw["torque_nm"], "stator_a": draw["stator_a"], "supply_a": draw["supply_a"],
                "limit": draw["limit"]}

    def drive(self, v: float, supply_limit=DEFAULT, guess: float | None = None) -> dict:
        """Full throttle at speed v; adds force_n, the push of one wheel (N)."""
        r = self.solve(v, FULL, supply_limit, guess)
        if r["collapsed"]:
            raise ValueError("the battery can't supply the drive motors: check the battery settings "
                             "(resistance, other loads)")
        r["force_n"] = max(0.0, r["torque_nm"]) * self.ratio * self.eta / self.radius
        return r

    def brake(self, v: float, guess: float | None = None) -> dict:
        """Full braking at speed v; force_n is the braking push of one wheel (N, positive)."""
        r = self.solve(v, -FULL, guess=guess)
        r["force_n"] = max(0.0, -r["torque_nm"]) * self.ratio / (self.eta * self.radius)
        return r

    def demand(self, v: float, force_n: float, guess: float | None = None) -> dict:
        """Each wheel pushes force_n (negative = braking) at speed v: currents and voltage."""
        if force_n >= 0:
            torque = force_n * self.radius / (self.ratio * self.eta)
        else:
            torque = force_n * self.radius * self.eta / self.ratio
        return self.solve(v, torque, guess=guess)

    def top_speed(self) -> float:
        """Highest steady speed: full throttle only covers the losses (m/s), with the bus sag."""
        high = self.motor.free_speed(self.battery["rest_v"]) / self.ratio * self.radius * 1.01
        low = 0.0
        guess = None
        for _ in range(40):
            mid = (low + high) / 2
            r = self.drive(mid, guess=guess)
            guess = r["bus_v"]
            if r["force_n"] > 1e-9:
                low = mid
            else:
                high = mid
        return low

