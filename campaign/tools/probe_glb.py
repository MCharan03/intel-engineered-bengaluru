from panda3d.core import loadPrcFileData, Filename
loadPrcFileData("", "window-type offscreen\naudio-library-name null\nsync-video false\nnotify-level warning")
import gltf
from direct.showbase.ShowBase import ShowBase
import sys
from pathlib import Path
b=ShowBase();b.disableMouse()
model=b.loader.loadModel(Filename.fromOsSpecific(str(Path(sys.argv[1]).resolve())))
if model.isEmpty():raise RuntimeError("GLB model did not load")
model.reparentTo(b.render)
lo,hi=model.getTightBounds()
print("PANDA_GLB_OK","geom_paths",model.findAllMatches("**/+GeomNode").getNumPaths(),"bounds",tuple(lo),tuple(hi))
b.destroy()
