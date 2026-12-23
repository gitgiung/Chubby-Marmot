# 12-16: windows after the reference board (habitat_refs/building_style_board.jpg: 5/7 Kibber, 24 Lhasa): a black
# trapezoid surround round each window, wider at the foot, top tucked under the wood lintel.
# Existing surrounds (BlackPaint side/foot pieces, painted the red band colour) become one black piece per window;
# masonry windows that had none (ground floors, ranch owner's house) get one. Plank walls keep theirs bare.
# Run on an open building file after window_merge (it reads the merged wood frame for the surround's inner edge).
import bpy, bmesh, os, random
from mathutils import Vector
import interior_trim as it, window_merge as wm

TOP_W, FOOT_W, FOOT_H = 0.10, 0.22, 0.06     # side width at top / at foot, foot strip height (from the existing pieces)

def black_mat(root, texdir):
    m = bpy.data.materials.get('MAT_WindowBlack')
    if m: return m
    src = next(s.material for o in root.children_recursive if o.type == 'MESH' for s in o.material_slots
               if s.material and s.material.name.startswith(('MAT_BlackPaint', 'MAT_DarkWood')))
    m = src.copy(); m.name = 'MAT_WindowBlack'
    for n in m.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED': n.inputs['Roughness'].default_value = 0.85; n.inputs['Metallic'].default_value = 0.0
    path = os.path.join(texdir, 'T_PA_WindowBlack_BC.png')
    if not os.path.exists(path):
        rnd = random.Random(3); N = 64; px = []
        for i in range(N * N):
            v = 0.055 + rnd.uniform(-0.012, 0.012)            # matte soot-black paint, a little brush noise
            px += [v * 1.05, v, v * 0.95, 1.0]
        im = bpy.data.images.new('T_PA_WindowBlack_BC.png', N, N); im.pixels = px
        im.filepath_raw = path; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)
    im = bpy.data.images.load(path, check_existing=True)
    for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE': n.image = im
    return m

def _box(w, M_inv, u0, u1, d0, d1, z0, z1, taper=None):
    """8 corners (object-local) + quads + box uvs; taper=(u_top0, u_top1) narrows the top face"""
    tu0, tu1 = taper or (u0, u1)
    P = [(u0, d0, z0), (u1, d0, z0), (u1, d1, z0), (u0, d1, z0), (tu0, d0, z1), (tu1, d0, z1), (tu1, d1, z1), (tu0, d1, z1)]
    V = [M_inv @ w.P(u, d, z) for (u, d, z) in P]
    F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (0, 4, 7, 3)]
    UV = [[(P[i][0] + P[i][1], P[i][2]) for i in f] for f in F]
    return (V, F, UV)

