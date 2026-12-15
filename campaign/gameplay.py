"""Original articulated street characters, vehicles, third-person controls and sound."""
from math import sin, cos, pi, radians, degrees, atan2, exp, hypot
import json
from pathlib import Path
from panda3d.core import (NodePath, Geom, GeomNode, GeomTriangles, GeomVertexData,
    GeomVertexFormat, GeomVertexWriter, Vec3, WindowProperties, TextNode, Filename, TexturePool, Texture)
from direct.showbase.DirectObject import DirectObject
from direct.actor.Actor import Actor
from materials import apply as apply_material
from protagonist import Protagonist, action_pose


def rgb(code):
    def linear(index):
        value=int(code[index:index+2],16)/255
        return value/12.92 if value<=.04045 else ((value+.055)/1.055)**2.4
    return tuple(linear(i) for i in (0, 2, 4)) + (1,)


def load_vehicle_config():
    path=Path(__file__).resolve().parent/'assets'/'vehicles'/'vehicle-config.json'
    try:return json.loads(path.read_text(encoding='utf8'))
    except (OSError,ValueError,TypeError):return {}


def character_scale(folder,fallback=1.0):
    report=Path(__file__).resolve().parent/"assets"/"people"/folder/"character-report.json"
    try:return float(json.loads(report.read_text(encoding="utf8"))["runtime_scale"])
    except (OSError,ValueError,KeyError,TypeError):return fallback


def _memo_walkable(walkable):
    """Per-call cache: the camera probe revisits the same points for each
    candidate offset; memoising the pure walkable test keeps results
    identical at a fraction of the cost."""
    cache={}
    def check(x,y):
        key=(round(x,3),round(y,3))
        hit=cache.get(key)
        if hit is None:
            hit=bool(walkable(x,y));cache[key]=hit
        return hit
    return check


def safe_camera_fraction(walkable,origin,offset,samples=30,obstacles=()):
    """Return the furthest camera fraction before the probe leaves walkable space."""
    fraction=1.0
    for i in range(1,samples+1):
        p=origin+offset*(i/samples)
        blocked=any((p.x-x)**2+(p.y-y)**2<r*r and z0<p.z<z1
                    for x,y,r,z0,z1 in obstacles)
        if not walkable(p.x,p.y) or blocked:
            fraction=max(.10,(i-1)/samples);break
    return fraction


def collision_aware_camera_offset(walkable,origin,offset,lateral,obstacles=()):
    """Try either shoulder before dollying the camera into the avatar."""
    cached=_memo_walkable(walkable)
    direct=safe_camera_fraction(cached,origin,offset,16,obstacles)
    if direct>=1.0:
        return offset,direct,0.0
    candidates=[]
    for amount in (1.0,-1.0,1.8,-1.8,2.2,-2.2):
        candidates.append((offset+lateral*amount,amount))
    reach=max((candidate.length() for candidate,_ in candidates),default=0.0)
    nearby=[]
    for x,y,radius,z0,z1 in obstacles:
        extent=reach+radius
        if (x-origin.x)**2+(y-origin.y)**2<=extent*extent:
            nearby.append((x,y,radius,z0,z1))
    ranked=[]
    for candidate,side in candidates:
        fraction=safe_camera_fraction(cached,origin,candidate,16,nearby)
        ranked.append((fraction-abs(side)*.025,fraction,candidate,side))
    _,fraction,selected,side=max(ranked,key=lambda row:row[0])
    return selected,fraction,side


def locomotion_state(pace):
    """Pick the animation clip that matches the current ground speed."""
    if pace>4.3:return "run"
    if pace>.35:return "walk"
    return "idle"


def _smoothstep(edge0,edge1,x):
    t=max(0.0,min(1.0,(x-edge0)/(edge1-edge0)))
    return t*t*(3-2*t)


def blend_weights(pace):
    """Idle/walk/run crossfade targets for a ground speed; weights sum to 1."""
    pace=max(0.0,float(pace))
    move=_smoothstep(.35,1.2,pace)
    run=_smoothstep(3.15,4.9,pace)
    return {"idle":1.0-move,"walk":move*(1.0-run),"run":run}


def turn_toward_degrees(current,target,dt,max_rate=620.0,rate=14.0):
    """Shortest-arc turn with exponential easing, bounded by max_rate deg/s."""
    dt=max(0.0,float(dt))
    delta=(float(target)-float(current)+180.0)%360.0-180.0
    step=delta*(1-exp(-rate*dt))
    limit=max_rate*dt
    step=max(-limit,min(limit,step))
    return (float(current)+step)%360.0


def approach_velocity(vx,vy,tx,ty,max_delta):
    """Move a 2D velocity toward its target by at most max_delta (m/s)."""
    dx,dy=float(tx)-float(vx),float(ty)-float(vy)
    dist=hypot(dx,dy)
    if dist<=max_delta or dist<1e-9:return float(tx),float(ty)
    f=max_delta/dist
    return float(vx)+dx*f,float(vy)+dy*f


def approach_scalar(current,target,max_delta):
    """Move a scalar toward its target by at most max_delta."""
    return float(current)+max(-max_delta,min(max_delta,float(target)-float(current)))


def water_speed_factor(depth):
    """Movement multiplier for authoritative simulated water depth in metres."""
    depth=max(0.0,float(depth))
    if depth<=.02:return 1.0
    return max(.35,1.0-depth*1.05)


def capped_speed(base_speed,depth):
    """Base speed reduced by flood depth; running is disallowed in deep water."""
    factor=water_speed_factor(depth)
    cap=float(base_speed)*factor
    if depth>.25:cap=min(cap,3.15*factor)
    return cap


def wheel_spin_degrees(distance,radius,direction=1):
    """Wheel rotation in degrees for traveled distance; asset wheel axis faces X."""
    # For the +X axle, positive travel in +Y rolls with negative right-hand spin.
    return -degrees(distance/max(.001,radius))*(1 if direction>=0 else -1)


def traffic_gap_ahead(y,other_y,direction,road_length=137.0):
    """Signed along-lane distance from this vehicle to the next vehicle ahead."""
    gap=(other_y-y)*direction
    return gap % road_length


def traffic_heading_degrees(direction):
    """Heading that points the shared +Y vehicle nose along its lane."""
    return 0.0 if direction>=0 else 180.0


