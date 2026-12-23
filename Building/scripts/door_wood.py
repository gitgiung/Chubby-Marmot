# 12-16 user: "improve the wooden doors' material" -> weathered painted plank door after ref board
# (building_style_board 26 Kibber old door, 12 Lo Manthang painted doors, 24 Lhasa). Texture from make_door_wood.py
# (T_PA_DoorWood_BC/_N.png, tile 0.5 m x 2.0 m, vertical planks). Only the split door leaves (SM_*_Door*, *_Gate)
# change: their MAT_Door slab and big MAT_DarkWood battens/braces get MAT_DoorWood; handles/knobs (< 15 cm) stay.
# UVs per connected part in door-local metres: V along the part's long axis (PCA in the door plane), U across it
# plus depth (so edge faces are not stretched), U starting at the part's edge so a batten sits on one plank.
import bpy, bmesh, os, math
from mathutils import Vector

TW, TH, SMALL = 0.5, 2.0, 0.15

def is_door(o):
    return o.type == 'MESH' and (('_Door' in o.name) or o.name.endswith('_Gate') or o.name.endswith('_SideDoor'))

def door_mat(texdir, base, tex='DoorWood'):
    name = 'MAT_' + tex
    m = bpy.data.materials.get(name)
    if m and m.library is None and os.path.dirname(bpy.path.abspath(next(n.image.filepath for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image))) == texdir:
        return m
    m = base.copy(); m.name = name; nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Roughness'].default_value = 0.85; bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Specular IOR Level'].default_value = 0.25
    t = next(n for n in nt.nodes if n.type == 'TEX_IMAGE')
    t.image = bpy.data.images.load(os.path.join(texdir, 'T_PA_%s_BC.png' % tex), check_existing=True)
    nim = bpy.data.images.load(os.path.join(texdir, 'T_PA_%s_N.png' % tex), check_existing=True)
    nim.colorspace_settings.name = 'Non-Color'
    nn = nt.nodes.new('ShaderNodeTexImage'); nn.image = nim; nn.location = t.location + Vector((0, -300))
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.location = nn.location + Vector((300, 0))
    nt.links.new(nn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    return m

def _parts(bm, faces):
    faces = set(faces); seen = set(); out = []
    for f0 in faces:
        if f0 in seen: continue
        st = [f0]; seen.add(f0); g = []
        while st:
            f = st.pop(); g.append(f)
            for e in f.edges:
                for g2 in e.link_faces:
                    if g2 in faces and g2 not in seen: seen.add(g2); st.append(g2)
        out.append(g)
    return out

def retex(o, mat, log):
    names = [s.material.name if s.material else '' for s in o.material_slots]
    src = {i for i, n in enumerate(names) if n.startswith(('MAT_Door', 'MAT_DarkWood'))}
    if mat.name not in names: o.data.materials.append(mat); names.append(mat.name)
    mi = names.index(mat.name)
    bm = bmesh.new(); bm.from_mesh(o.data)
    lay = bm.loops.layers.uv.active or bm.loops.layers.uv.new('Float2')
    n = skip = 0
    for g in _parts(bm, [f for f in bm.faces if f.material_index in src or f.material_index == mi]):
        V = list({v for f in g for v in f.verts}); P = [v.co for v in V]
        ext = [max(p[i] for p in P) - min(p[i] for p in P) for i in range(3)]
        if max(ext) < SMALL: skip += 1; continue           # handle / knob keeps its own colour
        c = sum(P, Vector()) / len(P)                       # PCA of the part in the door plane (x, z)
        sxx = sum((p.x - c.x) ** 2 for p in P); szz = sum((p.z - c.z) ** 2 for p in P); sxz = sum((p.x - c.x) * (p.z - c.z) for p in P)
        a = 0.5 * math.atan2(2 * sxz, sxx - szz)
        d = Vector((math.cos(a), 0, math.sin(a)))
        if abs(sxx - szz) < 1e-6 and abs(sxz) < 1e-6: d = Vector((0, 0, 1))
        if d.z < 0 or (abs(d.z) < 1e-6 and d.x < 0): d = -d
        if abs(d.x) > abs(d.z) * 0.98 and ext[0] < ext[2]: d = Vector((0, 0, 1))
        q = Vector((d.z, 0, -d.x))                          # across the grain, in the door plane
        u0 = min(p.dot(q) + p.y for p in P); v0 = min(p.dot(d) for p in P)
        for f in g:
            f.material_index = mi
            for l in f.loops:
                p = l.vert.co
                l[lay].uv = ((p.dot(q) + p.y - u0) / TW + 0.004, (p.dot(d) - v0) / TH)
            n += 1
    bm.to_mesh(o.data); bm.free()
    used = {p.material_index for p in o.data.polygons}
    for i in sorted(range(len(o.material_slots)), reverse=True):   # drop slots left empty (old MAT_Door)
        if i not in used and i != mi and o.material_slots[i].material and o.material_slots[i].material.name.startswith('MAT_Door'):
            o.data.materials.pop(index=i)
    log.append('%s: %d faces, %d small parts kept' % (o.name, n, skip))

def texdir_of(o):
    for s in o.material_slots:
        if s.material and s.material.node_tree:
            for nd in s.material.node_tree.nodes:
                if nd.type == 'TEX_IMAGE' and nd.image: return os.path.dirname(bpy.path.abspath(nd.image.filepath))

def run(doors=None, tex='DoorWood', texdir=None):
    log = []
    for o in [bpy.data.objects[d] for d in doors] if doors else [o for o in bpy.data.objects if is_door(o)]:
        base = next(s.material for s in o.material_slots if s.material and s.material.name.startswith(('MAT_Door', 'MAT_DarkWood')))
        retex(o, door_mat(texdir or texdir_of(o), base, tex), log)
    return log

# 12-16 user chose "door frames too": the wood round each door (jambs, head, lintel/cornice stack above, threshold
# board) gets the window wood MAT_WindowWood (window_style.wood_mat) with the same metric UVs as the window wood.
# Parts are picked by lying wholly inside a box round each door leaf of the building.
F_H, F_DN, F_UP, F_D = 0.45, 0.15, 0.7, 0.7

def door_boxes(root):
    out = []
    for d in bpy.data.objects:
        if is_door(d) and d.name.startswith(root.name + '_'):
            P = [d.matrix_world @ Vector(c) for c in d.bound_box]
            lo = Vector([min(q[i] for q in P) for i in range(3)]); hi = Vector([max(q[i] for q in P) for i in range(3)])
            out.append((lo - Vector((F_H, F_D, F_DN)), hi + Vector((F_H, F_D, F_UP))))
    return out

def frame_retex(root, log, dry=False):
    import window_style as ws, window_merge as wm
    boxes = door_boxes(root)
    dw = bpy.data.objects[root.name + '_DarkWood']
    base = next(s.material for s in dw.material_slots if s.material and s.material.name.startswith('MAT_DarkWood'))
    mat = ws.wood_mat(texdir_of(dw), base); total = 0
    for suf in ('_DarkWood', '_Beam', '_InteriorTrim'):
        o = bpy.data.objects.get(root.name + suf)
        if not o or not boxes: continue
        names = [s.material.name if s.material else '' for s in o.material_slots]
        if mat.name not in names and not dry: o.data.materials.append(mat); names.append(mat.name)
        mi = names.index(mat.name) if mat.name in names else -1
        M = o.matrix_world; R = M.to_3x3()
        wood = {i for i, n in enumerate(names) if n.startswith(('MAT_DarkWood', 'MAT_Beam'))}
        bm = bmesh.new(); bm.from_mesh(o.data); lay = bm.loops.layers.uv.active or bm.loops.layers.uv.new('Float2'); n = 0
        bm.verts.index_update()
        for vs in wm._parts(bm):
            p = list({f for v in vs for f in v.link_faces if f.material_index in wood})
            if not p: continue
            P = [M @ v.co for f in p for v in f.verts]
            lo = Vector([min(q[i] for q in P) for i in range(3)]); hi = Vector([max(q[i] for q in P) for i in range(3)])
            if not any(all(b0[k] <= lo[k] and hi[k] <= b1[k] for k in range(3)) for b0, b1 in boxes): continue
            n += len(p)
            if dry: continue
            for f in p:
                f.material_index = mi; nw = R @ f.normal; a = max(range(3), key=lambda i: abs(nw[i]))
                ax = [i for i in range(3) if i != a]
                W = [M @ l.vert.co for l in f.loops]
                ext = [max(w[i] for w in W) - min(w[i] for w in W) for i in ax]
                if ext[1] > ext[0]: ax.reverse()
                for l, w in zip(f.loops, W): l[lay].uv = (w[ax[0]] / ws.TILE, w[ax[1]] / ws.TILE)
        if not dry: bm.to_mesh(o.data)
        bm.free(); total += n
        if not dry and n == 0 and mi >= 0 and not any(q.material_index == mi for q in o.data.polygons):
            o.data.materials.pop(index=mi)
        log.append('%s%s: %d faces' % (root.name, suf, n))
    return total
