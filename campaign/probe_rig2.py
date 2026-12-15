"""Find skeleton joints by walking the actor tree and testing node types."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from direct.showbase.ShowBase import ShowBase
from direct.actor.Actor import Actor
from panda3d.core import Filename, CharacterJoint

base = ShowBase(windowType="none")
model_dir = Path(__file__).resolve().parent / "assets" / "people"
actor = Actor(Filename.fromOsSpecific(str(model_dir / "kavya" / "kavya-engineer-character.glb")))

found = []
stack = [actor]
while stack:
    node = stack.pop()
    for c in node.getChildren():
        stack.append(c)
    np = node
    joint = np.find("**/+CharacterJoint")
    if not joint.isEmpty():
        pass

hits = actor.findAllMatches("**/+Character")
print("Character nodes:", [n.getName() for n in hits])
hits2 = actor.findAllMatches("**/mixamorig*")
print("mixamo-style:", [n.getName() for n in hits2][:10])
hits3 = actor.findAllMatches("**/*hand*")
print("hand-ish:", [n.getName() for n in hits3][:20])
hits4 = actor.findAllMatches("**/*Hand*")
print("Hand-ish:", [n.getName() for n in hits4][:20])
hits5 = actor.findAllMatches("**/*up*arm*")
print("uparm-ish:", [n.getName() for n in hits5][:20])
names = set()
for n in actor.findAllMatches("**"):
    names.add(n.node().getType().getName() if hasattr(n.node(), 'getType') else "?")
print("node types:", sorted(names))
actor.cleanup()
base.destroy()
