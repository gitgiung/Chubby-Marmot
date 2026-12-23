# Interior overlap / z-fight / floating check for one building (run in the open Blender window via MCP).
# Splits every mesh (evaluated, modifiers on) into loose parts in root-local space, then reports
#  pen : part A vertices inside closed part B deeper than thr (cross-penetration / stacked parts)
#  zf  : faces lying on another part's face with the SAME facing direction (z-fighting)
#  flt : parts touching nothing (floating)
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
SKIP = ('PrayerFlags',)
MASON = ('GroundWalls', 'UpperWalls', 'FloorSlab', 'RoofSlab', 'CeilingSlab', 'GroundFloor', 'Walls', 'Floor', 'Plinth', 'Rubble', 'Parapet', 'Roof', 'MetalRoof', 'GablePlaster', 'Infill', 'Plaster', 'FieldStone', 'OvenBase')

def parts(col, root):
    dg = bpy.context.evaluated_depsgraph_get()
    inv = root.matrix_world.inverted()
    P = []
    for o in col.all_objects:
        if o.type != 'MESH' or any(s in o.name for s in SKIP): continue
        oe = o.evaluated_get(dg); me = oe.to_mesh()
        bm = bmesh.new(); bm.from_mesh(me); oe.to_mesh_clear()
        bm.transform(inv @ o.matrix_world)
        bm.faces.ensure_lookup_table()
        seen = set()
        for f in bm.faces:
            if f.index in seen: continue
            st = [f]; isl = []; seen.add(f.index)
            while st:
                g = st.pop(); isl.append(g)
                for e in g.edges:
                    for h in e.link_faces:
                        if h.index not in seen: seen.add(h.index); st.append(h)
            vm = {}; vs = []; ps = []
            for g in isl:
                pl = []
                for v in g.verts:
                    if v.index not in vm: vm[v.index] = len(vs); vs.append(v.co.copy())
                    pl.append(vm[v.index])
                ps.append(pl)
            edges = {e for g in isl for e in g.edges}
            closed = all(len(e.link_faces) == 2 for e in edges)
            lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
            hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
            fc = [(g.calc_center_median().copy(), g.normal.copy(), g.calc_area()) for g in isl]
            P.append(dict(obj=o.name.replace(root.name + '_', ''), vs=vs, ps=ps, closed=closed, lo=lo, hi=hi,
                          fc=fc, bvh=BVHTree.FromPolygons(vs, ps)))
        bm.free()
    return P

def _ov(a, b, m=0.0):
    return all(a['lo'][i] - m < b['hi'][i] and b['lo'][i] - m < a['hi'][i] for i in range(3))

def check(colname, thr=0.025, zeps=0.0015, out=None):
    col = bpy.data.collections[colname]
    root = [o for o in col.all_objects if o.parent is None and o.type == 'EMPTY'][0]
    P = parts(col, root)
    pen = []
    for i, A in enumerate(P):
        for j, B in enumerate(P):
            if i == j or not B['closed'] or B['obj'] in MASON or not _ov(A, B, -0.002): continue
            if not A['bvh'].overlap(B['bvh']): continue
            d = 0; pt = None; n = 0
            for v in A['vs']:
                if not all(B['lo'][k] < v[k] < B['hi'][k] for k in range(3)): continue
                loc, nr, _, dist = B['bvh'].find_nearest(v)
                if loc is not None and (v - loc).dot(nr) < -1e-4:
                    n += 1
                    if dist > d: d = dist; pt = v
            if d > thr:
                lo = Vector([max(A['lo'][k], B['lo'][k]) for k in range(3)]); hi = Vector([min(A['hi'][k], B['hi'][k]) for k in range(3)])
                ov = (hi - lo); va = (A['hi'] - A['lo']); vb = (B['hi'] - B['lo'])
                r = (ov.x * ov.y * ov.z) / max(1e-9, min(va.x * va.y * va.z, vb.x * vb.y * vb.z))
                pen.append((A['obj'], i, B['obj'], j, round(d, 3), n, [round(c, 2) for c in pt], round(r, 2)))
    # global bvh for z-fight / floating
    gv = []; gp = []; own = []
    for k, A in enumerate(P):
        o = len(gv); gv += A['vs']; gp += [[x + o for x in p] for p in A['ps']]; own += [k] * len(A['ps'])
    G = BVHTree.FromPolygons(gv, gp)
    zf = {}
    for k, A in enumerate(P):
        for c, nr, ar in A['fc']:
            if ar < 2e-4: continue
            for loc, n2, idx, dist in G.find_nearest_range(c, zeps):
                kk = own[idx]
                if kk != k and n2.dot(nr) > 0.995:
                    key = tuple(sorted((A['obj'], P[kk]['obj'])))
                    zf.setdefault(key, []).append(([round(x, 2) for x in c], round(ar, 4)))
                    break
    flt = []
    for k, A in enumerate(P):
        if A['lo'].z < 0.02: continue
        hit = any(own[b] != k for a, b in A['bvh'].overlap(G))
        if not hit:
            for v in A['vs']:
                if any(own[idx] != k for loc, n2, idx, dist in G.find_nearest_range(v, 0.01)): hit = True; break
        if not hit: flt.append((A['obj'], k, [round(x, 2) for x in (A['lo'] + A['hi']) / 2]))
    zsum = {('/'.join(k)): (len(v), round(sum(a for _, a in v), 3), v[:4]) for k, v in zf.items()}
    return dict(parts=len(P), pen=pen, zf=zsum, flt=flt)
