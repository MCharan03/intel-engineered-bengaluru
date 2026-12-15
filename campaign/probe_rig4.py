"""Probe candidate joint names on both rigs."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from direct.showbase.ShowBase import ShowBase
from direct.actor.Actor import Actor
from panda3d.core import Filename

base = ShowBase(windowType="none")
model_dir = Path(__file__).resolve().parent / "assets" / "people"
candidates = [
    "mixamorig:RightHand", "RightHand", "Hand_R", "hand_r", "DEF-hand_r",
    "mixamorig:LeftHand", "LeftHand", "Hand_L", "hand_l", "DEF-hand_l",
    "mixamorig:Hips", "Hips", "pelvis", "Pelvis", "DEF-hips",
    "mixamorig:Spine", "Spine", "spine",
    "mixamorig:Head", "Head", "head",
    "mixamorig:LeftArm", "LeftArm", "mixamorig:RightArm", "RightArm",
    "mixamorig:LeftForeArm", "LeftForeArm", "mixamorig:RightForeArm", "RightForeArm",
    "mixamorig:LeftUpLeg", "LeftUpLeg", "mixamorig:RightUpLeg", "RightUpLeg",
    "mixamorig:LeftLeg", "LeftLeg", "mixamorig:RightLeg", "RightLeg",
    "mixamorig:LeftFoot", "LeftFoot", "mixamorig:RightFoot", "RightFoot",
]
for name, path in (
    ("kavya", model_dir / "kavya" / "kavya-engineer-character.glb"),
    ("quaternius", model_dir / "quaternius" / "animated-human-character.glb"),
):
    actor = Actor(Filename.fromOsSpecific(str(path)))
    hit = []
    for cand in candidates:
        node = actor.findJoint(cand) if hasattr(actor, "findJoint") else None
        if node is not None and not node.isEmpty():
            hit.append(cand)
    print(f"=== {name}: {hit}")
    actor.cleanup()
base.destroy()
