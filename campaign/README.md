# INTEL Engineered BENGALURU

**Engineer the city. Change its future.**

A short third-person engineering game set in a Bengaluru-inspired district. You
walk Lake Road, meet three residents, scan the drains and spend a fixed budget of
works credits before the monsoon. Every flood number on screen comes from a
numerical solver and a local OpenVINO surrogate, and the game shows how far the
two disagree.

Windows 10/11 x64 · Intel integrated graphics · offline · no installer

![Lake Road at dawn](website/assets/shots/02-street-exploration.jpg)

## What you do

| Site | Resident | Works | Cost |
| --- | --- | --- | ---: |
| Market inlet | Meera, flower seller | Clear the blocked grate | 35 |
| Bus crossing | Joseph, bus conductor | Retrofit the raised, permeable crossing | 40 |
| Lake edge | Leela, lake steward | Plant a retention garden | 30 |

The budget is 80 credits, so two works can be funded. `B` compares the original
district and your funded district in the same storm, from the same camera.

## Quick start

1. Download `INTEL-Engineered-BENGALURU-Windows.zip` (274 MiB) from Releases.
2. Extract the whole archive and keep the folder together.
3. Run `INTEL Engineered BENGALURU.exe` or `Launch.cmd`.

The bundled runtime needs no Python install and no network. The launcher sets the
Windows power-saving GPU preference, and the game stops with a message if the
active OpenGL renderer is not Intel.

| Key | Action |
| --- | --- |
| W A S D / mouse | Walk / orbit |
| Shift / Space | Sprint / jump |
| E / V | Talk or inspect / Engineering Vision |
| 1 / 2 | Fund or defer the works |
| M / Tab | District map / Intel laboratory |
| B | Compare the original and funded futures |
| Esc / F5 | Pause / save |

## The Intel laboratory

Press **Tab** in the field. The NADI Intelligence Centre shows the real adapter,
the real processor, the OpenVINO version, the available inference devices and a
measured inference latency for the current run. Key `4` switches between the
Intel CPU and the Intel integrated GPU. Key `R` re-runs the solver pair and one
OpenVINO call. Key `6` opens the model card. Key `J` runs an eight-step guided
demonstration that executes real inference.

Measured on an Intel Core i7-13650HX with Intel RaptorLake-S integrated
graphics, OpenVINO 2026.5.0, batch size one, warm request reuse, 24 runs after
one cold call:

| Device | Cold | Median | P95 |
| --- | ---: | ---: | ---: |
| Intel CPU, 4 threads, FP32 | 3.20 ms | **0.253 ms** | 0.323 ms |
| Intel iGPU `GPU.0` | 1.34 ms | **0.404 ms** | 0.744 ms |

The integrated GPU is slower here. The build reports that instead of claiming a
speedup. With rendering on the same GPU, the in-game panel measures 0.156 ms on
the CPU and 4.10 ms on the iGPU.

## Science, honestly

- The district is 44 m × 124 m, discretised into 15 × 15 cells, over a fixed
  three-hour storm. Lake cells act as water outlets and are excluded from land
  metrics.
- `scientific/flood_engine.py` is the reference solver. A 12-channel fully
  convolutional network with 77,409 parameters estimates the same field and is
  exported to OpenVINO FP32.
- Validation covers 24 paired solver scenarios across 120, 180 and 240 mm,
  1,000 closed-grid conservation trials (largest residual 5.7 × 10⁻¹⁴) and
  cross-device output comparison. Land-cell MAE against the solver is 5.48 to
  6.63 mm; CPU and iGPU outputs agree within 3.17 mm.
- **The surrogate was trained on synthetic simulation scenarios. It has not been
  validated against observed Bengaluru flooding.** The district is
  Bengaluru-inspired, not a geographically verified digital twin. Landscaping is
  artistic and carries no scientific meaning.

## Performance

Three matched 60-second runs at 1600 × 900 on the Intel Balanced preset, visible
window, no capture, measured with `benchmark.py`:

| Run | Mean FPS | Median FPS | 1% low | Worst frame |
| --- | ---: | ---: | ---: | ---: |
| 1 | 106.46 | 101.52 | 73.32 | 22.06 ms |
| 2 | 107.08 | 102.35 | 74.43 | 18.12 ms |
| 3 | 107.16 | 102.55 | 73.71 | 20.09 ms |

A 180-second session measured 108.83 mean FPS, 9.39 ms P50, 13.45 ms P99,
22.31 ms worst frame and 611 MiB peak resident memory.

## Repository layout

```
main.py                 application, mode machine, task tick
technology.py           NADI Intelligence Centre
gameplay.py             protagonist, contacts, traffic, camera
world.py                district geometry and lighting
science.py              solver pair, encoder, OpenVINO forecast
scientific/             reference flood engine and the FP32 IR
navigation.py minimap.py  A* routes and the district raster map
cinema.py audio.py interface.py story.py  presentation and persistence
verify_game.py          scripted visible replay of the whole story
benchmark.py            frame-time measurement
test_*.py               unit tests
tools/                  capture, packaging, evidence and pipeline scripts
docs/                   reports, science, performance and submission notes
website/                the project site published from this folder
```

## Build and test

```
runtime\python.exe -m unittest discover -s . -p "test_*.py"   # 44 tests
runtime\python.exe benchmark.py --seconds 60                  # frame timing
runtime\python.exe verify_game.py                             # scripted replay
runtime\python.exe tools\package_final.py                     # release archive
```

The bundled runtime contains Panda3D, NumPy, psutil and OpenVINO. Capture tools
in `tools/` need extra temporary packages and are not part of the release.

## Limitations

- Art is simple and stylised. Imported vehicle bodies render too dark on the
  tested Intel path, so traffic uses readable runtime meshes.
- Only one district and three missions exist.
- No observed-flood validation. The model is a teaching proxy.
- The official submission guide was not available in the workspace, so
  guide-specific compliance is unverified.

See [known limitations](docs/final/KNOWN_LIMITATIONS.md) and the
[Gold Master acceptance report](docs/final/GOLD_MASTER_ACCEPTANCE.md).

## Licence and credits

Project code is released under the MIT licence pending owner confirmation; see
`LICENSE`. Third-party terms are listed in `NOTICE.md` and
[docs/final/ASSET_LICENSES.md](docs/final/ASSET_LICENSES.md).

Built with Panda3D, Python 3.11 and OpenVINO. Assets: Poly Haven and Mint models
(CC0), Stef and Quaternius character rigs (CC0), Microsoft TalkingHead (MIT), a
public-domain Beethoven theme, and font files loaded from Windows.
