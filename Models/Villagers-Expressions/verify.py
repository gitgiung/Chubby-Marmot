import bpy,struct,json,sys,numpy as np
from pathlib import Path
root=Path(__file__).resolve().parent
names=['Neutral','Suspicious','Surprised','Angry','Shout','Resigned']
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
for d in sorted(root.glob('[0-9][0-9]-*')):
 if args and str(int(d.name[:2])) not in args:continue
 for ext in ['blend','fbx','glb']:
  p,=d.glob('*.'+ext)
  bpy.ops.wm.read_factory_settings(use_empty=True)
  if ext=='blend':bpy.ops.wm.open_mainfile(filepath=str(p))
  if ext=='fbx':bpy.ops.import_scene.fbx(filepath=str(p),use_image_search=False)
  if ext=='glb':
   with p.open('rb') as f:
    f.seek(12);size,tag=struct.unpack('<II',f.read(8))
    doc=json.loads(f.read(size))
    f.read(8);buf=f.read()
   assert [a['name'] for a in doc['animations']]==['00_All']+[f'{i+1:02}_{n}' for i,n in enumerate(names)]
   for idx,anim in enumerate(doc['animations']):
    for ch in anim['channels']:
     samp=anim['samplers'][ch['sampler']]
     node=doc['nodes'][ch['target']['node']]
     keys=doc['meshes'][node['mesh']]['extras']['targetNames']
     acc=doc['accessors'][samp['output']]
     data=np.frombuffer(buf,dtype='<f4',offset=doc['bufferViews'][acc['bufferView']]['byteOffset'],count=acc['count']).reshape(-1,len(keys))
     for j in ([idx-1] if idx else range(6)):
      assert list(data[1 if idx else 4*j+1])==[float(k==names[j]) for k in keys]
   bpy.ops.import_scene.gltf(filepath=str(p))
  s=bpy.context.scene
  rig,=[o for o in s.objects if o.type=='ARMATURE']
  assert len(rig.data.bones)==22
  body,=[o for o in s.objects if o.type=='MESH' and o.name.startswith('Villager')]
  assert {'Fist','HalfGrip'}<=set(body.data.shape_keys.key_blocks.keys())
  for label,required in [('Expressions',names[1:]+['Blink']),('Flush',names[3:5])]:
   obj=s.objects[label]
   if obj.type=="EMPTY":obj=s.objects[{"Expressions":"ExpressionMesh","Flush":"BlushMesh"}[label]]
   assert obj.find_armature()==rig or (obj.parent==rig and obj.parent_bone=="Head"),(label,obj.parent,obj.parent_bone)
   keys=obj.data.shape_keys.key_blocks
   assert set(required)<=set(keys.keys())
   if ext!='glb':
    for i,n in enumerate(names):
     s.frame_set(7+i*24)
     for k in required:
      assert abs(keys[k].value-float(k==n))<.01,(p,i,n,k,keys[k].value)
  print('PASS',p.name,flush=True)


