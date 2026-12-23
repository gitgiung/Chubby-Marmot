# Doorway threshold z-fight fix (12-16): the wall's doorway floor (GroundWalls, z=0.10) lay exactly on the plinth top
# (Rubble, z=0.10) -> flickering stripes under the door. Delete those wall faces; the plinth top below becomes the threshold.
import bpy, bmesh
from mathutils import Vector

def fix_open_file():
    out = {}
    dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
    for w in [o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('GroundWalls')]:
        M = w.matrix_world; R = M.to_3x3(); kill = []
        for p in w.data.polygons:
            c = M @ p.center
            if (R @ p.normal).normalized().z < 0.95 or not (0.09 < c.z < 0.11): continue
            # plinth top within 6mm above or below this face (sampled at the centre and near each corner)? -> coplanar pair
            pts = [c] + [c.lerp(M @ w.data.vertices[i].co, 0.8) for i in p.vertices]
            for q in pts:
                o = q + Vector((0, 0, 0.006)); found = False
                for _ in range(8):
                    h = sc.ray_cast(dg, o, Vector((0, 0, -1)), distance=(o.z - (q.z - 0.006)))
                    if not h[0]: break
                    if h[4] != w and ('Rubble' in h[4].name or 'Plinth' in h[4].name): found = True; break
                    o = h[1] - Vector((0, 0, 0.0002))
                if found: kill.append(p.index); break
        if kill:
            bm = bmesh.new(); bm.from_mesh(w.data); bm.faces.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=[bm.faces[i] for i in kill], context='FACES')
            bm.to_mesh(w.data); bm.free(); w.data.update(); out[w.name] = len(kill)
    return out

def fix_pass2(N=60):
    """dense ray grid over every ground-floor doorway: wall faces still lying on the plinth (within 3mm) go too"""
    dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene; kill = {}
    doors = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith(('_Door', '_Door_L', '_Door_R', '_SideDoor', '_Gate'))]
    for d in doors:
        ws = [d.matrix_world @ Vector(c) for c in d.bound_box]
        if min(v.z for v in ws) > 0.5: continue
        x0, x1, y0, y1 = min(v.x for v in ws) - 0.3, max(v.x for v in ws) + 0.3, min(v.y for v in ws) - 0.7, max(v.y for v in ws) + 0.7
        if max(v.x for v in ws) - min(v.x for v in ws) < max(v.y for v in ws) - min(v.y for v in ws): x0, x1, y0, y1 = min(v.x for v in ws) - 0.7, max(v.x for v in ws) + 0.7, min(v.y for v in ws) - 0.3, max(v.y for v in ws) + 0.3
        for i in range(N + 1):
            for j in range(N + 1):
                o = Vector((x0 + (x1 - x0) * i / N, y0 + (y1 - y0) * j / N, 0.3)); hits = []
                for _ in range(5):
                    h = sc.ray_cast(dg, o, Vector((0, 0, -1)), distance=0.5)
                    if not h[0]: break
                    hits.append(h); o = h[1] - Vector((0, 0, 0.0002))
                for a in range(len(hits) - 1):
                    A, Bh = hits[a], hits[a + 1]
                    if A[4].name.endswith('GroundWalls') and A[2].z > 0.9 and A[1].z - Bh[1].z < 0.003 \
                            and ('Rubble' in Bh[4].name or 'Plinth' in Bh[4].name) and Bh[2].z > 0.9:
                        kill.setdefault(A[4].name, set()).add(A[3])
    out = {}
    for n, idx in kill.items():
        w = bpy.data.objects[n]; bm = bmesh.new(); bm.from_mesh(w.data); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in idx], context='FACES')
        bm.to_mesh(w.data); bm.free(); w.data.update(); out[n] = len(idx)
    return out

