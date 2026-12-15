import bpy,os
bpy.ops.wm.open_mainfile(filepath=r'D:\intel engineeried bengaluru\assets\people\npc_source\quaternius-source\Animated Human.blend')
for m in bpy.data.materials:
 print('MAT',m.name,'nodes',m.use_nodes)
 if m.use_nodes:
  for n in m.node_tree.nodes:
   if n.type=='BSDF_PRINCIPLED':print('BASE',n.inputs['Base Color'].default_value[:])
   if n.type=='TEX_IMAGE':print('TEX',n.image.name if n.image else None,bpy.path.abspath(n.image.filepath) if n.image else None)
for o in bpy.data.objects:
 if o.type=='MESH': print('MESH',o.name,len(o.data.vertices),len(o.data.materials),[m.name if m else None for m in o.data.materials])
