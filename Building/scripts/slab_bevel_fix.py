# Outer slab edges: bevel faces took the ceiling-sticks / floor material of the face they round off.
# Give every slab bevel face the exterior plaster instead (bevel modifier material index).
import bpy, collections
def fix_slabs():
    log={}
    for o in bpy.data.objects:
        if o.type!='MESH' or not any(o.name.endswith(k) for k in ('_FloorSlab','_RoofSlab','_CeilingSlab')): continue
        idx=[i for i,s in enumerate(o.material_slots) if s.material and s.material.name.split('.')[0]=='MAT_Plaster']
        if not idx:   # no exterior plaster (ranch owner house: dark wooden band) -> material of the slab's side faces
            side=collections.Counter(p.material_index for p in o.data.polygons if abs(p.normal.z)<0.3)
            idx=[side.most_common(1)[0][0]] if side else []
        for m in o.modifiers:
            if m.type=='BEVEL' and idx: m.material=idx[0]; log[o.name]=idx[0]
    return log

B = 'C:/Users/User/Documents/GitHub/ClaudeStorage/MarmotSim/building/'
def step(expect, nxt):
    """export the open building file (separate MCP call after opening), then open, fix and save the next one"""
    import wall_materials as W
    assert bpy.data.filepath.replace('\\', '/').endswith(expect), bpy.data.filepath
    e = W.export_open()
    if not nxt: return {'exp': e}
    bpy.ops.wm.open_mainfile(filepath=B + nxt)
    for c in bpy.data.collections:
        if c.name.startswith('COL_SM_') and c.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(c)
    log = fix_slabs(); bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath, relative_remap=True)
    return {'exp': e, 'next': nxt, 'log': log}
