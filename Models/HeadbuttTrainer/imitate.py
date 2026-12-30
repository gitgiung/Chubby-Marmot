"""Build from the existing Marmot08 and trainer rigs. Blender 5.3 -b -P imitate.py -- export movie"""
import bpy as b, math, sys, random
from pathlib import Path
from mathutils import Vector,Quaternion
import numpy as np
D=Path(__file__).resolve().parent
b.ops.wm.open_mainfile(filepath=str(D.parent/'Himalayan08-Rig-v4/Marmot08.blend'))
b.context.preferences.filepaths.save_version=0
s=b.context.scene
r=s.objects['MarmotRig']
m=s.objects['Himalayan08-Quadruped']
bones=r.pose.bones
r.animation_data.action=b.data.actions['Lower']
s.frame_set(1)
for ob in [m,m.data.shape_keys]:
 ob.animation_data_clear()
for mod in list(m.modifiers):
 if mod.type!='ARMATURE':m.modifiers.remove(mod)
poses=[]
for frame in range(1,26):
 s.frame_set(frame)
 poses.append({p.name:(p.location.copy(),p.matrix_basis.to_quaternion(),p.scale.copy(),p.matrix.to_quaternion()) for p in bones})
r.animation_data_clear()
action=b.data.actions.new('Imitate_Headbutt_Fall')
r.animation_data_create().action=action
s.render.fps=24;s.frame_start=1;s.frame_end=137
s.timeline_markers.clear()
for f,n in [(1,'Watch'),(44,'Teacher'),(60,'Curious'),(78,'Ready'),(88,'Hit'),(94,'Recoil'),(102,'Flop'),(110,'Paddle'),(130,'Dazed')]:
 s.timeline_markers.new(n,frame=f)
def q(axis,a):return Quaternion(axis,math.radians(a))
X,Y,Z=(1,0,0),(0,1,0),(0,0,1)
def anim(*pts):
 if f<=pts[0][0]:return pts[0][1]
 for (a,x),(c,y) in zip(pts,pts[1:]):
  if f<=c:
   t=(f-a)/(c-a)
   return x+(y-x)*t*t*(3-2*t)
 return pts[-1][1]
def points():
 mesh=m.evaluated_get(b.context.evaluated_depsgraph_get()).data
 arr=np.empty(3*len(mesh.vertices),'f')
 mesh.vertices.foreach_get('co',arr)
 return arr.reshape(-1,3)
