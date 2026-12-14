"""Reproduce matched camera captures in each release."""
import argparse,sys,time
from pathlib import Path
from panda3d.core import Filename,WindowProperties
from main import Game
from story import SITES
out=Path('evidence/renaissance')/sys.argv[1]
out.mkdir(exist_ok=True,parents=True)
g=Game(argparse.Namespace(verify=False));g.verify=True
props=WindowProperties();props.setSize(1920,1080);g.win.requestProperties(props)
def advance(n=6):
    for _ in range(n):g.taskMgr.step()
def snap(name,eye=None,target=None):
    advance()
    if eye:
        g.camera.setPos(*eye);g.camera.lookAt(*target)
        for _ in range(3):g.graphicsEngine.renderFrame()
    assert g.win.saveScreenshot(Filename.fromOsSpecific(str((out/(name+'.jpg')).resolve())))
def ready():
    start=time.monotonic()
    while not g.result:
        advance()
        assert time.monotonic()-start<25,g.error
advance(12);g.transitions.noTransitions();g.scene_time=6;snap('opening')
g.menu();snap('menu');g.begin();ready()
snap('street',(7.4,-36,2.45),(7,-26,1.0))
snap('hero',(6.35,-30.45,1.72),(7,-32,1.56))
snap('buildings',(4,-31,3),(-10,-14,5))
snap('traffic',(4,-27,1.8),(-2,-8,1.3))
snap('trees',(1,-29,2),(7,-17,4))
for i,(x,y) in enumerate(SITES):
    g.actors.teleport(x,y-3);advance();g.use();g.scan();advance(16)
    if i==0:snap('vision')
    g.use();assert g.mode=='choice',g.mode
    if i==0:snap('nadi')
    g.number(2 if i==1 else 1)
    if g.mode=='repair':
        ready();g.scene_time=1.5;snap("repair"+str(i));g.scene_time=6;advance()
    ready()
    if i==0:
        g.storm_clock=20;g.storm=1;advance(10);snap('monsoon',(3,-9,2.3),(-1,11,1.0));snap('water',(2,-7,.7),(6,-2,.2))
if g.mode=='ending':
    g.scene_time=10;snap('ending');g.skip()
g.compare();snap('before',(4,45,2.3),(9,54,1.2))
g.compare();snap('after',(4,45,2.3),(9,54,1.2))
g.tech();snap('technology')
g.destroy()
