# B5 audio source and license record

All supplied files are local WAV files. No network service, commercial song,
third-party recording or voice imitation is used by the B5 additions.

| Files | Source / author | License and use |
|---|---|---|
| `vehicle_engine.wav`, `vehicle_horn.wav`, `scanner.wav`, `ui_tick.wav`, `mission_complete.wav` | Original deterministic synthesis authored for this project in `generate_b5_original.py` | Project-authored audio; generated from oscillators and envelopes, no sampled source. Script can regenerate the WAVs. |
| `birds.wav`, `monsoon.wav`, `runoff.wav`, `steps.wav`, `works.wav`, `thunder.wav` | Existing project-authored procedural sound effects, described in `docs/ASSET_MANIFEST.md` | Original local synthesis; no external recordings. |
| `score.wav` | Existing project digital rendering of Beethoven, Symphony No. 9, finale, “Ode to Joy”; source score first published in 1826 | Public-domain composition; locally rendered from project-authored synthesis, as recorded in `docs/ASSET_MANIFEST.md`. |
| WAV files under `assets/radio/` | Existing scripted dialogue rendered locally with Windows System.Speech, as recorded in `docs/ASSET_MANIFEST.md` | The dialogue text is project-authored. The exact installed Windows voice identity and output redistribution terms were not recorded. These clips are not required by the new mixer; use subtitles if those terms cannot be confirmed for a distribution. |

The new engine/horn/scanner/UI/completion effects are original synthesized
effects. The engine loop is intentionally quiet and should be spatialized by
the caller. The horn is an occasional cue, not a continuous traffic layer.
