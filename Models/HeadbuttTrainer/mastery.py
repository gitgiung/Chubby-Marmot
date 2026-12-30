"""Blender 5.3: build the closing beat from FirstTry and Shatter."""
import bpy as b, math, random, sys
from mathutils import Vector, Quaternion
from pathlib import Path
import numpy as np
D=Path(__file__).resolve().parent
def snapshot(r):
 return {p.name:(p.location.copy(),p.rotation_quaternion.copy(),p.scale.copy(),p.matrix.to_quaternion()) for p in r.pose.bones}
b.ops.wm.open_mainfile(filepath=str(D/'FirstTry.blend'))
s=b.context.scene
poses={}
for f in [1,70,81,85,87,88,94,96,99]:
 s.frame_set(f)
 poses[f]=snapshot(s.objects['MarmotRig'])
s.objects['MarmotRig'].animation_data.action=b.data.actions['Look']
s.frame_set(1)
poses[1]=snapshot(s.objects['MarmotRig'])
b.ops.wm.open_mainfile(filepath=str(D/'Shatter.blend'))
b.context.preferences.filepaths.save_version=0
s=b.context.scene
s.frame_set(144)
r=s.objects['MarmotRig'];m=s.objects['Himalayan08-Quadruped']
rig=s.objects['VillagerRig'];cam=s.camera
poses[0]=snapshot(r)
# Keep the outer collar on the jacket during the trainer's head turn.
jacket=s.objects['Villager11-HeadbuttTrainer']
groups=jacket.vertex_groups
for v in jacket.data.vertices:
 x,y,z=v.co
 if .64<z<.728:
  t=max(0,min(1,(math.hypot(x,y-.02)-.109)/.044))*max(0,min(1,(.724-z)/.026))
  for name in ('Head','Neck'):
   g=groups[name]
   weight=sum(w.weight for w in v.groups if w.group==g.index)
   if weight*t>0:
    g.add([v.index],weight*(1-t),'REPLACE')
    groups['Chest'].add([v.index],weight*t,'ADD')
mentor=snapshot(rig)
for ob in list(s.objects):
 if ob.name.startswith('Grit') or ob.name=='Training Boulder':
  b.data.objects.remove(ob,do_unlink=True)
  continue
 ob.animation_data_clear()
 if ob.type=='MESH' and ob.data.shape_keys:ob.data.shape_keys.animation_data_clear()
cam.data.animation_data_clear()
s.timeline_markers.clear()
for f,n in [(1,'Resolve'),(17,'Spring'),(24,'Land'),(42,'Focus'),(57,'Wind up'),(64,'Strike'),(92,'Look up'),(111,'Teacher nod'),(129,'Marmot nod')]:
 s.timeline_markers.new(n,frame=f)
X,Y,Z=(1,0,0),(0,1,0),(0,0,1)
def Q(axis,ang):return Quaternion(axis,math.radians(ang))
def ease(t):return t*t*(3-2*t)
def val(*keys):
 if f<=keys[0][0]:return keys[0][1]
 for (i,a),(j,c) in zip(keys,keys[1:]):
  if f<=j:return a+(c-a)*ease((f-i)/(j-i))
 return keys[-1][1]
def local(p,rot,world,delta):
 return rot@world.inverted()@delta@world
def key(p):
 for attr in ('location','rotation_quaternion','scale'):p.keyframe_insert(attr,frame=f,group=p.name)
def coords():
 mesh=m.evaluated_get(b.context.evaluated_depsgraph_get()).data
 v=np.empty(3*len(mesh.vertices),'f')
 mesh.vertices.foreach_get('co',v)
 return v.reshape(-1,3)
