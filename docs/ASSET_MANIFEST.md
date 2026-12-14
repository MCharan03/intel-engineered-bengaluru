# Asset manifest

| Content | Origin and usage |
| --- | --- |
| Mission script, dialogue, field interface and scientific water shader | Original project source in this directory |
| Radio clips in assets/radio | Original scripted dialogue rendered locally with Windows System.Speech |
| Interface type | Segoe UI and Bahnschrift loaded from the Windows installation; font files remain with the OS |
| Python 3.11 runtime | Python Software Foundation distribution; runtime/LICENSE.txt |
| Panda3D, NumPy, Pillow, psutil, OpenVINO and packaging | Bundled local Python distributions; upstream license and metadata files are retained under runtime/Lib/site-packages |
| Flood simulation and model artifacts | Recovered local scientific assets; see AI_ARCHITECTURE.md for provenance, validation and constraints |

The submitted scenes, title, characters and narrative are an independent project. Intel and Bengaluru references identify the execution platform and geographic inspiration.

## District and sound

The local project created the shop textures, bilingual lettering, foliage, district mesh, articulated people, buses, auto-rickshaws and street props. Source geometry is in world.py and gameplay.py. Texture tools are in tools/. The ambient bird, traffic, rainfall and footstep effects are synthesized locally.

The music is a new single-line digital rendering of the public-domain Joy theme from Beethoven’s Symphony No. 9, finale, first full score published by Schott in 1826. tools/render_theme.py generates the bundled recording. The score plays at reduced volume underneath street sounds.

The district uses a local copy of the previous project’s solver and trained model, with provenance in AI_ARCHITECTURE.md. External redistribution rights to these artifacts were not independently verified.

## Renaissance assets

At Renaissance, the player used Microsoft's MIT-licensed TalkingHead **Kate**. B4 replaces her with the Stef-derived Kavya urban engineer, while the CC0 Stef and Quaternius rigs supply the three mission contacts. Source terms and provenance are documented separately in `assets/people/LICENSE.md` and `docs/B4_CHARACTER_REPORT.md`.

District surface scans were prepared from Poly Haven material downloads. Poly Haven publishes its scans under CC0 1.0. The copied assets include albedo, normal, and ambient-occlusion/roughness/metallic maps. These are static tileable material maps. The game still uses simplified architecture. The raw downloads and their model sources were not included. Detailed object attribution for the converted BAM props remains incomplete, so the release includes the source URLs, license manifests and hashes in assets/renaissance/MANIFEST.json where available.
