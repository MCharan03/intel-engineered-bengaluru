# Operation Monsoon — M3.1 Handover Report

Build: Campaign RC3 (M3.1) · Date: 14–15 December 2026
Checkpoint: M3 RC2 preserved in `release/CAMPAIGN/M3.1-checkpoint/` (zip + sidecar + source tarball).
RC2 SHA-256 re-verified before work: `7cc38bb659aedc101f3df75bc5c8c5e1b916c5d188e6b4b09e9a34d335473935`.
Nothing published.

## 1. Floating-rooke defect — root cause (measured, not guessed)

Debug probe (`probe_attach.py`, screenshots in `evidence/campaign_m3_1/`):

- Tools were already parented to the exposed `hand.R` joint. Grip world
  position tracked the hand to **1.5 cm** (0.015 m) through teleports and
  heading changes.
- The defect was **orientation in bone space**: the grip rotation `(72,0,0)`
  aimed the handle across the palm instead of along it, so the visible handle
  sat beside the hand while the origin matched. Measured fix
  (`probe_axes.py` logged the live `hand.R` bone matrix): rake grip
  `(90,0,180)` — shaft through the palm, head down at the drain. Verified in
  `hold-mid.png` (real hold at drain d1): rake shaft passes through the
  gripping hand, teeth at the kerb.
- The silent player-root fallback is removed: if `hand_r` is unavailable the
  build logs `M3.1 ERROR` and hides tools.

## 2. Skeletal animation (authored in Blender 5.3)

`author_clips.py` imports the shipped rig, copies `idol`, and keys new clips
(30 fps, XYZ euler → quaternion) on `armup/armlo/hand`, `torso`, `waist`,
`pelvis`, `legup`, `leglo`: **pickup** (deep bend with hip/knee bend, two-arm
reach, rise holding), **rakework** (two-arm pull strokes, 2 s loop),
**shovelwork** (scoop–lift–twist toss cycle), **throw** (waste-bag swing),
**pumpcarry** (two hands forward at waist), **pumpplace** (bend, lower, hold,
rise), **barricade** (carry low, bend, set down). Re-exported
`kavya-engineer-character.glb` keeps all 7 original clips plus the 7 new ones;
the original file is kept as `kavya-engineer-character-orig.glb`.

Runtime wiring (`gameplay.py`): clips registered beside idle/walk/run with a
blend-weight override (`set_pose_clip`); root lean reduced to ≤8° assist and
root crouch disabled so the bend comes from the skeleton, not the root.
`campaign_game.tick` maps controller kinds/states to clips; `pumpcarry` holds
while the pump is carried, `pickup` for align/reach/grab/lift/lower.

Verified visually (close frames in `evidence/campaign_m3_1/`, video below):
rakework bend with rake head at the drain; pickup bend; waste sack hanging
from the low hand while walking (`video-preview/h70.png`).

## 3. Cinematic correction

- `main.visibility()` now hides the hotbar slots, progress bar and health
  label outside `play` mode (minimap/prompt were already hidden by
  `hud_policy`). Opening frame verified: letterbox, subtitles and skip only —
  no minimap, no hotbar, no tools (`opening-small.png`).
- Tools are shown only in `play` mode (`_refresh_tool_model`), and only
  collected tools can appear.

## 4. Tests and regression

- Full suite: **97 run, 0 failures, 0 errors** (89 preserved + 8 new in
  `test_m31_attachment.py`: cinematic visibility policy, grip/pose-clip
  contract by source inspection, cancel-before-grab, single `complete` event,
  double-begin rejection).
- Full visible replay m1→m3 through production input paths: **650 CR**, all
  missions completed, ending shown (log in capture evidence).

## 5. Performance (Intel RaptorLake-S, 1280×720, `bench_m3.py`, 30 s + 4 s warmup)

| run | mean FPS | median | 1% low | P95 ms | max ms |
|---|---|---|---|---|---|
| 1 | 81.1 | 84.7 | 30.8 | — | 45.0 |
| 2 | 80.6 | 84.5 | 30.2 | — | 51.6 |
| 3 | 81.8 | 85.6 | 31.0 | 18.4 | 46.5 |
| **median of 3** | **81.1** | **84.7** | **30.8** | — | — |

Consistent with M3's 79.9 mean / 29.6 1% low; the seven authored clips add no
measurable cost. 900p not re-measured in this window.

## 6. Video

`campaign/evidence/campaign_m3_1/CAMPAIGN_M31_HIGHLIGHT.mp4`: 115 s, 30 fps,
1280×720, stereo AAC loopback, client-area only. Shows rake collection,
alkaline working at drains with the bend pose, waste-sack carry, and stream
crossing. Frame grabs under `video-preview/`.

## 7. Release

`release/CAMPAIGN/M3.1/INTEL-Engineered-BENGALURU-Campaign-RC3.zip` (+ `.sha256`
sidecar). CRC checked; clean-extract launch and full replay verified. Not
published.

## 8. Remaining limitations (honest)

- The left hand does not IK onto the shaft/handle during rake or shovel work;
  both arms articulate and the shaft passes through the right palm, but the
  left grip is approximate, not solved.
- Carry poses for rake/bag while walking reuse the walk clip legs with the
  arm chains from the carry/hold clips blended by weight; the sack hangs from
  the hand correctly, but there is no dedicated rake-carry-walk clip.
- Pump carry model is still a torso-front prop (not joint-attached); the
  `pumpcarry` clip holds both arms forward. Placement hides the carry model
  on the release event.
- Water appearance unchanged this pass (uniform surface remains).
- Probe scripts (`probe_*.py`) live in the campaign folder for audit; they
  are not imported by the game.
