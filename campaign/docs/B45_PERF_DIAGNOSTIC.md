# B4.5 / B5 Frame Pacing Diagnostic

## Evidence reviewed

The three matched B4 medium 900p runs in `evidence/bengaluru/b4/performance/release-final/` each ran for 60 seconds on the same Intel i7-13650HX / RaptorLake-S iGPU setup. The median was 91.39 average FPS, 25.13 FPS 1% low, P95 14.30 ms, P99 31.89 ms, 73 intervals above 30 ms, and 187.17 ms max. The separate 180-second run retained the same pattern (26.79 FPS 1% low, 192.41 ms max) and roughly stable 951 MiB peak RSS.

All three 60-second runs contain dozens of >30 ms frames across the full route, so a single interaction does not explain the ongoing poor 1% low. The largest frame in every run does align closely with the route reversal: 198.66 ms at 33.422 s with the turn logged at 33.17 s; 187.17 ms at 32.379 s with the turn at 32.14 s; and 182.79 ms at 32.312 s with the turn at 32.08 s. This repeatable one-off is consistent with newly visible scene/shader work, a shadow/frustum change, or a camera/collision path at reversal, but the available traces do not prove which one.

The old GPU counter capture is incomplete: it contains 22/65 samples in run 1, 35/65 in run 3, and 105/185 in the extended run, averaging about 68–72% in only those captured windows. These samples cannot establish full-run GPU saturation or attribute individual stalls to rendering. The GC-freeze diagnostic showed only a small short-run change; it does not support GC as the primary cause. Memory remains stable, which argues against an accumulating allocation leak.

## Code paths to profile

Current gameplay work worth measuring per frame includes pedestrian pose updates and ground-height queries, three mission contact updates, traffic gap/following calculations and ground-height queries, and animated wheel transform updates. The main game tick also updates the shadow camera when the player crosses a 4 m position bucket. With water present, it sets three shader inputs every frame. These paths are plausible costs, not confirmed causes. The frame trace alone cannot measure their CPU time or identify driver work.

`tools/profile_b45_frame.py` performs a selective in-process timing pass on the normal visible route and writes a JSON trace. It records frame intervals and the inclusive time/call distribution for actor update, movement, pedestrian pose, contact update, world update, HUD, input polling, and GC pauses, plus actor counts and route events. Component timers overlap, so their totals must not be added. Its timing wrappers do not attribute Panda3D driver/GPU time; use a GPU/ETW capture to investigate stalls that remain outside the Python timings.

## Current workspace sample

One isolated visible 60-second run on the same 1600×900 Intel Balanced setup completed at 94.67 average FPS and 51.01 FPS 1% low (P50/P95/P99: 11.63/13.05/15.17 ms). It recorded only one interval above 30 ms: 188.57 ms at 33.424 s, 0.244 seconds after the logged turnaround. This is a major improvement from the B4 median of 25.13 FPS 1% low and 73 such stalls, but it is one run on the evolving B4.5/B5 workspace, not a matched acceptance set. The route reversal remains a reproducible outlier that needs its own graphics/camera attribution.

Selective inclusive timings over about 5,818 calls (including warm-up) were: full `Gameplay.update` mean/P95/P99/max 0.936/1.511/1.984/7.995 ms; nested movement 0.694/1.155/1.639/3.544 ms; `World.update` 0.017/0.025/0.035/0.208 ms; HUD 0.025/0.036/0.052/0.172 ms. Six pedestrian pose calls per actor frame averaged 0.0116 ms each, with 0.0258 ms P99. Mission contact updates averaged 0.0038 ms each, 0.0112 ms P99. GC pauses averaged 0.243 ms, P99 3.966 ms, max 6.854 ms. These measured Python paths cannot explain the single 188.57 ms frame; rendering, driver work, or a camera/shadow transition is the stronger remaining lead, not a proven cause.

Raw profile: `evidence/bengaluru/b45/performance/b45-profile-current-1.json`. No other game or profiler process was active during this capture. The later vehicle close-up capture is outside this profile window.

## Final integrated samples after minimap optimization

The first fully integrated main-loop sample exposed a new minimap cost: average 79.56 FPS, 1% low 20.61 FPS, P95 28.57 ms, with many 30 ms intervals. Its HUD averaged 1.90 ms. The heading-up minimap was rasterizing 160x160 pixels in Python and recreating marker text nodes as the player moved.

The texture resample is now vectorized and moving site labels are repositioned instead of destroyed/recreated. Two subsequent visible 60-second runs used the same Intel Balanced 1600x900 setup:

| Run | Average FPS | 1% low | P95 | P99 | >30 ms frames | Max frame |
|---|---:|---:|---:|---:|---:|---:|
| Vectorized map 1 | 95.94 | 51.89 | 13.16 ms | 15.11 ms | 1 | 188.89 ms |
| Vectorized map 2 | 95.06 | 51.73 | 13.18 ms | 15.19 ms | 1 | 186.54 ms |

Median across the two runs: 95.50 average FPS, 51.81 FPS 1% low, 13.17 ms P95, 15.15 ms P99, and one >30 ms frame per run. The single remaining outlier again occurs about 0.23 seconds after the 33.18 second route turnaround. Whole Python game tick P95 was 2.15–2.17 ms and HUD P95 was 1.20–1.21 ms, so those measured Python paths do not account for the outlier. Rendering/driver/shadow invalidation remains an unproven cause.

The raw profile records are `evidence/bengaluru/b45/performance/b45-profile-vectorized-map-1.json` and `b45-profile-vectorized-map-2.json`. The regression sample is retained as `b45-profile-final-2.json` to document the issue and fix; it is not included in the final matched summary above.

Example from the workspace root:

```powershell
.\runtime\python.exe tools\profile_b45_frame.py --label b45-profile-1 --out evidence\bengaluru\b45\performance\b45-profile-1.json --seconds 60
```

Use a fresh process for each run, the same visible window size and Intel preset, and avoid running another game, profiler, or shader build concurrently. Compare at least three matched runs. This profile is intentionally separate from the B4 matched baseline because B4.5/B5 changes actor, traffic, camera, visual, and audio behavior.

## Low-risk guidance

- Keep pedestrian and traffic counts fixed and small; avoid adding per-frame scene nodes, textures, or shader variants for ambient life.
- Cache static ground-height results and other geometry-derived values for actors where their positions change slowly. Keep collision and traffic direction behavior intact.
- Avoid rebuilding static materials or shadow casters during normal traversal. Warm relevant material/shader variants before the first gameplay frame if a GPU trace confirms first-visibility compilation.
- Preserve the B4 raw data as a separate baseline. Claim a pacing improvement only from matched visible runs with a better 1% low and P95/P99 and no regression in route, quality, or feature behavior.

No production gameplay changes are made by this diagnostic. Capture at least two further matched visible runs after the in-flight visual/navigation/vehicle changes are integrated before treating the current one-run improvement as final.
