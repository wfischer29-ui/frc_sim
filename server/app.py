"""5924 Simulator local web server.

Serves the page in web/ and a small JSON API. Start it with ./start.command (Mac),
start.bat (Windows), or:  .venv/bin/uvicorn server.app:app --reload
"""

import json
from pathlib import Path

from fastapi import Body, FastAPI, Header, HTTPException, Response
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles

from sim import plans
from sim.auto import auto_result, laps_that_fit
from sim.drivetrain import check_rules, compute_limits, resolve_robot
from sim.geometry import find_collisions, gray_areas
from sim.match_rules import load_match_rules
from sim.metrics import compute_metrics, context_for
from sim.parts import load_parts, load_robot_limits
from sim.path import (MAX_ACTION_S, PLAN_FORMAT, action_problems, expand_cycle, loop_points, sample_path, stop_for_actions,
                      validate_plan)
from sim.profile import simulate_path

ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = ROOT / "web"
SEASONS_DIR = ROOT / "seasons"

app = FastAPI(title="5924 Simulator")


@app.middleware("http")
async def always_revalidate(request, call_next):
    """Make browsers check for newer page files on every load, so updates show up
    immediately (files that haven't changed are still served from the browser's cache)."""
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-cache"
    return response


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/api/seasons")
def list_seasons() -> list[str]:
    """Seasons that have a field file, newest first."""
    return sorted(
        (p.name for p in SEASONS_DIR.iterdir() if (p / "field.json").is_file()),
        reverse=True,
    )


@app.get("/api/seasons/{season}/field")
def get_field(season: str) -> dict:
    if not season.isdigit():
        raise HTTPException(status_code=400, detail="Season must be a year, e.g. 2026")
    path = SEASONS_DIR / season / "field.json"
    if not path.is_file():
        raise HTTPException(status_code=404, detail=f"No field file for season {season}")
    return json.loads(path.read_text())


def _robot(settings: dict) -> dict:
    try:
        return resolve_robot(settings)
    except (ValueError, KeyError, TypeError) as err:
        raise HTTPException(status_code=400, detail=f"Bad robot settings: {err}") from err


@app.get("/api/parts")
def get_parts() -> dict:
    """Motors, swerve modules, default robot settings and height profiles."""
    return load_parts()


@app.get("/api/seasons/{season}/robot-limits")
def get_robot_limits(season: str) -> dict:
    limits = load_robot_limits(season) if season.isdigit() else None
    if limits is None:
        raise HTTPException(status_code=404, detail=f"No robot limits for season {season}")
    return limits


@app.get("/api/seasons/{season}/match-rules")
def get_match_rules(season: str) -> dict:
    """Auto length, starting area, auto points... (404 = not filled in yet: the user types them)."""
    rules = load_match_rules(season) if season.isdigit() else None
    if rules is None:
        raise HTTPException(status_code=404, detail=f"No match rules for season {season}")
    return rules


@app.post("/api/robot/limits")
def robot_limits(settings: dict = Body(default={}), season: str = "2026") -> dict:
    """Speed/acceleration/tipping limits for the robot settings, plus rule warnings."""
    try:
        result = compute_limits(settings)
    except (ValueError, KeyError, TypeError) as err:
        raise HTTPException(status_code=400, detail=f"Can't compute limits: {err}") from err
    result["rule_warnings"] = check_rules(result["robot"], season, load_robot_limits(season))
    return result


# ---------- Plans (drawn paths and zones), saved in plans/ ----------
# The ETag header is the plan's version. A tab sends it back as If-Match when it saves or deletes;
# 412 means another tab changed the plan since. If-None-Match: * = only save if the name is free.

@app.get("/api/plans")
def list_plans() -> list[dict]:
    return plans.list_plans(plans.PLANS_DIR)


@app.get("/api/plans/{name}")
def get_plan(name: str, response: Response) -> dict:
    try:
        found = plans.load_plan_version(name, plans.PLANS_DIR)
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err)) from err
    if found is None:
        raise HTTPException(status_code=404, detail=f"No plan named {name}")
    plan, response.headers["ETag"] = found
    return plan


@app.put("/api/plans/{name}")
def put_plan(name: str, response: Response, plan: dict = Body(...),
             if_match: str | None = Header(default=None), if_none_match: str | None = Header(default=None)) -> dict:
    if plan.get("name") != name:
        raise HTTPException(status_code=400, detail="The plan's name must match the address")
    try:
        response.headers["ETag"] = plans.save_plan(plan, plans.PLANS_DIR, if_match, if_none_match == "*")
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err)) from err
    except plans.PlanConflict as err:
        raise HTTPException(status_code=412, detail=str(err)) from err
    return {"saved": name}


@app.delete("/api/plans/{name}")
def delete_plan(name: str, if_match: str | None = Header(default=None)) -> dict:
    try:
        return {"deleted": plans.delete_plan(name, plans.PLANS_DIR, if_match)}
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err)) from err
    except plans.PlanConflict as err:
        raise HTTPException(status_code=412, detail=str(err)) from err


