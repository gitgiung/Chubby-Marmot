# Refresh village_all_buildings.blend inside the open Blender window (no factory reset): swap the 7 building collections.
import bpy, os
from mathutils import Vector
def reassemble(B):
    ITEMS = [('ranch/SM_Ranch.blend', 'COL_SM_Ranch', -20, 25), ('ranch_owner_house/SM_RanchOwnerHouse_PA.blend', 'COL_SM_RanchOwnerHouse_PA', 0, 25),
             ('bakery/SM_Bakery.blend', 'COL_SM_Bakery', 15, 25), ('fruit_shop/SM_FruitShop.blend', 'COL_SM_FruitShop', -22, 0),
             ('vegetable_shop/SM_VegetableShop.blend', 'COL_SM_VegetableShop', -10, 0),
             ('village_house/SM_VillageHouse_Flat_PA.blend', 'COL_SM_VillageHouse_Flat_PA', 2, 0), ('village_house/SM_VillageHouse_Gable_PA.blend', 'COL_SM_VillageHouse_Gable_PA', 15, 0)]
    bpy.ops.wm.open_mainfile(filepath=B + 'village_all_buildings.blend')
    sc = bpy.context.scene
    for _, col, _, _ in ITEMS:
        c = bpy.data.collections.get(col)
        if c:
            for o in list(c.all_objects): bpy.data.objects.remove(o)
            bpy.data.collections.remove(c)
    bpy.data.orphans_purge(do_recursive=True)
    for f, col, ox, oy in ITEMS:
        bpy.ops.wm.append(directory=B + f + '/Collection/', filename=col, link=False, autoselect=False)
        c = bpy.data.collections[col]
        if c.name not in sc.collection.children: sc.collection.children.link(c)
        for o in c.all_objects:
            if o.parent is None: o.location += Vector((ox, oy, 0))
    bpy.ops.file.make_paths_relative()
    miss = [i.filepath for i in bpy.data.images if i.source == 'FILE' and not os.path.exists(bpy.path.abspath(i.filepath))]
    bpy.ops.wm.save_as_mainfile(filepath=B + 'village_all_buildings.blend', compress=True)
    return [c.name for c in sc.collection.children], len(bpy.data.objects), miss[:5]
