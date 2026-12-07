"""Import a field from CAD (GLB) into a draft seasons/<year>/field.json, plus a review report.

Usage (from the project folder):
    .venv/bin/python tools/import_field.py cad/2023/field_2023.glb --season 2023 --game "CHARGED UP" \
        --length-in 651.25 --width-in 315.5

Field size comes from the game manual (section 5.1 "FIELD"), in inches as printed. The tool never
overwrites a field file unless --force is given. Then review: docs/KICKOFF.md, step "Review".
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from sim.field import validate_field  # noqa: E402
from sim.field_import import apply_review, import_field  # noqa: E402

INCH = 0.0254


def write_report(path: Path, field: dict, report: dict, checks: list[str]) -> None:
    lines = [f"# Field import report: {field['season']} {field['game']}", "",
             f"CAD: `{field['sources']['cad']}`. Size {field['size']['length']:.4f} x {field['size']['width']:.4f} m.", "",
             "## How the CAD was placed", ""]
    lines += [f"- {n}" for n in report["notes"]]
    if checks:
        lines += ["", "## Review file: CAD vs manual", ""] + [f"- {c}" for c in checks]
    lines += ["", "## Assemblies", "", "| CAD assembly | Used as | Elements made |", "| --- | --- | --- |"]
    for g in report["groups"]:
        made = ", ".join(g["made"][:6]) + (f" (+{len(g['made']) - 6})" if len(g["made"]) > 6 else "")
        extra = f" (flat parts {g['flat_m2']} m², ignored)" if g.get("flat_m2") else ""
        if g.get("not_tape"):
            extra += f" (not tape, skipped: {', '.join(sorted(set(g['not_tape'])))})"
        lines.append(f"| {g['name']} | {g['role']} | {made or '-'}{extra} |")
    lines += ["", "## Check each element", "",
              "Every element says `review: auto`. Check it against the drawings and the manual, fix its",
              "type and name (climbs and zones are never detected automatically), then change it to",
              "`review: checked`.", "", "| id | type | height m | clearance m | note |", "| --- | --- | --- | --- | --- |"]
    for e in field["elements"]:
        if e["type"] != "line":
            lines.append(f"| {e['id']} | {e['type']} | {e.get('height', '')} | {e.get('clearance', '')} | {e.get('note', '')} |")
    path.write_text("\n".join(lines) + "\n")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cad", type=Path, help="GLB file exported from the official field CAD")
    ap.add_argument("--season", type=int, required=True)
    ap.add_argument("--game", required=True)
    ap.add_argument("--length-in", type=float, required=True, help="field length from the manual, inches")
    ap.add_argument("--width-in", type=float, required=True, help="field width from the manual, inches")
    ap.add_argument("--out", type=Path, help="default seasons/<season>/field.json")
    ap.add_argument("--force", action="store_true", help="overwrite an existing field file")
    ap.add_argument("--review", type=Path, help="review decisions; default seasons/<season>/field_review.json if it exists")
    args = ap.parse_args()

    out = args.out or ROOT / "seasons" / str(args.season) / "field.json"
    if out.exists() and not args.force:
        print(f"{out} already exists; use --force to replace it (or --out somewhere else).")
        return 1
    print(f"Reading {args.cad} (a big field takes about 30 s)...")
    field, report = import_field(args.cad, season=args.season, game=args.game,
                                 length=round(args.length_in * INCH, 4), width=round(args.width_in * INCH, 4),
                                 source=args.cad.as_posix())
    review_path = args.review or ROOT / "seasons" / str(args.season) / "field_review.json"
    checks = []
    if review_path.exists():
        review = json.loads(review_path.read_text())
        checks = apply_review(field, review)
        field["sources"]["review"] = review_path.relative_to(ROOT).as_posix() if review_path.is_relative_to(ROOT) else str(review_path)
        if "manual" in review.get("sources", {}):
            field["sources"]["manual"] = review["sources"]["manual"]
        print(f"Applied {review_path.name}:")
        print("\n".join("  " + c for c in checks))
    problems = validate_field(field)
    if problems:
        print("The draft has problems:\n- " + "\n- ".join(problems))
        return 1
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(field, indent=1) + "\n")
    report_path = out.with_name("import_report.md")
    write_report(report_path, field, report, checks)
    print("\n".join(report["notes"]))
    left = sum(e.get("review") == "auto" for e in field["elements"] if e["type"] != "line")
    print(f"Wrote {out} ({len(field['elements'])} elements, {left} still to review) and {report_path}.")
    print(f"Next: open http://localhost:8000/?season={args.season} and review (docs/KICKOFF.md).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