def traffic_should_brake(y,direction,leader_positions,signal_stop=False,
                         headway=8.0,road_length=137.0):
    """Simple lane-following brake decision with wrap-safe leader spacing."""
    if signal_stop:return True
    return any(0.0 < traffic_gap_ahead(y,other,direction,road_length) < headway
               for other in leader_positions)


class Mesh:
    """Collect coloured faces into one draw call for each articulated part."""
    def __init__(self):
        self.data=GeomVertexData('surface',GeomVertexFormat.getV3n3c4(),Geom.UHStatic)
        self.pos=GeomVertexWriter(self.data,'vertex')
        self.norm=GeomVertexWriter(self.data,'normal')
        self.color=GeomVertexWriter(self.data,'color')
        self.tris=GeomTriangles(Geom.UHStatic)
        self.n=0

    def face(self, points, color):
        normal=(Vec3(*points[1])-Vec3(*points[0])).cross(Vec3(*points[2])-Vec3(*points[0]))
        normal.normalize()
        for p in points:
            self.pos.addData3(*p)
            self.norm.addData3(normal)
            self.color.addData4(*rgb(color))
        for i in range(1,len(points)-1):
            self.tris.addVertices(self.n,self.n+i,self.n+i+1)
        self.n+=len(points)

    def loft(self,x,y,rings,color,n=12):
        # ring is (height, half width, half depth, fore-aft offset)
        levels=[[(x+w*cos(2*pi*i/n),y+dy+d*sin(2*pi*i/n),z) for i in range(n)]
                for z,w,d,dy in rings]
        self.face(list(reversed(levels[0])),color)
        for a,b in zip(levels,levels[1:]):
            for i in range(n):
                j=(i+1)%n
                self.face([a[i],a[j],b[j],b[i]],color)
        self.face(levels[-1],color)

    def box(self,x,y,z,w,d,h,c):
        a,b=w/2,d/2
        p=[(x-a,y-b),(x+a,y-b),(x+a,y+b),(x-a,y+b)]
        low=[(u,v,z-h/2) for u,v in p];high=[(u,v,z+h/2) for u,v in p]
        self.face(low[::-1],c);self.face(high,c)
        for i in range(4):
            j=(i+1)%4;self.face([low[i],low[j],high[j],high[i]],c)

    def attach(self,parent,name):
        geom=Geom(self.data);geom.addPrimitive(self.tris)
        node=GeomNode(name);node.addGeom(geom)
        return parent.attachNewNode(node)


class Person:
    def __init__(self,parent,name,style,skin,shirt,pants):
        self.root=parent.attachNewNode(name);self.body=self.root.attachNewNode('stride')
        self.legs=[];self.shins=[];self.arms=[]
        hair='241e22';boot='383632'
        m=Mesh()
        m.loft(0,0,[(.84,.145,.105,0),(.96,.16,.115,0),(1.12,.145,.11,0),
                     (1.38,.208,.122,0),(1.44,.177,.105,0),(1.48,.09,.077,0)],shirt)
        m.loft(0,.01,[(1.44,.068,.068,0),(1.53,.068,.063,0)],skin)
        m.loft(0,.015,[(1.50,.047,.061,.009),(1.53,.086,.082,.013),
                         (1.60,.108,.102,.006),(1.68,.112,.108,0),
                         (1.74,.090,.095,-.004),(1.76,.05,.062,-.004)],skin)
        m.loft(0,.005,[(1.671,.112,.108,-.007),(1.71,.116,.113,-.006),
                         (1.759,.091,.091,0),(1.783,.048,.065,0)],hair)
        for side in (-1,1):
            m.box(.105*side,.012,1.623,.026,.038,.050,skin)
            m.box(.043*side,.107,1.646,.024,.008,.009,hair)
            m.box(.045*side,.106,1.66,.033,.009,.006,hair)
        m.box(0,.122,1.619,.024,.030,.031,skin)
        m.box(0,.108,1.576,.042,.006,.005,'995e52')
        if style=='engineer':
            m.loft(0,-.128,[(.99,.095,.035,0),(1.04,.138,.072,0),(1.26,.138,.077,0),
                              (1.34,.108,.052,0)],'b75831',10)
            m.box(0,-.195,1.157,.217,.039,.122,'78432f')
            m.box(0,-.22,1.166,.14,.006,.015,'f4b56c')
            for s in (-1,1):
                m.box(s*.121,.085,1.286,.035,.052,.285,'5d5747')
                m.box(s*.121,.114,1.275,.036,.006,.032,'eac681')
        if style=='sari':
            m.loft(0,-.084,[(1.56,.047,.048,0),(1.64,.082,.078,0),(1.70,.069,.061,0)],hair)
            m.loft(0,0,[(.19,.225,.16,0),(.23,.22,.16,0),(.86,.163,.122,0),
                          (1.02,.15,.118,0)],shirt)
            m.loft(0,0,[(.20,.226,.161,0),(.226,.225,.161,0)],'d5a653')
            m.face([(-.162,.084,.99),(-.107,.11,.97),(.146,.091,1.44),(.095,.102,1.46)],'dfad55')
        if style=='conductor':
            m.box(-.103,.119,1.304,.081,.016,.071,'96886c')
            m.box(.098,.12,1.337,.061,.016,.018,'f6d693')
            m.box(0,0,.945,.307,.214,.035,'4e4136')
        m.attach(self.body,'clothing and face')
        for s in (-1,1):
            hip=self.body.attachNewNode('hip');hip.setPos(.089*s,0,.884)
            m=Mesh();m.loft(0,0,[(-.422,.065,.068,.002),(-.34,.072,.081,0),
                         (-.12,.091,.10,0),(.025,.083,.089,0)],pants,10);m.attach(hip,'trouser')
            knee=hip.attachNewNode('knee');knee.setZ(-.417)
            m=Mesh();m.loft(0,0,[(-.38,.049,.052,-.008),(-.19,.06,.068,-.007),
                (-.07,.067,.071,-.008),(.013,.062,.068,0)],pants,10)
            m.loft(0,0,[(-.461,.065,.12,.034),(-.427,.070,.124,.035),
                         (-.383,.061,.086,.017),(-.35,.052,.065,-.005)],boot,10)
            m.attach(knee,'calf and shoe');self.legs.append(hip);self.shins.append(knee)
            arm=self.body.attachNewNode('shoulder');arm.setPos(s*.186,0,1.395)
            m=Mesh();m.loft(s*.014,0,[(-.208,.055,.055,0),(-.14,.061,.068,0),
                      (-.02,.069,.075,0),(.027,.048,.052,0)],shirt,10)
            m.loft(s*.018,0,[(-.488,.035,.049,.046),(-.453,.044,.045,.047),
                 (-.38,.03,.035,.029),(-.25,.047,.049,.002),(-.19,.051,.054,0)],skin,9)
            m.attach(arm,'sleeve and hand');self.arms.append(arm)
    def pose(self,phase,amount):
        self.body.setZ(.018*amount*abs(sin(phase)))
        for i,(hip,knee,arm) in enumerate(zip(self.legs,self.shins,self.arms)):
            a=sin(phase+i*pi)
            hip.setP(28*a*amount);knee.setP(-max(0,a)*26*amount)
            arm.setP(-22*a*amount-3)


