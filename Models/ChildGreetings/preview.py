import bpy,sys,math
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
for i,path in enumerate(sorted(root.glob('*.blend'))):
 with bpy.data.libraries.load(str(path)) as (src,dst):
  dst.objects=src.objects
 for ob in dst.objects:
  s.collection.objects.link(ob)
  if ob.type=='ARMATURE':
   ob.location=((i-.5)*.96,0,0)
   ob.rotation_euler.z=math.radians(-10 if i else 10)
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
s.render.resolution_x=800;s.render.resolution_y=520;s.render.resolution_percentage=100
s.render.fps=24
bpy.ops.object.camera_add(location=(0,-8,.58),rotation=(math.pi/2,0,0))
cam=s.camera=bpy.context.object
cam.data.type='ORTHO';cam.data.ortho_scale=2.12
s.frame_start=1
s.frame_end=73
s.frame_set(21)
s.render.filepath=str(root/'Greetings.png')
bpy.ops.render.render(write_still=True)
if 'movie' in sys.argv:
 s.render.image_settings.media_type='VIDEO'
 s.render.image_settings.file_format='FFMPEG'
 s.render.ffmpeg.format='MPEG4'
 s.render.ffmpeg.codec='H264'
 s.render.ffmpeg.constant_rate_factor='HIGH'
 s.render.filepath=str(root/'Greetings.mp4')
 bpy.ops.render.render(animation=True)
