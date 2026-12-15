# Bengaluru B1/B2 Progress and Acceptance

Updated 13 December 2026 (Asia/Calcutta).

## Checkpoint and retained baseline

- `Renaissance-Windows.zip` is preserved. `archive/B1-B2-checkpoint.zip` is a byte-identical checkpoint copy; SHA-256 for each: `ABC7C48B47AB1E3D46D1783F57B4C5354E3B24E6816B9F6E2719E5800BDBDB8E`.
- The pre-Renaissance baseline is preserved as `Engineered-Bengaluru-Windows.zip` and `archive/Original.zip`.
- The B1/B2 release is staged separately under `release/B1-B2/` and will not overwrite the retained build.

## Implemented in the current source tree

- Added seven converted Poly Haven props to existing market, construction and lake areas; their geometry is decorative and leaves the solver/scientific inputs untouched.
- Replaced moving traffic with textured CC0 GLB meshes for bus, auto and sedan, and added a parked scooter. Blender bake/decimation/LOD/export reports and licenses are retained in the asset folders.
- Retained the processed CC0 PBR maps, varied procedural facades, bilingual street details, animated Kate protagonist and existing missions.
- Compiled the changed world source and captured post-change live-window scene frames in `evidence/renaissance/b1b2-preview/`.
- Assembled a B1/B2 evidence folder with menu, market, protagonist, traffic, crossing, lake before/after, NADI and matched Renaissance comparison frames plus the continuous showcase recording.

## Visual acceptance gates

| Gate | Status | Evidence / remaining work |
|---|---|---|
| A. No primitive foreground bus or auto | **Pass for mesh substitution** | `bus-close-up.jpg` and `auto-close-up.jpg` show actual textured, wheel-bearing GLB meshes. They remain low-poly/stylized and dark under this material setup; visual art review remains open. |
| B. No block-shaped NPCs in primary scenes | **Fail** | NPC art remains stylized and does not meet the brief. Integrate a consistent licensed character set. |
| C. Distinguishable building facades | **Partial** | Width, height, color and shop details vary, but repeated architectural grammar remains visible. |
| D. Detailed market props/storefronts | **Partial** | CC0 crates and existing stalls/shopfronts are present; market inventory remains mostly procedural primitives. |
| E. No empty boundary from normal cameras | **Partial / unverified** | The ordinary street route is bounded by the current sky dome and district foliage; a true aerial overview and systematic edge-camera gate were not captured. |
| F. Consistent human/vehicle/environment scale | **Partial** | Protagonist and built props are scaled for the street; vehicle and NPC art remains inconsistent. |
| G. Bengaluru-inspired streetscape | **Partial** | Bilingual signs and market styling provide inspiration; the fictional district is not a geographically accurate digital twin. |
| H. Existing missions remain accessible | **Pass** | Post-integration replay records all three mission interactions and save/reload in `evidence/renaissance/replay/events.json`. |

## Open issues before production acceptance

The resident NPCs remain procedural and block-like; their acceptance gate fails. Completing that gate needs three compatible humanoid downloads from [Mixamo](https://www.mixamo.com/) after Adobe ID sign-in. Download FBX Binary with Skin at 30 FPS to `assets/people/npc_source/`; Adobe states its characters and animations are royalty-free for video-game use ([FAQ](https://helpx.adobe.com/creative-cloud/faq/mixamo-faq.html)). Market inventory is still partly primitive. An aerial and NPC close-up are captured; the aerial is a top-down review view rather than a normal play camera. Do not mark the visual milestone complete based on asset presence alone.

The fresh 720p/900p/1080p benchmarks all completed the measured route on Intel. Mean FPS was 164.6 / 148.6 / 98.5; 1% lows were 109.1 / 70.1 / 51.3. Peak memory rose to 988 MiB at 1080p, and one sample per resolution is not enough to characterize repeat-run variance. The live story/science regressions passed after vehicle integration. See [B1/B2 test report](BENGALURU_TEST_REPORT.md) and its linked raw evidence.

## B3 rendering checkpoint (13 Dec 2026)

B3 adds explicit sRGB color handling, reusable Panda material presets, blended dawn/monsoon/restored lighting, wet asphalt response, depth-tinted flood rendering, camera-relative rain, and stronger visible engineering work. The game and scientific simulation remain Panda3D/OpenVINO and the compact district is unchanged.

Blender 5.3.1 headless verified and reprocessed all five vehicle assets. The available Medium graphics preset sustains 106.4–108.0 FPS average across three 60-second 900p Intel runs; the 1% lows remain 49.1–51.6 FPS with occasional >180 ms frames. Overall visual acceptance is mixed: the water, lake separation, surfaces, and funded works passed the visual check; dark vehicle shading and intermittent frame spikes remain caveats. See [B3 rendering report](B3_RENDERING_REPORT.md), [performance report](B3_PERFORMANCE_REPORT.md), [visual gates](B3_VISUAL_ACCEPTANCE.md), and [test report](B3_TEST_REPORT.md).

B3 candidate packaging and clean-extraction launch verification passed. The separate candidate is `release/B3/Bengaluru-B3-Windows-Release-Candidate.zip`; SHA-256 and smoke results are in `B3_TEST_REPORT.md`. Character integration was deferred because no project FBX files were present; B4 addressed it with licensed public Blender projects.

## B4 immersion checkpoint (14 Dec 2026)

B4 integrates CC0 Stef and Quaternius human rigs through the Blender 5.3.1 headless pipeline, adds a skinned safety-orange protagonist, mission-contact animation states, weather sheltering, camera obstruction checks and visible work props. Two full visible Intel replays covered separate affordable intervention scopes. Science validation remained unchanged. See the B4 reports and evidence under `docs/B4_*.md` and `evidence/bengaluru/b4/`.

The B4 pre-change checkpoint is `archive/B4-prechange-B3.zip`; its SHA-256 matches the preserved B3 release candidate at `F8F86D90D341E5D522E1B02ECC1447894B6D8DD053A2604FEF4AEF3D3BCA6D3A`. B1/B2 remains unchanged at `865FA0E5AF772632CFCD2A28B0AB63D37414C3D04631C1C4A995E5CF8B63449C`. The separate B4 candidate passed ZIP CRC validation and a clean-extraction, 16-event Intel launch. B4 frame pacing and release verification are detailed in the final B4 reports.

