"""Enumerate joints through the Character node of each rig."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from direct.showbase.ShowBase import ShowBase
from direct.actor.Actor import Actor
from panda3d.core import Filename

base = ShowBase(windowType="none")
model_dir = Path(__file__).resolve().parent / "assets" / "people"
for name, path in (
    ("kavya", model_dir / "kavya" / "kavya-engineer-character.glb"),
    ("quaternius", model_dir / "quaternius" / "animated-human-character.glb"),
):
    actor = Actor(Filename.fromOsSpecific(str(path)))
    char_node = actor.find("**/+Character")
    joints = []
    if not char_node.isEmpty():
        char = char_node.node()
        n = char.getNumJoints()
        for i in range(n):
            joints.append(char.getJoint(i).getName())
    print(f"=== {name}: {len(joints)} joints ===")
    print(joints)
    actor.cleanup()
base.destroy()
