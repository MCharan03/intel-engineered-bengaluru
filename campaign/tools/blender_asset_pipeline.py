"""Prepare local CC0 glTF props with Blender and export optimized GLB + LODs.

Run using Blender's own Python API, e.g. blender.exe --background --python
tools/blender_asset_pipeline.py -- --assets cement_bag painted_wooden_bench ...
Source files are the 1K Poly Haven glTF downloads in %TEMP%/bengaluru-polyhaven.
"""
import argparse
import json
import os
import sys
import shutil
import hashlib
import urllib.request
from pathlib import Path
import bpy

ROOT = Path(__file__).resolve().parents[1]
CACHE = Path(os.environ.get("TEMP", "/tmp")) / "bengaluru-polyhaven"
OUT = ROOT / "assets" / "district" / "blender"
BASE_RATIO = .65


def parse_args():
    argv=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    p=argparse.ArgumentParser()
    p.add_argument("--assets",nargs="+",default=["cement_bag","painted_wooden_bench","plastic_crate_01","wooden_crate_02","concrete_road_barrier","shrub_02"])
    p.add_argument("--bake-size",type=int,default=1024)
    return p.parse_args(argv)


def mesh_objects():
    return [o for o in bpy.context.scene.objects if o.type=="MESH"]


def stage_source(name):
    """Poly Haven API downloads are cached flat; stage the glTF relative paths."""
    src=CACHE/f"{name}_1k.gltf"
    doc=json.loads(src.read_text(encoding="utf-8"))
    metadata=json.loads((CACHE/f"{name}.json").read_text(encoding="utf-8"))
    includes=metadata.get("gltf",{}).get("1k",{}).get("gltf",{}).get("include",{})
    stage=OUT/"_source"/name
    stage.mkdir(parents=True,exist_ok=True)
    for entry in doc.get("buffers",[])+doc.get("images",[]):
        uri=entry.get("uri","")
        if not uri or uri.startswith("data:"):continue
        basename=Path(uri.replace("\\","/")).name
        cached=CACHE/basename
        if not cached.exists():
            meta=next((v for k,v in includes.items() if Path(k).name==basename),None)
            if not meta:raise FileNotFoundError(cached)
            request=urllib.request.Request(meta["url"],headers={"User-Agent":"BengaluruAssetPipeline/1.0"})
            with urllib.request.urlopen(request,timeout=90) as response:data=response.read()
            if hashlib.md5(data).hexdigest()!=meta["md5"]:raise ValueError(f"Bad asset hash: {basename}")
            cached.write_bytes(data)
        entry["uri"]=basename
        shutil.copy2(cached,stage/basename)
    staged=stage/src.name
    staged.write_text(json.dumps(doc),encoding="utf-8")
    return staged


def make_uv_valid(obj):
    mesh=obj.data
    valid=bool(mesh.uv_layers)
    if valid:
        uv=mesh.uv_layers.active
        valid=all(-.001<=loop.uv.x<=1.001 and -.001<=loop.uv.y<=1.001 for loop in uv.data)
    if not valid:
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True);bpy.context.view_layer.objects.active=obj
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(island_margin=.012)
        bpy.ops.object.mode_set(mode="OBJECT")
        return "smart_projected"
    return "validated_existing"


def bake_materials(objects,size):
    baked=0
    bpy.context.scene.render.engine="CYCLES"
    bpy.context.scene.cycles.samples=16
    bpy.context.scene.render.bake.margin=8
    bpy.context.scene.render.bake.use_pass_color=True
    bpy.context.scene.render.bake.use_pass_direct=False
    bpy.context.scene.render.bake.use_pass_indirect=False
    for obj in objects:
        if not obj.data.materials:continue
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True);bpy.context.view_layer.objects.active=obj
        for index,mat in enumerate(obj.data.materials):
            if mat is None:continue
            mat.use_nodes=True
            image=bpy.data.images.new(f"{obj.name}_basecolor_{index}",width=size,height=size,alpha=False)
            nodes=mat.node_tree.nodes
            node=nodes.new("ShaderNodeTexImage");node.image=image
            for n in nodes:n.select=False
            node.select=True;nodes.active=node
            bpy.ops.object.bake(type="DIFFUSE",pass_filter={"COLOR"},use_clear=True)
            image.filepath_raw=str(OUT/f"{obj.name.lower()}_basecolor_{index}.png")
            image.file_format="PNG"
            image.save();image.pack()
            # Use the baked color for deterministic exports and retain the baked image.
            principled=next((n for n in nodes if n.type=="BSDF_PRINCIPLED"),None)
            if principled:
                base=principled.inputs.get("Base Color")
                if base and base.links:
                    for link in list(base.links):mat.node_tree.links.remove(link)
                if base:mat.node_tree.links.new(node.outputs["Color"],base)
            baked+=1
    return baked


