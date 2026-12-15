"""M3.1: author original action clips on the shipped Kavya rig.

Copies the built-in 'idol' action and adds keyframed joint poses for:
pickup (bend), rake work (two-arm pull strokes), shovel work (scoop),
bag throw, pump carry (two hands), pump place (lower), barricade place.
Also re-exports the GLB with the new clips appended; original clips kept.
"""
import math
import sys
from mathutils import Euler, Vector

import bpy

SRC = sys.argv[sys.argv.index("--") + 1]
DST = sys.argv[sys.argv.index("--") + 2]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)

arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
bpy.context.view_layer.objects.active = arm
arm.animation_data_create()
bpy.ops.object.mode_set(mode="POSE")
pb = arm.pose.bones

FPS = 30


def quat_from_euler_deg(bone, x, y, z):
    """Local rotation as quaternion from XYZ euler degrees."""
    e = Euler((math.radians(x), math.radians(y), math.radians(z)), "XYZ")
    return e.to_quaternion()


def key(bone_name, frame, euler_deg=None, loc=None):
    b = pb[bone_name]
    if euler_deg is not None:
        b.rotation_mode = "QUATERNION"
        b.rotation_quaternion = quat_from_euler_deg(bone_name, *euler_deg)
        b.keyframe_insert("rotation_quaternion", frame=frame)
        b.rotation_mode = "XYZ"
    if loc is not None:
        b.location = Vector(loc)
        b.keyframe_insert("location", frame=frame)


def clear_action(name):
    act = bpy.data.actions.get(name)
    if act:
        bpy.data.actions.remove(act)


def base_pose(action_name):
    """Set every animated bone from the idle action at frame 1, copy curves."""
    idle = bpy.data.actions["idol"]
    arm.animation_data.action = idle
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    saved = {}
    for b in pb:
        saved[b.name] = (b.rotation_quaternion.copy(), b.rotation_mode,
                         b.location.copy())
    arm.animation_data.action = None
    new = idle.copy()
    new.name = action_name
    arm.animation_data.action = new
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    for b in pb:
        q, mode, loc = saved[b.name]
        b.rotation_mode = mode
        b.rotation_quaternion = q
        b.location = loc
    return new


def key_all(frame):
    for b in pb:
        b.keyframe_insert("rotation_quaternion", frame=frame)
        b.keyframe_insert("location", frame=frame)


# Bone local axes (Blender): arm bones run along -Y(rest roughly down-out).
# Euler X rotates the arm forward/back about the bone's local X.
# Values below were chosen from the rest-pose geometry; verified visually
# in Panda3D close shots after export.

def clip_pickup():
    act = base_pose("pickup")
    # frame 1: neutral (base). frame 12: deep bend, both arms reaching down-forward.
    # Torso pitches forward, pelvis drops, knees bend, arms reach down.
    key("torso", 12, (38, 0, 0))
    key("waist", 12, (18, 0, 0))
    key("pelvis", 12, loc=(0, 0.06, -0.16))
    # legup bones point down; rotate about X to swing thighs back (squat)
    key("legup.L", 12, (-32, 0, 0))
    key("legup.R", 12, (-32, 0, 0))
    key("leglo.L", 12, (38, 0, 0))
    key("leglo.R", 12, (38, 0, 0))
    # arms reach down-forward: shoulder flex + elbow slight bend
    key("armup.R", 12, (58, 0, 6))
    key("armup.L", 12, (58, 0, -6))
    key("armlo.R", 12, (18, 0, 0))
    key("armlo.L", 12, (18, 0, 0))
    key("hand.R", 12, (20, 0, 0))
    key("hand.L", 12, (20, 0, 0))
    # frame 20: rising with load
    key("torso", 20, (10, 0, 0))
    key("waist", 20, (6, 0, 0))
    key("pelvis", 20, loc=(0, 0.02, -0.05))
    key("legup.L", 20, (-8, 0, 0))
    key("legup.R", 20, (-8, 0, 0))
    key("leglo.L", 20, (10, 0, 0))
    key("leglo.R", 20, (10, 0, 0))
    key("armup.R", 20, (22, 0, 4))
    key("armup.L", 20, (22, 0, -4))
    key("armlo.R", 20, (30, 0, 0))
    key("armlo.L", 20, (30, 0, 0))
    key("hand.R", 20, (14, 0, 0))
    key("hand.L", 20, (14, 0, 0))
    # frame 26: standing, arms holding load at waist height
    key("torso", 26, (6, 0, 0))
    key("waist", 26, (3, 0, 0))
    key("pelvis", 26, loc=(0, 0, 0))
    key("legup.L", 26, (0, 0, 0))
    key("legup.R", 26, (0, 0, 0))
    key("leglo.L", 26, (0, 0, 0))
    key("leglo.R", 26, (0, 0, 0))
    key("armup.R", 26, (18, 0, 3))
    key("armup.L", 26, (18, 0, -3))
    key("armlo.R", 26, (34, 0, 0))
    key("armlo.L", 26, (34, 0, 0))
    key("hand.R", 26, (12, 0, 0))
    key("hand.L", 26, (12, 0, 0))
    return act