@app.post("/api/path/analyze")
def analyze_path(body: dict = Body(...), season: str = "2026") -> dict:
    """Sample a drawn path (with headings), find where the robot would hit something, and
    work out the fastest way to drive it (speed and time at every sample).
    Body: {"path": {...}, "robot": {robot settings}, "zones": [defense zones], "auto": null or
    {"length_s": seconds or null}}. With "auto" the result has an `auto` part (sim/auto.py); length_s
    only counts when the season has no match_rules.json."""
    field = get_field(season)
    robot = _robot(body.get("robot") or {})
    try:
        corner_cut = load_parts()["defaults"]["motion"]["corner_cut_m"]
        path = body["path"]
        if path.get("cycle"):
            problems = validate_plan({"format_version": PLAN_FORMAT, "name": "x", "paths": [path]})
            if problems:
                raise HTTPException(status_code=400, detail="; ".join(problems))
        bad = [text for w in path["waypoints"] for a in w.get("actions") or [] for text in action_problems(a)]
        if bad:
            raise HTTPException(status_code=400, detail="; ".join(bad))
        driven = expand_cycle(stop_for_actions(path))  # a loop's laps (and its exit) as one ordinary path
        sampled = sample_path(driven, corner_cut=corner_cut)
    except (KeyError, TypeError, IndexError, AttributeError) as err:
        raise HTTPException(status_code=400, detail=f"Bad path: {err}") from err
    segment_lap = driven.get("segment_lap")
    if segment_lap:
        for sample in sampled["samples"]:
            sample["lap"] = segment_lap[sample["segment"]]  # 0..N-1, or N after the loop (the exit)
    # Every lap drives the same ground, so collisions are checked on laps 1, 2 and the last one
    # (lap 2 covers the corner from one lap into the next, the last one the corner into the exit)
    # and on the exit.
    repeat = path["cycle"]["repeat"] if segment_lap else 0
    checked = [s for s in sampled["samples"] if s.get("lap", 0) < 2 or s.get("lap", 0) >= repeat - 1]
    sampled["collisions"] = find_collisions(field, robot, checked)
    try:
        sampled["motion"] = simulate_path(sampled, driven, body.get("robot") or {}, field, body.get("zones") or [])
    except (ValueError, KeyError, TypeError) as err:
        raise HTTPException(status_code=400, detail=f"Can't simulate this path: {err}") from err
    if segment_lap:
        sampled["cycle"] = cycle_summary(sampled, path)
    # Metrics (sim/metrics/, one file each): numbers, warnings and chart definitions for this path.
    sampled["metrics"] = compute_metrics(
        context_for(sampled, driven, body.get("robot") or {}, field, body.get("zones") or []))
    if body.get("auto") is not None:
        # None until there is something to drive (one point, or two in the same place).
        sampled["auto"] = None if sampled["motion"]["time_s"] <= 0 else analyze_auto(sampled, path, body, robot, field, season, corner_cut)
    return sampled


def analyze_auto(sampled: dict, path: dict, body: dict, robot: dict, field: dict, season: str, corner_cut: float) -> dict:
    typed = body["auto"].get("length_s") if isinstance(body["auto"], dict) else None
    if typed is not None and not (type(typed) in (int, float) and 1 <= typed <= MAX_ACTION_S):
        raise HTTPException(status_code=400, detail=f"The auto length must be from 1 to {MAX_ACTION_S} seconds")
    cycle = sampled.get("cycle")
    loop = cycle and {"repeat": cycle["repeat"], "loop_points": cycle["loop_points"]}
    result = auto_result(sampled["samples"], sampled["motion"], robot, field, load_match_rules(season), typed, loop)
    result["laps_fit"] = None
    if cycle and result["length_s"]:
        def time_for(repeat):
            if repeat == cycle["repeat"]:
                return sampled["motion"]["time_s"]
            driven = expand_cycle(stop_for_actions({**path, "cycle": {**path["cycle"], "repeat": repeat}}))
            again = sample_path(driven, corner_cut=corner_cut)
            return simulate_path(again, driven, body.get("robot") or {}, field, body.get("zones") or [])["time_s"]
        result["laps_fit"] = laps_that_fit(time_for, cycle["repeat"], result["length_s"], cycle["laps"][-1]["time_s"])
    return result


def cycle_summary(sampled: dict, path: dict) -> dict:
    """Lap times of a loop, and the time and length of the drive after it (exit; None if none)."""
    repeat, m = path["cycle"]["repeat"], loop_points(path)
    samples = sampled["samples"]
    laps, start = [], 0.0
    for lap in range(repeat):
        end = max(s["t"] for s in samples if s["lap"] == lap)
        laps.append({"lap": lap + 1, "t_start": start, "t_end": end, "time_s": end - start})
        start = end
    exit_ = None
    if m < len(path["waypoints"]):
        end = samples[-1]["t"]
        exit_ = {"t_start": start, "t_end": end, "time_s": end - start,
                 "length_m": sampled["length_m"] - sampled["waypoint_s"][repeat * m]}
    return {"repeat": repeat, "loop_points": m, "segments_per_lap": m, "laps": laps,
            "lap_length_m": sampled["waypoint_s"][m], "exit": exit_}


@app.post("/api/gray-areas")
def get_gray_areas(robot: dict = Body(default={}), season: str = "2026", heading: float = 0.0) -> dict:
    """Where the robot's center can't go when it faces `heading` degrees."""
    return gray_areas(get_field(season), _robot(robot), heading)


@app.get("/api/docs/kickoff", response_class=PlainTextResponse)
def kickoff_runbook() -> str:
    """docs/KICKOFF.md as text: the Kickoff page renders it as a checklist (one copy of the runbook)."""
    return (ROOT / "docs" / "KICKOFF.md").read_text()


@app.get("/api/docs/data-to-collect", response_class=PlainTextResponse)
def data_to_collect() -> str:
    """docs/DATA_TO_COLLECT.md as text: the Data to collect page renders it as a checklist."""
    return (ROOT / "docs" / "DATA_TO_COLLECT.md").read_text()


# The page itself. Keep this last: the static mount at "/" answers every path not matched above.
@app.get("/")
def index() -> FileResponse:
    return FileResponse(WEB_DIR / "index.html")


app.mount("/", StaticFiles(directory=WEB_DIR), name="web")
