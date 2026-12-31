import bpy,numpy as np
from pathlib import Path
from mathutils import Vector as V
folder=Path(__file__).resolve().parent
def follow(driver,expression,source,path):
 d=driver.driver
 var=d.variables.new();var.name='w';var.type='SINGLE_PROP'
 var.targets[0].id_type='KEY';var.targets[0].id=source;var.targets[0].data_path='key_blocks["'+path+'"].value'
 d.expression=expression
def switch(file):
 bpy.ops.wm.open_mainfile(filepath=str(folder/(file+'.blend')))
 bpy.context.preferences.filepaths.save_version=0
 s=bpy.context.scene
 layer=bpy.context.view_layer
 c=next(x for x in layer.layer_collection.children if x.name.startswith('02'))
 c.exclude=False;c.collection.hide_render=False
 c.collection.name='02 • Original full body'
 layer.update()
 src=bpy.data.objects['Gluttony.Transform'];dst=bpy.data.objects['Gluttony.Full']
 rig=src.parent;full=dst.parent
 sk=src.data.shape_keys
 for o in (full,dst):
  o.hide_set(False);o.hide_render=False;o.hide_viewport=False
 for o,expr in [(src,'w >= 0.86'),(dst,'w < 0.86')]:
  group=o.vertex_groups.new(name='Surface')
  group.add(list(range(len(o.data.vertices))),1,'REPLACE')
  mod=o.modifiers.new('Original silhouette','MASK');mod.vertex_group=group.name
  follow(mod.driver_add('invert_vertex_group'),expr,sk,'Obese')
 # Match the viewport and rendered skin on the in-between geometry.
 m=bpy.data.materials['Belly'];m.diffuse_color=(.87,.282,.108,1)
 tex=m.node_tree.nodes.new('ShaderNodeTexImage');im=bpy.data.images.new('Warm skin',width=8,height=8)
 im.generated_color=(.94,.57,.36,1);im.pack();tex.image=im;m.node_tree.nodes.active=tex
 p=np.array([v.co[:] for v in dst.data.vertices]);x,y,z=p.T
 dst.shape_key_add(name='Basis')
 def shape(name,offset,source,expr):
  k=dst.shape_key_add(name=name,from_mix=False);k.slider_min=-1
  k.data.foreach_set('co',(p+offset).astype('f').ravel())
  follow(k.driver_add('value'),expr,sk,source)
 shape('Settle',np.column_stack((x,y,np.zeros(len(x)))),'Obese','max(-0.14,w-1)')
 if file=='Feast':
  belly=np.exp(-((z-.41)/.107)**4)*np.clip((-y-.045)/.11,0,1)
  shape('Soft belly',np.column_stack((x*.065,(y+.02)*.08,(z-.41)*-.19))*belly[:,None],'Belly bounce','w')
  for f in range(143,217):
   s.frame_set(f)
   full.location=rig.location;full.keyframe_insert('location',frame=f)
   for b in full.pose.bones:
    old=rig.pose.bones[b.name]
    q=old.bone.matrix_local.to_quaternion();r=b.bone.matrix_local.to_quaternion()
    b.rotation_mode='QUATERNION';b.rotation_quaternion=r.inverted()@q@old.matrix_basis.to_quaternion()@q.inverted()@r
    b.keyframe_insert('rotation_quaternion',frame=f)
   for o in bpy.data.objects:
    if not o.parent or o.parent.name!='Expression':continue
    if o.name.startswith('Contented'):
     h=(int(o.name.split('.')[-1]) if '.' in o.name else 0)-7
     o.location=(.004*h,-.155+.012*(h/7)**2,.018+.009*(h/7)**2)
    elif o.name.startswith(('Sleepy','Smile')):
     o.location+=V((.003*np.sign(o.location.x),-.007,-.004))
    else:continue
    o.keyframe_insert('location',frame=f)
  s.render.filepath='//Feast-v2.mp4'
 for area in bpy.context.screen.areas:
  if area.type=='VIEW_3D':
   a=area.spaces.active;a.shading.color_type='TEXTURE';a.shading.studio_light='paint.sl';a.shading.show_cavity=False
 s.frame_set(1)
 for f in ([1,145,149,172,216] if file=='Feast' else [1,14,15,24]):
  s.frame_set(f);dg=bpy.context.evaluated_depsgraph_get()
  print(file,f,[(o.name,len(o.evaluated_get(dg).data.vertices)) for o in [src,dst]])
 s.frame_set(1)
 bpy.ops.wm.save_as_mainfile(filepath=str(folder/(file+'-v2.blend')))
for file in ['GluttonyTrainer','Feast']:switch(file)

