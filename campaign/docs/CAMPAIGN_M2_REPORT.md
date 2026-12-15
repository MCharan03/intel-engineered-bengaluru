# Operation Monsoon M2 — Completion, Acceptance and Release Report

Date: 14 December 2026. Deadline: 15 December 2026, 12:00 PM IST.
Workspace: `D:\intel engineeried bengaluru\campaign`
Release: see Section 13. This build is not published. No repository was changed.

## 1. Recovery

- Mission 01 and Mission 02 finished in the visible replay.
- Mission 03 finished in the replay after the fixes below. Results screen and campaign ending screen were seen.
- Leftover game processes were stopped before new runs. No run was relaunched blindly.

## 2. Missions — playable state

| Mission | District | Full loop seen in visible replay | Reward |
|---|---|---|---|
| 01 The Drowning Market | Kere Market | tool rack → 5 drains → 6 waste deposited → water 34 cm → 2 cm → results | +150 CR, unlocks shovel |
| 02 Homes Under Water | West Residential | 3 scanner inspections → 2 debris → pump collect/place/start → results | +200 CR, unlocks barricades |
| 03 The Silent Underpass | North Underpass | scan → barricades collect/place 3/3 → debris 1/1 → pump collect/place/start → depth ≤15 cm → road reopened, traffic resumed → results → campaign ending | +300 CR |

Total credits in the full replay: **650 CR**. Completion depends on objective counters plus sustained depth at or below target for 2 seconds. Time alone never completes a mission.

Final replay log (`campaign/evidence/campaign/events.json`): all three missions completed, campaign ending shown, state persisted, credits=650.

## 3. Gameplay defects fixed in this pass (production, not driver-only)

1. Waste bin consumed after first deposit — deposit is now repeatable while carrying waste.
2. Water-removed stat showed pump-only outflow — now records all zone outflow (drains + pump).
3. Mission 03 debris at (0.0, 22.5) sat 0.5 m from the inspect point, so the wrong target always won — moved to (1.8, 23.2).
4. Placed barricades blocked the player who placed them (0.9 m block radius) — reduced to 0.6 m.
5. Scanner grant missing after tool collection — fixed earlier; scanner is granted with rake/collector.
6. Mission 01 drains not staged — fixed earlier.
7. `Mesh.pipe/loft` calls that do not exist on `gameplay.Mesh` — replaced with `box()` props.
8. Mission start called `begin_play()` too early, skipping the intro state — fixed earlier.
9. **Campaign ending crash**: mode `ending` entered the story `cinema.ending_camera`, which needs `apply_world()` and crashed the game. The campaign ending is now a static sheet; the story camera path is not called.
10. **No campaign ending existed**: after Mission 03 the game returned to the menu. A proper ending screen now shows before/after totals, campaign totals (districts 3/3, drains 5, waste 6, debris 3, pumps 2, water discharged, 650 CR), and options: replay Mission 03, free explore, campaign menu, NADI centre (TAB). Lifetime totals save in `campaign.json` and cannot double-count on replay.

Driver-only fixes (test harness `verify_game.py`, not gameplay): A* route following, offset aims, stale-hold rejection, counter-gated steps, ending capture. These do not change what a player with keyboard and mouse experiences.

Interaction audit (code + visible replay): prompts appear only within 2.6 m of a valid target; ring highlights target; prompt names the required tool/key; hold progress shows as %; releasing E cancels and the target can be retried; completed one-shot targets are consumed and give no duplicate reward; rewards grant once (`rewards_claimed`). Hold duration uses capped game dt, so progress rate in game-time is frame-rate independent; at very low FPS wall-clock holds take longer, which the driver compensates for but a player simply keeps holding E.

Known remaining interaction limits: target choice is nearest-target only (no cycle key). The three Mission 03 barricade points are far enough apart (≥4.4 m) that overlap is unlikely in normal play.

## 4. World dimensions — honest report

**World expansion is incomplete.** All three missions reuse one shipped street. There is no 400 × 400 m world in this build, and none is claimed.

Full playable street (`World.walkable`): main strip x −8.85…8.85 (≈17.7 m wide), y −41…80 (121 m long), plus a south-west strip, a 42 m cross street at y=22 (|y−22|<3.9), and an east strip x 6…9.7, y 40…75. Total walkable area is roughly 2,500 m² of street, not 160,000 m².

Mission zones (separately staged props/water/objectives inside that street):