def clip_rakework():
    act = base_pose("rakework")
    # Rhythmic pull strokes: frame 1 push out, 15 pull in, 30 push...
    for f, phase in ((1, 0), (15, 1), (30, 0), (45, 1), (60, 0)):
        push = 1 - phase
        key("torso", f, (24 + 10 * push, 0, 0))
        key("waist", f, (10 + 5 * push, 0, 0))
        key("pelvis", f, loc=(0, 0.02 * push, -0.08))
        key("legup.L", f, (-18, 0, 0))
        key("legup.R", f, (-18, 0, 0))
        key("leglo.L", f, (20, 0, 0))
        key("leglo.R", f, (20, 0, 0))
        # right arm leads forward-down at push, pulls back to body
        key("armup.R", f, (66 * push + 30 * phase, 0, 4))
        key("armlo.R", f, (12 * push + 38 * phase, 0, 0))
        key("hand.R", f, (25 * push + 10 * phase, 0, 0))
        # left arm supports the shaft midway
        key("armup.L", f, (48 * push + 24 * phase, 0, -8))
        key("armlo.L", f, (20 * push + 34 * phase, 0, 0))
        key("hand.L", f, (22 * push + 10 * phase, 0, 0))
    return act


def clip_shovelwork():
    act = base_pose("shovelwork")
    # scoop cycle: bend+scoop (1..14), lift+twist toss (14..28), recover
    poses = [
        (1, dict(torso=(26, 0, 0), waist=(12, 0, 0), pelvis=(0.03, -0.10),
                 legup=-20, leglo=22,
                 armupR=(62, 0, 5), armloR=(10, 0, 0), handR=(30, 0, 0),
                 armupL=(52, 0, -5), armloL=(16, 0, 0), handL=(26, 0, 0))),
        (14, dict(torso=(34, 0, -6), waist=(16, 0, -4), pelvis=(0.04, -0.13),
                  legup=-26, leglo=28,
                  armupR=(70, 0, 8), armloR=(8, 0, 0), handR=(38, 0, 0),
                  armupL=(58, 0, -8), armloL=(12, 0, 0), handL=(34, 0, 0))),
        (26, dict(torso=(12, 0, 14), waist=(6, 0, 8), pelvis=(0.0, -0.03),
                  legup=-8, leglo=10,
                  armupR=(34, 0, -6), armloR=(30, 0, 0), handR=(18, 0, 0),
                  armupL=(26, 0, 10), armloL=(36, 0, 0), handL=(16, 0, 0))),
        (36, dict(torso=(22, 0, 6), waist=(10, 0, 3), pelvis=(0.02, -0.07),
                  legup=-16, leglo=18,
                  armupR=(52, 0, 2), armloR=(16, 0, 0), handR=(26, 0, 0),
                  armupL=(42, 0, -2), armloL=(24, 0, 0), handL=(22, 0, 0))),
    ]
    for f, p in poses:
        key("torso", f, p["torso"])
        key("waist", f, p["waist"])
        key("pelvis", f, loc=(0, p["pelvis"][0], p["pelvis"][1]))
        key("legup.L", f, (p["legup"], 0, 0))
        key("legup.R", f, (p["legup"], 0, 0))
        key("leglo.L", f, (p["leglo"], 0, 0))
        key("leglo.R", f, (p["leglo"], 0, 0))
        key("armup.R", f, p["armupR"])
        key("armlo.R", f, p["armloR"])
        key("hand.R", f, p["handR"])
        key("armup.L", f, p["armupL"])
        key("armlo.L", f, p["armloL"])
        key("hand.L", f, p["handL"])
    return act


