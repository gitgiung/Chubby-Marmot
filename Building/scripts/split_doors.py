# Split door leaves (+ their battens/knobs) out of the 7 village buildings into their own objects/FBX.
# Run inside the open Blender window (MCP): exec this file, then run_all(B) with B = the MarmotSim/building/ folder (trailing slash).
# Per-door parts/hinges are in doors_spec.json next to this file (leaf part first; parts found by their centre).
import bpy, bmesh, math, os
from mathutils import Vector, Matrix
D_PIV = 0.12      # pivot: 12 cm in from the hinge edge, on the leaf's centre plane (clear of both jambs at +-90 deg)
GAP_F = GAP_T = GAP_B = 0.005   # swing gaps: latch edge, top, bottom
T_HALF = 0.04     # half leaf thickness (8 cm leaf incl. jitter)

def loose_parts(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); seen = set(); P = []
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; comp = []; seen.add(v.index)
        while st:
            x = st.pop(); comp.append(x.index)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen: seen.add(y.index); st.append(y)
        c = sum((bm.verts[i].co for i in comp), Vector()) / len(comp)
        P.append((set(comp), c))
    bm.free(); return P

def keep_only(o, keep):   # new object: copy of o with only verts in keep (modifiers kept)
    c = o.copy(); c.data = o.data.copy(); c.parent = None; c.matrix_world = o.matrix_world.copy()
    bpy.context.scene.collection.objects.link(c)
    bm = bmesh.new(); bm.from_mesh(c.data); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index not in keep], context='VERTS')
    bm.to_mesh(c.data); bm.free(); return c

def drop_verts(o, vs):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in vs], context='VERTS'); bm.to_mesh(o.data); bm.free(); o.data.update()

def make_door(s, cols):
    h = Vector(s['hinge'] + [0]); w = Vector(s['wdir'] + [0])
    gh = math.sqrt(D_PIV**2 + T_HALF**2) - D_PIV + s.get('extra', 0.012)   # hinge-side gap so the leaf corner clears the jamb
    cache = {}; pieces = []; removals = []
    for k, (oname, cen) in enumerate(s['parts']):
        o = bpy.data.objects[oname]
        if oname not in cache: cache[oname] = loose_parts(o)
        cand = [p for p in cache[oname] if (p[1] - Vector(cen)).length < 0.01]
        assert len(cand) == 1, (s['name'], oname, cen, len(cand))
        vs = cand[0][0]; removals.append((o, vs))
        t = keep_only(o, vs)
        M = t.matrix_world; Mi = M.inverted()
        L = [M @ v.co for v in t.data.vertices]
        if k == 0:   # the leaf: open small swing gaps
            pr = [(p - h).dot(w) for p in L]; pmax = max(pr); zmax = max(p.z for p in L); zmin = min(p.z for p in L)
            for p, q in zip(L, pr):
                if q > pmax - 0.03: p -= w * GAP_F
                if p.z > zmax - 0.03: p.z -= GAP_T
                if p.z < zmin + 0.03: p.z += GAP_B
        for p in L:   # nothing of the door may stay inside the hinge gap (gate straps, leaf edge)
            q = (p - h).dot(w)
            if q < gh: p += w * (gh - q)
            if 'far' in s and q > s['far']: p -= w * (q - s['far'])   # gate latch bar: stop short of the latch post
        for v, p in zip(t.data.vertices, L): v.co = Mi @ p
        pieces.append(t)
    # bake each piece's own modifiers (bevel widths differ per source), then join
    dg = bpy.context.evaluated_depsgraph_get(); baked = []
    for t in pieces:
        me = bpy.data.meshes.new_from_object(t.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        me.transform(t.matrix_world)
        b = bpy.data.objects.new('tmp', me); bpy.context.scene.collection.objects.link(b); baked.append(b)
        bpy.data.objects.remove(t)
    with bpy.context.temp_override(active_object=baked[0], selected_editable_objects=baked, object=baked[0]):
        bpy.ops.object.join()
    door = baked[0]
    byobj = {}
    for o, vs in removals: byobj.setdefault(o.name, set()).update(vs)
    for n, vs in byobj.items(): drop_verts(bpy.data.objects[n], vs)   # once per object: indices shift after a delete
    zmin = min(v.co.z for v in door.data.vertices)
    piv = h + w * D_PIV; piv.z = zmin
    door.data.transform(Matrix.Translation(-piv)); door.location = piv
    for c in door.users_collection: c.objects.unlink(door)
    for c in cols: c.objects.link(door)
    return door, piv

def roh_fix():
    # ROH ground front inner wall: 4 oversized folded triangles closed the doorway from inside -> delete, refill the hole they leave.
    from mathutils.geometry import delaunay_2d_cdt, intersect_point_tri_2d
    o = bpy.data.objects['SM_RanchOwnerHouse_PA_GroundWalls']; me = o.data
    bm = bmesh.new(); bm.from_mesh(me); uvl = bm.loops.layers.uv.active
    mi = [m.name for m in me.materials].index('MAT_PlasterInner')
    probe = [Vector((x, z)) for x in (1.05, 1.3, 1.5, 1.7, 1.95) for z in (0.15, 0.6, 1.0, 1.5, 1.9)]
    bad = []
    for f in bm.faces:
        if f.material_index != mi or not all(abs(v.co.y + 2.5) < 0.06 for v in f.verts): continue
        P = [Vector((v.co.x, v.co.z)) for v in f.verts]
        if any(intersect_point_tri_2d(p, P[0], P[i], P[i+1]) for p in probe for i in range(1, len(P)-1)): bad.append(f)
    uvof = {l.vert: tuple(l[uvl].uv) for f in bad for l in f.loops}
    edges = {e for f in bad for e in f.edges}
    bmesh.ops.delete(bm, geom=bad, context='FACES_ONLY')
    for e in [e for e in edges if e.is_valid and not e.link_faces]: bm.edges.remove(e)
    Bd = [e for e in edges if e.is_valid and len(e.link_faces) == 1]
    V = sorted({v for e in Bd for v in e.verts}, key=lambda v: v.index); vid = {v: i for i, v in enumerate(V)}
    co2 = [Vector((v.co.x, v.co.z)) for v in V]; seg = [(co2[vid[e.verts[0]]], co2[vid[e.verts[1]]]) for e in Bd]
    def inside(c):
        n = 0
        for a, b in seg:
            if (a.y > c.y) != (b.y > c.y) and c.x < a.x + (c.y - a.y) * (b.x - a.x) / (b.y - a.y): n += 1
        return n % 2 == 1
    ovs, _, ofs, orig, _, _ = delaunay_2d_cdt(co2, [(vid[e.verts[0]], vid[e.verts[1]]) for e in Bd], [], 0, 1e-6)
    NV = [V[orig[i][0]] if orig[i] else bm.verts.new((ovs[i].x, -2.5, ovs[i].y)) for i in range(len(ovs))]
    for f in ofs:
        c = sum((ovs[k] for k in f), Vector((0, 0))) / 3
        if not inside(c) or (0.93 < c.x < 2.07 and c.y < 2.05): continue
        nf = bm.faces.new([NV[k] for k in f]); nf.material_index = mi; nf.smooth = False; nf.normal_update()
        if nf.normal.y < 0: nf.normal_flip()
        for l in nf.loops: l[uvl].uv = uvof.get(l.vert, (l.vert.co.x, l.vert.co.z))
    bm.to_mesh(me); me.update(); bm.free()
    return len(bad)

def export(objs, path):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'EMPTY', 'MESH'}, use_mesh_modifiers=True,
        apply_scale_options='FBX_SCALE_UNITS', path_mode='COPY', embed_textures=True, bake_anim=False)

