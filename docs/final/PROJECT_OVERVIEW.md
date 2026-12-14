# INTEL Engineered BENGALURU — project overview

**Engineer the city. Change its future.**

A short third-person engineering game set in a Bengaluru-inspired district. The
player walks Lake Road, meets three residents, scans the infrastructure, reads a
local AI forecast and decides how to spend 80 fictional works credits.

## What the player does

1. Meet Meera at the market inlet and inspect the blocked grate.
2. Meet Joseph at the bus crossing and inspect the flood-prone road.
3. Meet Leela at the lake steps and inspect the bank.
4. Fund or defer one intervention per site. The budget covers two of the three.
5. Compare the original and the funded district in the same storm.

## What runs under the game

| Layer | Implementation |
| --- | --- |
| Renderer | Panda3D, OpenGL, Intel integrated graphics only |
| Numerical model | `scientific/flood_engine.py`, 15 x 15 cells, 44 m x 124 m district, 3-hour storm |
| Surrogate model | 12-channel fully convolutional network, 77,409 parameters, OpenVINO FP32 IR |
| Runtime | Bundled Python 3.11, no installation and no network access |
| Story state | Local JSON save under `%LOCALAPPDATA%\EngineeredBengaluru` |
| Laboratory | `technology.py`, the NADI Intelligence Centre added in B6 |

## Honest scientific position

The flood model is a proxy. The solver uses game-scale assumptions for drainage,
infiltration and downhill transfer. It is not a calibrated hydrological model.
The neural surrogate is trained on scenarios that the solver itself produced.
Neither model has been validated against observed Bengaluru flooding, and the
district is a Bengaluru-inspired set, not a geographically verified digital twin.

## Release line

| Milestone | State |
| --- | --- |
| Renaissance, B1-B2, B3, B4 | Preserved, unchanged |
| B5 release candidate | Preserved, SHA-256 unchanged |
| B6 | Adds the NADI Intelligence Centre |
| FINAL | B6 plus B7 visual corrections, measurement and packaging |
