# Operation Monsoon — M3 Handover Report

Build: Campaign RC2 (M3) · Date: 14 December 2026
Checkpoint: M2 release preserved (`release/CAMPAIGN/INTEL-Engineered-BENGALURU-Campaign-RC.zip`,
SHA-256 `ba85d54090977b6d51b569b5a69b5f0b5d7291872eaa7d52fb07eb43207d202d`) plus source tarball in
`release/CAMPAIGN/M2-checkpoint/`. Nothing published.

## 1. Character rig audit (actual skeleton)

Inspected with headless Panda3D + direct glTF JSON parse (`probe_glb.py`, `probe_expose.py`):

- Player `assets/people/kavya/kavya-engineer-character.glb` (Rigify-style):
  `hand.R`, `hand.L`, `armup.R/L`, `armlo.R/L`, `shoulder.R/L`, `torso`, `waist`,
  `pelvis`, `head`, `neck`, `hip.R/L`, `legup`, `leglo`, `foot1/2`. Clips:
  `idol, sitidol, storeidol, storetalk, talk, walk, yay` — no work clips.
- NPC Quaternius rig: standard `RightHand/LeftHand/Spine/Hips` names with a
  `Working` clip (NPCs only).
- `Actor.exposeJoint(None, "modelRoot", "hand.R")` verified working at runtime;
  tools attach to the exposed right-hand joint (fallback: player root).

## 2. What was implemented

### Interaction animation controller (`interaction_anim.py`, 15 new tests)
States ALIGN → REACH → GRAB → LIFT → CARRY / OPERATE / LOWER → RELEASE → RECOVER
(+ CANCELLED). Timelines per action kind (pickup 1.1 s, heavy pickup 1.4 s,
place 1.0–1.2 s, throw 1.0 s, rake/shovel operate 2.4 s, scan 1.6 s, pump start 0.9 s).
Gameplay applies **only** at the named event: `grab` (pickups, pump start),
`release` (placement), bag landing (waste deposit), `complete` (operate actions).
Releasing E cancels cleanly to RECOVER with no late application; duplicate
application is impossible (single-use gate in the controller + `it.done`).

Poses (torso pitch, crouch, arm pitch, tool pitch/roll, carry sway) are applied
by `gameplay.py` each frame: root lean + crouch lowering, tool-node offsets from
the pose curves. ALIGN turns the character to face the target.

### Equipment attachment and carry
- Tools are authored around their grip point and parented to the exposed
  `hand.R` joint with per-tool grip offsets (`campaign_game._build_tool_models`).
- Pump is carried two-handed in front of the torso (separate carry model shown
  between collection and placement; hidden on placement release).
- Carry speed factors: pump 0.62 (sprint blocked), bag 0.82 (side sway),
  rake/shovel 0.95, scanner 1.0. Forward lean 8° with the pump.

### Throwing / disposal
Dedicated throw timeline (lift → swing → release event); the bag then flies a
short ballistic arc into the bin and the deposit counter increments on landing.

### Rake and shovel operation
Repeated stroke cycles (0.75 s) synced to the hold; debris shrinks
progressively to 45% over the hold. Rake and shovel have distinct poses
(pull-stroke vs scoop-lift-toss with tool roll).

### Pump model and operation (`campaign_world.make_pump`)
Motor housing + volute casing, protective frame rails, carry handle, intake and
discharge connectors, base skid, fuel cap, exhaust, spinning fan, red status
lamp (green running lamp shown on start), suction hose into the water side and
discharge hose trailing away. While running: fan spins, body vibrates subtly,
and a droplet discharge stream cycles along the hose at a pace proportional to
the simulated zone removal rate (gameplay water only — labelled approximation,
not validated hydraulics). Water level follows the existing conserved zone model.

### Other equipment
Rebuilt rake (handle, head bar, six teeth), shovel (shaft, D-handle, blade),
waste sack (lofted bag), collection bin (rim, livery panel), barricades
(board, reflective stripes, uprights, splayed feet grounded), scanner
(body, screen, antenna). All grounded at `world.ground_z`.

### Districts (actual playable dimensions)
One shipped street (~18 m wide × 121 m; walkable x ±8.85, y −41…80; cross
street |y−22| < 3.9), dressed per mission in `_stage_mission`:

- **Market (m1)** — zone centre (0,−2), radius 24 m: kerb drains, waste piles,
  vendor stall canopies/crates/barrels added along the kerbs.
