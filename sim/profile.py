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
Corners: Reach corners are rounded in the path itself (sim/path.py round_corners).
Not modeled yet: battery sag (Phase 6), wheel steering time, an off-center CG.
"""

import math
from dataclasses import dataclass

from sim.drivetrain import G, IN, LB, MotorCurve, axle_limited_accel, resolve_robot
from sim.geometry import _overlap, convex_hull, footprint, robot_size
from sim.parts import load_parts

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
    accel_table: list  # (speed, longitudinal accel with motors and weight transfer)
    brake: float  # m/s^2, braking limit at full current
    robot: dict
    motion: dict

    def accel_at(self, v: float) -> float:
        """Most forward acceleration at speed v, straight line (interpolated from the table)."""
        table = self.accel_table
        if v <= 0:
            return table[0][1]
        if v >= table[-1][0]:
            return table[-1][1]
        step = table[1][0] - table[0][0]
        i = min(len(table) - 2, int(v / step))
        (v0, a0), (v1, a1) = table[i], table[i + 1]
        return a0 + (a1 - a0) * (v - v0) / (v1 - v0)


def build_model(settings: dict | None = None) -> DriveModel:
    parts = load_parts()
    robot = resolve_robot(settings)
    motion = parts["defaults"]["motion"]
    motor = MotorCurve.from_part(parts["motors"][robot["drive_motor"]], robot["motor_mode"])
    ratio = float(robot["drive_ratio"])
    radius = robot["wheel_diameter_in"] * IN / 2
    mass = (robot["robot_weight_lb"] + robot["bumper_weight_lb"] + robot["battery_weight_lb"]) * LB
    h = robot["cg_height_in"] * IN
    eta = robot["drivetrain_efficiency"]
    mu = robot["wheel_cof"]
    half_l = (robot["frame_length_in"] / 2 - robot["wheel_inset_in"]) * IN
    half_w = (robot["frame_width_in"] / 2 - robot["wheel_inset_in"]) * IN
    half = min(half_l, half_w)  # weight transfer: use the weaker direction (any travel direction)

    free = motor.free_speed_rad_s * robot["speed_efficiency"]
    top = free / ratio * radius
    cap = motor.torque_cap(robot["stator_current_limit_a"])

    def accel_with_force(force):
        return axle_limited_accel(mass, half, h, mu, force)["accel"]

    table = []
    for i in range(SPEED_TABLE_STEPS + 1):
        v = top * i / SPEED_TABLE_STEPS
        torque = min(cap, max(0.0, motor.stall_torque_nm * (1 - (v / radius * ratio) / free)))
        table.append((v, accel_with_force(torque * ratio * eta / radius)))
    brake = accel_with_force(cap * ratio / (eta * radius))
    a_grip = min(mu * G, G * half / h)
    r_module = math.hypot(half_l, half_w)
    outer_l = (robot["frame_length_in"] + 2 * robot["bumper_thickness_in"]) * IN
    outer_w = (robot["frame_width_in"] + 2 * robot["bumper_thickness_in"]) * IN
    inertia = mass * (outer_l ** 2 + outer_w ** 2) / 12
    wheel_force = min(cap * ratio * eta / radius, mu * mass * G / 4)
    turn_accel = 4 * wheel_force * r_module / inertia
    return DriveModel(mass, inertia, turn_accel, top / r_module, top, a_grip, r_module, table, brake, robot, motion)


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
    lateral["a_grip"]; optional lateral["scale"][i] scales the drive limits (spinning up)."""
    n = len(s_values)
    v_cap = list(caps)
    scale = lateral.get("scale") or [1.0] * n

    def available(limit, v, i):
        a_lat = v * v * lateral["k"][i]
        room = lateral["a_grip"] ** 2 - a_lat ** 2
        return 0.0 if room <= 0 else min(limit * scale[i], math.sqrt(room))

    fwd = [0.0] * n
    fwd[0] = v_cap[0]
    for i in range(n - 1):
        ds = s_values[i + 1] - s_values[i]
        a = available(accel_at(fwd[i]), fwd[i], i)
        fwd[i + 1] = min(v_cap[i + 1], math.sqrt(fwd[i] ** 2 + 2 * a * ds))
    bwd = [0.0] * n
    bwd[-1] = v_cap[-1]
    for i in range(n - 1, 0, -1):
        ds = s_values[i] - s_values[i - 1]
        a = available(brake_at(bwd[i]), bwd[i], i)
        bwd[i - 1] = min(v_cap[i - 1], math.sqrt(bwd[i] ** 2 + 2 * a * ds))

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
    if len(samples) < 2:
        return {"time_s": 0.0, "samples": samples, "events": [], "zone_delay_s": 0.0}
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
            in_place.append((nearest_index(samples, sa), abs(math.radians((hb - ha + 540) % 360 - 180))))

    caps = speed_caps(sampled, path, model, field, zones, rates)
    s_values = [s["s"] for s in samples]
    lateral = {
        "k": path_curvature(samples),
        "a_grip": model.a_grip,
        # Spinning up takes torque: a = F / (m + I |dheading/ds| / r).
        "scale": [model.mass / (model.mass + model.inertia * rates[i] / model.r_module) for i in range(len(samples))],
    }

    def solve():
        return solve_profile(s_values, [c["v"] for c in caps], model.accel_at, lambda v: model.brake, lateral)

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
    for i, _ in in_place:
        caps[i] = {"v": 0.0, "why": "turning"}
    if slowed or in_place:
        result = solve()
    for i, angle in sorted(in_place):
        extra = turn_time(angle, model)
        result["t"][i:] = [t + extra for t in result["t"][i:]]

    # Defense zones also cost a fixed delay each time the path enters one.
    delay = 0.0
    for zone in zones:
        was_inside = False
        for s in samples:
            now = inside(s["x"], s["y"], zone["polygon"])
            if now and not was_inside:
                delay += zone.get("delay_s", 0.0)
            was_inside = now
    for i, s in enumerate(samples):
        s.update(v=result["v"][i], t=result["t"][i], phase=result["phase"][i], limit=caps[i]["why"])

    return {
        "time_s": result["t"][-1] + delay,
        "zone_delay_s": delay,
        "top_speed_reached_m_s": max(result["v"]),
        "events": phase_events(samples),
        "model": {"top_speed_m_s": model.top_speed, "grip_accel_m_s2": model.a_grip,
                  "brake_accel_m_s2": model.brake, "start_accel_m_s2": model.accel_table[0][1],
                  "turn_rate_rad_s": model.turn_rate, "turn_accel_rad_s2": model.turn_accel,
                  "inertia_kg_m2": model.inertia},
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
