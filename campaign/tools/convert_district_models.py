"""Convert licensed glTF models to compact, portable Panda geometry.
The tree is baked in six depth slices so its 3.86M source triangles stay
off the integrated GPU during gameplay. Run from project root using runtime/python.
"""
from pathlib import Path
from tempfile import gettempdir
import json
import math
import sys
import numpy as np
from PIL import Image
from panda3d.core import (
    Filename, Geom, GeomNode, GeomTriangles, GeomVertexData, GeomVertexFormat,
    NodePath, TexturePool, Texture, TransparencyAttrib, Vec3, AmbientLight,
    DirectionalLight, OrthographicLens, loadPrcFileData, LQuaternionf,
)
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'assets'/'renaissance'/'district'
CACHE=Path(gettempdir())/'bengaluru-polyhaven'
assets=['cement_bag','painted_wooden_bench','plastic_crate_01','wooden_crate_02','concrete_road_barrier','shrub_02','modular_urban_apartments_facade']
windows={'window_centered_large_02','window_centered_double_01','window_offset_small_02','door_centered_small_01','crown_standard_standard_01'}

def texture(file):
    tx=TexturePool.loadTexture(Filename(str(file.relative_to(ROOT)).replace('\\','/')))
    tx.setAnisotropicDegree(4);tx.setMinfilter(Texture.FTLinearMipmapLinear)
    return tx

class Source:
    def __init__(self,name):
        self.name=name
        self.doc=json.loads((CACHE/(name+'_1k.gltf')).read_text())
        self.buf=np.memmap(CACHE/(name+'.bin'),dtype='u1',mode='r')
        self.textures={}
    def array(self,i):
        a=self.doc['accessors'][i];v=self.doc['bufferViews'][a['bufferView']]
        dtype={5126:'f4',5121:'u1',5123:'u2',5125:'u4'}[a['componentType']]
        width={'VEC3':3,'VEC2':2,'SCALAR':1,'VEC4':4}[a['type']]
        return np.ndarray((a['count'],width),dtype,buffer=self.buf,offset=v.get('byteOffset',0)+a.get('byteOffset',0))
    def material(self,i):
        if i in self.textures:return self.textures[i]
        mat=self.doc['materials'][i]
        pbr=mat['pbrMetallicRoughness'];idx=pbr['baseColorTexture']['index']
        def file(index):
            image=self.doc['textures'][index]['source']
            return CACHE/Path(self.doc['images'][image]['uri']).name
        color=np.array(Image.open(file(idx)).convert('RGB').resize((512,512)),dtype=np.float32)/255
        if 'metallicRoughnessTexture' in pbr:
            packed=np.array(Image.open(file(pbr['metallicRoughnessTexture']['index'])).convert('RGB').resize((512,512)),dtype=np.float32)/255
            color*=.60+.40*packed[:,:,0:1]
        suffix=''
        if self.name=='jacaranda_tree' and 'leaves' in mat['name']:suffix='jacaranda_tree_leaves_alpha_1k.jpg'
        if self.name=='shrub_02':suffix='shrub_02_alpha_1k.jpg'
        if 'glass' in mat['name']:
            color=color*.35+np.array([.21,.29,.32])
        im=Image.fromarray(np.uint8(np.clip(color,0,1)*255))
        if suffix:
            matches=list(CACHE.glob(suffix))
            if matches:im.putalpha(Image.open(matches[0]).convert('L').resize(im.size))
        filename=OUT/(self.name+'_'+str(i)+('.png' if im.mode=='RGBA' else '.jpg'))
        im.save(filename)
        result=(texture(filename),im.mode=='RGBA')
        self.textures[i]=result
        return result
    def mesh(self,node,root,slabs=False):
        parts=self.doc['meshes'][node['mesh']]['primitives']
        obj=root.attachNewNode(node['name'])
        for prim in parts:
            attrs=prim['attributes']
            xyz=self.array(attrs['POSITION']);nor=self.array(attrs['NORMAL']);uv=self.array(attrs['TEXCOORD_0'])
            vert=np.empty((len(xyz),8),'f4')
            vert[:,0]=xyz[:,0];vert[:,1]=-xyz[:,2];vert[:,2]=xyz[:,1]
            vert[:,3]=nor[:,0];vert[:,4]=-nor[:,2];vert[:,5]=nor[:,1]
            vert[:,6]=uv[:,0];vert[:,7]=1-uv[:,1]
            vd=GeomVertexData('scan',GeomVertexFormat.getV3n3t2(),Geom.UHStatic)
            vd.modifyArray(0).modifyHandle().setData(vert.tobytes())
            indices=self.array(prim['indices']).reshape(-1,3)
            selections=[('',indices)]
            if slabs:
                selections=[]
                for axis in [0,1]:
                    coord=np.mean(vert[indices,axis],axis=1)
                    slices=np.digitize(coord,[-3.2,3.2])
                    for layer in range(3):selections.append((f'axis{axis}-{layer}',indices[slices==layer]))
            tx,alpha=self.material(prim['material'])
            for label,faces in selections:
                if not len(faces):continue
                tri=GeomTriangles(Geom.UHStatic);tri.setIndexType(Geom.NTUint32)
                tri.modifyVertices().modifyHandle().setData(faces.astype('u4',copy=False).tobytes())
                g=Geom(vd);g.addPrimitive(tri);gn=GeomNode(label or 'surface');gn.addGeom(g);np_=obj.attachNewNode(gn)
                np_.setTexture(tx);np_.setTwoSided(True)
                if alpha:np_.setTransparency(TransparencyAttrib.MBinary)
        return obj