class MissionContact:
    """A licensed, skinned character with a small contextual state machine."""
    def __init__(self,parent,base,name,role,x,y,z,model,scale,animations,heading=0,tint=None):
        self.root=parent.attachNewNode(name+" / "+role)
        path=Path(model)
        self.actor=Actor(Filename.fromOsSpecific(str(path)),
                         {key:Filename.fromOsSpecific(str(Path(value))) for key,value in animations.get("files",{}).items()})
        self.actor.reparentTo(self.root);self.actor.setScale(scale)
        if tint:self.actor.setColorScale(*tint,1)
        self.root.setPos(x,y,z);self.root.setH(heading)
        self.home=Vec3(x,y,z);self.sheltered=False
        available=self.actor.getAnimNames()
        self.animations={}
        for state,requested in animations.get("states",{}).items():
            if requested in available:self.animations[state]=requested
            else:
                suffix=requested.lower()
                self.animations[state]=next((a for a in available if a.lower().split("|")[-1]==suffix),None)
        self.current=None;self.timer=0;self.state="idle";self.activity="idle";self.paused=False
        self.set_state("idle")

    @classmethod
    def glb(cls,parent,name,role,x,y,z,path,scale,aliases,heading=0,tint=None):
        return cls(parent,None,name,role,x,y,z,path,scale,aliases,heading,tint)

    def set_state(self,state,force=False):
        animation=self.animations.get(state) or self.animations.get("idle")
        if not animation:return
        if force or animation!=self.current:
            self.current=animation;self.actor.loop(animation,restart=1)
        self.state=state

    def interact(self,kind="talk",duration=3.2):
        self.activity=kind;self.timer=max(self.timer,duration)
        self.set_state(kind,force=True)

    def update(self,dt,player,storm=0):
        self.timer=max(0,self.timer-dt)
        if self.timer<=0 and self.state!="idle":self.activity="idle";self.set_state("idle")
        animate=self.timer>0 or (player-self.root.getPos()).lengthSquared()<35*35
        if animate and self.paused:
            self.paused=False;self.set_state(self.state,force=True)
        elif not animate and not self.paused:
            self.actor.stop();self.paused=True
        shelter=storm>.58 and self.timer<=0
        if shelter!=self.sheltered:
            self.sheltered=shelter
            self.target=Vec3(self.home.x+(-.32 if self.home.x>0 else .32),self.home.y-.12,self.home.z) if shelter else Vec3(self.home)
        target=getattr(self,"target",self.home)
        self.root.setPos(self.root.getPos()+(target-self.root.getPos())*(1-exp(-2.4*dt)))
        delta=player-self.root.getPos()
        if delta.lengthSquared()<8*8 and delta.lengthSquared()>.04:
            desired=degrees(atan2(-delta.x,delta.y));current=self.root.getH()
            self.root.setH(current+((desired-current+180)%360-180)*(1-exp(-5*dt)))

