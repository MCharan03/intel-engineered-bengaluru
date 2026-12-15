"""In-engine opening, field survey, story beats and paired future playback."""
import math
from panda3d.core import LineSegs,CardMaker,TransparencyAttrib
from panda3d.core import TextNode
from direct.gui.OnscreenText import OnscreenText
from interface import GOLD,MINT
from story import SITES,WORKS,PEOPLE,LINES

# Each shot lasts four seconds: market, city, first contact, NADI assignment,
# and Lake Road. Camera coordinates are authored for the shipped district.
SHOT_SECONDS=4.0
OPENING_SECONDS=20.0
SHOTS=[
    ((5,-37,2),(5,-26,2.1),(3,-10,1.2),"05:42    /    KERE MARKET",None),
    ((4,-18,16),(3,2,14),(1,24,4),"BENGALURU    /    MONSOON SEASON",None),
    ((3,-10,2.1),(4,-7,1.65),(7.5,-2.7,1.2),"MEERA    /    The first drops always reach the market before the radio warning.","opening"),
    ((3,-29,2.1),(5,-30,1.8),(7,-32,1.6),"NADI    /    Welcome home, Kavya. The field team is waiting on Lake Road.","arrival"),
    ((3,-39,3.7),(7.4,-36,2.35),(7,-30,1.45),"LAKE ROAD    /    Your assignment begins at first light.",None),
]

def _smooth(t):
    t=max(0.0,min(1.0,t))
    return t*t*(3.0-2.0*t)

def opening_camera(g):
    """Run a 20-second skippable opening and hand off to the menu."""
    t=max(0.0,float(g.scene_time))
    if t>=OPENING_SECONDS:
        g.menu()
        return
    shot=min(len(SHOTS)-1,int(t/SHOT_SECONDS))
    local=(t-shot*SHOT_SECONDS)/SHOT_SECONDS
    a,b,aim,caption,voice=SHOTS[shot]
    f=_smooth(local)
    g.camera.setPos(*(x+(y-x)*f for x,y in zip(a,b)))
    g.camera.lookAt(*aim)
    if g.shot!=shot:
        g.shot=shot
        if voice:g.voice(voice)
        g.ui.change("radio",caption)
        g.ui.change("title","INTEL Engineered BENGALURU" if shot==4 else "")
        g.ui.change("tag","Engineer the city. Change its future." if shot==4 else "")

def skip_opening(g):
    """Immediately return control to the game's existing menu transition."""
    g.menu()

def subtitle_payload(speaker,line,width=48):
    """Normalise a dialogue line; ``None`` means nothing may be drawn."""
    speaker=" ".join(str(speaker or "").split()).upper()
    line=" ".join(str(line or "").split())
    if not line:return None
    return speaker,SubtitleBox.wrap_rows(line,width)


class SubtitleBox:
    """One bottom-centre dialogue plate: gold speaker, wrapped white line.

    The plate and its text are siblings on ``aspect2d`` so a HUD rebuild cannot
    detach one from the other, and both skip depth testing so world geometry
    never hides the words. Text and plate are shown and cleared together, so an
    empty container can never appear.
    """
    WIDTH=1.26
    WRAP=48
    TEXT=(.97,.96,.9,1)
    NAME=(1,.79,.48,1)

    def __init__(self,app):
        self.app=app
        self.root=app.aspect2d.attachNewNode("dialogue subtitle")
        self.root.setBin("fixed",40)
        self.root.setDepthTest(False);self.root.setDepthWrite(False)
        maker=CardMaker("dialogue plate")
        maker.setFrame(0,self.WIDTH,0,-1)
        self.card=self.root.attachNewNode(maker.generate())
        self.card.setColor(.02,.055,.062,.93)
        self.card.setTransparency(TransparencyAttrib.MAlpha)
        self.card.setBin("fixed",39)
        self.card.setDepthTest(False);self.card.setDepthWrite(False)
        self.name=OnscreenText(parent=self.root,text="",pos=(.05,-.062),scale=.044,
                               align=TextNode.ALeft,fg=self.NAME,mayChange=True)
        self.name.setBin("fixed",41);self.name.setDepthTest(False);self.name.setDepthWrite(False)
        self.body=OnscreenText(parent=self.root,text="",pos=(.05,-.128),scale=.047,
                               align=TextNode.ALeft,fg=self.TEXT,mayChange=True,wordwrap=self.WRAP)
        self.body.setBin("fixed",41);self.body.setDepthTest(False);self.body.setDepthWrite(False)
        self.root.hide();self.visible=False

    @staticmethod
    def wrap_rows(text,width):
        rows=[];row=""
        for word in text.split():
            if row and len(row)+len(word)+1>width:rows.append(row);row=word
            else:row=(row+" "+word).strip()
        if row:rows.append(row)
        return rows

    def show(self,speaker,line,duration=None):
        payload=subtitle_payload(speaker,line,self.WRAP)
        if payload is None:
            self.clear();return ""
        speaker,rows=payload
        line=" ".join(str(line).split())
        height=.105+.066*len(rows)
        self.root.setPos(-self.WIDTH*.5,0,-.965+height)
        self.card.setScale(1,1,height)
        self.name.setText(speaker)
        self.body.setText("\n".join(rows))
        self.root.show();self.visible=True
        seconds=float(duration) if duration else max(4.0,min(9.5,.075*len(line)))
        task="b9 subtitle expiry"
        self.app.taskMgr.remove(task)
        self.app.taskMgr.doMethodLater(seconds,self._expire,task)
        return line

    def clear(self):
        if not self.visible:return
        self.root.hide();self.visible=False
        self.name.setText("");self.body.setText("")

    def _expire(self,task):
        self.clear()
        return task.done

