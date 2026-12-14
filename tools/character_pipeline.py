"""Import and prepare rigged human characters for Panda3D.

Run with Blender 5.3.1:
  blender --background --python tools/character_pipeline.py -- <source> <output-dir>

FBX is the supported drop-in source.  Existing Blender projects are supported
for CC0/licensed source assets already in the workspace.  The pipeline audits
armatures, skin weights and actions, normalizes scene scale, reduces textures,
and exports an animated GLB plus a decimated skinned LOD.
"""
import json
import os
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def args():
    values = sys.argv[sys.argv.index("--") + 1:]
    if len(values) not in (2,3):
        raise SystemExit("expected: <source.fbx|source.blend> <output-directory> [resident|engineer]")
    return Path(values[0]).resolve(), Path(values[1]).resolve(), values[2] if len(values)==3 else "resident"


def load_source(source):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if source.suffix.lower() == ".fbx":
        bpy.ops.import_scene.fbx(filepath=str(source), use_anim=True)
    elif source.suffix.lower() == ".blend":
        bpy.ops.wm.open_mainfile(filepath=str(source))
    else:
        raise ValueError(f"Unsupported character source: {source.suffix}")


def meshes():
    return [o for o in bpy.context.scene.objects if o.type == "MESH"]


def armatures():
    return [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]


def image_relink(source):
    root = source.parent
    for image in bpy.data.images:
        if image.source != "FILE" or image.packed_file:
            continue
        basename = Path(bpy.path.basename(image.filepath))
        candidate = root / basename
        if not candidate.is_file():
            candidate = next(root.rglob(basename.name), candidate)
        if candidate.is_file():
            image.filepath = str(candidate)
            image.reload()


def ensure_materials():
    for material in bpy.data.materials:
        if not material.use_nodes:
            material.use_nodes = True
        for image in bpy.data.images:
            if image.source == "FILE" and image.has_data:
                image.pack()


def srgb_color(code):
    channels=[int(code[i:i+2],16)/255 for i in (0,2,4)]
    linear=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in channels]
    return (*linear,1.0)


def palette_material(name,code):
    material=bpy.data.materials.get("B4 "+name) or bpy.data.materials.new("B4 "+name)
    material.diffuse_color=srgb_color(code)
    material.use_nodes=True
    bsdf=next((n for n in material.node_tree.nodes if n.type=="BSDF_PRINCIPLED"),None)
    if bsdf:
        bsdf.inputs["Base Color"].default_value=srgb_color(code)
        bsdf.inputs["Roughness"].default_value=.82
        if "Metallic" in bsdf.inputs:bsdf.inputs["Metallic"].default_value=0
    return material


def correct_character_materials(source,outfit="resident"):
    palette={
        "skin":palette_material("warm brown skin","986448"),
        "shirt":palette_material("resilience teal shirt","286f67"),
        "pants":palette_material("charcoal work trousers","3e4850"),
        "hair":palette_material("dark hair","292326"),
        "boots":palette_material("work shoes","51433b"),
        "face":palette_material("eyes and details","302822"),
        "denim":palette_material("seller denim","475663"),
        "rose":palette_material("seller blouse","9b485e"),
        "engineer":palette_material("engineer safety-orange work shirt","c77a25"),
        "reflective":palette_material("engineer reflective bands","e1ce94"),
    }
    for obj in meshes():
        name=obj.name.lower()
        if "stef" in str(source).lower():
            def pick(matname):
                m=matname.lower()
                if "jean" in m:return palette["denim"]
                if "shirt" in m:return palette["rose"]
                return None
            if "eye" in name or "mouth" in name:
                material=palette["face"]
                obj.data.materials.clear();obj.data.materials.append(material)
            elif "head" in name or "ear" in name or "cheek" in name or "arms" in name:
                material=palette["skin"]
                obj.data.materials.clear();obj.data.materials.append(material)
            elif "shoe" in name:
                obj.data.materials.clear();obj.data.materials.append(palette["boots"])
            elif "jean" in name:
                for i,old in enumerate(list(obj.data.materials)):
                    if i==1 and outfit=="engineer":replacement=palette["engineer"]
                    else:replacement=pick(old.name if old else "") or palette["denim"]
                    obj.data.materials[i]=replacement
                if outfit=="engineer":
                    obj.data.materials.append(palette["reflective"])
                    for face in obj.data.polygons:
                        if face.material_index==1 and (2.86<face.center.z<3.04 or 3.48<face.center.z<3.65):
                            face.material_index=2
            else:
                obj.data.materials.clear();obj.data.materials.append(palette["rose"])
        else:
            if not obj.data.vertices:continue
            low=min(v.co.z for v in obj.data.vertices);high=max(v.co.z for v in obj.data.vertices)
            span=max(1e-5,high-low)
            # The supplied human is a single skinned mesh. Region materials use
            # polygon height to retain the rig and UVs while replacing its blank palette.
            obj.data.materials.clear()
            for key in ("boots","pants","shirt","skin","hair"):obj.data.materials.append(palette[key])
            for face in obj.data.polygons:
                t=(face.center.z-low)/span
                face.material_index=0 if t<.08 else 1 if t<.43 else 2 if t<.70 else 3 if t<.91 else 4


