"""Cached district-map raster generated from the visible district mesh.

``DistrictMap`` projects world XY to normalized map coordinates and exposes a
Panda ``Texture`` suitable for ``OnscreenImage`` or a circular minimap card.
The texture is built once from ``world.district``; player, route and objectives
remain dynamic overlays owned by the caller.
"""
from __future__ import annotations

import math
import numpy as np

from panda3d.core import (Geom, GeomNode, GeomTriangles, GeomVertexData, GeomVertexFormat,
    GeomVertexReader, GeomVertexWriter, LineSegs, Texture, TransparencyAttrib)
from direct.gui.OnscreenImage import OnscreenImage
from direct.gui.OnscreenText import OnscreenText
from panda3d.core import TextNode


PALETTE = {
    "asphalt": (52, 59, 57), "water": (42, 99, 112), "stone": (92, 96, 82),
    "soil": (78, 80, 60), "plaster": (112, 107, 90), "brick": (120, 79, 60),
    "glass": (70, 96, 100), "shutter": (78, 81, 70), "sky": (18, 31, 34),
}


def player_arrow_geom(name, colour, size=.048):
    """Filled triangle that points up the screen (+Z) at zero rotation."""
    data = GeomVertexData(name, GeomVertexFormat.getV3c4(), Geom.UHStatic)
    vertex = GeomVertexWriter(data, "vertex")
    colour_writer = GeomVertexWriter(data, "color")
    for x, z in ((0, size * .62), (-size * .50, -size * .54), (size * .50, -size * .54)):
        vertex.addData3(x, 0, z)
        colour_writer.addData4(*colour)
    triangles = GeomTriangles(Geom.UHStatic)
    triangles.addVertices(0, 1, 2)
    triangles.closePrimitive()
    geom = Geom(data)
    geom.addPrimitive(triangles)
    node = GeomNode(name)
    node.addGeom(geom)
    return node


