import bpy,sys,math
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
for i,path in enumerate(sorted(root.glob('*/*.blend'))):
 with bpy.data.libraries.load(str(path)) as (src,dst):
  dst.objects=src.objects
 for ob in dst.objects:
  s.collection.objects.link(ob)
  if ob.type=='ARMATURE':
   ob.location=((i%5-2)*1.16,0,(1-i//5)*1.29)
   ob.rotation_euler.z=math.radians(-24 if i%2 else 18)
  elif ob.type=='MESH':
   for m in ob.data.materials:
    if m.use_nodes:
     bs=m.node_tree.nodes.get('Principled BSDF')
     if bs and bs.inputs['Base Color'].is_linked:
      tex=bs.inputs['Base Color'].links[0].from_node
      m.node_tree.nodes.active=tex
      tex.select=True
      if tex.image.size[0]>1024:tex.image.scale(1024,1024)
 print('START',i,flush=True)
s.render.engine='BLENDER_WORKBENCH'
s.display.shading.light='STUDIO'
s.display.shading.color_type='TEXTURE'
s.display.shading.show_specular_highlight=False
s.view_settings.exposure=.55
s.display.render_aa='5'
s.world=bpy.data.worlds.new('World')
s.world.color=(.115,.14,.17)
s.render.resolution_x=1520;s.render.resolution_y=720;s.render.resolution_percentage=100
s.render.fps=24
bpy.ops.object.camera_add(location=(0,-8,1.22),rotation=(math.pi/2,0,0))
cam=s.camera=bpy.context.object
cam.data.type='ORTHO';cam.data.ortho_scale=5.86
s.frame_start=145;s.frame_end=488
s.frame_set(280)
if 'movie' in sys.argv:
 # Remap only the in-memory preview. Chain reactions and show several steps.
 import numpy as np
 edit=[]
 def take(start,end,repeat=1,blend=0):
  for j in range(blend):edit.append((edit[-1-j][0],start,(j+1)/(blend+1)))
  edit.extend([(f,f,0.) for f in range(start,end+1)]*repeat)
 take(145,216)
 take(218,241,3,6)
 take(260,404,1,6)
 take(243,258,5,6)
 take(405,488)
 a,b,t=np.array(edit).T
 frames=np.arange(1,len(edit)+1)
 for action in bpy.data.actions:
  for bag in action.layers[0].strips[0].channelbags:
   for fc in bag.fcurves:
    pts=fc.keyframe_points
    values=np.empty(2*len(pts),dtype='f')
    pts.foreach_get('co',values)
    x,y=values[::2],values[1::2]
    samples=np.interp(a,x,y)*(1-t)+np.interp(b,x,y)*t
    pts.clear()
    pts.add(len(edit))
    pts.foreach_set('co',np.column_stack((frames,samples)).astype('f').ravel())
    fc.update()
 s.frame_start=1;s.frame_end=len(edit)
 s.frame_set(1)
 if hasattr(s.render.image_settings,'media_type'):s.render.image_settings.media_type='VIDEO'
 s.render.image_settings.file_format='FFMPEG'
 s.render.ffmpeg.format='MPEG4';s.render.ffmpeg.codec='H264'
 s.render.ffmpeg.constant_rate_factor='HIGH'
 s.render.filepath=str(root/'Villagers.mp4')
 bpy.ops.render.render(animation=True)
else:
 for label,frame in [('Detect',280),('Run',247),('Shout',372),('GiveUp',488)]:
  s.frame_set(frame)
  s.render.filepath=str(root/(label+'.png'))
  bpy.ops.render.render(write_still=True)
print('DONE preview')

