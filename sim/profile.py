"""Fastest way to drive a drawn path (Phase 5).

The path comes in as samples every 2 cm (sim/path.py). For every sample we find the highest
speed allowed there (the "cap"), then:

1. Forward pass: start at rest and speed up as hard as allowed, never above the cap.
2. Backward pass: from the end, at rest, work backwards braking as hard as allowed.
3. The speed at each sample is the lower of the two. Where the forward pass is the lower one
   the robot is accelerating; where the backward pass is lower it is braking; where the cap
   is lower it is cruising. The switch points are "stop accelerating" / "start braking".

The cap at a sample is the lowest of:
- top speed x speed mode fraction (Slow / Normal / Max),
- curves: v^2 x curvature <= lateral grip  ->  v <= sqrt(a_lat / curvature),
- sharp corners at Reach points: the corner is rounded with a small radius (corner_cut_m),
- spinning: a module's speed is the robot speed plus rotation speed x module distance from the
  center, and must stay under top speed  ->  v <= v_top / (1 + |dheading/ds| x r_module),
- bumps (estimated safe crossing speed) and defense zones (fraction of top speed),
- zero at the start, the end and every Stop point.

Acceleration available at speed v (the friction circle):
- motors: torque falls as speed rises (straight-line motor curve, scaled to the realistic
  top speed) and includes weight transfer (sim/drivetrain.py axle_limited_accel),
- grip: total acceleration sqrt(a_long^2 + a_lat^2) <= min(mu g, tipping limit).
- spinning up: turning faster takes torque (I x angular acceleration), which comes out of the
  same wheel force, so a = F / (m + I |dheading/ds| / r) while the heading is changing.
Braking uses the full current-limited torque (motors can brake at any speed); gearbox friction
helps the robot slow down, so the braking force is torque x ratio / (efficiency x radius).
Turning time: a heading change can't happen faster than a trapezoid turn (top turn rate
v_top / r_module, turn acceleration from the wheel force). If the drive would be quicker, the
robot drives that stretch slower; a turn in place adds the time as a pause.
Pauses: turns in place, actions at a point (pick up, score, climb, wait) and the fixed delay of a
defense zone. The robot stands still; only the electronics draw current (insert_pauses).
Corners: Reach corners are rounded in the path itself (sim/path.py round_corners).
Battery (Phase 6): the accel and brake tables come from sim/powertrain.py (motors + sagging
battery); electrical_samples adds voltage and current to every sample; SupplyTimer follows the
Phoenix 6 supply lower limit in the forward pass.
Not modeled yet: wheel steering time, an off-center CG.
"""

import math
from dataclasses import dataclass

from sim.drivetrain import G, IN, LB, axle_limited_accel, resolve_robot
from sim.geometry import _overlap, convex_hull, footprint, robot_size
from sim.parts import load_parts
from sim.path import wrap_deg
from sim.powertrain import MODULES, Powertrain

SPEED_TABLE_STEPS = 200
CURVATURE_WINDOW_M = 0.10  # half-width used to measure curvature (smooths sampling noise)
KINK_DEG = 2.0
IN_PLACE_M = 0.05  # heading changes within this distance are turns in place  # direction changes smaller than this at a waypoint are ignored