class DistrictMap:
    """Raster cache of actual world mesh triangles with reusable XY projection."""

    def __init__(self, world, navigation=None, size=512, bounds=(-22.0, 36.0, -42.0, 81.0)):
        self.world = world
        self.navigation = navigation
        self.size = max(64, int(size))
        x0,x1,y0,y1=tuple(map(float,bounds))
        span=max(x1-x0,y1-y0)
        cx=(x0+x1)*.5;cy=(y0+y1)*.5
        self.bounds=(cx-span*.5,cx+span*.5,cy-span*.5,cy+span*.5)
        self.pixels = self._rasterize()
        self.rect_texture = self._make_texture(self.pixels, "district map fullscreen")
        self.full_texture = self.rect_texture
        circle = bytearray(self.pixels)
        for py in range(self.size):
            for px in range(self.size):
                dx=(px+.5)/self.size-.5;dy=(py+.5)/self.size-.5
                if dx*dx+dy*dy>.49*.49:
                    circle[(py*self.size+px)*4+3]=0
        self.texture = self._make_texture(circle, "district map circular minimap")

    @staticmethod
    def project_heading(point, center, heading_degrees, view_range):
        """Project world XY to a heading-up square UV with player at its center."""
        dx,dy=point[0]-center[0],point[1]-center[1]
        angle=math.radians(float(heading_degrees));c=math.cos(angle);s=math.sin(angle)
        right=dx*c-dy*s
        up=dx*s+dy*c
        span=max(.001,float(view_range))
        return (.5+right/(2*span), .5+up/(2*span))

    def _make_texture(self, pixels, name):
        texture=Texture(name)
        texture.setup2dTexture(self.size,self.size,Texture.TUnsignedByte,Texture.FRgba)
        # The framebuffer is sRGB, so the map must be tagged as sRGB colour data.
        # Without this the ramp is encoded twice and the map looks washed out.
        texture.setFormat(Texture.F_srgb_alpha)
        texture.setRamImage(bytes(pixels))
        texture.setMinfilter(Texture.FTLinearMipmapLinear)
        texture.setMagfilter(Texture.FTLinear)
        return texture

    def project(self, point, center=None, scale=None):
        """Map world ``(x,y)`` to normalized UV, optionally relative to a view center."""
        x, y = point[:2]
        if center is None or scale is None:
            u = (x-self.bounds[0]) / (self.bounds[1]-self.bounds[0])
            v = (y-self.bounds[2]) / (self.bounds[3]-self.bounds[2])
            return (u, v)
        return (0.5 + (x-center[0]) / scale, 0.5 + (y-center[1]) / scale)

    def unproject(self, uv):
        u, v = uv
        return (self.bounds[0] + u*(self.bounds[1]-self.bounds[0]),
                self.bounds[2] + v*(self.bounds[3]-self.bounds[2]))

    def _rasterize(self):
        """Paint triangles by material family; called once at startup, never per frame."""
        size = self.size
        rgba = bytearray(size*size*4)
        # Establish an alpha background with darker land and a slight edge falloff.
        for py in range(size):
            for px in range(size):
                i=(py*size+px)*4
                rgba[i:i+4]=bytes((35, 49, 47, 255))
        district = self.world.district
        matches = district.findAllMatches("**/+GeomNode")
        # Base terrain first, then roads/water, then buildings and props.
        rank = {"soil":0, "stone":1, "asphalt":2, "water":3}
        nodes=[]
        for path in matches:
            geom_node=path.node()
            if not isinstance(geom_node, GeomNode):
                continue
            label=geom_node.getName().lower()
            if label == "sky":
                continue
            color=PALETTE.get(label)
            if color is not None:
                nodes.append((rank.get(label,4), path, geom_node, color))
        nodes.sort(key=lambda v:v[0])
        for _, path, geom_node, color in nodes:
            mat=path.getMat(self.world.render)
            for gi in range(geom_node.getNumGeoms()):
                geom=geom_node.getGeom(gi)
                vdata=geom.getVertexData()
                reader=GeomVertexReader(vdata,"vertex")
                primitive=geom.getPrimitive(0).decompose()
                for primitive_i in range(primitive.getNumPrimitives()):
                    start=primitive.getPrimitiveStart(primitive_i)
                    end=primitive.getPrimitiveEnd(primitive_i)
                    ids=[primitive.getVertex(k) for k in range(start,end)]
                    if len(ids)<3:
                        continue
                    for tri in range(1,len(ids)-1):
                        pts=[]
                        for index in (ids[0],ids[tri],ids[tri+1]):
                            reader.setRow(index)
                            p=mat.xformPoint(reader.getData3())
                            pts.append(self.project((p.x,p.y)))
                        self._fill_triangle(rgba, pts, color)
        return rgba

    def _fill_triangle(self, pixels, uv_points, color):
        """Small integer rasterizer; clips triangles to district map bounds."""
        size=self.size
        # Panda texture RAM rows are bottom-up, matching the map's +Y = north UV.
        points=[(u*(size-1),v*(size-1)) for u,v in uv_points]
        min_x=max(0,int(min(p[0] for p in points)));max_x=min(size-1,int(max(p[0] for p in points)+1))
        min_y=max(0,int(min(p[1] for p in points)));max_y=min(size-1,int(max(p[1] for p in points)+1))
        (x1,y1),(x2,y2),(x3,y3)=points
        den=(y2-y3)*(x1-x3)+(x3-x2)*(y1-y3)
        if abs(den)<1e-8:return
        # Panda reads a ram image as blue, green, red, alpha.
        rgb=bytes((color[2],color[1],color[0],255))
        for py in range(min_y,max_y+1):
            for px in range(min_x,max_x+1):
                a=((y2-y3)*(px-x3)+(x3-x2)*(py-y3))/den
                b=((y3-y1)*(px-x3)+(x1-x3)*(py-y3))/den
                c=1-a-b
                if a>=-1e-6 and b>=-1e-6 and c>=-1e-6:
                    idx=(py*size+px)*4
                    pixels[idx:idx+4]=rgb


