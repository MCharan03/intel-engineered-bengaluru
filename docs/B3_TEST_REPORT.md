# B3 Test Report

## Results

- **Scientific regression:** passed. `verify_science.py` reports all 24 paired scenarios and 1,000 closed-grid conservation trials; maximum conservation residual was 5.684341886080802e-14 m-cells. Analytical basin, dry-boundary, lake-outlet, intervention-locality, CPU inference, and Intel `GPU.0` OpenVINO inference checks passed.
- **Story and rendering tests:** 6 passed. These cover funding/deferral, save recovery, all reusable material families, missing-GLB procedural fallback, distinct actual quality budgets, and smooth weather-state blending.
- **Visible Intel mission replay:** passed all 16 recorded events: launch, movement, all three field sites and decisions, storm, original/restored comparison, Technology Centre, and save/reload. The replay also produced a 45-second 1280×720 H.264 gameplay clip from the visible window.
- **Rendering evidence:** captured and visually inspected the ten named B3 frames and two three-build comparison sheets. They are under `evidence/bengaluru/b3/`.
- **Blender:** headless CLI verified as Blender 5.3.1. The Blender Python pipeline completed all five vehicle GLBs, UV validations, base-color bakes, 65% base-mesh decimation, LOD1/LOD2 generation, and export. See `assets/vehicles/blender/pipeline-report.json` and `assets/vehicles/MANIFEST.json`.
- **Release preservation:** pre-change B3 checkpoint and B1/B2 release have the same SHA-256 (`865FA0E5AF772632CFCD2A28B0AB63D37414C3D04631C1C4A995E5CF8B63449C`). Renaissance and B1/B2 source release files were kept separate.

## Remaining release smoke check

The clean extraction of the built B3 candidate must still launch through `Launch.cmd --verify` before B3 handover. Character acceptance remains untested because no FBX assets were present in `assets/people/npc_source/`.


## Release-candidate smoke test

- Candidate: `release/B3/Bengaluru-B3-Windows-Release-Candidate.zip`
- The candidate ZIP has a separate `.sha256` sidecar next to it.
- ZIP CRC verification and unique archive-path check passed; extracted to `C:\Users\malle\AppData\Local\Temp\Bengaluru-B3-Release-Smoke-SelfContained-20261213`.
- Launched the extracted copy with `Launch.cmd --verify`. The replay detected the Intel Raptor Lake adapter and completed all 16 events with no dependency or asset-load failures. The clean-extraction event log is `evidence/bengaluru/b3/clean-extract-events.json`.
- B1/B2 package and the pre-change B3 checkpoint remain byte-identical at SHA-256 `865FA0E5AF772632CFCD2A28B0AB63D37414C3D04631C1C4A995E5CF8B63449C`. `Renaissance-Windows.zip` remains separate and unchanged (SHA-256 `ABC7C48B47AB1E3D46D1783F57B4C5354E3B24E6816B9F6E2719E5800BDBDB8E`).


