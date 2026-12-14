# Bengaluru B1/B2 Reconstruction Plan

## Scope

The B1/B2 pass keeps the existing Panda3D district, mission route and solver coordinates. It improves the Kere Market street and existing mission locations using the available CC0 surface maps and converted Poly Haven meshes. Decorative props are attached to the world scene; no solver inputs, scenario parameters, mission sites or model artifacts are edited by this pass.

## Implementation state

- Rendering remains Panda3D/OpenGL. The shipped launcher selects the Windows power-saving adapter; the running game checks that the OpenGL renderer is Intel before accepting it.
- Existing geometry uses shared district meshes and a fixed-seed procedural building kit. The kit varies height, width and facade colors, but visible facade repetition remains.
- Poly Haven asphalt, brick, plaster, stone and shutter maps are shipped at processed 512-pixel resolution with corresponding normal and ARM maps where available.
- Seven Poly Haven props were converted from glTF to Panda BAM with `tools/convert_district_models.py`. Crates, bench, road barrier, cement bags and shrubs have been added to selected market, construction and lake areas in `world.py`.
- Five publicly downloadable CC0 vehicle GLBs (auto-rickshaw, bus, sedan, scooter and second auto variant) are processed with Blender 5.3.1. The live scene uses textured low-poly bus, Indian auto, sedan and a parked scooter. Sources and terms are in [`assets/vehicles/LICENSES.md`](../assets/vehicles/LICENSES.md).
- Blender decimates base meshes to 65% of source triangles, generates 50% and 20% LODs, bakes 1024² base-color atlases and exports GLB. `panda3d-gltf` 1.3.0 is bundled for GLB loading.
- The protagonist uses Microsoft TalkingHead Kate and the supplied idle/walk/run animation set under the included MIT license. This is a licensed rig, though her styling is not an ideal match for the engineer role.
- No engine migration is planned. Blender is installed at `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`; the legacy Poly Haven prop conversion remains available alongside the new Blender pipeline.

## Order of work

1. Preserve the Renaissance executable and ZIP; work in the source tree and separate B1/B2 release directory.
2. Inventory the active renderer, licensed local assets and existing mission/science/performance evidence.
3. Keep decorative additions out of simulation calculations and compare the three existing mission stages.
4. Capture actual game frames in `evidence/bengaluru/b1_b2/`; record unpassed visual gates honestly.
5. Package the B1/B2 source/runtime separately for review.

## Out of scope for this checkpoint

The vehicle replacements are textured, detailed low-poly models rather than production realistic art. A consistent three-character NPC set remains unavailable in the acquired project assets; this is an open acceptance failure. Asset acquisition is partial and the overall visual milestone is not marked complete.