# Pull the inside of each eye down, compress lids and push the brow forward.
focus=m.shape_key_add(name='Determined',from_mix=False)
for pt in focus.data:
 x,y,z=pt.co;dy=abs(y)-.064
 w=math.exp(-((x-.411)/.026)**2-(dy/.022)**2-((z-.319)/.019)**2)
 pt.co.z+=w*(.43*dy-.49*(z-.319))
 pt.co.x+=w*.004
 pt.co.y+=math.copysign(w*.002,y)
# Reference poses are sampled from the original attempt. The spring, strike
# follow-through and exchange of nods have their own timing.
beats=[(1,0),(12,0),(16,99),(19,96),(21,94),(24,70),(31,1),(47,1),(57,81),(59,81),(61,85),(63,87),(64,88),(69,88),(75,85),(83,1),(144,1)]
for f in range(1,145):
 s.frame_set(f)
 for (i,a),(j,c) in zip(beats,beats[1:]):
  if i<=f<=j:break
 t=(f-i)/(j-i)
 if i not in [12,16,19,59,61,63]:t=ease(t)
 wind=val((1,0),(6,0),(12,1),(18,0))
 intent=val((30,0),(40,1),(60,1),(64,0))
 focus.value=val((7,0),(13,.65),(24,.2),(36,1),(68,1),(82,0))
 focus.keyframe_insert('value',frame=f)
 gaze=val((81,0),(98,1))
 reply=val((120,0),(123,-4),(129,27),(132,26),(139,-2),(144,0))
 follow=val((64,0),(67,1),(71,0))
 recoil=val((63,0),(68,1),(77,0))
 pitch=val((30,0),(42,-19),(47,-21),(57,6),(61,0),(78,0),(84,-13),(96,12))
 for p in r.pose.bones:
  l,q,sc,w=poses[a][p.name];l2,q2,sc2,w2=poses[c][p.name]
  p.location=l.lerp(l2,t);p.scale=sc.lerp(sc2,t)
  rot=q.slerp(q2,t);world=w.slerp(w2,t)
  n=p.name
  if n in ('Neck','Head'):
   amount=.54 if n=='Neck' else .46
   rot=local(p,rot,world,Q(Z,-amount*(60*gaze-18*intent))@Q(Y,amount*(reply*1.24-pitch+32*wind+8*follow)))
  if n=='Spine':rot=local(p,rot,world,Q(Y,wind*12+follow*6)@Q(Z,-gaze*12))
  if n.startswith('UpperArm'):
   rot=local(p,rot,world,Q(Y,-27*wind+intent*9+follow*36)@Q(X,(1 if n.endswith('L') else -1)*val((12,0),(18,29),(26,0),(63,0),(68,14),(77,0))))
  if n.startswith('Thigh'):rot=local(p,rot,world,Q(Y,-wind*37))
  if n=='Tail.02':rot=local(p,rot,world,Q(Y,val((30,0),(42,16),(58,0),(69,18),(83,0),(122,0),(129,14),(139,0))))
  p.rotation_mode='QUATERNION';p.rotation_quaternion=rot
 root=r.pose.bones['Root']
 pos=root.bone.matrix_local.to_quaternion()@root.location
 pos.x+=val((64,0),(68,.055),(78,0))
 root.location=(0,0,0)
 b.context.view_layer.update()
 v=coords()
 hop=0
 if 14<f<24:
  phase=(f-14)/10;hop=.102*4*phase*(1-phase)
 pos.z=hop-float(v[:,2].min())
 root.location=root.bone.matrix_local.to_quaternion().inverted()@pos
 for p in r.pose.bones:key(p)
 # Keep the trainer's foot placement from the last shot.
 nod=val((101,0),(105,-4),(111,19),(114,19),(121,0))
 tracking=val((1,0),(24,3),(56,3),(64,12),(72,3),(86,1))
 for p in rig.pose.bones:
  l,rot,sc,w=mentor[p.name]
  if p.name in ('Head','Neck'):
   # Turn toward the practice stone, then back to the standing marmot.
   yaw=val((1,0),(27,-19),(49,-20),(64,-37),(75,-37),(93,-23))
   rot=local(p,rot,w,Q(Z,yaw*.5)@Q((-.15,.99,0),(nod+tracking)*.5))
  if p.name=='Chest':rot=local(p,rot,w,Q(X,1.1*math.sin((f-1)/9)))
  p.rotation_quaternion=rot
  key(p)
 for name,amount in [('Blink',val((10,0),(12,1),(14,0),(63,0),(65,1),(68,0),(107,0),(111,1),(115,0))),('Surprised',recoil*.57)]:
  k=s.objects['Expressions'].data.shape_keys.key_blocks[name]
  k.value=amount;k.keyframe_insert('value',frame=f)