@dataclass
class DriveModel:
    mass: float  # kg
    inertia: float  # kg m^2 about the vertical axis (ESTIMATE: uniform box the size of the bumpers)
    turn_accel: float  # rad/s^2, most angular acceleration
    turn_rate: float  # rad/s, most turning speed (every module at top speed)
    top_speed: float  # m/s, realistic
    a_grip: float  # m/s^2, most total acceleration grip/tipping allow (friction circle radius)
    r_module: float  # m, center to wheel contact point
    accel_table: list  # (speed, longitudinal accel with motors, battery and weight transfer)
    brake: float  # m/s^2, braking limit from a stop at full current
    robot: dict
    motion: dict
    brake_table: list | None = None  # (speed, braking accel)
    low_table: list | None = None  # accel_table with the supply lower limit (None: not used)
    supply_limited: list | None = None  # per accel_table row: is full throttle supply-limited?
    powertrain: Powertrain | None = None
    supply_lower_time_s: float = 0.0
    low_limited: list | None = None  # per low_table row: still supply-limited at the lower limit?
    full_throttle: list | None = None  # (speed, bus volts, battery amps) with every motor at its limit
    traction_accel: float = 0.0  # m/s^2, mu x g
    tip_accel: float = 0.0  # m/s^2, g x half wheelbase / CG height (weaker direction)

    def accel_at(self, v: float, low: bool = False) -> float:
        """Most forward acceleration at speed v, straight line (interpolated from the table)."""
        return _interp(self.low_table if low and self.low_table else self.accel_table, v)

    def brake_at(self, v: float) -> float:
        return _interp(self.brake_table, v) if self.brake_table else self.brake

    def supply_limited_at(self, v: float) -> bool:
        if not self.supply_limited:
            return False
        step = self.accel_table[1][0] - self.accel_table[0][0]
        return self.supply_limited[min(len(self.supply_limited) - 1, max(0, round(v / step)))]


def _interp(table: list, v: float) -> float:
    if v <= 0:
        return table[0][1]
    if v >= table[-1][0]:
        return table[-1][1]
    step = table[1][0] - table[0][0]
    i = min(len(table) - 2, int(v / step))
    (v0, a0), (v1, a1) = table[i], table[i + 1]
    return a0 + (a1 - a0) * (v - v0) / (v1 - v0)


class SupplyTimer:
    """Phoenix 6 supply lower limit, followed along the forward pass: once full throttle has been
    supply-limited for supply_lower_time_s, the limit drops to the lower limit until the current
    falls below it (here: until the robot stops pushing at full throttle, or the motors no longer
    reach the lower limit, e.g. near top speed)."""

    def __init__(self, model: "DriveModel"):
        self.model = model
        self.limited_s = 0.0
        self.low = False

    def accel(self, v: float) -> float:
        return self.model.accel_at(v, low=self.low)

    def advance(self, v: float, dt: float, full_throttle: bool):
        if not full_throttle:
            self.limited_s, self.low = 0.0, False
        elif self.low:
            if not _row_flag(self.model.low_limited, self.model.accel_table, v):
                self.limited_s, self.low = 0.0, False
        elif self.model.supply_limited_at(v):
            self.limited_s += dt
            if self.limited_s >= self.model.supply_lower_time_s:
                self.low = True
        else:
            self.limited_s = 0.0


def _row_flag(flags, table, v):
    if not flags:
        return False
    step = table[1][0] - table[0][0]
    return flags[min(len(flags) - 1, max(0, round(v / step)))]


