"""Adapt the Rancher-04 motion curves to the measured villager armatures."""
from pathlib import Path
from mathutils import Vector,Quaternion
from math import sin,cos,sqrt,pi
import math,sys,bpy,numpy as np
ROOT=Path(__file__).resolve().parent
names=['Neutral','Suspicious','Surprised','Angry','Shout','Resigned']
X,Y,Z=(1,0,0),(0,1,0),(0,0,1)
def smooth(v):
 t=max(0,min(1,v));return t*t*(3-2*t)
def animate(num):
 src,=(ROOT.parent/'Villagers-Expressions').glob(f'{num:02}-*/*.blend')
 folder=ROOT/src.parent.name
 folder.mkdir(exist_ok=True)
 output=folder/src.stem.replace('-Rig','-Animated')
 bpy.ops.wm.open_mainfile(filepath=str(src))
 bpy.context.preferences.filepaths.save_version=0
 s=bpy.context.scene
 rig=s.objects['VillagerRig']
 face,flush=s.objects['Expressions'],s.objects['Flush']
 from runpy import run_path
 o=next(ob for ob in s.objects if ob.type=='MESH' and ob.name.startswith('Villager'))
 profile=run_path(str(ROOT.parent/'eye_profile.py'))
 profile['fit_eyes'](face.data, num)
 if num==1:profile['fit_baker_temples'](face.data,o.data,flush.data)
 profile['seat_eyes'](face.data,num)
 profile['clean_blush_seams'](face.data,flush.data)
 bpy.ops.object.select_all(action='DESELECT')
 for ob in (rig,face,flush,o):ob.select_set(True)
 bpy.context.view_layer.objects.active=rig
 def show(i):
  for obj in (face,flush):
   for key in obj.data.shape_keys.key_blocks[1:]:key.value=float(key.name==names[i])
 scale=(rig.data.bones['Thigh.L'].head_local.z-rig.data.bones['Shin.L'].tail_local.z)/.277
 print('START',num,scale,flush=True)
 s.frame_end=488
 s.timeline_markers.new('GiveUp',frame=405)
 s.timeline_markers.new('Shout',frame=357)
 s.timeline_markers.new('Angry',frame=309)
 s.timeline_markers.new('Detect',frame=260)
 s.timeline_markers.new('Run',frame=243)
 s.timeline_markers.new('Idle',frame=145)
 s.timeline_markers.new('Walk',frame=218)
 bones=rig.pose.bones
 def Q(axis,angle):
  return Quaternion(axis,math.radians(angle))
 def pose(n,q):
  b=bones[n]
  r=b.bone.matrix_local.to_quaternion()
  b.rotation_mode='QUATERNION'
  b.rotation_quaternion=r.inverted()@q@r
  b.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=n)
 def translate(n,vec):
  b=bones[n]
  b.location=b.bone.matrix_local.to_quaternion().inverted()@(vec*scale)
  b.keyframe_insert(data_path='location',frame=frame,group=n)
 soles={}
 for d in [-1,1]:
  soles[d]=min(v.co.z for v in o.data.vertices if v.co.x*d>0 and v.co.z<.04)
 def leg(d,k,move,step,lift,pitch=0):
  # Analytic two-link solve in armature space, knee pointing forward.
  u,l=bones['Thigh'+k].bone,bones['Shin'+k].bone
  p=u.head_local+move*scale
  ankle=l.tail_local+Vector((0,step*scale,lift*scale-soles[d]))
  delta=ankle-p
  length=delta.length
  assert length<u.length+l.length,(frame,length,u.length+l.length)
  line=delta.normalized()
  pole=Vector((d*.10,-1,0))
  pole=(pole-line*pole.dot(line)).normalized()
  dist=(length**2+u.length**2-l.length**2)/(2*length)
  knee=p+line*dist+pole*sqrt(max(0,u.length**2-dist**2))
  thigh=(u.tail_local-u.head_local).rotation_difference(knee-p)
  shin=(l.tail_local-l.head_local).rotation_difference(ankle-knee)
  pose('Thigh'+k,thigh)
  pose('Shin'+k,thigh.inverted()@shin)
  pose('Foot'+k,shin.inverted()@Q(X,pitch))
 # Keep the expression sequence intact before the new curves start.
 frame=144
 translate('Hips',Vector((0,0,0)))
 for k in ['.L','.R']:
  for n in ['Thigh','Shin','Foot','Shoulder','UpperArm','Forearm','Hand']:pose(n+k,Quaternion())
 for frame in range(145,243):
  walk=frame>=218
  j=frame-(218 if walk else 145)
  t=2*pi*j/(24 if walk else 72)
  sway=sin(t-.24) if walk else sin(t)
  breath=sin(t) if not walk else -cos(2*t)
  shift=Vector((sway*(.028 if walk else .005),0,(-.022-.011*cos(2*t-.48)) if walk else -.005+.0018*breath))
  translate('Hips',shift)
  glance=0 if walk else 10*smooth((j-11)/10)*(1-smooth((j-30)/12))-5*smooth((j-44)/8)*(1-smooth((j-57)/12))
  pose('Spine',Q(Y,sway*(2.8 if walk else .7))@Q(X,-4 if walk else -.7*breath))
  pose('Chest',Q(Z,4*cos(t) if walk else .9*breath)@Q(X,1.3*breath))
  pose('Neck',Q(Z,glance-(3*cos(t) if walk else 0)))
  pose('Head',Q(Y,-1.8*sway if walk else -.5*sway)@Q(X,(6+1.8*sin(2*t-.7)) if walk else 1.8+1.4*sin(t-.6)))
  for d,k in [(1,'.L'),(-1,'.R')]:
   swing=d*cos(t-.16) if walk else .08*sin(t-.5)
   pose('UpperArm'+k,Q(X,21*swing)@Q(Y,d*(23-1.4*breath)))
   pose('Forearm'+k,Q(Z,-d*(13+4*swing))@Q(X,-9+5*swing))
   pose('Hand'+k,Q(Y,-d*3)@Q(X,4*swing))
   step=lift=0
   if walk:
    phase=(j+(12 if d<0 else 0))%24
    if phase<=14:
     step=(phase-7)*.011
    else:
     v=(phase-14)/10
     step=.077*(1-2*smooth(v))+.11*v*(1-v)*(1-2*v)
     lift=.046*sin(pi*v)**2
   leg(d,k,shift,step,lift)
  show(0)
  face.data.shape_keys.key_blocks['Blink'].value=max(0,1-abs(j-17)/2) if not walk else 0
  for ob in (face,flush):
   for key in ob.data.shape_keys.key_blocks[1:]:
    key.keyframe_insert(data_path='value',frame=frame)
 # Fast chase. Each boot plants for five intervals, then kicks back
 # before the knee leads it past the supporting leg. Distances in mm.
 stride=[-75,-45,-15,15,45,75,105,132,149,142,108,53,-9,-68,-106,-102]
 clearance=[0,0,0,0,0,0,56,88,99,95,88,85,82,74,61,39]
 pitch=[0,0,0,0,0,0,12,25,34,35,29,17,3,-9,-12,-6]
 for frame in range(243,260):
  j=(frame-243)%16
  t=2*pi*j/16
  sway=sin(t+.46)
  pump=cos(t+.38)
  bounce=[-19,-36,-48,-46,-35,-23,4,9][j%8]
  shift=Vector((.023*sway,0,bounce*.001))
  translate('Hips',shift)
  pose('Spine',Q(Y,5*sway)@Q(X,15+2.5*sin(2*t)))
  pose('Chest',Q(Z,10*pump)@Q(X,3+3*sin(2*t-.6)))
  pose('Neck',Q(Z,-8*pump))
  pose('Head',Q(Y,-3*sin(t+.04))@Q(X,-9-4*sin(2*t-.85)))
  for d,k in [(1,'.L'),(-1,'.R')]:
   phase=(j+(8 if d<0 else 0))%16
   leg(d,k,shift,.001*stride[phase],.001*clearance[phase],pitch[phase])
   swing=d*pump
   pose('UpperArm'+k,Q(X,55*swing-7)@Q(Y,d*(16-7*swing)))
   pose('Forearm'+k,Q(Z,-d*(24-10*swing))@Q(X,-31+21*swing))
   pose('Hand'+k,Q(Y,-d*(10+9*cos(2*t)))@Q(X,14*sin(t)*d))
  show(3)
  for ob in (face,flush):
   for key in ob.data.shape_keys.key_blocks[1:]:
    key.keyframe_insert(data_path='value',frame=frame)
 for k in ('.L','.R'):pose('Shoulder'+k,Quaternion())
 run_end={b.name:b.rotation_quaternion.copy() for b in bones}
 run_shift=shift.copy()
 # Detect is a one-shot. The feet return to their starting marks so
 # gameplay can blend to either a chase or a stationary reaction.
 for frame in range(260,309):
  j=frame-260
  def curve(*keys):
   for (start,x),(end,y) in zip(keys,keys[1:]):
    if j<=end:return x+(y-x)*smooth((j-start)/(end-start))
   return keys[-1][1]
  def key(*vals):return curve(*zip((0,5,10,14,16,20,24,27,32,38,48),vals))
  flight=max(0,1-((j-20)/4)**2)
  jump=.136*flight
  shift=Vector((key(0,3,-6,-8,0,5,0,-6,4,0,0),
                key(0,0,-8,14,3,42,8,23,0,3,0),
                key(-5,-4,-12,-54,-3,-23,-5,-62,-6,-16,-8)))*.001
  shift.z+=jump
  translate('Hips',shift)
  lean=key(0,1,9,15,-3,-16,-9,13,2,7,4)
  pose('Spine',Q(X,.72*lean)@Q(Y,key(0,1,-3,-4,0,3,1,-3,1,0,0)))
  pose('Chest',Q(X,.28*lean))
  pose('Neck',Q(Z,key(0,-12,2,1,0,0,-2,0,1,0,0)))
  pose('Head',Q(X,key(1,2,16,13,10,22,19,9,6,13,9))@Q(Y,key(0,2,-5,-6,0,2,1,-2,1,0,0)))
  for d,k in [(1,'.L'),(-1,'.R')]:
   leg(d,k,shift,d*.042*flight,jump+.038*flight,flight*(4+d*10))
   spread=key(23,22,17,24,-7,-64,-48,-11,0,13,17)
   elbow=key(-13,-13,-19,-12,-23,-24,-27,-26,-20,-19,-17)
   pose('UpperArm'+k,Q(X,key(0,1,-3,16,-2,-17,-9,7,0,1,0))@Q(Y,d*spread+flight*7))
   pose('Forearm'+k,Q(Z,d*elbow)@Q(X,key(-9,-9,-12,-6,-22,-19,-21,-26,-16,-14,-12)))
   pose('Hand'+k,Q(Y,d*key(-3,-4,-9,6,13,-16,-22,12,-12,-5,-4)))
  show(0)
  keys=face.data.shape_keys.key_blocks
  keys['Suspicious'].value=curve((0,0),(5,0),(9,.9),(11,.9),(13,0))
  keys['Blink'].value=curve((0,0),(11,0),(13,1),(14,.5),(15,0))
  keys['Surprised'].value=curve((0,0),(13,0),(15,1),(31,1),(38,.87),(48,1))
  for ob in (face,flush):
   for sk in ob.data.shape_keys.key_blocks[1:]:
    sk.keyframe_insert(data_path='value',frame=frame)
 # Hold the last Detect pose, then wind up and shake in two bursts.
 for frame in range(309,357):
  j=frame-309
  def ramp(a,b):return smooth((j-a)/(b-a))
  hold=ramp(6,16)-.28*ramp(38,47)
  squeeze=ramp(3,12)
  burst=ramp(12,16)-ramp(22,26)+ramp(26,29)-ramp(38,44)
  tremor=burst*sin(j*2*pi/3.7)
  counter=burst*sin(j*2*pi/3.7-1.2)
  wind=ramp(0,6)-ramp(6,14)
  shift=Vector((.005*tremor,.004*wind,-.008-.022*hold+.003*counter))
  translate('Hips',shift)
  pose('Spine',Q(Y,1.3*tremor)@Q(X,2.88+7*wind-4*hold+counter))
  pose('Chest',Q(Z,3*tremor)@Q(X,1.12-5*hold+2*counter))
  pose('Neck',Q(Z,-2*tremor))
  pose('Head',Q(X,9+7*hold+2*counter)@Q(Y,-2*tremor))
  for d,k in [(1,'.L'),(-1,'.R')]:
   leg(d,k,shift,0,0)
   shrug=hold+.06*counter
   pose('Shoulder'+k,Q(Y,-d*9*shrug))
   upper=Q(Y,d*(17+4*wind-12*hold+2*tremor))
   pose('UpperArm'+k,upper)
   base=Q(Z,-d*17)@Q(X,-12)
   # Both the target and the rest direction must be in armature space.
   forearm=bones['Forearm'+k].bone
   axis=(forearm.tail_local-forearm.head_local).normalized()
   target=Vector((-d*40,-112,86+16*counter+12*d*tremor+6*d)).normalized()
   parent=Q(Y,-d*9*shrug)@upper
   bent=axis.rotation_difference(parent.inverted()@target)
   # Roll around the rest axis so the palms face inward as the fists rise.
   pose('Forearm'+k,base.slerp(bent,hold)@Q(axis,-d*85*hold))
   pose('Hand'+k,Q(Y,-d*(4+6*hold))@Q(X,5*tremor))
  show(0)
  keys=face.data.shape_keys.key_blocks
  keys['Surprised'].value=1-ramp(0,6)
  keys['Angry'].value=ramp(4,10)
  flush.data.shape_keys.key_blocks['Angry'].value=ramp(5,16)
  for ob in (face,flush):
   for sk in ob.data.shape_keys.key_blocks[1:]:
    sk.keyframe_insert(data_path='value',frame=frame)
  for sk,val in zip(o.data.shape_keys.key_blocks[1:],(1-abs(2*squeeze-1),max(0,2*squeeze-1))):
   sk.value=val
   sk.keyframe_insert(data_path='value',frame=frame)
 # Shout begins at the end of Angry. Keep the feet and fists planted
 # in their respective contact and grip poses while the torso recoils.
 def held(n):
  b=bones[n]
  r=b.bone.matrix_local.to_quaternion()
  return r@b.rotation_quaternion@r.inverted()
 arms={n+k:held(n+k) for k in ['.L','.R'] for n in ['UpperArm','Forearm','Hand']}
 for frame in range(357,405):
  j=frame-357
  def beat(*values):return curve(*zip((0,7,10,15,20,25,30,35,40,47),values))
  force=ramp(10,15)-ramp(29,36)
  vibrato=force*sin(2*pi*(j-14)/4.7)
  lean=beat(-2.48,-14,-10,40,32,38,34,21,4,11)
  shift=Vector((.003*vibrato,beat(0,-6,-4,42,34,39,36,23,4,10),beat(-23.84,-6,-12,-52,-38,-47,-40,-31,-12,-19)))*.001
  translate('Hips',shift)
  pose('Spine',Q(X,.65*(lean+2.48)))
  pose('Chest',Q(X,.35*(lean+2.48)-2.48+1.2*vibrato))
  pose('Neck',Q(Z,force*2*sin(j*.32)))
  pose('Head',Q(X,beat(14.04,6,4,1,5,2,4,8,12,10)+1.7*vibrato))
  for d,k in [(1,'.L'),(-1,'.R')]:
   leg(d,k,shift,0,0)
   shrug=beat(.72,1.32,1.1,.28,.44,.32,.38,.56,.45,.48)
   pose('Shoulder'+k,Q(Y,-d*9*shrug))
   sweep=curve((0,0),(8,0),(16,1),(30,.94),(41,.56),(47,.62))
   pull=beat(0,-12,-10,9,2,7,3,1,-3,0)
   upper=Q(X,pull)@arms['UpperArm'+k].slerp(Q(Y,d*(9+2*vibrato)),sweep)
   pose('UpperArm'+k,upper)
   pose('Forearm'+k,arms['Forearm'+k].slerp(Q(Z,-d*9)@Q(X,-9),sweep))
   pose('Hand'+k,arms['Hand'+k].slerp(Q(Y,-d*4),sweep))
  opening=beat(0,.18,.08,1,.82,1,.94,.49,0,0)
  show(3)
  for ob in (face,flush):
   keys=ob.data.shape_keys.key_blocks
   keys['Angry'].value=1-opening
   keys['Shout'].value=opening
   for sk in keys[1:]:sk.keyframe_insert(data_path='value',frame=frame)
  for sk in o.data.shape_keys.key_blocks[1:]:sk.keyframe_insert(data_path='value',frame=frame)
 # Brake out of Run, catch two breaths and watch the marmot get away.
 for frame in range(405,489):
  j=frame-405
  def settle(name,target,weight):
   r=bones[name].bone.matrix_local.to_quaternion()
   pose(name,(r@run_end[name]@r.inverted()).slerp(target,weight))
  brake=ramp(0,9)
  fold=ramp(8,17)-ramp(41,57)
  pant=curve((0,0),(15,0),(21,1),(28,0),(34,.92),(42,0))
  slump=ramp(57,65)
  after=ramp(65,76)
  sag=slump-.46*after
  lean=-9+39*fold-10*pant+14*ramp(42,56)+10*sag
  shift=run_shift.lerp(Vector((0,.014+.019*fold,-.024-.026*fold+.014*pant-.01*sag)),brake)
  translate('Hips',shift)
  settle('Spine',Q(X,.66*lean)@Q(Y,2*sag),brake)
  settle('Chest',Q(X,.34*lean-2*pant),brake)
  settle('Neck',Q(Z,curve((0,0),(40,0),(56,-9),(70,-4),(83,-6))),brake)
  settle('Head',Q(X,curve((0,5),(8,14),(18,4),(42,6),(56,-6),(65,20),(76,1),(83,4))-6*pant)@Q(Y,-6*sag),brake)
  for d,k in [(1,'.L'),(-1,'.R')]:
   if d==1:
    step=-.075*max(0,1-j/5)**2
    lift=angle=0
   else:
    step=curve((0,.149),(6,-.028),(9,0))
    lift=curve((0,.099),(4,.078),(9,0))
    angle=curve((0,34),(6,-5),(9,0))
   leg(d,k,shift,step,lift,angle)
   pose('Shoulder'+k,Q(Y,d*(5*fold-8*pant+9*sag)))
   swing=curve((0,0),(8,-35),(16,-20),(42,-24),(55,-3),(65,-22),(71,1),(83,-8))
   settle('UpperArm'+k,Q(X,swing)@Q(Y,d*(8+7*fold+10*ramp(42,56)-4*sag)),brake)
   settle('Forearm'+k,Q(Z,-d*(12+8*fold))@Q(X,-9+4*pant),ramp(0,11))
   settle('Hand'+k,Q(X,10*fold+14*sag)@Q(Y,d*(6*fold+9*sag)),ramp(0,13))
  show(0)
  keys=face.data.shape_keys.key_blocks
  angry=1-ramp(6,18)
  blink=curve((0,0),(10,0),(14,.65),(19,0),(54,0),(57,1),(60,0))
  sad=ramp(58,73)
  keys['Blink'].value=blink
  keys['Angry'].value=angry*(1-blink)
  keys['Surprised'].value=(1-angry)*(1-blink)*(.35+.58*pant)*(1-ramp(40,51))
  keys['Resigned'].value=sad*(1-blink)
  flush.data.shape_keys.key_blocks['Angry'].value=1-ramp(8,42)
  for ob in (face,flush,o):
   for sk in ob.data.shape_keys.key_blocks[1:]:
    if ob==o:sk.value=0
    sk.keyframe_insert(data_path='value',frame=frame)
 for ob in (rig,face.data.shape_keys,flush.data.shape_keys,o.data.shape_keys):
  act=ob.animation_data.action
  act.name=src.stem+'_'+ob.name
  for fc in act.fcurves if hasattr(act,'fcurves') else act.layers[0].strips[0].channelbags[0].fcurves:
   for k in fc.keyframe_points:k.interpolation='LINEAR'
 s.frame_set(1)
 s.name=src.stem+' All'
 for label,first,last in [('Idle',145,216),('Walk',218,241),('Run',243,258),('Detect',260,308),('Angry',309,356),('Shout',357,404),('GiveUp',405,488)]:
  loop=s.copy()
  loop.use_fake_user=True
  loop.name=label
  loop.frame_end=last
  loop.frame_start=first
  loop.frame_set(first)
 s.frame_set(145)
 bpy.ops.wm.save_as_mainfile(filepath=str(output.with_suffix('.blend')))
 s.frame_set(1)
 bpy.ops.export_scene.fbx(filepath=str(output.with_suffix('.fbx')),use_selection=True,add_leaf_bones=False,bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,bake_anim_simplify_factor=0,path_mode='COPY',embed_textures=True,use_mesh_modifiers=False)
 bpy.ops.export_scene.gltf(filepath=str(output.with_suffix('.glb')),use_active_scene=True,use_selection=True,export_animation_mode='SCENE',export_morph=True,export_skins=True,export_frame_range=True,export_morph_normal=False,export_optimize_animation_size=False)
 import struct,json,copy
 path=output.with_suffix('.glb')
 with open(path,'rb') as f:
  f.seek(12);n,t=struct.unpack('<II',f.read(8));d=json.loads(f.read(n))
  length,tag=struct.unpack('<II',f.read(8));data=bytearray(f.read(length))
 seq=dict(name='00_All',channels=[],samplers=[])
 for anim in d['animations']:
  for ch in anim['channels']:ch['sampler']+=len(seq['samplers'])
  seq['channels']+=anim['channels'];seq['samplers']+=anim['samplers']
 d['animations']=[seq]
 def add(arr,kind,time=False):
  arr=np.array(arr,dtype='<f4')
  chunk=arr.tobytes()
  v=dict(buffer=0,byteOffset=len(data),byteLength=len(chunk))
  a=dict(bufferView=len(d['bufferViews']),componentType=5126,count=len(arr),type=kind)
  if time:a.update(min=[float(arr[0])],max=[float(arr[-1])])
  data.extend(chunk);d['bufferViews'].append(v);d['accessors'].append(a)
  return len(d['accessors'])-1
 for i,name in enumerate(names):
  clip=copy.deepcopy(seq);clip['name']=str(i+1).zfill(2)+'_'+name
  ts=add([0,.25,.5,.75,1],'SCALAR',True)
  for sampler in clip['samplers']:
   a=d['accessors'][sampler['output']]
   count=d['accessors'][sampler['input']]['count']
   v=d['bufferViews'][a['bufferView']]
   offset=v.get('byteOffset',0)+a.get('byteOffset',0)
   dim={'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']]
   values=np.frombuffer(bytes(data[offset:offset+4*dim*a['count']]),dtype='<f4').reshape(count,-1)
   base=i*24
   sub=values[[0,base+6,base+12,base+17,base+17] if count==s.frame_end else [0,0,0,1,1]]
   sampler['output']=add(sub.reshape(-1,dim),a['type']);sampler['input']=ts
  d['animations'].append(clip)
 for label,first,last in [('Idle',145,217),('Walk',218,242),('Run',243,259),('Detect',260,308),('Angry',309,356),('Shout',357,404),('GiveUp',405,488)]:
  clip=copy.deepcopy(seq);clip['name']=label
  ts=add(np.arange(last-first+1)/24,'SCALAR',True)
  for sampler in clip['samplers']:
   a=d['accessors'][sampler['output']]
   count=d['accessors'][sampler['input']]['count']
   v=d['bufferViews'][a['bufferView']]
   offset=v.get('byteOffset',0)+a.get('byteOffset',0)
   dim={'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']]
   values=np.frombuffer(bytes(data[offset:offset+4*dim*a['count']]),dtype='<f4').reshape(count,-1)
   assert count in (2,s.frame_end)
   sub=values[first-1:last] if count==s.frame_end else np.repeat(values[:1],last-first+1,axis=0)
   sampler['output']=add(sub.reshape(-1,dim),a['type'])
   sampler['input']=ts
  d['animations'].append(clip)
 d['buffers'][0]['byteLength']=len(data)
 js=json.dumps(d,separators=(',',':')).encode()
 js+=b' '*(-len(js)%4)
 with open(path,'wb') as f:
  f.write(struct.pack('<4sIIII',b'glTF',2,28+len(js)+len(data),len(js),t));f.write(js)
  f.write(struct.pack('<II',len(data),tag));f.write(data)

 print('DONE',num,flush=True)
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
for num in (map(int,args) if args else range(1,11)):animate(num)


