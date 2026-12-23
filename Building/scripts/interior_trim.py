# Interior architectural trim for the village buildings (run inside the open Blender window via MCP).
# Adds per building one object <root>_InteriorTrim (DarkWood + Beam): baseboards, inner window/door reveal linings,
# inner casings, window stools + aprons, wall plates under the ceiling beam ends.  Also re-materials the ceiling
# (slab underside inside rooms) with a willow-stick "talu" texture.  Re-runnable: old trim is replaced.
# No furniture.  Geometry is found by ray casts against the walls, so it follows each building's own layout.
import bpy, bmesh, math, os
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

ROOMS = {   # root -> [(label, probe point in root-local coords)]
    'SM_VillageHouse_Flat_PA': [('G', (1.0, -0.5, 1.0)), ('U', (1.0, -0.5, 4.0))],
    'SM_VillageHouse_Gable_PA': [('G', (1.0, -0.5, 1.0)), ('U', (1.0, -0.5, 4.0))],
    'SM_Bakery': [('G', (1.0, -0.5, 1.0)), ('U', (1.0, -0.5, 4.0))],
    'SM_Ranch': [('G', (0.0, -0.5, 1.0)), ('U', (0.0, -0.5, 4.0))],
    'SM_RanchOwnerHouse_PA': [('G', (0.0, 0.0, 1.0)), ('U', (0.0, 1.0, 4.0))],
    'SM_FruitShop': [('G', (0.0, 0.0, 1.5))],
    'SM_VegetableShop': [('G', (0.0, 0.0, 1.5))],
}
STEP = 0.03
CW, CP, HP = 0.085, 0.035, 0.045     # casing width, side casing proud, head casing proud
BBH, BBP = 0.13, 0.024               # baseboard height / proud
EMB = 0.02                           # embed into wall / floor (hides PA wall jitter)
STP = 0.07                           # window stool proud

def is_struct(o):
    n = o.name
    return n.endswith('Walls') or any(k in n for k in ('FloorSlab', 'RoofSlab', 'CeilingSlab', 'GroundFloor')) or n.endswith('_Floor')

def bvh_of(objs):
    dg = bpy.context.evaluated_depsgraph_get(); V = []; P = []
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh(); M = o.matrix_world; k = len(V)
        me.calc_loop_triangles(); V += [M @ v.co for v in me.vertices]; P += [[k + i for i in t.vertices] for t in me.loop_triangles]
        e.to_mesh_clear()
    return BVHTree.FromPolygons(V, P) if P else None

def rc(T, o, d, dist=50.0):
    h = T.ray_cast(Vector(o), Vector(d).normalized(), dist)
    return h[3] if h[0] is not None else None