def build_model(settings: dict | None = None) -> DriveModel:
    parts = load_parts()
    robot = resolve_robot(settings)
    motion = parts["defaults"]["motion"]
    mass = (robot["robot_weight_lb"] + robot["bumper_weight_lb"] + robot["battery_weight_lb"]) * LB
    h = robot["cg_height_in"] * IN
    mu = robot["wheel_cof"]
    half_l = (robot["frame_length_in"] / 2 - robot["wheel_inset_in"]) * IN
    half_w = (robot["frame_width_in"] / 2 - robot["wheel_inset_in"]) * IN
    half = min(half_l, half_w)  # weight transfer: use the weaker direction (any travel direction)

    # Wheel force at every speed from the motors and the sagging battery (sim/powertrain.py).
    pt = Powertrain.from_robot(robot, parts)
    top = pt.top_speed()
    battery = pt.battery

    def accel_with_force(force):
        return axle_limited_accel(mass, half, h, mu, force)["accel"]

    lower = battery["supply_lower_limit_a"]
    use_lower = bool(battery["supply_limit_a"] and lower and battery["supply_lower_time_s"] > 0
                     and lower < battery["supply_limit_a"])
    table, brakes, limited, low_table, low_limited, full_bus = [], [], [], [], [], []
    guess = guess_low = guess_brake = None
    for i in range(SPEED_TABLE_STEPS + 1):
        v = top * i / SPEED_TABLE_STEPS
        d = pt.drive(v, guess=guess)
        guess = d["bus_v"]
        table.append((v, accel_with_force(d["force_n"])))
        limited.append(d["limit"] == "supply")
        full_bus.append((v, d["bus_v"], d["total_a"]))
        b = pt.brake(v, guess=guess_brake)
        guess_brake = b["bus_v"]
        brakes.append((v, accel_with_force(b["force_n"])))
        if use_lower:
            d = pt.drive(v, supply_limit=lower, guess=guess_low)
            guess_low = d["bus_v"]
            low_table.append((v, accel_with_force(d["force_n"])))
            low_limited.append(d["limit"] == "supply")
    launch_force = pt.drive(0.0)["force_n"]
    a_grip = min(mu * G, G * half / h)
    r_module = math.hypot(half_l, half_w)
    outer_l = (robot["frame_length_in"] + 2 * robot["bumper_thickness_in"]) * IN
    outer_w = (robot["frame_width_in"] + 2 * robot["bumper_thickness_in"]) * IN
    inertia = mass * (outer_l ** 2 + outer_w ** 2) / 12
    wheel_force = min(launch_force, mu * mass * G / 4)
    turn_accel = 4 * wheel_force * r_module / inertia
    model = DriveModel(mass, inertia, turn_accel, top / r_module, top, a_grip, r_module, table, brakes[0][1], robot,
                       motion, brakes, low_table or None, limited, pt, battery["supply_lower_time_s"],
                       low_limited or None, full_bus, mu * G, G * half / h)
    return model


def turn_time(angle: float, model: DriveModel) -> float:
    """Shortest time to turn `angle` radians from not turning to not turning (trapezoid)."""
    w, a = model.turn_rate, model.turn_accel
    if angle <= 0:
        return 0.0
    if angle >= w * w / a:
        return angle / w + w / a
    return 2 * math.sqrt(angle / a)


def speed_caps(sampled: dict, path: dict, model: DriveModel, field: dict | None, zones: list,
               rates: list | None = None) -> list[dict]:
    """The speed cap at each sample, with the reason for it (for the data window and tests)."""
    samples = sampled["samples"]
    n = len(samples)
    motion = model.motion
    fractions = motion["speed_mode_fraction"]
    segments = path["segments"]
    caps = [{"v": model.top_speed * fractions.get(segments[s["segment"]]["speed_mode"], 1.0), "why": "speed mode"}
            if segments else {"v": model.top_speed, "why": "top speed"} for s in samples]

    def lower(i, v, why):
        if v < caps[i]["v"]:
            caps[i] = {"v": v, "why": why}

    # Curves (Reach corners are already rounded into arcs, so they count as curves).
    for i, k in enumerate(path_curvature(samples)):
        if k > 1e-6:
            lower(i, math.sqrt(model.a_grip / k), "curve")

    # Corners left sharp (a reversal, or rounding turned off) need a stop.
    for j in range(1, len(path["waypoints"]) - 1):
        if corner_angle(samples, sampled["waypoint_s"][j]) > math.radians(KINK_DEG) and not any(
                s["k"] > 0 for s in samples[max(0, nearest_index(samples, sampled["waypoint_s"][j]) - 2):
                                            nearest_index(samples, sampled["waypoint_s"][j]) + 3] if "k" in s):
            lower(nearest_index(samples, sampled["waypoint_s"][j]), 0.0, "sharp corner")

    # Spinning shares module speed with driving.
    for i in range(n):
        rate = rates[i] if rates is not None else heading_rate(samples, i)  # rad per meter
        if rate > 1e-9:
            lower(i, model.top_speed / (1 + rate * model.r_module), "spinning")

    # Bumps: safe crossing speed, lower for a high center of gravity.
    if field:
        size = robot_size(model.robot)
        bump_speed = motion["bump_safe_speed_m_s"] * min(1.0, math.sqrt(motion["bump_reference_cg_in"] / model.robot["cg_height_in"]))
        bumps = [convex_hull([tuple(p) for p in e["shape"]["polygon"]]) for e in field["elements"] if e["type"] == "bump"]
        for i, s in enumerate(samples):
            box = footprint(s["x"], s["y"], s["heading_deg"], size["length"], size["width"])
            if any(_overlap(box, b) for b in bumps):
                lower(i, bump_speed, "bump")

    # Defense zones.
    for zone in zones:
        for i, s in enumerate(samples):
            if inside(s["x"], s["y"], zone["polygon"]):
                lower(i, model.top_speed * zone.get("speed_cap_fraction", 1.0), "defense zone")

    # Rest at the start, the end and Stop points.
    caps[0] = {"v": 0.0, "why": "start"}
    caps[-1] = {"v": 0.0, "why": "stop"}
    for j, w in enumerate(path["waypoints"][1:-1], start=1):
        if w.get("stop"):
            caps[nearest_index(samples, sampled["waypoint_s"][j])] = {"v": 0.0, "why": "stop"}
    return caps


