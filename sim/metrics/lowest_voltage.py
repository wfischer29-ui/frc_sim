"""Lowest battery voltage, compared with brownout."""

METRIC = {"id": "lowest_voltage", "label": "Lowest battery voltage", "kind": "number", "unit": "V", "order": 80,
          "help": "Lowest battery voltage at full throttle (every drive motor at its limit) at the speeds of this "
                  "path: what a driver at full stick asks for. Below the brownout voltage the control system cuts motor power."}


def compute(ctx):
    b = ctx.motion.get("battery")
    if not b:
        return None
    low, brownout = b["full_throttle_min_bus_v"], b["brownout_v"]
    level = "bad" if low < brownout else "warn" if low < brownout + 0.5 else "ok"
    follow = f"{b['min_bus_v']:.1f} V following the path" if b["min_bus_v"] is not None else "collapses following the path"
    return {"value": low, "detail": f"brownout {brownout} V · {follow}", "level": level}
