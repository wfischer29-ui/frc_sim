"""How much of the time the wheels are at the edge of their grip."""

METRIC = {"id": "wheel_slip", "label": "Time at the grip limit", "kind": "number", "unit": "%", "order": 50,
          "help": "Share of the path time the wheels use 98% or more of their grip (μ × g), so any more push "
                  "would make them slip. A fast path spends its braking and tight curves here."}


def compute(ctx):
    grip = ctx.motion["model"]["traction_accel_m_s2"]
    samples = ctx.samples
    edge = total = 0.0
    for i, (p, q) in enumerate(zip(samples, samples[1:])):
        dt = q["t"] - p["t"]
        total += dt
        if ctx.accel_total[i] >= 0.98 * grip:
            edge += dt
    if total <= 0:
        return None
    peak = 100 * max(ctx.accel_total) / grip
    return {"value": 100 * edge / total, "detail": f"closest: {peak:.0f}% of the grip (more would slip)"}
