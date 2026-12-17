"""Saving and loading plans (plans/<name>.json). Plans stay on each computer (gitignored).

Every saved plan has a version: a short fingerprint of its file. A browser tab sends back the
version it loaded, and a save or delete based on an older one is refused (PlanConflict), so a
forgotten tab can't overwrite newer work.
"""

import hashlib
import json
import threading
from pathlib import Path

from sim.path import NAME_PATTERN, upgrade_plan, validate_plan

PLANS_DIR = Path(__file__).resolve().parent.parent / "plans"
_LOCK = threading.Lock()  # the server handles requests in threads: check and write as one step


class PlanConflict(Exception):
    """The saved plan is not the version the change was based on."""


def _file(name: str, folder: Path) -> Path:
    if not NAME_PATTERN.match(name):
        raise ValueError("Plan name must be 1-60 letters, numbers, spaces, - or _")
    return folder / f"{name}.json"


def list_plans(folder: Path = PLANS_DIR) -> list[dict]:
    """Saved plans, most recently changed first."""
    files = sorted(folder.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    return [{"name": p.stem, "modified": p.stat().st_mtime} for p in files if NAME_PATTERN.match(p.stem)]


def _version(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:16]


def _check_version(path: Path, expected: str | None, must_be_new: bool = False) -> None:
    """Raise PlanConflict unless the file is still the expected version (None = don't check)."""
    if must_be_new and path.is_file():
        raise PlanConflict("There is already a plan with this name")
    if expected is None:
        return
    if not path.is_file():
        raise PlanConflict("This plan was deleted or renamed in another tab")
    if _version(path.read_bytes()) != expected:
        raise PlanConflict("This plan was changed in another tab")


def load_plan_version(name: str, folder: Path = PLANS_DIR) -> tuple[dict, str] | None:
    """The plan and its version, or None if there is no such plan."""
    path = _file(name, folder)
    try:
        data = path.read_bytes()
    except FileNotFoundError:
        return None
    return upgrade_plan(json.loads(data)), _version(data)


def load_plan(name: str, folder: Path = PLANS_DIR) -> dict | None:
    found = load_plan_version(name, folder)
    return found[0] if found else None


def save_plan(plan: dict, folder: Path = PLANS_DIR, expected: str | None = None, must_be_new: bool = False) -> str:
    """Save the plan and return its new version. expected: the version this change started from."""
    problems = validate_plan(plan)
    if problems:
        raise ValueError("; ".join(problems))
    folder.mkdir(exist_ok=True)
    path = _file(plan["name"], folder)
    data = json.dumps(plan, indent=1).encode()
    with _LOCK:
        _check_version(path, expected, must_be_new)
        tmp = path.with_suffix(".tmp")
        tmp.write_bytes(data)
        tmp.replace(path)  # write-then-rename, so a crash never leaves a half-written plan
    return _version(data)


def delete_plan(name: str, folder: Path = PLANS_DIR, expected: str | None = None) -> bool:
    path = _file(name, folder)
    with _LOCK:
        if not path.is_file():
            return False
        _check_version(path, expected)
        path.unlink()
        return True
