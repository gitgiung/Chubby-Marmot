"""Blender 5.3 background build. Pass -- movie to render the preview."""
import bpy as b, sys, math, random
from mathutils import Vector, Quaternion
from pathlib import Path
import numpy as np
D=Path(__file__).resolve().parent
b.ops.wm.open_mainfile(filepath=str(D/'HeadbuttTrainer-Rig.blend'))
b.context.preferences.filepaths.save_version=0
s=b.context.scene
s.render.fps=24
s.frame_start=1
s.frame_end=109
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
# Frame, pelvis Y/Z in mm, torso pitch, added head pitch, arm swing, elbow, roll, fist.
beats=[
 (1,0,-6,3,4,1,-13,0,0),(12,4,-10,7,8,5,-19,0,.35),
 (21,-8,-32,12,13,18,-46,0,1),(31,49,-20,-15,-13,-24,-53,0,1),
 (38,58,-22,-19,-14,-29,-56,0,1),(40,30,-29,-6,-16,-22,-45,0,1),
 (42,-38,-39,25,2,19,-21,0,1),(43,-67,-41,39,13,39,-15,0,1),
 (44,-89,-42,48,2,58,-10,0,1),(46,-89,-42,48,2,63,-12,0,1),
 (49,-54,-44,36,9,56,-16,0,1),(54,15,-21,4,6,13,-15,0,.83),
 (60,44,-15,-13,-17,-28,-20,-5,.28),(66,8,-35,6,13,-3,-15,6,.04),
 (73,0,-25,12,19,6,-8,-5,0),(79,0,-23,10,16,2,-9,3,0),
 (86,0,-19,9,15,4,-10,-1,0),(96,0,-8,2,2,1,-14,0,.2),(109,0,-6,3,4,1,-13,0,0)]
def sample(rows):
 for a,c in zip(rows,rows[1:]):
  if a[0]<=f<=c[0]:
   t=(f-a[0])/(c[0]-a[0])
   if not 38<=a[0]<44:t=t*t*(3-2*t)
   return [x+(y-x)*t for x,y in zip(a[1:],c[1:])]
def curve(*pairs):return sample([(1,0),*pairs,(109,0)])[0]
for f in range(1,110):
 y,z,bend,nod,swing,elbow,roll,grip=sample(beats)
 move=Vector((0,y,z))*.001
 p=bones['Hips']
 p.location=p.bone.matrix_local.to_quaternion().inverted()@move
 p.keyframe_insert('location',frame=f,group='Hips')
 pose('Spine',Q(X,bend*.58))
 pose('Chest',Q(X,bend*.42)@Q(Y,roll*.4))
 pose('Neck',Q(X,nod*.4))
 pose('Head',Q(X,nod*.6)@Q(Y,roll)@Q(Z,roll*.65))
 for d,k in [(1,'.L'),(-1,'.R')]:
  legs(k,d,move)
  pose('UpperArm'+k,Q(X,swing+d*roll)@Q(Y,d*(21-abs(swing)*.23-abs(roll)*2)))
  pose('Forearm'+k,Q(X,elbow)@Q(Z,-d*10))
  pose('Hand'+k,Q(X,-roll*1.6))
 anger=curve((12,0),(21,1),(28,1),(34,0))
 yell=curve((28,0),(34,1),(41,1),(44,0))
 heat=curve((13,0),(36,1),(51,1),(71,0))
 blink=curve((42,0),(44,1),(51,1),(54,0),(89,0),(91,1),(93,0))
 shock=curve((51,0),(54,1),(62,1),(68,0))
 pain=curve((62,0),(68,1),(84,1),(89,0))
 for ob,weights in [(body,dict(Fist=grip)),(face,dict(Angry=anger,Shout=yell,Blink=blink,Surprised=shock,Resigned=pain)),(flush,dict(Angry=heat))]:
  for key in ob.data.shape_keys.key_blocks[1:]:
   key.value=weights.get(key.name,0)
   key.keyframe_insert('value',frame=f)
for ob in (body,face,flush,rig):
 data=rig if ob==rig else ob.data.shape_keys
 data.animation_data.action.name='Headbutt_'+ob.name
for label,frame in [('Ready',1),('WindUp',31),('Impact',44),('Recoil',49),('Dazed',66),('Recover',91)]:
 s.timeline_markers.new(label,frame=frame)
def coords(ob):
 mesh=ob.evaluated_get(b.context.evaluated_depsgraph_get()).data
 arr=np.empty(len(mesh.vertices)*3,'f')
 mesh.vertices.foreach_get('co',arr)
 return arr.reshape(-1,3)
s.frame_set(44)
points=coords(body)
idx=points[:,1].argmin()
x,wall,height=map(float,points[idx])
wall=min(wall,float(coords(flush)[:,1].min()))
print('CONTACT',x,wall,height,'rest',body.data.vertices[int(idx)].co,flush=True)
assert body.data.vertices[int(idx)].co.z>.91
for frame in range(1,110):
 s.frame_set(frame)
 assert min(coords(o)[:,1].min() for o in (body,face,flush))>=wall-.0001,frame
 for k in ('.L','.R'):
  foot=bones['Foot'+k]
  assert (foot.head-foot.bone.head_local).length<.0001
