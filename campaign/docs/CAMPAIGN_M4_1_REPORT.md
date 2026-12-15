# Operation Monsoon M4.1 — Distinct Districts

Release candidate: `release/CAMPAIGN/M4.1/INTEL-Engineered-BENGALURU-Campaign-RC5.zip`
Fallback: RC4 is preserved unchanged in `release/CAMPAIGN/M4/` and copied to
`release/CAMPAIGN/M4.1-checkpoint/`.

## 1. What changed

M4.1 is a world-expansion release. The protagonist, the interaction system, the
equipment lifecycle, the drain model and the scientific backend are unchanged.

| Area | M4 | M4.1 |
| --- | --- | --- |
| Mission 01 | one 44 × 124 m street | same street plus a new east service lane (7.4 × 56 m) with stalls, waste skips and two more kerb drains |
| Mission 02 | west end of the same street | separate **West Residential** district, 100 × 120 m |
| Mission 03 | a dip on the same cross street | separate **North Underpass** district, 100 × 120 m |
| District loading | one world, always visible | three loadable roots; only the active one is shown |
| Mission intro | one 15 s camera move over the spawn | three-shot 15 s sequence inside the mission's own district, skippable |
| Minimap / full map | one cached raster | one cached raster per district, rebuilt on load |
| Navigation | one grid over the market | one A* grid per district, built on load |
| Puddles | sampled over the market street | sampled over the active district |
| Road reopening | none | the underpass approach changes from closed to open on completion |

## 2. Districts

### Mission 01 — The Drowning Market (Kere Market)

The shipped market is kept. A service lane now leaves the cross street at
`y = 22` and runs north behind the east frontage to `y = 36`, then south to
`y = -20`. It carries four vendor stalls, two waste skips, two kerb drains and
a waste pile. The lane is walkable and connected to the main street, so the
district has a second turn and a second route.

Playable extent: 44 × 124 m (unchanged) plus the 7.4 × 56 m lane.

### Mission 02 — The Residential Crisis (West Residential)

A new district built in `districts.py`. It is not the market with new props.

* 100 × 120 m of traversable space (`x` −50…50, `y` −60…60).
* Four lanes: a main north-south lane, an east-west cross lane, a west
  north-south lane and a north east-west lane. Nine intersections.
* 34 individual houses. Each has a compound wall with gate posts, a closed
  gate, a garden strip with shrubs and a tree, a two or three storey body with
  windows and a door, a roof slab, a parapet and an overhead tank.
* Parked scooters and cars along the kerbs, street trees on the kerb line.
* Three inspection points at house gates, two debris piles, one low pump
  pocket with a kerbed sump and sandbags.
* Ground falls gently to the north and drops 0.62 m into the pump pocket, so
  water collects where the pump is placed.

### Mission 03 — The Silent Underpass (North Underpass)

A new district built in `districts.py`.

* 100 × 120 m of traversable space.
* A real cut: the road descends 4.4 m from grade at `|y| = 30` to the basin at
  `y = 0`, then climbs back.
* A bridge deck crosses the cut at `y = 0`: 100 m wide, 14 m deep, with
  parapets, soffit beams and six pairs of piers outside the carriageway.
* Concrete retaining walls follow the dip on both sides, capped at grade.
* A raised pedestrian walkway with a railing, kerb and steps at both ends.
* A separate diversion road at `x = 26…36` joined by two links, with cones and
  arrow boards.
* Overhead gantry signs at both approaches, delineator posts down the cut.
* A deep central accumulation zone with silt, a fallen hoarding and the
  blockage the shovel clears.
* Barricade points on both approaches and at the north end.
* Road state: closed barricades and a red lamp before completion, stacked
  boards, a green lamp and an open sign after it.

## 3. Map, navigation and spawns

Each district exposes its own `walkable(x, y)`, `ground_z(x, y)`, obstacle
list and bounds. `World.set_district(key)` switches the active root and points
every query at it, so collision, ground height, the flood sheet, the camera
and the mission markers all stay in one coordinate space.

`Game.set_district(key)` then rebuilds:

* the A* navigation grid over the new walkable mask,
* the minimap raster (cached per district after the first build),
* the minimap texture and route,
* the weather dressing (puddles are re-sampled),
* the street-life visibility (market NPCs and traffic are hidden elsewhere).

Measured load cost on this machine: market 0.00 s (already active),
West Residential 0.25 s, North Underpass 0.16 s, including navigation and the
map raster.

Mission spawns: m1 `(6.8, −30)`, m2 `(0, 50)` facing south, m3 `(0, 50)` facing
south into the cut.

## 4. Scientific integration

The scientific grid and the OpenVINO model are untouched. They still run on
the original 44 × 124 m district at 15 × 15 cells and are still labelled as
such in the NADI panel.

The gameplay water model (`gameplay_water.py`) keeps one conservative zone per
mission: market 900 m², residential 1100 m², underpass 420 m². Volume is
conserved exactly (stored + removed = initial + inflow), drainage scales with
the fractional blockage of each drain, and the pump removes water at a fixed
rate. The underpass zone starts deeper (0.48 m) and has a higher ceiling
(0.85 m) because the cut collects water.

The NADI panel states that the solver and the CNN cover the 44 × 124 m grid
only, and that the district depth is a zone approximation. No prediction is
invented for the new districts.

## 5. Cinematics

