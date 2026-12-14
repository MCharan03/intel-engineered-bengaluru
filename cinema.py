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

def temporary_subtitle(g,speaker,line,duration=3.5):
    """Show a timed bottom-center subtitle, clear of the bottom-left HUD/map."""
    text=f"{speaker.upper()}    /    {line}"
    old=getattr(g,"b5_subtitle",None)
    if old:
        old.removeNode()
    old_card=getattr(g,"b5_subtitle_card",None)
    if old_card:old_card.removeNode()
    maker=CardMaker("temporary subtitle backplate")
    maker.setFrame(-.94,.94,-.13,.13)
    card=g.ui.root.attachNewNode(maker.generate());card.setPos(.42,0,-.70)
    card.setColor(.025,.055,.062,.88);card.setTransparency(TransparencyAttrib.MAlpha);card.setBin("fixed",4)
    g.b5_subtitle_card=card
    node=OnscreenText(parent=g.ui.root,text=text,pos=(.42,-.74),scale=.041,
                      align=TextNode.ACenter,fg=(.97,.96,.90,1),mayChange=True,
                      wordwrap=38)
    node.setBin("fixed",5);g.b5_subtitle=node
    task_name="b5_subtitle_expire"
    def expire(task):
        if getattr(g,"b5_subtitle",None) is node:
            node.removeNode();g.b5_subtitle=None
            if getattr(g,"b5_subtitle_card",None):g.b5_subtitle_card.removeNode();g.b5_subtitle_card=None
        return task.done
    g.taskMgr.remove(task_name)
    g.taskMgr.doMethodLater(max(.1,float(duration)),expire,task_name)
    return text

def dialogue(g, speaker, line, voice=None, duration=3.5):
    """Show a temporary subtitle and optionally play a bundled voice clip."""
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
        u=g.ui;u.reset();u.panel(-1.78,-.57,3.56,.43,(.018,.054,.067,.91))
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