def solve_profile(s_values: list, caps: list, accel_at, brake_at, lateral) -> dict:
    """Forward/backward passes. accel_at(v) and brake_at(v) are the straight-line limits;
    lateral["k"][i] is the curvature at sample i, used to share grip (friction circle) with
    lateral["a_grip"]; optional lateral["scale"][i] scales the drive limits (spinning up);
    optional lateral["timer"] (SupplyTimer) follows the supply lower limit in the forward pass."""
    n = len(s_values)
    v_cap = list(caps)
    scale = lateral.get("scale") or [1.0] * n

    def available(limit, v, i):
        a_lat = v * v * lateral["k"][i]
        room = lateral["a_grip"] ** 2 - a_lat ** 2
        return 0.0 if room <= 0 else min(limit * scale[i], math.sqrt(room))

    def step(v0, limit, near, far, ds):
        """Fastest speed after one step from v0, with grip holding at both ends of the step
        (the far end is faster, so it needs more sideways grip). Bisection only when the far
        end is short of grip, which happens near the grip limit in curves."""
        a = available(limit, v0, near)
        v1 = math.sqrt(v0 * v0 + 2 * a * ds)
        if (v1 * v1 - v0 * v0) / (2 * ds) <= available(limit, v1, far) + 1e-12:
            return v1, a
        low, high = v0, v1  # needed accel rises with v, available falls: one crossing
        for _ in range(30):
            mid = (low + high) / 2
            if (mid * mid - v0 * v0) / (2 * ds) <= available(limit, mid, far):
                low = mid
            else:
                high = mid
        return low, (low * low - v0 * v0) / (2 * ds)

    fwd = [0.0] * n
    fwd[0] = v_cap[0]
    timer = lateral.get("timer")
    for i in range(n - 1):
        ds = s_values[i + 1] - s_values[i]
        motor_limit = timer.accel(fwd[i]) if timer else accel_at(fwd[i])
        reach, a = step(fwd[i], motor_limit, i, i + 1, ds)
        fwd[i + 1] = min(v_cap[i + 1], reach)
        if timer:
            avg = (fwd[i] + fwd[i + 1]) / 2
            dt = ds / avg if avg > 1e-9 else 2 * math.sqrt(ds / max(a, 1e-9))
            # Full throttle: still speeding up, and the motors (not curve grip) set the pace.
            motors_binding = a >= motor_limit * scale[i] - 1e-9
            timer.advance(fwd[i], dt, full_throttle=reach < v_cap[i + 1] and motors_binding)
    bwd = [0.0] * n
    bwd[-1] = v_cap[-1]
    for i in range(n - 1, 0, -1):
        ds = s_values[i] - s_values[i - 1]
        back, _ = step(bwd[i], brake_at(bwd[i]), i, i - 1, ds)
        bwd[i - 1] = min(v_cap[i - 1], back)

    v = [min(f, b) for f, b in zip(fwd, bwd)]
    t = [0.0]
    for i in range(n - 1):
        ds = s_values[i + 1] - s_values[i]
        avg = (v[i] + v[i + 1]) / 2
        if avg > 1e-9:
            t.append(t[-1] + ds / avg)
        else:
            # At rest at both ends of the step: speed up for half, brake for half.
            a = max(1e-9, min(accel_at(0.0), brake_at(0.0)) * scale[i])
            t.append(t[-1] + 2 * math.sqrt(ds / a))
    phase = []
    for i in range(n):
        if v[i] >= v_cap[i] - 1e-6:
            phase.append("cruise")
        elif fwd[i] <= bwd[i]:
            phase.append("accel")
        else:
            phase.append("brake")
    return {"v": v, "t": t, "phase": phase}


