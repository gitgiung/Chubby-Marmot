import bpy,sys,json,struct,numpy as np
from pathlib import Path
root=Path(__file__).resolve().parent
clips={'Idle':(145,217),'Walk':(218,242),'Run':(243,259),'Detect':(260,308),'Angry':(309,356),'Shout':(357,404),'GiveUp':(405,488)}
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
for path in sorted(root.glob('*/*.blend')):
 if args and str(int(path.parent.name[:2])) not in args:continue
 with path.with_suffix('.glb').open('rb') as f:
  f.seek(12);size,tag=struct.unpack('<II',f.read(8))
  doc=json.loads(f.read(size));f.read(8);buf=f.read()
 anims={a['name']:a for a in doc['animations']}
 assert len(anims)==14
 def read(ix):
  a=doc['accessors'][ix]
  dim={'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']]
  offset=doc['bufferViews'][a['bufferView']].get('byteOffset',0)+a.get('byteOffset',0)
  return np.frombuffer(buf,dtype='<f4',offset=offset,count=dim*a['count'])
 tracks={}
 for name,(start,end) in clips.items():
  clip=anims[name]
  tr=tracks[name]={}
  for ch in clip['channels']:
   sm=clip['samplers'][ch['sampler']]
   times=read(sm['input'])
   assert abs(times[-1]-(end-start)/24)<1e-5
   key=doc['nodes'][ch['target']['node']]['name'],ch['target']['path']
   vals=read(sm['output']).reshape(len(times),-1)
   assert np.isfinite(vals).all()
   tr[key]=vals
   if name in ['Idle','Walk','Run']:
    assert np.allclose(vals[0],vals[-1],atol=1e-5),(name,key,vals[0],vals[-1])
  assert ('Hips','translation') in tr and ('Expressions','weights') in tr
  assert np.ptp(tr['Hips','translation'],axis=0).max()>.001
 for key,run in tracks['Run'].items():
  assert np.allclose(run[-1],tracks['GiveUp'][key][0],atol=1e-5),(path,key,run[-1],tracks['GiveUp'][key][0])
 for ext in ['blend','fbx','glb']:
  bpy.ops.wm.read_factory_settings(use_empty=True)
  p=path.with_suffix('.'+ext)
  if ext=='blend':bpy.ops.wm.open_mainfile(filepath=str(p))
  if ext=='fbx':bpy.ops.import_scene.fbx(filepath=str(p),use_image_search=False,anim_offset=0.0)
  if ext=='glb':bpy.ops.import_scene.gltf(filepath=str(p))
  scene=bpy.context.scene
  rig,=[o for o in scene.objects if o.type=='ARMATURE']
  assert len(rig.data.bones)==22
  if ext=='glb':
   assert rig.animation_data
   continue
  body=next(o for o in scene.objects if o.type=='MESH' and o.name.startswith('Villager'))
  face=scene.objects['Expressions'].data.shape_keys.key_blocks
  for frame,key in [(162,'Blink'),(250,'Angry'),(280,'Surprised'),(372,'Shout'),(488,'Resigned')]:
   scene.frame_set(frame)
   assert face[key].value>.94,(p,frame,key,face[key].value)
   if frame==372:assert body.data.shape_keys.key_blocks['Fist'].value>.98
  if ext=='blend':
   assert all(n in bpy.data.scenes for n in clips)
   heights=[]
   for frame in [145,*range(218,260),260,280,308,325,372,405,488]:
    scene.frame_set(frame)
    mesh=body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    arr=np.empty(3*len(mesh.vertices),dtype='f');mesh.vertices.foreach_get('co',arr)
    heights.append((frame,arr[2::3].min()))
   ground=[h for f,h in heights if f!=280 and not (243<=f<=259 and (f-243)%8>=6)]
   print('PASS',path.stem,round(min(ground)*1000,1),round(max(ground)*1000,1),round(dict(heights)[280]*1000,1),flush=True)
 print('DONE',path.stem,flush=True)