s.frame_set(1)
base=str(D/'Headbutt')
b.ops.object.select_all(action='DESELECT')
for ob in (body,face,flush,rig):ob.select_set(True)
# A single clip keeps the morph tracks synchronized with the armature.
def combine_glb(path):
 import json,struct
 raw=path.read_bytes()
 size=struct.unpack_from('<I',raw,12)[0]
 doc=json.loads(raw[20:20+size])
 clip=dict(name='Headbutt',channels=[],samplers=[])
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
 combine_glb(D/'Headbutt.glb')
random.seed(26)
R=random.uniform
def mat(name,col):
 m=b.data.materials.new(name)
 m.diffuse_color=(*col,1)
 m.use_nodes=True
 m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(*col,1)
 return m
stone=mat('Blue slate',(.185,.238,.27))
light=mat('Stone chips',(.34,.39,.4))
grass=mat('Meadow',(.23,.32,.13))
leaf=mat('Sprout',(.21,.36,.092))
earth=mat('Ochre',(.63,.43,.22))
def rock(name,loc,scale,material,sub=1):
 b.ops.mesh.primitive_ico_sphere_add(subdivisions=sub,radius=1,location=loc)
 ob=b.context.object
 ob.name=name
 for v in ob.data.vertices:
  v.co*=R(.88,1.12)
  for i in range(3):v.co[i]*=scale[i]
 ob.data.materials.append(material)
 return ob
boulder=rock('Training Boulder',(0,wall-.34,.34),(.5,.49,.62),stone,2)
for v in boulder.data.vertices:
 v.co.y=min(v.co.y,.34)
 v.co.z=min(v.co.z,.536+.08*v.co.y-.06*v.co.x)
 # Broad vertical striking face
 if abs(v.co.x)<.36 and v.co.y>.075 and -.05<v.co.z<.54:v.co.y=.34
bevel=boulder.modifiers.new('Rounded edges','BEVEL')
bevel.width=.016;bevel.segments=3
b.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.003))
floor=b.context.object
floor.name='Ground'
floor.data.materials.append(grass)
for j in range(42):
 y=R(-1.48,.94);x=R(-1.8,1)
 if -.45<x<.5 and -.55<y<.4:continue
 r=R(.018,.077)
 rock('Pebble',(x,y,0),(r,r*.8,r*.57),random.choice([stone,light,earth]))
 if j%2:
  for i in range(3):
   blade=rock('Grass',(x+.05,y+.024*i,.025),(.014,.013,R(.035,.076)),leaf)
   blade.rotation_euler.x=(i-1)*.5
for j in range(18):
 r=R(.006,.023)
 chip=rock('Impact chip',(0,0,0),(r,.8*r,1.2*r),random.choice([stone,light]))
 vx,vy,vz=random.choice([-1,1])*R(.8,1.65),R(.24,.75),R(.6,2.15)
 for f in range(43,61):
  t=(f-44)/24
  chip.location=(vx*t,wall+.026+vy*t,height+vz*t-4.9*t*t)
  chip.rotation_euler=(t*11,t*17,t*8)
  chip.scale=(max(0,min(1,(f-43),(60-f)/6)),)*3
  for attr in ['location','rotation_euler','scale']:chip.keyframe_insert(attr,frame=f)
s.render.engine='CYCLES'
s.cycles.samples=3
s.cycles.max_bounces=2
s.cycles.use_denoising=True
s.render.use_persistent_data=True
s.world=b.data.worlds.new('Daylight')
s.world.color=(.36,.42,.53)
for loc,power,size in [((2,-3,4),225,3),((-2,1,3),145,2)]:
 b.ops.object.light_add(type='AREA',location=loc)
 l=b.context.object
 l.rotation_euler=(Vector((0,-.3,.45))-l.location).to_track_quat('-Z','Y').to_euler()
 l.data.energy=power;l.data.size=size
s.view_settings.view_transform='Standard'
b.ops.object.camera_add()
cam=s.camera=b.context.object
cam.data.type='ORTHO'
cam.data.ortho_scale=2.48
target=Vector((0,-.39,.475))
cam.location=target+Vector((4,-1.14,.87))
cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
for f,val in [(1,0),(43,0),(44,.024),(45,-.014),(46,.009),(48,0),(109,0)]:
 cam.data.shift_y=val;cam.data.keyframe_insert('shift_y',frame=f)
s.render.resolution_x=768;s.render.resolution_y=432;s.render.resolution_percentage=100
for area in b.context.screen.areas:
 if area.type=='VIEW_3D':
  v=area.spaces.active
  v.region_3d.view_perspective='CAMERA'
  v.region_3d.view_camera_zoom=10
  v.overlay.show_overlays=False
b.ops.object.select_all(action='DESELECT')
rig.select_set(True);b.context.view_layer.objects.active=rig
s.frame_set(1)
b.ops.wm.save_as_mainfile(filepath=base+'.blend')
if 'movie' in sys.argv:
 s.render.image_settings.media_type='VIDEO'
 s.render.image_settings.file_format='FFMPEG'
 s.render.ffmpeg.format='MPEG4';s.render.ffmpeg.codec='H264'
 s.render.ffmpeg.constant_rate_factor='HIGH'
 s.render.filepath=base+'.mp4'
 b.ops.render.render(animation=True)
else:
 for f in [31,44,49,70]:
  s.frame_set(f)
  s.render.filepath=base+str(f)+'.png'
  b.ops.render.render(write_still=True)

