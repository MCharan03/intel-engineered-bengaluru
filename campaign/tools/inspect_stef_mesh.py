import bpy
bpy.ops.wm.open_mainfile(filepath=r'D:\intel engineeried bengaluru\assets\people\npc_source\stef_source\npc girl stef!.blend')
o=next(o for o in bpy.data.objects if o.type=='MESH' and 'jeans' in o.name.lower())
print('OBJ',o.name,'z',min(v.co.z for v in o.data.vertices),max(v.co.z for v in o.data.vertices),'mats',[(m.name if m else None) for m in o.data.materials])
for idx,m in enumerate(o.data.materials):
 fs=[p for p in o.data.polygons if p.material_index==idx]
 print('MAT',idx,m.name if m else None,'faces',len(fs),'zrange',min(p.center.z for p in fs),max(p.center.z for p in fs))
