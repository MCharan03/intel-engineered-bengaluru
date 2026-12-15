# INTEL Engineered BENGALURU — Operation Monsoon (Campaign RC)

Three playable missions. You restore flooded districts by hand: you clear drains, collect waste, place barricades, and run pumps. Water depth falls only when you do the work.

## Start

Double-click `Launch.cmd`, or from a command prompt in this folder:

```
Launch.cmd
```

The game uses Intel integrated graphics. If Windows picks another adapter, open Windows Graphics Settings and set `runtime\python.exe` to Power saving (Intel). `Launch.cmd` already requests Intel for this Python.

## Missions

1. **Mission 01 — The Drowning Market** (Kere Market). Collect the rake and waste sack. Clear 5 drains. Collect 6 waste piles and deposit them at the bin (your sack holds 3). Reward 150 CR. Unlocks the shovel.
2. **Mission 02 — Homes Under Water** (West Residential). Scan 3 homes with the NADI scanner (tool 5). Clear 2 debris piles. Collect the pump at the van, place it at the marked dip, start it. Reward 200 CR. Unlocks barricades.
3. **Mission 03 — The Silent Underpass** (North Underpass). Scan the underpass. Collect barricades at the van and place 3. Shovel the blockage clear. Collect, place and start the pump. When depth stays at or below 15 cm for 2 seconds, the mission ends, the road reopens, traffic resumes, and the campaign ending screen shows. Reward 300 CR. Total 650 CR.

After Mission 03 you can replay Mission 03, explore the district freely (all tools unlocked, road open), return to the campaign menu, or open the NADI Intelligence Centre (TAB).

Missions 04 (Save the Lake) and 05 (A City Reborn) are future expansion content. They are not playable in this build and are not shown as playable.

## World size — read this

The three mission areas sit inside one shipped district street. The full playable street is about 18 m wide and 121 m long (y −41 to y 80), plus side strips. The three mission zones are separate parts of that street:

- Market: spawn and drains around y −30 to y 14, zone radius 24 m.
- Residential: west lane y 39 to y 56, zone radius 17 m.
- Underpass: cross street at y 22, zone radius 11 m.

This build does **not** contain a 400 × 400 m world, and it does not claim one. The scientific solver grid stays at its validated 44 × 124 m size and is never stretched over the smaller mission zones. Mission zones are separately staged, loaded areas inside the same street, with their own props, water levels and objectives.

## Water models — two different things

- **Scientific solver + OpenVINO model** (NADI centre, TAB): unchanged validated code and weights. Exported scenario estimates on the 44 × 124 m grid only. Not a real Bengaluru flood prediction.
- **Gameplay water**: a separate simple zone model used during missions. It labels itself as a gameplay approximation on screen. Rain adds water. Each cleared drain adds drainage. A running pump removes water. Depth is tracked per zone with volume accounting (in, out, remaining). It is not validated by the CNN and makes no scientific claim.

## Performance

Measured on Intel RaptorLake-S integrated graphics in this build (see `docs/CAMPAIGN_M2_REPORT.md` for the table). The target is a stable 60 FPS at 1280 × 720. Older B9.1 numbers at 1600 × 900 were mean 49.9 / median 58.3 FPS; campaign numbers are reported separately and not mixed with them.

## Save data

Campaign progress saves to `%LOCALAPPDATA%\EngineeredBengaluru\campaign.json`. The original story save (`district.json`) is separate and untouched.

## Files

- `Launch.cmd` — start the game.
- `CONTROLS.txt` — full key list.
- `main.py`, `campaign_core.py`, `campaign_game.py`, `campaign_cinema.py`, `gameplay_water.py`, `campaign_world.py` — campaign code.
- `runtime/` — bundled Windows Python and Panda3D.
- `scientific/models/` — OpenVINO model weights (unchanged).
- `assets/` — district art, audio and props.
- `LICENSE`, `NOTICE.md` — licences and attribution.
