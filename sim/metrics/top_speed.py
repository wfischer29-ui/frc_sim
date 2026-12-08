"""Fastest speed reached on the path, compared with the robot's top speed."""

METRIC = {"id": "top_speed", "label": "Top speed reached", "kind": "number", "unit": "m/s", "order": 20,
          "help": "The fastest the robot goes on this path. Short paths, curves and speed modes keep it below the robot's top speed."}


def compute(ctx):
    reached = ctx.motion["top_speed_reached_m_s"]
    top = ctx.motion["model"]["top_speed_m_s"]
    return {"value": reached, "detail": f"{100 * reached / top:.0f}% of the robot's top speed"}
