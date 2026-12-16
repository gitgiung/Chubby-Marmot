# 12-15: village_house PA textures were stored as linear values and tagged "Linear Rec.709" (Unity reads FBX textures as sRGB -> too dark).
# Run once AFTER himalaya_recolor.py (which already wrote its recolored files sRGB-encoded): converts the remaining
# linear-encoded base-colour files to sRGB, tags every *_BC image sRGB in both PA blends, re-saves and re-exports FBX.
import bpy, os, numpy as np
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/village_house/'
RECOLORED = {'Beam', 'BlackPaint', 'DarkWood', 'Door', 'Hay', 'MudRoof', 'Plaster', 'Rubble', 'Stone'}
done = set()
for n in ('SM_VillageHouse_Flat_PA', 'SM_VillageHouse_Gable_PA'):
    bpy.ops.wm.open_mainfile(filepath=B+n+'.blend')
    sc = bpy.context.scene
    for c in bpy.data.collections:
        if c.name.startswith('COL_SM_') and c.name not in sc.collection.children: sc.collection.children.link(c)
    for im in bpy.data.images:
        if not im.name.endswith('_BC') or im.colorspace_settings.name == 'sRGB': continue
        p = os.path.normpath(bpy.path.abspath(im.filepath)); key = im.name[5:-3]
        if key not in RECOLORED and p not in done:
            im.reload(); px = np.array(im.pixels[:], dtype=np.float32).reshape(-1, 4); c = np.clip(px[:, :3], 0, 1)
            px[:, :3] = np.where(c <= 0.0031308, c*12.92, 1.055*c**(1/2.4)-0.055)
            im.pixels[:] = px.ravel(); im.filepath_raw = p; im.file_format = 'PNG'; im.save(); print('to sRGB', p)
        done.add(p); im.colorspace_settings.name = 'sRGB'; im.reload()
    bpy.ops.wm.save_as_mainfile(filepath=B+n+'.blend', relative_remap=True)
    r = bpy.data.objects[n]; bpy.ops.object.select_all(action='DESELECT'); r.select_set(True)
    for o in r.children_recursive: o.select_set(True)
    bpy.ops.export_scene.fbx(filepath=B+n+'.fbx', use_selection=True, object_types={'EMPTY', 'MESH'}, use_mesh_modifiers=True,
        apply_scale_options='FBX_SCALE_UNITS', path_mode='COPY', embed_textures=True, bake_anim=False)
    print('saved', n)