| District | Zone centre | Radius | Play span |
|---|---|---|---|
| Market (M01) | (0, −2) | 24 m | y −30…14 |
| Residential (M02) | (−4, 48) | 17 m | west lane y 39…56 |
| Underpass (M03) | (0, 22) | 11 m | cross street y=22 |

The 44 × 124 m scientific grid was not stretched. Districts differ by props, water level, objectives and spawn, but they share the same street geometry and buildings. A campaign map (M key) with GPS route, player arrow, target marker and mission markers (1/2/3) exists and was used in the replay screenshots. Travel between missions is a menu/ENTER transition, not a walk or loading scene.

## 5. Cinematics

- Opening: 35 s animated storm (morning → darkening/thunder → heavy rain/lightning → blocked drains/flood → NADI notification). Skippable with SPACE/ENTER. Reduced-flash setting exists. Screenshot: `01-opening-storm.png`.
- Per-mission intro: 15 s cutscene with mission title/district and NADI lines explaining what happened, who is affected, the task and required equipment. Skippable; skipping starts play correctly (verified every mission in the replay).
- Subtitles use speaker + line boxes. Audio: thunder, rain, scanner, UI tick, mission complete, traffic ambience, pump/cleaning cues via existing mixer. Not measured per-cue in this pass.

## 6. Clarity

HUD shows mission title, current objective with counters, water cm, credits/time/weather top-right, minimap with player arrow + GPS route + target, equipment bar bottom-centre with locked tools marked, contextual prompt with % progress, and the next objective immediately after each step (objective text is counter-driven). The MAP (M) shows the same route full-screen. A short tutorial is the menu hint line plus objective prompts (no separate tutorial level). No vague "Explore the District" objective remains on any completion path: after the last pump step the objective reads "wait for safe access depth", then results, then the ending screen.

## 7. Restoration satisfaction (seen in replay screenshots/video)

Debris piles vanish when cleared. Waste piles vanish on collection; bin deposit updates counters. Pump model appears at the marked spot, fan spins when started. Water sheet height follows zone depth and falls as drains/pump work (Market 34 cm → 2 cm; M03 results: 383 m³ removed). Mission 03 completion reopens the road (`road_closed=False`) and traffic resumes. Results reflect actual counters. The vision card (V) labels gameplay depth as a zone approximation and shows solver depth separately: "Synthetic estimate. Not a field reading."

## 8. Campaign ending

After Mission 03 results → ENTER shows **"A city reborn"**: districts restored 3/3, drains 5, waste 6, debris 3, pumps 2, simulated water discharged 1511 m³ (gameplay model, full-replay save), 650 CR, before/after lines, and "Missions 04 and 05 are future expansion content, not in this build." Keys: ENTER replay Mission 03, 1 free explore (all tools, road open), 2 campaign menu, 3 NADI centre. Mission times save as best times (M01 90.7 s, M02 48.2 s, M03 98.1 s in the driver run; these are driver times, not human times).

Missions 04/05 are **not playable** and do not appear as playable in the menu. They exist only as data with "Not implemented in this build."

## 9. Intel technology preserved

- Adapter check in `main.py`: game refuses to start unless the renderer name contains Intel. Benchmarks ran on **Intel(R) RaptorLake-S Mobile Graphics Controller**.
- Scientific solver + OpenVINO weights unchanged (`scientific/models/expanded_fp32.xml/.bin` in the package). NADI centre via TAB remains accessible in play, ending screen, and pause flow.
- Gameplay water is a separate labelled approximation. No claim is made that the CNN validates the new mission zones or pumps, and no real-Bengaluru prediction claim is made anywhere in the build.

## 10. Regression tests

Command (campaign dir): `../runtime/python.exe -m unittest discover` equivalent — **74 tests run, 0 failures, 0 errors, 0 skipped** (includes 11 campaign tests: hold interaction, M01/M02/M03 flows, reward-once, save round-trip, water conservation/bounds/pump taper). Legacy suites (B4/B5/B6-lab/B9 interface/B9.1 gameplay/navigation/rendering/story/vehicles) are included in that 74 and pass; none were discarded. No test was superseded.

Not done as separate automated cases: restart-mission-after-partial, save-mid-mission-and-resume, and skip-every-cinematic were exercised indirectly (restart key R, pause-save, SPACE skips in every replay run) but not as dedicated unit tests. Human playtest is still required (Section 16).

## 11. Intel performance (measured, no recording running)

Tool: `campaign/benchmark.py` — visible window, walking traversal from (2,−32) north, average behaviour of the shipped street. It does not measure pump/traffic/NADI-centre scenes separately; those district-specific numbers were **not** measured and are not claimed.