def clip_throw():
    act = base_pose("throw")
    # frame1 wind-back low right, frame12 swing up-forward release, 22 follow, 30 settle
    seq = [
        (1, (30, 0, 0), (8, 0, 4), (10, 0, 0), (8, 0, -3), (10, 0, 0), (0, -0.05)),
        (12, (12, 0, -14), (40, 0, -10), (30, 0, 0), (16, 0, 4), (18, 0, 0), (0, -0.02)),
        (20, (20, 0, -8), (55, 0, -6), (12, 0, 0), (20, 0, 2), (14, 0, 0), (0, 0.0)),
        (30, (8, 0, 0), (26, 0, 2), (26, 0, 0), (14, 0, -2), (22, 0, 0), (0, 0.0)),
    ]
    for f, torso, aR, eR, aL, eL, pel in seq:
        key("torso", f, torso)
        key("waist", f, (torso[0] // 2, 0, torso[2] // 2))
        key("pelvis", f, loc=(0, pel[0], pel[1]))
        key("armup.R", f, aR)
        key("armlo.R", f, eR)
        key("hand.R", f, (18, 0, 0))
        key("armup.L", f, aL)
        key("armlo.L", f, eL)
        key("hand.L", f, (14, 0, 0))
        key("legup.L", f, (-10, 0, 0) if f < 30 else (0, 0, 0))
        key("legup.R", f, (-10, 0, 0) if f < 30 else (0, 0, 0))
        key("leglo.L", f, (12, 0, 0) if f < 30 else (0, 0, 0))
        key("leglo.R", f, (12, 0, 0) if f < 30 else (0, 0, 0))
    return act


def clip_pumpcarry():
    act = base_pose("pumpcarry")
    # Two hands forward at waist height holding the frame; gentle bob in walk
    # is handled by walk clip blend; here static hold with slight sway keys.
    for f, sway in ((1, 0), (15, 2), (30, -2), (45, 2), (60, 0)):
        key("torso", f, (12, 0, sway))
        key("waist", f, (6, 0, sway // 2))
        key("armup.R", f, (42, 0, 10 + sway))
        key("armlo.R", f, (38, 0, 0))
        key("hand.R", f, (16, 0, 0))
        key("armup.L", f, (42, 0, -10 + sway))
        key("armlo.L", f, (38, 0, 0))
        key("hand.L", f, (16, 0, 0))
        key("pelvis", f, loc=(0, 0, -0.02))
    return act


def clip_pumpplace():
    act = base_pose("pumpplace")
    # Start standing with pump (as pumpcarry), bend deep lowering, release, rise.
    seq = [
        (1, (12, 6), (42, 38), (-8, -0.02)),
        (14, (30, 12), (58, 26), (-20, -0.14)),
        (24, (44, 18), (66, 18), (-30, -0.20)),
        (30, (44, 18), (66, 18), (-30, -0.20)),  # release hold
        (40, (18, 8), (40, 30), (-10, -0.05)),
        (48, (8, 3), (20, 20), (0, 0.0)),
    ]
    for f, tr, ar, (leg, pelz) in seq:
        key("torso", f, (tr[0], 0, 0))
        key("waist", f, (tr[1], 0, 0))
        key("pelvis", f, loc=(0, 0.04, pelz))
        key("legup.L", f, (leg, 0, 0))
        key("legup.R", f, (leg, 0, 0))
        key("leglo.L", f, (-leg * 1.2, 0, 0))
        key("leglo.R", f, (-leg * 1.2, 0, 0))
        key("armup.R", f, (ar[0], 0, 10))
        key("armlo.R", f, (ar[1], 0, 0))
        key("hand.R", f, (18, 0, 0))
        key("armup.L", f, (ar[0], 0, -10))
        key("armlo.L", f, (ar[1], 0, 0))
        key("hand.L", f, (18, 0, 0))
    return act


def clip_barricade():
    act = base_pose("barricade")
    # Carry low in front, bend to set down legs, release, step back rise.
    seq = [
        (1, (16, 8), (44, 30), (-10, -0.04)),
        (14, (34, 14), (60, 20), (-22, -0.15)),
        (24, (42, 16), (64, 16), (-28, -0.19)),
        (30, (42, 16), (64, 16), (-28, -0.19)),
        (42, (14, 6), (26, 24), (-6, -0.02)),
    ]
    for f, tr, ar, (leg, pelz) in seq:
        key("torso", f, (tr[0], 0, 0))
        key("waist", f, (tr[1], 0, 0))
        key("pelvis", f, loc=(0, 0.04, pelz))
        key("legup.L", f, (leg, 0, 0))
        key("legup.R", f, (leg, 0, 0))
        key("leglo.L", f, (-leg * 1.2, 0, 0))
        key("leglo.R", f, (-leg * 1.2, 0, 0))
        key("armup.R", f, (ar[0], 0, 8))
        key("armlo.R", f, (ar[1], 0, 0))
        key("hand.R", f, (16, 0, 0))
        key("armup.L", f, (ar[0], 0, -8))
        key("armlo.L", f, (ar[1], 0, 0))
        key("hand.L", f, (16, 0, 0))
    return act


for fn in (clip_pickup, clip_rakework, clip_shovelwork, clip_throw,
           clip_pumpcarry, clip_pumpplace, clip_barricade):
    clear_action(fn.__name__.replace("clip_", ""))
    fn()
    print("AUTHORED", fn.__name__, flush=True)

arm.animation_data.action = None
bpy.context.scene.frame_set(1)
bpy.ops.export_scene.gltf(filepath=DST, export_format="GLB",
                          export_animations=True, export_frame_range=False,
                          export_apply=False)
print("EXPORTED", DST, flush=True)
