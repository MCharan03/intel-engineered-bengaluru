# Operation Monsoon — M4 Report

Build: Campaign RC4 · 15 December 2026
Checkpoint: `release/CAMPAIGN/M4-checkpoint/` holds the untouched RC3 zip and sidecar.
Previous releases (RC, M2, M3, M3.1) are unchanged. Nothing published.

## 1. What was rebuilt

### 1.1 Protagonist replaced (P0)

The imported GLB character is gone from the player. It is still used for the
three NPCs, but the engineer is now `protagonist.py`: a 1.78 m articulated
figure built from rigid segments on a real joint chain (hips, spine, chest,
neck, head, shoulder, elbow, wrist, hip, knee, ankle). Each segment is a
smooth-shaded loft; joints are covered by ball sections.

Why this fixes the reported defects:

* **Deformed arms** — the old character's skin weights collapsed the shoulders
  and elbows into diamond shapes. Rigid segments cannot stretch or collapse.
* **Backward bending** — the old rig's forward axis was inverted, so a
  positive root pitch leaned the body backwards. The new rig folds forward
  with negative spine/chest pitch and the root is never rotated to fake a
  bend (`gameplay.move` sets root pitch to 0).
* **Floating equipment** — tools are children of the animated hand joints.
  The rake and shovel shafts are aimed along the line between the two fists,
  so both hands are on the handle by construction. Measured grip error at the
  right hand: **0.000 m**.
* **Unnatural look** — natural adult proportions, hi-vis vest with
  retro-reflective bands, work trousers, waterproof boots, gloves, safety
  helmet, visible face (eyes, nose, mouth, ears, hair).

### 1.2 Interaction animation (P0)

Procedural, skeleton-driven poses in `protagonist.action_pose`:
idle, walk, run, crouch, forward bend, pickup (squat → reach → grip → lift →
stand), carry sack, carry rake/shovel, carry pump, put pump down, barricade
placement, throw, rake strokes, shovel strokes, NADI scan.

Pickup is a squat: knees bend, hips drop 0.36 m, the spine folds forward, both
hands come down in front of the boots (measured hand height 0.33 m, 0.31 m
forward), then the load rises to the waist. No root rotation is used.

Rake work: both hands on the shaft, torso leaning forward, shoulders and
elbows driving a long pull. Measured: rake teeth **0.02–0.07 m above the
road** during the stroke, shaft 1.06 m in front of the hands.

### 1.3 Drain cleaning is now a real model (P0)

Each drain carries a blockage value. One completed rake stroke removes 25 %:

```
100 % → 75 % → 50 % → 25 % → clear
```

* The litter on the grate shrinks with each stroke and disappears when clear.
* Drain capacity is fractional: `campaign.drain_capacity()` feeds the water
  zone, so a half-cleaned network drains at half rate.
* A cleared drain shows an animated suction swirl and the zone depth falls.
* Verified on a fresh save: four strokes took d1 from 100 % to 0 %, capacity
  rose 0 % → 20 %, `drains` counter 0 → 1, water removed rose 3.4 → 22.7 m³.

### 1.4 Equipment lifecycle (P0)

`WORLD → PICKUP → INVENTORY → EQUIPPED → IN USE → STORED/PLACED`

* Mission 01 always starts with an **empty kit**. Ownership there comes from
  the mission's own collection counters, never from a stale save, so the rake
  can no longer appear before the rack is used. Verified: at mission start
  `owned=[]` and every tool model hidden.
* Hotbar states are distinct: `1  —` unavailable, `1  Rake` collected,
  `1  Rake  *` equipped, `1  Rake  ·` in use.
* Tools are hidden outside play mode and when the hand joint is missing
  (`M4 ERROR` is logged; no root fallback exists).
* `N` starts a genuinely new campaign. The previous save is **archived** as
  `campaign-<timestamp>.json`, never deleted.

### 1.5 Launcher (P0)

`Launch.cmd` now resolves the game directory from its own path, checks the
runtime and `main.py` exist, quotes every path, pushes the working directory
so relative assets resolve, and returns the game's exit code. Verified by
running it from `C:\Users\malle` against an extracted copy in a folder whose
name contains a space.

### 1.6 Weather and water (P1, partial)

* Wet asphalt response strengthened: diffuse darkens up to 42 %, specular and
  shininess rise with the storm.
