# Run on Marmot08.blend in Blender 5.3
import bpy as b, sys, math
from mathutils import Vector
from pathlib import Path
from math import exp,sin,cos
out=Path(__file__).resolve().parent
s=b.context.scene
r=s.objects['MarmotRig'];m=r.children[0]
r.animation_data.action=b.data.actions['Idle']
keys=m.data.shape_keys
for d in keys.animation_data.drivers:
 d.mute=True
for k in list(keys.key_blocks)[1:]:k.value=0
for mod in list(m.modifiers)[1:]:mod.show_render=mod.show_viewport=False
s.frame_set(1)
fat=m.shape_key_add(name='Obese',from_mix=False)
bounce=m.shape_key_add(name='Soft rebound',from_mix=False)
fat.slider_max=1.2
bounce.slider_min=-1
def smooth(a,c,v):
 t=max(0,min(1,(v-a)/(c-a)))
 return t*t*(3-2*t)
for i,v in enumerate(keys.key_blocks[0].data):
 x,y,z=v.co
 trunk=smooth(-.355,-.16,x)*(1-smooth(.075,.34,x))
 upper=smooth(.04,.36,z)
 head=smooth(.134,.319,x)
 cheek=exp(-((x-.315)/.103)**2-((z-.205)/.085)**2)
 side=smooth(.015,.17,z)
 gut=exp(-((x-.044)/.181)**4)
 paws=smooth(.005,.09,z)
 fullness=trunk*(.73+.27*gut)
 dx=(x-.024)*.27*trunk*side+.038*head*side
 dy=y*(fullness*(.29+.46*side+.105*gut)+.32*cheek+.08*head*side)
 dz=trunk*(.162*upper-.032*(1-upper)*paws-.013*gut*(1-upper)*smooth(.0,.035,z))+.064*head*side-.024*cheek
 fat.data[i].co=(x+dx,y+dy,z+dz)
 bounce.data[i].co=(x+.012*side*head,y*(1+.112*fullness*side),z-.056*trunk*upper-.025*head*side)
for k,points in [(fat,[(1,0),(26,0),(32,.19),(40,1.095),(46,.966),(52,1.02),(59,1),(120,1)]),(bounce,[(1,0),(23,0),(29,.55),(38,-.79),(45,1),(52,-.44),(59,.22),(66,-.09),(73,0),(120,0)])]:
 for f,val in points:k.value=val;k.keyframe_insert(data_path='value',frame=f)
for f,n in [(1,'Normal'),(26,'Gain'),(40,'Peak'),(45,'Settle'),(73,'Obese')]:s.timeline_markers.new(n,frame=f)
s.frame_start=1;s.frame_end=120;s.render.fps=30
s.world=b.data.worlds.new('Daylight');s.world.color=(.46,.48,.55)
b.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.001))
plane=b.context.object;mat=b.data.materials.new('Sage');mat.diffuse_color=(.295,.346,.264,1);mat.use_nodes=True;mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=mat.diffuse_color;plane.data.materials.append(mat)
target=Vector((0,0,.253))
def aim(o,loc):
 o.location=loc;o.rotation_euler=(target-o.location).to_track_quat('-Z','Y').to_euler()
for loc,power,size,color in [((1,-2,2.5),87,2,(1,.85,.67)),((2,1,1.5),38,2,(.78,.86,1)),((-1,1,2),94,1.2,(1,.77,.53))]:
 b.ops.object.light_add(type='AREA');l=b.context.object;aim(l,loc);l.data.energy=power;l.data.size=size;l.data.color=color
b.ops.object.camera_add();cam=s.camera=b.context.object;cam.data.type='ORTHO';cam.data.ortho_scale=1.35
for f,a,el in [(1,.57,.30),(53,.57,.30),(106,1.19,.23),(120,1.19,.23)]:
 aim(cam,target+Vector((3*sin(a),-3*cos(a),3*el)))
 for k in ['location','rotation_euler']:cam.keyframe_insert(data_path=k,frame=f)
s.render.engine='CYCLES';s.cycles.samples=4;s.cycles.max_bounces=2;s.cycles.use_denoising=True
prefs=b.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='CUDA';prefs.refresh_devices()
for d in prefs.devices:d.use=d.type=='CUDA'
if any(d.use for d in prefs.devices):s.cycles.device='GPU'
s.render.use_persistent_data=True
s.render.resolution_x=800;s.render.resolution_y=600;s.render.resolution_percentage=100
s.view_settings.exposure=0;s.view_settings.view_transform='AgX'
for mat in m.data.materials:mat.node_tree.nodes.active=mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].links[0].from_node
for a in b.context.screen.areas:
 if a.type=='VIEW_3D':
  v=a.spaces.active;v.overlay.show_overlays=False;v.region_3d.view_perspective='CAMERA';v.shading.type='SOLID';v.shading.color_type='TEXTURE'
b.ops.object.select_all(action='DESELECT');m.select_set(True);b.context.view_layer.objects.active=m;m.active_shape_key_index=keys.key_blocks.find('Obese')
if 'test' in sys.argv:
 import tempfile
 for f in [1,40,60,120]:
  s.frame_set(f);print(f,fat.value,tuple(m.dimensions));s.render.resolution_percentage=60;s.render.filepath=str(Path(tempfile.gettempdir())/f'gain{f}.png');b.ops.render.render(write_still=True)
else:
 for f in [1,40,45,60,120]:
  s.frame_set(f)
  obj=m.evaluated_get(b.context.evaluated_depsgraph_get())
  print(f,min(p.co.z for p in obj.data.vertices),flush=True)
 s.frame_set(1)
 s.render.image_settings.media_type='VIDEO';s.render.image_settings.file_format='FFMPEG'
 s.render.ffmpeg.format='MPEG4';s.render.ffmpeg.codec='H264';s.render.ffmpeg.constant_rate_factor='HIGH'
 s.render.filepath='//Marmot08-Gain.mp4'
 b.ops.wm.save_as_mainfile(filepath=str(out/'Marmot08-Gain.blend'),compress=True)
 b.ops.render.render(animation=True)

