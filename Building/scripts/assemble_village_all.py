import bpy, os
from mathutils import Vector
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/'  # MarmotSim/building/
OUT=B+'village_all_buildings.blend'
# (file, collection, label, offset x, y)  front faces -Y
ITEMS=[
 ('ranch/SM_Ranch.blend','COL_SM_Ranch','Ranch',          -20, 25),
 ('ranch_owner_house/SM_RanchOwnerHouse_PA.blend','COL_SM_RanchOwnerHouse_PA','Ranch Owner House', 0, 25),
 ('bakery/SM_Bakery.blend','COL_SM_Bakery','Bakery',       15, 25),
 ('fruit_shop/SM_FruitShop.blend','COL_SM_FruitShop','Fruit Shop',   -22, 0),
 ('vegetable_shop/SM_VegetableShop.blend','COL_SM_VegetableShop','Vegetable Shop', -10, 0),
 ('village_house/SM_VillageHouse_Flat_PA.blend','COL_SM_VillageHouse_Flat_PA','House Flat', 2, 0),
 ('village_house/SM_VillageHouse_Gable_PA.blend','COL_SM_VillageHouse_Gable_PA','House Gable', 15, 0),
]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.use_relative_paths=True
bpy.ops.wm.save_as_mainfile(filepath=OUT)  # so // paths resolve relative to OUT
sc=bpy.context.scene
labels=bpy.data.collections.new('COL_Labels'); sc.collection.children.link(labels)
for f,col,lab,ox,oy in ITEMS:
    d=B+f
    bpy.ops.wm.append(directory=d+'/Collection/', filename=col, link=False, autoselect=False)
    c=bpy.data.collections[col]
    for o in c.all_objects:
        if o.parent is None: o.location+=Vector((ox,oy,0))
    bpy.context.view_layer.update()
    ymin=min((o.matrix_world@Vector(p)).y for o in c.all_objects if o.type=='MESH' for p in o.bound_box)
    xs=[(o.matrix_world@Vector(p)).x for o in c.all_objects if o.type=='MESH' for p in o.bound_box]
    cu=bpy.data.curves.new('LBL_'+lab,'FONT'); cu.body=lab; cu.size=1.0; cu.align_x='CENTER'; cu.extrude=0.05
    t=bpy.data.objects.new('LBL_'+lab,cu); labels.objects.link(t)
    t.location=((min(xs)+max(xs))/2,ymin-1.6,0.01); t.visible_shadow=False
    m=bpy.data.materials.get('MAT_Label') or bpy.data.materials.new('MAT_Label'); m.diffuse_color=(0.1,0.1,0.1,1); t.data.materials.append(m)
# ground + light + camera
env=bpy.data.collections.new('COL_Env'); sc.collection.children.link(env)
bpy.ops.mesh.primitive_plane_add(size=1); g=bpy.context.object; g.name='Ground'; g.scale=(80,60,1); g.location=(-3,10,0)
for cc in g.users_collection: cc.objects.unlink(g)
env.objects.link(g)
gm=bpy.data.materials.new('MAT_Ground'); gm.use_nodes=True; gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(0.35,0.42,0.25,1); g.data.materials.append(gm)
sd=bpy.data.lights.new('Sun','SUN'); sd.energy=3.5; s=bpy.data.objects.new('Sun',sd); s.rotation_euler=(0.9,0.2,-0.6); env.objects.link(s)
w=bpy.data.worlds.new('World'); w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0.6,0.75,0.95,1); w.node_tree.nodes['Background'].inputs[1].default_value=0.9; sc.world=w
cd=bpy.data.cameras.new('CAM_Overview'); cd.lens=30; cam=bpy.data.objects.new('CAM_Overview',cd); env.objects.link(cam)
cam.location=(-3,-38,26); cam.rotation_euler=(1.05,0,0); sc.camera=cam
bpy.ops.file.make_paths_relative()
miss=[i.filepath for i in bpy.data.images if i.source=='FILE' and not os.path.exists(bpy.path.abspath(i.filepath))]
print('images',len(bpy.data.images),'missing',miss[:5], 'sample',[i.filepath for i in bpy.data.images][:3])
print('tris', sum(len(o.data.loop_triangles) if (o.data.calc_loop_triangles() or True) else 0 for o in bpy.data.objects if o.type=='MESH'))
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
