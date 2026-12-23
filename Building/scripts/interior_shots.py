# Close-up interior renders for the overlap check (run in the open window; restores scene settings).
import bpy, os, math
from mathutils import Vector
def shots(colname, views, outdir, mode='SOLID', res=(900, 600), lens=16):
    sc = bpy.context.scene
    col = bpy.data.collections[colname]
    root = [o for o in col.all_objects if o.parent is None and o.type == 'EMPTY'][0]
    M = root.matrix_world
    keep = (sc.render.engine, sc.camera, sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage,
            sc.display.shading.light, sc.display.shading.color_type, sc.render.filepath)
    hid = {c.name: c.hide_render for c in sc.collection.children}
    for c in sc.collection.children: c.hide_render = (c.name != colname and c.name != 'COL_Env')
    cd = bpy.data.cameras.new('_chk'); cam = bpy.data.objects.new('_chk', cd); sc.collection.objects.link(cam)
    cd.lens = lens; cd.clip_start = 0.02
    sc.camera = cam; sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = 100
    if mode == 'SOLID':
        sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'TEXTURE'
    else:
        sc.render.engine = 'BLENDER_EEVEE'
    os.makedirs(outdir, exist_ok=True); out = []
    try:
        for name, eye, tgt in views:
            e = M @ Vector(eye); t = M @ Vector(tgt)
            cam.location = e; cam.rotation_euler = (t - e).to_track_quat('-Z', 'Y').to_euler()
            sc.render.filepath = os.path.join(outdir, name + '.png'); bpy.ops.render.render(write_still=True); out.append(name)
    finally:
        bpy.data.objects.remove(cam); bpy.data.cameras.remove(cd)
        (sc.render.engine, sc.camera, sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage,
         sc.display.shading.light, sc.display.shading.color_type, sc.render.filepath) = keep
        for c in sc.collection.children: c.hide_render = hid.get(c.name, False)
    return out
