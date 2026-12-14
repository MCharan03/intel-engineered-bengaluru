# FINAL handover

## Interrupted state recovered

The previous agent stopped during B6 with no B6 code written: there was no
`docs/FINAL_ASCENSION_PROGRESS.md` and no `evidence/bengaluru/b6/`. The B5
release still matched its sidecar
(`859593eb…7fc59cb708c` short form is not used here; see
`release/B5/Bengaluru-B5-Windows-Release-Candidate.zip.sha256`), the B6 pre-change
checkpoint existed, and a completed clean-extraction replay log was found in the
system temp folder. Nothing was overwritten and no process was terminated.

## Implemented in B6

`technology.py` plus its `main.py` integration: Intel hardware telemetry, the
15 x 15 flood laboratory with depth legend and cell inspection, storm replay,
an explicit Run AI Analysis action with compile, cold and warm timings, an
engineering sandbox with its own 80-credit budget, a model-information panel and
an eight-step judge demonstration that runs real inference. Twelve new unit
tests in `test_b6_lab.py`.

## Implemented in B7

Camera framing correction, minimap rim, full-map overlay ordering fix (GPS
route, site markers and player marker were being hidden by the map raster),
off-view marker clamping, a parameterised benchmark tool, final evidence capture
at 1600 x 900, packaging and documentation.

## Files added or changed

| File | Change |
| --- | --- |
| `technology.py` | New: NADI Intelligence Centre |
| `main.py` | Laboratory wiring, map overlay ordering, help label, marker clamp |
| `gameplay.py` | Default camera distance, pitch and aim height |
| `minimap.py` | Raster channel order, rim ring |
| `benchmark.py` | Configurable duration, output path and label |
| `tools/lab_smoke.py` | New: science and windowed laboratory checks |
| `tools/capture_final.py` | New: 1600 x 900 evidence capture |
| `tools/package_final.py` | New: FINAL archive builder |
| `test_b6_lab.py` | New: 12 tests |
| `docs/final/*` | Submission documentation |
| `docs/FINAL_ASCENSION_PROGRESS.md` | Resume file |

## Tests

`runtime\python.exe -m unittest discover -s . -p "test_*.py"` — 44 passed, 0
failed. The 16-event visible replay passed in full and produced evidence.

## Scientific results

Land-cell surrogate MAE against the solver at 180 mm: 5.81 mm on CPU, 5.77 mm on
the iGPU. Solver pair plus forecast takes about 7 ms. No validation against
observed Bengaluru flooding exists, and the build says so on screen.

## Intel results

Adapter Intel(R) RaptorLake-S Mobile Graphics Controller. Inference devices
`CPU` and `GPU.0`. OpenVINO 2026.5.0. Warm median 0.253 ms on CPU and 0.404 ms
on the iGPU without the window; 0.156 ms and 4.10 ms with the game running. The
iGPU is slower here and no speedup is claimed.

## Performance

Three 60 s runs at 1600 x 900: mean 106.46, 107.08, 107.16 FPS; median 101.52,
102.35, 102.55; 1% low 73.32, 74.43, 73.71. A 180 s run: 108.83 mean, 106.45
median, 74.33 1% low, P99 13.45 ms, worst frame 22.31 ms, peak RSS 611 MiB.

## Remaining known defects

- Character, vehicle and building art is simple and stylised.
- No observed-flood validation.
- Hands-on mouse capture, fullscreen and venue-monitor framing are unchecked by
  a human.
- No new gameplay video was recorded in this session.

## Evidence

`evidence/bengaluru/final/` holds 33 gameplay and laboratory screenshots at
1600 x 900 plus `performance/`. Earlier evidence folders are untouched.

## Launch

Extract `INTEL-Engineered-BENGALURU-Windows.zip` and run
`INTEL Engineered BENGALURU.exe` or `Launch.cmd`. See `QUICK_START.md`.
