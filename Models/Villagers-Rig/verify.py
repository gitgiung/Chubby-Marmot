import bpy,glob,os,numpy as np
from pathlib import Path
bpy.ops.wm.open_mainfile(filepath=os.path.abspath("Models/Rancher-04-Rig/Rancher04-Rig.blend"))
def tree(a):
 return {b.name:b.parent.name if b.parent else None for b in a.data.bones}
ref=tree(bpy.data.objects['RancherRig'])
for p in sorted(glob.glob("Models/Villagers-Rig/*/Villager*")):
 bpy.ops.wm.read_factory_settings(use_empty=True)
 if p.endswith('.fbx'):bpy.ops.import_scene.fbx(filepath=os.path.abspath(p),use_image_search=False)
 elif p.endswith('.glb'):bpy.ops.import_scene.gltf(filepath=os.path.abspath(p))
 elif p.endswith('.blend'):bpy.ops.wm.open_mainfile(filepath=os.path.abspath(p))
 else:continue
 a,=[o for o in bpy.context.scene.objects if o.type=='ARMATURE']
 m,=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.find_armature()==a]
 names=m.data.shape_keys.key_blocks.keys()
 assert tree(a)==ref,(p,tree(a))
 assert m.find_armature()==a
 assert set(names)>={'HalfGrip','Fist'}
 sums=[sum(g.weight for g in v.groups) for v in m.data.vertices]
 err=max(abs(x-1) for x in sums)
 assert err<.001 and max(len(v.groups) for v in m.data.vertices)<=4
 deps=bpy.context.evaluated_depsgraph_get()
 def coords():
  bpy.context.scene.frame_set(1); bpy.context.view_layer.update(); deps=bpy.context.evaluated_depsgraph_get()
  verts=m.evaluated_get(deps).data.vertices;arr=np.empty(len(verts)*3,dtype=np.float32);verts.foreach_get("co",arr);return arr.reshape((-1,3))
 neutral=coords()
 for key in ['HalfGrip','Fist']:
  assert m.data.shape_keys.key_blocks[key].value==0,(p,key)
  m.data.shape_keys.key_blocks[key].value=1
  assert np.linalg.norm(coords()-neutral,axis=1).max()>.001,(p,key)
  m.data.shape_keys.key_blocks[key].value=0
 for side in ['.L','.R']:
  for n in ['UpperArm','Forearm','Hand','Thigh','Shin','Foot','Toe']:
   b=a.pose.bones[n+side]
   b.rotation_mode='XYZ'
   b.rotation_euler.x=.5
   change=np.linalg.norm(coords()-neutral,axis=1)
   assert np.isfinite(change).all() and change.max()>.0001,(p,n,side)
   b.rotation_euler.x=0
 print('PASS',Path(p).name,len(m.data.loop_triangles),round(err,7),flush=True)