def normalise(obj):
    lo,hi=obj.getTightBounds()
    center=(lo+hi)*.5
    obj.setPos(-center.x,-center.y,-lo.z)
    return (hi-lo)

def convert(name):
    src=Source(name);base=NodePath(name)
    for node in src.doc['nodes']:
        if 'mesh' not in node:continue
        if name=='modular_urban_apartments_facade' and node['name'] not in windows:continue
        if name=='shrub_02' and node['mesh']!=0:continue
        obj=src.mesh(node,base)
        if name=='modular_urban_apartments_facade':
            size=normalise(obj);top=NodePath(node['name']);obj.reparentTo(top)
            top.flattenStrong();top.writeBamFile(Filename.fromOsSpecific(str(OUT/(node['name']+'.bam'))))
        else:
            tx,ty,tz=node.get('translation',[0,0,0])
            obj.setPos(tx,-tz,ty)
            if 'rotation' in node:
                x,y,z,w=node['rotation'];obj.setQuat(LQuaternionf(w,x,-z,y))
    if name!='modular_urban_apartments_facade':
        top=NodePath(name);base.reparentTo(top);normalise(base)
        top.flattenStrong();top.writeBamFile(Filename.fromOsSpecific(str(OUT/(name+'.bam'))))

def bake_tree():
    loadPrcFileData('','window-type offscreen\nwin-size 768 768\nframebuffer-alpha true\naudio-library-name null\nsync-video false')
    from direct.showbase.ShowBase import ShowBase
    b=ShowBase();b.disableMouse(); b.setBackgroundColor(0,0,0,0)
    source=Source('jacaranda_tree');obj=source.mesh(source.doc['nodes'][0],b.render,True)
    key=DirectionalLight('morning');key.setColor((.93,.84,.69,1));light=b.render.attachNewNode(key);light.setHpr(-36,-42,0);b.render.setLight(light)
    fill=AmbientLight('sky');fill.setColor((.55,.61,.61,1));b.render.setLight(b.render.attachNewNode(fill))
    lens=OrthographicLens();lens.setFilmSize(27,22);lens.setNearFar(.1,92);b.cam.node().setLens(lens)
    for axis,pos in [(0,(-39,0,10)),(1,(0,-39,10))]:
        b.camera.setPos(*pos);b.camera.lookAt(0,0,10)
        for layer in range(3):
            for n in obj.getChildren():
                if n.getName()==f'axis{axis}-{layer}':n.show()
                else:n.hide()
            b.graphicsEngine.renderFrame();b.graphicsEngine.renderFrame()
            b.win.saveScreenshot(Filename.fromOsSpecific(str(OUT/f'jacaranda_{axis}_{layer}.png')))
    b.destroy()
    # Only the baked views are needed by the game.
    for file in OUT.glob('jacaranda_tree_*.*'):
        if file.suffix in ('.jpg','.png'):file.unlink()

if __name__=='__main__':
    for model in assets:convert(model)
    bake_tree()
