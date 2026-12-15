"""List joints and animation clips of the player character rig."""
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
    print(f"=== {name} ===")
    actor = Actor(Filename.fromOsSpecific(str(path)))
    print("anims:", actor.getAnimNames())
    paths = [n.getName() for n in actor.findAllMatches("**/+CharacterJoint")]
    print("character joints:", paths)
    allnodes = []
    def walk(node, depth=0):
        allnodes.append("  " * depth + node.getName())
        for c in node.getChildren():
            walk(c, depth + 1)
    walk(actor)
    print("\n".join(allnodes[:80]))
    actor.cleanup()
base.destroy()