- **Residential (m2)** — zone centre (−4,48), radius 17 m: boundary walls,
  gate posts, doorsteps at the three homes, courtyard slabs, parked scooters.
- **Underpass (m3)** — zone centre (0,22), radius 11 m: bridge deck above the
  dip with parapet and piers, retaining walls, ramp approaches, stopped auto
  on the deck; barricades close the road until drainage completes.

The scientific laboratory grid is untouched and not stretched.

### HUD
Compact 5-slot hotbar (bottom centre): key number + short name, selected slot
highlighted, locked slots dimmed; single contextual prompt; thin progress bar
driven by the animation controller fraction. Objectives remain top-left; water
depth shown with the objective. No large equip panel, no minimap overlap
(minimap bottom-left, hotbar bottom-centre).

### Performance (Intel RaptorLake-S Mobile, 1280×720, quality 0)
Method: `bench_m3.py`, mission m1 live, forced quality 0, 4 s warmup excluded,
30 s measurement. Results in `evidence/campaign/benchmark/`:

| run | mean FPS | median | 1% low | P95 ms | max ms |
|---|---|---|---|---|---|
| M3 baseline (before fixes) | 41.7 | 64.6 | 7.9 | 71.5 | 208 |
| M3 final | **79.9** | **84.6** | **29.6** | **19.3** | **47** |

Profiling (cProfile, live): `renderFrame` dominated; Python costs were the
camera collision probe (`world.walkable` ×~21k/14 s) and the minimap oriented
texture. Fixes: memoised walkable probes in the camera path, path samples
30 → 16 (clear-path behaviour unchanged; test updated), minimap projection key
coarsened to 1 m / 6° and sample size 160 → 128, shadow anchor quantisation
4 m → 8 m. A no-shadow A/B confirmed shadows are the largest GPU cost on this
iGPU; shipped preset sizes were left unchanged (a 512 px test was inconclusive
under high run-to-run variance and was reverted). Target (avg ≥ 60 FPS at 720p,
improved 1% lows) is met on this machine.

M2 references for comparison: 720p mean 41.4 / median 67.9 / 1% low 7.5;
900p mean 38.7 / median 52.5 / 1% low 7.2.

## 3. Tests and regression

- Full suite: **89 run, 0 failures, 0 errors** (74 pre-existing + 15 new
  interaction tests covering state transitions, event timing, cancel paths,
  duplicate prevention, carry modes/speeds).
- One pre-existing camera test updated for the 16-sample path (same clear-path
  assertion; count 30 → 16).
- Full visible replay (`CAMPAIGN_REPLAY=full main.py --verify`): m1 → m2 → m3
  completed through production input paths; credits 650; ending shown;
  screenshots under `evidence/campaign/`.
- Clean video: `evidence/campaign_m3/CAMPAIGN_M3_DEMO.mp4` — client-area only,
  1280×720, 30 FPS, stereo WASAPI loopback, no IDE/desktop/borders (window
  resized to a physical 1280×720 client area under 125% DPI scaling).

## 4. Release

`release/CAMPAIGN/M3/INTEL-Engineered-BENGALURU-Campaign-RC2.zip` (+ `.sha256`
sidecar). Archive CRC-checked; clean-extract launch and replay verified before
handover. Not published.

## 5. Remaining defects / honest limits

- Hand contact is joint-attached with authored grip offsets; there is no
  full-body IK and no authored two-hand IK for the pump — the carry reads as
  two-handed by position/lean, not by solved arm chains. Scrubbing the video
  will show tools following the hand joint, with grip alignment tuned by eye,
  not mocap.
- Character bend is root pitch + crouch; knees do not articulate for the deep
  pickup bend (no suitable clips exist in the licensed rig; authoring new
  joint-level keyframes was out of the 120-minute window).
- Districts share the one shipped street geometry with mission-specific
  dressing; the underpass deck is a set piece above the existing cross-street
  dip, not remodelled terrain.
- Gameplay water remains a labelled approximation; the scientific solver and
  its validation are unchanged.
- Performance variance between runs on this laptop is high when other work
  loads the machine (one mid-session run read mean 31.7 FPS); final figures
  above are from a quiet-machine run. 900p was not re-measured for M3.
- Missions 04/05 are not started; they remain future-expansion labels only.
