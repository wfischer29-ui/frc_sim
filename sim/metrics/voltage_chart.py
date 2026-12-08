"""Battery voltage over time (chart)."""

METRIC = {"id": "voltage_chart", "label": "Battery voltage", "kind": "chart", "unit": "V", "order": 110,
          "help": "Battery voltage while following the path, with the brownout line."}


def compute(ctx):
    b = ctx.motion.get("battery")
    if not b:
        return None
    return {"x": "t", "y": "bus_v", "lines": [{"value": b["brownout_v"], "label": "Brownout", "level": "bad"}]}
