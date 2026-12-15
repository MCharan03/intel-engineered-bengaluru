# B9 — Gameplay quality corrections (v1.0.1 release candidate)

Date: 14 December 2026. Target: `release/B9/INTEL-Engineered-BENGALURU-v1.0.1-RC.zip`.
The Gold Master in `release/FINAL` is unchanged:
`79ea0c72242cd2d5ac8c83a25152611c0004c61fd88afa9f177783b63c4f26a8`.

## Root causes found

1. **Empty or see-through dialogue plate.**
   The subtitle was a card plus a text node parented to `ui.root`. That root is
   rebuilt by `Interface.reset()` on every screen change, so the plate and the
   words could be detached separately. The card also had no depth test, and the
   shared depth buffer let characters and buildings cut through it. The plate
   was 1.88 aspect units wide no matter how short the line was, so an exposed
   plate read as a big empty box behind the characters. Pixel measurement of the
   analysis panel showed an effective opacity of about 0.55 although its colour
   alpha was 0.91 — the same blend defect that made the protagonist look teal
   behind a panel.

2. **Minimap over modals.** The minimap was shown in `play()` and never hidden
   when `mode` changed to `choice`, `tech`, `map`, `pause`, `repair` or
   `ending`. Its bin order (`fixed` 3–7) is above every panel (bin 1), so it
   covered the funding/defer line and the return control.

3. **Washed-out district map.** The map raster was tagged as linear RGBA but
   the framebuffer is sRGB, so the values were encoded twice. The heading-up
   minimap copy had the same problem.

4. **Indistinct minimap markers.** The player marker was a `^` glyph in mint on
   a pale map at 0.031 scale, with no plate. The north label stayed at the top of
   a heading-up map, so it pointed the wrong way.

5. **Engineering Vision had no framing or readout.** The scan only raised a
   world-space probe; the camera stayed where it was, and the numbers sat in a
   small billboard that could be off screen.

## Corrections

- `interface.py`: one `hud_policy(mode, vision, subtitle_visible)` decides map,
  prompt and subtitle visibility for all screen states. Panels and labels now
  clear depth test and depth write; `INK` and the modal plates are opaque.
- `main.py`: `visibility()` applies the policy every frame and is the only place
  that shows or hides the minimap. The interaction prompt gives way to a live
  subtitle. Engineering Vision frames the site, clears the previous subtitle and
  shows a readable panel: works name, cost, available credits, solver before and
  after, OpenVINO estimate, storm total, fund/defer controls and the scientific
  limitation. The full-screen map gets a dark backdrop and a mint heading arrow.
- `cinema.py`: a single `SubtitleBox` on `aspect2d`, above every HUD rebuild.
  Gold speaker, wrapped white line, plate sized to the text, bottom-centre,
  4–9.5 s duration from line length, plate and text shown and cleared together.
  An empty line never draws a plate.
- `minimap.py`: sRGB raster, darker palette, filled heading arrow with a dark
  plate, north label that follows the rim in heading-up mode, shadowed objective
  markers, and `setVisible()` for the policy.
- `gameplay.py`: `locomotion_state()` extracted and tested (idle / walk / run).

## Evidence

`evidence/bengaluru/b9/*.png` (1600 × 900, visible window, scripted driver
`tools/capture_b9.py`, no pointer warping, no save write):

| File | State |
| --- | --- |
| `00-main-menu.png` | Main menu |
| `01-normal-exploration.png` | Exploration: objective, credits, minimap, subtitle |
| `02-walking.png` | Walking |
| `03-running.png` | Running |
| `04-turning.png` | Turning |
| `05-npc-dialogue.png` | Meera conversation with speaker and text |
| `06-engineering-vision.png` | Engineering Vision: no minimap, readout, site ring |
| `07-engineering-analysis.png` | Analysis: funding and deferral controls visible |
| `08-construction.png` | Construction sequence |
| `09-monsoon.png` | Monsoon exploration with rain and minimap |
| `10-full-map.png` | Full-screen district map |
| `11-technology-centre.png` | NADI Intelligence Centre |
| `12-two-futures.png` | Two Futures comparison |

## Tests

`runtime\python.exe -m unittest discover -s . -p "test_*.py"` → 53 tests pass
(44 existing + 9 new in `test_b9_interface.py`): HUD policy for every mode,
subtitle payload and empty-line guard, map restoration, locomotion states.
`test_b5_story_audio.py` was updated to the new subtitle contract.

## Still open

- No 60–90 s gameplay recording was produced in this pass.
- Movement feel, camera trailing, vehicle wheel detail, lighting contrast, shop
  props and pedestrian polish were not changed; they need owner review first.
- The Technology Centre panels still read as translucent; they use their own
  drawing code in `technology.py`.
- Not benchmarked in this pass. The previous Gold Master numbers stand until a
  new 1600 × 900 run is measured.

## Manual acceptance checklist

1. Talk to Meera, Joseph and Leela: a speaker name and full sentence appear,
   bottom-centre, and no empty plate appears.
2. Open Engineering Vision at each site: no minimap, readout visible, both
   fund/defer controls readable, ring on the asset.
3. Open the district map, Technology Centre, pause, and ending: no minimap, no
   stray prompt.
4. Walk, run, stop and turn; check the feet stay on the ground.
5. Compare the two futures and press `B` again.
6. Confirm the protagonist is not teal when a panel is open.
