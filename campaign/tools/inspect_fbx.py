import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=r'D:\intel engineeried bengaluru\assets\people\npc_source\quaternius-source\Animated Human.fbx',use_anim=True)
for o in bpy.context.scene.objects:
 if o.type=='ARMATURE': print('ARM',o.name,'bones',len(o.data.bones),[b.name for b in o.data.bones][:20])
 if o.type=='MESH': print('MESH',o.name,'v',len(o.data.vertices),'tri',sum(len(p.vertices)-2 for p in o.data.polygons),'groups',len(o.vertex_groups))
print('ACTIONS',[(a.name,list(a.frame_range)) for a in bpy.data.actions])
