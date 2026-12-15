# B3 Visual Acceptance

Assessment uses the captured, rendered images under `evidence/bengaluru/b3/`, not the automated checks alone.

| Gate | Result | Evidence and assessment |
|---|---|---|
| A — vehicle materials and lighting | **Partial** | The formerly black glTF meshes now show their baked blue, glass, wheel and body regions under the Panda compatibility material. Close-ups still show deep shadow on the navy bus; inspect `04-vehicle-bus.png`, `04-vehicle-auto-rickshaw.png`, and `04-vehicle-sedan.png`. |
| B — dawn versus monsoon | **Pass** | The dawn market is dry and warm/cool balanced; monsoon adds overcast haze, camera-relative rain, and storm floodwater. See `01-dawn-market.png` and `02-monsoon-market.png`. |
| C — floodwater appearance | **Pass** | Flood rendering is now green-brown, depth tinted, and has lower-contrast distributed surface variation instead of a uniform gray sheet. It preserves solver depth. See `05-floodwater-closeup.png`. |
| D — permanent lake versus flood | **Pass** | Lake Road retains its own authored surface, material, bank and vegetation. The storm water is a separate dynamic shader mesh. See `07-lake-road.png` and `05-floodwater-closeup.png`. |
| E — restored infrastructure | **Pass** | Completed inlet shows a rim and metal grate; funded crossing retains its raised table and markings; retention garden replaces flower spikes with varied plants. See `08-restored-drainage.png` and `09-restored-retention-garden.png`. |
| F — foreground surfaces | **Pass** | Asphalt, pavers, plaster and brick use the existing shipped district textures with sRGB handling and material presets. See `06-wet-asphalt-closeup.png` and the market images. |
| G — clipping, textures, major defects | **Pass with caveat** | Final replay and package inspection load the district and vehicle assets without missing-texture errors. The dark bus shadow noted under Gate A remains visible. |
| H — Intel budget | **Partial** | Three matched 60-second 900p Medium runs average 106.4–108.0 FPS on the Intel iGPU. Their 1% lows are 49.1–51.6 FPS and each run includes a 183–195 ms frame; ordinary frame pacing meets the target, with intermittent stalls still present. Full data is in `B3_PERFORMANCE_REPORT.md`. |
| I — character integration | **Not evaluated** | `assets/people/npc_source/` contains only its instructions file; no licensed FBX was present to inspect or convert. |

B3 does not represent character acceptance as passed without supplied source assets.