prev={}
samples=[]
for f in range(1,138):
 s.frame_set(f)
 lower=anim((1,0),(65,0),(73,6),(80,0),(83,0),(88,21),(90,21),(96,0))
 a=int(lower);t=lower-a
 pitch=anim((1,8),(27,16),(43,13),(46,1),(53,10),(61,7),(70,-30),(74,-26),(81,21),(83,21),(88,-80),(90,-80),(94,1),(98,-14),(102,5),(106,-15),(115,-4),(137,-5))
 turn=anim((1,37),(43,41),(58,34),(69,0),(104,0),(118,-22),(137,-38))
 tilt=anim((1,0),(18,9),(29,0),(49,0),(59,-23),(69,0),(108,0),(124,12))
 roll=anim((90,0),(94,10),(102,106),(107,95),(113,104),(120,102))
 sweep=anim((1,0),(72,5),(80,-9),(84,-10),(88,32),(91,35),(96,101),(104,109),(124,106))
 wave=anim((90,0),(96,1),(112,1),(128,0))
 up=anim((1,0),(28,12),(41,3),(45,28),(53,1),(73,13),(81,29),(88,-22),(91,-18),(96,60),(103,18),(114,36),(130,20))
 bend=anim((1,0),(44,4),(49,-4),(57,0),(75,0),(82,13),(88,0),(94,0),(100,10),(107,-5),(120,0))
 delta={'Spine':q(Y,-bend),'Neck':q(Y,-pitch*.55),'Head':q(Z,-turn)@q(X,tilt)@q(Y,-pitch*.45),
        'Tail.01':q(Z,sweep)@q(Y,anim((84,0),(89,20),(100,3),(115,0))),
        'Tail.02':q(Z,anim((90,0),(100,-8),(115,-16),(130,0)))}
 for d,k in [(1,'.L'),(-1,'.R')]:
  flutter=wave*d*math.sin((f-95)*.8)
  delta['UpperArm'+k]=q(X,d*(wave*27+abs(up)*.21))@q(Y,-up-19*flutter)
  delta['FrontPaw'+k]=q(Y,-24*flutter)
  delta['Thigh'+k]=q(Y,-wave*6+flutter*34)
  delta['Shin'+k]=q(Y,flutter*23)
  delta['HindPaw'+k]=q(Y,-flutter*30)
 for p in bones:
  loc,rot,sc,world=poses[a][p.name]
  l2,r2,s2,w2=poses[a+1][p.name]
  p.location=loc.lerp(l2,t);p.scale=sc.lerp(s2,t)
  rot=rot.slerp(r2,t);world=world.slerp(w2,t)
  if p.name in delta:rot=rot@world.inverted()@delta[p.name]@world
  if p.name=='Root':
   rest=p.bone.matrix_local.to_quaternion()
   rot=rest.inverted()@q(Y,-roll)@rest
  if p.name in prev and prev[p.name].dot(rot)<0:rot.negate()
  prev[p.name]=rot.copy()
  p.rotation_mode='QUATERNION';p.rotation_quaternion=rot
 root=bones['Root']
 pivot=Vector((-.21,0,.16))
 offset=pivot-q(Y,-roll)@pivot
 offset.x-=anim((90,0),(96,.17),(102,.31),(109,.34))
 root.location=(0,0,0)
 b.context.view_layer.update()
 pts=points()
 # Fit to the support surface, then add a short free flight and rebound.
 hop=0
 for start,end,h in [(92,102,.115),(102,108,.032),(108,112,.009)]:
  if start<=f<=end:
   u=(f-start)/(end-start);hop=4*h*u*(1-u)
 offset.z=hop-float(pts[:,2].min())
 root.location=root.bone.matrix_local.to_quaternion().inverted()@offset
 for p in bones:
  for prop in ['location','rotation_quaternion','scale']:p.keyframe_insert(prop,frame=f,group=p.name)
 pts+=np.array(offset)
 samples.append(pts)
 if f in [102,120,137]:print("floor",pts[pts[:,2].argmin()],pts[pts[:,0]<-.92,2].min())
 if f in [1,81,88,94,99,102,115,137]:
  print(f,pts.min(0),pts.max(0),pts[pts[:,0].argmax()],flush=True)
base=str(D/'FirstTry')
s.frame_set(1)
b.ops.object.select_all(action='DESELECT')
r.select_set(True);m.select_set(True);b.context.view_layer.objects.active=r
# A single clip keeps the morph tracks synchronized with the armature.
def combine_glb(path):
 import json,struct
 raw=path.read_bytes()
 size=struct.unpack_from('<I',raw,12)[0]
 doc=json.loads(raw[20:20+size])
 clip=dict(name='Imitate_Headbutt_Fall',channels=[],samplers=[])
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
 b.ops.export_scene.fbx(filepath=base+'.fbx',use_selection=True,apply_scale_options='FBX_SCALE_ALL',add_leaf_bones=False,bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,bake_anim_simplify_factor=0,use_mesh_modifiers=False,path_mode='COPY',embed_textures=True)
 b.ops.export_scene.gltf(filepath=base+'.glb',export_format='GLB',use_selection=True,export_animation_mode='SCENE',export_frame_range=True,export_force_sampling=True)
 combine_glb(D/'FirstTry.glb')
# The trainer and both rocks live only in the example scene.
with b.data.libraries.load(str(D/'Headbutt.blend')) as (src,dst):
 dst.objects=[n for n in src.objects if n.startswith(('Training','Villager','Flush','Expressions','Ground','Impact','Area'))]
for obj in dst.objects:s.collection.objects.link(obj)
scale=.67
origin=Vector((1.12,.085,0))
r.scale=(scale,)*3;r.rotation_euler.z=-math.pi/2;r.location=origin
print('mesh parent',m.parent,flush=True)
def xyz(x,y,z):return origin+Vector((y,-x,z))*scale
random.seed(31)
R=random.uniform
stone=s.objects['Training Boulder'].data.materials[0]
def pebble(name,loc,radii,n=2):
 b.ops.mesh.primitive_ico_sphere_add(subdivisions=n,radius=1,location=loc)
 ob=b.context.object;ob.name=name
 ob.data.materials.append(stone)
 for v in ob.data.vertices:
  for i in range(3):v.co[i]*=radii[i]
 return ob
# Fit a rounded target to the swept volume at the first strike.
def limit(pts):
 h=1-(pts[:,1]/.204)**2-((pts[:,2]-.122)/.216)**2
 a=pts[:,0]+.194*np.sqrt(np.maximum(h,0))
 a[h<0]=-10
 return a.max(),pts[a.argmax()]
