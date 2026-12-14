# Character source assets

The workspace contains two public, no-login source assets converted through Blender 5.3.1:

- **npc girl Stef**, supersteve, CC0, from OpenGameArt. The ZIP contains a rigged Blender model and textures with idle, talk, walk, sitting, and shop-clerk actions. It is used for Meera and as the source of Kavya's orange engineer outfit variant. Source: https://opengameart.org/content/npc-girl-stef
- **Animated Human**, Quaternius, CC0 1.0, from OpenGameArt. The ZIP contains FBX and Blender versions with idle, walk, run, work, and other clips. It is used for Joseph. Source: https://opengameart.org/content/animated-human-low-poly

The reusable `tools/character_pipeline.py` supports FBX and Blender source files, reports rig and weight validation, corrects materials, normalizes the actor for the runtime, exports animated GLB, and makes a reduced LOD. Blender 5.3.1 exported the assets. `tools/verify_character_runtime.py` loads the GLBs through Panda3D `Actor`, checks skeleton joints, plays walk clips and writes a rendered frame.

Mixamo is no longer required. No sign-in or manual download is needed for the current character assets. The source ZIPs and Blender/FBX files are retained here. License and provenance notes are in `assets/people/LICENSE.md`; Quaternius also includes `License.txt` in its extracted source.
