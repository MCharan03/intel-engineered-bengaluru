"""Textured Bengaluru district, lighting and local transformation states."""
from __future__ import annotations

import math
from pathlib import Path
import random

from panda3d.core import (
    AmbientLight, DirectionalLight, Filename, Fog, Geom, GeomNode, GeomTriangles, Material,
    GeomVertexData, GeomVertexFormat, GeomVertexWriter, ModelPool, Texture, TexturePool, Vec3,
)
from terrain_field import terrain_z
from materials import apply as apply_material

ART = Path(__file__).resolve().parent / "assets" / "district"
TAU = 2 * math.pi


def rgb(hexcode):
    def linear(channel):
        value=int(hexcode[channel:channel+2],16)/255
        return value/12.92 if value<=.04045 else ((value+.055)/1.055)**2.4
    return tuple(linear(n) for n in (0, 2, 4))


def shade(c, f):
    return tuple(min(1, v*f) for v in c)


class Mesh:
    """Batch static architectural detail by material, retaining inspectable normals and UVs."""
    def __init__(self, parent):
        self.parent = parent
        self.groups = {}

    def face(self, points, c, tex="", uv=None):
        normal = (Vec3(*points[1])-Vec3(*points[0])).cross(Vec3(*points[2])-Vec3(*points[0]))
        if normal.lengthSquared() < 1e-12:
            return
        normal.normalize()
        if tex not in self.groups:
            data = GeomVertexData(tex or "paint", GeomVertexFormat.getV3n3c4t2(), Geom.UHStatic)
            prim = GeomTriangles(Geom.UHStatic)
            prim.setIndexType(Geom.NTUint32)
            self.groups[tex] = (data,prim,*[GeomVertexWriter(data,n) for n in ("vertex","normal","color","texcoord")])
        data,prim,pos,nrm,col,tc = self.groups[tex]
        first=data.getNumRows()
        if uv is None: uv=((0,0),(1,0),(1,1),(0,1))
        for point,coords in zip(points,uv):
            pos.addData3(*point);nrm.addData3(normal);col.addData4(*c,1);tc.addData2(*coords)
        for i in range(1,len(points)-1):
            prim.addVertices(first,first+i,first+i+1)

    def box(self,x,y,z,w,l,h,c,tex=""):
        a,b=x-w/2,x+w/2; d,e=y-l/2,y+l/2; f=z+h
        self.face([(a,d,z),(b,d,z),(b,d,f),(a,d,f)],shade(c,.94),tex)
        self.face([(b,e,z),(a,e,z),(a,e,f),(b,e,f)],c,tex)
        self.face([(a,e,z),(a,d,z),(a,d,f),(a,e,f)],shade(c,.92),tex)
        self.face([(b,d,z),(b,e,z),(b,e,f),(b,d,f)],c,tex)
        self.face([(a,d,f),(b,d,f),(b,e,f),(a,e,f)],shade(c,1.035),tex)
        if z>1:
            self.face([(a,e,z),(b,e,z),(b,d,z),(a,d,z)],shade(c,.72),tex)

    def pipe(self,a,b,r,s,c,n=8):
        p,q=Vec3(*a),Vec3(*b)
        axis=q-p
        if axis.lengthSquared()<1e-8:return
        axis.normalize()
        other=Vec3(1,0,0) if abs(axis.x)<.9 else Vec3(0,1,0)
        u=axis.cross(other).normalized(); v=axis.cross(u)
        ring=[u*math.cos(i*TAU/n)+v*math.sin(i*TAU/n) for i in range(n)]
        for i,t in enumerate(ring):
            k=ring[(i+1)%n]
            self.face([p+t*r,p+k*r,q+k*s,q+t*s],c)
        for i in range(1,n-1): self.face([q+ring[0]*s,q+ring[i]*s,q+ring[i+1]*s],c)

    def finish(self,name):
        root=self.parent.attachNewNode(name)
        for label,(data,prim,*_) in self.groups.items():
            geom=Geom(data);geom.addPrimitive(prim)
            node=GeomNode(label or name);node.addGeom(geom)
            obj=root.attachNewNode(node);obj.setTwoSided(True)
            if label:
                filename=ART/(label+(".png" if label.startswith(("sign","leaves","shade")) else ".jpg"))
                tx=TexturePool.loadTexture(Filename.fromOsSpecific(str(filename)))
                if tx:
                    # All textures here are authored color/albedo images, not linear data maps.
                    tx.setFormat(Texture.F_srgb_alpha if tx.getNumComponents()==4 else Texture.F_srgb)
                    tx.setMinfilter(Texture.FTLinearMipmapLinear);tx.setMagfilter(Texture.FTLinear)
                    tx.setAnisotropicDegree(4);obj.setTexture(tx,1)
                preset={"asphalt":"asphalt","stone":"concrete","plaster":"weathered_plaster",
                        "brick":"brick","water":"water","soil":"soil","glass":"glass",
                        "shade":"fabric"}.get(label)
                if preset:apply_material(obj,preset)
                if label.startswith("leaves"):
                    from panda3d.core import TransparencyAttrib
                    obj.setTransparency(TransparencyAttrib.MBinary)
                elif label=="shade":
                    obj.setTransparency(True);obj.setDepthWrite(False);obj.setLightOff()
        return root