`MissionDef.cinema` holds three shots per mission (5 s each, 15 s total). Each
shot has a camera start, a camera end, a look-at point and a subtitle. The
sequence runs inside the mission's own district, the HUD is hidden, and SPACE
skips it. Existing audio and subtitles are reused.

## 6. Verification

### Regression tests

97 tests run, 0 failures, 0 errors (unchanged from M4).

### Full campaign replay through production input paths

`CAMPAIGN_REPLAY=full main.py --verify` drives the real game with messenger
input: menu, mission start, intro skip, walking with the game's own A* route,
held E, tool selection, and the results and ending screens.

Result in the development tree: m1, m2 and m3 completed, the campaign ending
shown, state persisted with `credits=650 completed=['m1', 'm2', 'm3']`, and
`QA campaign replay complete`. Each mission loaded its own district
(`M4.1 district loaded: West Residential`, then `North Underpass`, then back
to `Kere Market` at the menu). Drain strokes, waste collection and deposit,
three home inspections, two debris clears, barricades, pump placement and the
pump start all applied through the real interaction path.

The replay driver needed two fixes that are not gameplay changes: it now
targets the first uncleared drain / uninspected home by id instead of by
count, and it steps the player forward if the walker is wedged for 1.5 s.
Both are test-driver recovery only; the shipped collision was also improved
so kerb trees no longer block the market pavement.

Result on a clean extraction of the shipped RC5 archive, launched with
`Launch.cmd --verify` from `C:\Users\malle` (a different working directory)
against `...\Temp\m41_final\Engineered Bengaluru\` (a path with a space):
m1, m2 and m3 completed, the ending shown, `credits=650
completed=['m1', 'm2', 'm3']`, and `QA campaign replay complete`. The three
district loads were logged in order (West Residential, North Underpass, then
Kere Market at the menu).

### District checks

Every objective point is walkable and reachable by A* from the mission spawn:

| District | Objective | Walkable | Route from spawn |
| --- | --- | --- | --- |
| Market | drain d1 (4.6, −14) | yes | 16.7 m |
| Market | drain d4 (22.6, −6) | yes | 86.2 m |
| Market | drain d5 (22.6, 16) | yes | 64.4 m |
| Residential | inspect h1 (5.4, −22) | yes | 74.2 m |
| Residential | inspect h3 (−28.6, 30) | yes | 43.9 m |
| Residential | pump pocket (0, −30) | yes | 80.2 m |
| Underpass | inspect (0, 0) | yes | 51.8 m |
| Underpass | pump spot (5.5, 4) | yes | 50.2 m |
| Underpass | barricade (0, 34) | yes | 18.0 m |
| Underpass | diversion (31, 0) | yes | 70.2 m |

### Performance

Measured on this machine, Intel(R) RaptorLake-S Mobile Graphics Controller,
720p, Intel Performance preset, 20 s walk per district after a 4 s warmup
(`bench_m41.py`, results in `evidence/campaign_m41/bench_m*.json`):

| District | Frames | Mean FPS | Median FPS | p50 ms | p95 ms | p99 ms | Max ms | 1% low |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Kere Market (m1) | 1860 | 93.0 | 97.6 | 10.25 | 17.71 | 23.93 | 33.71 | 41.8 |
| West Residential (m2) | 2430 | 121.5 | 160.4 | 6.23 | 13.08 | 22.27 | 37.68 | 44.9 |
| North Underpass (m3) | 2836 | 141.8 | 164.1 | 6.09 | 12.47 | 18.74 | 34.22 | 53.4 |

The market is the heaviest district. Both new districts run faster than the
market and above the 60 FPS target on Intel integrated graphics.

### Evidence

* `evidence/campaign_m41/market/` — 3 screenshots
* `evidence/campaign_m41/residential/` — 5 screenshots
* `evidence/campaign_m41/underpass/` — 5 screenshots
* `evidence/campaign_m41/CAMPAIGN_M41_GAMEPLAY.mp4` — 2 minute tour of all three districts
* `evidence/campaign_m41/bench_*.json` — per-district frame timings

## 7. Release

* Archive: `release/CAMPAIGN/M4.1/INTEL-Engineered-BENGALURU-Campaign-RC5.zip`
* Entries: 3892
* Size: 187,128,330 bytes
* SHA-256: `9124016357070e77fa4c876d186f5115c12faf14066eafa33e328fd6c4a936cd`
* Sidecar: `INTEL-Engineered-BENGALURU-Campaign-RC5.zip.sha256`
* CRC: passed (`testzip()` returns none)
* Development probes and patch scripts are excluded from the archive.
* `verify_game.py` is inside the archive so `Launch.cmd --verify` can drive the
  acceptance replay on a clean extraction.

Fallback: RC4 stays at `release/CAMPAIGN/M4/` and is copied to
`release/CAMPAIGN/M4.1-checkpoint/` with a source tarball
(`campaign-source-before-M4.1.tar.gz`). Nothing was published.

## 8. What is not done

* The world is three separate districts, not one connected 400 × 400 m city.
  Each district is 100 × 120 m (the market is 44 × 124 m plus its new lane).
* The residential district has no interior house geometry: doors are closed
  and the player cannot enter.
* The underpass has no moving traffic. The stopped queue is static.
* The scientific solver still covers the original 44 × 124 m grid only. The
  new districts use the labelled gameplay zone model.
* The minimap is still a flat raster of the district mesh; it is not a
  hand-drawn map.
* No new audio was recorded. The cinematics reuse the existing radio lines.