def vehicle(parent,bus=False,tint='dfb227',loader=None,kind=None):
    kind=kind or ('bus' if bus else 'auto')
    labels={'bus':'city bus','auto':'auto rickshaw','sedan':'passenger sedan','scooter':'parked scooter'}
    root=parent.attachNewNode(labels.get(kind,'street vehicle'))
    asset_names={'bus':'low-poly-city-bus','auto':'indian-auto-rickshaw',
                 'sedan':'low-poly-sedan','scooter':'low-poly-scooter'}
    target_sizes={'bus':(2.5,7.3,3.0),'auto':(1.3,2.7,2.05),
                  'sedan':(1.82,4.25,1.55),'scooter':(.72,1.95,1.38)}
    full_config=load_vehicle_config()
    vehicle_config=full_config.get('vehicles',{}).get(kind,{})
    vehicle_path=Path(__file__).resolve().parent/'assets'/'vehicles'/'blender'/vehicle_config.get(
        'asset',asset_names.get(kind,'')+'_optimized.glb')
    if loader is not None and vehicle_path.exists():
        imported=loader.loadModel(Filename.fromOsSpecific(str(vehicle_path)))
        if not imported.isEmpty():
            lo,hi=imported.getTightBounds()
            size=hi-lo
            tx,ty,tz=vehicle_config.get('target_size_m',target_sizes[kind])
            scale=(tx/max(.001,size.x),ty/max(.001,size.y),tz/max(.001,size.z))
            imported.setScale(*scale)
            imported.setPos(0,0,-lo.z*scale[2])
            # These Mint exports face local -Y; normalize to the game's +Y axis.
            imported.setH(180)
            asset_stem=vehicle_config.get('asset',asset_names[kind]+'_optimized.glb').removesuffix('_optimized.glb')
            baked=vehicle_path.with_name(f"{asset_stem}_mesh_basecolor_0.png")
            if baked.exists():
                texture=TexturePool.loadTexture(Filename.fromOsSpecific(str(baked)))
                if texture:
                    # Panda's generic auto shader does not evaluate the source glTF PBR
                    # material on this iGPU path. Bind the Blender-baked albedo explicitly
                    # and use Panda's normal lit material path for reliable color and shadows.
                    texture.setFormat(Texture.F_srgb_alpha if texture.getNumComponents()==4 else Texture.F_srgb)
                    for geom in imported.findAllMatches("**/+GeomNode"):
                        geom.setShaderOff(100)
                        apply_material(geom,"vehicle_paint",100)
                        geom.setTexture(texture,100)
                        geom.setColor(1,1,1,1)
                        geom.setColorScale(1.0,1.0,1.0,1)
            imported.reparentTo(root)
            # Source GLBs are single static meshes (their tire shells are not
            # transformable). Add compact, independently animated wheel shells
            # at the audited Blender-space wheel centers.
            wheels=[]
            for spec in vehicle_config.get('wheels',[]):
                x,y,z,radius=spec
                pivot=root.attachNewNode(f'{kind} wheel pivot')
                pivot.setPos(x*scale[0],y*scale[1],(z-lo.z)*scale[2])
                spin=pivot.attachNewNode('wheel spin about X axle')
                tire_radius=radius*scale[2]
                tire_width=max(.045,tire_radius*.42)
                tire_mesh=Mesh()
                tire_mesh.loft(0,0,[(-tire_width/2,tire_radius,tire_radius,0),
                    (tire_width/2,tire_radius,tire_radius,0)],'202322',16)
                tire=tire_mesh.attach(spin,'animated tire');tire.setR(90)
                hub_mesh=Mesh()
                hub_mesh.loft(0,0,[(-tire_width*.53,tire_radius*.38,tire_radius*.38,0),
                    (tire_width*.53,tire_radius*.38,tire_radius*.38,0)],'969b9b',12)
                hub=hub_mesh.attach(tire,'wheel hub')
                wheels.append((spin,tire_radius))
            root.setPythonTag('wheel_rigs',wheels)
            return root
    m=Mesh()
    if bus:
        m.box(0,0,.44,2.16,7.45,.35,'41474a')
        m.box(0,0,1.04,2.30,7.62,.91,tint)
        m.box(0,0,2.03,2.25,7.53,1.09,'e7ddd0')
        for s in (-1,1):
            for i in range(7):
                y=-3.17+i*1.03
                m.box(s*1.133,y,1.985,.025,.945,.79,'344953')
                m.box(s*1.15,y,2.02,.01,.91,.018,'819396')
            m.box(s*1.158,0,1.39,.02,7.55,.085,'f1c85a')
        for s in (-1,1):
            m.box(0,s*3.775,1.98,2.09,.04,.83,'354b53')
            m.box(0,s*3.80,1.985,.029,.03,.82,'abb6af')
            for x in (-.90,.90):
                m.box(x,s*3.83,.99,.21,.045,.117,'eee3b2' if s==1 else 'a33627')
            m.box(0,s*3.837,.78,.37,.025,.095,'e2bb61')
        m.box(0,3.805,1.98,1.73,.055,.73,'344c56')
        m.box(0,0,2.62,2.27,7.62,.12,'b2b8af')
        m.box(0,3.79,2.427,1.39,.035,.175,'362f26')
        for x in (-1.23,1.23):m.box(x,3.28,2,.12,.17,.29,'393d3b')
        wheel_pos=[(x,y,.45,.45) for x in (-1.13,1.13) for y in (-2.36,2.40)]
    elif kind=='auto':
        m.loft(0,-.08,[(.30,.54,.88,0),(.49,.68,1.05,0),(.85,.68,.99,0),
                           (1.01,.57,.91,0)],tint,12)
        m.box(0,-.44,.987,1.04,.64,.17,'2a3633');m.box(0,-.70,1.16,1.05,.19,.42,'2a3633')
        m.box(0,.61,1.29,1.0,.06,.48,'49636a')
        for x in (-.57,.57):
            for y in (-.79,.62):m.box(x,y,1.29,.06,.06,.63,'63573e')
        m.loft(0,0,[(1.54,.69,1.02,-.093),(1.65,.73,1.03,-.09),
                          (1.73,.61,.88,-.09)],tint,12)
        m.box(0,.98,.705,.34,.045,.18,'f6db95')
        for x in (-.43,.43):m.box(x,.983,.705,.13,.05,.09,'fff0bf')
        for x in (-.46,.46):m.box(x,-1,.69,.09,.06,.12,'cf5344')
        wheel_pos=[(x,-.60,.29,.28) for x in (-.636,.636)]+[(0,.91,.29,.28)]
    elif kind=='sedan':
        # Four-door Bengaluru traffic car with a clear cabin, windscreen and lamps.
        m.box(0,0,.36,1.78,4.10,.30,'292e31')
        m.box(0,0,.68,1.86,4.22,.52,tint)
        m.box(0,.94,.91,1.78,2.05,.24,tint)
        m.box(0,-1.08,.91,1.77,1.42,.24,tint)
        m.box(0,-.08,1.43,1.25,1.38,.14,tint)
        m.box(0,1.00,1.13,1.22,.08,.28,'273e48')
        m.box(0,-.96,1.13,1.22,.08,.27,'273e48')
        for s in (-1,1):
            m.box(s*.68,.40,1.17,.045,.66,.25,'354e56')
            m.box(s*.68,-.42,1.17,.045,.68,.25,'354e56')
            for yy,zz,hh in ((.77,1.20,.40),(.0,1.31,.52),(-.78,1.20,.40)):
                m.box(s*.69,yy,zz,.055,.055,hh,'e4d7bd')
            m.box(s*.94,.82,1.12,.19,.13,.09,'36434a')
        m.box(0,2.12,.75,.56,.045,.12,'343c40')
        for x in (-.67,.67):
            m.box(x,2.095,.77,.23,.07,.13,'fff0c6')
            m.box(x,-2.095,.77,.23,.07,.13,'bd493d')
        wheel_pos=[(x,y,.32,.29) for x in (-.91,.91) for y in (-1.31,1.31)]
    else:  # scooter
        m.box(0,0,.51,.42,1.18,.13,'343837')
        m.loft(0,-.34,[(.42,.25,.37,0),(.58,.34,.45,0),(.88,.31,.39,0),
                       (1.00,.23,.30,0)],tint,12)
        m.box(0,.35,.91,.46,.19,.70,tint)
        m.box(0,-.18,1.05,.41,.53,.12,'272b2a')
        for x in (-.10,.10):m.box(x,.55,.83,.045,.05,.93,'777b79')
        m.box(0,.56,1.31,.14,.15,.23,tint)
        m.box(0,.66,1.43,.24,.08,.16,'fff0be')
        m.box(0,.54,1.47,.51,.08,.065,'363b3a')
        m.box(.19,-.58,.63,.06,.44,.08,'777b79')
        wheel_pos=[(0,y,.31,.29) for y in (-.69,.67)]
    m.attach(root,'coachwork')
    wheels=[]
    for x,y,z,r in wheel_pos:
        pivot=root.attachNewNode('wheel pivot')
        pivot.setPos(x,y,z)
        spin=pivot.attachNewNode('wheel spin about X axle')
        rim=Mesh();rim.loft(0,0,[(-.10,r,r,0),(-.08,r*1.02,r*1.02,0),
                          (.08,r*1.02,r*1.02,0),(.10,r,r,0)],'272b2a',16)
        rim.loft(0,0,[(-.105,r*.52,r*.52,0),(.105,r*.52,r*.52,0)],'91928a',12)
        wheel=rim.attach(spin,'wheel');wheel.setR(90)
        wheels.append((spin,r))
    if bus:
        label=TextNode('route');label.setText('215   KERE ROAD');label.setAlign(TextNode.ACenter)
        label.setTextColor(.98,.78,.39,1)
        sign=root.attachNewNode(label);sign.setH(180);sign.setScale(.112);sign.setPos(0,3.824,2.393)
    root.setPythonTag('wheel_rigs',wheels)
    return root

