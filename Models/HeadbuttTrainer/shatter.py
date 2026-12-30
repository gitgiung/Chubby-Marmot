"""Blender 5.3 background build. Pass -- movie to render the preview."""
import bpy as b, sys, math, random
from mathutils import Vector, Quaternion
from pathlib import Path
import numpy as np
D=Path(__file__).resolve().parent
b.ops.wm.open_mainfile(filepath=str(D/'FirstTry.blend'))
b.context.preferences.filepaths.save_version=0
s=b.context.scene
s.render.fps=24
s.frame_start=1
s.frame_set(137)
s.timeline_markers.clear()
s.frame_end=144
marm=s.objects['MarmotRig']
cam=s.camera
for obj in list(s.objects):
 if obj.name.startswith('Impact chip'):b.data.objects.remove(obj,do_unlink=True)
for ob in [marm,cam,cam.data,s.objects['VillagerRig']]+[s.objects[n].data.shape_keys for n in ('Expressions','Flush','Villager11-HeadbuttTrainer')]:
 ob.animation_data_clear()
cam.data.shift_y=0
s.frame_set(1)
rig=s.objects['VillagerRig']
body,face,flush=[s.objects[n] for n in ['Villager11-HeadbuttTrainer','Expressions','Flush']]
bones=rig.pose.bones
def Q(axis,a):return Quaternion(Vector(axis),math.radians(a))
X,Y,Z=(1,0,0),(0,1,0),(0,0,1)
def pose(n,q):
 p=bones[n]
 r=p.bone.matrix_local.to_quaternion()
 p.rotation_mode='QUATERNION'
 p.rotation_quaternion=r.inverted()@q@r
 p.keyframe_insert('rotation_quaternion',frame=f,group=n)
def legs(k,d,move):
 u,l=bones['Thigh'+k].bone,bones['Shin'+k].bone
 hip=u.head_local+move
 ankle=l.tail_local
 v=ankle-hip
 assert v.length<=u.length+l.length
 axis=v.normalized()
 pole=Vector((d*.32,-1,0))
 pole=(pole-axis*pole.dot(axis)).normalized()
 a=(v.length_squared+u.length**2-l.length**2)/(2*v.length)
 knee=hip+axis*a+pole*math.sqrt(max(0,u.length**2-a*a))
 upper=(u.tail_local-u.head_local).rotation_difference(knee-hip)
 lower=(l.tail_local-l.head_local).rotation_difference(ankle-knee)
 pose('Thigh'+k,upper)
 pose('Shin'+k,upper.inverted()@lower)
 pose('Foot'+k,lower.inverted())

# Hip travel, trunk and neck pitch, arms, lean and grip
beats=[
 (1,0,-6,3,4,1,-13,0,0),(8,0,-6,3,4,1,-13,0,0),
 (24,3,-13,8,20,3,-16,0,0),(36,4,-17,8,23,2,-16,0,0),
 (42,2,-15,6,15,3,-13,0,0),(53,0,-6,3,3,1,-13,0,0),
 (64,-9,-36,13,14,18,-41,0,1),(75,47,-21,-15,-14,-24,-53,0,1),
 (84,61,-24,-21,-15,-31,-58,0,1),(86,42,-28,-9,-15,-25,-49,0,1),
 (88,-19,-37,16,-3,8,-29,0,1),(89,-51,-41,32,3,26,-19,0,1),
 (90,-89,-42,48,2,58,-10,0,1),(93,-105,-57,61,4,73,-9,0,1),
 (99,-95,-60,58,7,62,-16,0,1),(106,-64,-37,37,8,31,-16,0,1),
 (118,9,-9,-4,-6,-9,-19,0,.42),(126,0,-7,3,4,2,-13,0,0),
 (136,0,-7,3,21,0,-14,0,0),(144,0,-6,3,16,1,-13,0,0)]
def sample(rows):
 for a,c in zip(rows,rows[1:]):
  if a[0]<=f<=c[0]:
   t=(f-a[0])/(c[0]-a[0])
   if not 84<=a[0]<93:t=t*t*(3-2*t)
   return [x+(y-x)*t for x,y in zip(a[1:],c[1:])]