class World:
    def __init__(self,render):
        self.render=render
        self.root=render.attachNewNode("Kere Market district")
        self._gz=World.market_ground_z
        self._walk=self._market_walkable
        self.bounds=(-22.0, 36.0, -42.0, 81.0)
        self.active_district="market"
        self.rng=random.Random(427)
        self.blocks=[]
        self.camera_blocks=[]
        self.works={}
        self.old={}
        self.wet=-1
        self.restored=False
        self.weather_time=0.0
        self.clear_sky=TexturePool.loadTexture(Filename.fromOsSpecific(str(ART/"sky.jpg")))
        self.storm_sky=TexturePool.loadTexture(Filename.fromOsSpecific(str(ART/"storm_sky.jpg")))
        self._atmosphere()
        m=Mesh(self.root)
        self._street(m);self._buildings(m);self._furniture(m);self._lake(m)
        self.district=m.finish("Kere Market")
        self._licensed_props()
        self.road=self.district.find("**/asphalt")
        self.road_material=Material("weather-responsive asphalt")
        self.road_material.setDiffuse((.72,.74,.72,1))
        self.road_material.setAmbient((.20,.22,.21,1))
        self.road_material.setSpecular((.12,.14,.13,1))
        self.road_material.setShininess(20)
        if not self.road.isEmpty():self.road.setMaterial(self.road_material,1)
        lake=self.district.find("**/water")
        if not lake.isEmpty():
            lake_mat=Material("permanent lake water")
            lake_mat.setDiffuse((.72,.84,.76,1));lake_mat.setAmbient((.24,.32,.28,1))
            lake_mat.setSpecular((.16,.22,.19,1));lake_mat.setShininess(30)
            lake.setMaterial(lake_mat,1)
        self._improvements()
        self._build_profiles()

    # ------------------------------------------------------- districts
    def _build_profiles(self):
        """Register the three playable districts and activate the market.

        M4.1: the market keeps its shipped geometry; the residential lanes and
        the underpass are separate loadable roots built in ``districts.py``.
        Only one root is visible at a time, and ``ground_z``/``walkable``
        follow the active district, so collision, navigation, the minimap and
        the flood sheet all stay in the same coordinate space.
        """
        self.market_root = self.root
        self.market_district = self.district
        self.market_road = self.road
        self.market_blocks = self.blocks
        self.market_camera_blocks = self.camera_blocks
        self.market_works = self.works
        self.market_old = self.old
        self.profiles = {
            "market": dict(root=self.market_root, district=self.market_district,
                           road=self.market_road, ground_z=World.market_ground_z,
                           walkable=self._market_walkable, blocks=self.market_blocks,
                           camera_blocks=self.market_camera_blocks,
                           works=self.market_works, old=self.market_old,
                           bounds=(-22.0, 36.0, -42.0, 81.0), name="Kere Market"),
        }
        try:
            from districts import build_residential, build_underpass
            self.profiles["residential"] = build_residential(self)
            self.profiles["underpass"] = build_underpass(self)
        except Exception as error:  # a broken district must not stop the game
            print("M4.1 district build failed:", error, flush=True)
        self.active_district = "market"
        for key, profile in self.profiles.items():
            if key != "market":
                profile["root"].hide()

    def set_district(self, key):
        """Show one district and point every query at its geometry."""
        if key not in self.profiles:
            key = "market"
        if key == self.active_district:
            return self.profiles[key]
        self.profiles[self.active_district]["root"].hide()
        profile = self.profiles[key]
        profile["root"].show()
        self.active_district = key
        self.district = profile["district"]
        self.road = profile["road"]
        self.blocks = profile["blocks"]
        self.camera_blocks = profile["camera_blocks"]
        self.works = profile["works"]
        self.old = profile["old"]
        self._gz = profile["ground_z"]
        self._walk = profile["walkable"]
        self.bounds = profile["bounds"]
        self.wet = -1
        return profile

    @property
    def district_name(self):
        return self.profiles[self.active_district]["name"]

    @property
    def district_bounds(self):
        return self.profiles[self.active_district]["bounds"]

    @staticmethod
    def market_ground_z(x,y):
        if 5.0<abs(x)<19 and abs(y-22)>4.3:
            return terrain_z(x,y)+.135
        return terrain_z(x,y)

    def ground_z(self,x,y):
        return self._gz(x,y)

    def _market_walkable(self,x,y):
        if not (-41 < y < 80):return False
        inside=-8.85<x<8.85
        inside |= -16.1<x<-8 and -24.6<y<-19.4
        inside |= abs(y-22)<3.9 and -21<x<21
        inside |= 6<x<9.7 and 40<y<75
        inside |= 19.0<x<26.4 and -20<y<36
        inside |= 8.85<x<26.4 and 18.1<y<25.9
        return inside and all((x-a)**2+(y-b)**2>r*r for a,b,r in self.blocks)

    def walkable(self,x,y):
        return self._walk(x,y)

    def _licensed_props(self):
        """Place shipped CC0 glTF conversion meshes at real scale near active sites."""
        root=self.root.attachNewNode("Poly Haven market props")
        assets=(
            ("painted_wooden_bench",(8.0,46.8),(8.0,58.2),.98),
            ("painted_wooden_bench",(8.0,65.0),(8.0,70.0),.95),
            ("wooden_crate_02",(8.1,-4.2),(8.8,-4.2),.88),
            ("plastic_crate_01",(8.25,-3.6),(8.9,-3.6),1.05),
            ("wooden_crate_02",(8.1,3.8),(8.8,3.8),.78),
            ("plastic_crate_01",(8.2,4.4),(8.9,4.4),.96),
            ("concrete_road_barrier",(-4.8,35.6),(-4.8,36.6),.91),
            ("cement_bag",(-4.5,35.8),(-4.3,35.8),1.8),
            ("cement_bag",(-4.2,35.8),(-4.3,36.1),1.8),
        )
        for model_name,(x,y),(tx,ty),scale in assets:
            source=Filename.fromOsSpecific(str(ART/(model_name+".bam")))
            model=ModelPool.loadModel(source)
            if model is None:continue
            prop=root.attachNewNode(model.makeCopy())
            prop.setPos(x,y,self.ground_z(x,y)+.018)
            prop.setH(math.degrees(math.atan2(tx-x,ty-y)))
            prop.setScale(scale)
            self.blocks.append((x,y,.4 if "bench" in model_name else .3))
        shrub=ModelPool.loadModel(Filename.fromOsSpecific(str(ART/"shrub_02.bam")))
        if shrub is not None:
            for x,y in [(7.8,47.7),(8.0,50.3),(8.0,61.1),(8.0,67.0),(-8.0,39.0)]:
                prop=root.attachNewNode(shrub.makeCopy())
                prop.setPos(x,y,self.ground_z(x,y))
                prop.setScale(.55)
                self.blocks.append((x,y,.34))

    def _atmosphere(self):
        # The sky dome and the lights belong to the whole renderer, not to one
        # district root, so they survive a district switch (M4.1).
        m=Mesh(self.render)
        for i in range(56):
            a,b=i*TAU/56,(i+1)*TAU/56
            for j in range(8):
                l=-.16+j*1.72/8;h=l+1.72/8
                def p(ang,e):
                    return (240*math.cos(e)*math.cos(ang),240*math.cos(e)*math.sin(ang),240*math.sin(e))
                m.face([p(a,l),p(b,l),p(b,h),p(a,h)],(1,1,1),"sky",
                       [(i/56,j/8),((i+1)/56,j/8),((i+1)/56,(j+1)/8),(i/56,(j+1)/8)])
        self.sky=m.finish("Monsoon sky")
        self.sky.setLightOff();self.sky.setFogOff();self.sky.setDepthWrite(False);self.sky.setBin("background",0)
        self.sky.reparentTo(self.render)
        # Keep daylight street sightlines clear; monsoon weather raises fog later.
        self.fog=Fog("morning humidity");self.fog.setColor(.74,.78,.76);self.fog.setExpDensity(.00135)
        self.render.setFog(self.fog)
        self.sun=DirectionalLight("eastern sun");self.sun.setColor((1.08,.96,.78,1))
        src=self.render.attachNewNode(self.sun);src.setHpr(-52,-43,0);self.render.setLight(src)
        self.sun_path=src
        self.fill=AmbientLight("skylight");self.fill.setColor((.49,.54,.58,1));self.render.setLight(self.render.attachNewNode(self.fill))

    def _ground(self,m,x0,x1,y0,y1,c,tex,off=0,scale=3):
        nx=max(1,math.ceil((x1-x0)/2));ny=max(1,math.ceil((y1-y0)/2))
        for i in range(nx):
            a=x0+(x1-x0)*i/nx;b=x0+(x1-x0)*(i+1)/nx
            for j in range(ny):
                d=y0+(y1-y0)*j/ny;e=y0+(y1-y0)*(j+1)/ny
                pts=[(a,d),(b,d),(b,e),(a,e)]
                m.face([(x,y,terrain_z(x,y)+off) for x,y in pts],c,tex,[(x/scale,y/scale) for x,y in pts])

    def _street(self,m):
        # The primary road and sidewalks conform to the same grade used by the flood solver.
        self._ground(m,-5,5,-58,99,(1,1,1),"asphalt")
        # M4.1 side street: a service lane behind the east frontage, joined to
        # the cross street. It adds a second turn, a waste yard and two more
        # accessible kerb drains without moving the shipped market geometry.
        self._ground(m,8.85,26.4,18.1,25.9,(1,1,1),"asphalt")
        self._ground(m,19.0,26.4,-20,36,(1,1,1),"asphalt")
        for y in range(-18,35,6):
            m.box(22.7,y,terrain_z(22.7,y)+.019,.10,2.2,.012,rgb("d1c4a2"))
        for x in range(20,26,2):
            m.box(x,22,terrain_z(x,22)+.019,1.6,.10,.012,rgb("d1c4a2"))
        for side in [-1,1]:
            a,b=sorted([side*5,side*56])
            self._ground(m,a,b,17.7,26.3,(1,1,1),"asphalt")
            a,b=sorted([side*5,side*10.1])
            for lo,hi in [(-58,17.7),(26.3,100)]:
                self._ground(m,a,b,lo,hi,(1,1,1),"stone",.135,3)
            for i in range(-54,96):
                if 17<=i<=26: continue
                z=terrain_z(side*5,i+.5)
                c=rgb("d1c8aa") if i%4<2 else rgb("827c64")
                m.box(side*5,i+.5,z-.08,.19,.985,.217,c)
            for y in [17.0,26.9]:
                for x in range(0,5):
                    xx=side*(x+.48)
                    m.box(xx,y,terrain_z(xx,y)+.018,.60,1.6,.012,rgb("d7d1bd"))
        for y in range(-54,96,6):
            if 13<y<30: continue
            m.box(0,y,terrain_z(0,y)+.019,.10,2.2,.012,rgb("d1c4a2"))
        for s in [-1,1]:
            for j in range(-50,94,2):
                if 16<j<28: continue
                x=s*4.77
                m.box(x,j,terrain_z(x,j)+.018,.06,1.99,.01,rgb("c8bca3"))
        m.box(0,10,-1.3,240,260,.36,rgb("928e6e"),"soil")

    def _buildings(self,m):
        for s,rows in [(-1,[(-42,10,1),(-31.6,9.6,3),(-22,9,2),(-11.4,11,7),(.4,11.4,5),(11.8,10,4),(32,10,1),(44,13,3),(56.5,11.2,9),(68.5,12,5),(82,13,7)]),
                       (1,[(-42,11,5),(-30,11,1),(-18,11,9),(-6,12,0),(6.7,12.2,6),(14.5,3,7),(32,10,4),(83,12,3)])]:
            for j,(y,width,shop) in enumerate(rows):
                if shop==2:self._centre(m,y,width)
                else:self._house(m,s,y,width,shop,j)
        # Depth behind the main frontage and across each sightline.
        for s in [-1,1]:
            for j in range(10):
                y=-57+j*17
                x=s*(32+self.rng.uniform(-4,8));w=self.rng.uniform(9,17);h=self.rng.uniform(8,28)
                if s==1 and 34<y<79:x+=25
                self._tower(m,x,y,w,self.rng.uniform(8,15),h)
        for i in range(7):
            self._tower(m,-49+17*i,100+self.rng.uniform(0,11),12,11,self.rng.uniform(8,20))
        self._tower(m,-2,-55,12,8,9)

    def _tower(self,m,x,y,w,l,h):
        c=self.rng.choice([rgb("a8b3af"),rgb("c5b399"),rgb("c5c4ac"),rgb("b3a58e")])
        m.box(x,y,-.7,w,l,h,c,"plaster")
        for z in range(2,int(h-1),3):
            for i in range(1,int(w/2)):
                m.box(x-w/2+i*2,y-l/2-.015,z,1.15,.08,1.1,rgb("637d80"))
            m.box(x,y,z+1.4,w+.17,l+.17,.15,shade(c,.75))
        m.box(x+.6,y,h-.7,w*.36,l*.52,1.6,shade(c,.9))

    def _house(self,m,s,y,w,shop,index):
        r=self.rng
        front=9.55+r.uniform(-.25,.42);depth=r.uniform(6.2,9);base=self.ground_z(s*front,y)
        levels=r.choice([2,2,3,3,4]);floor=2.85
        c=r.choice([rgb("ccb39b"),rgb("95b8ab"),rgb("e2c6a2"),rgb("ddb393"),rgb("b9bdac"),rgb("e3cfa6"),rgb("b6c5c0")])
        trim=shade(c,.79); cream=rgb("e0d4b8");steel=rgb("495557")
        def box(d,u,z,a,b,h,col,tex=""):
            m.box(s*(front+d),y+u,base+z,a,b,h,col,tex)
        # Recessed, inhabited ground-floor shop openings.
        box(depth/2+.95,0,0,depth-1.9,w,3.3,shade(c,.86),"brick" if shop else "plaster")
        for u in [-w/2+.16,w/2-.16]:box(.85,u,0,1.9,.32,3.35,c,"plaster")
        units=max(1,int(w/3));span=(w-.4)/units
        for k in range(units):
            u=-w/2+.2+span*(k+.5)
            if (k+shop)%4==2:
                box(.15,u,.13,.12,span-.17,2.49,rgb("b1b3a1"),"shutter")
            else:
                box(1.64,u,.12,.1,span-.15,2.58,rgb("444644"))
                for shelf in [.29,.85,1.45,2.0]:
                    box(.99,u,shelf,.8,span-.2,.065,rgb("90775c"))
                    for item in range(max(2,int(span*3))):
                        v=u-span*.41+item*.32
                        if v>u+span*.45:break
                        box(.81+r.random()*.14,v,shelf+.07,.20,.17+r.random()*.10,.17+r.random()*.23,
                            r.choice([rgb("bcb38f"),rgb("9b4e3a"),rgb("aa9247"),rgb("6c8a75"),rgb("c89b73")]))
            box(.05,u-span/2,.01,.31,.18,3.12,shade(c,1.03))
        box(0,0,2.71,.34,w, .83,rgb("443d35"))
        self._sign(m,s,front-.19,y,base+2.77,w-.36,.7,shop)
        # Put the already-shipped local shop photographs behind selected shop
        # openings. They act as deep interior views, so existing facade work
        # gets distinct carpentry, decor and phone-shop identities without
        # adding new meshes or rebuilding the block layout.
        shop_views={0:"phone_shop0",1:"decor_shop0",3:"carpentry_shop_010",
                    4:"decor_shop1",5:"phone_shop1",6:"carpentry_shop_011",
                    8:"decor_shop0"}
        view=shop_views.get(shop)
        if view:
            vx=s*(front+depth-1.93);lo=y-w*.31;hi=y+w*.31
            corners=[(vx,lo,base+.40),(vx,hi,base+.40),
                     (vx,hi,base+2.42),(vx,lo,base+2.42)]
            if s>0:corners.reverse()
            m.face(corners,(1,1,1),view)
        # Wall with projecting slab bands, separate kitchen and living-room windows.
        box(depth/2,0,3.40,depth,w,levels*floor,c,"plaster")
        for level in range(levels):
            z=3.42+level*floor
            box(-.05,0,z,.31,w+.16,.15,cream)
            for k in range(units):
                u=-w/2+.28+(k+.5)*(w-.56)/units
                ww=min(2.07,span*.74)
                box(-.07,u,z+.56,.14,ww+.19,1.60,trim)
                box(-.16,u,z+.65,.12,ww,1.42,rgb("e4e1d0"),"glass")
                box(-.24,u,z+.65,.065,.055,1.42,steel)
                box(-.24,u,z+1.61,.055,ww,.056,steel)
                box(-.18,u,z+.50,.48,ww+.34,.11,cream)
                box(-.24,u,z+2.17,.67,ww+.42,.12,cream)
                if (level+k+shop)%3==0:
                    box(-.42,u,z+.24,1.04,ww+.63,.15,cream)
                    for v in [-1,1]:box(-.43,u+v*(ww+.54)/2,z+.35,.92,.09,.75,trim)
                    for jj in range(8):
                        box(-.93,u-ww*.56+jj*ww*.16,z+.37,.03,.035,.76,steel)
                    for hh in [.65,1.1]:box(-.93,u,z+hh,.056,ww+.64,.054,steel)
                if (level+k+index)%5==1:
                    box(-.22,u+ww*.42,z+.1,.46,.65,.36,rgb("babab0"),"shutter")
        roof=3.40+levels*floor
        box(depth/2,0,roof,depth+.45,w+.43,.22,cream)
        box(.03,0,roof+.19,.22,w+.16,.48,c)
        for u in [-w/2,w/2]:box(depth/2,u,roof+.20,depth,.16,.48,c)
        box(depth*.68,w*.19,roof+.2,2.9,3.05,1.60,shade(c,.92),"plaster")
        tank=(s*(front+depth*.61),y-w*.21,base+roof+.23)
        self._tank(m,*tank,r.uniform(.62,.82))
        # Striped fabric extending toward the street, with a scalloped valance.
        if w>5 and shop not in [7,9]:
            aw=r.choice([rgb("ae6946"),rgb("326e65"),rgb("b68c46"),rgb("806d59")])
            cnt=max(6,int(w/.46));step=(w-.38)/cnt
            for k in range(cnt):
                a=y-w/2+.19+k*step;b=a+step
                color=aw if k%2==0 else rgb("d6c6a4")
                m.face([(s*(front-.2),a,base+2.73),(s*(front-1.35),a,base+2.39),(s*(front-1.35),b,base+2.39),(s*(front-.2),b,base+2.73)],color)
                m.face([(s*(front-1.35),a,base+2.39),(s*(front-1.35),a,base+2.23),(s*(front-1.35),b,base+2.23),(s*(front-1.35),b,base+2.39)],shade(color,.83))
        # Rain leader, cable junction and service balcony.
        box(-.14,-w*.47,.05,.1,.12,roof-.08,shade(c,.7))
        box(-.21,-w*.43,1.2,.33,.41,.57,rgb("747d74"))

    def _sign(self,m,s,front,y,z,w,h,kind):
        x=s*front;left=y-s*w/2;right=y+s*w/2
        # Viewed from the pavement, image-right is -Y on the east frontage.
        m.face([(x,right,z),(x,left,z),(x,left,z+h),(x,right,z+h)],(1,1,1),f"sign{kind}")

    @staticmethod
    def _tank(m,x,y,z,rad):
        color=rgb("414b4c")
        m.pipe((x,y,z),(x,y,z+1.28),rad,rad,color,14)
        m.pipe((x,y,z+1.28),(x,y,z+1.47),rad,rad*.62,color,14)
        for dz in [.22,.58,.96]:
            m.pipe((x,y,z+dz),(x,y,z+dz+.055),rad*1.045,rad*1.045,rgb("4c5554"),14)

    def _centre(self,m,y,w):
        x=-13.5;z=self.ground_z(-10,y);c=rgb("d5c8ac");dark=rgb("354b4d")
        m.box(x,y,z-.05,9,w,.1,c,"stone")
        m.box(x-4.3,y,z,.30,w,3.5,c,"plaster")
        for sign in [-1,1]:m.box(x,y+sign*w/2,z,8.8,.30,3.5,c,"plaster")
        m.box(x,y,z+3.45,9.8,w+.4,.34,c)
        m.box(x,y,z+3.79,8.9,w,4.5,rgb("89a9a4"),"glass")
        for j in range(10):m.box(-8.93,y-w/2+.43+j*(w-.8)/9,z+3.8,.27,.11,4.47,dark)
        m.box(x,y,z+8.29,9.1,w+.3,.21,c)
        for v in [-w*.43,w*.43]:m.box(-9.07,y+v,z,.38,.29,3.45,dark)
        self._sign(m,-1,8.63,y,z+2.74,w-.55,.76,2)
        m.box(-16.9,y,z+.92,.28,4.8,1.9,dark)
        self._sign(m,-1,16.70,y,z+1.27,4.49,1.02,2)
        for d in [-1,1]:
            m.box(-15,y+d*2,z+.73,1.43,1.03,.12,rgb("c2ad83"))
            m.box(-15,y+d*2,z,.31,.39,.73,dark)

    def _tree(self,m,x,y,h,species=0,collision=True):
        r=self.rng;z=self.ground_z(x,y);col=rgb("726451")
        sway=r.uniform(-.35,.35);width=h*r.uniform(.33,.45)
        trunk=(x+sway,y,z+h*.47)
        m.pipe((x,y,z),trunk,h*.033,h*.019,col,10)
        self.camera_blocks.append((x,y,max(.95,h*.27),z+.45,z+h*1.12))
        if collision:self.blocks.append((x,y,.38))
        # Root flare and secondary branches continue into the crown.
        for j in range(5):
            a=j*TAU/5+.35;dx,dy=math.cos(a),math.sin(a)
            m.pipe((x+dx*.33,y+dy*.33,z+.015),(x,y,z+.83),h*.012,h*.014,col,5)
        for j in range(8):
            a=j*TAU/8+r.uniform(-.3,.3);rad=width*r.uniform(.43,.84)
            cx=x+math.cos(a)*rad;cy=y+math.sin(a)*rad;cz=z+h*r.uniform(.61,.86)
            mid=((cx+x)*.5,(cy+y)*.5,cz-h*.12)
            m.pipe(trunk,mid,h*.016,h*.012,col,7);m.pipe(mid,(cx,cy,cz),h*.012,.045,col,6)
            for k in range(2):
                ang=a+k*1.4;dx=math.cos(ang)*width*.74;dy=math.sin(ang)*width*.74
                dh=h*r.uniform(.16,.24)
                m.face([(cx-dx,cy-dy,cz-dh),(cx+dx,cy+dy,cz-dh),(cx+dx,cy+dy,cz+dh),(cx-dx,cy-dy,cz+dh)],
                       shade((1,1,1),r.uniform(.88,1.08)),f"leaves{species}")
        # Ground contact dapple follows the local road grade.
        xx=x+1.8;yy=y+1.2
        p=[(xx-width,yy-width),(xx+width,yy-width),(xx+width,yy+width),(xx-width,yy+width)]
        m.face([(px,py,self.ground_z(px,py)+.026) for px,py in p],(1,1,1),"shade")

    def _furniture(self,m):
        r=self.rng;steel=rgb("526365");cream=rgb("d9cfb7")
        for s,ys in [(-1,[-38,-29,-13,2,13,33,49,70]),(1,[-37,-21,-11,8,31,43,63,76])]:
            for i,y in enumerate(ys):
                # M4.1: keep a clear walking gap between the tree pit and the
                # kerb edge (8.85 m) so the pavement is never blocked.
                x=s*r.uniform(7.15,7.55)
                if y<40 or s<0:
                    m.box(x,y,self.ground_z(x,y)+.012,1.1,1.3,.035,rgb("6f6653"),"soil")
                self._tree(m,x,y,r.uniform(5.4,8.3),i%3)
        for s in [-1,1]:
            for j in range(5):
                y=-40+j*28+(0 if s==1 else 8);x=s*5.46;z=self.ground_z(x,y)
                m.pipe((x,y,z),(x,y,z+5.8),.09,.048,steel,8)
                m.pipe((x,y,z+5.4),(x-s*.86,y,z+6.06),.05,.045,steel,6)
                m.box(x-s*1.06,y,z+6.04,.66,.29,.095,steel)
                m.box(x-s*1.06,y,z+6.016,.54,.23,.025,rgb("f5dd98"))
                self.blocks.append((x,y,.3))
        # Slender distribution poles with crossarms, porcelain insulators and sagging cables.
        poles=[-43,-12,16,48,81]
        for y in poles:
            x=-8.40;z=self.ground_z(x,y)
            m.pipe((x,y,z),(x+.10,y,z+7.36),.135,.086,rgb("968d77"),9)
            m.box(x,y,z+6.83,1.75,.13,.13,steel)
            for xx in [-.7,0,.7]:m.pipe((x+xx,y,z+6.93),(x+xx,y,z+7.13),.072,.068,cream,7)
        for a,b in zip(poles,poles[1:]):
            for offset in [-.7,0,.7]:
                last=None
                for i in range(9):
                    t=i/8;y=a+t*(b-a);x=-8.40+offset
                    p=(x,y,self.ground_z(x,y)+7.13-.48*4*t*(1-t))
                    if last:m.pipe(last,p,.015,.015,rgb("47504b"),4)
                    last=p
        for s,y in [(1,17),(-1,27)]:
            x=s*5.36;z=self.ground_z(x,y)
            m.pipe((x,y,z),(x,y,z+3.7),.081,.053,steel)
            m.box(x,y,z+2.7,.36,.29,.95,rgb("343c39"))
            for j,col in enumerate(["528365","b49a53","bc674e"]):
                m.pipe((x,y-s*.13,z+2.88+j*.285),(x,y-s*.20,z+2.88+j*.285),.096,.095,rgb(col),12)
        self._bus_stop(m,-7.9,31)
        self._market(m,7.92,-3)
        self._market(m,8.1,4.5)
        for s,y in [(-1,-3),(1,-17),(-1,40),(1,36)]:
            x=s*5.65;z=self.ground_z(x,y)
            m.pipe((x,y,z),(x,y,z+.82),.25,.27,rgb("4f7367"),10)
            m.pipe((x,y,z+.82),(x,y,z+.89),.28,.28,steel,10)
        for y in [-3,8,37,51]:
            x=4.61;z=terrain_z(x,y)+.032
            m.box(x,y,z,.55,1.26,.017,rgb("353e3d"))
            for j in range(11):m.box(x,y-.58+j*.115,z+.016,.5,.032,.014,steel)

    def _bus_stop(self,m,x,y):
        z=self.ground_z(x,y);c=rgb("466a64")
        for u in [-1.85,1.85]:
            m.pipe((x-.32,y+u,z),(x-.32,y+u,z+2.43),.065,.065,c)
        m.box(x,y,z+2.43,1.55,4.5,.16,c)
        m.box(x+.68,y,z+2.24,.10,4.5,.23,rgb("d0b977"))
        for u in [-1.25,1.25]:m.box(x,y+u,z,.39,.14,.42,c)
        for j in range(3):m.box(x-.14+j*.15,y,z+.45,.135,3.35,.075,rgb("886f52"))
        m.box(x-.33,y,z+.71,.09,3.37,.3,rgb("967958"))
        self.blocks.append((x,y,1.0))

    def _market(self,m,x,y):
        r=self.rng;z=self.ground_z(x,y);wood=rgb("8e7352")
        for dx in [-.39,.39]:
            for dy in [-1.03,1.03]:
                m.box(x+dx,y+dy,z,.07,.07,.78,wood)
                m.pipe((x+dx-.05,y+dy,z+.16),(x+dx+.05,y+dy,z+.16),.17,.17,rgb("404443"),10)
        m.box(x,y,z+.76,.98,2.37,.13,wood)
        for k,col in enumerate(["d4b259","c9923d","bf6843","869255","e3d9b1"]):
            u=y-1.04+k*.43
            m.box(x,u,z+.89,.83,.40,.14,rgb("a58961"))
            for j in range(12):
                cx=x+r.uniform(-.30,.31);cy=u+r.uniform(-.12,.12);cz=z+1.02+r.uniform(0,.06);rr=r.uniform(.055,.105)
                m.pipe((cx,cy,cz),(cx,cy,cz+rr*.72),rr,rr*.56,shade(rgb(col),r.uniform(.84,1.1)),6)
        self.blocks.append((x,y,.79))

    def _lake(self,m):
        bank=rgb("8a9072")
        self._ground(m,10.0,35,39,76,bank,"soil",-.35,3)
        self._ground(m,10.6,35,40,75,rgb("b4cfbb"),"water",-.21,7)
        for i in range(200):
            x=self.rng.uniform(11,33);y=self.rng.uniform(40.4,74.7)
            w=self.rng.uniform(.13,.85);z=terrain_z(x,y)-.197
            m.face([(x-w,y,z),(x+w,y+.05,z),(x+w*.3,y+.09,z)],self.rng.choice([rgb("74958b"),rgb("849e91"),rgb("7b988f")]))
        for y in range(40,76,2):
            x=9.85;z=self.ground_z(x,y)
            m.box(x,y,z-.28,.28,2.01,.50,rgb("a59a80"),"plaster")
            m.pipe((x,y,z+.21),(x,y,z+.94),.047,.047,rgb("616f61"))
            for h in [.55,.9]:
                m.pipe((x,y,z+h),(x,y+2,self.ground_z(x,y+2)+h),.035,.035,rgb("657764"),6)
        for x in [10.4,14,19,25,32]:
            for y in [38.6,76.5]:
                self._tree(m,x,y,self.rng.uniform(4.2,6.1),1,False)
        for y in range(43,75,5):
            self._tree(m,35,y,self.rng.uniform(5.4,7.2),2,False)
        x=9.55;y=44;z=self.ground_z(x,y)
        m.box(x,y,z+.95,.16,2.4,1.01,rgb("476658"))
        self._sign(m,1,x-.085,y,z+1.11,2.30,.67,8)
        for dy in [-.86,.86]:m.box(x,y+dy,z,.075,.1,1.03,rgb("695d48"))

    def _improvements(self):
        for key in ("drain","signal","lake"):
            m=Mesh(self.root);old=Mesh(self.root)
            if key=="drain":
                # Open, inspectable inlet with a concrete rim and removable steel bars.
                x=4.63;y=-3.06;z=self.ground_z(x,y)+.006
                m.box(x,y,z,.80,1.20,.035,rgb("282c29"))
                m.box(x-.44,y,z+.015,.10,1.34,.12,rgb("77766a"),"plaster")
                m.box(x+.44,y,z+.015,.10,1.34,.12,rgb("77766a"),"plaster")
                for yy in (y-.64,y+.64):m.box(x,yy,z+.016,.96,.11,.12,rgb("77766a"),"plaster")
                for dx in (-.30,-.15,0,.15,.30):
                    m.box(x+dx,y,z+.045,.035,1.10,.035,rgb("494e49"))
                for j in range(45):
                    x=self.rng.uniform(4.35,4.91);y=self.rng.uniform(-3.55,-2.45);z=terrain_z(x,y)+.09
                    old.face([(x-.07,y,z),(x,y-.05,z+.014),(x+.08,y+.05,z)],rgb("837a49"))
                for y in [-4.6,-1.5]:
                    x=5.7;z=self.ground_z(x,y)
                    m.box(x,y,z,.62,.73,.35,rgb("ac8368"),"plaster")
                    self._shrub(m,x,y,z+.35)
            if key=="signal":
                for x in [-5.48,5.48]:
                    for y in [17,27]:
                        z=self.ground_z(x,y)
                        m.box(x,y,z+.02,.8,1.2,.04,rgb("c4a64f"))
                        for i in range(5):
                            m.box(x-.31+i*.15,y,z+.06,.033,1.08,.009,rgb("a58c47"))
                for y in [19.6,24.4]:
                    m.box(0,y,terrain_z(0,y)+.027,8.6,.15,.014,rgb("d7cdab"))
            if key=="lake":
                for y in [47,50,53,56,59,62]:
                    x=9.26;z=self.ground_z(x,y)
                    m.box(x,y,z,.87,2.7,.22,rgb("9d856c"),"plaster")
                    for j in range(5):self._shrub(m,x+self.rng.uniform(-.16,.16),y-1.02+.52*j,z+.23)
            self.works[key]=m.finish(key+" completed");self.works[key].hide()
            self.old[key]=old.finish(key+" original")

    def _shrub(self,m,x,y,z):
        foliage=[rgb("536b46"),rgb("667d4c"),rgb("788954"),rgb("4c6548")]
        for i in range(25):
            a=self.rng.random()*TAU;d=self.rng.uniform(.10,.36);h=self.rng.uniform(.22,.62)
            width=self.rng.uniform(.035,.075);xx=x+math.cos(a)*d;yy=y+math.sin(a)*d
            c=self.rng.choice(foliage)
            m.face([(xx-width,yy,z+h*.48),(xx,yy,z+h),(xx+width,yy,z+h*.48),
                    (x+math.cos(a)*.04,y+math.sin(a)*.04,z+.04)],c)
        for i in range(9):
            a=self.rng.random()*TAU;d=self.rng.uniform(.04,.22);h=self.rng.uniform(.23,.45)
            xx=x+math.cos(a)*d;yy=y+math.sin(a)*d
            m.face([(xx-.025,yy,z),(xx+math.cos(a)*.08,yy+math.sin(a)*.08,z+h),
                    (xx+.025,yy,z+.025)],self.rng.choice(foliage))

    def transform(self,site,enabled=True):
        if site in self.works:
            (self.works[site].show if enabled else self.works[site].hide)()
            (self.old[site].hide if enabled else self.old[site].show)()

    def update(self,dt,wetness=0,restored=False):
        """Blend dawn, overcast monsoon and restored golden-hour looks smoothly."""
        wetness=max(0,min(1,float(wetness)))
        dt=max(0,min(.1,float(dt)));self.weather_time+=dt
        changed=abs(wetness-self.wet)>.004 or bool(restored)!=self.restored
        self.restored=bool(restored)
        # Storm is a visual state; rainfall forcing and water depths stay in science.py.
        k=max(0,min(1,wetness))
        base_sun=(1.10,.82,.57) if self.restored else (1.08,.96,.78)
        base_fill=(.40,.48,.58) if self.restored else (.46,.53,.64)
        storm_sun=(.36,.43,.50);storm_fill=(.43,.49,.53)
        blend=lambda a,b,t:tuple(x+(y-x)*t for x,y in zip(a,b))
        speed=1-math.exp(-dt*1.65)
        desired_sun=blend(base_sun,storm_sun,k)
        desired_fill=blend(base_fill,storm_fill,k)
        sun_color=self.sun.getColor();fill_color=self.fill.getColor()
        self.sun.setColor((*blend((sun_color.x,sun_color.y,sun_color.z),desired_sun,speed),1))
        self.fill.setColor((*blend((fill_color.x,fill_color.y,fill_color.z),desired_fill,speed),1))
        sky_col=blend((1,1,1),(.73,.79,.84),k)
        if self.restored:sky_col=tuple(v*t for v,t in zip(sky_col,(1.08,1.00,.88)))
        else:sky_col=tuple(v*t for v,t in zip(sky_col,(.96,1.00,1.04)))
        if changed:
            self.sky.setColorScale(*sky_col,1)
            self.sky.setTexture(self.storm_sky if k>.38 else self.clear_sky,1)
            fog_target=blend((.74,.78,.76),(.42,.50,.55),k)
            self.fog.setColor(*fog_target)
            self.fog.setExpDensity(.00135+k*.0072)
        if changed and not self.road.isEmpty():
            # Wet sheen is restrained and confined to the road material response.
            # Heavy rain must read on the asphalt: darker diffuse, a strong
            # sheen and a tighter highlight (M4 wet-road response).
            self.road.setColorScale(1-k*.42,1-k*.40,1-k*.34,1)
            if hasattr(self.road_material, "setDiffuse"):
                self.road_material.setDiffuse((.72-k*.26,.74-k*.26,.72-k*.25,1))
            self.road_material.setSpecular((.16+k*.62,.18+k*.66,.17+k*.62,1))
            self.road_material.setShininess(22+k*96)
        self.wet=wetness


