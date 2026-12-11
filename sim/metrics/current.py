"""Highest current drawn from the battery."""

METRIC = {"id": "current", "label": "Peak battery current", "kind": "number", "unit": "A", "order": 60,
          "help": "The most current the battery gives on this path while following it; full throttle "
                  "(every drive motor at its limit) is the worst case."}


def compute(ctx):
    b = ctx.motion.get("battery")
    if not b or b["peak_current_a"] is None:
        return None
    return {"value": b["peak_current_a"], "detail": f"full stick at these speeds: {b['full_throttle_peak_current_a']:.0f} A"}
