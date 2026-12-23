# 12-15 "Middle-East look" fix (option B): recolor the PA textures toward a Himalayan palette and hang prayer flags
# over each roof, then re-save the 7 village .blend files and re-export their FBX (textures embedded).
# Run ONCE from the cloud venv: python himalaya_recolor.py   (recolor is not idempotent; originals are in git)
# After this, re-run assemble_village_all.py. Rebuilding a building from its own scripts brings back the old colours.
import bpy, os, re, math, bmesh, numpy as np
from mathutils import Vector
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
FILES = ['ranch/SM_Ranch.blend', 'ranch_owner_house/SM_RanchOwnerHouse_PA.blend', 'bakery/SM_Bakery.blend',
         'fruit_shop/SM_FruitShop.blend', 'vegetable_shop/SM_VegetableShop.blend',
         'village_house/SM_VillageHouse_Flat_PA.blend', 'village_house/SM_VillageHouse_Gable_PA.blend']
TARGET = {'MudRoof': '#8E7B68', 'BlackPaint': '#6E2620', 'Plinth': '#8F8A82', 'Rubble': '#A39C92', 'FieldStone': '#A39C92',
          'DarkWood': '#5A3424', 'Beam': '#6A3E28', 'Door': '#7A2E22', 'Plaster': '#F1ECE2', 'Hay': '#A8925A'}
STONE = ('Rubble', 'FieldStone', 'Plinth')   # multi-coloured pastel stones: desaturate first
FLAGS = ['#2F6FD0', '#F4F1EA', '#D63A2C', '#2E9E4E', '#F2C230']   # blue white red green yellow
def to_lin(c): return np.where(c <= 0.04045, c/12.92, ((c+0.055)/1.055)**2.4)
def to_srgb(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, c*12.92, 1.055*c**(1/2.4)-0.055)
def hexlin(h): return to_lin(np.array([int(h[i:i+2], 16)/255 for i in (1, 3, 5)]))

# 1) recolor every base-colour texture file once (several .blend files share village_house/textures)
done = {}
for f in ([] if os.environ.get('SKIP_RECOLOR') == '1' else FILES):
    bpy.ops.wm.open_mainfile(filepath=B+f)
    for m in bpy.data.materials:
        fam = re.sub(r'^MAT_|\.\d+$', '', m.name)
        if fam not in TARGET or not m.node_tree: continue
        bs = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); lk = bs.inputs['Base Color'].links
        im = lk[0].from_node.image; p = os.path.normpath(bpy.path.abspath(im.filepath))
        if p in done: assert done[p] == fam, (p, done[p], fam); continue
        done[p] = fam
        im.reload(); w, h = im.size
        px = np.array(im.pixels[:], dtype=np.float32).reshape(-1, 4); c = px[:, :3]
        if fam in STONE:
            v = c.max(1, keepdims=True); c = v - 0.35*(v - c)      # HSV saturation x0.35
        cl = to_lin(c); mean = cl.mean(0)
        if fam in STONE: mean = np.full(3, mean.mean())
        px[:, :3] = to_srgb(cl * hexlin(TARGET[fam]) / np.maximum(mean, 1e-3))
        im.pixels[:] = px.ravel(); im.filepath_raw = p; im.file_format = 'PNG'; im.save()
        print('recolored', fam, p, (w, h))

