"""Exercise the exported skinning and animation bundles through Panda3D Actor."""
from pathlib import Path
import json
from panda3d.core import (AmbientLight, ClockObject, DirectionalLight, Filename,
                          Vec3, Vec4, loadPrcFileData)
loadPrcFileData("", "window-type offscreen\nwin-size 1024 768\nnotify-level warning")
from direct.showbase.ShowBase import ShowBase
from direct.actor.Actor import Actor
from gameplay import MissionContact

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"evidence"/"bengaluru"/"b4"
OUT.mkdir(parents=True,exist_ok=True)
base=ShowBase(windowType="offscreen")
base.setBackgroundColor(.18,.23,.25,1)
base.render.setShaderAuto()
amb=AmbientLight("B4 character audit fill");amb.setColor(Vec4(.32,.34,.38,1))
sun=DirectionalLight("B4 character audit key");sun.setColor(Vec4(.66,.60,.51,1))
base.render.setLight(base.render.attachNewNode(amb));base.render.setLight(base.render.attachNewNode(sun))
actors=[]
specs=[("stef-character.glb",-2.5,"walk","stef"),
       ("kavya-engineer-character.glb",0.0,"walk","kavya"),
       ("animated-human-character.glb",1.4,"Walk","quaternius")]
for rel,x,walk,folder in specs:
    model=ROOT/"assets"/"people"/folder/rel
    actor=Actor(Filename.fromOsSpecific(str(model)));actor.reparentTo(base.render);actor.setPos(x,0,0)
    actor.setScale(json.loads((ROOT/"assets"/"people"/folder/"character-report.json").read_text())["runtime_scale"])
    names=actor.getAnimNames()
    assert walk in names,(rel,walk,names)
    assert actor.getJoints(),f"{rel} did not load an articulated skeleton"
    actor.loop(walk)
    control=actor.getAnimControl(walk)
    assert control and control.isPlaying(),f"{rel} walk animation did not start"
    actors.append((actor,walk,control,control.getFrame()))
clock=ClockObject.getGlobalClock();clock.setMode(ClockObject.M_non_real_time);clock.setDt(1/30)
for _ in range(12):clock.tick();base.taskMgr.step()
for actor,name,control,start in actors:
    end=control.getFrame()
    assert end!=start,(name,start,end)
    print({"actor":actor.getName(),"animation":name,"frames_moved":(start,end),"joints":len(actor.getJoints())})
contact=MissionContact.glb(base.render,"Meera","flower seller",0,1,0,
    ROOT/"assets"/"people"/"stef"/"stef-character.glb",1.0,
    {"states":{"idle":"idol","talk":"talk","work":"storetalk"}})
contact.interact("talk",.5);assert contact.state=="talk" and contact.current=="talk"
contact.interact("work",.5);assert contact.state=="work" and contact.current=="storetalk"
contact.update(.6,Vec3(3,1,0),1.0);assert contact.sheltered
contact.update(.6,Vec3(3,1,0),0.0);assert not contact.sheltered
contact.update(.1,Vec3(100,100,0),0.0);assert contact.paused
contact.update(.1,Vec3(3,1,0),0.0);assert not contact.paused and contact.current==contact.animations["idle"]
contact.actor.hide()
base.camera.setPos(0,-8.5,2.5);base.camera.lookAt(0,0,.87)
for _ in range(3):base.graphicsEngine.renderFrame()
image=base.win.getScreenshot()
assert image.write(Filename.fromOsSpecific(str(OUT/"characters-runtime.png")))
for actor,_,_,_ in actors:actor.cleanup()
contact.actor.cleanup()
base.destroy()
print({"rendered":str(OUT/"characters-runtime.png")})
