---
name: rules-extraction
description: How to read an FRC game manual and extract driving-relevant rules, limits, timing, zones, climbs and game piece positions into the 5924 Simulator rules file, and how to apply Q&A updates. Use for the past-games study and on kickoff day.
---

# Rules extraction for 5924 Simulator

## What to extract (driving-relevant only)

- **Match timing:** auto length, teleop length, endgame start, any transition period.
- **Robot limits:** max weight (with/without bumpers and battery), frame perimeter, max size in
  starting configuration and extensions, max height, bumper rules (thickness, height zone).
- **Field zones:** starting areas, protected zones, zones with restrictions (who may enter,
  contact rules), and penalties for violations.
- **Field elements affecting driving:** bumps/ramps, height-limited passages, barriers, climbs
  (levels, how scored, time window).
- **Game pieces:** count, starting positions, staging during the match.
- **Driving rules:** pinning, contact limits, possession limits, anything that changes where or
  how fast a robot may drive.

## Format

Each entry in `rules/<year>/driving_rules.json` has: `id` (our key), `rule` (manual rule number,
e.g. "G403"), `section`, `summary` (plain words), `values` (numbers in SI units with the original
units noted), `applies_to` (what in the simulator it affects), and `source_page`. If something is
unclear, add `"ambiguous": true` and a `question` that could be asked in the official Q&A.

## Process

1. Extract the text with pymupdf; keep page numbers.
2. Go section by section; never summarize from memory or from a past year.
3. Check every number twice against the PDF text; convert units carefully (in → m, lb → kg).
4. Cross-check with the field drawings for positions.
5. For Q&A updates: record the Q&A number and date, and which entries changed.

## For the past-games study

Compare 2024, 2025 and 2026 side by side: what stayed constant (defaults), what changed and how
much (ranges the formats must handle), and new kinds of field features (format extensions).