r.animation_data.action.name='Marmot_Smash_Nod'
rig.animation_data.action.name='Trainer_Approval'
s.frame_set(1)
base=str(D/'Mastery')
# Fracture the existing boulder by clipping it against Voronoi bisectors.
import bmesh
random.seed(71)
R=random.uniform
rock=s.objects['Practice Stone']
stone=rock.data.materials[0]
core=stone.copy();core.name='Fresh slate'
core.diffuse_color=(.33,.415,.45,1)
core.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=core.diffuse_color
seeds=[Vector((R(-.093,.093),R(-.092,.092),R(-.062,.106))) for i in range(19)]
def switch(o,appear):
 for f,t in [(64,appear),(65,not appear)]:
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
world.point_cache.frame_start=64;world.point_cache.frame_end=144
world.substeps_per_frame=10;world.solver_iterations=18
shards=[]
for i,p in enumerate(seeds):
 bm=bmesh.new();bm.from_mesh(rock.data)
 def cut(pt,n,inside):
  res=bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),plane_co=pt,plane_no=n,dist=.000001,clear_outer=True)
  edges=[e for e in res['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
  if edges:
   for facecut in bmesh.ops.holes_fill(bm,edges=edges)['faces']:facecut.material_index=inside
 cut(Vector((0,0,-.081)),Vector((0,0,-1)),1)
 for other in sorted(seeds,key=lambda v:(v-p).length_squared):
  if other==p:continue
  cut((p+other)*.5,(other-p).normalized(),1)
  if not bm.faces:break
 if len(bm.faces)<4 or bm.calc_volume()<.000004:bm.free();continue
 bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
 volume=bm.calc_volume()
 center=sum((v.co for v in bm.verts),Vector())/len(bm.verts)
 for v in bm.verts:v.co=(v.co-center)*.971
 mesh=b.data.meshes.new('Split slate')
 bm.to_mesh(mesh);bm.free();mesh.update()
 mesh.materials.append(stone);mesh.materials.append(core)
 ob=b.data.objects.new(f'Shard.{i:02}',mesh);s.collection.objects.link(ob)
 loc=rock.location+center
 ob.location=loc
 ob.rotation_mode='QUATERNION'
 rb=physics(ob)
 rb.mass=max(.02,volume*110)
 rb.linear_damping=.3;rb.angular_damping=.42
 rb.kinematic=True;rb.keyframe_insert('kinematic',frame=68)
 rb.kinematic=False;rb.keyframe_insert('kinematic',frame=69)
 strength=.68+loc.z*1.4
 velocity=Vector((center.x*7+R(-.45,.45),-1.08+center.y*5+R(-.25,.2),R(.9,1.9)+center.z*3))*strength
 spin=Quaternion(Vector((R(-1,1),R(-1,1),R(-1,1))).normalized(),R(-.3,.3))
 for t in range(5):
  ob.location=loc+velocity*(t/24)+Vector((0,0,-4.645*(t/24)**2))
  ob.rotation_quaternion=Quaternion(spin.axis,spin.angle*t)
  bottom=min((ob.rotation_quaternion@v.co).z for v in mesh.vertices)
  ob.location.z=max(ob.location.z,-bottom)
  ob.keyframe_insert('location',frame=64+t);ob.keyframe_insert('rotation_quaternion',frame=64+t)
 shards.append(ob)
print('Fractured',len(shards),flush=True)
# Sample Bullet transforms so playback and timeline scrubbing need no cache.
motion={ob:[] for ob in shards}
for f in range(64,145):
 s.frame_set(f)
 for ob in shards:motion[ob].append(ob.matrix_world.copy())
b.ops.rigidbody.world_remove()
b.data.objects.remove(floor,do_unlink=True)
for ob in shards:
 ob.animation_data_clear()
 prev=Quaternion()
 for f,mat in enumerate(motion[ob],64):
  ob.location=mat.translation
  rot=mat.to_quaternion()
  if prev.dot(rot)<0:rot.negate()
  prev=rot;ob.rotation_quaternion=rot
  ob.keyframe_insert('location',frame=f)
  ob.keyframe_insert('rotation_quaternion',frame=f)
 bevel=ob.modifiers.new('Broken edge','BEVEL');bevel.width=.0018;bevel.segments=2
 switch(ob,True)
switch(rock,False)

for i in range(26):
 radius=R(.004,.013)
 b.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=radius)
 chip=b.context.object;chip.name='Speck'
 chip.data.materials.append(random.choice([core,stone]))
 start=rock.location+Vector((R(-.06,.06),R(.03,.08),R(.04,.1)))
 v=Vector((R(-1.7,1.7),R(-2,-.28),R(.35,2.35)))
 for f in range(64,83):
  t=(f-64)/24
  chip.location=start+t*v+Vector((0,0,-4.645*t*t))
  chip.location.z=max(radius,chip.location.z)
  chip.rotation_euler=(t*11,t*7,0)
  chip.scale=(min(1,f-64,(82-f)/8),)*3
  for prop in ('location','rotation_euler','scale'):chip.keyframe_insert(prop,frame=f)
shots=[
 (1,(.46,-.09,.4),3.19,-.9,1.44),
 (15,(1.12,.33,.31),1.67,-1.17,1.36),
 (27,(1.12,.127,.282),1.28,-1.8,1.05),
 (39,(1.13,.13,.456),.49,-5.65,1.12),
 (46,(1.13,.13,.456),.49,-5.65,1.12),
 (58,(1.12,-.018,.295),1.417,-1.36,1.06),
 (64,(1.12,-.065,.263),1.42,-1.32,1.11),
 (72,(1.12,-.218,.29),1.92,-1.24,1.3),
 (81,(1.12,-.218,.29),1.92,-1.24,1.3),
 (91,(.81,-.015,.487),2.43,-4.0,1.53),
 (101,(.545,.124,.49),2.21,-9.4,2.1),
 (144,(.545,.124,.49),2.06,-9.4,2.1)]
for frame in range(1,145):
 for (i,pa,za,aa,ha),(j,pb,zb,ab,hb) in zip(shots,shots[1:]):
  if i<=frame<=j:break
 t=ease((frame-i)/(j-i))
 focus=Vector(pa).lerp(Vector(pb),t)
 zoom=za+(zb-za)*t;angle=aa+(ab-aa)*t;elev=ha+(hb-ha)*t
 cam.data.ortho_scale=zoom
 cam.location=Vector(focus)+Vector((4,angle,elev))
 cam.rotation_euler=(Vector(focus)-cam.location).to_track_quat('-Z','Y').to_euler()
 cam.keyframe_insert('location',frame=frame);cam.keyframe_insert('rotation_euler',frame=frame)
 cam.data.keyframe_insert('ortho_scale',frame=frame)
for frame,val in [(1,0),(63,0),(64,.026),(65,-.016),(66,.012),(68,0)]:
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
 for f in [17,41,64,70,104,111,129,144]:
  s.frame_set(f);s.render.filepath=base+str(f)+'.png'
  b.ops.render.render(write_still=True)

