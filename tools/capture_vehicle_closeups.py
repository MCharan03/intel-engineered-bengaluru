from pathlib import Path
from panda3d.core import Filename,WindowProperties
from main import Game

out=Path('evidence/bengaluru/b45_vehicles');out.mkdir(parents=True,exist_ok=True)
game=Game(type('Args',(),{'verify':False})());game.verify=True
game.state.chapter=3
game.play()  # enter clear daytime free exploration and remove intro/ending UI
game.minimap.hide()
props=WindowProperties();props.setSize(1600,900);game.win.requestProperties(props)
def advance(frames=18):
 for _ in range(frames):game.actors.update(1/60,active=True,storm=0.0)
def snap(name,eye,target):
 game.camera.setPos(*eye);game.camera.lookAt(*target)
 for _ in range(6):game.graphicsEngine.renderFrame()
 path=out/(name+'.png')
 if not game.win.saveScreenshot(Filename.fromOsSpecific(str(path.resolve()))):raise RuntimeError(path)
 print('CAPTURE',path,path.stat().st_size,flush=True)
advance()
for index,name in enumerate(('bus','auto','sedan')):
 car=game.actors.traffic[index][0];p=car.getPos(game.render)
 if name=='bus':
  snap('vehicle-bus-front-three-quarter',(p.x+6.8,p.y+10.5,p.z+4.2),(p.x,p.y,p.z+1.25))
  snap('vehicle-bus-side',(p.x+10.0,p.y-1.0,p.z+3.0),(p.x,p.y,p.z+1.2))
 elif name=='auto':
  snap('vehicle-auto-front-three-quarter',(p.x+4.0,p.y-5.8,p.z+3.0),(p.x,p.y,p.z+.9))
  snap('vehicle-auto-side',(p.x+4.2,p.y-1.0,p.z+1.9),(p.x,p.y,p.z+.85))
 elif name=='sedan':
  snap('vehicle-sedan-front-three-quarter',(p.x+4.0,p.y+5.3,p.z+2.7),(p.x,p.y,p.z+.75))
  snap('vehicle-sedan-side',(p.x+5.5,p.y-1.0,p.z+2.2),(p.x,p.y,p.z+.72))
# Scooter has a cross-street heading; frame both wheels and body.
scooter=game.actors.parked_vehicles[0];p=scooter.getPos(game.render)
snap('vehicle-scooter-side',(p.x+4.0,p.y-2.5,p.z+2.0),(p.x,p.y,p.z+.75))
# Player is centered while walking forward with the gameplay trailing camera.
game.actors.teleport(7,-32,0);game.actors.keys['w']=True;advance(75);game.actors.keys['w']=False
p=game.actors.position
snap('protagonist-trailing-gameplay',(p.x+.45,p.y-4.3,p.z+2.55),(p.x,p.y+.18,p.z+1.0))
# One field contact, under the identical daylight/world lighting.
contact=game.actors.contacts[2];q=contact.root.getPos(game.render)
snap('contact-leela-daylight',(q.x+1.9,q.y+1.6,q.z+1.75),(q.x,q.y,q.z+1.0))
game.destroy()