def curve(*pairs):return sample([(1,0),*pairs,(144,0)])[0]
for f in range(1,145):
 y,z,bend,nod,swing,elbow,roll,grip=sample(beats)
 move=Vector((0,y,z))*.001
 p=bones['Hips']
 p.location=p.bone.matrix_local.to_quaternion().inverted()@move
 p.keyframe_insert('location',frame=f,group='Hips')
 gaze=curve((7,0),(24,1),(38,1),(52,0),(119,0),(136,.98),(143,.98))
 if f>=136:gaze=.98
 bodyturn=curve((10,0),(27,1),(39,1),(54,0),(122,0),(136,.96),(143,.96))
 if f>=136:bodyturn=.96
 pose('Spine',Q(Z,24*bodyturn)@Q(X,bend*.58))
 pose('Chest',Q(Z,24*bodyturn)@Q(X,bend*.42)@Q(Y,roll*.4))
 pose('Neck',Q(Z,33*gaze)@Q(X,nod*.4))
 pose('Head',Q(Z,42*gaze)@Q(X,nod*.6)@Q(Y,roll)@Q(Z,roll*.65))
 for d,k in [(1,'.L'),(-1,'.R')]:
  legs(k,d,move)
  pose('UpperArm'+k,Q(X,swing+d*roll)@Q(Y,d*(21-abs(swing)*.23-abs(roll)*2)))
  pose('Forearm'+k,Q(X,elbow)@Q(Z,-d*10))
  pose('Hand'+k,Q(X,-roll*1.6))

 anger=curve((53,0),(62,1),(72,1),(79,0),(91,0),(94,1),(103,1),(111,0))
 yell=curve((72,0),(79,1),(87,1),(90,0))
 heat=curve((55,0),(81,1),(100,1),(121,0))
 blink=curve((8,0),(10,1),(12,0),(43,0),(45,1),(47,0),(88,0),(90,1),(91,1),(94,0),(116,0),(118,1),(120,0))
 doubt=curve((27,0),(33,1),(39,1),(43,0))
 shock=curve((13,0),(21,1),(27,1),(33,0))
 for ob,weights in [(body,dict(Fist=grip)),(face,dict(Angry=anger,Shout=yell,Blink=blink,Surprised=shock*.38,Suspicious=doubt)),(flush,dict(Angry=heat))]:
  for key in ob.data.shape_keys.key_blocks[1:]:
   key.value=weights.get(key.name,0)
   key.keyframe_insert('value',frame=f)
 # The fallen marmot turns its snout toward the demonstration, then flinches.
 for name,amount in [('Head',1),('Neck',.6),('FrontPaw.L',.8),('FrontPaw.R',.8)]:
  p=marm.pose.bones[name]
  if f==1:
   if name=='Head':rest={}
   rest[name]=p.rotation_quaternion.copy()
  twitch=curve((89,0),(94,1),(101,0),(105,.35),(113,0))
  look=curve((28,0),(56,1),(122,1),(140,.75))
  if f>=140:look=.75
  p.rotation_quaternion=rest[name]@Q(Y,amount*(twitch*17-look*11))@Q(Z,amount*look*13)
  p.keyframe_insert('rotation_quaternion',frame=f,group=name)
for label,frame in [('Look down',24),('Double take',34),('Wind up',75),('Shatter',90),('Recover',110),('Check pupil',136)]:
 s.timeline_markers.new(label,frame=frame)
def coords(ob):
 mesh=ob.evaluated_get(b.context.evaluated_depsgraph_get()).data
 arr=np.empty(len(mesh.vertices)*3,'f')
 mesh.vertices.foreach_get('co',arr)
 return arr.reshape(-1,3)
s.frame_set(90)
points=coords(body)
idx=points[:,1].argmin()
x,wall,height=map(float,points[idx])
wall=min(wall,float(coords(flush)[:,1].min()))
print('CONTACT',x,wall,height,'rest',body.data.vertices[int(idx)].co,flush=True)
assert body.data.vertices[int(idx)].co.z>.91
for frame in range(1,91):
 s.frame_set(frame)
 assert min(coords(o)[:,1].min() for o in (body,face,flush))>=wall-.0001,frame
 for k in ('.L','.R'):
  foot=bones['Foot'+k]
  assert (foot.head-foot.bone.head_local).length<.0001