def style(root, log):
    dw = bpy.data.objects[root.name + '_DarkWood']; gl = bpy.data.objects.get(root.name + '_Glass')
    bp = bpy.data.objects.get(root.name + '_BlackPaint')
    if bp is None:   # ranch owner's house has no painted parts yet: new object beside DarkWood
        me = bpy.data.meshes.new(root.name + '_BlackPaint'); me.uv_layers.new(name='Float2')
        bp = bpy.data.objects.new(root.name + '_BlackPaint', me)
        for c in dw.users_collection: c.objects.link(bp)
        bp.parent = dw.parent; bp.matrix_world = dw.matrix_world.copy()
    texdir = os.path.dirname(bpy.path.abspath(next(n.image.filepath for s in dw.material_slots for n in s.material.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image)))
    mat = black_mat(root, texdir)
    if mat.name not in [s.material.name for s in bp.material_slots if s.material]: bp.data.materials.append(mat)
    mi = [s.material.name if s.material else '' for s in bp.material_slots].index(mat.name)
    M = bp.matrix_world; Mi = M.inverted(); Md = dw.matrix_world
    bm = bmesh.new(); bm.from_mesh(bp.data); parts = wm._parts(bm)
    dbm = bmesh.new(); dbm.from_mesh(dw.data); dparts = wm._parts(dbm)
    gpts = [gl.matrix_world @ v.co for v in gl.data.vertices] if gl else []
    objs = [o for o in root.children_recursive if o.type == 'MESH']
    walls = [o for o in objs if o.name.endswith('Walls')]; WB = it.bvh_of(walls)
    dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
    used = set(); groups = []; n_new = n_old = n_skip = 0
    for w, op, dfr, thick in wm.windows(root):
        L = lambda p: ((p - w.O).dot(w.t), -(p - w.O).dot(w.n), p.z)
        if not any(op['u0'] < L(p)[0] < op['u1'] and op['z0'] < L(p)[2] < op['z1'] for p in gpts): continue
        W = op['u1'] - op['u0']; H = op['z1'] - op['z0']
        sel = []
        for i, vs in enumerate(parts):
            if i in used: continue
            P = [L(M @ v.co) for v in vs]
            if min(p[0] for p in P) > op['u0'] - 0.5 and max(p[0] for p in P) < op['u1'] + 0.5 and min(p[2] for p in P) > op['z0'] - 0.4 \
                    and max(p[2] for p in P) < op['z1'] + 0.3 and min(p[1] for p in P) > thick - 0.2 and max(p[1] for p in P) < thick + 0.25:
                sel.append(i)
        if sel:
            used.update(sel); n_old += 1
            geoms = []
            uvs = bm.loops.layers.uv.active
            for i in sel:
                idx = {v: j for j, v in enumerate(parts[i])}; fs = list({f for v in parts[i] for f in v.link_faces})
                geoms.append(([v.co.copy() for v in parts[i]], [[idx[v] for v in f.verts] for f in fs],
                              [[tuple(l[uvs].uv) for l in f.loops] for f in fs] if uvs else None))
            groups.append((sel, geoms)); continue
        # no surround yet: skip plank walls (wood houses keep bare frames)
        h = sc.ray_cast(dg, w.P(op['u0'] - 0.3, thick + 0.6, op['z0'] + H / 2), w.n, distance=1.0)
        if h[0]:
            eo = h[4].evaluated_get(dg); ms = eo.material_slots; mname = (ms[eo.data.polygons[h[3]].material_index].material.name if ms else '')
            if 'Plank' in mname: n_skip += 1; continue
        # inner edge = the merged wood window (frame + sill board) on the outer face, top = underside of the lintel
        wood = [[L(Md @ v.co) for v in vs] for vs in dparts]
        win = [P for P in wood if min(p[0] for p in P) > op['u0'] - 0.1 and max(p[0] for p in P) < op['u1'] + 0.1
               and min(p[2] for p in P) > op['z0'] - 0.12 and max(p[2] for p in P) < op['z1'] + 0.03 and max(p[1] for p in P) > thick - 0.15]
        if not win: n_skip += 1; continue
        zb = min(p[2] for P in win for p in P)
        # side edges from the frame stiles, not the wider sill board at the foot
        up = [p for P in win for p in P if p[2] > zb + 0.15]
        a0 = min(p[0] for p in up); a1 = max(p[0] for p in up)
        lint = [P for P in wood if min(p[2] for p in P) > op['z1'] - 0.03 and min(p[2] for p in P) < op['z1'] + 0.2
                and min(p[0] for p in P) < op['u0'] + 0.05 and max(p[0] for p in P) > op['u1'] - 0.05 and max(p[1] for p in P) > thick - 0.05]
        zt = min(min(p[2] for p in P) for P in lint) if lint else op['z1'] + 0.01
        # depth: from 2cm inside the outer face's deepest point to 2cm proud of its most protruding point
        ds = []
        for k in range(15):
            u = a0 - FOOT_W + (a1 - a0 + 2 * FOOT_W) * k / 14
            for z in (zb - FOOT_H, (zb + zt) / 2, zt - 0.02):
                if a0 < u < a1 and zb < z: continue
                r = it.rc(WB, w.P(u, thick + 0.5, z), w.n, 1.0)
                if r is not None: ds.append(thick + 0.5 - r)
        if not ds: n_skip += 1; continue
        wf = max(p[1] for p in up)   # frame front
        d0, d1 = min(min(ds), wf) - 0.03, max(ds) + 0.02
        z0 = zb - FOOT_H
        # inner edges butt the frame stiles; the slab's side face, reaching back past the frame's front, closes the gap
        g = [_box(w, Mi, a0 - FOOT_W, a0 + 0.002, d0, d1, z0, zt, taper=(a0 - TOP_W, a0 + 0.002)),
             _box(w, Mi, a1 - 0.002, a1 + FOOT_W, d0, d1, z0, zt, taper=(a1 - 0.002, a1 + TOP_W)),
             _box(w, Mi, a0 - 0.01, a1 + 0.01, d0, d1, z0, zb + 0.03)]
        groups.append(([], g)); n_new += 1
    dbm.free()
    kill = [v for sel, g in groups for i in sel for v in parts[i]]
    bmesh.ops.delete(bm, geom=kill, context='VERTS')
    if not bm.loops.layers.uv.active: bm.loops.layers.uv.new('Float2')
    for sel, g in groups: wm.insert(bm, wm.union(g), mi)
    bm.to_mesh(bp.data); bm.free(); bp.data.update()
    if not any(m.type == 'BEVEL' for m in bp.modifiers):
        bv = bp.modifiers.new('Bevel', 'BEVEL'); bv.width = 0.008; bv.segments = 1; bv.limit_method = 'ANGLE'
    log.append('%s: surrounds recoloured+merged %d, new %d, skipped %d' % (root.name, n_old, n_new, n_skip))

