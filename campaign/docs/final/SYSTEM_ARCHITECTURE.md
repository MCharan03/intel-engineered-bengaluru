# System architecture

## Entry points

| File | Role |
| --- | --- |
| `main.py` | Panda3D application, mode machine, task tick, quality presets, key bindings |
| `benchmark.py` | Visible-window frame-time measurement |
| `verify_game.py` | Scripted visible replay of the whole story (16 named events) |
| `tools/capture_final.py` | B7 evidence capture at 1600 x 900 |
| `tools/lab_smoke.py` | Intelligence Centre smoke check and device comparison |

## World and content

- `world.py` builds the district mesh, surfaces, foliage, sky and lighting.
- `terrain_field.py` defines the 44 m x 124 m district, the 15 x 15 cell mapping
  and `terrain_z`. `cell_at` and `centre` are shared by the game, the laboratory
  and the minimap, so one grid index means one place in the world.
- `gameplay.py` holds the protagonist, contacts, pedestrians, traffic, wheels,
  camera, work props and street audio.
- `audio.py` is a capped mixer with categories, distance attenuation and a
  listener position.
- `cinema.py` drives the opening, site work sequences, subtitles and the ending.
- `interface.py` is a small typographic interface in aspect-correct coordinates.

## Mode machine

`main.Game.mode` selects the screen: `intro`, `menu`, `play`, `choice`, `repair`,
`ending`, `map`, `pause`, `settings` and `tech`. Every mode builds its own labels
through `Interface.reset()` and `Interface.label()`, and inactive modes do no
per-frame HUD work.

## Navigation and minimap

`navigation.py` samples `world.walkable` into a grid and runs A* only when the
goal changes or the player leaves the cached route. `minimap.py` rasterises the
real district mesh once into a texture, then draws a heading-up circular minimap
and a rectangular full map with the same world projection.

## Science

```
science.build_grid(actions) -> 15 x 15 tile dicts
science.simulate(grid, rain) -> scientific.flood_engine.run_flood_simulation
science.encode(grid, rain)   -> (1, 12, 15, 15) float32
science.forecast(...)        -> OpenVINO inference, depth in metres
science.compare(actions, rain, device) -> baseline, improved, forecast
```

The solver pair runs on a single background worker so the render loop keeps its
frame budget. The laboratory owns a second worker and never shares state with
the story.

## Persistence

`story.Story` is the only saved state: chapter, stage, three funding decisions
and the player position, written atomically to `district.json`. Settings live in
`settings.json`. The sandbox in `technology.py` keeps its own budget in memory
and never writes either file.

## Intel rendering path

`main.Game.__init__` reads `win.getGsg().getDriverRenderer()` and raises a
diagnostic if the string does not contain `Intel`. The launcher sets the Windows
power-saving GPU preference for the bundled interpreter, so the discrete GPU is
not selected.
