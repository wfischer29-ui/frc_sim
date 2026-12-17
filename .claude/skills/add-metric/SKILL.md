---
name: add-metric
description: Add a metric (a number, warning or chart about a driven path) to 5924 Simulator's Charts & data window. Use when the user asks to show, measure or warn about something new for a path (e.g. "show average speed", "warn when the robot spins faster than X").
---

# Add a metric

A metric is **one file** in `sim/metrics/`. The server runs every file it finds on each analyzed
path (`/api/path/analyze` → `metrics`), and the Charts & data window shows any metric generically.
Nothing else needs to change. The format is documented at the top of `sim/metrics/__init__.py`.

## Steps

1. **Agree what it means.** One sentence a teammate understands, plus the unit. If it's physics,
   write the formula down and how to check it by hand (CLAUDE.md: every physics result needs a
   hand calculation or a comparison).
2. **Check the data is there.** `MetricContext` (in `sim/metrics/__init__.py`) gives:
   - `ctx.samples`: every 2 cm along the path: `s, x, y, heading_deg, v, t, phase, limit, bus_v,
     current_a, motor_a` (and `lap` for loops),
   - `ctx.motion`: `time_s`, `top_speed_reached_m_s`, `zone_delay_s`, `battery` (lowest volts,
     full-throttle volts and amps, energy, regen, brownout), `model` (top speed, grip, tipping, ...),
   - `ctx.accel_long`, `ctx.accel_lat`, `ctx.accel_total` (m/s² per sample),
   - `ctx.path`, `ctx.zones`, and `ctx.resimulate(zones)` to drive the same path again (slow:
     use only when needed, like `defense_cost.py`).
   If something is missing, add it to `sim/profile.py` (SI units), not to the metric.
3. **Write `sim/metrics/<id>.py`**, copying the closest existing metric:
   - `METRIC = {"id", "label", "kind", "unit", "order", "help"}`. `id` = file name.
     Optional `"settings": "battery"` adds a link to that group of Robot settings.
     `kind`: `number`, `warning` (shown only when it fires) or `chart`.
     `unit`: one of `s, m/s, V, A, Wh, %, ""` (the page converts m/s to ft/s; add a unit to
     `UNITS` and to `DIGITS` in `web/js/plan_summary_view.js` only if really needed).
   - `compute(ctx)` returns `{"value", "detail", "level"}` (`level`: `ok`, `warn`, `bad`), or
     `None` when it doesn't apply to this path. Values in SI. Keep `detail` short and free of
     speeds or lengths (they wouldn't follow the Imperial/Metric toggle).
   - A chart returns `{"x": sample field, "y": sample field, "lines": [{"value", "label"}]}`.
4. **Test it** in `tests/test_metrics.py`: at least one case with the hand calculation written in
   a comment, and a case where it returns `None` if it can. `test_every_metric_file_is_valid`
   checks the format automatically.
5. **Look at it**: run the site, open a plan, read the Charts & data window (hover for the help).
6. **Write it down**: one line in `docs/PHYSICS.md` if it's physics.

## Pitfalls

- A metric must never change the simulation; it only reads.
- Don't put a spec number in a metric: read it from `ctx.motion["model"]` or the parts files.
- Slow metrics slow every edit (analysis runs on every change): avoid `resimulate` unless needed.
- If `compute` raises, the server shows "Metric error" for it and keeps the others. Fix the cause.
