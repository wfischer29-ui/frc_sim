"""Time the defense zones cost on this path."""

METRIC = {"id": "defense_cost", "label": "Defense cost", "kind": "number", "unit": "s", "order": 90,
          "help": "Extra time because of defense zones: this path with its zones minus the same path with no zones "
                  "(slower driving inside plus each zone's delay)."}


def compute(ctx):
    if not ctx.zones or ctx.resimulate is None:
        return None
    free = ctx.resimulate([])
    cost = ctx.motion["time_s"] - free["time_s"]
    if cost <= 1e-6:
        return None
    return {"value": cost, "detail": f"{100 * cost / free['time_s']:.0f}% slower than with no defense"}