def triangles(objects):
    return sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in objects)


def build_lods(objects):
    rows=[]
    for source in list(objects):
        for label,ratio in (("LOD1",.5),("LOD2",.2)):
            lod=source.copy();lod.data=source.data.copy();lod.name=f"{source.name}_{label}"
            bpy.context.collection.objects.link(lod)
            dec=lod.modifiers.new("Blender generated LOD","DECIMATE")
            dec.ratio=ratio
            bpy.context.view_layer.objects.active=lod
            lod.select_set(True)
            bpy.ops.object.modifier_apply(modifier=dec.name)
            lod.select_set(False)
            rows.append({"name":lod.name,"ratio":ratio,"triangles":triangles([lod])})
    return rows


def optimise_base(objects,ratio=.65):
    for obj in objects:
        modifier=obj.modifiers.new("Intel base mesh reduction","DECIMATE")
        modifier.ratio=ratio
        bpy.context.view_layer.objects.active=obj
        bpy.ops.object.modifier_apply(modifier=modifier.name)


def export_selection(path,objects):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:obj.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(path),export_format="GLB",use_selection=True,
        export_apply=True,export_image_format="AUTO",export_materials="EXPORT",export_texcoords=True)


def main():
    global OUT
    args=parse_args();OUT.mkdir(parents=True,exist_ok=True)
    report={"blender":bpy.app.version_string,"assets":[]}
    for name in args.assets:
        vehicle_source=ROOT/"assets"/"vehicles"/"source"/f"{name}.glb"
        source=vehicle_source if vehicle_source.exists() else CACHE/f"{name}_1k.gltf"
        OUT=ROOT/"assets"/"vehicles"/"blender" if vehicle_source.exists() else ROOT/"assets"/"district"/"blender"
        OUT.mkdir(parents=True,exist_ok=True)
        if not source.exists():
            report["assets"].append({"name":name,"status":"missing_source","path":str(source)});continue
        bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
        if source.suffix.lower()==".gltf":source=stage_source(name)
        bpy.ops.import_scene.gltf(filepath=str(source))
        objects=mesh_objects()
        if not objects:
            report["assets"].append({"name":name,"status":"no_mesh"});continue
        uv={}
        for obj in objects:
            obj.name=f"{name}_{obj.name}" if not obj.name.startswith(name) else obj.name
            uv[obj.name]=make_uv_valid(obj)
            bpy.context.view_layer.objects.active=obj;obj.select_set(True)
            bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
            obj.select_set(False)
        before=triangles(objects)
        optimise_base(objects,BASE_RATIO)
        base_triangles=triangles(objects)
        baked=bake_materials(objects,args.bake_size)
        lods=build_lods(objects)
        path=OUT/f"{name}_optimized.glb"
        export_selection(path,objects)
        for level in ("LOD1","LOD2"):
            level_objects=[o for o in mesh_objects() if o.name.endswith("_"+level)]
            if level_objects:export_selection(OUT/f"{name}_{level}.glb",level_objects)
        report["assets"].append({"name":name,"status":"exported","source_format":"GLB" if vehicle_source.exists() else "glTF 1K",
            "output":str(path.relative_to(ROOT)),"bytes":path.stat().st_size,
            "source_triangles":before,"optimized_triangles":base_triangles,"reduction_ratio":BASE_RATIO,
            "lods":lods,"uv":uv,"baked_materials":baked,
            "bake_size":args.bake_size})
    (OUT/"pipeline-report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))


if __name__=="__main__":main()
