"""Export the two seated lesson poses and shared texture from Feast-v4."""
import bpy, numpy as np
from pathlib import Path
root=Path(__file__).resolve().parent
out=root.parents[1]/'Assets'/'Gluttony'
out.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(root/'Feast-v4.blend'))
s=bpy.context.scene
palette={}
pixels=np.zeros((1024,2048,4),dtype='f')
pixels[:,:,3]=1
allowed=set('Stitch|Contented grin|Herb|Embroidery|Pinstripe|Breadboard|Chair foot|Trestle|SM_Baguette|SM_Cookie|Chair rail|Gluttony|Stile|Finial|Plate|Jug|Closed lid|Lash|Seat|Cushion|Runner|Open mouth'.split('|'))
for index,(frame,name) in enumerate([(1,'Hungry'),(216,'Satisfied')]):
 s.frame_set(frame)
 dg=bpy.context.evaluated_depsgraph_get()
 parts=[]
 for ob in list(s.objects):
  if ob.type!='MESH' or ob.hide_render or ob.name.split('.')[0] not in allowed:continue
  ev=ob.evaluated_get(dg)
  if not ev.data.polygons or abs(ev.matrix_world.determinant())<1e-12:continue
  m=bpy.data.meshes.new_from_object(ev)
  m.transform(ev.matrix_world)
  o=bpy.data.objects.new('Bake',m);s.collection.objects.link(o)
  if ob.name.startswith('Gluttony'):
   tex=next(n.image for n in m.materials[0].node_tree.nodes if n.type=='TEX_IMAGE' and n.image)
   tex.scale(960,960)
   a=np.empty(960*960*4,dtype='f');tex.pixels.foreach_get(a)
   start=index*1024
   pixels[64:,start:start+960]=a.reshape(960,960,4)
  uv=m.uv_layers.active or m.uv_layers.new()
  uv.name='UVMap'
  for poly in m.polygons:
   mat=m.materials[poly.material_index]
   if mat.name.startswith('tripo_mat'):
    for i in poly.loop_indices:
     u,v=uv.data[i].uv
     uv.data[i].uv=((index*1024+960*u)/2048,(64+960*v)/1024)
   else:
    slot=palette.setdefault(mat.name,len(palette))
    assert slot<32
    color=mat.node_tree.nodes['Principled BSDF'].inputs[0].default_value[:]
    rgb=np.array(color[:3])
    srgb=np.where(rgb<.0031308,12.92*rgb,1.055*rgb**(1/2.4)-.055)
    pixels[:64,slot*64:(slot+1)*64]=[*srgb,1]
    for i in poly.loop_indices:uv.data[i].uv=((slot*64+32)/2048,32/1024)
  m.materials.clear()
  if len(m.polygons)>400 and not ob.name.startswith('Closed lid'):
   dec=o.modifiers.new('LOD','DECIMATE')
   dec.ratio=(.27 if index==0 else .17) if ob.name.startswith('Gluttony') else .25
  parts.append(o)
 bpy.ops.object.select_all(action='DESELECT')
 for o in parts:o.select_set(True)
 bpy.context.view_layer.objects.active=parts[0]
 bpy.ops.object.convert(target='MESH')
 bpy.ops.object.join()
 o=bpy.context.object;o.name=name;o.data.name=name
 print(name,len(o.data.polygons))
 bpy.ops.export_scene.fbx(filepath=str(out/(name+'.fbx')),use_selection=True,object_types={'MESH'},bake_anim=False,axis_forward='-Z',axis_up='Y',bake_space_transform=True,use_triangles=True)
im=bpy.data.images.new('Feast',width=2048,height=1024)
im.pixels.foreach_set(pixels.ravel());im.filepath_raw=str(out/'Feast.png');im.file_format='PNG';im.save()
print(palette)

