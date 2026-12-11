"""How close the robot comes to tipping over."""

METRIC = {"id": "tipping_margin", "label": "Tipping margin", "kind": "number", "unit": "%", "order": 40,
          "help": "How far the hardest push on this path stays below the push that would tip the robot "
                  "(acceleration × CG height > g × half the wheelbase). The fastest path drives up to the lower of "
                  "grip and tipping, so 0% means tipping (a high CG), not grip, sets the robot's limit."}


def compute(ctx):
    model = ctx.motion["model"]
    tip = model["tip_accel_m_s2"]
    peak = max(ctx.accel_total)
    margin = max(0.0, 100 * (1 - peak / tip))  # the profile never goes past tipping (tested)
    shown = min(peak, tip)  # never print a push above the tipping limit because of rounding
    detail = f"hardest push {shown / 9.80665:.2f} g (speeding up and turning together), tips at {tip / 9.80665:.2f} g"
    if tip < model["traction_accel_m_s2"] and margin < 1:
        detail += " · 0% = driven right at the tipping limit, never past it. Tipping, not grip, sets the limit: a lower CG would be faster"
    return {"value": margin, "detail": detail, "level": "warn" if margin < 5 else "ok"}
