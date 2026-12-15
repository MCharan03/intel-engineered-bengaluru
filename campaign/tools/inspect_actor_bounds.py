from pathlib import Path
from panda3d.core import loadPrcFileData,Filename
loadPrcFileData('','window-type offscreen\nnotify-level warning')
from direct.showbase.ShowBase import ShowBase
from direct.actor.Actor import Actor
b=ShowBase(windowType='offscreen')
root=Path(r'D:\intel engineeried bengaluru\assets\people')
for rel in ['stef/stef-character.glb','quaternius/animated-human-character.glb']:
 a=Actor(Filename.fromOsSpecific(str(root/rel)));print(rel,a.getTightBounds(),a.getScale());a.cleanup()
b.destroy()
