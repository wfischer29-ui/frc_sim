"""Saving and loading plans (plans/<name>.json). Plans stay on each computer (gitignored)."""

import json
from pathlib import Path

from sim.path import NAME_PATTERN, upgrade_plan, validate_plan

PLANS_DIR = Path(__file__).resolve().parent.parent / "plans"


def _file(name: str, folder: Path) -> Path:
    if not NAME_PATTERN.match(name):
        raise ValueError("Plan name must be 1-60 letters, numbers, spaces, - or _")
    return folder / f"{name}.json"


def list_plans(folder: Path = PLANS_DIR) -> list[dict]:
    """Saved plans, most recently changed first."""
    files = sorted(folder.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    return [{"name": p.stem, "modified": p.stat().st_mtime} for p in files if NAME_PATTERN.match(p.stem)]


def load_plan(name: str, folder: Path = PLANS_DIR) -> dict | None:
    path = _file(name, folder)
    return upgrade_plan(json.loads(path.read_text())) if path.is_file() else None


def save_plan(plan: dict, folder: Path = PLANS_DIR) -> None:
    problems = validate_plan(plan)
    if problems:
        raise ValueError("; ".join(problems))
    folder.mkdir(exist_ok=True)
    path = _file(plan["name"], folder)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(plan, indent=1))
    tmp.replace(path)  # write-then-rename, so a crash never leaves a half-written plan


def delete_plan(name: str, folder: Path = PLANS_DIR) -> bool:
    path = _file(name, folder)
    if path.is_file():
        path.unlink()
        return True
    return False