def nosing_fix():
    """the wall's rounded doorway edge kept the outer-wall stone texture, stretched into stripes: paint it with the inner plaster"""
    out = {}
    doors = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith(('_Door', '_Door_L', '_Door_R', '_SideDoor', '_Gate'))]
    for w in [o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('GroundWalls')]:
        names = [s.material.name if s.material else '' for s in w.material_slots]
        st = [i for i, n in enumerate(names) if n.startswith('MAT_Rubble')]; pl = [i for i, n in enumerate(names) if n.startswith('MAT_PlasterInner')]
        if not st or not pl: continue
        M = w.matrix_world; R = M.to_3x3(); n = 0
        boxes = []
        for d in doors:
            ws = [d.matrix_world @ Vector(c) for c in d.bound_box]
            if min(v.z for v in ws) > 0.5: continue
            x0, x1, y0, y1 = min(v.x for v in ws) - 0.05, max(v.x for v in ws) + 0.05, min(v.y for v in ws) - 0.7, max(v.y for v in ws) + 0.7
            if max(v.x for v in ws) - min(v.x for v in ws) < max(v.y for v in ws) - min(v.y for v in ws): x0, x1, y0, y1 = min(v.x for v in ws) - 0.7, max(v.x for v in ws) + 0.7, min(v.y for v in ws) - 0.05, max(v.y for v in ws) + 0.05
            boxes.append((x0, x1, y0, y1))
        for f in w.data.polygons:
            if f.material_index not in st: continue
            c = M @ f.center
            if not (0.05 < c.z < 0.115) or (R @ f.normal).normalized().z < 0.25: continue
            if any(x0 < c.x < x1 and y0 < c.y < y1 for x0, x1, y0, y1 in boxes): f.material_index = pl[0]; n += 1
        if n: w.data.update(); out[w.name] = n
    return out

STONE = ('MAT_Rubble', 'MAT_Plinth', 'MAT_FieldStone')
DOOR_SUFFIX = ('_Door', '_Door_L', '_Door_R', '_SideDoor', '_Gate', '_Door_Upper')

def _slot(ob, prefix):
    """index of the first slot whose material starts with prefix; append the scene's material if the object lacks one"""
    for i, s in enumerate(ob.material_slots):
        if s.material and s.material.name.startswith(prefix): return i
    m = next((m for m in bpy.data.materials if m.name.startswith(prefix)), None)
    if m is None: return None
    ob.data.materials.append(m); return len(ob.material_slots) - 1

