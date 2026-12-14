"""Visible-window acceptance replay. Walks between field contacts using the game's movement input."""
import json
import math
import os
from pathlib import Path
import time
import numpy as np
from panda3d.core import Filename
from story import COST, Story, SITES

class Replay:
    def __init__(self,game):
        self.g=game;self.out=Path("evidence/renaissance/replay");self.out.mkdir(exist_ok=True,parents=True)
        self.b4out=Path("evidence/bengaluru/b4");self.b4out.mkdir(exist_ok=True,parents=True)
        self.started=time.perf_counter();self.last=self.started
        self.phase=0;self.part=0;self.samples=[];self.rss=[];self.cpu=[]
        self.record_dir=self.out/"record-frames";self.record_dir.mkdir(exist_ok=True)
        self.next_image=0;self.clip_start=self.started;self.clip_end=self.started;self.recording=False;self.record_frames=[]
        self.work_shots=set();self.ending_shots=set()
        self.pending_scan_capture=None
        self.external_capture=os.environ.get("B5_EXTERNAL_CAPTURE")=="1"
        self.choices=[value.strip().lower() in ("1","true","yes","fund")
                      for value in os.environ.get("B4_REPLAY_CHOICES","1,0,1").split(",")]
        if len(self.choices)!=3:raise ValueError("B4_REPLAY_CHOICES must provide three funding choices")
        self.steps=[];self.g.proc.cpu_percent();self.walk=None
    def capture(self,name):
        self.g.graphicsEngine.renderFrame()
        assert self.g.win.saveScreenshot(Filename.fromOsSpecific(str(self.out.resolve()/(name+".png"))))
        assert self.g.win.saveScreenshot(Filename.fromOsSpecific(str(self.b4out.resolve()/(name+".png"))))
    def step(self,txt):
        self.steps.append(txt);print("QA",txt,flush=True);self.last=time.perf_counter()
    def tick(self,task):
        try:return self.run(task)
        except BaseException as e:
            if isinstance(e,SystemExit):raise
            import traceback
            (self.out/"failure.txt").write_text(traceback.format_exc())
            traceback.print_exc();os._exit(2)
    def run(self,task):
        g=self.g;now=time.perf_counter();elapsed=now-self.last
        if (not self.external_capture and self.recording and now<self.clip_end and now>=self.next_image):
            frame=self.record_dir/f"frame{len(self.record_frames):05d}.jpg"
            g.graphicsEngine.renderFrame();g.win.saveScreenshot(Filename.fromOsSpecific(str(frame.resolve())))
            self.record_frames.append((frame.name,now));self.next_image=now+(1/30)
        if now-self.started>300:raise TimeoutError((self.phase,self.part,g.error))
        if g.mode=="repair":
            site=g.state.chapter-1
            if g.scene_time>2.0 and site not in self.work_shots:
                self.capture(("drainage-clearing","crossing-retrofit","retention-garden-work")[site]);self.work_shots.add(site)
            return task.cont
        if g.mode=="ending":
            shot=g.shot
            if g.scene_time>.45 and shot not in self.ending_shots:
                names=("two-futures-original","two-futures-funded","before-after-transformation","final-mission-completion")
                self.capture(names[max(0,min(3,shot))]);self.ending_shots.add(shot)
            return task.cont
        if self.pending_scan_capture and g.mode=="play":
            self.capture(self.pending_scan_capture);self.pending_scan_capture=None
        if self.phase==0 and g.mode=="menu" and g.scene_time>39:
            self.capture("01-menu");g.skip();g.number(1);g.actors.pitch=9
            self.walk=tuple(g.actors.position);g.messenger.send("w")
            self.recording=True;self.clip_start=now;self.clip_end=now+45;self.next_image=now
            self.step("Launched visible Intel window and started a new story");self.phase=1
        elif self.phase==1 and self.part==0 and elapsed>2 and math.dist(self.walk,tuple(g.actors.position))>.15:
            g.messenger.send("w-up")
            dist=math.dist(self.walk,tuple(g.actors.position));assert dist>.15,dist
            self.capture("protagonist-walking");self.step(f"Keyboard movement {dist:.2f} metres")
            g.actors.camera_distance=2.55;self.part=1;self.last=now
        elif self.phase==1 and self.part==1 and elapsed>.55:
            self.capture("protagonist-closeup");g.actors.camera_distance=4.25
            g.messenger.send("shift");g.messenger.send("w");self.part=2;self.last=now
        elif self.phase==1 and self.part==2 and elapsed>1.05:
            g.messenger.send("w-up");g.messenger.send("shift-up")
            self.capture("protagonist-running");self.phase=2;self.part=0;self.last=now
        elif self.phase==2 and elapsed>2.7 and g.result and g.candidate:
            c=g.state.chapter
            if self.part==0:
                x,y=SITES[c];pos=g.actors.position
                if math.hypot(x-pos.x,y-pos.y)>4.4:
                    # Use the clear central carriageway en route, then approach the kerb.
                    tx=2.9 if abs(y-pos.y)>5 else x
                    ty=y
                    g.actors.heading=math.degrees(math.atan2(pos.x-tx,ty-pos.y))
                    g.messenger.send("shift");g.messenger.send("w")
                    return task.cont
                g.messenger.send("shift-up");g.messenger.send("w-up")
                g.use();assert g.state.stage==1
                self.capture(("npc-conversation","npc-conversation-crossing","npc-conversation-lake")[c])
                g.scan();assert g.state.stage==2
                self.pending_scan_capture=("nadi-engineering-vision","nadi-crossing-analysis","nadi-lake-analysis")[c]
                self.step(f"Spoke to contact and scanned site {c+1}");self.part=1
            elif self.part==1:
                g.use();assert g.mode=="choice";self.part=2;self.step("Viewed paired model and simulation estimates")
            elif self.part==2:
                self.capture(f"03-analysis-{c+1}");g.number(1 if self.choices[c] else 2)
                assert g.state.chapter==c+1
                self.step("Recorded intervention choice");self.part=0
                if c==0:self.phase=3
                elif c==2:self.phase=4
        elif self.phase==3 and g.storm_clock>5 and g.result:
            self.capture("04-monsoon");self.step("Storm and persistent inlet intervention");self.phase=2
        elif self.phase==4 and elapsed>2 and g.result:
            g.compare();assert g.original
            self.step("Original future");self.phase=5
        elif self.phase==5 and elapsed>1:
            self.capture("05-original");g.compare();assert not g.original;self.step("Restored future");self.phase=6
        elif self.phase==6 and elapsed>1:
            self.capture("06-restored");g.tech();assert g.mode=="tech"
            self.step("Opened Intel Technology Centre");self.phase=7
        elif self.phase==7 and elapsed>1:
            self.capture("07-technology");g.escape()
            path=self.out/"replay-save.json";g.state.write(path)
            restored=Story.read(path)
            expected_budget=80-sum(COST[i] for i,fund in enumerate(self.choices) if fund)
            assert restored and restored.choices==self.choices and restored.budget==expected_budget
            g.actors.teleport(7,-25);self.step("Reloaded validated mission state and budget");self.phase=8
            self.sample_time=now;self.last_frame=now
            times=self.record_frames
            if times:
                self.record_dir.joinpath("timing.txt").write_text("".join(
                    "file '"+name+"'\nduration "+str(times[i+1][1]-stamp)+"\n"
                    for i,(name,stamp) in enumerate(times[:-1]))+"file '"+times[-1][0]+"'\n")
            (self.out/"events.json").write_text(json.dumps(self.steps,indent=2))
            g.userExit()
            return task.done
        return task.cont