def subtitle_box(g):
    box=getattr(g,"subtitle_box",None)
    if box is None:
        box=SubtitleBox(g);g.subtitle_box=box
    return box

def temporary_subtitle(g,speaker,line,duration=None):
    """Show a timed bottom-centre subtitle; empty lines never draw a plate."""
    text=subtitle_box(g).show(speaker,line,duration)
    if not text:return ""
    return f"{' '.join(str(speaker).split()).upper()}    /    {text}"

def clear_subtitle(g):
    """Remove the subtitle plate and its text together."""
    box=getattr(g,"subtitle_box",None)
    if box:box.clear()

def dialogue(g, speaker, line, voice=None, duration=None):
    """Show a subtitle and optionally play a bundled voice clip."""
    text=temporary_subtitle(g,speaker,line,duration)
    if voice:
        g.voice(voice)
    return text

def story_transition(g, caption, voice=None):
    """Set a concise transition subtitle; callers retain control of game state."""
    return dialogue(g,"NADI",caption,voice)

def contact_dialogue(chapter):
    """Return the existing contact's name and authored mission line."""
    index=max(0,min(len(PEOPLE)-1,int(chapter)))
    return PEOPLE[index],LINES[index]

def survey_ring(g):
    lines=LineSegs();lines.setThickness(2.4)
    for r in (.78,1.2):
        for k in range(64):
            if k%16>12:continue
            lines.setColor(.23,.93,.81,1)
            for j in (k,k+1):
                angle=j*math.pi/32
                (lines.moveTo if j==k else lines.drawTo)(r*math.cos(angle),r*math.sin(angle),.04)
    for i in range(11):
        lines.setColor(1,.83,.50,1)
        lines.moveTo(-.85,0,.05*i);lines.drawTo(-.85+(.15 if i%5==0 else .065),0,.05*i)
    node=g.render.attachNewNode(lines.create());node.setLightOff();node.setShaderOff()
    return node

def field_camera(g):
    c=g.state.chapter-1
    x,y=SITES[c];sign=1 if x>0 else -1
    t=g.scene_time
    g.camera.setPos(x-sign*(3.5-.18*t),y-3,2.15)
    g.camera.lookAt(x,y,.45)
    g.ring.setPos(x,y,g.world.ground_z(x,y)+.06);g.ring.show()
    g.ring.setScale(1+.15*math.sin(t*4))
    if t>.65 and not g.installed:
        g.ui.change("progress","Crew checks the site and sets out tools")
    if t>1.5 and not g.installed:
        g.installed=True;g.apply_world()
        g.ui.change("progress",("Drain cleared and flow path opened" if c==0 else
                    "Raised crossing installed" if c==1 else
                    "Retention basin and bank shaped") if g.state.choices[c] else "Proposal deferred")
    if t>3.7 and (g.result or g.error):
        g.ring.hide()
        g.actors.finish_site_activity(c,bool(g.state.choices[c]))
        if c==2 and g.result:
            g.mode="ending";g.scene_time=0;g.shot=-1
        else:
            g.play(["Storm warning issued. Meet Joseph at the crossing.","Six weeks later. Meet Leela at the lake steps.","Survey complete."][c])

def ending_camera(g):
    t=g.scene_time
    shot=min(3,int(t/5))
    if g.shot!=shot:
        g.shot=shot;g.original=shot==0;g.future_view=shot<2
        g.apply_world();g.epoch=-1
        u=g.ui;u.reset();u.panel(-1.78,-.57,3.56,.43,(.018,.054,.067,1.0))
        a,b=[g.result[key] for key in ("baseline","improved")]
        title=["Lake Road before the works","The same storm, after your decisions","Six weeks later","A better city is not imagined. It is engineered."][shot]
        u.label("t",title,-1.56,-.72,.074,bold=True)
        if shot<2:
            r=a if shot==0 else b
            detail=f"{g.rain_mm} mm storm     /     {r['affected_area_m2']:.0f} m2 at 15 cm or deeper     /     peak {100*r['peak_m']:.1f} cm"
        elif shot==2:
            detail=f"{sum(g.state.choices)} of 3 works funded     /     {80-g.state.budget} credits spent     /     landscaping is illustrative"
        else:
            detail=f"Simulated exposure at 15 cm     {a['affected_area_m2']:.0f} → {b['affected_area_m2']:.0f} m2     /     SPACE   Explore"
        u.label("d",detail,-1.55,-.88,.047,MINT)
    if shot<2:
        g.camera.setPos(4,45,2.3);g.camera.lookAt(9,54,1.2)
    elif shot==2:
        g.camera.setPos(2,-12+(t-10)*1.2,2.5);g.camera.lookAt(6,-3,.8)
    else:
        g.camera.setPos(-3,35+(t-15)*1.6,6);g.camera.lookAt(7,57,1)
    if t>=20:g.skip()
