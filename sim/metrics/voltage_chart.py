"""Battery voltage over time (chart)."""

METRIC = {"id": "voltage_chart", "label": "Battery voltage", "kind": "chart", "unit": "V", "order": 110,
          "help": "Battery voltage while following the path, with the resting and brownout lines.",
          "note": "Above Resting: braking puts energy back in the battery (regen). Those peaks are an upper "
                  "bound: they assume the robot code brakes actively (not brake mode)."}


def compute(ctx):
    b = ctx.motion.get("battery")
    if not b:
        return None
    return {"x": "t", "y": "bus_v", "lines": [{"value": b["rest_v"], "label": "Resting", "level": "info"},
                                              {"value": b["brownout_v"], "label": "Brownout", "level": "bad"}]}