def run(rel, B, SPEC, save=True):
    F = B + rel; Dd = os.path.dirname(F) + '/'
    bpy.ops.wm.open_mainfile(filepath=F)
    sc = bpy.context.scene
    for c in bpy.data.collections:   # village_house files keep their collection outside the scene
        if c.name.startswith('COL_SM_') and c.name not in sc.collection.children: sc.collection.children.link(c)
    bpy.context.view_layer.update()
    log = []
    if 'RanchOwnerHouse' in rel: log.append('roh_fix removed %d' % roh_fix())
    if rel.endswith('SM_Ranch.blend'):   # loose bale sat in the gate's swing: move it deeper into the paddock
        hb = bpy.data.objects['SM_RanchProp_HayBale']; hb.data.transform(Matrix.Translation((1.5, 0.6, 0))); log.append('bale moved')
    doors = []
    for s in SPEC[rel]:
        srcs = {o for o, _ in s['parts']}
        cols = bpy.data.objects[s['parts'][0][0]].users_collection
        d, piv = make_door(s, cols); doors.append((s['name'], d, piv))
    for o in list(bpy.data.objects):   # emptied door objects go; leftovers (bakery sign board) stay in the building
        if o.type == 'MESH' and o not in [d for _, d, _ in doors] and len(o.data.vertices) == 0:
            bpy.data.objects.remove(o)
    if 'SM_Bakery_Door' in bpy.data.objects and bpy.data.objects['SM_Bakery_Door'].type == 'MESH' and len(bpy.data.objects['SM_Bakery_Door'].data.vertices):
        bpy.data.objects['SM_Bakery_Door'].name = 'SM_Bakery_SignBoard'; bpy.data.objects['SM_Bakery_SignBoard'].data.name = 'SM_Bakery_SignBoard'
    for n, d, piv in doors:
        old = bpy.data.objects.get(n)
        if old and old != d: old.name = n + '_old'
        d.name = n; d.data.name = n
        log.append('%s pivot (%.3f, %.3f, %.3f) tris %d' % (n, piv.x, piv.y, piv.z, sum(len(p.vertices) - 2 for p in d.data.polygons)))
    if save:
        bpy.ops.wm.save_as_mainfile(filepath=F, relative_remap=True)
        roots = [o for o in bpy.data.objects if o.parent is None and o.type == 'EMPTY']
        for r in roots: export([r] + list(r.children_recursive), Dd + r.name + '.fbx')
        for n, d, piv in doors: export([d], Dd + n + '.fbx')
    return log

def run_all(B):
    import json
    SPEC = json.load(open(B + 'scripts/doors_spec.json'))
    return {rel: run(rel, B, SPEC) for rel in SPEC}
