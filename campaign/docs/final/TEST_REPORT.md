# Test report

## Automated suite

Command: `.venv`-free bundled runtime,

```
runtime\python.exe -m unittest discover -s . -p "test_*.py"
```

Result: **44 tests passed** (B7 FINAL working tree).

| File | Coverage |
| --- | --- |
| `test_story.py` | Save, budget, decision rules |
| `test_rendering.py` | Rendering contracts |
| `test_navigation.py` | A* routes and caching |
| `test_vehicles.py` | Forward axis, wheel count, wheel spin, lane gaps, braking |
| `test_b4_gameplay.py` | Gameplay helpers |
| `test_b5_story_audio.py` | Subtitle timing, audio mixer categories |
| `test_b6_lab.py` | Colour scale, texture order, lake colour, exposure, wrapping, device list |

## Visible replay

`tools/capture_final.py` drove the real window through all 16 named events and
captured 27 screenshots into `evidence/bengaluru/final/` at 1600 x 900:

launch, keyboard movement, all three contacts and scans, paired estimates for
all three sites, three recorded choices, storm beat, original future, restored
future, Technology Centre, and a save/budget reload check.

## Laboratory checks

| Check | Result |
| --- | --- |
| CPU inference through the laboratory | 0.156 ms median, MAE 5.81 mm |
| iGPU `GPU.0` inference through the laboratory | 4.10 ms median, MAE 5.77 mm |
| Sandbox isolation | story budget still 80 after 35 sandbox credits spent |
| Device switch | `4` cycles CPU and GPU.0 and re-runs the analysis |
| Model panel | opens and closes with `6` |
| Judge demonstration | starts from the laboratory with `J` |

## What is not covered by tests

- Hands-on mouse and keyboard feel in the windowed client.
- Audio loudness on the venue speakers.
- The three missions played by a human rather than the replay driver.
- Any real-world flood validation. None exists.
