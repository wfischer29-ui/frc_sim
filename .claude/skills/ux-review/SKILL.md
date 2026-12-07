---
name: ux-review
description: Usability review checklist for 5924 Simulator on laptops and desktops. Use at the end of each phase to test the site as a first-time teammate would.
---

# UX review for 5924 Simulator

## Scenarios to try (on a laptop, then a large monitor)

1. Start the server and open the page. How long until something useful is on screen?
2. Without help, set up a robot (pick the module, keep the defaults otherwise).
3. Draw a path with a straight part, a curve, a stop, and a heading change.
4. Drag along the path to see where the robot is and which way it faces.
5. Toggle 2D ⇄ 3D. Is the path still clearly visible in 3D?
6. Read the data window: can you tell how long the path takes and whether the robot might tip?
7. Close the browser, reopen the site: is the plan still there?
8. Export the plan and import it again.
9. Turn off Wi-Fi and reload.

## Checklist

- [ ] Works on a 13-inch laptop screen without scrolling the main view.
- [ ] Every number has units; estimates are labeled as estimates.
- [ ] Colors for speed modes are distinguishable for color-blind users and have a legend.
- [ ] Errors say what to do next.
- [ ] No action loses work without an undo or a confirmation.

## Output

Every place a user got stuck, ranked by severity, with the device, screen, step and a suggested fix.
