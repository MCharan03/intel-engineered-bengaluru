# B4 Performance Report

## Method

Three fresh, visible Intel Balanced (Medium) runs used the same 1600×900 route, 3-second warm-up, movement, Engineering Vision and future-comparison timings. The host was a 13th Gen Intel Core i7-13650HX with OpenGL 4.6.0 Build 32.0.101.7088 on `Intel(R) RaptorLake-S Mobile Graphics Controller`. Each measured interval lasted 60 seconds. The separate extended run lasted 180 seconds at the same preset and resolution. Raw JSON and slow-frame traces are under `evidence/bengaluru/b4/performance/release-final/`.

## Matched runs

| Run | Average FPS | 1% low FPS | P50 / P95 / P99 ms | Max frame ms | >30 ms intervals | Peak RAM MiB | CPU mean % |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 92.19 | 26.11 | 11.53 / 14.13 / 30.66 | 198.66 | 65 | 950.44 | 67.65 |
| 2 | 91.39 | 25.13 | 11.59 / 14.30 / 32.52 | 187.17 | 79 | 950.60 | 67.09 |
| 3 | 89.90 | 24.66 | 11.73 / 14.43 / 31.89 | 182.79 | 73 | 950.12 | 66.29 |
| Median | 91.39 | 25.13 | 11.59 / 14.30 / 31.89 | 187.17 | 73 | 950.44 | 67.09 |

The extended run passed at 89.72 FPS average, 26.79 FPS 1% low, 192.41 ms maximum frame, 951.13 MiB peak RAM and 65.42% mean process CPU. It ran for 180 seconds, including four route turns, Engineering Vision at 20 seconds and comparison at 45 seconds. No science error occurred. These game runs used OpenVINO CPU inference; separate science validation exercised both CPU and Intel `GPU.0`.

Windows GPU Engine counters recorded partial windows: 22 of 65 requested samples in run 1 (67.66% mean), 35 of 65 in run 3 (70.16%), and 105 of 185 in the extended run (71.52%). The counter monitor began after the render process was already underway. These are partial observations, not whole-run GPU averages. Raw counter files sit next to each run.

## Assessment

The 60 FPS average target is exceeded. The 1% lows remain far below 60 FPS and are lower than B3's 51.56 FPS median, so frame-pacing acceptance remains open. All three runs recorded dozens of intervals over 30 ms; each had its largest frame around the route turnaround. The extended run showed similar low-frame behavior and stable peak memory around 951 MiB. A more responsive average does not remove these stalls.

The camera obstruction search now returns after its clear direct path and checks only nearby blockers for alternative shoulders. Distant idle mission characters suspend skeletal playback and restart their state on approach. A GC-freeze diagnostic produced only a small short-run change, so the scene freezes its long-lived object graph after initialization without claiming this solves the frame-pacing problem. Earlier diagnostic samples, including the slower results, are retained under `evidence/bengaluru/b4/performance/pre-optimization/` and `diagnostic-animation-culling/`.

Measurements are specific to this machine. They do not establish frame rates on other Intel graphics systems.
