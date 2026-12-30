"""Extend the final nod into a gently breathing hold for the award."""
from pathlib import Path
import bpy as b, math
from mathutils import Quaternion,Vector
D=Path(__file__).resolve().parent
b.ops.wm.open_mainfile(filepath=str(D/'Mastery.blend'))
s=b.context.scene
s.frame_set(144)
s.frame_start=145;s.frame_end=228
s.camera.data.animation_data_clear()
cam=s.camera
cam.animation_data_clear()
target=Vector((.545,.124,.49))
start=cam.location.copy()
for rig,name,axis,amp in [('MarmotRig','Spine',(0,1,0),-1.8),('MarmotRig','Head',(0,1,0),-4.5),('VillagerRig','Chest',(1,0,0),.9),('VillagerRig','Head',(1,0,0),-1.5)]:
 p=s.objects[rig].pose.bones[name]
 base=p.rotation_quaternion.copy()
 rot=p.matrix.to_quaternion()
 for f in range(144,229):
  t=(f-144)/84
  angle=amp*(math.sin(t*math.pi)**2+.34*math.sin(t*math.pi*4))
  p.rotation_quaternion=base@rot.inverted()@Quaternion(axis,math.radians(angle))@rot
  p.keyframe_insert('rotation_quaternion',frame=f,group=name)
for f,amount in [(144,0),(201,0),(203,1),(205,0)]:
 key=s.objects['Expressions'].data.shape_keys.key_blocks['Blink']
 key.value=amount;key.keyframe_insert('value',frame=f)
for f,zoom in [(144,2.06),(163,2.36),(214,2.30),(228,2.24)]:
 cam.data.ortho_scale=zoom;cam.data.keyframe_insert('ortho_scale',frame=f)
s.render.image_settings.media_type='VIDEO'
s.render.image_settings.file_format='FFMPEG'
s.render.ffmpeg.format='MPEG4';s.render.ffmpeg.codec='H264'
s.render.ffmpeg.constant_rate_factor='PERC_LOSSLESS'
s.render.filepath=str(D/'Hold.mp4')
b.ops.render.render(animation=True)

