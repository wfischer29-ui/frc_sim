"""Speed over time (chart)."""

METRIC = {"id": "speed_chart", "label": "Speed", "kind": "chart", "unit": "m/s", "order": 100,
          "help": "The robot's speed along the path over time."}


def compute(ctx):
    return {"x": "t", "y": "v", "lines": [{"value": ctx.motion["model"]["top_speed_m_s"], "label": "Top speed"}]}
