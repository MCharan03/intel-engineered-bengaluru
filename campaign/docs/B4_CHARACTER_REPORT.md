# B4 Character and Technical Art Report

## Sources and rights

- **Meera and Kavya source:** supersteve's *npc girl Stef*, CC0, [OpenGameArt](https://opengameart.org/content/npc-girl-stef). Kavya is the same rig with an engineer safety-orange shirt and reflective bands. The original public-domain source and textures remain under `assets/people/npc_source/stef_source/`.
- **Joseph:** Quaternius's *Animated Human*, CC0 1.0, [OpenGameArt](https://opengameart.org/content/animated-human-low-poly). The source package, Blender project, FBX and `License.txt` remain under `assets/people/npc_source/quaternius-source/`.
- Existing Microsoft MIT assets retain their separate MIT notice in `assets/people/LICENSE.md`.

No authentication or manual download is required for the integrated characters.

## Pipeline

`tools/character_pipeline.py` imports FBX or Blender projects through Blender 5.3.1, relinks and packs textures, assigns role-aware materials, inspects skeletons/actions and vertex-group weights, normalizes the armature, exports animated GLB, and generates a 55% decimated skinned LOD. UVs are retained. GLB materials are compatible with Panda3D's `Actor` importer.

The player uses the Stef-derived Kavya engineer variant with idle and walk clips. No separate run clip exists on that source rig, so sprint uses an accelerated walk cycle. Meera has idle, talk, work and walking states; Joseph has idle, walk, run and work; Leela uses the Stef-derived state set. Contact weather and interaction transitions are exercised in `tools/verify_character_runtime.py`.

## Runtime verification

The Blender headless CLI reported Blender 5.3.1. The produced GLBs loaded through Panda3D `Actor`; the rendered audit found 60 joints on the Stef/Kavya rig and 41 on the Quaternius rig, and advanced all three walk clips. Meera's talk/work/shelter transitions passed. `evidence/bengaluru/b4/characters-runtime.png` is a rendered three-character frame. Export logs warned that some legacy Stef animation channels reference absent finger bones; the working body clips loaded and played, but finger animation fidelity is not claimed.

The characters are deliberately low-poly and are not photorealistic. Quaternius has a different, more stylized look from Stef/Kavya. The quality gate is based on an actual runtime load and rendered frame, not GLB file creation alone.
