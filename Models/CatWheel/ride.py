from pathlib import Path
import bpy as b, math, sys
from mathutils import Vector, Quaternion
from math import sin,cos,pi,sqrt
out=Path(__file__).resolve().parent
src=out.parent/'Himalayan08-Rig-v4'
s=b.context.scene
r=s.objects['MarmotRig']; body=r.children[0]
body.data.shape_keys.animation_data_clear()
for k in list(body.data.shape_keys.key_blocks)[1:]:k.value=0
for mod in list(body.modifiers)[1:]:body.modifiers.remove(mod)
for name in ['run','jump']:
 code=(src/(name+'.py')).read_text(encoding='utf-8-sig').split('bpy.ops.object.select_all')[0]
 exec(code,{'__file__':str(src/(name+'.py'))})
with b.data.libraries.load(str(out/'CatWheel.blend')) as (data,dst):
 dst.scenes=data.scenes
stage=dst.scenes[0]
for o in stage.collection.objects:s.collection.objects.link(o)
for c in stage.collection.children:s.collection.children.link(c)
s.world=stage.world
cam=s.camera=stage.camera
b.data.scenes.remove(stage)
w=s.objects['Wheel • Spin Y']
print('wheel',w.location, 'actions',list(b.data.actions.keys()))
s.render.fps=30;s.frame_start=1;s.frame_end=360
s.render.engine='CYCLES'
prefs=b.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='CUDA';prefs.refresh_devices()
for d in prefs.devices:
 print(d.name,d.type);d.use=d.type=='CUDA'
if any(d.use for d in prefs.devices):s.cycles.device='GPU'
s.cycles.samples=3;s.cycles.max_bounces=2;s.cycles.use_denoising=True
s.render.use_persistent_data=True
s.render.resolution_percentage=100;s.render.resolution_x=832;s.render.resolution_y=780
s.view_settings.view_transform='AgX'
s.render.film_transparent=False
def smooth(t,a,c):
 x=max(0,min(1,(t-a)/(c-a)))
 return x*x*(3-2*x)
def pose(name,f):
 r.animation_data.action=b.data.actions[name]
 s.frame_set(int(f),subframe=f-int(f))
 return [(p.location.copy(),p.rotation_quaternion.copy(),p.scale.copy()) for p in r.pose.bones]
def mix(a,c,u):
 return [(x.lerp(y,u),q.slerp(g,u),z.lerp(h,u)) for (x,q,z),(y,g,h) in zip(a,c)]
idle=pose('Idle',1)
poses=[]
angle=walk=run=0
for i in range(360):
 t=i/30
 pace=smooth(t,.55,4.4)*(1-smooth(t,6.35,9.25))
 blend=smooth(pace,.08,.34)
 stop=1-smooth(t,8.94,9.55)
 wc=(.91+1.8*pace)*stop
 rc=(1.05+2.33*pace)*stop
 speed=(wc*.125*(1-blend)+rc*1.433*blend)
 walk+=wc/30;run+=rc/30
 angle+=speed/(30*.977)
 a=mix(pose('Walk',1+24*(walk%1)),pose('Run',1+16*(run%1)),blend)
 turn=smooth(t,9.32,10.25)
 if t>=9.32:a=mix(a,pose('Walk',1+24*((walk+turn*1.55)%1)),smooth(t,9.32,9.6))
 jump=max(0,min(1,(i-306)/16))
 if i>=304:
  jf=18*jump if i<322 else min(26,18+(i-322)*.8)
  a=mix(a,pose('Jump',1+jf),smooth(i,304,309))
 if i>=332:a=mix(a,pose('Idle',1+i-332),smooth(i,332,342))
 poses.append((a,angle,turn,jump,pace))
r.animation_data.action=b.data.actions.new('Wheel ride')
r.rotation_mode='XYZ'
scale=.94
r.scale=(scale,)*3
floor=w.location.z-.977
for i,(a,angle,turn,jump,pace) in enumerate(poses):
 f=i+1
 for p,(loc,q,sc) in zip(r.pose.bones,a):
  if p.name=='Tail.01':
   rest=p.bone.matrix_local.to_quaternion()
   q=rest.inverted()@Quaternion((0,1,0),.40*(1-turn))@rest@q
  if q.dot(p.rotation_quaternion)<0:q.negate()
  p.rotation_quaternion=q;p.location=loc;p.scale=sc
  for key in ['location','rotation_quaternion','scale']:p.keyframe_insert(data_path=key,frame=f,group=p.name)
 yaw=-1.18*turn
 r.rotation_euler=(0,-(.014+.092*pace)*(1-turn),yaw)
 r.location=(-.047+.073*pace+.50*jump,-.065*turn-1.18*jump,(floor+(.021+.010*pace)*(1-turn)+.009*turn)*(1-jump)+.94*jump*(1-jump))
 for key in ['location','rotation_euler']:r.keyframe_insert(data_path=key,frame=f)
 w.rotation_euler.y=angle;w.keyframe_insert(data_path='rotation_euler',index=1,frame=f)
for f,label in [(1,'Walk'),(19,'Accelerate'),(133,'Sprint'),(192,'Slow down'),(281,'Turn'),(307,'Hop off'),(323,'Land')]:s.timeline_markers.new(label,frame=f)
for f,zoom,z,y,x in [(1,3.18,1.19,0,-3.1),(52,3.04,1.18,0,-2.8),(145,1.99,.82,0,-1.6),(184,1.99,.82,0,-1.6),(278,2.88,1.09,0,-2.1),(303,3.24,1.06,-.19,-2.4),(338,3.47,.99,-.44,-2.55),(360,3.47,.99,-.44,-2.55)]:
 target=Vector((0,y,z));cam.location=target+Vector((x,-7,1.78));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
 cam.data.ortho_scale=zoom
 for key in ['location','rotation_euler']:cam.keyframe_insert(data_path=key,frame=f)
 cam.data.keyframe_insert(data_path='ortho_scale',frame=f)
for o in s.objects:
 if o.type in ['LIGHT','CAMERA','ARMATURE','EMPTY'] or o.name.startswith('Plane'):o.hide_set(True)
s.frame_set(1)
for m in body.data.materials:
 m.node_tree.nodes.active=m.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].links[0].from_node
for a in b.context.screen.areas:
 if a.type=='VIEW_3D':
  v=a.spaces.active;v.overlay.show_overlays=False;v.region_3d.view_perspective='CAMERA';v.shading.type='SOLID';v.shading.color_type='TEXTURE'
b.context.preferences.filepaths.save_version=0
if 'test' in sys.argv:
 for f in [1,151,305,316,360]:
  s.frame_set(f);s.render.resolution_percentage=50;s.render.filepath=str(out/f'test{f}.png');b.ops.render.render(write_still=True)
else:
 s.render.image_settings.media_type='VIDEO';s.render.image_settings.file_format='FFMPEG'
 s.render.ffmpeg.format='MPEG4';s.render.ffmpeg.codec='H264';s.render.ffmpeg.constant_rate_factor='HIGH'
 s.render.filepath='//WheelRide.mp4';s.render.use_file_extension=True
 b.ops.wm.save_as_mainfile(filepath=str(out/'WheelRide.blend'),compress=True)
 b.ops.render.render(animation=True)

