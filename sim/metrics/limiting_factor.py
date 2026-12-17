"""What holds the robot back most of the time on this path."""

METRIC = {"id": "limiting_factor", "label": "Most time spent", "kind": "number", "unit": "", "order": 30,
          "help": "Share of the path time spent speeding up, braking, or held at a speed cap (and which cap)."}

NAMES = {
    "accel": "speeding up", "brake": "braking", "speed mode": "speed mode", "top speed": "top speed",
    "curve": "curves", "spinning": "spinning", "bump": "bumps", "defense zone": "defense zones",
    "turning": "turning", "action": "actions", "defense": "held up by defense", "sharp corner": "sharp corners",
}


def compute(ctx):
    shares = {}
    samples = ctx.samples
    for p, q in zip(samples, samples[1:]):
        key = p["phase"] if p["phase"] in ("accel", "brake") else p["limit"]
        if key in ("start", "stop"):
            continue
        shares[NAMES.get(key, key)] = shares.get(NAMES.get(key, key), 0.0) + (q["t"] - p["t"])
    total = sum(shares.values())
    if total <= 0:
        return None
    ranked = sorted(shares.items(), key=lambda kv: -kv[1])
    name, share = ranked[0]
    rest = "then " + ", ".join(f"{n} {100 * t / total:.0f}%" for n, t in ranked[1:3])
    return {"value": f"{name} {100 * share / total:.0f}%", "detail": rest if len(ranked) > 1 else ""}
