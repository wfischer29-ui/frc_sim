"""Time to drive the path (including defense delays)."""

METRIC = {"id": "path_time", "label": "Time", "kind": "number", "unit": "s", "order": 10,
          "help": "How long the path takes, from rest to rest, including defense zone delays."}


def compute(ctx):
    motion = ctx.motion
    delay = motion.get("zone_delay_s") or 0.0
    return {"value": motion["time_s"], "detail": f"incl. {delay:.1f} s defense delay" if delay else ""}
