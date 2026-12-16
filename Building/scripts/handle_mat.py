# 12-16 user: "make the handle material match the door". Every door handle (the MAT_DarkWood faces left in a door leaf
# after handle_fix / ranch_pull) gets that door's own weathered paint material (MAT_DoorWood*), UVs set so the grain runs
# along the handle and the whole handle sits inside one plank of the 0.5 m x 2.0 m tile (no plank groove across it).
# Run after ranch_pull.run.
import bpy, bmesh
import numpy as np
from mathutils import Vector

TW, TH, PLANK = 0.5, 2.0, 0.125

def best_window(mat, du, dv):
    """(u0, v0) of the plank window most covered by the door's main paint colour (not peeled patches)"""
    img = next(n.image for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and n.image.colorspace_settings.name != 'Non-Color')
    w, h = img.size; px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[:, :, :3]
    paint = np.median(px.reshape(-1, 3), axis=0)              # the door's typical paint tone
    ok = np.linalg.norm(px - paint, axis=2) < 0.08
    best = (-1, 0, 0)
    for i in range(int(TW / PLANK)):
        u0 = (i * PLANK + PLANK / 2) / TW - du / 2
        for v0 in np.arange(0, 1 - dv, 0.01):
            a = ok[int(v0 * h):int((v0 + dv) * h) + 1, int(u0 * w):int((u0 + du) * w) + 1].mean()
            if a > best[0]: best = (a, u0, v0)
    return best

def apply(o, log):
    names = [s.material.name if s.material else '' for s in o.material_slots]
    dk = next((i for i, n in enumerate(names) if n.startswith('MAT_DarkWood')), None)
    dw = next((i for i, n in enumerate(names) if n.startswith('MAT_DoorWood')), None)
    if dk is None or dw is None: log.append('%s: skipped' % o.name); return
    bm = bmesh.new(); bm.from_mesh(o.data); uv = bm.loops.layers.uv.active
    fs = [f for f in bm.faces if f.material_index == dk]
    P = [v.co for f in fs for v in f.verts]
    lo = Vector([min(p[i] for p in P) for i in range(3)]); hi = Vector([max(p[i] for p in P) for i in range(3)]); c = (lo + hi) / 2
    ext = hi - lo
    ax_len = max(range(3), key=lambda k: ext[k])            # grain along the handle's long side
    across = [k for k in range(3) if k != ax_len]
    span = sum(ext[k] for k in across) or 1
    k_u = min(1.0, 0.8 * PLANK / span)                       # squeeze so the handle stays inside one plank
    du = 0.8 * PLANK / TW; dv = (ext[ax_len] + 0.02) / TH
    cover, u0, v0 = best_window(o.material_slots[dw].material, du, dv)
    for f in fs:
        f.material_index = dw
        for l in f.loops:
            p = l.vert.co
            u = sum(p[k] - c[k] for k in across) * k_u / TW + u0 + du / 2
            l[uv].uv = (u, (p[ax_len] - lo[ax_len] + 0.01) / TH + v0)
    bm.to_mesh(o.data); bm.free()
    if not any(p.material_index == dk for p in o.data.polygons): o.data.materials.pop(index=dk)
    o.data.update()
    log.append('%s: %d faces -> %s (paint cover %.0f%%)' % (o.name, len(fs), names[dw], cover * 100))

def run():
    log = []
    for o in list(bpy.data.objects):
        if o.type == 'MESH' and ('_Door' in o.name or o.name.endswith('_SideDoor')): apply(o, log)
    return log
