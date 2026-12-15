import argparse, time
from pathlib import Path
from panda3d.core import Filename, WindowProperties
import main
OUT=Path('evidence/bengaluru/b3');OUT.mkdir(parents=True,exist_ok=True)
main.settings=lambda:(1,.65)
g=main.Game(argparse.Namespace(verify=False));g.verify=True
props=WindowProperties();props.setSize(1600,900);g.win.requestProperties(props)
def advance(n=5):
    for _ in range(n):g.taskMgr.step()
def wait_result():
    start=time.monotonic()
    while not g.result:
        advance()
        if time.monotonic()-start>35:raise RuntimeError(g.error or 'science timeout')
def snap(name,eye,target):
    g.camera.setPos(*eye);g.camera.lookAt(*target)
    if name=='02-monsoon-market':g.rain.setPos(g.camera.getX(),g.camera.getY(),g.camera.getZ()-1.4)
    for _ in range(5):g.graphicsEngine.renderFrame()
    path=OUT/(name+'.png')
    if not g.win.saveScreenshot(Filename.fromOsSpecific(str(path.resolve()))):raise RuntimeError(path)
    print('CAPTURE',name,path.stat().st_size,flush=True)
advance(8);g.transitions.noTransitions();g.scene_time=6;g.begin();wait_result();advance(4)
# Dawn market street, and traffic close-ups with scene lighting enabled.
snap('01-dawn-market',(7.4,-36,2.45),(7,-26,1.0))
traffic=[item[0] for item in g.actors.traffic]
for i,label in enumerate(('bus','auto-rickshaw','sedan')):
    p=traffic[i].getPos(g.render)
    snap('04-vehicle-'+label,(p.x-4,p.y-5,p.z+2.5),(p.x,p.y,p.z+.9))
# A visible storm without changing scientific rainfall or computed depth.
g.storm=1.0
for _ in range(100):g.world.update(.05,1.0,False)
g.rain.show();g.rain.setColorScale(1,1,1,.8);g.rain.setPos(g.camera.getX(),g.camera.getY(),g.camera.getZ()-2)
g.water=main.surface(g.render,g.result['improved']['depth'],main.terrain_z)
g.water.setShaderInput('observer',g.camera.getPos(g.render));g.water.setShaderInput('quality',1.0);g.water.setShaderInput('stormIntensity',1.0)
snap('02-monsoon-market',(7.0,-13.5,2.2),(3.8,-5.4,.3))
g.rain.hide()
snap('05-floodwater-closeup',(2.8,-5.4,1.55),(4.7,-3.0,.3))
snap('06-wet-asphalt-closeup',(1.6,-25.4,1.15),(3.6,-28.2,.05))
snap('07-lake-road',(4.5,39,2.25),(18,52,.0))
# All three completed interventions are shown; science arrays remain untouched.
from story import KEYS
g.original=False;g.state.choices=[True,True,False];g.state.chapter=3;g.apply_world();g.hud();g.storm=.02
if g.rain:g.rain.hide()
if g.water:g.water.removeNode();g.water=None
for _ in range(100):g.world.update(.05,.02,True)
snap('03-restored-market',(7.4,-36,2.45),(7,-26,1.0))
g.state.choices=[True,False,False];g.apply_world();g.hud()
snap('08-restored-drainage',(4.8,-7,1.5),(4.65,-3.05,.1))
g.state.choices=[False,False,True];g.apply_world();g.hud()
snap('09-restored-retention-garden',(7.0,43,2.0),(9.2,53,.3))
g.state.choices=[False,True,False];g.apply_world();g.hud()
snap('10-restored-crossing',(0,15,4.4),(0,22,.2))
g.destroy()