def simulate_path(sampled: dict, path: dict, settings: dict | None, field: dict | None = None, zones: list | None = None) -> dict:
    """Speed and time along a sampled path. Returns per-sample v, t, phase and a summary."""
    samples = sampled["samples"]
    samples[:] = [s for s in samples if not s.pop("pause_copy", False)]  # simulated before: start clean
    if len(samples) < 2:
        return {"time_s": 0.0, "samples": samples, "events": [], "zone_delay_s": 0.0, "action_time_s": 0.0,
                "pauses": [], "battery": None}
    model = build_model(settings)
    zones = zones or []
    keys = sampled.get("heading_keys") or []

    # Heading changes squeezed into a few centimeters are turns in place: the robot stops and
    # turns (a pause below), so those samples don't count as "spinning while driving".
    rates = [heading_rate(samples, i) for i in range(len(samples))]
    in_place = []
    for (sa, ha), (sb, hb) in zip(keys, keys[1:]):
        if sb - sa <= IN_PLACE_M and abs((hb - ha + 540) % 360 - 180) > 1e-6:
            ia, ib = nearest_index(samples, sa - 0.03), nearest_index(samples, sb + 0.03)
            for i in range(ia, ib + 1):
                rates[i] = 0.0
            in_place.append((nearest_index(samples, sa), abs(math.radians((hb - ha + 540) % 360 - 180)), sb, hb))

    caps = speed_caps(sampled, path, model, field, zones, rates)
    s_values = [s["s"] for s in samples]
    lateral = {
        "k": path_curvature(samples),
        "a_grip": model.a_grip,
        # Spinning up takes torque: a = F / (m + I |dheading/ds| / r).
        "scale": [model.mass / (model.mass + model.inertia * rates[i] / model.r_module) for i in range(len(samples))],
    }

    def solve():
        if model.low_table:
            lateral["timer"] = SupplyTimer(model)
        return solve_profile(s_values, [c["v"] for c in caps], model.accel_at, model.brake_at, lateral)

    result = solve()

    # Turning time: between heading keys, the drive can't be quicker than the turn. Longer
    # stretches get a lower speed cap; a turn in place stops the robot and adds a pause.
    slowed = False
    for (sa, ha), (sb, hb) in zip(keys, keys[1:]):
        need = turn_time(abs(math.radians((hb - ha + 540) % 360 - 180)), model)
        if need <= 0 or sb - sa <= IN_PLACE_M:
            continue
        ia, ib = nearest_index(samples, sa), nearest_index(samples, sb)
        if result["t"][ib] - result["t"][ia] < need - 1e-6:
            v_turn = (sb - sa) / need
            for i in range(ia, ib + 1):
                if v_turn < caps[i]["v"]:
                    caps[i] = {"v": v_turn, "why": "turning"}
            slowed = True
    for i, *_ in in_place:
        caps[i] = {"v": 0.0, "why": "turning"}
    if slowed or in_place:
        result = solve()
    for i, s in enumerate(samples):
        s.update(v=result["v"][i], t=result["t"][i], phase=result["phase"][i], limit=caps[i]["why"])
    electrical_samples(samples, model, lateral["scale"])
    events = phase_events(samples)

    # Everything the robot stands still for: (sample, seconds, what).
    stops = []
    for i, angle, sb, hb in in_place:
        stops.append((i, turn_time(angle, model), {"kind": "turning", "turn_to_deg": wrap_deg(hb)}))
        for s in samples[i + 1:]:  # it has turned before it drives on
            if s["s"] > sb + 1e-9:
                break
            s["heading_deg"] = wrap_deg(hb)
    for j, w in enumerate(path["waypoints"]):
        i = nearest_index(samples, sampled["waypoint_s"][j]) if w.get("actions") else None
        for action in w.get("actions") or []:
            stops.append((i, action["seconds"], {"kind": "action", "waypoint": j, "action": action}))
    # Defense zones also cost a fixed delay each time the path enters one.
    for zone in zones:
        was_inside = False
        for i, s in enumerate(samples):
            now = inside(s["x"], s["y"], zone["polygon"])
            if now and not was_inside and zone.get("delay_s", 0.0) > 0:
                stops.append((i, zone["delay_s"], {"kind": "defense"}))
            was_inside = now
    pauses = insert_pauses(samples, stops, model, lateral["scale"])
    battery = battery_summary(samples, model)

    def paused(kind):
        return sum(p["t_end"] - p["t_start"] for p in pauses if p["kind"] == kind)

    return {
        "time_s": samples[-1]["t"],
        "zone_delay_s": paused("defense"),
        "action_time_s": paused("action"),
        "pauses": pauses,
        "top_speed_reached_m_s": max(result["v"]),
        "events": events,
        "battery": battery,
        "model": {"top_speed_m_s": model.top_speed, "grip_accel_m_s2": model.a_grip,
                  "brake_accel_m_s2": model.brake, "start_accel_m_s2": model.accel_table[0][1],
                  "turn_rate_rad_s": model.turn_rate, "turn_accel_rad_s2": model.turn_accel,
                  "inertia_kg_m2": model.inertia, "traction_accel_m_s2": model.traction_accel,
                  "tip_accel_m_s2": model.tip_accel},
    }


