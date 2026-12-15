import cinema
"""INTEL Engineered BENGALURU. Windows desktop game entry point."""
import argparse
import gc
import json
import math
import os
from pathlib import Path
import platform
import statistics
import time
from concurrent.futures import ThreadPoolExecutor
from collections import deque
import numpy as np
import psutil
import gltf  # noqa: F401 - registers the Panda3D glTF/GLB model loader
from panda3d.core import (AmbientLight, DirectionalLight, Fog, LineSegs, Point2, Point3,
    TextNode, TransparencyAttrib, WindowProperties, loadPrcFileData, getModelPath, Filename)
from direct.gui.OnscreenImage import OnscreenImage
from direct.showbase.ShowBase import ShowBase
from story import Story,SAVE,SITES,KEYS,COST,WORKS,PEOPLE,TITLES,LINES
from interface import Interface,MINT,GOLD
from water import surface
from terrain_field import terrain_z

ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
getModelPath().prependDirectory(Filename.fromOsSpecific(str(ROOT)))
SETTINGS=SAVE.with_name("settings.json")
SIZES=[(1280,720),(1600,900),(1920,1080)]
PRESETS=["Intel Performance","Intel Balanced","Intel Cinematic"]
QUALITY_SHADOWS=(1024,1536,2048)
QUALITY_RAIN_COUNTS=(600,1350,2100)
QUALITY_FAR_CLIPS=(310,330,355)

def settings():
    try:
        d=json.loads(SETTINGS.read_text())
        return max(0,min(2,int(d["quality"]))),max(0,min(1,float(d["volume"])))
    except (OSError,ValueError,KeyError,TypeError):return 0,.65

