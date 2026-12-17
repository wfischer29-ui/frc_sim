"""Metrics: one small file per metric (Phase 6). Adding a metric = adding one file here.

Every module in this folder that defines METRIC is a metric:

    METRIC = {
        "id": "energy",                 # unique, the file name without .py
        "label": "Energy",              # what the Charts & data window shows
        "kind": "number",               # "number", "warning" (shown only when it fires) or "chart"
        "unit": "Wh",                   # s, m/s, V, A, Wh, %, or "" (the page converts m/s)
        "order": 60,                    # position in the list (small first)
        "help": "What it means, in one sentence (tooltip).",
        "note": "Optional: one short line always shown under a chart (for what the tooltip can't hide).",
        "settings": "battery",          # optional: link to the Robot settings group it depends on
    }

    def compute(ctx: MetricContext) -> dict | None:
        return {"value": 1.23, "detail": "short text under the number", "level": "ok"}

compute returns None when the metric doesn't apply to this path. "level" is "ok", "warn" or
"bad" (colors the number). A chart returns {"x": sample field, "y": sample field, "lines": [...]}
instead of a value; the page draws it from the per-sample data. The add-metric skill
(.claude/skills/add-metric/SKILL.md) describes the steps and the test every metric needs.
"""

import copy
import importlib
import math
import pkgutil
from dataclasses import dataclass, field
from functools import cached_property

from sim.profile import path_curvature

KINDS = ("number", "warning", "chart")
SETTINGS_GROUPS = ("battery",)  # data-group headings in web/js/robot_settings.js
UNITS = ("s", "m/s", "V", "A", "Wh", "%", "")


@dataclass
class MetricContext:
    """Everything a metric may use about one analyzed path."""

    samples: list  # per sample: s, x, y, heading_deg, v, t, phase, limit, bus_v, current_a, motor_a
    motion: dict  # sim.profile.simulate_path result (time_s, battery, model, ...)
    path: dict  # the drawn path (plan format, cycle already unrolled)
    zones: list = field(default_factory=list)  # defense zones of the plan
    resimulate: object = None  # resimulate(zones) -> motion result for the same path (or None)

    @cached_property
    def accel_long(self) -> list[float]:
        """Acceleration along the path at each sample (m/s², negative = braking)."""
        s, n = self.samples, len(self.samples)
        out = []
        for i in range(n):
            j = min(i, n - 2)
            ds = s[j + 1]["s"] - s[j]["s"]
            out.append((s[j + 1]["v"] ** 2 - s[j]["v"] ** 2) / (2 * ds) if ds > 0 else 0.0)
        return out

    @cached_property
    def accel_lat(self) -> list[float]:
        """Sideways (centripetal) acceleration at each sample: v² × curvature (m/s²)."""
        return [s["v"] ** 2 * k for s, k in zip(self.samples, path_curvature(self.samples))]

    @cached_property
    def accel_total(self) -> list[float]:
        return [math.hypot(a, b) for a, b in zip(self.accel_long, self.accel_lat)]


def load_metrics() -> list[tuple[dict, object]]:
    """All metric modules in this folder, in their display order."""
    found = []
    for info in pkgutil.iter_modules(__path__):
        module = importlib.import_module(f"{__name__}.{info.name}")
        if hasattr(module, "METRIC"):
            found.append((module.METRIC, module.compute))
    return sorted(found, key=lambda m: (m[0].get("order", 100), m[0]["id"]))


def validate_metric(meta: dict) -> list[str]:
    problems = []
    for key in ("id", "label", "kind", "unit", "help"):
        if key not in meta:
            problems.append(f"metric {meta.get('id', '?')}: missing {key}")
    if meta.get("kind") not in KINDS:
        problems.append(f"metric {meta.get('id')}: kind must be one of {KINDS}")
    if meta.get("unit") not in UNITS:
        problems.append(f"metric {meta.get('id')}: unit must be one of {UNITS}")
    if "settings" in meta and meta["settings"] not in SETTINGS_GROUPS:
        problems.append(f"metric {meta.get('id')}: settings must be one of {SETTINGS_GROUPS}")
    return problems


def compute_metrics(ctx: MetricContext) -> list[dict]:
    """Run every metric on one path. A metric that fails is reported, not fatal."""
    results = []
    for meta, compute in load_metrics():
        try:
            out = compute(ctx)
        except Exception as err:  # one broken metric must not hide the others
            out = {"value": None, "detail": f"Metric error: {err}", "level": "warn"}
        if out is None:
            continue
        results.append({"id": meta["id"], "label": meta["label"], "kind": meta["kind"], "unit": meta["unit"],
                        "help": meta["help"], "level": "ok", "detail": "",
                        **{k: meta[k] for k in ("note", "settings") if k in meta}, **out})
    return results


def context_for(sampled: dict, path: dict, settings: dict, field: dict | None, zones: list) -> MetricContext:
    """Build the context the server uses; resimulate re-runs the path with other zones."""
    from sim.profile import simulate_path

    def resimulate(other_zones):
        fresh = copy.deepcopy({"samples": sampled["samples"], "heading_keys": sampled.get("heading_keys"),
                               "waypoint_s": sampled.get("waypoint_s")})
        return simulate_path(fresh, path, settings, field, other_zones)

    return MetricContext(sampled["samples"], sampled["motion"], path, zones or [], resimulate)
