from panda3d.core import loadPrcFileData,Filename,ClockObject
loadPrcFileData('', 'window-type offscreen\nnotify-level warning')
from direct.showbase.ShowBase import ShowBase
from direct.actor.Actor import Actor
b=ShowBase(windowType='offscreen');c=ClockObject.getGlobalClock();c.setMode(ClockObject.M_non_real_time);c.setDt(.1)
p=Actor(Filename.fromOsSpecific(r'D:\intel engineeried bengaluru\assets\people\quaternius\animated-human-character.glb'));p.reparentTo(b.render)
a=next(x for x in p.getAnimNames() if x.endswith('|Walk'));p.loop(a);ctrl=p.getAnimControl(a)
print('CTRL',a,ctrl.isPlaying(),ctrl.getFrame(),ctrl.getNumFrames())
for i in range(10): c.tick();b.taskMgr.step()
print('AFTER',ctrl.isPlaying(),ctrl.getFrame(),p.getCurrentFrame(a))
p.cleanup();b.destroy()