def insert_pauses(samples: list, stops: list, model: DriveModel, scale: list) -> list[dict]:
    """Put the pauses into the samples: the robot stands still for each, and everything after it
    happens later. stops: [(sample index, seconds, info)], done in order at each sample.

    At the same place this adds the arrival (still braking, so the stop's current is counted) and each
    pause's start and end (speed 0, electronics current only), followed by the original sample with the
    speed and current it drives on with. Added samples are marked pause_copy. Returns the pauses with their times: info + {t_start, t_end, s, x, y}.
    """
    at = {}
    for i, seconds, info in stops:
        at.setdefault(i, []).append((seconds, info))
    battery = model.powertrain.battery  # standing still: the drive motors are off
    resting = {"bus_v": battery["rest_v"] - battery["other_a"] * battery["resistance_ohm"],
               "current_a": battery["other_a"], "motor_a": 0.0}
    out, pauses, shift = [], [], 0.0
    for i, s in enumerate(samples):
        if i in at and i > 0:
            before = samples[i - 1]
            ds = s["s"] - before["s"]
            a = (s["v"] ** 2 - before["v"] ** 2) / (2 * ds) if ds > 0 else 0.0
            r = model.powertrain.demand(s["v"], model.mass * a / max(scale[i], 1e-9) / MODULES)
            currents = {"bus_v": None, "current_a": None, "motor_a": None} if r["collapsed"] else {
                "bus_v": r["bus_v"], "current_a": r["total_a"], "motor_a": r["stator_a"]}
            out.append({**s, **currents, "t": s["t"] + shift, "phase": before["phase"], "pause_copy": True})
        for seconds, info in at.get(i, []):
            start = s["t"] + shift
            shift += seconds
            still = {**s, "v": 0.0, "phase": "pause", "limit": info["kind"], "pause": len(pauses), **resting, "pause_copy": True}
            s["heading_deg"] = info.get("turn_to_deg", s["heading_deg"])
            out += [{**still, "t": start}, {**still, "t": start + seconds, "heading_deg": s["heading_deg"]}]
            pauses.append({**info, "t_start": start, "t_end": start + seconds, "s": s["s"], "x": s["x"], "y": s["y"]})
        s["t"] += shift
        if i in at and i == len(samples) - 1:
            s.update(resting)  # the drive ends with a pause: nothing left to push
        out.append(s)
    samples[:] = out
    return pauses


