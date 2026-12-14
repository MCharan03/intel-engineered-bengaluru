import bpy,os,zipfile
zpath=r'D:\intel engineeried bengaluru\assets\people\npc_source\stef_npc1.zip'
out=r'D:\intel engineeried bengaluru\assets\people\npc_source\stef_source'
os.makedirs(out,exist_ok=True)
with zipfile.ZipFile(zpath) as z:z.extractall(out)
blend=next(os.path.join(out,f) for f in os.listdir(out) if f.endswith('.blend'))
bpy.ops.wm.open_mainfile(filepath=blend)
for o in bpy.data.objects:
 if o.type=='ARMATURE': print('ARM',o.name,'scale',tuple(o.scale),'loc',tuple(o.location),'actions',list(a.name for a in bpy.data.actions))
 if o.type=='MESH': print('MESH',o.name,'v',len(o.data.vertices),'tri',sum(len(p.vertices)-2 for p in o.data.polygons),'parent',o.parent.name if o.parent else None,'groups',len(o.vertex_groups),'mats',[m.name if m else None for m in o.data.materials])
for img in bpy.data.images: print('IMAGE',img.name,'packed',bool(img.packed_file),'has_data',img.has_data,'path',bpy.path.abspath(img.filepath))