def _opening(d, dg, sc):
    """door leaf -> (ax wall-normal axis, la along-wall axis, centre, jamb lo/hi along la, head z, floor z)"""
    ws = [d.matrix_world @ Vector(c) for c in d.bound_box]
    lo = Vector([min(v[i] for v in ws) for i in range(3)]); hi = Vector([max(v[i] for v in ws) for i in range(3)])
    ax = 0 if hi.x - lo.x < hi.y - lo.y else 1; la = 1 - ax; c = (lo + hi) / 2
    def cast(o, dr):
        for _ in range(6):
            h = sc.ray_cast(dg, o, dr, distance=2.0)
            if not h[0]: return None
            if not h[4].name.endswith(DOOR_SUFFIX) and 'Trim' not in h[4].name and 'Walls' in h[4].name: return h[1]
            o = h[1] + dr * 0.0005
        return None
    js = {-1: [], 1: []}
    for s in (-1, 1):
        dr = Vector((0, 0, 0)); dr[la] = s
        for z in (0.5, 1.0, 1.5):
            for off in (-0.15, 0.0, 0.15):
                o = c.copy(); o.z = lo.z + z * (hi.z - lo.z) / 2; o[ax] += off
                p = cast(o, dr)
                if p: js[s].append(p[la])
    up = Vector((0, 0, 1)); hz = [p.z for p in (cast(Vector((c.x, c.y, lo.z + 0.2)) + Vector((0, 0, 0)), up),) if p]
    med = lambda a: sorted(a)[len(a) // 2]   # median: a ray slipping through a gap must not widen the opening
    jlo = med(js[-1]) if js[-1] else lo[la] - 0.15; jhi = med(js[1]) if js[1] else hi[la] + 0.15
    return ax, la, c, jlo, jhi, min(max(hz) if hz else 9, hi.z + 0.3), lo.z

def reveal_fix(threshold_mat='MAT_DarkWood'):
    """stone texture showed through the gaps round the door leaf: the wall's doorway reveal (jambs, head, edges) kept the
    outer stone material. Paint every stone face of the reveal with the inner plaster, and the plinth top between the
    jambs (the threshold the door sits over) with wood."""
    dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene; out = {}
    doors = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith(DOOR_SUFFIX)]
    walls = [o for o in bpy.data.objects if o.type == 'MESH' and 'Walls' in o.name]
    plinths = [o for o in bpy.data.objects if o.type == 'MESH' and ('Rubble' in o.name or 'Plinth' in o.name)]
    for d in doors:
        ax, la, c, jlo, jhi, hz, fz = _opening(d, dg, sc)
        a0, a1 = 9, -9
        for w in walls:
            M = w.matrix_world; R = M.to_3x3()
            st = [i for i, s in enumerate(w.material_slots) if s.material and s.material.name.startswith(STONE)]
            pl = None; n = 0
            for p in w.data.polygons:
                q = M @ p.center; nn = (R @ p.normal).normalized()
                if abs(nn[ax]) > 0.7 or abs(q[ax] - c[ax]) > 0.6: continue
                if not (jlo - 0.03 < q[la] < jhi + 0.03 and fz - 0.08 < q.z < hz + 0.04): continue
                # jamb faces look into the opening, head faces look down, sill edges look up
                inward = nn[la] * (c[la] - q[la]) > 0 or nn.z < -0.2 or nn.z > 0.2
                if not inward: continue
                if abs(nn[la]) > 0.7: a0 = min(a0, q[ax]); a1 = max(a1, q[ax])   # jamb faces give the wall depth
                if p.material_index not in st: continue
                if pl is None: pl = _slot(w, 'MAT_PlasterInner')
                if pl is None: break
                p.material_index = pl; n += 1
            if n: w.data.update(); out[w.name] = out.get(w.name, 0) + n
        if a0 > a1: continue
        # threshold: cut the plinth top at the jamb and wall-face planes, paint the piece inside the opening
        for pobj in plinths:
            Mi = pobj.matrix_world.inverted(); M = pobj.matrix_world
            bm = bmesh.new(); bm.from_mesh(pobj.data)
            for axis, val in ((la, jlo), (la, jhi), (ax, a0 - 0.01), (ax, a1 + 0.01)):
                co = Vector((0, 0, 0)); co[axis] = val; no = Vector((0, 0, 0)); no[axis] = 1
                co_l = Mi @ co; no_l = (Mi.to_3x3() @ no).normalized()
                geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
                bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co_l, plane_no=no_l, dist=0.0005)
            wd = None; n = 0
            for f in bm.faces:
                q = M @ f.calc_center_median(); nz = (M.to_3x3() @ f.normal).normalized().z
                if nz > 0.25 and jlo < q[la] < jhi and a0 - 0.01 < q[ax] < a1 + 0.01 and fz - 0.08 < q.z < fz + 0.03:
                    if wd is None: wd = _slot(pobj, threshold_mat)
                    if wd is None: break
                    f.material_index = wd; n += 1
            bm.to_mesh(pobj.data); bm.free(); pobj.data.update()
            if n: out[pobj.name] = out.get(pobj.name, 0) + n
    return out

INNER_FIX = ('MAT_Rubble', 'MAT_Plinth', 'MAT_FieldStone', 'MAT_Plank', 'MAT_Plaster')   # MAT_Plaster = outer plaster (exact name)

