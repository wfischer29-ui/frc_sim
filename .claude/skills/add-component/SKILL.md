---
name: add-component
description: Add or update a motor or swerve module in the 5924 Simulator parts library from a spec sheet or official product page. Use when the user gives a spec sheet, PDF, or link for a part, or asks to add/fix a module or motor.
---

# Add a component to the parts library

Parts live in `parts/motors/<id>.json` and `parts/modules/<id>.json` (one file per part, `id`
equals the file name). Nothing else needs to change: the server and the Robot settings window
read the folder.

## Steps

1. **Get the official source.** Maker's product page, docs page, or spec-sheet PDF. Save PDFs
   to `specs/`. Never fill a number from memory; if a number can't be found, leave it out or
   mark it unverified with a note saying what's missing.
2. **Copy the format of an existing file** (`parts/motors/kraken_x60.json`,
   `parts/modules/sds_mk5n.json`).
   - Motors: one entry per control mode in `modes` (e.g. `trapezoidal`, `foc`), with
     `free_speed_rpm`, `free_current_a`, `stall_torque_nm`, `stall_current_a`.
   - Modules: `wheel_diameter_in`, `steer_ratio`, `drive_ratios` (name, ratio, verified, source),
     `default_drive_ratio`, `drive_motors`, `steer_motors`, `default_steer_motor`, and
     `wheel_inset_in` if the CAD or drawing gives the wheel contact point's distance from the frame.
3. **Record where each number came from:** `source.url` (+ section) for motors; per-ratio
   `source` and the `verified` map for modules. `verified: true` only when the number was read
   on the maker's own page or sheet; `"secondary"` when the team checked it from another source
   (search summary, library config, vendor listing); `false` when nobody has checked it.
4. **Add a test** in `tests/test_parts.py` that checks the key numbers against the source
   (quote the source in a comment).
5. **Run** `.venv/bin/python -m pytest` (the parts validator checks ids, motors referenced,
   ratio ranges, defaults).
6. **Check it in the app:** pick the part in Robot settings; the "unverified" badge should only
   appear if something is still unverified. Restart the server (parts are cached).
7. **Hand-check one number** (e.g. theoretical top speed = free rpm / ratio / 60 × π × wheel
   diameter) and commit.
