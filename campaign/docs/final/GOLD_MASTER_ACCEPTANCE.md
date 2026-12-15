# Gold Master acceptance report

Date: 14 December 2026. Release candidate unchanged:
`release/FINAL/INTEL-Engineered-BENGALURU-Windows.zip`,
SHA-256 `79ea0c72242cd2d5ac8c83a25152611c0004c61fd88afa9f177783b63c4f26a8`.
No production code was modified in this pass.

## 1. Scientific regression — PASS

`runtime\python.exe -B verify_science.py --out evidence/bengaluru/final/science-validation.json`

| Check | Result |
| --- | --- |
| Source artifact hashes | matched the recorded SHA-256 values |
| Paired scenarios | 24 |
| Closed-grid conservation trials | 1,000, largest residual 5.68e-14 m·cells |
| Analytical flat basin | passed |
| Dry boundary | passed |
| Lake outlets as sinks | passed |
| Solver timing | median 17.03 ms, P95 33.15 ms per paired scenario |
| Surrogate land MAE range | 5.48 to 6.63 mm across all scenarios |
| CPU inference | 60 samples, median 0.380 ms, P95 0.743 ms, MAE 5.814 mm |
| iGPU `GPU.0` inference | 60 samples, median 1.047 ms, P95 1.732 ms, MAE 5.773 mm |
| CPU to iGPU output difference | 3.17 mm maximum |

Local single-work effects at 180 mm, solver only: inlet 27.11 to 26.66 cm,
crossing 24.04 to 22.07 cm, lake edge 14.52 to 13.28 cm. Units are metres in the
solver and centimetres in the interface. Budget enforcement is covered by
`test_story.py` (80 credits, two works maximum) and re-checked below.

## 2. Judge demonstration — PASS with one caveat

`runtime\python.exe tools/demo_check.py` → `evidence/bengaluru/final/judge-demo-report.json`

| Item | Result |
| --- | --- |
| Renderer reported | Intel(R) RaptorLake-S Mobile Graphics Controller |
| Devices offered | `CPU`, `GPU.0`; start device `CPU` |
| Steps completed | 8 of 8 |
| Real inference at step 3 | warm 0.411 ms, MAE 5.814 mm |
| Sandbox funding at step 6 | `drain`, 35 credits, story budget still 80 |
| Measured outcome | peak 27.11 to 26.66 cm |
| Return to laboratory | yes |
| Restart | yes, returns to step 1 |
| Skip | yes, returns to the laboratory |
| Escape | yes, returns to field mode |

Caveat: this is an automated drive of the real window. No human watched it end
to end.

## 3. Manual acceptance checklist — NOT RUN BY A HUMAN

Automated runs covered: launch, movement, all three missions, minimap, full map,
save and reload, laboratory, sandbox isolation, clean exit. Still to be checked
by a person on the venue machine:

- [ ] Launch `Launch.cmd` and confirm the window is Intel-rendered.
- [ ] Mouse capture: cursor hides in play, returns in menus.
- [ ] WASD, Shift, Space and mouse orbit feel correct.
- [ ] Full-body framing at default zoom.
- [ ] Bottom-left minimap fully visible, north-up arrow correct at 1280x720.
- [ ] GPS route follows the pavement and updates on mission change.
- [ ] `M` opens and closes the district map; arrows pan; wheel zooms.
- [ ] Bus, auto, sedan and scooter drive forward, wheels turn, traffic keeps
      left-hand lanes.
- [ ] `E` conversation, `V` scan, `1`/`2` funding, Esc pause, F5 save.
- [ ] Audio level on the venue speakers; subtitles match the voice.
- [ ] Alt+Tab away and back; clean exit with no terminal window.

## 4. Audio verification — PARTIAL (measured, not heard)

`runtime\python.exe tools/audio_report.py` → `evidence/bengaluru/final/audio-report.json`

- 20 bundled WAV files, all audible (peak 0.130 to 0.975), none clipped, none
  silent. Voices peak 0.92 to 0.98, environmental beds 0.19 to 0.42.
- Recorded game output through WASAPI loopback: gameplay RMS 0.052, peak 0.707;
  technology demonstration RMS 0.035, peak 0.611. No clipping in the recordings.
- The loopback recorder reported one "data discontinuity" warning during the
  gameplay capture, so the recorded track may have one short gap. Human listening
  is still required.

## 5. Video evidence

| File | Duration | Resolution | Frame rate | Audio |
| --- | --- | --- | --- | --- |
| `evidence/bengaluru/final/FINAL_GAMEPLAY.mp4` | 2:01.40 | 1280 x 720 | 30 fps, H.264 High | AAC 48 kHz stereo, 187 kb/s |
| `evidence/bengaluru/final/INTEL_TECH_DEMO.mp4` | 1:19.03 | 1280 x 720 | 30 fps, H.264 High | AAC 48 kHz stereo, 186 kb/s |

Both are client-area captures: no desktop, no terminal, no title bar and no
window border. The recorder held real time at 30.01 captured frames per second,
so playback speed matches the game. 1600 x 900 was tried first, but the
recorder fell to 19.6 frames per second, so the final takes use 1280 x 720.
Frames at the start, middle and end of both files were inspected.

## 6. Screenshots

12 selected images in `evidence/bengaluru/final/submission_screenshots/`, copied
from the 1600 x 900 evidence set: main menu, street, minimap with protagonist,
monsoon, Engineering Vision, infrastructure work, restored city, NADI
laboratory, telemetry with heat map, intervention sandbox, district map and Two
Futures.

## 7. Asset provenance — resolved except public redistribution

`docs/DATA_PROVENANCE.md` in the source project states that `models/*` were
"trained here on synthetic labels". The weights are therefore original work of
this project, not third-party weights. No separate licence text exists for them
in either project.

- Redistribution inside this hackathon submission: no known conflict.
- Public or commercial redistribution: the owner must add their own licence for
  code and weights, and must honour ODbL share-alike for any derived OpenStreetMap
  database. Those OSM and reanalysis layers are not part of this game build.
- CC0 (Poly Haven, Mint, character sources), MIT (TalkingHead) and public-domain
  music are documented in `ASSET_LICENSES.md`.

## 8. Release

Unchanged and re-verified by checksum. Clean extraction was re-run in this pass:
extract, launch on Intel graphics, laboratory analysis on the CPU, sandbox spend
without a story change, return to field. `release/FINAL/RELEASE_FINGERPRINT.md`
holds the details.

## 9. Submission folder

`submission/` contains the release archive and sidecar, both videos, 12
screenshots, all final documentation, the science and audio reports, a
`MANIFEST.sha256.json` and `START_HERE.md`. 33 files, 321 MB.

## 10. Remaining limitations

- No validation against observed Bengaluru flooding exists.
- The district is Bengaluru-inspired, not a digital twin.
- Human play, audio listening and venue-display checks are still open.
- The official hackathon submission guide was not in the workspace, so
  guide-specific compliance is unverified.
