# Performance report

## Conditions

- 13th Gen Intel Core i7-13650HX, Intel RaptorLake-S integrated graphics.
- 1600 x 900, windowed, Intel Balanced preset, shadows 1536, 1,350 rain lines.
- Visible window, no screen capture, 3 s warm-up excluded from statistics.
- Walking north along Lake Road from (2, -32) with live traffic.
- Measured by `benchmark.py`; raw JSON in `evidence/bengaluru/final/performance/`.

## Three matched 60-second runs

| Run | Mean FPS | Median FPS | 1% low FPS | Max frame |
| --- | ---: | ---: | ---: | ---: |
| 1 | 106.46 | 101.52 | 73.32 | 22.06 ms |
| 2 | 107.08 | 102.35 | 74.43 | 18.12 ms |
| 3 | 107.16 | 102.55 | 73.71 | 20.09 ms |

Run 1 frame-time distribution: P50 9.85 ms, P95 12.70 ms, P99 13.64 ms,
process CPU 71 %, peak RSS 612 MiB.

## Extended 180-second session

| Mean FPS | Median FPS | 1% low FPS | P50 | P95 | P99 | Max frame | Peak RSS |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 108.83 | 106.45 | 74.33 | 9.39 ms | 12.74 ms | 13.45 ms | 22.31 ms | 611 MiB |

The player travelled 111 m of the district in that session.

## Comparison with B5

| Metric | B5 | B7 FINAL |
| --- | ---: | ---: |
| Median average FPS | 95.50 | 106.5 to 107.2 |
| Median 1% low | 51.81 | 73.3 to 74.4 |
| P95 frame time | 13.17 ms | 12.70 ms |

Both targets were met: average FPS above 60, and 1% low above the B5 value. The
B5 profile contained one approximately 187 ms frame after a route turnaround. No
frame above 23 ms appeared in any B7 run, but these runs did not reproduce the
turnaround scenario, so the spike is reported as not observed here rather than
as fixed.

## Inference during play

| Measurement | Value |
| --- | --- |
| Land-cell surrogate MAE, CPU, 180 mm | 5.81 mm |
| Warm inference median, CPU, in game | 0.156 ms |
| Warm inference median, iGPU, in game | 4.10 ms |
| Solver pair plus forecast, one background job | about 7 ms |
