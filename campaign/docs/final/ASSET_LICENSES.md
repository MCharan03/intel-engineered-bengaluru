# Asset licenses

This page summarises `docs/ASSET_MANIFEST.md` and
`docs/BENGALURU_ASSET_MANIFEST.md`. Per-file hashes are in
`assets/renaissance/MANIFEST.json` and `assets/vehicles/MANIFEST.json`.

| Asset group | Source | License |
| --- | --- | --- |
| District mesh, streets, shops, stalls, props, interface | Project-authored source in `world.py`, `gameplay.py`, `interface.py` | Project original |
| Surface scans: asphalt, pavement, plaster, shutter, soil, brick | Poly Haven, via `tools/prepare_scans.py` | CC0 1.0 |
| Model props: cement bag, bench, crate, barrier, shrub, jacaranda | Poly Haven, converted to BAM | CC0 1.0 |
| Vehicle GLBs: bus, auto-rickshaw, sedan, scooter, motorcycle | Mint single-file GLBs, CC0 1.0 per `assets/vehicles/LICENSES.md` | CC0 1.0 |
| Mission contacts (Stef, Quaternius rigs) | Published character packs, terms in `assets/people/LICENSE.md` | As stated in that file |
| Protagonist rig and clips | Microsoft TalkingHead Kate | MIT |
| Radio dialogue | Rendered locally with Windows System.Speech from authored lines | Project original |
| Distant music | Public-domain Beethoven theme, rendered by `tools/render_theme.py` | Public domain |
| Street audio: birds, traffic, rain, footsteps, works | Synthesised locally | Project original |
| Python runtime | Python Software Foundation | PSF license, `runtime/LICENSE.txt` |
| Panda3D, NumPy, psutil, Pillow, OpenVINO | Bundled packages | Upstream licenses under `runtime/Lib/site-packages` |
| Flood solver and trained model | Recovered project artifacts, provenance in `docs/AI_ARCHITECTURE.md` | As recorded there |

Fonts are loaded from the Windows installation (Segoe UI, Bahnschrift) and are
not redistributed with the build.

External redistribution rights for the recovered solver and model weights were
not independently verified. That is recorded here rather than assumed.
