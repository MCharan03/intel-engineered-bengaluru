# B3 Performance Report

## Method

Three fresh visible-window processes ran the same 60-second Intel Balanced (Medium) scenario at 1600×900 after a 3-second warm-up. Each used the 13th Gen Intel Core i7-13650HX, OpenGL 4.6.0 Build 32.0.101.7088, and the detected `Intel(R) RaptorLake-S Mobile Graphics Controller`. The route reversed within the same street; Engineering Vision and future comparison were triggered at the same timestamps. Raw reports are `evidence/bengaluru/b3/performance/release-final/900p-medium-1.json` through `900p-medium-3.json`.

| Run | Average FPS | 1% low | Median frame ms | P95 ms | P99 ms | Peak RAM MiB |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 107.50 | 49.09 | 9.36 | 13.82 | 16.09 | 949.2 |
| 2 | 108.01 | 51.59 | 9.09 | 13.76 | 15.24 | 949.1 |
| 3 | 106.42 | 51.56 | 9.89 | 13.86 | 15.65 | 949.6 |
| Median of runs | 107.50 | 51.56 | 9.36 | 13.82 | 15.65 | 949.2 |

Across runs, average FPS was 107.31, the median 1% low was 51.56 FPS, and the worst observed frame was 195.4 ms. Process CPU averaged 57.9–59.7%. Windows GPU Engine counters recorded 48–52 samples per run, averaging 80.0–81.0% on the busiest process 3D engine (maximum 86.9–91.9%). Counter files are alongside the raw reports. Draw-call counts were not exposed by this runtime harness.

## Stall trace and assessment

A separate diagnostic run stored frame timestamps in `evidence/bengaluru/b3/performance/release-final/stall-trace.json`. Its largest frame was 198.6 ms at 33.447 seconds, 0.237 seconds after the 33.21-second route turnaround. Other >30 ms intervals appeared at 10.34, 10.38, 10.41, 22.99, 53.40, 60.26, and 60.37 seconds. That single trace points to a turnaround-associated spike but does not prove it is the only cause; the other intervals were spread through the run. The issue needs repeated tracing before a production-side change can be attributed confidently.

The 900p Medium target is met on average; median and P95 frame times are below 16.67 ms. The 1% lows remain below 60 FPS and occasional long frames persist, so this is not described as perfectly stable. Current gameplay inference ran on the Intel CPU; separate science validation measured OpenVINO on both the Intel CPU and Intel iGPU.

These figures are specific to this system and should not be generalized to all Intel integrated graphics.
