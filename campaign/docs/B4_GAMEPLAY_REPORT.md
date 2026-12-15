# B4 Gameplay Report

## Changes

- Replaced the protagonist's procedural figure with the Blender-processed, rigged Kavya engineer variant. Meera, Joseph and Leela use the licensed Stef and Quaternius character assets; the mission contacts retain individual dialogue, roles and locations.
- Kept the third-person control scheme and added smoothed follow, mouse orbit, sensitivity keys, shoulder switching, wheel zoom, collision-aware framing against tree crowns and moving/parked vehicles, and nearer interaction framing.
- Contacts turn toward the player, play talk/work/idling clips, shelter during strong rain, move back toward their station and return to their normal activity. Pedestrians retain lightweight waypoint movement; no per-frame model inference is used for them.
- Mission choices still require analysis review, apply the authoritative solver intervention at most once, and debit the fictional budget once. Temporary work props appear only for funded repair sequences and are removed afterward. Existing save schema and scientific calculations remain unchanged.
- NADI identifies the drain, crossing or lake edge in the scene and reports the solver result alongside the OpenVINO estimate, explicitly labeling both as scenario output rather than a field reading. The comparison keeps the same rainfall and model configuration; its small area reduction and expenditure are displayed without enhancement.
- Basic environment, footsteps and score sound hooks remain volume-controlled. There is no voice recording. The continuous demonstration is silent because the screen-capture path records frames only.

## Live replay

Two fresh visible `Launch.cmd --verify` runs completed all 16 replay events on the Intel renderer. The first funded drainage and garden works (`[true,false,true]`, 65 credits, 15 remaining). The second deferred drainage and funded the crossing and garden (`[false,true,true]`, 70 credits, 10 remaining). Both visited all three contacts, scanned all three sites, reviewed the decision, opened the Technology Centre, compared futures and recovered the saved story state.

`evidence/bengaluru/b4/` contains the captured contact, scanner, work, comparison and completion frames. `events-crossing-garden-funded.json` contains the most recent replay event log. `gameplay-b4.mp4` contains 644 frames over 44.56 seconds at 14.45 captured FPS; the recording overhead did not permit a 30 FPS capture. The clip has no audio track because the capture path stores screenshots only. The clean-extraction launch is recorded separately in the test report.

## Known limits

The ordinary ambient pedestrians are the pre-existing lightweight procedural figures; the three mission contacts and player use skinned human GLBs. The engineering work scenes use small low-poly construction props. The crossing frame catches the worker from behind during the short sequence, and the cutscene does not expose a dedicated skip input. The ending reports simulated exposure and expenditure; landscaping is explicitly described as illustrative.
