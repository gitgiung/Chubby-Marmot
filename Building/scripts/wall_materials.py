"""Swap exterior-wall materials per building (draft A). Runs inside the open PC Blender window.
TEX = folder holding <building>/<png> drafts. Only materials/images change, plus the bakery ground-wall
stone relief is flattened (brick base). Call apply_all(TEX) in the all-buildings file, or apply_one(col_name, TEX)."""
import bpy, numpy as np, os

# building collection -> (texture folder, lower strip image or None, upper tile image or None, flatten relief)
PLAN = {   # draft B (finishes from habitat_refs boards)
    'COL_SM_Ranch':                 ('ranch',             'T_PA_StoneSlateStack_BC.png',      'T_PA_MudBare_BC.png',   False),
    'COL_SM_RanchOwnerHouse_PA':    ('ranch_owner_house', 'T_PA_StoneGreyBlock_BC.png',       None,                    False),
    'COL_SM_Bakery':                ('bakery',            'T_PA_StoneMudLump_BC.png',         'T_PA_RedOchre_BC.png',  False),
    'COL_SM_FruitShop':             ('fruit_shop',        'T_PA_StoneDark_BC.png',            'T_PA_MudTan_BC.png',    False),
    'COL_SM_VegetableShop':         ('vegetable_shop',    'T_PA_MudBrick_BC.png',             None,                    False),
    'COL_SM_VillageHouse_Gable_PA': ('village_house',     'T_PA_StoneWhitewash_Gable_BC.png', None,                    False),
}
UPPER_PARTS = ('UpperWalls', 'GablePlaster', 'Walls')   # objects whose exterior plaster becomes the new upper finish

def load(path):
    img = bpy.data.images.load(path, check_existing=True); img.colorspace_settings.name = 'sRGB'; return img

def base_tex_node(m):
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    l = p.inputs['Base Color'].links
    return l[0].from_node if l and l[0].from_node.type == 'TEX_IMAGE' else None

def apply_one(cname, TEX):
    folder, low, up, flat = PLAN[cname]; col = bpy.data.collections[cname]
    objs = [o for o in col.all_objects if o.type == 'MESH']
    log = {}
    gw = next((o for o in objs if o.name.endswith(('_GroundWalls', '_Walls'))), None)
    if low and gw:   # stone strip material = the strip-UV material on the ground walls
        mats = {s.material for s in gw.material_slots if s.material and s.material.name.split('.')[0] == 'MAT_Rubble'}
        for m in mats:
            t = base_tex_node(m); t.image = load(os.path.join(TEX, folder, low)); log[m.name] = low
            if flat:   # brick is flat: kill the stone normal/height shading too
                for n in m.node_tree.nodes:
                    if n.type == 'NORMAL_MAP': n.inputs['Strength'].default_value = 0.0
        if flat: log['flatten'] = flatten_relief(gw, folder)
    if up:
        new = None
        for o in objs:
            if not o.name.split('_')[-1] in UPPER_PARTS: continue
            for i, s in enumerate(o.material_slots):
                if s.material and s.material.name.split('.')[0] == 'MAT_Plaster':
                    if new is None:
                        new = s.material.copy(); new.name = 'MAT_WallUpper_' + folder
                        base_tex_node(new).image = load(os.path.join(TEX, folder, up))
                    s.material = new   # slot-level swap: slabs/parapets keep their plaster
                    log.setdefault('upper', []).append(o.name)
    return log