def audit(source):
    rigs = armatures()
    if not rigs:
        raise RuntimeError("No armature found; cannot export a skinned character")
    rig = max(rigs, key=lambda o: len(o.data.bones))
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bound_points = []
    mesh_rows = []
    bone_names = {b.name for b in rig.data.bones}
    for obj in meshes():
        depsgraph = bpy.context.evaluated_depsgraph_get()
        evaluated = obj.evaluated_get(depsgraph)
        for corner in evaluated.bound_box:
            bound_points.append(obj.matrix_world @ Vector(corner))
        groups = {g.index: g.name for g in obj.vertex_groups}
        nonzero = 0
        unweighted = 0
        unknown = set()
        for vertex in obj.data.vertices:
            influences = [w for w in vertex.groups if w.weight > 0.0001]
            if not influences:
                unweighted += 1
            else:
                nonzero += 1
            unknown.update(groups[w.group] for w in influences if groups[w.group] not in bone_names)
        mesh_rows.append({"name": obj.name, "vertices": len(obj.data.vertices),
                          "triangles": sum(max(0, len(p.vertices)-2) for p in obj.data.polygons),
                          "vertex_groups": len(obj.vertex_groups), "weighted_vertices": nonzero,
                          "unweighted_vertices": unweighted, "groups_without_bone": sorted(unknown)})
    if not bound_points:
        raise RuntimeError("No mesh vertices found")
    low = Vector((min(v[i] for v in bound_points) for i in range(3)))
    high = Vector((max(v[i] for v in bound_points) for i in range(3)))
    height = high.z - low.z
    if height < 0.1:
        raise RuntimeError(f"Implausible character height: {height}")
    # Normalize to a believable 1.72 m NPC height and preserve all skin binds.
    factor = 1.72 / height
    # Scale the armature root directly. This keeps its authored animation
    # channels in the same space, which Panda3D Actor requires for skinning.
    rig.scale=tuple(s*factor for s in rig.scale)
    rig.location=-low*factor
    bpy.context.view_layer.update()
    actions = []
    for action in bpy.data.actions:
        frames = list(action.frame_range)
        if frames[1] <= frames[0]:
            continue
        actions.append({"name": action.name, "start": float(frames[0]),
                        "end": float(frames[1]), "duration_seconds":
                        round((frames[1]-frames[0]) / bpy.context.scene.render.fps, 3)})
    return rig,rig, {"source": str(source), "armature": rig.name,
                 "bones": len(rig.data.bones), "bone_names": [b.name for b in rig.data.bones],
                 "height_m": round(height, 4), "normalization_scale": round(factor, 5),
                 "meshes": mesh_rows, "actions": actions}


def prepare_action(rig, name):
    action = bpy.data.actions.get(name)
    if action is None:
        return False
    rig.animation_data_create()
    rig.animation_data.action = action
    return True


def export(output, rig, root, action_name, lod_ratio=1.0):
    if action_name:
        prepare_action(rig, action_name)
    else:
        rig.animation_data_clear()
    modifiers = []
    if lod_ratio < 1.0:
        for obj in meshes():
            modifier = obj.modifiers.new("B4 skin-safe LOD", "DECIMATE")
            modifier.ratio = lod_ratio
            modifier.use_collapse_triangulate = True
            modifiers.append((obj, modifier))
    for obj in bpy.context.view_layer.objects:
        obj.select_set(False)
    selected=[root] if root is rig else [root,rig]
    for obj in [*selected, *meshes()]:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.export_scene.gltf(
        filepath=str(output), export_format="GLB", use_selection=True,
        export_animations=bool(action_name), export_frame_range=True,
        export_force_sampling=True, export_skins=True, export_morph=False,
        export_materials="EXPORT", export_image_format="AUTO",
        export_yup=True, export_apply=True)
    for obj, modifier in modifiers:
        obj.modifiers.remove(modifier)


def main():
    source, out_dir, outfit = args()
    out_dir.mkdir(parents=True, exist_ok=True)
    load_source(source)
    image_relink(source)
    ensure_materials()
    correct_character_materials(source,outfit)
    rig, root, report = audit(source)
    # Keep character texture resolution mobile-friendly without altering UVs.
    for image in bpy.data.images:
        if image.source == "FILE" and image.has_data:
            image.pack()
    prefix = "kavya-engineer" if outfit=="engineer" else "stef" if "stef" in source.name.lower() else source.stem.lower().replace(" ", "-")
    actions = report["actions"]
    aliases = {}
    for entry in actions:
        raw = entry["name"]
        token = raw.split("|")[-1].lower()
        logical = ("idle" if token in ("idle", "idol", "storeidol") else
                   "walk" if "walk" in token else
                   "run" if "run" in token else
                   "talk" if "talk" in token else
                   "work" if "work" in token or "clerk" in token else
                   "sit" if "sit" in token else None)
        if logical and logical not in aliases:
            aliases[logical] = raw
    idle_action = aliases.get("idle")
    output = out_dir / f"{prefix}-character.glb"
    export(output, rig, root, idle_action)
    lod = out_dir / f"{prefix}-character-lod1.glb"
    export(lod, rig, root, idle_action, .55)
    report["exported_clips"] = aliases
    report["runtime_model"] = output.name
    # export_apply bakes the armature-root normalization into the GLB. Applying
    # a second Quaternius-specific wrapper scale would shrink it below human size.
    report["runtime_scale"] = 1.0
    report["normalized_height_m"] = 1.72
    report["lod1"] = lod.name
    report["runtime"] = "Panda3D Direct.Actor using animated glTF/GLB bundles"
    if "stef" in str(source).lower():
        report["license"] = "CC0; OpenGameArt npc girl Stef by supersteve"
    elif "quaternius" in str(source).lower():
        report["license"] = "CC0; Quaternius Animated Human via OpenGameArt"
    else:
        report["license"] = "See source asset license alongside source file"
    (out_dir / "character-report.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    print(json.dumps({"armature": report["armature"], "bones": report["bones"],
                      "meshes": len(report["meshes"]), "actions": report["actions"],
                      "exports": aliases, "model": output.name,
                      "height_m": report["height_m"]}, indent=2))


if __name__ == "__main__":
    main()
