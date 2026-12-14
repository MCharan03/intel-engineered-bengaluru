from panda3d.core import loadPrcFileData, Filename
loadPrcFileData('', 'window-type offscreen\naudio-library-name null\nsync-video false\nnotify-level warning')
import gltf
from direct.showbase.ShowBase import ShowBase
from pathlib import Path
from panda3d.core import TexturePool
b=ShowBase();b.disableMouse();p=Path('assets/vehicles/blender/low-poly-city-bus_optimized.glb').resolve();m=b.loader.loadModel(Filename.fromOsSpecific(str(p)));print('BOUNDS',m.getTightBounds());m.ls()
print('ROOT',m.getState())
for n in m.findAllMatches('**/+GeomNode'):
 print('GEOM',n.getName(),'STATE',n.getState())
 tx=TexturePool.loadTexture(Filename.fromOsSpecific(str(Path('assets/vehicles/blender/low-poly-city-bus_mesh_basecolor_0.png').resolve())))
 n.setTexture(tx,100);n.setShaderOff(100);n.clearMaterial();n.setColor(1,1,1,1)
print('LOADED');b.destroy()