class Game(ShowBase):
    def __init__(self,args):
        self.quality,self.volume=settings()
        if args.verify:self.quality=0
        w,h=SIZES[self.quality]
        loadPrcFileData("",f"window-title INTEL Engineered BENGALURU\nwin-size {w} {h}\nsync-video true\nframebuffer-srgb true\ntextures-power-2 none\naudio-library-name p3openal_audio\nnotify-level warning")
        super().__init__()
        self.disableMouse()
        self.adapter=self.win.getGsg().getDriverRenderer()
        if "intel" not in self.adapter.lower():
            raise RuntimeError(f"Intel graphics required. Active adapter: {self.adapter}. Select Power saving for runtime/python.exe in Windows Graphics Settings.")
        from world import World
        from gameplay import Gameplay
        self.world=World(self.render)
        self.sun_path=self.world.root.find("**/eastern sun")
        from panda3d.core import RenderState, DepthOffsetAttrib, CullFaceAttrib
        self.world.sun.setShadowCaster(True,1536,1536)
        self.world.sun.setInitialState(RenderState.make(
            DepthOffsetAttrib.make(-4),CullFaceAttrib.make(CullFaceAttrib.MCullCounterClockwise),100))
        self.world.sun.getLens().setFilmSize(58,58)
        self.world.sun.getLens().setNearFar(1,155)
        self.render.setShaderAuto()
        self.world.sky.setShaderOff()
        self.shadow_anchor=None
        # Register local game audio before Gameplay is built so traffic and
        # contact systems can share one capped mixer through ``base.mixer``.
        from audio import Mixer
        self.mixer=Mixer(master=self.volume,source_cap=12)
        self.radio={f.stem:self.loader.loadSfx(str(f.relative_to(ROOT)).replace(os.sep,"/")) for f in (ROOT/"assets/radio").glob("*.wav")}
        for name,sound in self.radio.items():self.mixer.add("voice:"+name,sound,"Dialogue")
        self.fx={name:self.loader.loadSfx("assets/street_audio/"+name+".wav") for name in ("thunder","works","runoff")}
        for name,category,loop in (("vehicle_engine","Environment",True),("vehicle_horn","SFX",False),
                                   ("scanner","SFX",False),("ui_tick","SFX",False),
                                   ("mission_complete","SFX",False)):
            path=ROOT/"assets/street_audio"/(name+".wav")
            if path.exists():self.mixer.add(name,self.loader.loadSfx(str(path.relative_to(ROOT)).replace(os.sep,"/")),category,loop=loop,max_distance=55)
        self.mixer.set_volumes(master=self.volume,music=self.volume*.6,environment=self.volume,
                               sfx=self.volume,dialogue=self.volume)
        self.actors=Gameplay(self,self.world)
        self.actors.water_depth_provider=self._water_depth_at
        self.actors.sensitivity(.155)
        self.actors.set_volume(environment=self.volume,music=self.volume*.6,dialogue=self.volume)
        self.camLens.setNearFar(.12,340);self.camLens.setFov(69)
        self.ui=Interface(self)
        self.fx["runoff"].setLoop(True);self.fx["runoff"].setVolume(0);self.fx["runoff"].play()
        from navigation import DistrictNavigation
        from minimap import DistrictMap,MinimapOverlay
        self.navigation=DistrictNavigation(self.world,cell_size=.75)
        self.district_map=DistrictMap(self.world,self.navigation,size=256)
        self.minimap=MinimapOverlay(self.aspect2d,self.district_map,heading_up=True)
        self.minimap.hide()
        self._map_clock=0.0;self._map_markers=tuple((x,y,str(i+1)) for i,(x,y) in enumerate(SITES))
        self.full_map_image=None;self.full_map_markers=[];self.map_controller=None
        self.last_voice=None;self.intro_voice=False
        from winreg import OpenKey, QueryValueEx, HKEY_LOCAL_MACHINE
        with OpenKey(HKEY_LOCAL_MACHINE,r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as cpu:
            self.cpu=QueryValueEx(cpu,"ProcessorNameString")[0].strip()
        self.pool=ThreadPoolExecutor(max_workers=1)
        self.scene_time=0;self.frames=deque(maxlen=600);self.proc=psutil.Process()
        self.state=Story();self.mode="";self.vision=False;self.original=False;self.future_view=False;self.message=""
        self.water=None;self.result=None;self.candidate=None;self.job=None;self.error="";self.tech_centre=None
        self.device="CPU";self.rain_mm=180;self.req=0;self.timer=0;self.storm=0;self.epoch=-1;self.storm_clock=0
        self.verify=args.verify;self.boot=time.perf_counter()
        self.ring=cinema.survey_ring(self);self.shot=-1;self.scan_age=0
        self.marker=self.make_marker()
        self.scan_root=self.render.attachNewNode("engineering vision")
        self.scan_text=TextNode("probe reading");self.scan_text.setAlign(TextNode.ACenter)
        self.scan_text.setTextColor(.70,1,.87,1);self.scan_text.setCardColor(.025,.09,.10,.94)
        self.scan_text.setCardAsMargin(.4,.4,.2,.24)
        self.probe=self.scan_root.attachNewNode(self.scan_text)
        self.probe.setScale(.31);self.probe.setBillboardPointEye();self.probe.setLightOff()
        self.apply_quality()
        self.opening()
        for key,func in [("enter",self.enter),("space",self.skip),("e",self.use),("v",self.scan),
            ("tab",self.tech),("m",self.map_view),("escape",self.escape),("1",lambda:self.number(1)),
            ("2",lambda:self.number(2)),("3",lambda:self.number(3)),("4",lambda:self.number(4)),
            ("b",self.compare),("r",self.restart_mission),("f5",self.save),
            ("5",lambda:self.lab("5")),("6",lambda:self.lab("6")),("7",lambda:self.lab("7")),
            ("8",lambda:self.lab("8")),("9",lambda:self.lab("9")),("0",lambda:self.lab("0")),
            ("j",lambda:self.lab("j")),("i",lambda:self.lab("i")),("l",lambda:self.lab("l")),
            ("n",lambda:self.lab("n"))]:
            self.accept(key,func)
        self.accept("wheel_up",self.map_zoom,[1.2]);self.accept("wheel_down",self.map_zoom,[.83])
        for key,delta in (("arrow_left",(-5,0)),("arrow_right",(5,0)),("arrow_up",(0,5)),("arrow_down",(0,-5))):
            self.accept(key,self.map_pan,[*delta])
        self.taskMgr.add(self.tick,"district runtime",sort=20)
        if args.verify:
            from verify_game import Replay
            self.replay=Replay(self)
            self.taskMgr.add(self.replay.tick,"record traversal",sort=55)
        # The scene, actors and UI are long-lived. Freeze them after setup so
        # cyclic GC does not rescan the large static graph during each frame.
        gc.freeze()
    def _water_depth_at(self,x,y):
        """Interpolated authoritative depth from the current solver field."""
        result=getattr(self,"result",None)
        if not result:return 0.0
        key="baseline" if getattr(self,"original",False) else "improved"
        field=result.get(key,{}).get("depth")
        if not field:return 0.0
        try:
            from terrain_field import X0,Y0,DX,DY
            fx=(float(x)-X0)/DX-.5;fy=(float(y)-Y0)/DY-.5
            fx=max(0.0,min(len(field[0])-1,fx));fy=max(0.0,min(len(field)-1,fy))
            x0=int(fx);y0=int(fy);x1=min(len(field[0])-1,x0+1);y1=min(len(field)-1,y0+1)
            tx=fx-x0;ty=fy-y0
            top=field[y0][x0]*(1-tx)+field[y0][x1]*tx
            bottom=field[y1][x0]*(1-tx)+field[y1][x1]*tx
            return max(0.0,float(top*(1-ty)+bottom*ty))
        except Exception:
            return 0.0

    def voice(self,name):
        if self.last_voice:self.mixer.stop("voice:"+self.last_voice)
        self.last_voice=name if name in self.radio else None
        if self.last_voice:self.mixer.play("voice:"+name)
    def set_audio_volume(self):
        self.mixer.set_volumes(master=self.volume,music=self.volume*.6,
                               environment=self.volume,sfx=self.volume,dialogue=self.volume)
        self.actors.set_volume(environment=self.volume,music=self.volume*.6,dialogue=self.volume)
    def make_marker(self):
        ls=LineSegs();ls.setThickness(2);ls.setColor(.55,1,.81,1)
        for i in range(33):
            a=i*math.pi/16;p=(math.cos(a)*.7,math.sin(a)*.7,.15)
            (ls.moveTo if i==0 else ls.drawTo)(*p)
        ls.moveTo(0,0,2.1);ls.drawTo(.22,0,2.45);ls.drawTo(0,0,2.8);ls.drawTo(-.22,0,2.45);ls.drawTo(0,0,2.1)
        node=self.render.attachNewNode(ls.create());node.setLightOff();return node
    def apply_quality(self):
        size=QUALITY_SHADOWS[self.quality]
        self.world.sun.setShadowCaster(True,size,size)
        if hasattr(self,"rain"):self.rain.removeNode()
        self.rain=self.make_rain()
        self.camLens.setFar(QUALITY_FAR_CLIPS[self.quality])
    def make_rain(self):
        rng=np.random.default_rng(31);ls=LineSegs();ls.setColor(.31,.42,.47,.68);ls.setThickness(1.35)
        for x,y,z in rng.uniform([-11,-9,0],[11,16,13],(QUALITY_RAIN_COUNTS[self.quality],3)):
            length=rng.uniform(.30,.68);wind=rng.uniform(.07,.18)
            ls.moveTo(x,y,z);ls.drawTo(x-wind,y-.03,z-length)
        node=self.render.attachNewNode(ls.create());node.setLightOff();node.setTransparency(True);return node
    def opening(self):
        self.mode="intro";self.scene_time=0;self.ui.reset()
        self.ui.panel(-2,1,4,.11);self.ui.panel(-2,-.74,4,.27,(.015,.032,.041,.82))
        self.ui.label("title","INTEL Engineered BENGALURU",-1.56,-.846,.075,bold=True)
        self.ui.label("tag","Engineer the city. Change its future.",-1.55,-.927,.045,MINT)
        self.ui.label("skip","SPACE   Skip",1.15,-.91,.037)
        self.ui.label("radio","",-1.55,.923,.045)
        self.transitions.fadeIn(1.6)
    def menu(self):
        self.mode="menu";self.ui.reset();u=self.ui
        self.camera.setPos(-3,-24,3.1);self.camera.lookAt(5,-3,2.6)
        u.panel(-1.78,1,1.70,2,(.012,.042,.048,.87));u.panel(-1.54,.81,.18,.012,MINT);u.label("brand","REGENESIS    /    LAKE ROAD",-1.54,.69,.046,MINT,True)
        u.label("city","Bengaluru",-1.56,.38,.17,bold=True)
        u.label("name","INTEL Engineered BENGALURU",-1.54,.22,.059)
        u.label("tag","Engineer the city. Change its future.",-1.54,.10,.047)
        u.label("new","1     New story",-1.54,-.18,.061,MINT,True)
        u.label("resume","2     Continue story" if Story.read() else "2     No saved story",-1.54,-.33,.052)
        u.label("settings","3     Settings",-1.54,-.47,.052)
        u.label("exit","4     Exit",-1.54,-.61,.052)
    def begin(self,old=False):
        s=Story.read() if old else Story()
        if s is None:return
        self.state=s;self.original=False;self.future_view=False;self.storm_clock=0;self.vision=s.stage==2
        self.actors.teleport(*s.position);self.voice("arrival")
        self.apply_world();self.request_science();self.play("NADI  /  Welcome home, engineer. The field team is waiting.")
    def apply_world(self):
        for key,site in zip(KEYS,["drain","signal","lake"]):
            self.world.transform(site,key in self.state.actions and not self.original)
    def request_science(self):
        from science import compare
        actions=tuple(self.state.actions);rain=self.rain_mm;c=self.state.chapter;device=self.device
        self.req+=1
        if self.water:self.water.removeNode();self.water=None
        if self.job:self.job.cancel()
        def run():
            now=compare(actions,rain,device)
            next_result=compare((*actions,KEYS[c]),rain,device) if c<3 else None
            return now,next_result
        self.job=self.pool.submit(run);self.candidate=None;self.result=None;self.error=""
    def poll(self):
        if not self.job or not self.job.done():return
        try:self.result,self.candidate=self.job.result()
        except Exception as e:
            self.error=f"{type(e).__name__}: {e}"
            print(self.error,flush=True)
            if self.device!="CPU":
                self.device="CPU";self.request_science()
                self.message="NADI  /  GPU unavailable. Retrying on Intel CPU.";self.timer=8
                return
        self.job=None;self.epoch=-1;self.storm_clock=0
        if self.mode=="tech" and self.tech_centre and self.tech_centre.open:self.tech_centre.draw()
    def save(self):
        if self.verify or self.mode in ("menu","intro"):return
        self.state.position=list(tuple(self.actors.position)[:2]);self.state.write()
    def play(self,msg=""):
        self.mode="play";self.message=msg;self.timer=9;u=self.ui;u.reset()
        self.minimap.show()
        u.panel(-1.74,.94,1.16,.22,(.016,.041,.05,.8));u.panel(-1.74,.94,.012,.22,MINT)
        u.label("chapter","",-1.68,.865,.041,MINT,True)
        u.label("obj","",-1.68,.765,.054,bold=True)
        u.panel(.93,.95,.85,.135)
        u.label("status","",1.00,.865,.037,GOLD,True)
        u.label("prompt","",.20,-.87,.036,GOLD,True,wrap=40)
        self.vision_card=u.panel(-1.74,.60,1.28,.88,(.018,.058,.069,1))
        self.vision_card.hide()
        u.label("vision_title","",-1.68,.50,.046,MINT,True).hide()
        u.label("vision_body","",-1.68,.38,.038,wrap=34).hide()
        if msg:
            if " / " in msg:
                speaker,line=msg.split(" / ",1)
            else:
                speaker,line="NADI",msg
            cinema.temporary_subtitle(self,speaker.strip(),line.strip())
        else:
            cinema.clear_subtitle(self)
        self.hud()
    def hud(self):
        c=self.state.chapter;s=self.state.stage
        self.ui.change("status",f"{self.state.budget} CR    /    "+["DAWN","MONSOON","AFTER RAIN","RESTORED"][c])
        self.ui.change("chapter",TITLES[c].upper() if c<3 else "TWO FUTURES")
        objectives=["Meet the local field contact","Inspect the infrastructure","Review NADI's site analysis","Authorize or defer the works"]
        self.ui.change("obj",(objectives[s] if c<3 else "Explore the district"))
        if c<3:
            x,y=SITES[c];p=self.actors.position;distance=math.hypot(p.x-x,p.y-y)
            self.marker.setPos(x,y,self.world.ground_z(x,y))
            action=["E   Talk with "+PEOPLE[c],"V   Scan the infrastructure","E   Review NADI analysis" if self.vision else "V   Resume scan","E   Review intervention options"][s]
            direction=("N" if y>p.y else "S")+("E" if x>p.x else "W")
            prompt=action if distance<5 else f"{['Inlet','Crossing','Lake steps'][c]}   /   {direction}   {distance:.0f} m"
        else:prompt="B   Compare futures     /     TAB   Intel Technology Centre"
        if self.vision and self.result and c<3:
            from science import cell_at
            row,col=cell_at(*SITES[c]);d=self.result['improved']['depth'][row][col]
            prompt+=f"     /     SIM   {d*100:.1f} cm"
        self.ui.change("prompt",prompt)
        self.show_vision_info()
        self._map_clock+=globalClock.getDt()
        if self._map_clock>=.12:
            self._map_clock=0.0
            route=()
            if c<3:route=self.navigation.update((self.actors.position.x,self.actors.position.y),SITES[c])
            self.minimap.update((self.actors.position.x,self.actors.position.y),heading=self.actors.heading,
                                route=route,markers=self._map_markers)
    def show_vision_info(self):
        """Engineering Vision readout: works, cost, solver pair and limits."""
        card=getattr(self,"vision_card",None)
        if card is None:return
        c=self.state.chapter
        on=self.mode=="play" and self.vision and c<3 and bool(self.result)
        title=self.ui.labels.get("vision_title");body=self.ui.labels.get("vision_body")
        if title is None or body is None:return
        if not on:
            card.hide();title.hide();body.hide();return
        from science import cell_at
        row,col=cell_at(*SITES[c])
        before=self.result["improved"]["depth"][row][col]
        after=before
        if self.candidate:after=self.candidate["improved"]["depth"][row][col]
        model=self.result["forecast"]["depth"][row][col]
        names=("Market drain / grate","Pedestrian crossing","Lake edge / retention area")
        card.show();title.show();title.setText(names[c])
        body.show();body.setText(
            f"{WORKS[c]}\n{COST[c]} credits  /  {self.state.budget} available\n\n"
            f"Solver at site   {100*before:.1f} -> {100*after:.1f} cm\n"
            f"OpenVINO estimate   {100*model:.1f} cm\n{self.rain_mm} mm storm\n\n"
            "1 Fund    2 Defer\n\nSynthetic estimate. Not a field reading.")

    def visibility(self):
        """Single visibility policy for every screen state.

        Exploration keeps the map. Engineering Vision, analysis, pauses,
        cameras and the technology centre hide it. The interaction prompt gives
        way to a live subtitle so the two never fight for the same space.
        """
        from interface import hud_policy
        box=getattr(self,"subtitle_box",None)
        allowed=hud_policy(self.mode,self.vision,bool(box and box.visible))
        actors=getattr(self,"actors",None)
        if actors is not None:
            if self.mode!="play" or not (box and box.visible):
                actors.dialogue_focus=None
        self.minimap.setVisible(allowed["minimap"])
        prompt=self.ui.labels.get("prompt")
        if prompt is not None:
            prompt.show() if allowed["prompt"] else prompt.hide()
        if not allowed["subtitle"] and box:box.clear()

    def near(self):
        return self.state.chapter<3 and math.dist(tuple(tuple(self.actors.position)[:2]),SITES[self.state.chapter])<5
    def scan(self):
        if self.mode!="play":return
        self.mixer.play("scanner",position=self.actors.position)
        self.future_view=False;self.original=False;self.apply_world()
        self.scan_age=0;self.vision=not self.vision
        if self.vision:
            cinema.clear_subtitle(self)
            if self.state.chapter<3:
                x,y=SITES[self.state.chapter];p=self.actors.position
                self.actors.heading=math.degrees(math.atan2(p.x-x,y-p.y));self.actors.pitch=16
        if self.vision and self.near() and self.state.stage==1:
            c=self.state.chapter
            self.actors.contacts[c].interact("work",3.5)
            self.state.stage=2;self.message=["NADI  /  Market inlet and grate. Comparing the blockage with the drainage scenario.","NADI  /  Pedestrian crossing and road. Comparing the retrofit in the same storm.","NADI  /  Lake edge and retention area. Comparing storage in the same storm."][c];self.timer=8;self.save()
        self.epoch=-1
    def use(self):
        if self.mode!="play":return
        if math.dist(tuple(tuple(self.actors.position)[:2]),(-16,-22))<5:self.tech();return
        if not self.near():return
        c=self.state.chapter
        if self.state.stage==0:
            self.actors.contacts[c].interact("talk",4.0)
            self.voice(["inlet","crossing","garden"][c]);self.state.stage=1;self.vision=False
            line=LINES[c]
            if c==1 and "drain" in self.state.actions:line="The inlet is flowing again. The crossing still floods at storm peak; help me mark a safer route."
            if c==2 and "road" in self.state.actions:line="The raised crossing is open. Along this bank, we can retain runoff without claiming the lake is flood-proof."
            contact=self.actors.contacts[c].root.getPos(self.render)
            self.actors.dialogue_focus=(contact.x,contact.y,contact.z)
            self.play(PEOPLE[c]+"  /  "+line);self.save()
        elif self.state.stage==2 and self.vision:
            if not self.result:
                self.play(self.error or "NADI  /  Local inference running. Inspect again in a moment.");return
            self.state.stage=3;self.save();self.analysis()
        elif self.state.stage==3:self.analysis()
    def sheet(self,mode,kicker,title,body,footer):
        self.mode=mode;u=self.ui;u.reset();u.panel(-1.78,1,2.90,2)
        u.label("k",kicker,-1.55,.77,.048,MINT,True)
        u.label("t",title,-1.56,.53,.094,bold=True)
        u.label("body",body,-1.54,.32,.052,wrap=48)
        u.label("actions",footer,-1.54,-.84,.045,GOLD,True,wrap=55)
    def analysis(self):
        c=self.state.chapter
        if not self.result or not self.candidate:
            self.play(self.error or "NADI  /  Computing scenarios. Try again shortly.");return
        from science import cell_at
        r,k=cell_at(*SITES[c])
        a=self.result;b=self.candidate
        d=a["improved"]["depth"][r][k];after=b["improved"]["depth"][r][k]
        f=b["forecast"]
        body=(f"{WORKS[c]}   /   {COST[c]} works credits\nAvailable budget   {self.state.budget}\n\n"
              f"Local simulated depth   {100*d:.1f} → {100*after:.1f} cm\n"
              f"NADI model estimate after works   {100*f['depth'][r][k]:.1f} cm\n"
              f"Storm total   {self.rain_mm} mm\n\nSynthetic district. The model estimates simulator output. Local benefit varies by site.")
        self.mode="choice";u=self.ui;u.reset()
        u.panel(-1.73,.86,1.61,1.71,(.018,.058,.069,1.0))
        u.panel(-1.73,.86,.014,1.71,MINT)
        u.label("k","NADI     /     ENGINEERING VISION",-1.62,.72,.044,MINT,True)
        u.label("t",WORKS[c],-1.62,.54,.067,bold=True)
        u.label("body",f"{COST[c]} credits    /    {self.state.budget} available\n\n{self.rain_mm} mm storm    /    local depth\nSolver at site   {100*d:.1f} → {100*after:.1f} cm\nOpenVINO estimate   {100*f['depth'][r][k]:.1f} cm\n\n"+["Remove the visible grate blockage and restore flow.","Build the proposed raised, permeable crossing.","Shape a shallow retention area and planted bank."][c]+"\n\nSynthetic district; outputs are model estimates, not field measurements.",-1.62,.39,.045,wrap=30)
        u.label("actions",
            ("1   Fund works      " if COST[c]<=self.state.budget else "Budget below cost      ")+"2   Defer works      ESC   Return",-1.62,-.63,.043,GOLD,True,wrap=31)
    def decision(self,fund):
        c=self.state.chapter
        if not self.state.decide(fund):return
        self.future_view=False;self.original=False
        self.voice(["storm","later","end"][c]);self.vision=False;self.request_science()
        if fund:
            self.fx["works"].setVolume(self.volume*.65);self.fx["works"].play()
        self.mode="repair";self.scene_time=0;self.installed=False
        self.actors.set_site_activity(c,"work" if fund else "defer",fund)
        self.ui.reset();self.ui.panel(-1.78,-.64,3.56,.36)
        self.ui.label("work",WORKS[c],-1.53,-.78,.074,bold=True)
        self.ui.label("progress","Survey recorded   /   crew dispatched" if fund else "Funds reserved",-1.53,-.91,.046,MINT)
        self.save()
    def compare(self):
        if self.mode=="tech" and self.tech_centre:self.lab("b");return
        if self.mode!="play" or not self.result:return
        self.future_view=True;self.vision=False;self.original=not self.original;self.apply_world();self.epoch=-1
        key="baseline" if self.original else "improved";r=self.result[key]
        spent=80-self.state.budget
        self.play(f"{'ORIGINAL' if self.original else 'YOUR DISTRICT'}  /  same {self.rain_mm} mm storm   •   peak {100*r['peak_m']:.1f} cm   •   area ≥15 cm {r['affected_area_m2']:.0f} m2   •   spend {spent} CR   •   B to switch")
    def centre(self):
        if self.tech_centre is None:
            from technology import TechnologyCentre
            self.tech_centre=TechnologyCentre(self)
        return self.tech_centre
    def tech(self):
        if self.mode=="play":self.centre().scene()
        elif self.mode=="tech":self.centre().leave()
    def lab(self,key):
        if self.mode=="tech" and self.tech_centre:self.tech_centre.key(key)
    def map_view(self):
        if self.mode=="map":self.close_map();return
        if self.mode!="play":return
        self.mode="map";self.minimap.hide();self.ui.reset()
        self.map_controller=self.ui.create_map_view(self.district_map,(self.actors.position.x,self.actors.position.y))
        self.draw_full_map()
    def draw_full_map(self):
        if self.full_map_image:self.full_map_image.destroy();self.full_map_image=None
        from minimap import player_arrow_geom
        self.ui.reset()
        backdrop=self.ui.panel(-1.34,1,2.68,2,(.008,.022,.026,1))
        backdrop.setBin("fixed",-1)
        texture=getattr(self.district_map,"rect_texture",self.district_map.texture)
        self.full_map_image=OnscreenImage(image=texture,parent=self.ui.root,pos=(0,0,0),scale=(.79,1,.79))
        self.full_map_image.setTransparency(TransparencyAttrib.MAlpha)
        # Keep the raster under every label and route overlay.
        self.full_map_image.setBin("fixed",0)
        self.ui.panel(-.91,.94,1.82,.16,(.012,.045,.052,.90))
        self.ui.label("map_title","FIELD SURVEY    /    LAKE ROAD DISTRICT",-.86,.87,.045,MINT,True)
        self.ui.label("map_help","M / ESC  Return    ·    Arrows  Pan    ·    Wheel  Zoom",.06,.87,.034)
        self.ui.label("map_legend","1  Market inlet\n2  Bus crossing\n3  Lake steps\nMint arrow  You",.82,.49,.042,GOLD,True)
        if self.map_controller:
            self.full_map_markers=[]
            c=self.state.chapter
            if c<3:
                route=self.navigation.find_path((self.actors.position.x,self.actors.position.y),SITES[c])
                if len(route)>1:
                    line=LineSegs("fullscreen GPS route");line.setThickness(2.5);line.setColor(1,.72,.26,.98)
                    drawing=False
                    for point in route:
                        u,v=self.map_controller.project(point);x,z=-.79+u*1.58,-.79+v*1.58
                        if 0<=u<=1 and 0<=v<=1:
                            if drawing:line.drawTo(x,0,z)
                            else:line.moveTo(x,0,z)
                            drawing=True
                        else:drawing=False
                    node=self.ui.root.attachNewNode(line.create());node.setBin("fixed",5);node.setDepthTest(False);node.setDepthWrite(False)
            for i,point in enumerate(SITES):
                u,v=self.map_controller.project(point)
                # Keep off-view objectives readable on the map edge.
                u=min(1.0,max(0.0,u));v=min(1.0,max(0.0,v))
                x,z=-.79+u*1.58,-.79+v*1.58
                self.ui.label("map_site_"+str(i),str(i+1),x,z,.045,GOLD,True)
            p=self.actors.position;u,v=self.map_controller.project((p.x,p.y))
            arrow=self.ui.root.attachNewNode(player_arrow_geom("map player arrow",(.46,1.0,.74,1),.062))
            arrow.setPos(-.79+u*1.58,0,-.79+v*1.58);arrow.setR(-float(self.actors.heading))
            arrow.setBin("fixed",3);arrow.setDepthTest(False);arrow.setDepthWrite(False)
    def map_pan(self,dx,dy):
        if self.mode=="map" and self.map_controller:
            self.map_controller.pan(dx,dy);self.draw_full_map()
    def map_zoom(self,factor):
        if self.mode=="map" and self.map_controller:
            self.map_controller.zoom_by(factor);self.draw_full_map()
    def close_map(self):
        if self.full_map_image:self.full_map_image.destroy();self.full_map_image=None
        self.full_map_markers=[]
        if self.map_controller:self.map_controller.close();self.map_controller=None
        self.play()
    def opts(self):
        self.sheet("settings","SYSTEM    /    PREFERENCES","Settings",
            f"{PRESETS[self.quality]}   /   {SIZES[self.quality][0]} × {SIZES[self.quality][1]}\n\nEnvironment volume   {self.volume:.0%}\nMouse sensitivity   {self.actors.camera_sensitivity:.2f}\nWheel zoom   /   Q shoulder switch\nAll important field dialogue is subtitled.",
            "1   Resolution     2   Volume     3   Camera sensitivity     ESC   Back")
    def number(self,n):
        if self.mode=="menu":
            if n in (1,2):self.begin(n==2)
            elif n==3:self.from_menu=True;self.opts()
            elif n==4:self.userExit()
        elif self.mode=="choice" and n in (1,2):self.decision(n==1)
        elif self.mode=="tech":
            self.centre().key(str(n))
        elif self.mode=="pause":
            if n==1:self.play()
            elif n==2:self.from_menu=False;self.opts()
            elif n==3:self.restart_mission()
            elif n==4:self.save();self.menu()
        elif self.mode=="settings":
            if n==1:
                self.quality=(self.quality+1)%3;prop=WindowProperties();prop.setSize(*SIZES[self.quality]);self.win.requestProperties(prop);self.apply_quality()
            if n==2:self.volume=round((self.volume+.25)%1.01,2);self.set_audio_volume()
            if n==3:self.actors.sensitivity(.02)
            if not self.verify:
                SETTINGS.parent.mkdir(exist_ok=True,parents=True);SETTINGS.write_text(json.dumps(dict(quality=self.quality,volume=self.volume)))
            self.opts()
    def restart_mission(self):
        if self.mode!="pause":return
        self.state.stage=0;self.actors.teleport(7,-32);self.vision=False;self.play();self.save()
    def escape(self):
        if self.mode=="settings":
            if self.from_menu:self.menu()
            else:self.play()
        elif self.mode=="map":self.close_map()
        elif self.mode=="tech" and self.tech_centre:self.lab("escape")
        elif self.mode in ("choice","pause"):self.play()
        elif self.mode=="play":self.save();self.sheet("pause","REGENESIS    /    FIELD NOTEBOOK","Paused","Your position and district decisions are saved locally.","1   Resume     2   Settings     3   Restart mission     4   Main menu")
        elif self.mode=="intro":self.menu()
    def skip(self):
        if self.mode=="ending":
            self.original=False;self.future_view=False;self.apply_world();self.epoch=-1
            self.play("B   Compare both futures from any viewpoint.");return
        if self.mode=="intro":self.menu()
    def enter(self):
        if self.mode=="intro":self.menu()
        elif self.mode=="menu":self.begin()
    def tick(self,task):
        dt=min(.08,globalClock.getDt());self.frames.append(globalClock.getDt());self.scene_time+=dt
        self.poll();p=self.actors.position
        if self.mode=="tech" and self.tech_centre:self.tech_centre.update(dt)
        target=1 if self.state.chapter==1 else (.12 if self.state.chapter==2 else .04)
        if self.mode=="intro":target=.55*min(1,max(0,(self.scene_time-11)/12))
        self.storm+=(target-self.storm)*(1-math.exp(-dt*1.1))
        self.actors.update(dt,active=self.mode=="play",storm=self.storm)
        self.visibility()
        self.world.update(dt,self.storm,self.state.chapter>=3 and bool(self.state.actions) and not self.original)
        self.fx["runoff"].setVolume(self.volume*self.storm*.45)
        if self.mode=="repair" and self.state.chapter==1 and 2.6<=self.scene_time<2.6+dt:
            self.fx["thunder"].setVolume(self.volume*.74);self.fx["thunder"].play()
        anchor=round(p.y/4)*4
        if self.shadow_anchor!=anchor:
            self.shadow_anchor=anchor
            self.sun_path.setPos(-30,anchor-18,58)
            self.sun_path.lookAt(0,anchor+6,0)
        self.marker.hide();self.rain.hide();self.scan_root.hide();self.ring.hide()
        if self.mode=="play" and self.vision and self.result and self.state.chapter<3:
            from science import cell_at
            c=self.state.chapter;x,y=SITES[c];r,k=cell_at(x,y)
            sim=self.result["improved"]["depth"][r][k];pred=self.result["forecast"]["depth"][r][k]
            names=("MARKET DRAIN / GRATE","PEDESTRIAN CROSSING","LAKE EDGE / RETENTION AREA")
            self.scan_text.setText(f"NADI   /   {names[c]}\n{self.rain_mm} mm storm   /   Solver {100*sim:.1f} cm\nOpenVINO estimate {100*pred:.1f} cm\nScenario output; not a field reading")
            self.scan_age+=dt
            z=self.world.ground_z(x,y)
            # The on-screen readout owns the numbers; the ring marks the asset.
            self.ring.setPos(x,y,max(z,terrain_z(x,y)+sim)+.04)
            self.ring.setScale(min(1,self.scan_age*3));self.ring.show()
        if self.mode=="intro":cinema.opening_camera(self)
        elif self.mode=="repair":cinema.field_camera(self)
        elif self.mode=="ending":cinema.ending_camera(self)
        if self.mode=="play":
            self.timer-=dt;self.hud()
            if self.state.chapter<3:self.marker.show()
        if self.storm>.25 and self.mode!="menu":
            self.rain.show();self.rain.setPos(self.camera.getX(),self.camera.getY(),(self.scene_time*-10)%3-1)
        if self.result:
            if self.mode=="play":self.storm_clock+=dt
            key="baseline" if self.original else "improved"
            seq=self.result[key].get("frames",[])
            frame=min(len(seq)-1,int(self.storm_clock/1.2)) if self.state.chapter==1 and not self.vision and not self.future_view else -1
            epoch=(self.original,self.vision,self.state.chapter,frame)
            if self.epoch!=epoch:
                if self.water:self.water.removeNode();self.water=None
                if self.state.chapter==1 or self.vision or self.future_view:
                    key="baseline" if self.original else "improved"
                    self.water=surface(self.render,seq[frame] if frame>=0 else self.result[key]["depth"],terrain_z)
                self.epoch=epoch
        if self.rain:self.rain.setColorScale(1,1,1,min(.84,self.storm*.90))
        if self.water:
            self.water.setShaderInput("observer",self.camera.getPos(self.render))
            self.water.setShaderInput("quality",float(self.quality))
            self.water.setShaderInput("stormIntensity",float(self.storm))
        self.mixer.set_listener(self.actors.position)
        self.mixer.update()
        return task.cont
    def userExit(self):
        self.save()
        self.pool.shutdown(wait=False,cancel_futures=True)
        super().userExit()

if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--verify",action="store_true")
    Game(parser.parse_args()).run()

