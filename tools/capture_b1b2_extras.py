"""Capture post-integration vehicle, NPC and aerial views from the live game."""
import argparse, time
from pathlib import Path
from panda3d.core import Filename, WindowProperties
from main import Game

OUT=Path("evidence/bengaluru/b1_b2")
g=Game(argparse.Namespace(verify=False));g.verify=True
props=WindowProperties();props.setSize(1600,900);g.win.requestProperties(props)
def advance(n=5):
    for _ in range(n):g.taskMgr.step()
def wait_result():
    start=time.monotonic()
    while not g.result:
        advance()
        if time.monotonic()-start>25:raise RuntimeError(g.error or "scene simulation timeout")
def snap(name,eye,target):
    g.camera.setPos(*eye);g.camera.lookAt(*target)
    for _ in range(4):g.graphicsEngine.renderFrame()
    path=OUT/name
    if not g.win.saveScreenshot(Filename.fromOsSpecific(str(path.resolve()))):raise RuntimeError(path)
advance(8);g.transitions.noTransitions();g.scene_time=6;g.begin();wait_result();advance(4)
snap("market-street.jpg",(7.4,-36,2.45),(7,-26,1.0))
snap("protagonist.jpg",(6.35,-30.45,1.72),(7,-32,1.56))
traffic=[item[0] for item in g.actors.traffic]
bus=traffic[0].getPos(g.render)
snap("bus-auto-traffic.jpg",(4,-27,1.8),(-2,-8,1.3))
snap("bus-close-up.jpg",(bus.x-5,bus.y-8,3.1),(bus.x,bus.y,1.4))
auto=traffic[1].getPos(g.render)
snap("auto-close-up.jpg",(auto.x+3.2,auto.y-3.6,2.5),(auto.x,auto.y,1.0))
npc=g.actors.locals[-1].root.getPos(g.render)
snap("npc-close-up.jpg",(npc.x+2.3,npc.y-2.8,2.1),(npc.x,npc.y,.95))
snap("district-aerial.jpg",(0,15,102),(0,15,0))
print("CAPTURED",[(p.name,p.stat().st_size) for p in OUT.glob("*-close-up.jpg")],(OUT/"district-aerial.jpg").stat().st_size)
g.destroy()
