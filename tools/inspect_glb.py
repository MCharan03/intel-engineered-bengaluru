import json,struct,sys
for p in sys.argv[1:]:
 with open(p,'rb') as f:
  magic,version,length=struct.unpack('<III',f.read(12)); n,kind=struct.unpack('<II',f.read(8)); data=json.loads(f.read(n))
  print(p, 'magic',hex(magic),'bytes',length,'nodes',len(data.get('nodes',[])),'skins',len(data.get('skins',[])),'animations',[(a['name'],len(a['channels']),len(a['samplers'])) for a in data.get('animations',[])], 'materials',len(data.get('materials',[])))
