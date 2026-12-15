# FINAL ASCENSION progress

Updated 14 December 2026. Written so another agent can resume after a credit
exhaustion without repeating work.

## Recovery result

- The interrupted B6 session left no implementation. There was no
  `docs/FINAL_ASCENSION_PROGRESS.md` and no `evidence/bengaluru/b6/`.
- `release/B5/Bengaluru-B5-Windows-Release-Candidate.zip` still matches its
  sidecar: `859593ebe3385bbf855b918dae44ebc9a4f7da925db75d306b91d4bb81acd5d8`.
- B1-B2, B3, B4 release hashes still match their sidecars.
- `archive/B6-prechange-B5.zip` is the pre-B6 checkpoint and matches its sidecar.
- A clean extraction of B5 existed in the system temp folder with a complete
  16-event replay log, so the clean-extraction gate was already satisfied.
- No Python process from the previous session was running.

## B6 — NADI Intelligence Centre

New module `technology.py`, wired into `main.py` (`tech`, `lab`, `poll`, `escape`,
`number`, `compare`, tick and key bindings). Screen contents: hardware telemetry,
15 x 15 flood laboratory with depth legend and cell inspection, storm replay,
explicit "Run AI Analysis" with compile, cold and warm timings, engineering
sandbox with its own 80-credit budget, model-information panel, and an
eight-step judge demonstration that runs real inference.

Measured: CPU 0.156 ms warm median, iGPU `GPU.0` 4.10 ms in game; 0.253 ms and
0.404 ms without the window. The iGPU is not faster here and the build says so.

## B7 — corrections and release

- Camera: distance 4.25 to 4.9, pitch 12 to 9, aim height 1.40 to 1.26 so the
  engineer's feet stay in frame.
- Minimap: added a rim ring; fixed the blue/red channel order of every raster
  texture (this also affected the district map).
- Full map: raster forced under the overlays so the GPS route, site markers and
  player marker draw again; off-view markers clamp to the map edge.
- Performance: three 60 s runs at 1600 x 900 gave 106.5 to 107.2 mean FPS and
  73.3 to 74.4 FPS 1% low; a 180 s run gave 108.8 mean FPS, 9.39 ms P50 and a
  22.31 ms worst frame. No 187 ms spike was observed on this route.
- Release built: `release/FINAL/INTEL-Engineered-BENGALURU-Windows.zip`,
  3,960 entries, 287,659,286 bytes,
  SHA-256 `79ea0c72242cd2d5ac8c83a25152611c0004c61fd88afa9f177783b63c4f26a8`.
  Fingerprint and preserved earlier hashes: `release/FINAL/RELEASE_FINGERPRINT.md`.
- Clean extraction from a fresh temporary directory launched, rendered on Intel
  graphics, ran CPU inference at 0.227 ms, kept the story budget at 80 and
  returned to play.

## Gold Master acceptance pass, 14 December 2026

Release candidate unchanged, SHA-256
`79ea0c72242cd2d5ac8c83a25152611c0004c61fd88afa9f177783b63c4f26a8`. No
production code was edited.

- Scientific regression re-run: 24 paired scenarios, 1,000 conservation trials
  with a 5.68e-14 residual, all four invariants passed, CPU 0.380 ms and iGPU
  1.047 ms medians, MAE 5.48 to 6.63 mm. Output:
  `evidence/bengaluru/final/science-validation.json`.
- Judge demonstration driven through all eight steps: real inference at step 3,
  sandbox funding at step 6, restart, skip and escape all verified. Output:
  `evidence/bengaluru/final/judge-demo-report.json`.
- Gameplay recording `evidence/bengaluru/final/FINAL_GAMEPLAY.mp4` and Intel
  recording `evidence/bengaluru/final/INTEL_TECH_DEMO.mp4`, both 1280 x 720,
  30 fps, H.264 with 48 kHz stereo AAC from speaker loopback.
- Audio measured: 20 WAV files, none silent, none clipped; loopback RMS 0.052
  and peak 0.707 for gameplay.
- 12 presentation screenshots selected into
  `evidence/bengaluru/final/submission_screenshots/`.
- Asset provenance resolved: the source project states the model weights were
  trained in that project on synthetic labels, so they are original work. No
  separate licence text exists for public redistribution.
- Submission folder built: `submission/`, 33 files, 321 MB, with a SHA-256
  manifest.
- Report: `docs/final/GOLD_MASTER_ACCEPTANCE.md`.

## Publication preparation, 14 December 2026

No gameplay code was changed. The release archive and its hash are unchanged.

- Repository staged: `git init`, `git add .`, 432 files, 191 MB, largest file
  33.6 MB (`website/assets/video/gameplay.mp4`). No file from `runtime/`,
  `release/`, `submission/` or `evidence/` is tracked. Nothing is committed or
  pushed.
- `README.md` rewritten for the final build with measured results and the honest
  limits.
- `LICENSE` (MIT proposal), `NOTICE.md` (third-party terms and redistribution
  conditions) and `.gitattributes` added.
- `website/` built: hero, gameplay video, Intel laboratory with the measured
  inference table, science and limits, 12-screenshot gallery, download panel
  with the checksum and controls, footer credits. It loads no external resource
  and needs no build step. Checked in the local browser: all 12 images and both
  videos return 200, video durations 121.4 s and 79.0 s, no horizontal overflow.
- `docs/SUBMISSION_COMPLIANCE.md` states that `docs/GFG_2026.pdf` does not exist
  in the workspace, so guide compliance beyond the known deadline is unverified,
  and records the live-link question.
- `docs/PUBLISHING.md` gives the exact steps for the repository, the release
  upload, the site URL replacement and the final checklist.

## Still open

- A human must check mouse capture, fullscreen and the airport-monitor framing.
- Audio loudness on the venue speakers is unverified.
- No gameplay video was re-recorded in this session; the B5 video at
  `evidence/bengaluru/b5/gameplay-b5.mp4` remains the last recording.
- The official submission guide is still not in the workspace.