s.frame_set(1)
base=str(D/'Shatter')
b.ops.object.select_all(action='DESELECT')
for ob in (body,face,flush,rig):ob.select_set(True)
# A single clip keeps the morph tracks synchronized with the armature.
def combine_glb(path):
 import json,struct
 raw=path.read_bytes()
 size=struct.unpack_from('<I',raw,12)[0]
 doc=json.loads(raw[20:20+size])
 clip=dict(name='Shatter',channels=[],samplers=[])
 for track in doc['animations']:
  for channel in track['channels']:
   channel['sampler']+=len(clip['samplers'])
   clip['channels'].append(channel)
  clip['samplers'].extend(track['samplers'])
 doc['animations']=[clip]
 data=json.dumps(doc,separators=(',',':')).encode()
 data+=b' '*(-len(data)%4)
 tail=raw[20+size:]
 path.write_bytes(struct.pack('<4sIIII',b'glTF',2,20+len(data)+len(tail),len(data),0x4e4f534a)+data+tail)
if 'export' in sys.argv:
 b.ops.export_scene.fbx(filepath=base+'.fbx',use_selection=True,add_leaf_bones=False,bake_anim=True,bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,bake_anim_simplify_factor=0,use_mesh_modifiers=False,path_mode='COPY',embed_textures=True)
 b.ops.export_scene.gltf(filepath=base+'.glb',export_format='GLB',use_selection=True,export_animation_mode='SCENE',export_force_sampling=True)
 combine_glb(D/'Shatter.glb')
# Fracture the existing boulder by clipping it against Voronoi bisectors.
import bmesh
random.seed(71)
R=random.uniform
rock=s.objects['Training Boulder']
stone=rock.data.materials[0]
core=stone.copy();core.name='Fresh slate'
core.diffuse_color=(.33,.415,.45,1)
core.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=core.diffuse_color
seeds=[Vector((R(-.36,.36),R(-.36,.29),R(-.3,.46))) for i in range(26)]
seeds.extend(Vector((R(-.19,.19),R(.16,.32),R(.22,.44))) for i in range(12))
def switch(o,appear):
 for f,t in [(90,appear),(91,not appear)]:
  o.hide_render=t;o.hide_viewport=t
  for prop in ('hide_render','hide_viewport'):o.keyframe_insert(prop,frame=f)
def physics(o,passive=False):
 b.ops.object.select_all(action='DESELECT')
 o.select_set(True);b.context.view_layer.objects.active=o
 b.ops.rigidbody.object_add()
 rb=o.rigid_body
 rb.type='PASSIVE' if passive else 'ACTIVE'
 rb.collision_shape='BOX' if passive else 'CONVEX_HULL'
 rb.use_margin=True;rb.collision_margin=.001
 rb.friction=.85;rb.restitution=.21
 return rb