* `weather_fx.py` adds 34 irregular puddles at roadside dips, animated rain
  ripple rings on them, and footstep splash rings while walking in rain.
* The flood sheet is no longer a rectangle: it is a 48-segment radial mesh
  with a wobbling edge and alpha falloff.

### 1.7 Diagnostics (P0)

`F3` toggles an interaction readout: target id, action, distance, equipped
tool, owned tools, blockage, network capacity, simulated depth, target depth
and controller state. Off by default; not shown in normal play.

## 2. Verification

| Check | Result |
|---|---|
| Unit tests | **97 run, 0 failures, 0 errors** |
| Fresh-save start state | no tools owned, none visible |
| Rack collection | rake + sack granted, rake shown only after |
| Drain strokes | 100/75/50/25/0 %, capacity 0→20 %, depth falls |
| Full campaign replay (dev tree) | m1, m2, m3 completed, **650 CR**, ending shown |
| Clean-extract launch via `Launch.cmd` from another folder | replay completed, 650 CR |
| Grip error at right hand | 0.000 m |
| Rake teeth height during stroke | +0.02 to +0.07 m |

Gameplay video: `evidence/campaign_m4/CAMPAIGN_M4_GAMEPLAY.mp4` — 100 s,
1280 × 720, 30 fps, stereo game audio, client area only. It shows the engineer
raking drains with both hands on the shaft, the blockage message after each
stroke, the suction swirl at a cleared drain, puddles and ripples on the road,
and the market water falling from 31 cm to 2 cm as drains are cleared.

Visual evidence in `evidence/campaign_m4/`:
`character/` (front, side, rear, face, walk, crouch, bend, pickup low/lift,
rake stroke ×2, shovel, carry sack, carry pump, pump placement, throw
wind-up/release, scan, barricade) and `scene/` (rain street, rake contact,
mid-stroke, after a stroke).

## 3. Performance (Intel integrated GPU, 1280×720)

`bench_m3.py --quality 0 --seconds 34 --warmup 4`, three passes:

| run | mean FPS | median | 1 % low | max frame |
|---|---|---|---|---|
| 1 | 93.6 | 94.8 | 53.7 | 22.0 ms |
| 2 | 91.5 | 87.6 | 54.1 | 22.2 ms |
| 3 | 95.3 | 92.4 | 60.0 | 22.0 ms |
| **median of runs** | **93.6** | **92.4** | **54.1** | **22.0 ms** |

Run 3 frame times: p50 10.8 ms, p95 13.4 ms, p99 16.7 ms. The articulated
protagonist is cheaper than the skinned GLB it replaces (M3.1: 81 FPS mean,
30.8 FPS 1 % low). These numbers are for the market district; the residential
and underpass zones were not benchmarked separately.

## 4. Release

`release/CAMPAIGN/M4/INTEL-Engineered-BENGALURU-Campaign-RC4.zip`
SHA-256 is recorded in the sidecar
`INTEL-Engineered-BENGALURU-Campaign-RC4.zip.sha256` next to the archive (the
sidecar is authoritative because the archive contains this report).
CRC passed, no development scripts inside.

## 5. What is NOT done (honest)

These are the parts of the M4 brief that this build does **not** deliver:

1. **World size.** The playable world is still the single 44 × 124 m street
   with three mission zones on it (market, residential lane, underpass). The
   400 × 400 m connected city with three districts and a lake area was **not
   built**. Do not read this build as a 400 × 400 m map.
2. **District identity.** Market, residential and underpass differ by dressing
   (stalls, compound walls, bridge and dip) on the same street, not by
   separate geometry.
3. **Minimap** still draws the original street layout; it was not rebuilt for
   new geometry because there is no new geometry.
4. **Cinematics** were not re-authored. The M3.1 HUD hiding and skip control
   are unchanged; the opening establishing sequence was not rebuilt.
5. **Environment realism** is improved only by the wet-road, puddle and ripple
   work. Building variety, signage, shutters, utility poles, bus stops,
   auto-rickshaws and vegetation were not extended in this pass.
6. **Audio** for drain suction, splashes and pump discharge was not added.
7. **Left-hand IK** is not used: the left hand grips the shaft because the
   shaft is aimed between the fists, not because the arm is solved onto it.
   The result is correct contact, but the left elbow angle is authored, not
   solved.
8. **Benchmarks** cover the market district only.
9. The imported GLB character is still used for the three NPCs; only the
   player was replaced.
