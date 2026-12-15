"""M3.1 rig inspection in Blender: bones, actions, rest matrices."""
import bpy
import sys

path = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=path)

for obj in bpy.data.objects:
    print("OBJ", obj.type, obj.name, "scale", tuple(obj.scale))

acts = bpy.data.actions
print("ACTIONS", [a.name for a in acts])
for act in acts:
    fcurves = []
    try:
        for layer in act.layers:
            for strip in layer.strips:
                ch = getattr(strip, "channelbag", None)
                if ch is not None:
                    try:
                        fcurves.extend(list(ch.fcurves))
                    except Exception:
                        pass
    except Exception:
        pass
    if not fcurves:
        try:
            fcurves = list(act.fcurves)
        except Exception:
            fcurves = []
    bones = sorted({fc.data_path for fc in fcurves})
    print("ACTION", act.name, "frame_range", tuple(act.frame_range), "paths", bones[:20])

arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
for arm in arms:
    print("ARMATURE", arm.name)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for b in arm.data.edit_bones:
        m = b.matrix
        head = m.translation
        tail = head + (m.to_3x3() @ __import__("mathutils").Vector((0, b.length, 0)))
        print("BONE", b.name, "parent", b.parent.name if b.parent else "-",
              "head", tuple(round(v, 3) for v in head),
              "tail", tuple(round(v, 3) for v in tail))
    bpy.ops.object.mode_set(mode="OBJECT")
