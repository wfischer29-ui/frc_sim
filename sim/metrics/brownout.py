"""Warning when the battery would brown out on this path."""

METRIC = {"id": "brownout", "label": "Brownout", "kind": "warning", "unit": "", "order": 5, "settings": "battery",
          "help": "The battery voltage would fall below the brownout voltage at full throttle on this path."}


def compute(ctx):
    b = ctx.motion.get("battery")
    if not b or not b["brownout"]:
        return None
    return {"value": f"Battery browns out at full throttle (below {b['brownout_v']} V). Use a better battery, "
                     "lower the current limits, or check the battery settings.", "level": "bad"}