b.ops.mesh.primitive_cube_add(location=(0,0,-.052),scale=(10,10,.05))
floor=b.context.object
floor.hide_render=True
physics(floor,True)
world=s.rigidbody_world
world.point_cache.frame_start=90;world.point_cache.frame_end=144
world.substeps_per_frame=10;world.solver_iterations=18
shards=[]
for i,p in enumerate(seeds):
 bm=bmesh.new();bm.from_mesh(rock.data)
 def cut(pt,n,inside):
  res=bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),plane_co=pt,plane_no=n,dist=.000001,clear_outer=True)
  edges=[e for e in res['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
  if edges:
   for facecut in bmesh.ops.holes_fill(bm,edges=edges)['faces']:facecut.material_index=inside
 cut(Vector((0,0,-.337)),Vector((0,0,-1)),1)
 for other in sorted(seeds,key=lambda v:(v-p).length_squared):
  if other==p:continue
  cut((p+other)*.5,(other-p).normalized(),1)
  if not bm.faces:break
 if len(bm.faces)<4 or bm.calc_volume()<.00003:bm.free();continue
 bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
 volume=bm.calc_volume()
 center=sum((v.co for v in bm.verts),Vector())/len(bm.verts)
 for v in bm.verts:v.co=(v.co-center)*.971
 mesh=b.data.meshes.new('Split slate')
 bm.to_mesh(mesh);bm.free();mesh.update()
 mesh.materials.append(stone);mesh.materials.append(core)
 ob=b.data.objects.new(f'Slate.{i:02}',mesh);s.collection.objects.link(ob)
 loc=rock.location+center
 ob.location=loc
 ob.rotation_mode='QUATERNION'
 rb=physics(ob)
 rb.mass=max(.02,volume*110)
 rb.linear_damping=.3;rb.angular_damping=.42
 rb.kinematic=True;rb.keyframe_insert('kinematic',frame=97)
 rb.kinematic=False;rb.keyframe_insert('kinematic',frame=98)
 strength=.5+loc.z*.92
 velocity=Vector((center.x*3.7+R(-.48,.48),-1.38+center.y*1.9+R(-.45,.02),R(1.55,2.45)+center.z*1.5))*strength
 spin=Quaternion(Vector((R(-1,1),R(-1,1),R(-1,1))).normalized(),R(-.3,.3))
 for t in range(8):
  ob.location=loc+velocity*(t/24)+Vector((0,0,-4.905*(t/24)**2))
  ob.rotation_quaternion=Quaternion(spin.axis,spin.angle*t)
  bottom=min((ob.rotation_quaternion@v.co).z for v in mesh.vertices)
  ob.location.z=max(ob.location.z,-bottom)
  ob.keyframe_insert('location',frame=90+t);ob.keyframe_insert('rotation_quaternion',frame=90+t)
 shards.append(ob)
print('Fractured',len(shards),flush=True)
# Sample Bullet transforms so playback and timeline scrubbing need no cache.
motion={ob:[] for ob in shards}
for f in range(90,145):
 s.frame_set(f)
 for ob in shards:motion[ob].append(ob.matrix_world.copy())
b.ops.rigidbody.world_remove()
b.data.objects.remove(floor,do_unlink=True)
for ob in shards:
 ob.animation_data_clear()
 prev=Quaternion()
 for f,mat in enumerate(motion[ob],90):
  ob.location=mat.translation
  rot=mat.to_quaternion()
  if prev.dot(rot)<0:rot.negate()
  prev=rot;ob.rotation_quaternion=rot
  ob.keyframe_insert('location',frame=f)
  ob.keyframe_insert('rotation_quaternion',frame=f)
 bevel=ob.modifiers.new('Broken edge','BEVEL');bevel.width=.004;bevel.segments=2
 switch(ob,True)
switch(rock,False)

for i in range(54):
 radius=R(.007,.032)
 b.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=radius)
 chip=b.context.object;chip.name='Grit'
 chip.data.materials.append(random.choice([core,stone]))
 start=Vector((R(-.17,.17),wall-R(.02,.28),R(.49,.79)))
 v=Vector((R(-2.5,2.5),R(-2.7,-.47),R(.25,3.7)))
 for f in range(90,113):
  t=(f-90)/24
  chip.location=start+t*v+Vector((0,0,-4.905*t*t))
  chip.location.z=max(radius,chip.location.z)
  chip.rotation_euler=(t*11,t*7,0)
  chip.scale=(min(1,f-90,(112-f)/8),)*3
  for prop in ('location','rotation_euler','scale'):chip.keyframe_insert(prop,frame=f)
for frame,focus,zoom,angle,elev in [(1,(1.12,.5,.176),1.13,-1.32,1.47),(22,(.54,.32,.48),2.47,-.84,1.31),(39,(.54,.32,.48),2.47,-.84,1.31),(66,(.06,-.565,.49),2.29,-1.26,.94),(84,(.06,-.565,.49),2.29,-1.26,.94),(98,(.06,-.51,.61),3.94,-1.02,1.15),(113,(.06,-.51,.61),3.94,-1.02,1.15),(143,(.46,-.09,.4),3.19,-.9,1.44)]:
 cam.data.ortho_scale=zoom
 cam.location=Vector(focus)+Vector((4,angle,elev))
 cam.rotation_euler=(Vector(focus)-cam.location).to_track_quat('-Z','Y').to_euler()
 cam.keyframe_insert('location',frame=frame);cam.keyframe_insert('rotation_euler',frame=frame)
 cam.data.keyframe_insert('ortho_scale',frame=frame)
for frame,val in [(1,0),(89,0),(90,.032),(91,-.025),(92,.016),(94,-.008),(97,0)]:
 cam.data.shift_y=val;cam.data.keyframe_insert('shift_y',frame=frame)
s.frame_set(1)
b.ops.object.select_all(action='DESELECT')
rig.select_set(True);b.context.view_layer.objects.active=rig
b.ops.wm.save_as_mainfile(filepath=base+'.blend')
if 'movie' in sys.argv:
 s.render.image_settings.media_type='VIDEO'
 s.render.image_settings.file_format='FFMPEG'
 s.render.ffmpeg.format='MPEG4';s.render.ffmpeg.codec='H264'
 s.render.ffmpeg.constant_rate_factor='HIGH';s.render.filepath=base+'.mp4'
 b.ops.render.render(animation=True)
else:
 for f in [26,90,96,97,110,144]:
  s.frame_set(f);s.render.filepath=base+str(f)+'.png'
  b.ops.render.render(write_still=True)

