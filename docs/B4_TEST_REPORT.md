# B4 Test Report

## Completed

- Character export and runtime: Blender 5.3.1 headless import/export; Panda3D `Actor` load, skeleton and animation playback; rendered verification image; NPC dialogue/work/weather transitions.
- Gameplay regressions: 11 tests passed across story funding/defer/save recovery, materials, optional-asset fallback, quality presets, weather, camera terrain/tree/shoulder collision, clear-path probe optimization, and duplicate funding prevention. The visible replay also verified clear framing around the moving foreground bus.
- Visible Intel replay: two complete runs, 16 events each. Funding plans were `[true,false,true]` and `[false,true,true]`; both respected their credit limits and reached the Technology Centre, two-future comparison and save-state recovery.
- Science regression: 24 paired scenarios and 1,000 closed-grid conservation trials passed. Maximum residual was `5.684341886080802e-14 m-cells`. Analytical basin, dry boundary, lake outlets, local interventions and OpenVINO CPU plus Intel `GPU.0` checks passed. Raw output: `evidence/bengaluru/b4/science-validation.json`.
- Renderer: both visible replays detected the Intel Raptor Lake adapter. See `evidence/renaissance/replay/events.json` for the most recent event list and the replay video/evidence folder for visual captures.
- Release candidate: `release/B4/Bengaluru-B4-Windows-Release-Candidate.zip`. The ZIP passed CRC verification with 4,001 unique archive paths; SHA-256 is recorded in the adjacent `.zip.sha256` sidecar. Package creation excludes caches, frame sequences and the unlicensed/unverified unused download `bravos_game_br_part_3.zip`.
- Clean extraction: extracted to `C:\Users\malle\AppData\Local\Temp\Bengaluru-B4-Smoke-20261214-095838` and launched via `Launch.cmd --verify`. The Intel renderer check passed and all 16 replay events completed with exit code 0. The event log is `evidence/bengaluru/b4/events-clean-extract.json`.
- Preservation: the B4 pre-change checkpoint still matches the B3 release SHA-256 `F8F86D90D341E5D522E1B02ECC1447894B6D8DD053A2604FEF4AEF3D3BCA6D3A`; the separate B1/B2 ZIP remains at `865FA0E5AF772632CFCD2A28B0AB63D37414C3D04631C1C4A995E5CF8B63449C`.

## Checks not claimed

The replay validates the serialized story state by writing and rereading it; it does not simulate a second interactive session that reloads a save. Direct shoulder-switch input, detailed foot-contact/sliding review, and the full set of three funded interventions in one story are not covered by the replay. The total intervention cost exceeds the starting 80-credit budget, so the candidate validates separate affordable funding paths instead.