dist,pos=max((limit(p) for p in samples),key=lambda pair:pair[0])
print('hit',dist,pos,[(i+1,round(float(limit(p)[0]),3)) for i,p in enumerate(samples) if limit(p)[0]>dist-.04],flush=True)
target=pebble('Practice Stone',xyz(dist,0,.122),(.204*scale,.194*scale,.216*scale),3)
for v in target.data.vertices:
 if v.co.y<.055:v.co*=R(.96,1.04)
# Match the tessellated rock to the forehead, accounting for flat facets.
from mathutils.bvhtree import BVHTree
s.frame_set(88)
b.context.view_layer.update()
ev=m.evaluated_get(b.context.evaluated_depsgraph_get())
verts=[ev.matrix_world@v.co for v in ev.data.vertices]
tree=BVHTree.FromPolygons([target.matrix_world@v.co for v in target.data.vertices],[p.vertices[:] for p in target.data.polygons])
gap,shift=min(((h[3],p-h[0]) for p in verts for h in [tree.find_nearest(p)]),key=lambda x:x[0])
assert gap<.004
target.location+=shift
s.frame_set(1)
for j in range(26):
 x=R(-.28,1.88);y=R(-1.36,1.1)
 if x>.74 and y>-.42:continue
 size=R(.01,.039)
 pebble('Gravel',(x,y,0),(size,size*.72,size*.56),1)
s.render.engine='CYCLES';s.cycles.samples=2;s.cycles.max_bounces=2
s.cycles.use_denoising=True;s.render.use_persistent_data=True
s.world=b.data.worlds.new('Sky');s.world.color=(.36,.42,.53)
s.view_settings.view_transform='Standard'
s.render.resolution_x=768;s.render.resolution_y=432;s.render.resolution_percentage=100
b.ops.object.camera_add()
cam=s.camera=b.context.object
cam.data.type='ORTHO'
for frame,focus,zoom,angle in [(1,(.45,-.29,.437),2.76,-1.52),(46,(.45,-.29,.437),2.76,-1.52),(66,(1.12,.077,.285),1.38,-1.4),(84,(1.12,.077,.285),1.38,-1.4),(91,(1.12,.087,.29),1.45,-1.32),(104,(1.12,.329,.23),1.48,-1.13),(137,(1.12,.5,.176),1.13,-1.32)]:
 cam.data.ortho_scale=zoom
 cam.location=Vector(focus)+Vector((4,angle,1.47))
 cam.rotation_euler=(Vector(focus)-cam.location).to_track_quat('-Z','Y').to_euler()
 cam.keyframe_insert('location',frame=frame);cam.keyframe_insert('rotation_euler',frame=frame)
 cam.data.keyframe_insert('ortho_scale',frame=frame)
for area in b.context.screen.areas:
 if area.type=='VIEW_3D':
  v=area.spaces.active;v.region_3d.view_perspective='CAMERA';v.region_3d.view_camera_zoom=8
  v.overlay.show_overlays=False;v.shading.type='SOLID';v.shading.color_type='TEXTURE'
for mat in m.data.materials:
 bs=mat.node_tree.nodes.get('Principled BSDF')
 if bs and bs.inputs['Base Color'].links:mat.node_tree.nodes.active=bs.inputs['Base Color'].links[0].from_node
for frame,val in [(1,0),(87,0),(88,.016),(89,-.01),(91,0),(101,0),(102,.019),(104,-.008),(106,0)]:
 cam.data.shift_y=val;cam.data.keyframe_insert('shift_y',frame=frame)
s.frame_set(1)
b.ops.object.select_all(action='DESELECT')
r.select_set(True);b.context.view_layer.objects.active=r
b.ops.wm.save_as_mainfile(filepath=base+'.blend')
if 'movie' in sys.argv:
 s.render.image_settings.media_type='VIDEO'
 s.render.image_settings.file_format='FFMPEG'
 s.render.ffmpeg.format='MPEG4';s.render.ffmpeg.codec='H264'
 s.render.ffmpeg.constant_rate_factor='HIGH';s.render.filepath=base+'.mp4'
 b.ops.render.render(animation=True)
else:
 for f in [44,81,88,99,102,119,137]:
  s.frame_set(f);s.render.filepath=base+str(f)+'.png'
  b.ops.render.render(write_still=True)