| Preset | Size | Mean FPS | Median FPS | 1% low | P95 frame | Max frame | Peak RSS |
|---|---|---|---|---|---|---|---|
| Performance | 1280×720 | 41.4 | 67.9 | 7.5 | 73.1 ms | 434 ms | 582 MiB |
| Balanced | 1600×900 | 38.7 | 52.5 | 7.2 | 72.6 ms | 223 ms | 615 MiB |

Adapter both runs: Intel(R) RaptorLake-S Mobile Graphics Controller. Verdict: typical frame rate clears 60 FPS at 720p (median 67.9), but mean and 1% low are dragged down by long frames (loads/hitches). **A stable 60 FPS at 720p is not claimed.** The earlier B9.1 900p figure (mean 49.9 / median 58.3) was a different build and traversal; it is not reused here. No optimisation was done in this pass because the brief required measuring first and not removing gameplay for numbers.

## 12. Evidence

`evidence/bengaluru/campaign/` (copied from `campaign/evidence/campaign/`):

- Opening storm, heavy rain, tool rack, 5 drains, 6 waste, bin, water receding.
- M02: scans, debris, pump collect/place/start.
- M03: scan, barricade collect, barricades 1–3, blockage, pump place/start.
- Results screens M01/M02/M03, campaign ending, menu-after, events log (`events.json`), benchmarks (`benchmark/bench-720p.json`, `bench-900p.json`).
- Video: `CAMPAIGN_DEMO.mp4` — 150 s, 30 FPS, 1024×576, stereo AAC, audio RMS 0.025 / peak 0.145. **Defect: the Freebuff IDE sidebar is visible inside the recording** (window was not exclusive-capture clean), and 1024×576 is below the 1280×720 target. Frames were inspected (`video-preview/t15/t70/t140.png`): real restoration gameplay, no menus-first, but the sidebar defect means this video needs a clean re-record before submission use. It is kept as working evidence, not as the final presentation cut.

## 13. Package

- Path: `release/CAMPAIGN/INTEL-Engineered-BENGALURU-Campaign-RC.zip`
- Entries: 3902. Size: 281,309,449 bytes. CRC: passed.
- SHA-256: `ba85d54090977b6d51b569b5a69b5f0b5d7291872eaa7d52fb07eb43207d202d`
- Sidecar: `release/CAMPAIGN/INTEL-Engineered-BENGALURU-Campaign-RC.zip.sha256`
- Clean extraction to a temp folder launched via `Launch.cmd` path (`runtime\python.exe main.py --verify`): opened, skipped intro, collected tools, cleared 2 drains and reached waste in Mission 01 within the 90 s check window. The extracted copy did not run to completion in that short check; the dev copy completed all three missions plus the ending in the full replay.
- Gold Master untouched: `release/FINAL/INTEL-Engineered-BENGALURU-Windows.zip` still hashes to `79ea0c72242cd2d5ac8c83a25152611c0004c61fd88afa9f177783b63c4f26a8`. B9/B9.1 zips untouched. Nothing published; no GitHub change made.

## 14. Manual launch (for your playtest)

Development copy:

```
cd /d "D:\intel engineeried bengaluru\campaign" && Launch.cmd
```

Packaged copy (after extracting the zip anywhere):

```
<extract>\Engineered Bengaluru\Launch.cmd
```

## 15. Remaining defects / honest gaps

1. World is one ~18 × 121 m street reused by three missions. No 400 × 400 m world. District separation is props/water/objectives only.
2. Video is not presentation-clean (IDE sidebar visible, 1024×576). Re-record with an exclusive-desktop capture at ≥1280×720.
3. Performance hitches: max frame 434 ms at 720p in the traversal benchmark. Stable-60 claim not made.
4. No dedicated tutorial level; guidance is HUD prompts + menu hints.
5. Nearest-target interaction only; no target cycling key.
6. District-specific FPS (pump scene, traffic scene, NADI centre) not separately measured.
7. Missions 04/05 not implemented (by design in this pass).

## 16. Acceptance split

- **Automated/driver verification (done):** 74 unit tests pass; full visible-window three-mission replay completes with ending screen; clean-extract launch smoke passed; benchmarks measured on Intel iGPU.
- **Human acceptance (not done):** a person playing with mouse/keyboard end-to-end, judging feel, difficulty and clarity. Please play via Section 14 before approving.

Stop here for your approval. Nothing is published.