def inner_reveal_fix(threshold_mat='MAT_DarkWood'):
    """12-16: with the wood lining gone (interior_trim) the room-side half of each doorway shows. Paint that half's
    jambs/head in inner plaster (outer plaster, planks or stone showed there) and its floor (plinth top) in wood."""
    dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene; out = {}
    roots = [o for o in bpy.data.objects if o.parent is None and o.type == 'EMPTY']
    for d in [o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith(DOOR_SUFFIX) and not o.name.endswith('_Gate')]:
        root = max((r for r in roots if d.name.startswith(r.name)), key=lambda r: len(r.name), default=None)
        if root is None: continue
        ax, la, c, jlo, jhi, hz, fz = _opening(d, dg, sc)
        # a jamb ray can slip out past a building corner (fruit shop): keep the jambs within 8cm of the leaf
        ws = [d.matrix_world @ Vector(k) for k in d.bound_box]
        jlo = max(jlo, min(v[la] for v in ws) - 0.08); jhi = min(jhi, max(v[la] for v in ws) + 0.08)
        sg = 1 if root.matrix_world.translation[ax] > c[ax] else -1
        # inner wall face: ray from the room back toward the wall, just beside the opening
        a_in = None
        for s in (1, -1):
            o = c.copy(); o[ax] += sg * 1.5; o[la] = (jhi + 0.25) if s > 0 else (jlo - 0.25); o.z = fz + 1.0
            dr = Vector((0, 0, 0)); dr[ax] = -sg
            h = sc.ray_cast(dg, o, dr, distance=1.6)
            if h[0]: a_in = h[1][ax] if a_in is None else (max(a_in, h[1][ax]) if sg > 0 else min(a_in, h[1][ax]))
        if a_in is None: continue
        room = lambda q: (q[ax] - c[ax]) * sg > -0.005 and (a_in - q[ax]) * sg > -0.015
        objs = [o for o in root.children_recursive if o.type == 'MESH' and 'Trim' not in o.name]
        for ob in objs:
            M = ob.matrix_world; R = M.to_3x3(); Mi = M.inverted()
            names = [s.material.name.split('.')[0] if s.material else '' for s in ob.material_slots]
            bad = [i for i, n in enumerate(names) if n in INNER_FIX]
            if not bad: continue
            bm = bmesh.new(); bm.from_mesh(ob.data)
            # cut at the inner wall face so the floor/jamb strip inside the room-side reveal becomes its own faces
            for axis, val in ((ax, a_in + sg * 0.002), (ax, c[ax]), (la, jlo), (la, jhi)):
                co = Vector((0, 0, 0)); co[axis] = val; no = Vector((0, 0, 0)); no[axis] = 1
                def ov(f):   # face bbox overlaps the doorway box
                    P = [M @ v.co for v in f.verts]
                    return (min(p[ax] for p in P) < c[ax] + 0.8 and max(p[ax] for p in P) > c[ax] - 0.8 and min(p[la] for p in P) < jhi + 0.4
                            and max(p[la] for p in P) > jlo - 0.4 and min(p.z for p in P) < hz + 0.3 and max(p.z for p in P) > fz - 0.3)
                near = [f for f in bm.faces if f.material_index in bad and ov(f)]
                if not near: continue
                g = set(near); [g.update(f.edges) or g.update(f.verts) for f in near]
                bmesh.ops.bisect_plane(bm, geom=list(g), plane_co=Mi @ co, plane_no=(Mi.to_3x3() @ no).normalized(), dist=0.0005)
            pl = wd = None; n = 0
            for f in bm.faces:
                if f.material_index not in bad: continue
                q = M @ f.calc_center_median(); nn = (R @ f.normal).normalized()
                if abs(nn[ax]) > 0.7 or not room(q): continue
                if not (jlo - 0.03 < q[la] < jhi + 0.03 and fz - 0.08 < q.z < hz + 0.04): continue
                if nn.z > 0.25 and q.z < fz + 0.03:           # floor of the doorway -> wood threshold
                    if wd is None: wd = _slot(ob, threshold_mat)
                    f.material_index = wd; n += 1
                elif nn[la] * (c[la] - q[la]) > 0 or nn.z < -0.2 or nn.z > 0.2:   # jambs look in, head looks down
                    if pl is None: pl = _slot(ob, 'MAT_PlasterInner')
                    f.material_index = pl; n += 1
            bm.to_mesh(ob.data); bm.free(); ob.data.update()
            if n: out[ob.name] = out.get(ob.name, 0) + n
    return out
