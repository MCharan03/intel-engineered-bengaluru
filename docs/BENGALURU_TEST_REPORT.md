# Bengaluru B1/B2 Test Report

Date: 13 December 2026 (Asia/Calcutta). These are fresh post-vehicle-integration results unless stated otherwise.

## Regression

- Live `main.py --verify` replay completed all 16 checkpoints: start; walking input; three site conversations/scans and funding choices; inlet storm; original/restored future comparison; Intel Technology Centre; save/reload. Reloaded story retained choices `[true, false, true]` and 15 credits. Evidence: [`events.json`](../evidence/renaissance/replay/events.json), captures under `evidence/renaissance/replay/`.
- Science validation passed 24 paired scenarios and 1,000 randomized closed-grid conservation trials. Largest residual was `5.684341886080802e-14`; flat-basin, dry-boundary and lake-outlet checks passed. Scenario land MAE range was `0.00548–0.00663 m`. Raw results: [`science-validation.json`](../evidence/bengaluru/b1_b2/science-validation.json).
- OpenVINO ran 60 warm CPU and 60 warm Intel iGPU predictions. CPU median / P95: `0.331 / 0.829 ms`; iGPU median / P95: `0.970 / 2.101 ms`. The game selected the CPU inference path. Device names in JSON identify the 13th Gen Intel Core i7-13650HX and Intel RaptorLake-S Mobile Graphics Controller.

## Visible Intel benchmark

Each sample used the visible window, a 3-second warmup, 36 seconds of measured walking through the north street, live traffic and no capture/encoding. Three separate fresh processes used the Intel RaptorLake-S Mobile Graphics Controller, OpenGL `4.6.0 - Build 32.0.101.7088`, and 13th Gen Intel Core i7-13650HX. Detailed records are in [`performance-final/`](../evidence/bengaluru/b1_b2/performance-final/).

| Resolution | Mean FPS | 1% low FPS | P50 ms | P95 ms | P99 ms | Max ms | Peak process memory |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1280 × 720 Performance | 164.6 | 109.1 | 6.05 | 6.84 | 7.48 | 14.87 | 918 MiB |
| 1600 × 900 Balanced | 148.6 | 70.1 | 6.07 | 12.67 | 13.76 | 15.63 | 949 MiB |
| 1920 × 1080 Cinematic | 98.5 | 51.3 | 11.48 | 15.14 | 18.28 | 26.34 | 988 MiB |

All measured averages and 1% lows exceed the brief's 60 FPS target at 720p and 900p; 1080p also exceeds the optional 30–45 FPS average target. Frame pacing is less consistent at 900p/1080p, and memory use is high for an integrated graphics laptop. The earlier Renaissance 1080p hitch did not recur in these single fresh samples; repeat sampling is still useful before a production claim.

## Runtime and package

- The game reads the OpenGL adapter at startup and stops unless its name identifies Intel. All three visible sample JSON records name the Intel adapter.
- Blender 5.3.1 headless CLI, 1K texture baking, UV validation, mesh decimation, two LOD exports and GLB exports passed for six Poly Haven props and five vehicle GLBs. Per-asset metrics are in `assets/district/blender/pipeline-report.json` and `assets/vehicles/blender/pipeline-report.json`.
- `panda3d-gltf` 1.3.0 loaded both optimized bus and auto GLBs in the bundled Python runtime. The live game and capture harness also loaded the assets with no model-load errors.
- Package ZIP integrity is checked by `tools/package.py`; a full extracted copy of this new package has not yet been launched from a clean external directory.

## Remaining visual issues

The resident NPCs remain procedural/blocky and fail gate B. Market goods remain partly procedural. Facade grammar, world-boundary views, material darkness and low-poly proportions need another art pass. The scenario remains a fictional illustrative street and synthetic flood model; no real-world Bengaluru flood validation is claimed.