def run(names=None):
    log = []
    for n in (names or it.ROOMS):
        r = bpy.data.objects.get(n)
        if r: style(r, log)
    return log

# 12-16 user: "looks smooth, not like the reference" -> worn soot paint on lime plaster (make_window_black.py):
# brush streaks, plaster grain + normal map, near-zero specular; metric box UVs, 0.5 m per tile.
TILE = 0.5
def retex(root, log):
    bp = bpy.data.objects.get(root.name + '_BlackPaint'); m = bpy.data.materials.get('MAT_WindowBlack')
    if not (bp and m): log.append('%s: no black surround' % root.name); return
    nt = m.node_tree; bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Roughness'].default_value = 0.95; bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Specular IOR Level'].default_value = 0.2
    tex = next(n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image and 'WindowBlack_BC' in n.image.name)
    tex.image.reload()
    npath = os.path.join(os.path.dirname(bpy.path.abspath(tex.image.filepath)), 'T_PA_WindowBlack_N.png')
    nim = bpy.data.images.load(npath, check_existing=True); nim.colorspace_settings.name = 'Non-Color'
    nn = nt.nodes.get('WB_Normal') or nt.nodes.new('ShaderNodeTexImage'); nn.name = 'WB_Normal'; nn.image = nim
    nmap = nt.nodes.get('WB_NormalMap') or nt.nodes.new('ShaderNodeNormalMap'); nmap.name = 'WB_NormalMap'
    nn.location = tex.location + Vector((0, -300)); nmap.location = nn.location + Vector((300, 0))
    if tex.inputs['Vector'].links: nt.links.new(tex.inputs['Vector'].links[0].from_socket, nn.inputs['Vector'])
    nt.links.new(nn.outputs['Color'], nmap.inputs['Color']); nt.links.new(nmap.outputs['Normal'], bsdf.inputs['Normal'])
    # metric box UVs in world space so the tile is the same size on every surround
    me = bp.data; uv = me.uv_layers.active or me.uv_layers.new(name='Float2'); M = bp.matrix_world; R = M.to_3x3()
    bm = bmesh.new(); bm.from_mesh(me); lay = bm.loops.layers.uv[uv.name]
    for f in bm.faces:
        n = (R @ f.normal); a = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            p = M @ l.vert.co
            l[lay].uv = ((p.y if a == 0 else p.x) / TILE, (p.y if a == 2 else p.z) / TILE)
    bm.to_mesh(me); bm.free()
    log.append('%s: retextured' % root.name)

def run_retex(names=None):
    log = []
    for n in (names or list(it.FILES.values())): retex(bpy.data.objects[n], log)
    return log

# 12-16 user: "the rest of the window too (not glass)" -> weathered wood (make_window_wood.py) on the window's
# wood: merged frame+bars, lintel/cornice stack, sill (DarkWood/Beam) and the interior ring (InteriorTrim).
# Parts are picked by lying wholly inside a box round each window's glass; they get MAT_WindowWood + metric UVs
# with the grain (U) along each face's longer side. Doors, railings, beams elsewhere keep MAT_DarkWood/Beam.
GROW_H, GROW_DN, GROW_UP = 0.6, 0.35, 0.55

