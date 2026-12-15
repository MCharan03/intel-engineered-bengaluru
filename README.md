# INTEL Engineered BENGALURU

A playable flood-resilience game for Intel Game for Good 2026.

## What is this game

You are Bengaluru's district engineer. Before the monsoon hits, you walk three
flooded districts, clear drains, collect waste, place barricades and run pumps,
and fund three real works with a limited budget of restoration credits. Every
flood number comes from a numerical solver and an on-device Intel OpenVINO AI
model, and the game shows how far the two disagree.

## Why it matters

Bengaluru floods because of blocked drains, hard surfaces and low-lying roads.
This game turns that into a playable choice: spend limited credits where they
matter, then watch the water recede. The AI runs on the laptop's Intel hardware,
offline, with no cloud cost and no data leaving the machine.

## What you do

| Site | Resident | Work | Cost (CR) |
| --- | --- | --- | ---: |
| Kere Market | Meera, flower seller | Clear 5 drains; collect 6 waste piles | 150 (earned) |
| West Residential | Residents | Inspect 3 homes; clear 2 debris piles; place and start the pump | 200 (earned) |
| North Underpass | Commuters | Scan the underpass; place 3 barricades; clear the blockage; pump until depth is at or below 15 cm for 2 s; reopen the road | 300 (earned) |

Total reward: 650 CR. Missions 04 and 05 are future content and are not
playable in this build.

## Requirements

- Intel-powered Windows 10/11 x64 PC.
- Intel integrated graphics.
- No internet connection needed.
- No Python install needed.

## Install and run

1. Download the zip from the campaign-rc5 release:
   https://github.com/MCharan03/intel-engineered-bengaluru/releases/download/campaign-rc5/INTEL-Engineered-BENGALURU-Campaign-RC5.zip
2. Extract the whole archive and keep the folder together.
3. Run `INTEL Engineered BENGALURU.exe` or `Launch.cmd`.
4. If the game stops and says the active OpenGL renderer is not Intel, open
   Windows Graphics Settings and set `runtime\python.exe` to Power saving
   (Intel). `Launch.cmd` already requests Intel for this Python.
5. To close the game, close the window or press Alt+F4.

The bundled runtime needs no Python install and no network.

## Controls

| Key | Action |
| --- | --- |
| W A S D / mouse | Walk / orbit |
| Shift / Space | Sprint / jump |
| E | Talk or inspect |
| V | Engineering Vision |
| 1-5 | Tools |
| M | District map |
| Tab | NADI laboratory |
| B | Compare original and funded futures |
| Esc / F5 | Pause / save |

## The Intel laboratory

Press Tab in the field. The NADI Intelligence Centre shows the real adapter,
the real processor, the OpenVINO version, the available inference devices and
a measured inference latency for the current run. Key 4 switches between the
Intel CPU and the Intel integrated GPU. Key R re-runs the solver pair and one
OpenVINO call. Key 6 opens the model card. Key J runs an eight-step guided
demonstration that executes real inference.

Measured on an Intel Core i7-13650HX with Intel RaptorLake-S integrated
graphics, OpenVINO 2026.5.0, batch size one, warm request reuse, 24 runs after
one cold call:

| Device | Cold | Median | P95 |
| --- | ---: | ---: | ---: |
| Intel CPU, 4 threads, FP32 | 3.20 ms | 0.253 ms | 0.323 ms |
| Intel iGPU `GPU.0` | 1.34 ms | 0.404 ms | 0.744 ms |

The integrated GPU is slower here. The build reports that instead of claiming a
speedup. With rendering on the same GPU, the in-game panel measures 0.156 ms
on the CPU and 4.10 ms on the iGPU.

## Science, honestly

- The district is 44 m x 124 m, discretised into 15 x 15 cells, over a fixed
  three-hour storm. Lake cells act as water outlets and are excluded from land
  metrics.
- `scientific/flood_engine.py` is the reference solver. A 12-channel fully
  convolutional network with 77,409 parameters estimates the same field and is
  exported to OpenVINO FP32.
- Validation covers 24 paired solver scenarios across 120, 180 and 240 mm,
  1,000 closed-grid conservation trials (largest residual 5.7 x 10^-14) and
  cross-device output comparison. Land-cell MAE against the solver is 5.48 to
  6.63 mm; CPU and iGPU outputs agree within 3.17 mm.
- The surrogate was trained on synthetic simulation scenarios. It has not been
  validated against observed Bengaluru flooding.
- The scientific solver and the OpenVINO model cover only the original
  44 m x 124 m grid. The three new districts use a separate, labelled gameplay
  zone model. It is a gameplay approximation with volume accounting. It is not
  validated by the CNN and makes no scientific claim.
- Gameplay water and scientific water are two different things. The on-screen
  label says which one you are looking at.

## Performance

Measured on Intel RaptorLake-S integrated graphics, 720p, 20 s walk per
district:

| District | Mean FPS | Median FPS | p99 ms | 1% low |
| --- | ---: | ---: | ---: | ---: |
| Kere Market | 93.0 | 97.6 | 23.93 | 41.8 |
| West Residential | 121.5 | 160.4 | 22.27 | 44.9 |
| North Underpass | 141.8 | 164.1 | 18.74 | 53.4 |

## Demo video

https://github.com/MCharan03/intel-engineered-bengaluru/releases/download/campaign-rc5/CAMPAIGN_M41_GAMEPLAY.mp4

116.6 s, 1280 x 720, 52 MB.

## Repository and licence

- Repository: https://github.com/MCharan03/intel-engineered-bengaluru
- Release tag: campaign-rc5
- Licence: MIT. See `LICENSE` and `NOTICE.md`.
- Character assets: Meera uses the CC0 "npc girl Stef" rig; Joseph uses the
  CC0 Quaternius "Animated Human" rig. Credits are listed in
  `assets/people/LICENSE.md`.