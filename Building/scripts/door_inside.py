# 12-16 user: "the doors look different (lower quality) inside vs outside". The leaves carried their battens, Z brace
# and handle on the outside face only; from inside a door was a bare plank slab. Mirror every non-slab part (battens,
# braces, handle) through the slab's mid plane so the inside face gets the same build-up (a ledged door has battens on
# both faces here; the inside handle matches the outside one). Gates (open frames, same both sides) are skipped.
# Run after handle_mat.run. Then swing-check with check().
import bpy, bmesh, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

def _faceparts(bm):
    seen = set(); out = []
    for f0 in bm.faces:
        if f0 in seen: continue
        st = [f0]; seen.add(f0); g = []
        while st:
            f = st.pop(); g.append(f)
            for e in f.edges:
                for g2 in e.link_faces:
                    if g2 not in seen: seen.add(g2); st.append(g2)
        out.append(g)
    return out

def mirror(o, log):
    if o.get('inside_mirrored'): log.append('%s: already done' % o.name); return
    ax = min(range(3), key=lambda k: o.dimensions[k])
    bm = bmesh.new(); bm.from_mesh(o.data); uv = bm.loops.layers.uv.active
    parts = _faceparts(bm)
    area = [sum(f.calc_area() for f in g) for g in parts]
    slab = parts[area.index(max(area))]
    sv = [v.co[ax] for f in slab for v in f.verts]; mid = (min(sv) + max(sv)) / 2
    n = 0
    for g in parts:
        if g is slab: continue
        vm = {}
        for f in g:
            for v in f.verts:
                if v not in vm:
                    c = v.co.copy(); c[ax] = 2 * mid - c[ax]; vm[v] = bm.verts.new(c)
        for f in g:
            nf = bm.faces.new([vm[v] for v in reversed(f.verts)])   # reversed: mirroring flips winding
            nf.material_index = f.material_index; nf.smooth = f.smooth
            if uv:
                for l, l0 in zip(nf.loops, reversed(f.loops)): l[uv].uv = l0[uv].uv
        n += 1
    bm.normal_update(); bm.to_mesh(o.data); bm.free(); o.data.update(); o['inside_mirrored'] = 1
    log.append('%s: %d parts mirrored inside (tris %d)' % (o.name, n, sum(len(p.vertices) - 2 for p in o.data.polygons)))

def check(log):
    """swing every leaf -90..+90 (5 deg) about its origin; clashes with the rest of its building"""
    dg = bpy.context.evaluated_depsgraph_get()
    doors = [o for o in bpy.data.objects if o.type == 'MESH' and ('_Door' in o.name or o.name.endswith('_SideDoor') or o.name.endswith('_Gate'))]
    rest = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o in doors or o.hide_render: continue
        me = o.evaluated_get(dg).to_mesh(); me.calc_loop_triangles()
        rest.append(BVHTree.FromPolygons([o.matrix_world @ v.co for v in me.vertices], [t.vertices for t in me.loop_triangles]))
        o.evaluated_get(dg).to_mesh_clear()
    for d in doors:
        me = d.evaluated_get(dg).to_mesh(); me.calc_loop_triangles()
        co = [v.co.copy() for v in me.vertices]; tris = [tuple(t.vertices) for t in me.loop_triangles]
        d.evaluated_get(dg).to_mesh_clear()
        bad = []
        for a in range(-90, 91, 5):
            M = d.matrix_world @ Matrix.Rotation(math.radians(a), 4, 'Z')
            t = BVHTree.FromPolygons([M @ v for v in co], tris)
            if any(t.overlap(r) for r in rest): bad.append(a)
        log.append('%s swing clash at %s' % (d.name, bad or 'none'))

def run():
    log = []
    for o in list(bpy.data.objects):
        if o.type == 'MESH' and ('_Door' in o.name or o.name.endswith('_SideDoor')): mirror(o, log)
    return log