class Gameplay(DirectObject):
    def __init__(self,base,world):
        self.base=base;self.world=world;self.root=base.render.attachNewNode('street life')
        self.vehicle_config=load_vehicle_config()
        self.traffic_lanes=self.vehicle_config.get('traffic',{}).get(
            'lane_centers_x',{'positive_y':-2.2,'negative_y':2.2})
        traffic_settings=self.vehicle_config.get('traffic',{})
        self.traffic_y_min=float(traffic_settings.get('road_y_min',-48.0))
        self.traffic_y_max=float(traffic_settings.get('road_y_max',89.0))
        self.traffic_length=self.traffic_y_max-self.traffic_y_min
        self.traffic_headway=float(traffic_settings.get('minimum_headway_m',8.0))
        # M4: procedural municipal engineer (protagonist.py). Rigid segments
        # on a real joint chain: the arms cannot collapse, the hands are exact
        # grip frames, and forward bending is defined by this rig.
        self.player=Protagonist(self.root,"Kavya Rao - flood response engineer")
        self.hand_r=self.player.hand_r
        self.hand_l=self.player.hand_l
        self.torso_joint=self.player.torso_joint
        self.player_clips={}
        self.action_clips={}
        self._action_name=None;self._action_t=0.0;self._action_weight=0.0
        self.carry_mode="";self.interaction_pose=None
        self.keys={};self.heading=0;self.pitch=9;self.velocity=Vec3(0);self.air=0;self.vz=0
        # B7 framing: a slightly longer lens keeps the engineer's head and feet
        # inside the 16:9 frame during ordinary walking.
        self.camera_distance=4.9;self.camera_sensitivity=.155;self.shoulder=.43;self._player_rate=1.0
        self._base_pitch=0.0;self._work_pitch=0.0
        self.water_depth_provider=None;self.dialogue_focus=None
        # Campaign tool-use pose (Operation Monsoon): set by campaign_game
        # while a hold interaction is running; cleared on completion/cancel.
        self.working=False;self.road_closed=False
        self._cam_heading=0.0;self._cam_pitch=9.0;self._cam_distance=self.camera_distance
        self._cam_aim=None;self._player_heading=0.0
        self.phase=0;self.clock=0;self.active=None;self.next_step=0;self.has_camera=False
        for key in ('w','s','a','d','shift','control','space','arrow_left','arrow_right'):
            self.keys[key]=False
            self.accept(key,self.key,[key,True]);self.accept(key+'-up',self.key,[key,False])
        self.accept('wheel_up',self.zoom,[-.35]);self.accept('wheel_down',self.zoom,[.35])
        self.accept('[',self.sensitivity,[-.01]);self.accept(']',self.sensitivity,[.01])
        self.accept('q',self.change_shoulder)
        people_dir=Path(__file__).resolve().parent/"assets"/"people"
        stef=people_dir/"stef"/"stef-character.glb"
        quaternius=people_dir/"quaternius"/"animated-human-character.glb"
        kavya=people_dir/"kavya"/"kavya-engineer-character.glb"
        stef_actions={"states":{"idle":"idol","talk":"talk","work":"storetalk","walk":"walk","celebrate":"yay"}}
        q_actions={"states":{"idle":"Idle","talk":"Idle","work":"Working","walk":"Walk","run":"Run","celebrate":"Idle"}}
        k_actions={"states":{"idle":"idol","talk":"talk","work":"storetalk","walk":"walk","celebrate":"yay"}}
        self.contacts=[
            MissionContact.glb(self.root,"Meera","flower seller",7.65,-2.6,world.ground_z(7.65,-2.6),stef,character_scale("stef"),stef_actions,130,(1.0,1.0,1.0)),
            MissionContact.glb(self.root,"Joseph","bus conductor",-7.45,23.1,world.ground_z(-7.45,23.1),quaternius,character_scale("quaternius"),q_actions,-122,(1.0,1.0,1.0)),
            MissionContact.glb(self.root,"Leela","lake steward",8.1,53.4,world.ground_z(8.1,53.4),kavya,character_scale("kavya"),k_actions,130,(1.0,1.0,1.0))]
        self.locals=self.contacts
        self.work_props=self._make_work_props(world)
        self.active_site=None
        self.walkers=[]
        for i,(x,y,dy,tone,coat) in enumerate([
            (-6.3,-30,1,'936248','b9a68b'),(6.8,13,-1,'ab7757','736c91'),
            (-7.2,44,-1,'86563f','508a85'),(7.3,67,1,'a87553','ac694d'),
            (-6.7,75,-1,'9c664e','858e60'),(7.65,-16,1,'aa7652','c3b989')]):
            p=Person(self.root,'resident','resident',tone,coat,'414d58')
            self.walkers.append([p,x,y,dy,.71+i*.047,0.0])
        self.traffic=[]
        for kind,dy,y,tint in [('bus',1,-10,'26747b'),('auto',-1,38,'e5b23c'),
                               ('sedan',1,51,'64839a'),('auto',-1,-28,'d5a844')]:
            # Use the renderer-safe meshes for traffic: Panda's Intel fixed path
            # renders these baked GLB materials almost black without glTF PBR.
            car=vehicle(self.root,kind=='bus',tint,base.loader if kind=='sedan' else None,kind)
            car.setH(traffic_heading_degrees(dy))
            cruise=4.2 if kind=='bus' else 5.8
            self.traffic.append([car,dy,y,cruise,cruise])
        scooter=vehicle(self.root,loader=None,kind='scooter')
        scooter.setPos(-7.1,6.0,world.ground_z(-7.1,6.0));scooter.setH(90)
        self.parked_vehicles=[scooter]
        self.vehicle_audio_timer=0.0
        self.vehicle_horn_cooldown=8.0
        self.sounds={}
        for name in ('birds','monsoon','steps','score'):
            path=Path(__file__).parent/'assets'/'street_audio'/(name+'.wav')
            if path.exists():
                self.sounds[name]=base.loader.loadSfx('assets/street_audio/'+name+'.wav')
                if name!='steps':
                    self.sounds[name].setLoop(True);self.sounds[name].setVolume(0);self.sounds[name].play()
        self.set_volume();self.teleport(7,-32)

    def _make_work_props(self,world):
        kits=[]
        for index,(x,y) in enumerate(((6,-3),(-6,22),(7,52))):
            kit=self.root.attachNewNode(("drain inspection","crossing retrofit","retention garden")[index]+" construction props")
            mesh=Mesh()
            if index==0:
                # Folding barrier, drain rods and orange survey cones.
                mesh.box(.83,-.05,.62,1.7,.10,.95,"c98345")
                for yy in (-.05,.05):mesh.box(.83,yy,.62,1.7,.025,.93,"e7d6b5")
                for cx in (.12,.62,1.12):
                    mesh.loft(cx,.55,[(.02,.18,.18,0),(.30,.12,.12,0),(.50,.03,.03,0)],"df763b",8)
                mesh.box(-.55,.22,.14,.95,.33,.23,"655747")
            elif index==1:
                # Lane cones and tactile paving pallet during the crossing work.
                for cx,cy in ((-1,-1.5),(1,-1.5),(-1,1.5),(1,1.5)):
                    mesh.loft(cx,cy,[(.02,.19,.19,0),(.40,.12,.12,0),(.64,.035,.035,0)],"df763b",8)
                mesh.box(0,-1.85,.18,1.4,.62,.32,"87795e")
                mesh.box(0,-1.85,.35,1.24,.48,.045,"c6ad78")
            else:
                # Soil bags, a handcart and unplanted root balls make the work clear.
                mesh.box(-.9,-.55,.28,.85,.52,.5,"846f58")
                mesh.box(-.9,.04,.32,.85,.52,.58,"9a805e")
                mesh.box(.58,-.35,.48,.72,1.1,.18,"704d35")
                for yy in (-.75,.07):
                    mesh.loft(.96,yy,[(.04,.14,.14,0),(.28,.10,.10,0)],"383d37",10)
                for cy in (-.65,.22,.83):
                    mesh.loft(.48,cy,[(.02,.20,.18,0),(.13,.26,.22,0)],"65503b",8)
                    mesh.box(.48,cy,.36,.035,.035,.44,"66563e")
            mesh.attach(kit,"temporary engineering props")
            kit.setPos(x,y,world.ground_z(x,y));kit.hide();kits.append(kit)
        return kits

    def set_site_activity(self,chapter,kind,funded=True):
        if chapter not in (0,1,2):return
        for kit in self.work_props:kit.hide()
        self.active_site=chapter
        self.work_props[chapter].show() if funded else None
        self.contacts[chapter].interact("work" if kind=="work" else "talk",5.0)

    def finish_site_activity(self,chapter,funded):
        if 0<=chapter<len(self.contacts):
            self.work_props[chapter].hide()
            self.contacts[chapter].interact("celebrate" if funded else "idle",2.5)
        self.active_site=None

    def set_volume(self,environment=.65,music=.4,dialogue=.8):
        self.env_volume=environment;self.music_volume=music
        if 'score' in self.sounds:self.sounds['score'].setVolume(.48*music)
        if 'steps' in self.sounds:self.sounds['steps'].setVolume(.7*environment)

    def zoom(self,delta):self.camera_distance=max(2.45,min(6.0,self.camera_distance+delta))
    def sensitivity(self,delta):self.camera_sensitivity=max(.06,min(.34,self.camera_sensitivity+delta))
    def change_shoulder(self):self.shoulder=-self.shoulder

    @property
    def position(self):
        return self.player.root.getPos()

    def set_district_visible(self,market):
        """Street life (residents, traffic, work kits) belongs to the market.

        The residential lanes and the underpass load their own geometry, so the
        market's NPCs and vehicles are hidden instead of floating in mid-air.
        """
        for contact in self.contacts:
            (contact.root.show if market else contact.root.hide)()
        for entry in self.walkers:
            (entry[0].root.show if market else entry[0].root.hide)()
        for entry in self.traffic:
            (entry[0].show if market else entry[0].hide)()
        for car in self.parked_vehicles:
            (car.show if market else car.hide)()
        if not market:
            for kit in self.work_props:
                kit.hide()

    def teleport(self,x,y,heading=0):
        self.player.root.setPos(x,y,self.world.ground_z(x,y))
        self.player.root.setH(heading);self.heading=heading;self.velocity=Vec3(0)
        self.air=0;self.vz=0;self.has_camera=False
        self._cam_heading=heading;self._cam_pitch=self.pitch;self._player_heading=heading%360.0
        self._cam_aim=None

    def key(self,key,value):
        if key=='space' and value and self.active and self.air<=0:self.vz=3.8
        self.keys[key]=value

    def capture(self,on):
        if self.active==on:return
        self.active=on;self.has_camera=False
        if not on:
            for k in self.keys:self.keys[k]=False
            self.velocity=Vec3(0)
    def set_working(self,on):
        """Campaign hold-interaction: tilt the player into a working pose."""
        self.working=bool(on)
        if not on:
            self.player.root.setP(self._base_pitch)
    def set_interaction_pose(self,pose):
        """M3 pose from interaction_anim.pose_for(); None clears it."""
        self.interaction_pose=pose
    def set_action_pose(self,name,t=0.0,weight=1.0,carry=""):
        """Drive one articulated interaction pose (protagonist.action_pose).

        name=None clears it. t is progress/stroke phase. No root rotation is
        used: the skeleton bends at hips, spine and knees.
        """
        self._action_name=name;self._action_t=float(t)
        self._action_weight=max(0.0,min(1.0,float(weight)))
        if not name:
            self.player.clear_action()
            return
        self.player.set_action(action_pose(name,self._action_t,carry or self.carry_mode),
                               self._action_weight)
    def set_carry_mode(self,mode):
        self.carry_mode=mode or ""
    def toggle_tool(self,tool):
        """Compatibility shim: campaign selects tools via campaign_game."""
        return tool
        win=self.base.win
        if hasattr(win,'requestProperties'):
            props=WindowProperties();props.setCursorHidden(on);win.requestProperties(props)
            if on:win.movePointer(0,win.getXSize()//2,win.getYSize()//2)

    def move(self,dt):
        win=self.base.win
        if not getattr(self.base,'verify',False) and hasattr(win,'getPointer') and win.getProperties().getForeground():
            p=win.getPointer(0);cx=win.getXSize()//2;cy=win.getYSize()//2
            if p.getInWindow():
                self.heading-=(p.getX()-cx)*self.camera_sensitivity;self.pitch=max(-9,min(42,self.pitch+(p.getY()-cy)*self.camera_sensitivity*1.03))
                win.movePointer(0,cx,cy)
        self.heading+=(self.keys['arrow_left']-self.keys['arrow_right'])*dt*100
        ang=radians(self.heading);forward=Vec3(-sin(ang),cos(ang),0);right=Vec3(cos(ang),sin(ang),0)
        direction=forward*(self.keys['w']-self.keys['s'])+right*(self.keys['d']-self.keys['a'])
        if direction.lengthSquared()>0:direction.normalize()
        p=self.position
        depth=0.0
        if self.water_depth_provider:
            try:depth=max(0.0,float(self.water_depth_provider(p.x,p.y)))
            except Exception:depth=0.0
        base_speed=5.9 if self.keys['shift'] else (1.5 if self.keys['control'] else 3.15)
        # Heavy loads slow the walk and block sprinting.
        carry_factor={"pump":.62,"bag":.82,"rake":.95,"shovel":.95}.get(getattr(self,"carry_mode",""),1.0)
        if carry_factor<.7 and self.keys['shift']:
            base_speed=3.15
        base_speed*=carry_factor
        speed=capped_speed(base_speed,depth)
        # A working pose roots the engineer; movement cancels it cleanly.
        if getattr(self,"working",False) and direction.lengthSquared()>0:
            self.working=False
        if getattr(self,"working",False):
            speed=0.0
        desired=direction*speed
        has_input=direction.lengthSquared()>0
        accel=(13.0 if has_input else 18.0)*(.65 if depth>.02 else 1.0)
        nvx,nvy=approach_velocity(self.velocity.x,self.velocity.y,desired.x,desired.y,accel*dt)
        self.velocity=Vec3(nvx,nvy,self.velocity.z)
        if not has_input and self.velocity.length()<.08:self.velocity=Vec3(0,0,self.velocity.z)
        for axis in (0,1):
            proposed=Vec3(p);proposed[axis]+=self.velocity[axis]*dt
            radius=.23
            samples=max(1,int(abs(self.velocity[axis]*dt)/.16)+1)
            clear=True
            for step in range(1,samples+1):
                q=Vec3(p);q[axis]+=self.velocity[axis]*dt*step/samples
                if not all(self.world.walkable(q.x+dx,q.y+dy) for dx,dy in ((0,0),(radius,0),(-radius,0),(0,radius),(0,-radius))):
                    clear=False;break
            if clear:p=proposed
        self.vz-=9.81*dt;self.air=max(0,self.air+self.vz*dt)
        if self.air<=0:self.vz=0
        p.z=self.world.ground_z(p.x,p.y)+self.air;self.player.root.setPos(p)
        pace=self.velocity.length()
        if pace>.05:
            target=degrees(atan2(-self.velocity.x,self.velocity.y))
            self._player_heading=turn_toward_degrees(self._player_heading,target,dt)
            self.player.root.setH(self._player_heading)
        # M4: the whole body is posed by the articulated skeleton. The root
        # stays upright (no root pitch/crouch hack) so nothing can bend
        # backwards and no bend is faked by rotating the player node.
        self._base_pitch=0.0;self._work_pitch=0.0;self._crouch=0.0
        self.player.root.setP(0)
        self.phase+=dt*pace*3.1
        self.player.set_locomotion(pace)
        self.player.step(dt)
        self.player_animation=locomotion_state(pace)
        if pace>.5 and self.air<=0 and self.phase>=self.next_step:
            if 'steps' in self.sounds:self.sounds['steps'].play()
            self.next_step=self.phase+pi
        self._cam_heading=turn_toward_degrees(self._cam_heading,self.heading,dt,max_rate=720.0,rate=9.0)
        self._cam_pitch+=(self.pitch-self._cam_pitch)*(1-exp(-10*dt))
        cam_ang=radians(self._cam_heading)
        cam_forward=Vec3(-sin(cam_ang),cos(cam_ang),0);cam_right=Vec3(cos(cam_ang),sin(cam_ang),0)
        aim=p+Vec3(0,0,1.26)
        focus_distance=min(((contact.root.getPos()-p).length() for contact in self.contacts),default=99)
        target_distance=max(2.4,self.camera_distance-(.7 if focus_distance<5 else 0))
        if self.dialogue_focus is not None:
            fx,fy,fz=self.dialogue_focus
            aim=Vec3(aim.x+((p.x+fx)/2-aim.x)*.55,aim.y+((p.y+fy)/2-aim.y)*.55,1.3)
            target_distance=min(target_distance,3.4)
        self._cam_distance+=(target_distance-self._cam_distance)*(1-exp(-4*dt))
        elev=radians(self._cam_pitch)
        offset=-cam_forward*(self._cam_distance*cos(elev))+cam_right*self.shoulder+Vec3(0,0,self._cam_distance*sin(elev))
        dynamic_blocks=[]
        for car,dy,y,speed_value,*_current in self.traffic:
            position=car.getPos(self.root)
            ground=self.world.ground_z(position.x,position.y)
            radius=3.9 if speed_value<5 else 1.55
            top=2.75 if speed_value<5 else 1.85
            dynamic_blocks.append((position.x,position.y,radius,ground+.18,ground+top))
        for parked in self.parked_vehicles:
            position=parked.getPos(self.root)
            ground=self.world.ground_z(position.x,position.y)
            dynamic_blocks.append((position.x,position.y,1.4,ground+.15,ground+1.8))
        offset,distance,side=collision_aware_camera_offset(
            self.world.walkable,aim,offset,cam_right,[*self.world.camera_blocks,*dynamic_blocks])
        if distance<.48:distance=.48
        target_pos=aim+offset*distance
        target_pos.z=max(target_pos.z,self.world.ground_z(target_pos.x,target_pos.y)+.22)
        if self._cam_aim is None:self._cam_aim=Vec3(aim)
        else:self._cam_aim=self._cam_aim+(aim-self._cam_aim)*(1-exp(-12*dt))
        cam=self.base.camera
        if self.has_camera:cam.setPos(cam.getPos()+(target_pos-cam.getPos())*(1-exp(-14*dt)))
        else:cam.setPos(target_pos);self.has_camera=True
        cam.lookAt(self._cam_aim+cam_forward*1.05+cam_right*.26)

    def update(self,dt,active=True,storm=0.0):
        dt=min(max(dt,0),.1);self.clock+=dt
        self.capture(active)
        if active:self.move(dt)
        rain=max(0,min(1,storm))
        for i,entry in enumerate(self.walkers):
            person,x,y,dy,speed,wait=entry
            near_player=abs(x-self.position.x)<.7 and abs(y-self.position.y)<1.0
            wait=max(0,wait-dt)
            if near_player:wait=max(wait,.22)
            if wait<=0:
                next_y=y+dy*speed*(1-.22*rain)*dt
                if next_y>78 or next_y< -39 or not self.world.walkable(x,next_y):
                    dy=-dy;wait=1.2+(.5*((i*7)%4));next_y=y
                y=next_y
            entry[2:6]=[y,dy,speed,wait]
            xx=x+(.34 if x>0 else -.34)*rain
            person.root.setPos(xx,y,self.world.ground_z(xx,y));person.root.setH(0 if dy>0 else 180)
            person.pose(self.clock*speed*4+i,.58 if wait<=0 else 0)
        for person in self.contacts:
            person.update(dt,self.position,rain)
        self.vehicle_horn_cooldown=max(0,self.vehicle_horn_cooldown-dt)
        for entry in self.traffic:
            car,dy,y,speed,current_speed=entry
            x=self.traffic_lanes['positive_y' if dy>0 else 'negative_y']
            others=[other_y for other,other_dy,other_y,*_rest in self.traffic
                    if other is not car and other_dy==dy and abs(other.getX(self.root)-x)<.3]
            gap=min((traffic_gap_ahead(y,other_y,dy,self.traffic_length) for other_y in others),
                    default=self.traffic_length)
            signal_stop=(int(self.clock/9)%2==1 and (15<y<17 if dy>0 else 27<y<29))
            # Mission 03: the flooded underpass holds traffic until the
            # mission completes and the road is reopened.
            if getattr(self,"road_closed",False):
                signal_stop=signal_stop or (16<y<28)
            pedestrian_stop=(abs(self.position.x-x)<1.42 and
                             0<(self.position.y-y)*dy<(5.6 if speed<5 else 2.4))
            stopped=signal_stop or pedestrian_stop
            following=(max(0.0,min(1.0,(gap-3.0)/(self.traffic_headway-3.0)))
                       if traffic_should_brake(y,dy,others,signal_stop,
                           headway=self.traffic_headway,road_length=self.traffic_length) and not signal_stop
                       else (0.0 if signal_stop else 1.0))
            target_speed=0.0 if stopped else speed*following*(1-.55*rain)
            accel_limit=(4.5 if target_speed<current_speed else 2.2)*dt
            current_speed=approach_scalar(current_speed,target_speed,accel_limit)
            entry[4]=current_speed
            travelled=current_speed*dt
            y+=dy*travelled
            if y>self.traffic_y_max:y=self.traffic_y_min
            if y<self.traffic_y_min:y=self.traffic_y_max
            entry[2]=y;car.setPos(x,y,self.world.ground_z(x,y));car.setH(traffic_heading_degrees(dy))
            for wheel,radius in car.getPythonTag('wheel_rigs'):
                wheel.setP(wheel.getP()+wheel_spin_degrees(travelled,radius,dy))
            if signal_stop and self.vehicle_horn_cooldown<=0 and (car.getPos(self.root)-self.position).length()<18:
                mixer=getattr(self.base,'mixer',None)
                if mixer:mixer.play('vehicle_horn',position=tuple(car.getPos(self.base.render)))
                self.vehicle_horn_cooldown=24.0
        self.vehicle_audio_timer-=dt
        mixer=getattr(self.base,'mixer',None)
        if mixer and self.vehicle_audio_timer<=0:
            nearest=min(self.traffic,
                        key=lambda item:(item[0].getPos(self.root)-self.position).lengthSquared(),
                        default=None)
            if nearest:
                vehicle_pos=nearest[0].getPos(self.root)
                distance=(vehicle_pos-self.position).length()
                source=mixer.sources.get('vehicle_engine')
                if distance<48:
                    point=vehicle_pos+Vec3(0,0,.6)
                    if source and source.active:
                        mixer.move('vehicle_engine',(point.x,point.y,point.z))
                    else:
                        mixer.play('vehicle_engine',position=(point.x,point.y,point.z),loop=True)
                elif source and source.active:
                    mixer.stop('vehicle_engine')
            self.vehicle_audio_timer=.25
        if 'birds' in self.sounds:self.sounds['birds'].setVolume(self.env_volume*(1-.85*rain))
        if 'monsoon' in self.sounds:self.sounds['monsoon'].setVolume(self.env_volume*rain)

    def destroy(self):
        self.ignoreAll()
        for person in self.contacts:person.actor.cleanup()
        for sound in self.sounds.values():sound.stop()
        self.root.removeNode()
