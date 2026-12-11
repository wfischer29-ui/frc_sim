"""Battery energy used by the drivetrain on this path."""

METRIC = {"id": "energy", "label": "Energy used", "kind": "number", "unit": "Wh", "order": 70,
          "help": "Energy the battery gives up driving this path (its own heat included), from the drive motors "
                  "and the other loads. Energy put back while braking is shown separately."}


def compute(ctx):
    b = ctx.motion.get("battery")
    if not b:
        return None
    return {"value": b["energy_wh"], "detail": f"{b['regen_wh']:.2f} Wh put back while braking"}