class MinimapOverlay:
    """Bottom-left circular, north-up minimap with live route and player marker.

    Construct with an ``aspect2d`` NodePath. Marker positions use district world
    coordinates. The cached map image is static; only route and player overlays
    change during play.
    """

    def __init__(self, parent, district_map, center=(-1.36, -0.60), radius=.34,
                 heading_up=False, view_range=22.0, sample_size=128):
        self.map = district_map
        self.center = tuple(center)
        self.radius = float(radius)
        self.heading_up = bool(heading_up)
        self.view_range = float(view_range)
        self.sample_size = max(64, int(sample_size))
        self.root = parent.attachNewNode("district minimap overlay")
        self.image = OnscreenImage(image=district_map.texture, parent=self.root,
                                   pos=(self.center[0], 0, self.center[1]),
                                   scale=(self.radius, 1, self.radius))
        self.image.setTransparency(TransparencyAttrib.MAlpha)
        self.image.setBin("fixed", 3)
        self.image.setDepthTest(False)
        self.image.setDepthWrite(False)
        self.visible = True
        # A dark disc behind the marker keeps it readable over pale roads.
        disc_size = 64
        disc = bytearray(disc_size * disc_size * 4)
        for py in range(disc_size):
            for px in range(disc_size):
                dx = (px + .5) / disc_size - .5
                dz = (py + .5) / disc_size - .5
                if dx * dx + dz * dz <= .25 * .25:
                    index = (py * disc_size + px) * 4
                    disc[index:index + 4] = bytes((8, 7, 5, 190))
        self.arrow_back = Texture("player marker plate")
        self.arrow_back.setup2dTexture(disc_size, disc_size, Texture.TUnsignedByte, Texture.FRgba)
        self.arrow_back.setRamImage(bytes(disc))
        self.arrow_plate = OnscreenImage(image=self.arrow_back, parent=self.root,
                                         pos=(self.center[0], 0, self.center[1]),
                                         scale=(.062, 1, .062))
        self.arrow_plate.setTransparency(TransparencyAttrib.MAlpha)
        self.arrow_plate.setBin("fixed", 6)
        self.arrow_plate.setDepthTest(False); self.arrow_plate.setDepthWrite(False)
        self.arrow = self.root.attachNewNode(player_arrow_geom("player heading arrow", (.46, 1.0, .74, 1)))
        self.arrow.setPos(self.center[0], 0, self.center[1])
        self.arrow.setBin("fixed", 7)
        self.arrow.setDepthTest(False); self.arrow.setDepthWrite(False)
        self.route_node = self.root.attachNewNode("gps route")
        self.player = OnscreenText(parent=self.root, text="", pos=(0, 0),
                                  scale=.031, align=TextNode.ACenter,
                                   fg=(.40, 1.0, .78, 1))
        self.player.setBin("fixed", 6)
        self.player.hide()
        # Thin ring so the circular map reads against bright street textures.
        ring = LineSegs("minimap rim")
        ring.setThickness(2.0)
        ring.setColor(.52, .93, .78, .85)
        for step in range(49):
            angle = 2 * math.pi * step / 48
            x = self.center[0] + math.cos(angle) * self.radius
            z = self.center[1] + math.sin(angle) * self.radius
            (ring.moveTo if step == 0 else ring.drawTo)(x, 0, z)
        rim = self.root.attachNewNode(ring.create())
        rim.setBin("fixed", 5)
        rim.setDepthTest(False)
        rim.setDepthWrite(False)
        self.north = OnscreenText(parent=self.root, text="N", pos=(self.center[0], self.center[1]+self.radius-.025),
                                  scale=.029, align=TextNode.ACenter,
                                  fg=(.9, .91, .83, .95))
        self.north.setBin("fixed", 6)
        self.north.setShadow((.02, .04, .04, .9))
        self.north.setDepthTest(False); self.north.setDepthWrite(False)
        self._route_key = None
        self._markers = []
        self._projection_key = None
        self._oriented_texture = None
        if self.heading_up:
            self._oriented_texture = Texture("district minimap heading-up view")
            self._oriented_texture.setup2dTexture(self.sample_size,self.sample_size,
                                                   Texture.TUnsignedByte,Texture.FRgba)
            self._oriented_texture.setMinfilter(Texture.FTLinear)
            self._oriented_texture.setMagfilter(Texture.FTLinear)
            self._oriented_texture.setFormat(Texture.F_srgb_alpha)
            self.image.setTexture(self._oriented_texture,1)

    def _screen(self, point, position=None, heading=0):
        if self.heading_up and position is not None:
            u,v=self.map.project_heading(point,position,heading,self.view_range)
        else:
            u, v = self.map.project(point)
        return (self.center[0] + (u-.5)*2*self.radius,
                self.center[1] + (v-.5)*2*self.radius)

    def _inside_circle(self, point):
        return ((point[0]-self.center[0])**2+(point[1]-self.center[1])**2
                <= self.radius*self.radius)

    def set_heading_up(self, enabled):
        """Enable player-centered rotation while retaining the circular screen aperture."""
        enabled=bool(enabled)
        if enabled == self.heading_up:
            return
        self.heading_up=enabled
        if enabled:
            self._oriented_texture=Texture("district minimap heading-up view")
            self._oriented_texture.setup2dTexture(self.sample_size,self.sample_size,
                                                   Texture.TUnsignedByte,Texture.FRgba)
            self._oriented_texture.setMinfilter(Texture.FTLinear)
            self._oriented_texture.setMagfilter(Texture.FTLinear)
            self._oriented_texture.setFormat(Texture.F_srgb_alpha)
            self.image.setTexture(self._oriented_texture,1)
        else:
            self.image.setTexture(self.map.texture,1)
        self._projection_key=None

    def _refresh_oriented_texture(self, position, heading):
        size=self.sample_size;source_size=self.map.size
        angle=math.radians(float(heading));c=math.cos(angle);s=math.sin(angle)
        cx,cy=position[0],position[1]
        mx0,mx1,my0,my1=self.map.bounds
        axis=((np.arange(size,dtype=np.float32)+.5)/size-.5)*(2*self.view_range)
        sx,screen_up=np.meshgrid(axis,axis)
        # Inverse of the heading-up screen basis; NumPy keeps this cached
        # 160x160 resample out of the Python per-pixel path.
        wx=cx+sx*c+screen_up*s
        wy=cy-sx*s+screen_up*c
        u=(wx-mx0)/(mx1-mx0);v=(wy-my0)/(my1-my0)
        circle=((sx/(2*self.view_range))**2+(screen_up/(2*self.view_range))**2)<=.49**2
        valid=(u>=0)&(u<=1)&(v>=0)&(v<=1)&circle
        ix=np.clip((u*(source_size-1)).astype(np.int32),0,source_size-1)
        iy=np.clip((v*(source_size-1)).astype(np.int32),0,source_size-1)
        source=np.frombuffer(self.map.pixels,dtype=np.uint8).reshape(source_size,source_size,4)
        out=np.zeros((size,size,4),dtype=np.uint8)
        out[:,:,:3]=(37,38,26)
        out[valid]=source[iy[valid],ix[valid]]
        self._oriented_texture.setRamImage(out.tobytes())

    def update(self, position, heading=0, route=(), markers=()):
        """Refresh live overlays; route geometry is rebuilt only when it changes."""
        markers=list(markers)
        # Coarser key (1 m / 6 deg) cuts oriented-texture rebuilds roughly
        # fourfold; the 22 m view range makes a 1 m step barely visible.
        projection_key=(round(position[0]),round(position[1]),
                        round(float(heading)/6)*6) if self.heading_up else None
        projection_changed=self.heading_up and projection_key!=self._projection_key
        if self.heading_up and projection_changed:
            self._refresh_oriented_texture(position,heading)
            self._projection_key=projection_key
        sx, sz = ((self.center[0],self.center[1]) if self.heading_up else self._screen(position))
        self.player.setPos(sx, sz)
        self.player.setR(0 if self.heading_up else -float(heading))
        self.arrow.setPos(sx, 0, sz)
        self.arrow.setR(0 if self.heading_up else -float(heading))
        self.arrow_plate.setPos(sx, 0, sz)
        if self.heading_up:
            angle = math.radians(float(heading))
            self.north.setPos(self.center[0] - math.sin(angle) * self.radius * .90,
                              self.center[1] + math.cos(angle) * self.radius * .90)
            self.north.setR(0)
        else:
            self.north.setPos(self.center[0], self.center[1] + self.radius - .025)
            self.north.setR(0)
        route_key = tuple((round(p[0],2),round(p[1],2)) for p in route)
        if route_key != self._route_key or projection_changed:
            self.route_node.node().removeAllChildren()
            if len(route_key) > 1:
                lines=LineSegs("GPS amber route")
                lines.setThickness(2.5);lines.setColor(1,.72,.26,.94)
                drawing=False
                for point in route_key:
                    x,z=self._screen(point,position,heading)
                    if self._inside_circle((x,z)):
                        if drawing:lines.drawTo(x,0,z)
                        else:lines.moveTo(x,0,z)
                        drawing=True
                    else:
                        drawing=False
                path=self.route_node.attachNewNode(lines.create())
                path.setBin("fixed",5);path.setDepthTest(False);path.setDepthWrite(False)
            self._route_key=route_key
        if markers != self._markers:
            for marker in getattr(self,"_marker_nodes",[]):
                marker.destroy()
            self._marker_nodes=[]
            for marker in markers:
                if isinstance(marker, dict):
                    x,y,label=marker["position"][0],marker["position"][1],marker.get("label","")
                else:
                    x,y=marker[:2];label=marker[2] if len(marker)>2 else ""
                mx,mz=self._screen((x,y),position,heading)
                if not self._inside_circle((mx,mz)):
                    continue
                node = OnscreenText(parent=self.root, text=label or "•", pos=(mx, mz),
                                  scale=.024, align=TextNode.ACenter, fg=(1,.85,.45,1))
                node.setShadow((.02, .04, .04, .95))
                node.setDepthTest(False); node.setDepthWrite(False)
                node.setBin("fixed", 6); self._marker_nodes.append(node)
            self._markers=markers
        elif projection_changed:
            for marker,node in zip(markers,self._marker_nodes):
                if isinstance(marker,dict):
                    x,y=marker["position"][0],marker["position"][1]
                else:x,y=marker[:2]
                mx,mz=self._screen((x,y),position,heading)
                node.setPos(mx,mz)

    def show(self):
        self.visible = True
        self.root.show()

    def hide(self):
        self.visible = False
        self.root.hide()

    def setVisible(self, visible):
        """Single policy hook so modal screens never keep the map on top."""
        if bool(visible) == self.visible:
            return
        if visible:
            self.show()
        else:
            self.hide()

    def destroy(self):
        self.root.removeNode()
