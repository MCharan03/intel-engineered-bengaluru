# Third-party notices

INTEL Engineered BENGALURU contains project code and third-party assets. The
terms below apply to the listed parts. Where a licence requires a notice, that
notice is reproduced or shipped beside the files.

## Scope of the project licence

The MIT licence in `LICENSE` covers the source code written for this project and
the flood forecast model weights, which this project produced from synthetic
simulation scenarios. It does not cover third-party components. Their terms are
listed below and take precedence for the files they cover.

## Project material

| Item | Author | Terms |
| --- | --- | --- |
| Source code in this repository | Project authors | MIT, see `LICENSE` |
| District mesh, streets, shops, props, interface | Project authors | MIT, see `LICENSE` |
| Story, dialogue, radio voice lines (synthesised with Windows System.Speech) | Project authors | MIT, see `LICENSE` |
| Street audio: birds, traffic, rain, footsteps, works (synthesised) | Project authors | MIT, see `LICENSE` |
| Flood solver and the OpenVINO model in `scientific/` | Project authors | MIT, see `LICENSE` |

The model weights were trained inside this project on synthetic simulation
scenarios. The source project records this in `docs/DATA_PROVENANCE.md`. They
are not third-party weights.

## Third-party assets

| Item | Source | Terms | Notice needed |
| --- | --- | --- | --- |
| Surface scans: asphalt, pavement, plaster, shutter, soil, brick | Poly Haven | CC0 1.0 | No |
| Model props: cement bag, bench, crate, barrier, shrub, jacaranda | Poly Haven | CC0 1.0 | No |
| Vehicle bodies: bus, auto-rickshaw, sedan, scooter, motorcycle | Mint single-file GLBs | CC0 1.0 | No |
| Meera and the engineer base rig: "npc girl Stef" | supersteve, OpenGameArt | CC0 1.0 | No |
| Joseph: "Animated Human" | Quaternius, OpenGameArt | CC0 1.0 | No |
| Protagonist rig and animation clips: TalkingHead "Kate" | Microsoft | MIT | Yes, retained in `assets/people/LICENSE.md` |
| Distant music: Beethoven theme, rendered locally | Public domain | Public domain | No |

CC0 requires no attribution. Credit is given here for provenance and for the
judges.

## Bundled runtime (Windows release only)

The Windows archive ships an interpreter and packages. Their licences travel
with the files:

| Component | Terms | Location in the archive |
| --- | --- | --- |
| Python 3.11 | PSF License | `runtime/LICENSE.txt` |
| Panda3D | BSD 3-Clause (modified) | `runtime/Lib/site-packages/panda3d` |
| NumPy | BSD 3-Clause | `runtime/Lib/site-packages/numpy` |
| psutil | BSD 3-Clause | `runtime/Lib/site-packages/psutil` |
| Pillow | MIT-CMU (HPND) | `runtime/Lib/site-packages/PIL` |
| OpenVINO Runtime and GenAI | Apache 2.0 | `runtime/Lib/site-packages/openvino*` |

Fonts are loaded from the Windows installation and are not redistributed.

## Redistribution conditions to confirm before publication

1. **OpenVINO (Apache 2.0).** Keep `openvino/LICENSE` and any `NOTICE` file in
   the archive. Apache 2.0 also requires that modified files are marked; this
   project does not modify OpenVINO.
2. **Panda3D (BSD 3-Clause).** Keep the licence text. Do not use the Panda3D
   name to endorse this project.
3. **Microsoft TalkingHead (MIT).** Keep `assets/people/LICENSE.md` in the
   repository and in the archive.
4. **CC0 assets.** No condition applies. Keep the credit lines so provenance
   stays clear.
5. **Python (PSF).** Keep `runtime/LICENSE.txt`; do not imply Python Software
   Foundation endorsement.
6. **Model weights.** Distributed under the project licence. Confirm that the
   owner agrees before publishing.
7. **District and place names.** The district is fictional and
   Bengaluru-inspired. Do not present it as an official map of Bengaluru.

Checked: no API keys, tokens or personal data are stored in the repository; see
`docs/PUBLISHING.md`.
