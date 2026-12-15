import bpy
from collections import Counter
src=r'D:\intel engineeried bengaluru\assets\people\npc_source\quaternius-source\Animated Human.fbx'
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=src,use_anim=True)
o=next(o for o in bpy.context.scene.objects if o.type=='MESH');z=[v.co.z for v in o.data.vertices];lo=min(z);hi=max(z);print('BOUNDS',lo,hi)
cs=[]
for p in o.data.polygons:cs.append((p.center.z-lo)/(hi-lo))
for i in range(10):
 vals=[v for v in cs if i/10<=v<(i+1)/10];print(i,len(vals))
print('mats',[(m.name if m else None) for m in o.data.materials]);print('uv',[(u.name,len(u.data)) for u in o.data.uv_layers])