def wood_mat(texdir, base):
    m = bpy.data.materials.get('MAT_WindowWood')
    if m: return m
    m = base.copy(); m.name = 'MAT_WindowWood'; nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Roughness'].default_value = 0.85; bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Specular IOR Level'].default_value = 0.25
    tex = next(n for n in nt.nodes if n.type == 'TEX_IMAGE')
    tex.image = bpy.data.images.load(os.path.join(texdir, 'T_PA_WindowWood_BC.png'), check_existing=True)
    nim = bpy.data.images.load(os.path.join(texdir, 'T_PA_WindowWood_N.png'), check_existing=True)
    nim.colorspace_settings.name = 'Non-Color'
    nn = nt.nodes.new('ShaderNodeTexImage'); nn.image = nim; nn.location = tex.location + Vector((0, -300))
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.location = nn.location + Vector((300, 0))
    nt.links.new(nn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    return m

def _glass_boxes(gl):
    bm = bmesh.new(); bm.from_mesh(gl.data); M = gl.matrix_world; boxes = []
    bm.verts.index_update()
    for p in wm._parts(bm):
        P = [M @ v.co for v in p]
        boxes.append([Vector([min(q[i] for q in P) for i in range(3)]), Vector([max(q[i] for q in P) for i in range(3)])])
    bm.free()
    merged = True                       # cluster panes of one window
    while merged:
        merged = False
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                a, b = boxes[i], boxes[j]
                if all(a[0][k] - 0.3 <= b[1][k] and b[0][k] - 0.3 <= a[1][k] for k in range(3)):
                    boxes[i] = [Vector([min(a[0][k], b[0][k]) for k in range(3)]), Vector([max(a[1][k], b[1][k]) for k in range(3)])]
                    del boxes[j]; merged = True; break
            if merged: break
    return [(lo - Vector((GROW_H, GROW_H, GROW_DN)), hi + Vector((GROW_H, GROW_H, GROW_UP))) for lo, hi in boxes]

def wood_retex(root, log):
    gl = bpy.data.objects.get(root.name + '_Glass')
    dw = bpy.data.objects[root.name + '_DarkWood']
    base = next(s.material for s in dw.material_slots if s.material)
    tex = next(n for n in base.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image)
    mat = wood_mat(os.path.dirname(bpy.path.abspath(tex.image.filepath)), base)
    boxes = _glass_boxes(gl) if gl else []
    total = 0
    for suf in ('_DarkWood', '_Beam', '_InteriorTrim'):
        o = bpy.data.objects.get(root.name + suf)
        if not o or not boxes: continue
        if mat.name not in [s.material.name for s in o.material_slots if s.material]: o.data.materials.append(mat)
        mi = [s.material.name if s.material else '' for s in o.material_slots].index(mat.name)
        M = o.matrix_world; R = M.to_3x3()
        wood = {i for i, s in enumerate(o.material_slots) if s.material and s.material.name.startswith(('MAT_DarkWood', 'MAT_Beam', 'MAT_WindowWood'))}
        bm = bmesh.new(); bm.from_mesh(o.data)
        lay = bm.loops.layers.uv.active or bm.loops.layers.uv.new('Float2'); n = 0
        bm.verts.index_update()
        for vs in wm._parts(bm):
            p = list({f for v in vs for f in v.link_faces if f.material_index in wood})
            if not p: continue
            P = [M @ v.co for f in p for v in f.verts]
            lo = Vector([min(q[i] for q in P) for i in range(3)]); hi = Vector([max(q[i] for q in P) for i in range(3)])
            if not any(all(b0[k] <= lo[k] and hi[k] <= b1[k] for k in range(3)) for b0, b1 in boxes): continue
            for f in p:
                f.material_index = mi; nw = R @ f.normal; a = max(range(3), key=lambda i: abs(nw[i]))
                ax = [i for i in range(3) if i != a]
                W = [M @ l.vert.co for l in f.loops]
                ext = [max(w[i] for w in W) - min(w[i] for w in W) for i in ax]
                if ext[1] > ext[0]: ax.reverse()     # grain (U) along the longer side
                for l, w in zip(f.loops, W): l[lay].uv = (w[ax[0]] / TILE, w[ax[1]] / TILE)
            n += len(p)
        bm.to_mesh(o.data); bm.free(); total += n
        if n == 0 and not any(p.material_index == mi for p in o.data.polygons):   # don't leave an unused slot
            o.data.materials.pop(index=mi)
        log.append('%s%s: %d faces' % (root.name, suf, n))
    return total
