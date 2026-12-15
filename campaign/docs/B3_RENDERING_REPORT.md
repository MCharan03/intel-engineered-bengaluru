# B3 Rendering Report

## Runtime rendering path

B3 keeps Panda3D and the existing Intel OpenGL renderer. Color textures load through the sRGB texture formats, the window requests an sRGB framebuffer, and authored hexadecimal mesh colors are converted from sRGB into linear values before lighting. That corrects the earlier mismatch that darkened imported vehicles and over-brightened some non-textured surfaces.

The five shipped vehicle GLBs were reprocessed headlessly with Blender 5.3.1 using `tools/blender_asset_pipeline.py`: existing UVs were validated, base meshes decimated to 65%, 1024-pixel base-color textures baked, LOD1 exported at 50%, LOD2 at 20%, and optimized GLBs written. Results and triangle counts are in `assets/vehicles/blender/pipeline-report.json`; redistribution details and hashes are in `assets/vehicles/MANIFEST.json`.

Panda's generic auto shader does not evaluate these source glTF PBR states reliably on the tested Intel path. Vehicle meshes therefore bind the baked sRGB albedo explicitly and use the compatibility material path. The reusable material presets in `materials.py` record roughness and metallic intent and map roughness to Panda's Phong shininess/specular response. This is a PBR-inspired compatibility path; it does not provide full image-based lighting or energy-conserving PBR.

## Cinematic and wet surfaces

The lighting update smoothly blends warm sunrise with cool skylight, a subdued overcast monsoon with stronger distance haze, and a warmer restored look. Textures and vertex colors now follow one color-space convention. Road material response raises specular intensity and shininess with the visual wetness scalar; the lake keeps its separate material and texture.

Storm accumulation rendering now uses a depth-tinted green-brown body, varied procedural normals, a restrained view-angle reflection, randomized ripples, and a shallow-edge sediment/foam blend. Scientific depths remain the source vertex heights and are not modified for appearance. Permanent Lake Road water is still the authored district surface, separate from the storm flood mesh.

Rain uses a single camera-relative line batch, slanted streaks, and preset-specific density. The monsoon presentation changes lighting, fog, and rain independently from the science model's rainfall input. This is a lightweight screen-space-friendly effect, not particle collision or volumetric rain.

The cleared inlet now shows a concrete rim and steel grate, the crossing retains its funded raised table and markings, and the retention beds use varied leaf and grass forms instead of flower spikes. No playable area or scientific intervention parameters changed.

## Screens inspected

See the actual Intel-rendered stills in `evidence/bengaluru/b3/`: `01-dawn-market.png`, `02-monsoon-market.png`, `03-restored-market.png`, the three `04-vehicle-*.png` close-ups, `05-floodwater-closeup.png`, `06-wet-asphalt-closeup.png`, `07-lake-road.png`, `08-restored-drainage.png`, and `09-restored-retention-garden.png`. Renaissance, B1/B2, and B3 context sheets are `comparison-market.png` and `comparison-water.png`.

## Limits

The project remains deliberately semi-realistic and stylized. Panda's material compatibility path has no HDRI-based reflections, ambient occlusion, or volumetric weather. The vehicle close-ups still show strong directional shadow on the dark navy bus paint; the captured appearance is improved over the black silhouette, but vehicle illumination is the remaining visual caveat.

The lightweight effects omit contact splash decals on hard surfaces and wind-driven vegetation; rain response is expressed through the camera-relative streaks and water shader. Ambient occlusion, HDRI reflections and volumetric weather were left out of the Intel path.
