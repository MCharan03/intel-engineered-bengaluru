# B9.1 gameplay refinement (v1.0.1-RC2 candidate)

Build date: 14 Dec 2026. Changes are confined to character movement,
animation blending, camera smoothing, flooded-movement input, traffic
smoothing, Technology Centre panel opacity and a small fog/lighting
contrast change. The scientific solver, OpenVINO model, missions,
costs, budget and save format are unchanged, as are the Gold Master
and the B9 candidate.

## What changed

- **Locomotion**: acceleration is rate-limited (13 m/s² with input,
  18 m/s² braking) instead of snapping to target speed; velocity eases
  to zero when input is released.
- **Turning**: the player body turns on the shortest arc by 90°/180°
  without teleporting (exponential easing, bounded rate).
- **Animation blending**: idle/walk/run crossfade by ground speed
  (`blend_weights`, `setControlEffect` on the bundled Panda Actor),
  with per-clip play rates matched to pace.
- **Camera**: heading, pitch, distance, aim point and position are
  smoothed; dialogue focus pulls the aim toward the contact and
  shortens the distance. Teleport resets the smoothed state.
- **Flooded movement**: `Game._water_depth_at` bilinearly interpolates
  the current solver field; depth over 0.02 m reduces speed and
  acceleration, and depth over 0.25 m caps speed at walking pace.
  No swimming was added and no scientific depth was altered.
- **Traffic**: each vehicle has a smoothed current speed (accel
  2.2 m/s², brake 4.5 m/s²); travelled distance and wheel spin use
  the smoothed speed.
- **Lighting**: slightly deeper fog and stronger sun/fill contrast
  (visual only).
- **Technology Centre**: panels are opaque with depth testing
  disabled, so the 3D scene no longer shows through.

## Verification performed

- 63 unit tests pass (53 pre-existing + 10 new B9.1 checks in
  `test_b91_gameplay.py`).
- 16-event visible replay (`main.py --verify`) completed: menu,
  keyboard walking, three contacts with scans, choices, storm,
  both futures, Technology Centre, save reload.
- Visible capture pass produced walking, running, turning, dialogue,
  Engineering Vision, monsoon, map and Technology Centre frames in
  `evidence/bengaluru/b9_1/`.
- 85 s recording at 1536x840, ~30 FPS with loopback audio:
  `evidence/bengaluru/b9_1/GAMEPLAY_REFINEMENT.mp4`. Some frames show
  the desktop/IDE overlapping the game window during capture; the
  recording was still taken from the running game window.
- 900p benchmark (Balanced preset, 1600x900, Intel RaptorLake-S):
  mean 49.9 FPS, median 58.3 FPS, `evidence/bengaluru/b9_1/benchmark-900p.json`.
- RC2 archive built with CRC check, clean-extracted, and the
  extracted game launched through the full verification replay.

## Release candidate

- File: `release/B9.1/INTEL-Engineered-BENGALURU-v1.0.1-RC2.zip`
- Entries: 3977, bytes: 287698014
- SHA-256: `fea2b43514eb5a5090e5b9d2567293614419730918283d69f039956a050ca52c`

Preserved, unchanged:

- B9 candidate SHA-256:
  `7d0dd27d0f3c2d57a22d69935a2e446e274d3df3b0aff486cacb4149b19dbcbf`
- Gold Master SHA-256:
  `79ea0c72242cd2d5ac8c83a25152611c0004c61fd88afa9f177783b63c4f26a8`

Nothing was published. A separate RC requires human play acceptance.
