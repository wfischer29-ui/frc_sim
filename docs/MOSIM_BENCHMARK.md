# MoSim benchmark recordings

How to record MoSim driving so it can be measured and compared with 5924 Simulator (PLAN §10,
decision C). MoSim is only a benchmark you drive by hand: we never read or copy its code.

## Before you start

1. **Field:** use the **2026 REBUILT** field if MoSim has it. We already have its exact
   measurements (`seasons/2026/field.json`). If only REEFSCAPE (2025) works, that's OK; say so, and
   distances will come from the 2025 manual.
2. **Robot:** pick **one swerve robot** and use it for every run. Record its name, plus any specs
   the game shows (speed, weight, size) as a screenshot or at the start of the video.
3. **Camera:** a view from straight above (or as high as possible) that shows the whole field, and
   doesn't move with the robot. A still camera is what makes distances measurable.
4. **Recording:** macOS Cmd+Shift+5 → "Record Entire Screen" (or the MoSim window). Full screen,
   game in focus, nothing covering the field.
5. **Driving:** for straight runs, push the stick (or key) **all the way** and keep the robot
   facing the same way. Let go and wait about **2 seconds** between runs, so each run is easy to
   find in the video.
6. **Labels:** before each test, say its number out loud (if the mic is on), or write it down
   with the time on the video.

## If there's no overhead camera (3rd or 1st person only)

That still works: we measure **time between landmarks** instead of distances on screen.
- Use **3rd person** (camera behind the robot), so you can see the bumpers cross the lines.
- **Wall to wall** (16.54 m on the 2026 field) is the main test. Along the way, the video gives
  split times at the blue **ROBOT STARTING LINE** (about 4.0 m from the blue wall), the
  **CENTER LINE** (8.27 m) and the red **ROBOT STARTING LINE** (12.54 m), and the finish when the
  bumpers touch the red wall. The distance driven is 16.54 m minus the robot's length, so note
  the robot's size if the game shows it.
- Splits give the speed between landmarks, so they show both acceleration and top speed.
- Runs 5 (spin), 7 (circle: time per lap), 8 (bump: splits before and after) and 4 (sideways,
  wall to wall across 8.07 m) also work this way. Run 3 (stop) is rough without a top view: note
  which landmark the robot stops nearest.

## The runs (do each 3–5 times)

| # | Test | Start | What to do | What it measures |
|---|------|-------|------------|------------------|
| 1 | Sprint | Bumpers touching the blue **alliance wall**, stopped | Full speed straight toward red until past the **CENTER LINE** (8.27 m away), then let go | Acceleration, top speed |
| 2 | Long sprint | Stopped on the blue **ROBOT STARTING LINE** | Full speed to the red **ROBOT STARTING LINE** (8.53 m), then let go | Top speed over a long run |
| 3 | Stop | Full speed, as in run 1 | Let go exactly at the **CENTER LINE**; wait until stopped | Braking distance |
| 4 | Sideways sprint | Stopped against the **scoring-table** side wall, facing red | Full speed **sideways** to the far wall (8.07 m) | Sideways acceleration |
| 5 | Spin | Stopped in open space | Full rotation for 5 seconds | Turning speed |
| 6 | Spin while driving | Alliance wall | Full speed to the center line while spinning | Speed lost to spinning |
| 7 | Circle | Next to a **HUB** | Drive around the HUB at full speed, as tight as you can | Cornering limit |
| 8 | Bump | Stopped about 2 m before a **BUMP** | Full speed straight over it; repeat at half speed | Bump slowdown |
| 9 | Trench (if the robot fits) | Stopped about 2 m before a **TRENCH** | Full speed straight under it | Passage clearance |

More runs and more data sets are better: repeating each one makes the average trustworthy.

## After recording

- Put the videos in `results/mosim/<date>/` (gitignored, since they're big) and add a short
  `notes.txt` with the robot, the field, and anything odd that happened.
- To measure the video, Claude needs `ffmpeg` (a free video tool). Install it with
  `brew install ffmpeg` when you're ready; Claude will ask first.