def electrical_samples(samples: list, model: DriveModel, scale: list) -> None:
    """Battery voltage and currents at every sample of the finished profile.

    The wheels push m x a along the path (more while spinning up: a = F x scale / m), shared
    equally by the four wheels; sideways grip in curves comes from the tires, not the drive motors,
    so it costs no current. Adds bus_v (battery volts), current_a (from the battery) and motor_a
    (stator, one drive motor) to each sample.

    (None, None, None) where the battery can't deliver the push at all (its voltage collapses).
    """
    pt = model.powertrain
    n = len(samples)
    guess = None
    for i, s in enumerate(samples):
        j = min(i, n - 2)
        ds = samples[j + 1]["s"] - samples[j]["s"]
        a = (samples[j + 1]["v"] ** 2 - samples[j]["v"] ** 2) / (2 * ds) if ds > 0 else 0.0
        force = model.mass * a / max(scale[i], 1e-9) / MODULES
        r = pt.demand(s["v"], force, guess=guess)
        if r["collapsed"]:
            s.update(bus_v=None, current_a=None, motor_a=None)
            guess = None
            continue
        guess = r["bus_v"]
        s.update(bus_v=r["bus_v"], current_a=r["total_a"], motor_a=r["stator_a"])


def battery_summary(samples: list, model: DriveModel) -> dict:
    """Lowest voltages, peak currents and energy over the finished timeline, pauses included.

    Two lowest voltages are reported:
    - following the profile (the push the robot really uses), and
    - full throttle: every drive motor at its limit at the speeds this path reaches. A driver at full
      stick (or a saturated velocity loop) asks for this, even when the front wheels are slipping as
      weight shifts back. The brownout warning uses this one, because it is the one that happens.
    Energy is what the battery gives up: resting voltage x current (the battery's own heat
    included); energy put back while braking (regen) is reported separately.
    """
    pt = model.powertrain
    rest_v = pt.battery["rest_v"]
    good = [s for s in samples if s["bus_v"] is not None]
    used = drawn = 0.0
    for p, q in zip(samples, samples[1:]):
        if p["current_a"] is None or q["current_a"] is None:
            continue
        dt = q["t"] - p["t"]
        for c in (p["current_a"], q["current_a"]):
            if c >= 0:
                used += rest_v * c * dt / 2
            else:
                drawn += rest_v * -c * dt / 2
    lowest = min(good, key=lambda s: s["bus_v"]) if good else None
    fastest = max(s["v"] for s in samples)
    full = [row for row in model.full_throttle if row[0] <= fastest + 1e-9] or model.full_throttle[:1]
    full_low = min(full, key=lambda row: row[1])
    brownout_v = pt.battery["brownout_v"]
    return {
        "min_bus_v": lowest["bus_v"] if lowest else None,
        "min_bus_t": lowest["t"] if lowest else None,
        "peak_current_a": max(s["current_a"] for s in good) if good else None,
        "full_throttle_min_bus_v": full_low[1],
        "full_throttle_min_at_m_s": full_low[0],
        "full_throttle_peak_current_a": max(row[2] for row in full),
        "energy_wh": used / 3600,
        "regen_wh": drawn / 3600,
        "brownout_v": brownout_v,
        "rest_v": rest_v,
        "brownout": len(good) < len(samples) or full_low[1] < brownout_v,
    }


