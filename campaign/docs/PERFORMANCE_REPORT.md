# Intel performance report

Measured 13 December 2026 on the i7-13650HX laptop with the OpenGL renderer reporting Intel RaptorLake-S Mobile Graphics Controller. The Windows launcher requests the power-saving adapter. The application rejects a graphics adapter whose renderer name does not identify Intel.

Each standard sample held the same northbound walking input through live traffic for 30 seconds after a three-second warmup. The 720p samples were repeated three times. Sample 3 is retained even though it was a substantial outlier. Each row includes its own JSON record.

| Preset and resolution | Mean FPS | 1% low FPS | P95 frame ms | Peak memory MiB |
| --- | ---: | ---: | ---: | ---: |
| Performance, 1280 × 720, sample 1 | 162.8 | 87.8 | 6.99 | 433.0 |
| Performance, 1280 × 720, sample 2 | 162.8 | 87.3 | 7.02 | 433.3 |
| Performance, 1280 × 720, sample 3 | 103.3 | 37.6 | 17.78 | 433.1 |
| Balanced, 1600 × 900 | 127.4 | 43.0 | 13.43 | 464.5 |
| Cinematic, 1920 × 1080 | 83.0 | 44.1 | 17.11 | 502.9 |
| Extended, 1280 × 720, 70 seconds | 159.4 | 66.7 | 7.36 | 433.1 |

The extended run exercised walking, Engineering Vision and a futures switch. It had one 192 ms maximum frame interval. The samples meet the nominal average frame targets. The 900p run's 1% low falls short of a stable 60 FPS. Fresh-process results vary across repeats. Application loop timing reflects the visible window but is not a measurement of display presentation latency.

The updated OpenVINO validation measured 60 warm requests on each supported Intel backend. CPU median was 0.436 ms and iGPU median was 1.809 ms. The game schedules inference asynchronously on the CPU, which had lower median latency. The in-game technology centre allows switching to the iGPU for demonstration. The reported inference measurement excludes model compilation and uses a synthetic simulator workload. See [science validation](../evidence/renaissance/science-validation.json).

All performance records, including four historical baseline runs, are stored under [performance evidence](../evidence/renaissance/performance). The previous stationary capture overlapped video encoding and is documented separately. It is not used as the new traversal benchmark.
