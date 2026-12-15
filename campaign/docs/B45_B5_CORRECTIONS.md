# B4.5 / B5 Gameplay Corrections

The B4 release and its pre-change checkpoint remain preserved. This update continues the existing B4.5/B5 line in Panda3D; it does not replace the rendering engine or the science and mission systems.

## Implemented

- Replaced the sketched map with a raster of the actual district mesh. The bottom-left minimap is circular and player-centered; it turns with heading and keeps an amber walkable route, location arrow and site markers aligned. `M` opens the rectangular district map; arrows pan and the mouse wheel zoom.
- Corrected the protagonist GLB's local facing with a child transform so heading zero points along the travel direction and the default camera trails her from behind. The Q shoulder option remains available.
- Removed the persistent bottom dialogue/control strip. Contact and NADI text appears as short-lived subtitles at bottom-center/right, leaving the minimap clear. The contextual interaction hint is a small standalone label.
- Lowered clear-day exponential fog density to `0.00165`; storm intensity still raises haze. Kept the existing district lights and corrected the green cast by removing NPC color multipliers.
- Audited the character source materials in Blender 5.3.1: polygon normals are unit length; skin, clothing and facial details use solid Principled colors with no normal maps or image textures. Their base colors were therefore not incorrectly sRGB-bound. At runtime, NPC tints are neutral white. The gameplay-light closeup shows the authored warm-brown skin and clothing colors.
- Added existing carpentry, decor and phone-shop photographs as recessed interior views in selected storefront openings; the current facade and district geometry remain in place.
- Kept pedestrian and vehicle counts small. Traffic travels in separate left-hand-traffic lanes, respects wrap-safe headway and stops at signals/pedestrian crossings. Wheels turn from traveled distance and radius. Added a shared, distance-attenuated engine loop and rate-limited horn through the capped audio mixer.
- Reconstructed the bus and auto with colored Panda meshes because their imported body materials render nearly black on the tested Intel path. The sedan keeps its converted GLB. Vehicles have visible glazing, headlamps, body colors, tires and wheel centers; source-axis and wheel configuration are recorded in `assets/vehicles/vehicle-config.json`.

## Verification and evidence

- Full workspace suite: 32 passed, including a forward-vector check for traffic in both lane directions. Python byte-compilation also passed.
- The visible QA replay completed the three contacts/scans, intervention choices, paired futures, technology-centre view and save/budget check.
- Demo capture: [gameplay-b5.mp4](../evidence/bengaluru/b5/gameplay-b5.mp4), 1024×576, 127.81 seconds, 3835 frames, 30.01 captured FPS, 48 kHz stereo AAC loopback audio, non-zero RMS. The capture process muted other active application audio sessions temporarily and restored their prior volume/mute states after recording. [Replay log](../evidence/bengaluru/b5/gameplay-b5.log).
- Gameplay-light closeups of the protagonist, contact and bus, auto-rickshaw, sedan and scooter: [B4.5 visual evidence](../evidence/bengaluru/b45_vehicles/).
- Two matched visible 60-second profiles after vectorizing the heading-up minimap reached a median 95.50 average FPS, 51.81 FPS 1% low, 13.17 ms P95 and 15.15 ms P99. Each retained one ~187 ms frame about 0.23 s after the route turnaround; measured Python tick and HUD timing do not explain it. Raw profiles and the earlier detected minimap regression are documented in [the performance diagnostic](B45_PERF_DIAGNOSTIC.md).

## Rendering limitation

Converted vehicle source GLBs are single static meshes without transformable wheels. The bus and auto source materials remain too dark in Panda's generic Intel path, so their runtime traffic uses readable articulated meshes. The sedan GLB renders correctly and receives runtime wheel rigs. Vehicle configuration wheel locations are approximate and should be refined if another source model with articulated parts is adopted.