# ---------- Path geometry helpers ----------

def path_curvature(samples: list) -> list[float]:
    """Exact curvature from sim/path.py when it's there; otherwise measured from the points."""
    if samples and all("k" in s for s in samples):
        return [s["k"] for s in samples]
    return curvatures(samples)


def curvatures(samples: list) -> list[float]:
    """|d(direction)/ds| at each sample, measured over +-CURVATURE_WINDOW_M within a segment."""
    n = len(samples)
    if n < 3:
        return [0.0] * n
    spacing = max(1e-6, (samples[-1]["s"] - samples[0]["s"]) / (n - 1))
    w = max(1, round(CURVATURE_WINDOW_M / spacing))
    out = []
    for i in range(n):
        seg = samples[i]["segment"]
        a = max(0, i - w)
        b = min(n - 1, i + w)
        while samples[a]["segment"] != seg:
            a += 1
        while samples[b]["segment"] != seg:
            b -= 1
        if b - a < 2:
            out.append(0.0)
            continue
        m = (a + b) // 2
        d1 = direction(samples[a], samples[m])
        d2 = direction(samples[m], samples[b])
        if d1 is None or d2 is None:
            out.append(0.0)
            continue
        turn = abs(math.atan2(math.sin(d2 - d1), math.cos(d2 - d1)))
        out.append(turn / ((samples[b]["s"] - samples[a]["s"]) / 2))
    return out


def direction(p, q):
    dx, dy = q["x"] - p["x"], q["y"] - p["y"]
    return None if dx == 0 and dy == 0 else math.atan2(dy, dx)


def corner_angle(samples: list, s_corner: float, reach: float = 0.06) -> float:
    """Change of travel direction at a waypoint, from short pieces before and after it."""
    i = nearest_index(samples, s_corner)
    before = nearest_index(samples, s_corner - reach)
    after = nearest_index(samples, s_corner + reach)
    if before == i or after == i:
        return 0.0
    d1 = direction(samples[before], samples[i])
    d2 = direction(samples[i], samples[after])
    if d1 is None or d2 is None:
        return 0.0
    return abs(math.atan2(math.sin(d2 - d1), math.cos(d2 - d1)))


def heading_rate(samples: list, i: int) -> float:
    """How fast the heading turns per meter of path at sample i (rad/m)."""
    j, k = max(0, i - 1), min(len(samples) - 1, i + 1)
    ds = samples[k]["s"] - samples[j]["s"]
    if ds <= 0:
        return 0.0
    dh = math.radians(samples[k]["heading_deg"] - samples[j]["heading_deg"])
    dh = math.atan2(math.sin(dh), math.cos(dh))
    return abs(dh) / ds


def nearest_index(samples: list, s: float) -> int:
    lo, hi = 0, len(samples) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if samples[mid]["s"] < s:
            lo = mid + 1
        else:
            hi = mid
    if lo > 0 and abs(samples[lo - 1]["s"] - s) < abs(samples[lo]["s"] - s):
        return lo - 1
    return lo


def inside(x: float, y: float, polygon: list) -> bool:
    hit = False
    for (xi, yi), (xj, yj) in zip(polygon, polygon[-1:] + polygon[:-1]):
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            hit = not hit
    return hit


def phase_events(samples: list) -> list[dict]:
    """Where the robot switches between accelerating, cruising and braking (for markers)."""
    events = []
    for a, b in zip(samples, samples[1:]):
        if a["phase"] != b["phase"]:
            events.append({"s": b["s"], "x": b["x"], "y": b["y"], "from": a["phase"], "to": b["phase"], "v": b["v"]})
    return events
