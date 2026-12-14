import argparse
from pathlib import Path
from panda3d.core import Filename,WindowProperties
from main import Game
g=Game(argparse.Namespace(verify=False));g.verify=True
props=WindowProperties();props.setSize(1600,900);g.win.requestProperties(props)
g.actors.teleport(7,-32,0);g.actors.keys['w']=True
for _ in range(90):g.actors.update(1/60,active=True,storm=0.0)
g.actors.keys['w']=False
for _ in range(6):g.graphicsEngine.renderFrame()
out=Path('evidence/bengaluru/b45_vehicles/player-trailing-view.png');out.parent.mkdir(parents=True,exist_ok=True);g.win.saveScreenshot(Filename.fromOsSpecific(str(out.resolve())))
print('CAPTURE',out,out.stat().st_size,'player-heading',g.actors.heading,'camera',g.camera.getPos(),'player',g.actors.position)
g.destroy()
