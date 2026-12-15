"""Test exposeJoint for hand bones on the player rig."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from direct.showbase.ShowBase import ShowBase
from direct.actor.Actor import Actor
from panda3d.core import Filename

base = ShowBase(windowType="none")
model_dir = Path(__file__).resolve().parent / "assets" / "people"
actor = Actor(Filename.fromOsSpecific(str(model_dir / "kavya" / "kavya-engineer-character.glb")))
for cand in ("hand.R", "hand.L", "armup.R", "armlo.R", "torso", "pelvis", "head"):
    try:
        node = actor.exposeJoint(None, "modelRoot", cand)
        ok = node is not None and not node.isEmpty()
        print(cand, "->", "OK" if ok else "empty")
        if ok:
            print("   pos:", node.getPos(base.render))
    except Exception as e:
        print(cand, "ERR", e)
actor.cleanup()
base.destroy()
