import json,struct
f=open('assets/people/quaternius/animated-human-character.glb','rb');f.read(12);n,t=struct.unpack('<II',f.read(8));d=json.loads(f.read(n))
print('42',d['nodes'][42]);print('root',d['nodes'][43]);print('mesh',[ (i,x) for i,x in enumerate(d['nodes']) if 'mesh' in x])
for i,a in enumerate(d['accessors']):
 if a.get('type')=='VEC3' and 'min' in a:print(i,a['min'],a['max'])
