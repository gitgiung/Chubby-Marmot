# 12-16 user: the ranch pull handle (bar + 3 standoff blocks, fused by handle_fix) showed kinks and grooves where the
# pieces met. Replace it with one bent bar: a C-shaped round tube (filleted corners) swept from the leaf, out, along,
# back into the leaf. Same footprint as the old bar (centre x, top/bottom, front depth); the middle standoff is dropped.
# Run in SM_Ranch.blend after handle_fix.run (it takes the fused DarkWood handle as the size guide).
import bpy, bmesh, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

R_TUBE, R_BEND, EMBED, SEG = 0.022, 0.04, 0.01, 8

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

def rebuild(o, log):
    names = [s.material.name if s.material else '' for s in o.material_slots]
    dk = next(i for i, n in enumerate(names) if n.startswith('MAT_DarkWood'))
    bm = bmesh.new(); bm.from_mesh(o.data)
    hand = [g for g in _faceparts(bm) if g[0].material_index == dk]
    assert len(hand) == 1, (o.name, len(hand))
    P = [v.co.copy() for f in hand[0] for v in f.verts]
    lo = Vector([min(p[i] for p in P) for i in range(3)]); hi = Vector([max(p[i] for p in P) for i in range(3)])
    s = -1 if (lo.y + hi.y) < 0 else 1                       # leaf normal is local y
    xc = (lo.x + hi.x) / 2
    yf = (lo.y if s < 0 else hi.y) - s * R_TUBE              # bar centre depth (front face kept)
    z0, z1 = lo.z + R_TUBE + 0.003, hi.z - R_TUBE - 0.003
    bmesh.ops.delete(bm, geom=list({v for f in hand[0] for v in f.verts}), context='VERTS')
    bm.verts.ensure_lookup_table(); bm.verts.index_update()
    bvh = BVHTree.FromPolygons([v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces])
    yd = []
    for z in (z0, z1):
        for dx in (-R_TUBE, 0, R_TUBE):
            h = bvh.ray_cast(Vector((xc + dx, yf, z)), Vector((0, -s, 0)), 0.3)
            yd.append(h[0].y)
    yd = max(yd) if s < 0 else min(yd)                       # deepest leaf point under the legs
    u_end = yd - s * EMBED
    # path in (y, z): leg out of the leaf, filleted corner, bar, corner, leg back in
    pts = [(u_end, z0)]
    c0 = (yf - s * R_BEND, z0 + R_BEND); c1 = (yf - s * R_BEND, z1 - R_BEND)
    for k in range(SEG + 1):
        a = math.pi / 2 * k / SEG; pts.append((c0[0] + R_BEND * s * math.sin(a), c0[1] - R_BEND * math.cos(a)))
    for k in range(SEG + 1):
        a = math.pi / 2 * k / SEG; pts.append((c1[0] + R_BEND * s * math.cos(a), c1[1] + R_BEND * math.sin(a)))
    pts.append((u_end, z1))
    cu = bpy.data.curves.new('_pull', 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for p, (u, z) in zip(sp.points, pts): p.co = (xc, u, z, 1)
    cu.bevel_mode = 'ROUND'; cu.bevel_depth = R_TUBE; cu.bevel_resolution = 2; cu.use_fill_caps = True
    co = bpy.data.objects.new('_pull', cu); bpy.context.scene.collection.objects.link(co)
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(co.evaluated_get(dg), depsgraph=dg)
    bpy.data.objects.remove(co); bpy.data.curves.remove(cu)
    b2 = bmesh.new(); b2.from_mesh(me); bpy.data.meshes.remove(me)
    bmesh.ops.remove_doubles(b2, verts=b2.verts, dist=1e-5)
    uvs = bm.loops.layers.uv.active
    vm = {v: bm.verts.new(v.co) for v in b2.verts}; n = 0
    for f in b2.faces:
        nf = bm.faces.new([vm[v] for v in f.verts]); nf.material_index = dk; nf.smooth = True; n += 1
    b2.free(); bm.normal_update()
    if uvs:   # metric box projection, ~scale of the DarkWood knob UVs
        for f in [f for f in bm.faces if f.material_index == dk]:
            ax = max(range(3), key=lambda k: abs(f.normal[k])); u, v = [k for k in range(3) if k != ax]
            for l in f.loops: l[uvs].uv = (l.vert.co[u] / 1.2, l.vert.co[v] / 1.2)
    bm.to_mesh(o.data); bm.free(); o.data.update()
    log.append('%s: pull rebuilt, %d faces, leaf at y=%.3f' % (o.name, n, yd))

def run(names=('SM_Ranch_Door_L', 'SM_Ranch_Door_R')):
    log = []
    for nm in names: rebuild(bpy.data.objects[nm], log)
    return log
