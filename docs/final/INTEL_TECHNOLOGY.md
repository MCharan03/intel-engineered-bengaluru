# Intel technology in the build

## Hardware reported at runtime

Measured on the target machine during the B6 checks:

| Item | Value |
| --- | --- |
| Processor | 13th Gen Intel(R) Core(TM) i7-13650HX |
| Rendering adapter | Intel(R) RaptorLake-S Mobile Graphics Controller |
| OpenVINO | 2026.5.0 |
| Inference devices reported | `CPU`, `GPU.0` |
| Deployed model precision | FP32 compute, FP16 weights inside the IR |

## Rendering and inference are separate

Rendering uses the Intel integrated GPU through OpenGL. Inference runs on the
OpenVINO device the player selects, and the screen always shows which one ran.
No utilisation, thermal or NPU figure is displayed, because this build cannot
read one. The panel says so instead of inventing a number.

## Measured inference latency

Batch size one, warm request reuse, 24 measured runs after one cold call,
identical input, `PERFORMANCE_HINT=LATENCY`:

| Device | Compile | Cold | Warm median | Warm P95 |
| --- | ---: | ---: | ---: | ---: |
| Intel CPU (4 threads, FP32) | 132.8 ms | 3.20 ms | 0.253 ms | 0.323 ms |
| Intel iGPU `GPU.0` | 167.6 ms | 1.34 ms | 0.404 ms | 0.744 ms |

Those figures come from `tools/lab_smoke.py --science`, which never opens a
window. With the game running and drawing the district on the same integrated
GPU, the in-game laboratory measured CPU 0.156 ms and `GPU.0` 4.10 ms for the
same 180 mm scenario. The iGPU is slower in both contexts on this machine. The
build does not claim a speedup.

## Device selection

The device is shown on the telemetry panel and in the OpenVINO panel. Key `4`
cycles the reported Intel devices and re-runs the analysis. A failure falls back
to the Intel CPU and says so; the switch is never silent.

## Model transparency

The laboratory includes a model-information panel (key `6`) covering training
data origin, architecture, inputs, output, precision, validation and limits. It
states that the surrogate was trained on synthetic scenarios and has not been
validated against observed Bengaluru flooding.