def flatten_relief(gw, folder):
    """Undo the PA stone relief (outer ground-floor wall pushed out by the blurred T_PA_Stone_H, AMP 4.5 cm)."""
    img = next(i for i in bpy.data.images if i.name.startswith('T_PA_Stone_H') and ('\\' + folder + '\\') in i.filepath.replace('/', '\\'))
    Wd, Hd = img.size; Hf = np.array(img.pixels[:], dtype=np.float32).reshape(Hd, Wd, 4)[:, :, 0]
    for _ in range(3):
        for ax in (0, 1): Hf = sum(np.roll(Hf, k, ax) for k in range(-5, 6)) / 11
    me = gw.data; uv = me.uv_layers.active.data
    rub = {i for i, s in enumerate(gw.material_slots) if s.material and s.material.name.split('.')[0] == 'MAT_Rubble'}
    vs = me.vertices; zmax = max(v.co.z for v in vs)
    hx = max(abs(v.co.x) for v in vs); hy = max(abs(v.co.y) for v in vs)
    H = zmax   # building height not known here; taper only shifts the inner box by < 2 cm
    vh = {}
    for f in me.polygons:
        if f.material_index not in rub or abs(f.normal.z) > 0.5: continue
        for li in f.loop_indices:
            vi = me.loops[li].vertex_index
            if vi in vh: continue
            u, w = uv[li].uv; h = Hf[min(Hd - 1, max(0, int(w * Hd))), int((u % 1.0) * Wd) % Wd]
            vh[vi] = 0.0 if h < 0.03 else h
    # wall plane per vertex: mortar vertices (h=0) sit exactly on it; direction = out of the rounded inner box
    mort = np.array([vs[i].co[:] for i, h in vh.items() if h == 0.0])
    bx = np.percentile(np.abs(mort[:, 0]), 99.5) - 0.07; by = np.percentile(np.abs(mort[:, 1]), 99.5) - 0.07
    moved = 0
    for vi, h in vh.items():
        if h == 0.0: continue
        c = vs[vi].co; px, py = c.x, c.y
        d = np.array([px - np.clip(px, -bx, bx), py - np.clip(py, -by, by)]); L = np.linalg.norm(d)
        if L < 1e-6: continue
        d /= L; c.x -= d[0] * h * 0.045; c.y -= d[1] * h * 0.045; moved += 1
    me.update(); return moved

def apply_all(TEX):
    return {c: apply_one(c, TEX) for c in PLAN if c in bpy.data.collections}

# ---- apply to the original building files (one MCP call per apply_file, export_open in the next call) ----
FILES = {'COL_SM_Ranch': 'ranch/SM_Ranch.blend', 'COL_SM_RanchOwnerHouse_PA': 'ranch_owner_house/SM_RanchOwnerHouse_PA.blend',
         'COL_SM_Bakery': 'bakery/SM_Bakery.blend', 'COL_SM_FruitShop': 'fruit_shop/SM_FruitShop.blend',
         'COL_SM_VegetableShop': 'vegetable_shop/SM_VegetableShop.blend', 'COL_SM_VillageHouse_Gable_PA': 'village_house/SM_VillageHouse_Gable_PA.blend'}

def apply_file(cname, B):
    F = B + FILES[cname]
    bpy.ops.wm.open_mainfile(filepath=F)
    sc = bpy.context.scene
    for c in bpy.data.collections:   # village_house files keep their collection outside the scene
        if c.name.startswith('COL_SM_') and c.name not in sc.collection.children: sc.collection.children.link(c)
    if any(m.name.startswith('MAT_WallUpper_') for m in bpy.data.materials) or \
       any(i.filepath.endswith(PLAN[cname][1]) for i in bpy.data.images):
        return {'skip': 'already applied'}
    log = apply_one(cname, B + 'textures')
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_as_mainfile(filepath=F, relative_remap=True)
    log['images'] = sorted({i.filepath for i in bpy.data.images if i.filepath.endswith(tuple(p for p in PLAN[cname][1:3] if p))})
    return log

def export_open():
    """same FBX settings as interior_trim.export: re-export every root of the open building file"""
    Dd = os.path.dirname(bpy.data.filepath) + '/'
    roots = [o for o in bpy.data.objects if o.parent is None and o.type == 'EMPTY']
    for r in roots:
        bpy.ops.object.select_all(action='DESELECT')
        for o in [r] + list(r.children_recursive): o.select_set(True)
        bpy.ops.export_scene.fbx(filepath=Dd + r.name + '.fbx', use_selection=True, object_types={'EMPTY', 'MESH'}, use_mesh_modifiers=True,
            apply_scale_options='FBX_SCALE_UNITS', path_mode='COPY', embed_textures=True, bake_anim=False)
    return [r.name for r in roots]
