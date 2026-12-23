# 12-16: each window's wood (stiles, rails, glazing bars, sill board) was separate boxes in <root>_DarkWood, each one
# bevelled on its own, so every joint showed a groove and the parts read as loose sticks. Union them per window into one
# solid (exact boolean), dissolve the coplanar seams, and put it back into the same DarkWood object (FBX layout unchanged).
# Run once per open building file, before interior_trim (its window ring measures from this frame).
import bpy, bmesh, math
from mathutils import Vector
import interior_trim as it

def _parts(bm):
    seen = set(); out = []
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; seen.add(v.index); vs = []
        while st:
            a = st.pop(); vs.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b.index not in seen: seen.add(b.index); st.append(b)
        out.append(vs)
    return out

def windows(root):
    """(Wall, opening, dfr, thick) for every glazed window of the building"""
    objs = [o for o in root.children_recursive if o.type == 'MESH' and not o.name.endswith('_InteriorTrim')]
    walls = [o for o in objs if o.name.endswith('Walls')]; slabs = [o for o in objs if it.is_struct(o) and not o.name.endswith('Walls')]
    WB = it.bvh_of(walls); SB = it.bvh_of(slabs + walls); FB = it.bvh_of([o for o in objs if not it.is_struct(o)])
    out = []
    for label, pl in it.ROOMS[root.name]:
        W, zf, zc, rect = it.room_walls(WB, SB, root.matrix_world @ Vector(pl))
        for k, w in W.items():
            for op in it.openings(WB, w, zf, zc):
                if op['floor']: continue
                dfr, thick, S = it.reveal(WB, FB, w, op, zf)
                out.append((w, op, dfr, thick))
    return out

def union(geoms, grow=0.0005):
    """geoms: [(verts, faces, face-loop uvs or None)] closed boxes in one space -> one mesh (exact boolean union).
    Each box grows by `grow` per side so pieces that only touch overlap and fuse cleanly."""
    col = bpy.data.collections.new('_wm_tmp'); bpy.context.scene.collection.children.link(col)
    sub = bpy.data.collections.new('_wm_ops'); col.children.link(sub)
    objs = []
    for V, F, UV in geoms:
        c = sum(V, Vector()) / len(V)
        b2 = bmesh.new(); uv = b2.loops.layers.uv.new('Float2')
        vs = [b2.verts.new(v + Vector([grow * ((v[k] > c[k]) - (v[k] < c[k])) for k in range(3)])) for v in V]
        for fi, f in enumerate(F):
            nf = b2.faces.new([vs[i] for i in f]); nf.smooth = True
            if UV:
                for l, t in zip(nf.loops, UV[fi]): l[uv].uv = t
        bmesh.ops.recalc_face_normals(b2, faces=b2.faces)   # boolean needs outward normals
        me = bpy.data.meshes.new('_wm'); b2.to_mesh(me); b2.free()
        o = bpy.data.objects.new('_wm', me); (col if not objs else sub).objects.link(o); objs.append(o)
    md = objs[0].modifiers.new('U', 'BOOLEAN'); md.operation = 'UNION'; md.operand_type = 'COLLECTION'; md.collection = sub; md.solver = 'EXACT'
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    out = bpy.data.meshes.new_from_object(objs[0].evaluated_get(dg), depsgraph=dg)
    for o in objs: m = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(m)
    bpy.data.collections.remove(sub); bpy.data.collections.remove(col)
    return out

def insert(bm, me, mat_index=0):
    """add a union result into a bmesh: coplanar seams dissolved, uvs kept"""
    uvs = bm.loops.layers.uv.active
    b3 = bmesh.new(); b3.from_mesh(me)
    bmesh.ops.remove_doubles(b3, verts=b3.verts, dist=1e-5)
    bmesh.ops.dissolve_limit(b3, angle_limit=math.radians(0.5), verts=b3.verts, edges=b3.edges)
    u3 = b3.loops.layers.uv.active
    vm = {v: bm.verts.new(v.co) for v in b3.verts}
    for f in b3.faces:
        try: nf = bm.faces.new([vm[v] for v in f.verts])
        except ValueError: continue
        nf.smooth = f.smooth; nf.material_index = mat_index
        if uvs and u3:
            for l0, l1 in zip(f.loops, nf.loops): l1[uvs].uv = l0[u3].uv
    b3.free(); bpy.data.meshes.remove(me)

def merge(root, log):
    dw = bpy.data.objects.get(root.name + '_DarkWood'); gl = bpy.data.objects.get(root.name + '_Glass')
    if not dw or not gl: return
    M = dw.matrix_world; Mi = M.inverted()
    gpts = [gl.matrix_world @ v.co for v in gl.data.vertices]
    bm = bmesh.new(); bm.from_mesh(dw.data); bm.verts.ensure_lookup_table()
    parts = _parts(bm); used = set(); groups = []
    for w, op, dfr, thick in windows(root):
        L = lambda p: ((p - w.O).dot(w.t), -(p - w.O).dot(w.n), p.z)
        if not any(op['u0'] < L(p)[0] < op['u1'] and op['z0'] < L(p)[2] < op['z1'] and dfr - 0.05 < L(p)[1] < thick + 0.1 for p in gpts):
            continue   # no glass: open serving hatch
        sel = []
        for i, vs in enumerate(parts):
            if i in used: continue
            P = [L(M @ v.co) for v in vs]
            u0, u1 = min(p[0] for p in P), max(p[0] for p in P); d0, d1 = min(p[1] for p in P), max(p[1] for p in P); z0, z1 = min(p[2] for p in P), max(p[2] for p in P)
            if u0 > op['u0'] - 0.08 and u1 < op['u1'] + 0.08 and z0 > op['z0'] - 0.08 and z1 < op['z1'] + 0.02 \
                    and d0 > dfr - 0.08 and d1 < thick + 0.12:
                sel.append(i)
        if len(sel) >= 4: groups.append(sel); used.update(sel)
    if not groups: bm.free(); return
    uvs = bm.loops.layers.uv.active
    me_out = []
    for sel in groups:
        geoms = []
        for i in sel:
            idx = {v: j for j, v in enumerate(parts[i])}
            fs = list({f for v in parts[i] for f in v.link_faces})
            geoms.append(([v.co.copy() for v in parts[i]], [[idx[v] for v in f.verts] for f in fs],
                          [[tuple(l[uvs].uv) for l in f.loops] for f in fs] if uvs else None))
        me_out.append(union(geoms))
    # replace the parts in DarkWood
    kill = [v for sel in groups for i in sel for v in parts[i]]
    bmesh.ops.delete(bm, geom=kill, context='VERTS')
    for me in me_out: insert(bm, me)
    bm.to_mesh(dw.data); bm.free(); dw.data.update()
    log.append('%s: %d windows merged (%s parts)' % (root.name, len(groups), [len(g) for g in groups]))

def run(names=None):
    log = []
    for n in (names or it.ROOMS):
        r = bpy.data.objects.get(n)
        if r: merge(r, log)
    return log