# 2) prayer flags + re-save + FBX
def flag_mats():
    ms = []
    for i, hx in enumerate(FLAGS):
        m = bpy.data.materials.get('MAT_PrayerFlag%d' % i) or bpy.data.materials.new('MAT_PrayerFlag%d' % i)
        m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Base Color'].default_value = (*hexlin(hx), 1); b.inputs['Roughness'].default_value = 0.85
        m.diffuse_color = (*hexlin(hx), 1); ms.append(m)
    r = bpy.data.materials.get('MAT_FlagRope') or bpy.data.materials.new('MAT_FlagRope'); r.use_nodes = True
    b = next(n for n in r.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (*hexlin('#3B2A20'), 1)
    return ms, r

def hang(root):
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    meshes = [o for o in root.children_recursive if o.type == 'MESH']
    walls = next(o for o in meshes if o.name.endswith(('_UpperWalls', '_Walls')))
    wp = [walls.matrix_world @ Vector(c) for c in walls.bound_box]
    x0, x1 = min(p.x for p in wp), max(p.x for p in wp); y0, y1 = min(p.y for p in wp), max(p.y for p in wp)
    zw = max(p.z for p in wp)
    ztop = max((o.matrix_world @ Vector(c)).z for o in meshes for c in o.bound_box
               if x0-0.5 < (o.matrix_world @ Vector(c)).x < x1+0.5 and y0-0.5 < (o.matrix_world @ Vector(c)).y < y1+0.5)
    zr = ztop + 1.0; sag = 0.35; yc = (y0+y1)/2
    ends = []
    def land(x):   # pole footprint must sit on one roof surface (not hay, parapet or a hatch)
        zs = []
        for dx, dy in ((0, 0), (0.06, 0), (-0.06, 0), (0, 0.06), (0, -0.06)):
            hit, loc, _, _, ob, _ = sc.ray_cast(dg, Vector((x+dx, yc+dy, ztop+5)), Vector((0, 0, -1)))
            if not hit or 'Roof' not in ob.name or loc.z < zw - 0.6: return None
            zs.append(loc.z)
        return min(zs) if max(zs) - min(zs) < 0.15 else None
    ends = []
    for xs, step in ((x0+0.7, 0.15), (x1-0.7, -0.15)):
        x = xs
        for _ in range(20):
            z = land(x)
            if z is not None: break
            x += step
        assert z is not None, root.name
        ends.append(Vector((x, yc, z)))
    fm, rope = flag_mats()
    a, b = Vector((ends[0].x, yc, zr)), Vector((ends[1].x, yc, zr))
    def P(t): p = a.lerp(b, t); p.z -= sag*math.sin(math.pi*t); return p
    bm = bmesh.new()
    # rope: 8-sided tube along the sag curve
    n = 40; r = 0.012; rings = []
    for k in range(n+1):
        c = P(k/n); rings.append([bm.verts.new(c + Vector((0, r*math.cos(j*math.pi/4), r*math.sin(j*math.pi/4)))) for j in range(8)])
    for k in range(n):
        for j in range(8): bm.faces.new((rings[k][j], rings[k][(j+1) % 8], rings[k+1][(j+1) % 8], rings[k+1][j])).material_index = 5
    # poles: 8-sided, base sunk 3 cm into the surface it stands on, top 5 cm above the rope
    for e in ends:
        bot = [bm.verts.new(Vector((e.x+0.035*math.cos(j*math.pi/4), e.y+0.035*math.sin(j*math.pi/4), e.z-0.03))) for j in range(8)]
        top = [bm.verts.new(Vector((v.co.x, v.co.y, zr+0.05))) for v in bot]
        for j in range(8): bm.faces.new((bot[j], bot[(j+1) % 8], top[(j+1) % 8], top[j])).material_index = 5
        bm.faces.new(list(reversed(bot))).material_index = 5; bm.faces.new(top).material_index = 5
    # flags: thin boxes (both sides visible in Unity), top edge tucked around the rope
    L = (b-a).length; cnt = int(L/0.42)
    for k in range(cnt):
        t0 = (k+0.5)/cnt; c = P(t0); hw = 0.14; d = 0.004
        q = [Vector((c.x-hw, c.y-d, c.z+0.01)), Vector((c.x+hw, c.y-d, c.z+0.01)), Vector((c.x+hw, c.y-d, c.z-0.31)), Vector((c.x-hw, c.y-d, c.z-0.31))]
        f1 = [bm.verts.new(v) for v in q]; f2 = [bm.verts.new(v + Vector((0, 2*d, 0))) for v in q]
        for fs in (f1[::-1], f2, (f1[0], f1[1], f2[1], f2[0]), (f1[1], f1[2], f2[2], f2[1]), (f1[2], f1[3], f2[3], f2[2]), (f1[3], f1[0], f2[0], f2[3])):
            bm.faces.new(fs).material_index = k % 5
    me = bpy.data.meshes.new(root.name+'_PrayerFlags'); bm.to_mesh(me); bm.free()
    for m in fm + [rope]: me.materials.append(m)
    o = bpy.data.objects.new(root.name+'_PrayerFlags', me)
    for c in root.users_collection: c.objects.link(o)
    o.parent = root; o.matrix_parent_inverse = root.matrix_world.inverted()
    print('flags', root.name, 'span', round(L, 2), 'flags', cnt, 'poles', [tuple(round(v, 2) for v in e) for e in ends])

for f in [x for x in FILES if os.environ.get('ONLY', '') in x]:
    D = os.path.dirname(B+f) + '/'
    bpy.ops.wm.open_mainfile(filepath=B+f)
    sc = bpy.context.scene   # village_house files were saved with the collection outside the scene
    for c in bpy.data.collections:
        if c.name.startswith('COL_SM_') and c.name not in sc.collection.children: sc.collection.children.link(c)
    bpy.context.view_layer.update()
    for im in bpy.data.images: im.reload()
    roots = [o for o in bpy.data.objects if o.parent is None and o.type == 'EMPTY']
    old = bpy.data.objects.get(roots[0].name+'_PrayerFlags')
    if old: bpy.data.objects.remove(old)
    hang(roots[0])   # first root is the building (SM_Ranch before SM_RanchProps)
    bpy.ops.wm.save_as_mainfile(filepath=B+f, relative_remap=True)
    for r in roots:
        bpy.ops.object.select_all(action='DESELECT'); r.select_set(True)
        for o in r.children_recursive: o.select_set(True)
        bpy.ops.export_scene.fbx(filepath=D+r.name+'.fbx', use_selection=True, object_types={'EMPTY', 'MESH'}, use_mesh_modifiers=True,
            apply_scale_options='FBX_SCALE_UNITS', path_mode='COPY', embed_textures=True, bake_anim=False)
    print('saved', f, [r.name for r in roots])