def median(a):
    a = sorted(a); return a[len(a) // 2] if a else None

class Wall:
    """u along t, depth d into the wall (-n), z up. origin on the inner face plane at u=0."""
    def __init__(s, O, t, n, L):
        s.O, s.t, s.n, s.L = Vector(O), Vector(t), Vector(n), L
    def P(s, u, d, z):
        return s.O + s.t * u - s.n * d + Vector((0, 0, z - s.O.z))

def room_walls(WB, SB, P):
    P = Vector(P)
    fl = rc(SB, P, (0, 0, -1)); ce = rc(SB, P, (0, 0, 1))
    zf = P.z - fl; zc = P.z + ce
    P = Vector((P.x, P.y, zf + 0.3))      # below window sills; try side offsets to dodge door openings
    def hit(d):
        lat = Vector((-d[1], d[0], 0))
        for off in (0, 0.7, -0.7, 1.4, -1.4):
            h = rc(WB, P + lat * off, d)
            if h is not None: return h
    hx0 = hit((-1, 0, 0)); hx1 = hit((1, 0, 0)); hy0 = hit((0, -1, 0)); hy1 = hit((0, 1, 0))
    x0, x1, y0, y1 = P.x - hx0, P.x + hx1, P.y - hy0, P.y + hy1
    zs = zf + 0.08
    def face(axis, c, sgn, a0, a1):   # median face position along axis, sampled at baseboard height
        hs = []
        for i in range(1, 40):
            a = a0 + (a1 - a0) * i / 40
            o = Vector((a, c, zs)) if axis == 'y' else Vector((c, a, zs))
            d = Vector((0, sgn, 0)) if axis == 'y' else Vector((sgn, 0, 0))
            h = rc(WB, o, d, 3.0)
            if h is not None: hs.append((o + d * h)[1 if axis == 'y' else 0])
        return median(hs)
    y0 = face('y', P.y, -1, x0 + 0.2, x1 - 0.2) or y0; y1 = face('y', P.y, 1, x0 + 0.2, x1 - 0.2) or y1
    x0 = face('x', P.x, -1, y0 + 0.2, y1 - 0.2) or x0; x1 = face('x', P.x, 1, y0 + 0.2, y1 - 0.2) or x1
    W = {   # front (y0, faces +y), back, left, right; long walls (x direction) own the corners
        'F': Wall((x0, y0, zf), (1, 0, 0), (0, 1, 0), x1 - x0), 'B': Wall((x1, y1, zf), (-1, 0, 0), (0, -1, 0), x1 - x0),
        'L': Wall((x0, y1, zf), (0, -1, 0), (1, 0, 0), y1 - y0), 'R': Wall((x1, y0, zf), (0, 1, 0), (-1, 0, 0), y1 - y0)}
    return W, zf, zc, (x0, x1, y0, y1)

def openings(WB, w, zf, zc):
    nu = int(w.L / STEP); nz = int((zc - zf) / STEP); g = {}
    for i in range(nu):
        for j in range(nz):
            u = (i + .5) * STEP; z = zf + (j + .5) * STEP
            h = rc(WB, w.P(u, -0.3, z), -w.n, 1.0)
            g[i, j] = (h is None or h > 0.5)
    seen = set(); out = []
    for k, v in g.items():
        if not v or k in seen: continue
        st = [k]; seen.add(k); comp = []
        while st:
            a = st.pop(); comp.append(a)
            for b in ((a[0]+1, a[1]), (a[0]-1, a[1]), (a[0], a[1]+1), (a[0], a[1]-1)):
                if g.get(b) and b not in seen: seen.add(b); st.append(b)
        i0 = min(c[0] for c in comp); i1 = max(c[0] for c in comp); j0 = min(c[1] for c in comp); j1 = max(c[1] for c in comp)
        if (i1 - i0 + 1) * STEP < 0.2 or (j1 - j0 + 1) * STEP < 0.2: continue
        if len(comp) < 0.6 * (i1 - i0 + 1) * (j1 - j0 + 1): continue      # not a rectangle-ish hole: skip
        out.append(dict(u0=i0 * STEP, u1=(i1 + 1) * STEP, z0=zf + j0 * STEP, z1=zf + (j1 + 1) * STEP,
                        corner=(i0 == 0 or i1 == nu - 1), top=(j1 == nz - 1), floor=(j0 * STEP < 0.3)))
    return out

def reveal(WB, FB, w, op, zf):
    """measure jamb surfaces (u or z of the reveal) and frame depth for one opening"""
    uc = (op['u0'] + op['u1']) / 2; zc = (op['z0'] + op['z1']) / 2
    # wall thickness: depth where the jamb stops answering
    thick = 0.0
    for k in range(1, 60):
        d = k * 0.02
        if rc(WB, w.P(uc, d, zc), -w.t, 3.0) is None and rc(WB, w.P(uc, d, zc), w.t, 3.0) is None: break
        thick = d
    # frame/door/glass depth: first non-wall hit just inside each edge
    hits = []
    for (u, z) in ((op['u0'] + .04, zc), (op['u1'] - .04, zc), (uc, op['z1'] - .04), (uc, op['z0'] + .04), (uc, zc)):
        h = rc(FB, w.P(u, -0.3, z), -w.n, 2.0) if FB else None
        if h is not None: hits.append(h - 0.3)
    dfr = min([thick] + [h for h in hits if h > 0.0])
    S = {}
    depths = [d for d in (0.02, 0.06, 0.1, 0.15, 0.2, 0.27, 0.35, 0.45, 0.55) if d < dfr - 0.01] or [0.02]
    for side, dirv, axis in (('L', -w.t, 'u'), ('R', w.t, 'u'), ('T', Vector((0, 0, 1)), 'z'), ('S', Vector((0, 0, -1)), 'z')):
        vals = []
        for d in depths:
            for f in (0.2, 0.5, 0.8):
                if axis == 'u': o = w.P(uc, d, op['z0'] + (op['z1'] - op['z0']) * f)
                else: o = w.P(op['u0'] + (op['u1'] - op['u0']) * f, d, zc)
                h = rc(WB, o, dirv, 4.0)
                if h is None: continue
                p = o + dirv * h
                vals.append((p - w.O).dot(w.t) if axis == 'u' else p.z)
        S[side] = (min(vals), max(vals)) if vals else None
    return dfr, thick, S

BOX = []   # (8 world points, mat index, tag)
WB_ = None
RING = []  # (world verts, quads, mat index): one closed window frame each
def box(w, u0, u1, d0, d1, z0, z1, m, tag):
    if u1 - u0 < 0.01 or d1 - d0 < 0.005 or z1 - z0 < 0.01: return
    BOX.append(([w.P(u, d, z) for (u, d, z) in ((u0,d0,z0),(u1,d0,z0),(u1,d1,z0),(u0,d1,z0),(u0,d0,z1),(u1,d0,z1),(u1,d1,z1),(u0,d1,z1))], m, tag, (w, u0, u1, d0, d1, z0, z1)))

def trim_opening(w, op, dfr, S, zf, log, tz=None):
    win = not op['floor']
    # doors (12-16): no wood lining/casing; the deep plaster reveal (threshold_fix.reveal_fix) and the building's own frame
    # around the leaf read as one doorway. A wood tunnel left the leaf looking detached and the casing outlined on the wall.
    if not win:
        # wood threshold board over the doorway floor, room face to the door: covers the wall's rounded floor edge
        # (stretched texture, near-coplanar with the plinth top) and the jamb-foot corners. Top stays under the leaf.
        if S['L'] and S['R'] and tz is not None:
            box(w, min(S['L'][0], op['u0']) - 0.01, max(S['R'][1], op['u1']) + 0.01, -0.015, dfr + 0.015, zf - EMB, min(max(tz, zf) + 0.006, op.get('tmax') or 9), 0, 'thr')
        return None
    L, R, T, Sb = S['L'], S['R'], S['T'], S['S']
    if not (L and R and T): log.append('skip opening (open side) %s' % str({k: round(v, 2) for k, v in op.items() if k[0] in 'uz'})); return None
    # windows (12-16, user): keep a wood inner frame, but as ONE closed piece -- a square "donut" swept round the opening
    # (lining from the window frame to the room face + casing on the wall), mitred corners sharing vertices, so no
    # seams/gaps between lining, casing and head can show the wall. Lining face sits just inside the jamb's most
    # protruding point (wall never pokes through), its back end butts the building's own window frame.
    zi0 = (Sb[1] + 0.005) if Sb else op['z0']
    ui0, ui1, zi1 = L[1] + 0.005, R[0] - 0.005, T[0] - 0.005
    off = {'L': ui0 - (L[0] - EMB), 'R': (R[1] + EMB) - ui1, 'T': (T[1] + EMB) - zi1, 'B': (zi0 - (Sb[0] - EMB)) if Sb else 0.03}
    de = max(dfr, EMB + 0.01); LIP = 0.03
    # stop bead (lip) at the back covers the gap between the building's frame and the lining
    def prof(o): return [(-LIP, de), (-LIP, de - 0.025), (0.0, de - 0.025), (0.0, -CP), (o - EMB + CW, -CP), (o - EMB + CW, EMB), (o, EMB), (o, de)]
    NP = 8
    corners = ((ui0, zi0, -1, -1, 'L', 'B'), (ui1, zi0, 1, -1, 'R', 'B'), (ui1, zi1, 1, 1, 'R', 'T'), (ui0, zi1, -1, 1, 'L', 'T'))
    V = []
    for ci, (uc, zc_, su, sz, ks, kz) in enumerate(corners):
        # the reveal's rounded inner corners bulge past the straight jambs: chamfer the lining corner to clear them
        c = 0.01
        for d in [x for x in (0.03, 0.08, 0.14, 0.2, 0.27, 0.35, 0.45) if x < de - 0.03] or [0.02]:
            for ang in (20, 35, 45, 55, 70):
                r = math.radians(ang); dx, dy = math.cos(r), math.sin(r)
                o = w.P(uc - su * 0.18 * dx, d, zc_ - sz * 0.18 * dy); dv = -w.t * (-su) * dx + Vector((0, 0, sz * dy))
                h = rc(WB_, o, dv, 0.3)
                if h is None: continue
                q = o + dv.normalized() * h; qx = -su * ((q - w.O).dot(w.t) - uc); qz = -sz * (q.z - zc_)
                if qx > -0.03 and qz > -0.03: c = max(c, qx + qz + 0.008)
        c = min(c, 0.12)
        pu, pz = prof(off[ks]), prof(off[kz])
        for k in range(NP):
            ou, d = pu[k]; oz = pz[k][0]
            if ou <= 0 and oz <= 0:
                V.append(w.P(uc + su * (ou - c), d, zc_ + sz * oz)); V.append(w.P(uc + su * ou, d, zc_ + sz * (oz - c)))
            else:
                q = w.P(uc + su * ou, d, zc_ + sz * oz); V.append(q); V.append(q.copy())
    # path round the ring: corner0 A, corner0 B? -> order so we walk the octagon: for each corner emit (first, second)
    # first = point on the side arriving from the previous corner, second = leaving to the next one
    seq = []
    for ci, (uc, zc_, su, sz, ks, kz) in enumerate(corners):
        A = [ci * 2 * NP + 2 * k for k in range(NP)]; B = [ci * 2 * NP + 2 * k + 1 for k in range(NP)]
        # corner0 BL: arrive along left side (B: on vertical edge), leave along bottom (A); BR: arrive bottom(A), leave right(B)
        seq += [B, A] if ci in (0, 2) else [A, B]
    F = []
    for i in range(len(seq)):
        P0, P1 = seq[i], seq[(i + 1) % len(seq)]
        for k in range(NP):
            F.append((P0[k], P1[k], P1[(k + 1) % NP], P0[(k + 1) % NP]))
    RING.append((V, F, 0))
    return (ui0 - (off['L'] - EMB + CW), ui1 + (off['R'] - EMB + CW), op['z0'], zi1 + off['T'] - EMB + CW)

INNER_FIX = ('MAT_Rubble', 'MAT_Plinth', 'MAT_FieldStone', 'MAT_Plank', 'MAT_Plaster')   # MAT_Plaster = outer plaster (exact name)

def _slot(ob, prefix):
    for i, s in enumerate(ob.material_slots):
        if s.material and s.material.name.startswith(prefix): return i
    m = next((m for m in bpy.data.materials if m.name.startswith(prefix)), None)
    if m is None: return None
    ob.data.materials.append(m); return len(ob.material_slots) - 1

def paint_reveal(objs, w, op, S, dfr):
    """window reveal on the room side of the frame -> inner plaster (ground floors showed the outer stone there).
    Faces are cut just behind the frame's room face so the outside half keeps its material."""
    L, R, T, Sb = S['L'], S['R'], S['T'], S['S']
    u0 = (L[0] if L else op['u0']) - 0.06; u1 = (R[1] if R else op['u1']) + 0.06
    z0 = (Sb[0] if Sb else op['z0']) - 0.06; z1 = (T[1] if T else op['z1']) + 0.06
    dcut = dfr + 0.02; n = 0
    loc = lambda p: ((p - w.O).dot(w.t), -(p - w.O).dot(w.n), p.z)
    for ob in objs:
        names = [s.material.name.split('.')[0] if s.material else '' for s in ob.material_slots]
        bad = [i for i, nm in enumerate(names) if nm in INNER_FIX]
        if not bad: continue
        M = ob.matrix_world; R3 = M.to_3x3(); Mi = M.inverted()
        bm = bmesh.new(); bm.from_mesh(ob.data)
        def ov(f):
            P = [loc(M @ v.co) for v in f.verts]
            return (min(p[0] for p in P) < u1 and max(p[0] for p in P) > u0 and min(p[2] for p in P) < z1 and max(p[2] for p in P) > z0
                    and min(p[1] for p in P) < dcut + 0.3 and max(p[1] for p in P) > -0.1)
        near = [f for f in bm.faces if f.material_index in bad and ov(f)]
        if not near: bm.free(); continue
        g = set(near); [g.update(f.edges) or g.update(f.verts) for f in near]
        bmesh.ops.bisect_plane(bm, geom=list(g), plane_co=Mi @ w.P(0, dcut, w.O.z), plane_no=(Mi.to_3x3() @ w.n).normalized(), dist=0.0005)
        pl = None; k = 0
        for f in bm.faces:
            if f.material_index not in bad: continue
            q = loc(M @ f.calc_center_median()); nn = (R3 @ f.normal).normalized()
            if abs(nn.dot(w.n)) > 0.9 or not (u0 < q[0] < u1 and z0 < q[2] < z1 and -0.04 < q[1] < dcut): continue
            if pl is None: pl = _slot(ob, 'MAT_PlasterInner')
            if pl is None: break
            f.material_index = pl; k += 1
        bm.to_mesh(ob.data); bm.free(); ob.data.update(); n += k
    return n

def subtract(iv, cuts):
    out = [iv]
    for c0, c1 in cuts:
        nxt = []
        for a, b in out:
            if c1 <= a or c0 >= b: nxt.append((a, b))
            else:
                if c0 > a: nxt.append((a, c0))
                if c1 < b: nxt.append((c1, b))
        out = nxt
    return [(a, b) for a, b in out if b - a > 0.08]

def beams_of(objs, zc, rect):
    dg = bpy.context.evaluated_depsgraph_get(); out = []
    x0, x1, y0, y1 = rect
    for o in objs:
        me = o.data; bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); M = o.matrix_world
        seen = set()
        for v in bm.verts:
            if v.index in seen: continue
            st = [v]; seen.add(v.index); pts = []
            while st:
                a = st.pop(); pts.append(M @ a.co)
                for e in a.link_edges:
                    b = e.other_vert(a)
                    if b.index not in seen: seen.add(b.index); st.append(b)
            mn = [min(p[i] for p in pts) for i in range(3)]; mx = [max(p[i] for p in pts) for i in range(3)]
            ex = [mx[i] - mn[i] for i in range(3)]
            if abs(mx[2] - zc) > 0.08 or ex[2] > 0.4: continue
            cx, cy = (mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2
            if not (x0 < cx < x1 and y0 < cy < y1): continue
            if ex[0] > 0.8 * (x1 - x0) and ex[1] < 0.4: out.append(('x', mn[2]))
            elif ex[1] > 0.8 * (y1 - y0) and ex[0] < 0.4: out.append(('y', mn[2]))
        bm.free()
    return out

def talu_image(texdir):
    path = os.path.join(texdir, 'T_PA_CeilingSticks_BC.png')
    im = bpy.data.images.get('T_PA_CeilingSticks_BC.png')
    if im: bpy.data.images.remove(im)
    import random; rnd = random.Random(7); N = 256; K = 8; px = [0.0] * (N * N * 4)
    base = [(0.80, 0.66, 0.46), (0.74, 0.60, 0.42), (0.83, 0.70, 0.50), (0.70, 0.56, 0.38)]
    rows = [rnd.choice(base) for _ in range(K)]; ph = [rnd.random() * 6.28 for _ in range(K)]
    for y in range(N):
        k = y * K // N; f = (y % (N // K)) / (N // K)
        sh = math.sin(math.pi * f) ** 0.6                    # round stick profile
        for x in range(N):
            knot = 0.06 * math.sin(2 * math.pi * x / N * 3 + ph[k]) + 0.04 * math.sin(2 * math.pi * x / N * 7 + ph[k] * 2)
            c = rows[k]; v = 0.55 + 0.45 * sh + knot * sh
            if f < 0.06 or f > 0.94: v = 0.35                 # dark gap between sticks
            i = (y * N + x) * 4
            px[i:i + 4] = [min(1, c[0] * v), min(1, c[1] * v), min(1, c[2] * v), 1.0]
    im = bpy.data.images.new('T_PA_CeilingSticks_BC.png', N, N); im.pixels = px
    im.filepath_raw = path; im.file_format = 'PNG'; im.save()
    im.source = 'FILE'; im.filepath = path; im.reload()
    return im

def ceiling_mat(root_objs, texdir):
    name = 'MAT_CeilingSticks'
    m = bpy.data.materials.get(name)
    if m: return m
    src = next((o.active_material for o in root_objs if o.active_material and o.active_material.name.startswith('MAT_Floor')), None) \
        or next(mm for o in root_objs for mm in [s.material for s in o.material_slots] if mm and mm.name.startswith('MAT_DarkWood'))
    m = src.copy(); m.name = name
    tex = next(n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE'); tex.image = talu_image(texdir)
    return m

def build(root, log):
    old = bpy.data.objects.get(root.name + '_InteriorTrim')
    if old: me0 = old.data; bpy.data.objects.remove(old); bpy.data.meshes.remove(me0)
    objs = [o for o in root.children_recursive if o.type == 'MESH']
    walls = [o for o in objs if o.name.endswith('Walls')]
    slabs = [o for o in objs if is_struct(o) and not o.name.endswith('Walls')]
    others = [o for o in objs if not is_struct(o) and 'PrayerFlag' not in o.name]
    doors = [o for c in root.users_collection for o in c.all_objects   # door leaves, props of other roots in the same collection
             if o.type == 'MESH' and o not in objs and not o.name.endswith('_InteriorTrim') and 'PrayerFlag' not in o.name]
    WB = bvh_of(walls); SB = bvh_of(slabs + walls); FB = bvh_of(others + doors)
    dw = next(s.material for o in objs for s in o.material_slots if s.material and s.material.name.startswith('MAT_DarkWood'))
    bmat = next((s.material for o in objs for s in o.material_slots if s.material and s.material.name.startswith('MAT_Beam')), dw)
    texdir = os.path.dirname(os.path.normpath(bpy.path.abspath(next(n.image.filepath for n in dw.node_tree.nodes if n.type == 'TEX_IMAGE'))))
    cmat = ceiling_mat(objs, texdir)
    global WB_
    WB_ = WB
    BOX.clear(); RING.clear(); rooms = []
    seams = [max((o.matrix_world @ Vector(v)).z for v in o.bound_box) for o in walls if o.name.endswith('GroundWalls')]
    for label, pl in ROOMS[root.name]:
        P = root.matrix_world @ Vector(pl)
        W, zf, zc, rect = room_walls(WB, SB, P)
        rooms.append((zc, rect))
        log.append('%s room %s floor %.2f ceil %.2f rect %s' % (root.name, label, zf, zc, tuple(round(v, 2) for v in rect)))
        beams = beams_of(others, zc, rect); bax = None
        if beams:
            bax = max(('x', 'y'), key=lambda a: sum(1 for b in beams if b[0] == a))
            zbb = min([b[1] for b in beams if b[0] == bax])
        for k, w in W.items():
            w.zf = zf
            ops = openings(WB, w, zf, zc); occ = []
            for op in ops:
                dfr, thick, S = reveal(WB, FB, w, op, zf)
                tz = None
                if op['floor']:   # top of whatever floors the doorway (plinth / threshold stone), halfway to the door
                    hs = [rc(T, w.P((op['u0'] + op['u1']) / 2, dfr * 0.5, zf + 0.6), (0, 0, -1), 1.0) for T in (FB, WB) if T]
                    h = min([x for x in hs if x is not None], default=None)   # highest of plinth / wall doorway floor
                    tz = zf + 0.6 - h if h is not None and h < 0.75 else zf
                    pc = w.P((op['u0'] + op['u1']) / 2, dfr, (op['z0'] + op['z1']) / 2)
                    lo = [min((dd.matrix_world @ Vector(cc)).z for cc in dd.bound_box) for dd in doors
                          if (sum((dd.matrix_world @ Vector(cc) for cc in dd.bound_box), Vector()) / 8 - pc).length < 0.9]
                    op['tmax'] = min(lo) - 0.003 if lo else None   # keep 3mm under the door leaf
                r = trim_opening(w, op, dfr, S, zf, log, tz)
                if not op['floor']: log.append('  painted %d reveal faces' % paint_reveal([o for o in objs if is_struct(o) or o.name.endswith('Walls')], w, op, S, dfr))
                log.append('  %s%s op u %.2f-%.2f z %.2f-%.2f dfr %.2f thick %.2f %s' % (label, k, op['u0'], op['u1'], op['z0'], op['z1'], dfr, thick, 'door' if op['floor'] else 'win'))
                if r: occ.append(r)
                elif op['floor']: occ.append((op['u0'], op['u1'], op['z0'], op['z1']))
            # baseboard: long walls (F/B) run into the corners, short walls butt against them
            a, b = ((-EMB, w.L + EMB) if k in 'FB' else (BBP - 0.005, w.L - BBP + 0.005))
            for u0, u1 in subtract((a, b), [(o[0], o[1]) for o in occ if o[2] < zf + BBH + 0.05]):
                box(w, u0, u1, -BBP, EMB, zf - EMB, zf + BBH, 0, 'base')
            # chair rail over the seam where a lower wall meets the upper wall inside the room (fruit shop)
            for zr in seams:
                if not (zf + 0.3 < zr < zc - 0.3): continue
                a, b = ((-EMB, w.L + EMB) if k in 'FB' else (0.028 - 0.005, w.L - 0.028 + 0.005))
                for u0, u1 in subtract((a, b), [(o[0], o[1]) for o in occ if o[2] - 0.2 < zr + 0.04 and o[3] > zr - 0.04]):
                    box(w, u0, u1, -0.028, EMB, zr - 0.035, zr + 0.035, 0, 'rail')
            # wall plate under the ends of the ceiling beams
            if bax and ((bax == 'y' and k in 'FB') or (bax == 'x' and k in 'LR')):
                zt = zbb + 0.002; z0 = zt - 0.12
                a, b = ((-EMB, w.L + EMB) if k in 'FB' else (0.1 - 0.005, w.L - 0.1 + 0.005))
                for u0, u1 in subtract((a, b), [(o[0], o[1]) for o in occ if o[3] > z0 - 0.02]):
                    box(w, u0, u1, -0.10, EMB, z0, zt, 1, 'plate')
        # ceiling underside -> stick texture, sticks run across the beams
        for o in slabs:
            me = o.data; M = o.matrix_world
            if not me.uv_layers: me.uv_layers.new()
            uvl = me.uv_layers.active.data
            if cmat.name not in [s.material.name for s in o.material_slots if s.material]: o.data.materials.append(cmat)
            mi = [s.material.name if s.material else '' for s in o.material_slots].index(cmat.name)
            x0, x1, y0, y1 = rect
            for p in me.polygons:
                c = M @ p.center; nz = (M.to_3x3() @ p.normal).z
                if nz < -0.9 and abs(c.z - zc) < 0.06 and x0 - 0.3 < c.x < x1 + 0.3 and y0 - 0.3 < c.y < y1 + 0.3:
                    p.material_index = mi
                    for li in p.loop_indices:
                        q = M @ me.vertices[me.loops[li].vertex_index].co
                        uvl[li].uv = (q.x / 1.0, q.y / 0.56) if bax == 'y' else (q.y / 1.0, q.x / 0.56)
    # obstacle pass: drop / split pieces that run into anything that is not wall, slab or floor
    keep = []; dropped = 0
    for pts, m, tag, spec in BOX:
        w, u0, u1, d0, d1, z0, z1 = spec; D1 = d1
        if tag not in ('lin', 'sill'): d1 = min(d1, -0.004)   # only the part standing in the room can show a clash
        Z0 = z0; z0 = max(z0, w.zf + (0.035 if tag == 'base' else 0.004))   # ... and above the floor (a baseboard hides small plinth bumps)
        def hit(a, b):
            s = 0.003
            q = [w.P(u, d, z) for (u, d, z) in ((a+s,d0+s,z0+s),(b-s,d0+s,z0+s),(b-s,d1-s,z0+s),(a+s,d1-s,z0+s),(a+s,d0+s,z1-s),(b-s,d0+s,z1-s),(b-s,d1-s,z1-s),(a+s,d1-s,z1-s))]
            T = BVHTree.FromPolygons(q, [(0,1,2,3),(7,6,5,4),(0,4,5,1),(2,6,7,3),(1,5,6,2),(0,3,7,4)])
            return bool(FB and T.overlap(FB))
        def hit2(sp):
            w_, a, b, e0, e1, f0, f1 = sp; s = 0.003
            q = [w.P(u, d, z) for (u, d, z) in ((a+s,e0+s,f0+s),(b-s,e0+s,f0+s),(b-s,e1-s,f0+s),(a+s,e1-s,f0+s),(a+s,e0+s,f1-s),(b-s,e0+s,f1-s),(b-s,e1-s,f1-s),(a+s,e1-s,f1-s))]
            return bool(FB and BVHTree.FromPolygons(q, [(0,1,2,3),(7,6,5,4),(0,4,5,1),(2,6,7,3),(1,5,6,2),(0,3,7,4)]).overlap(FB))
        if tag == 'thr' or not hit(u0, u1): keep.append((pts, m, tag)); continue   # threshold sits on the plinth by design
        if tag in ('base', 'plate', 'rail'):
            n = max(1, int((u1 - u0) / 0.05)); ok = [not hit(u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n) for i in range(n)]
            i = 0
            while i < n:
                if ok[i]:
                    j = i
                    while j + 1 < n and ok[j + 1]: j += 1
                    a, b = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (j + 1) / n
                    if b - a > 0.1:
                        keep.append(([w.P(u, d, z) for (u, d, z) in ((a,d0,Z0),(b,d0,Z0),(b,D1,Z0),(a,D1,Z0),(a,d0,z1),(b,d0,z1),(b,D1,z1),(a,D1,z1))], m, tag))
                    i = j + 1
                else: i += 1
            dropped += 1
        else:   # vertical pieces: lift the foot off a threshold stone, pull a lining back off the frame
            done = False
            z0 = Z0
            for dz in ([0] if tag == 'sill' else [k * 0.01 for k in range(0, 16)]):
                for dd in ([k * 0.01 for k in range(0, 7)] if tag == 'lin' else [k * 0.01 for k in range(0, 13)] if tag == 'sill' else [0]):
                    sp = (w, u0, u1, d0, d1 - dd, max(z0 + dz, w.zf + 0.004), z1)
                    if sp[4] - sp[3] < 0.05: continue
                    if not hit2(sp):
                        keep.append(([w.P(u, d, z) for (u, d, z) in ((u0,d0,z0+dz),(u1,d0,z0+dz),(u1,D1-dd,z0+dz),(u0,D1-dd,z0+dz),(u0,d0,z1),(u1,d0,z1),(u1,D1-dd,z1),(u0,D1-dd,z1))], m, tag))
                        log.append('  adjusted %s lift %.2f back %.2f' % (tag, dz, dd)); done = True; break
                if done: break
            if not done:
                dropped += 1; log.append('  dropped %s at %s' % (tag, tuple(round(v, 2) for v in (pts[0]))))
    log.append('  obstacle cuts %d' % dropped)
    # mesh
    Mi = root.matrix_world.inverted(); bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
    for pts, m, tag in keep:
        vs = [bm.verts.new(Mi @ p) for p in pts]
        for f in [(0,1,2,3),(7,6,5,4),(0,4,5,1),(2,6,7,3),(1,5,6,2),(0,3,7,4)]:
            fc = bm.faces.new([vs[i] for i in f]); fc.material_index = m; fc.smooth = True
    for V, F, m in RING:
        vs = [bm.verts.new(Mi @ p) for p in V]; new = []
        for f in F:
            fc = bm.faces.new([vs[i] for i in f]); fc.material_index = m; fc.smooth = True; new.append(fc)
        bmesh.ops.remove_doubles(bm, verts=vs, dist=1e-5)   # square outer corners: the two chamfer points coincide
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
    bm.normal_update()
    for f in bm.faces:
        n = f.normal; ax = max(range(3), key=lambda i: abs(n[i])); a, b = [i for i in range(3) if i != ax]
        for l in f.loops: l[uvl].uv = (l.vert.co[a], l.vert.co[b])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(root.name + '_InteriorTrim'); bm.to_mesh(me); bm.free()
    me.materials.append(dw); me.materials.append(bmat)
    ob = bpy.data.objects.new(root.name + '_InteriorTrim', me)
    for c in root.users_collection: c.objects.link(ob)
    ob.parent = root; ob.matrix_parent_inverse = Matrix.Identity(4)
    bv = ob.modifiers.new('Bevel', 'BEVEL'); bv.width = 0.008; bv.segments = 1; bv.limit_method = 'ANGLE'; bv.harden_normals = True
    log.append('  %s pieces %d + window frames %d' % (ob.name, len(keep), len(RING)))
    return ob

def run(names=None):
    log = []
    for n in (names or ROOMS):
        r = bpy.data.objects.get(n)
        if r: build(r, log)
    return log

def check_doors(root):
    """swing every door leaf of this building -90..+90 deg about its own origin; report clashes with the new trim"""
    trim = bpy.data.objects.get(root.name + '_InteriorTrim')
    if not trim: return {}
    TB = bvh_of([trim]); out = {}
    for c in root.users_collection:
        for d in c.all_objects:
            if d.type != 'MESH' or not any(k in d.name for k in ('_Door', '_Gate', '_SideDoor')): continue
            me = d.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); me.calc_loop_triangles()
            co = [v.co.copy() for v in me.vertices]; tris = [tuple(t.vertices) for t in me.loop_triangles]
            d.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh_clear()
            bad = []
            for a in range(-90, 91, 5):
                M = d.matrix_world @ Matrix.Rotation(math.radians(a), 4, 'Z')
                if BVHTree.FromPolygons([M @ v for v in co], tris).overlap(TB): bad.append(a)
            out[d.name] = bad
    return out

FILES = {'village_house/SM_VillageHouse_Flat_PA.blend': 'SM_VillageHouse_Flat_PA', 'village_house/SM_VillageHouse_Gable_PA.blend': 'SM_VillageHouse_Gable_PA',
         'bakery/SM_Bakery.blend': 'SM_Bakery', 'ranch/SM_Ranch.blend': 'SM_Ranch', 'ranch_owner_house/SM_RanchOwnerHouse_PA.blend': 'SM_RanchOwnerHouse_PA',
         'fruit_shop/SM_FruitShop.blend': 'SM_FruitShop', 'vegetable_shop/SM_VegetableShop.blend': 'SM_VegetableShop'}

def export(objs, path):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'EMPTY', 'MESH'}, use_mesh_modifiers=True,
        apply_scale_options='FBX_SCALE_UNITS', path_mode='COPY', embed_textures=True, bake_anim=False)

def apply_file(rel, B):
    """open one building .blend in this window, add the trim, save, re-export the building FBX (doors untouched)"""
    F = B + rel; Dd = os.path.dirname(F) + '/'
    bpy.ops.wm.open_mainfile(filepath=F)
    sc = bpy.context.scene
    for c in bpy.data.collections:   # village_house files keep their collection outside the scene
        if c.name.startswith('COL_SM_') and c.name not in sc.collection.children: sc.collection.children.link(c)
    bpy.context.view_layer.update()
    log = run([FILES[rel]]); log.append(str(check_doors(bpy.data.objects[FILES[rel]])))
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_as_mainfile(filepath=F, relative_remap=True)
    return log

def export_open():
    # separate MCP call after apply_file: right after open_mainfile the operator context has no selected_objects
    Dd = os.path.dirname(bpy.data.filepath) + '/'
    roots = [o for o in bpy.data.objects if o.parent is None and o.type == 'EMPTY']
    for r in roots: export([r] + list(r.children_recursive), Dd + r.name + '.fbx')
    return [r.name for r in roots]
