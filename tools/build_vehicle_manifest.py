"""Hash acquired and Blender-exported vehicle assets into a distributable manifest."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SOURCE={
 "indian-auto-rickshaw":("https://mint.gg/free-3d-models/indian-auto-rickshaw",19616,1578276,"Indian Auto Rickshaw"),
 "low-poly-auto-rickshaw":("https://mint.gg/free-3d-models/low-poly-auto-rickshaw",19018,1484284,"Low Poly Auto Rickshaw"),
 "low-poly-city-bus":("https://mint.gg/free-3d-models/low-poly-city-bus",19654,1381228,"Low Poly City Bus"),
 "low-poly-sedan":("https://mint.gg/free-3d-models/low-poly-sedan",19548,1345920,"Low Poly Sedan"),
 "low-poly-scooter":("https://mint.gg/free-3d-models/low-poly-scooter",19894,1339312,"Low Poly Scooter"),
}
def record(path):
    return {"path":path.relative_to(ROOT).as_posix(),"bytes":path.stat().st_size,
            "sha256":hashlib.sha256(path.read_bytes()).hexdigest()}

report=json.loads((ROOT/"assets/vehicles/blender/pipeline-report.json").read_text(encoding="utf-8"))
processed={r["name"]:r for r in report["assets"]}
manifest={"license":"CC0 1.0 Universal, as stated on Mint asset pages",
 "creator":"Mint Modeler-generated; no individual artist credited on the listed pages",
 "redistribution":"CC0 permits modification and redistribution; no attribution required",
 "assets":[]}
for name,(url,tris,size,title) in SOURCE.items():
 p=ROOT/"assets/vehicles/source"/f"{name}.glb"
 row=processed[name]
 files=[p,ROOT/"assets/vehicles/blender"/f"{name}_optimized.glb",
        ROOT/"assets/vehicles/blender"/f"{name}_LOD1.glb",
        ROOT/"assets/vehicles/blender"/f"{name}_LOD2.glb",
        ROOT/"assets/vehicles/blender"/f"{name}_mesh_basecolor_0.png"]
 manifest["assets"].append({"name":title,"source_url":url,"original_author":manifest["creator"],
  "license":"CC0 1.0 Universal","source_format":"GLB (binary glTF 2.0)",
  "source_texture_resolution":"three embedded textures; original per-texture resolution not published on the page",
  "baked_texture_resolution":"1024 x 1024 base-color atlas",
  "source_triangles":tris,"source_file_bytes":size,
  "optimized_triangles":row["optimized_triangles"],"lod_triangles":row["lods"],
  "conversion":"Blender 5.3.1; 0.65 base decimation; UVs validated; base color baked; LOD ratios 0.5 and 0.2; GLB export",
  "local_files":[record(f) for f in files]})
out=ROOT/"assets/vehicles/MANIFEST.json"
out.write_text(json.dumps(manifest,indent=2),encoding="utf-8")
print(out)
