# 12-16 user: "the door handle floats off the door - make it one part and attach it to the door".
# Each door leaf (SM_*_Door*, *_SideDoor) carries its handle as loose boxes: knobs, or (ranch) a pull bar on standoff
# blocks. The ranch bar was > 15 cm so door_wood.py gave it MAT_DoorWood; it goes back to the handle's DarkWood.
# Per door: collect the handle boxes, push the back of every box that faces the door onto the leaf surface
# (EMBED into it, so the plank normal map never shows a gap), union them into one solid (exact boolean), put it back
# with the DarkWood material and metric box UVs. Run in each open building file after door_wood.run.
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import window_merge as wm

EMBED, SMALL, BAR = 0.005, 0.15, 0.30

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

def _box(g):
    P = [v.co for f in g for v in f.verts]
    return Vector([min(p[i] for p in P) for i in range(3)]), Vector([max(p[i] for p in P) for i in range(3)])

def _touch(a, b, m=0.003):
    return all(a[0][k] - m <= b[1][k] and b[0][k] - m <= a[1][k] for k in range(3))

def fix(o, log):
    names = [s.material.name if s.material else '' for s in o.material_slots]
    dk = next((i for i, n in enumerate(names) if n.startswith('MAT_DarkWood')), None)
    if dk is None: log.append('%s: no handle' % o.name); return
    bm = bmesh.new(); bm.from_mesh(o.data)
    parts = _faceparts(bm); boxes = [_box(g) for g in parts]
    ext = [max(b[1] - b[0]) for b in boxes]
    hand = {i for i, g in enumerate(parts) if g[0].material_index == dk and ext[i] < SMALL}
    if not hand: bm.free(); log.append('%s: no handle' % o.name); return
    for i in range(len(parts)):   # pieces touching a knob/block and short enough (the ranch pull bar)
        if i not in hand and ext[i] < BAR and any(_touch(boxes[i], boxes[j]) for j in hand): hand.add(i)
    ax = min(range(3), key=lambda k: o.dimensions[k])           # leaf normal axis (thinnest)
    rest = [f for i, g in enumerate(parts) if i not in hand for f in g]
    bm.verts.index_update()
    bvh = BVHTree.FromPolygons([v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in rest])
    hc = sum(((boxes[i][0] + boxes[i][1]) / 2 for i in hand), Vector()) / len(hand)
    s = 1 if hc[ax] > 0 else -1                                 # handle side of the leaf
    back = lambda i: boxes[i][0][ax] if s > 0 else boxes[i][1][ax]   # face toward the leaf
    nearest = min((abs(back(i)) for i in hand))
    d = Vector((0, 0, 0)); d[ax] = -s
    moved = []
    for i in hand:
        if abs(back(i)) > nearest + 0.01: continue              # the bar itself sits on its blocks
        lo, hi = boxes[i]; hits = []
        for fu in (0.2, 0.5, 0.8):
            for fv in (0.2, 0.5, 0.8):
                p = (lo + hi) / 2; k = [k for k in range(3) if k != ax]
                p[k[0]] = lo[k[0]] + (hi[k[0]] - lo[k[0]]) * fu; p[k[1]] = lo[k[1]] + (hi[k[1]] - lo[k[1]]) * fv
                p[ax] = back(i) + s * 0.002
                h = bvh.ray_cast(p, d, 0.2)
                if h[0] is not None: hits.append(h[0][ax])
        if not hits: log.append('%s: part %d no leaf behind' % (o.name, i)); continue
        surf = min(hits) if s > 0 else max(hits)                # deepest point of the leaf behind the part
        tgt = surf - s * EMBED
        vs = {v for f in parts[i] for v in f.verts}
        b0 = back(i); mid = (lo[ax] + hi[ax]) / 2
        for v in vs:   # shift the whole back half so the block keeps its bevelled end (only stretching the face makes a spike)
            if (v.co[ax] - mid) * s < 0: v.co[ax] += tgt - b0
        moved.append(round(abs(b0 - tgt) * 1000, 1))
    # one solid
    uvs = bm.loops.layers.uv.active
    geoms = []
    for i in hand:
        vs = list({v for f in parts[i] for v in f.verts}); idx = {v: j for j, v in enumerate(vs)}
        geoms.append(([v.co.copy() for v in vs], [[idx[v] for v in f.verts] for f in parts[i]], None))
    me = wm.union(geoms, grow=0.0002) if len(geoms) > 1 else None
    if me is None:   # single knob: keep it, only its back moved
        for f in parts[next(iter(hand))]: f.material_index = dk
    else:
        bmesh.ops.delete(bm, geom=list({v for i in hand for f in parts[i] for v in f.verts}), context='VERTS')
        n0 = len(bm.faces); wm.insert(bm, me, dk); new = list(bm.faces)[n0:]
        bm.normal_update()
        if uvs:   # metric box projection, about the scale of the existing DarkWood knob UVs
            for f in new:
                a = max(range(3), key=lambda k: abs(f.normal[k])); u, v = [k for k in range(3) if k != a]
                for l in f.loops: l[uvs].uv = (l.vert.co[u] / 1.2, l.vert.co[v] / 1.2)
    bm.normal_update(); bm.to_mesh(o.data); bm.free(); o.data.update()
    log.append('%s: %d handle parts -> 1, backs moved %s mm' % (o.name, len(hand), moved))

def run(log=None):
    log = [] if log is None else log
    for o in list(bpy.data.objects):
        if o.type == 'MESH' and ('_Door' in o.name or o.name.endswith('_SideDoor')):
            fix(o, log)
    return log
