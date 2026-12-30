"""Export the full action in one portable GLB. Run in Blender on Shatter.blend."""
import bpy as b
from pathlib import Path
s=b.context.scene
s.frame_set(1)
for obj in list(s.objects):
 if obj.type not in ('MESH','ARMATURE'):
  b.data.objects.remove(obj,do_unlink=True)
  continue
 if obj.name.startswith(('Slate.','Training Boulder')):
  unbroken=obj.name=='Training Boulder'
  if obj.animation_data:
   act=obj.animation_data.action
   for bag in act.layers[0].strips[0].channelbags:
    for fc in list(bag.fcurves):
     if fc.data_path.startswith('hide_'):bag.fcurves.remove(fc)
  obj.hide_viewport=obj.hide_render=False
  for frame,visible in [(90,unbroken),(91,not unbroken)]:
   obj.scale=(1 if visible else .00001,)*3
   obj.keyframe_insert('scale',frame=frame)
s.frame_set(1)
out=Path(b.data.filepath).with_name('ShatterScene.glb')
b.ops.export_scene.gltf(filepath=str(out),export_animation_mode='SCENE',export_frame_range=True,export_force_sampling=True,export_morph_normal=False,export_apply=False)
# A single clip keeps the morph tracks synchronized with the armature.
def combine_glb(path):
 import json,struct
 raw=path.read_bytes()
 size=struct.unpack_from('<I',raw,12)[0]
 doc=json.loads(raw[20:20+size])
 clip=dict(name='ShatterScene',channels=[],samplers=[])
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
combine_glb(out)
print('Completed',out.stat().st_size)
