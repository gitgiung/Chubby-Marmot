"""Run in Blender 5.3 on WheelRide.blend with -- test or -- video."""
from pathlib import Path
import bpy as b, numpy as np, sys, tempfile
from mathutils import Vector
out=Path(__file__).resolve().parent
s=b.context.scene
body=s.objects['Himalayan08-Quadruped']
rig=s.objects['MarmotRig']
wheel=s.objects['Wheel • Spin Y']
src=out.parent/'Himalayan08-Rig-v4'/'Marmot08-Gain.blend'
with b.data.libraries.load(str(src)) as (a,d):
 d.meshes=[body.data.name]
source=d.meshes[0]
def points(key):
 data=np.empty(len(key.data)*3,dtype=np.float32)
 key.data.foreach_get('co',data)
 return data
assert np.allclose(points(source.shape_keys.key_blocks[0]),points(body.data.shape_keys.key_blocks[0]))
fat=body.shape_key_add(name='Obese',from_mix=False)
fat.data.foreach_set('co',points(source.shape_keys.key_blocks['Obese']))
b.data.meshes.remove(source)
# Tie loss to actual track travel, with a small time component during the slow walk.
def angle(f):
 s.frame_set(f)
 return wheel.rotation_euler.y
start,end=angle(1),angle(256)
for f in range(1,257):
 progress=.72*(angle(f)-start)/(end-start)+.28*(f-1)/255
 fat.value=max(0,1-progress)
 fat.keyframe_insert(data_path='value',frame=f)
for f,name in [(1,'Full weight'),(256,'Normal weight')]:s.timeline_markers.new(name,frame=f)
cam=s.camera
cam.animation_data_clear();cam.data.animation_data_clear()
for f,zoom,z,y,x in [(1,3.17,1.18,0,3.45),(57,1.98,.815,0,3.2),(103,1.76,.745,0,2.75),(220,1.76,.745,0,2.75),(266,2.4,.91,0,2.28),(304,3.26,1.065,-.17,1.5),(341,3.49,1,-.41,1.12),(360,3.49,1,-.41,1.12)]:
 target=Vector((0,y,z));cam.location=target+Vector((x,-7,1.86));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
 cam.data.ortho_scale=zoom
 for key in ['location','rotation_euler']:cam.keyframe_insert(data_path=key,frame=f)
 cam.data.keyframe_insert(data_path='ortho_scale',frame=f)
prefs=b.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='CUDA';prefs.refresh_devices()
for d in prefs.devices:d.use=d.type=='CUDA'
s.cycles.device='GPU' if any(d.use for d in prefs.devices) else 'CPU'
s.cycles.denoiser='OPENIMAGEDENOISE'
s.render.use_persistent_data=True
s.render.resolution_x=768;s.render.resolution_y=720
s.render.filepath='//WheelSlim.mp4'
body.active_shape_key_index=body.data.shape_keys.key_blocks.find('Obese')
if 'test' in sys.argv:
 s.render.image_settings.media_type='IMAGE';s.render.image_settings.file_format='PNG'
 s.render.resolution_percentage=55
 for f in [1,70,140,222,315,360]:
  s.frame_set(f);print(f,fat.value,tuple(body.dimensions),flush=True)
  s.render.filepath=str(Path(tempfile.gettempdir())/f'slim{f}.png')
  b.ops.render.render(write_still=True)
else:
 s.frame_set(1)
 b.ops.wm.save_as_mainfile(filepath=str(out/'WheelSlim.blend'),compress=True)
 b.ops.render.render(animation=True)

