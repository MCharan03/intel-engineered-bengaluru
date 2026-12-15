# Vehicle Model Sources

The following downloadable GLB models were acquired from Mint's public library. Mint's model pages mark these as CC0 1.0 Universal, free for commercial use and redistribution without attribution. The pages describe them as Mint Modeler-generated 3D files. Source GLBs remain in `source/`; Blender-optimized GLBs, LOD GLBs and baked base-color atlases are in `blender/`.

| Asset | Source page | Original format / triangles / file size | Runtime scene use |
|---|---|---|---|
| Indian Auto Rickshaw | [Mint model page](https://mint.gg/free-3d-models/indian-auto-rickshaw) | GLB, 19,616 tris, 1,578,276 bytes | Moving auto-rickshaws |
| Low Poly Auto Rickshaw | [Mint model page](https://mint.gg/free-3d-models/low-poly-auto-rickshaw) | GLB, 19,018 tris, 1,484,284 bytes | Acquired alternative; not selected for current moving traffic |
| Low Poly City Bus | [Mint model page](https://mint.gg/free-3d-models/low-poly-city-bus) | GLB, 19,654 tris, 1,381,228 bytes | Moving bus |
| Low Poly Sedan | [Mint model page](https://mint.gg/free-3d-models/low-poly-sedan) | GLB, 19,548 tris, 1,345,920 bytes | Moving passenger car |
| Low Poly Scooter | [Mint model page](https://mint.gg/free-3d-models/low-poly-scooter) | GLB, 19,894 tris, 1,339,312 bytes | Parked market scooter |

Blender 5.3.1 produced a 65%-ratio base decimation, 50% and 20% LOD derivatives, and 1024 × 1024 baked base-color maps. Exact output sizes and triangle counts are in the adjacent `pipeline-report.json` files. Panda3D loads the optimized GLBs using the `panda3d-gltf` plug-in; the game assigns each baked diffuse map for the current renderer's material path.
