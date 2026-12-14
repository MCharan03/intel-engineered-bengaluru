# Runtime architecture

The Windows launcher starts a local Python 3.11 process containing Panda3D and OpenVINO. The scene graph and interface run on the main thread. main.py coordinates the narrative and schedules scenario and candidate comparisons on one background worker. The game polls completed futures. Decisions and viewpoint changes use local state.

| Owner | Responsibility |
| --- | --- |
| world.py | District art, lighting, infrastructure variants and traversal bounds |
| gameplay.py | Visible actors, movement, camera and street activity |
| science.py | Flood calculation, scenario pairing and inference |
| water.py | Wet edge clipping and terrain-relative flood surface |
| story.py | Mission state, cost rules and versioned atomic local saves |
| interface.py | Screen-space dialogue and technical interface |
| verify_game.py | Instrumented visible-window replay and evidence |

The replay uses the packaged interpreter and game entry point with --verify. Acceptance replay saves are isolated from player progression.
