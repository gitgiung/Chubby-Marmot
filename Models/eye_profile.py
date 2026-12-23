"""Fit Expressions shape keys to the existing recessed eye sockets."""
import numpy as np


def fit_eyes(mesh, resident):
    # Each eye has four shared-edge bands on each side and one pupil.
    band = 49 * (7 + 19 + 7 + 19)
    stride = 2 * band + 21 * 13
    keys = mesh.shape_keys.key_blocks
    for side, start in [(-1, 0), (1, stride)]:
        points = np.array([v.co[:] for v in keys[0].data[start:start + band]])
        x, _, z = (points.min(0) + points.max(0)) / 2
        width, _, height = np.ptp(points, axis=0) / 2
        center = (points[0, 1] + points[48, 1]) / 2
        for key in keys:
            if key.name == 'Blink':
                # Shrink onto the lid seam instead of retreating behind the
                # sclera while the eye is still open during a crossfade.
                seam = key.data[start + 49*7 + 24].co.copy()
                for point in key.data[start + 2*band:start + stride]:
                    point.co = seam
            coords = np.array([v.co[:] for v in key.data[start:start + stride]])
            u = side * (coords[:, 0] - x) / width
            v = (coords[:, 2] - z) / height
            dome = np.sqrt(np.clip(1 - u*u - v*v, 0, 1))
            if resident == 0:  # Rancher's deeper brow and taller socket
                surface = .49*u + .12*u*u - .15 - .10*v*v
            else:
                # Leave clearance for the weaver's raised cheek overlay.
                curve = -.08 if resident == 7 else .10
                surface = .54*u + curve*u*u + .09*v
            depth = center + width * (surface - .32*dome - .04)
            depth[band:2*band] += width * 1.37 * dome[band:2*band]
            # Wrap each pupil around the shallow cap and hide it during Blink.
            if key.name != 'Blink':
                pupil = coords[2*band:, 1]
                depth[2*band:] += width * (.108 * (pupil - pupil.mean()) / np.ptp(pupil) - .012)
            for index, value in enumerate(depth, start):
                key.data[index].co.y = value
                if key.name == 'Basis':
                    mesh.vertices[index].co.y = value
    mesh.update()


def fit_baker_temples(face, body, flush):
    """Smooth the outer socket and carry the blush overlay with the skin."""
    from math import hypot
    from mathutils.kdtree import KDTree

    def clamp(value):
        return min(1, max(0, value))

    for side, start in [(-1, 0), (1, 5369)]:
        points = face.shape_keys.key_blocks['Basis'].data
        x = points[start + 24].co.x
        radius = x - points[start].co.x
        z = points[start].co.z
        y = (points[start].co.y + points[start + 48].co.y)/2 - .06*radius
        tree = KDTree(len(body.vertices))
        shifts = {}
        for vertex in body.vertices:
            a, b, c = vertex.co
            u, v = side*(a-x)/radius, (c-z)/radius
            r = hypot(u, v)
            if r > 1.53 or b > -.012:
                continue
            tree.insert(vertex.co, vertex.index)
            weight = clamp((1.42-r)/.30) * clamp((u-.18)/.30) * clamp((1.06-v)/.36)
            target = y + radius*(.54*u + .10*u*u + .09*v - .016)
            if abs(b-target) <= .95*radius:
                shifts[vertex.index] = (target-b)*weight**2*(3-2*weight)
        tree.balance()

        def move(mesh, index, shift):
            mesh.vertices[index].co.y += shift
            for key in mesh.shape_keys.key_blocks:
                key.data[index].co.y += shift

        for vertex in flush.vertices:
            _, index, distance = tree.find(vertex.co)
            if distance < .001 and index in shifts:
                move(flush, vertex.index, shifts[index])
        for index, shift in shifts.items():
            move(body, index, shift)
    body.update()
    flush.update()


def seat_eyes(face, resident):
    """Keep both eye fronts aligned and tuck the rear bands inside the sockets."""
    band, stride = 49*52, 49*104 + 21*13
    keys = face.shape_keys.key_blocks
    starts = (0, stride)
    centers = [keys[0].data[k + 49*16 + 24].co.y for k in starts]
    # Extra clearance for the moving lids near raised cheekbones.
    lift = {3: .055, 4: .04, 6: .09, 9: .105, 10: .045}.get(resident, 0)
    for start, center in zip(starts, centers):
        x = keys[0].data[start + 24].co.x
        radius = x - keys[0].data[start].co.x
        for key in keys:
            coords = np.array([p.co[:] for p in key.data[start:start+stride]])
            # Rear rows wind in the opposite direction. Preserve a deeper
            # anchor at the center without extending the rim into the temple.
            front = coords[:band, 1].reshape(-1, 49)[:, ::-1].ravel()
            rear = coords[band:2*band, 1]
            gap = rear - front
            rear[:] = front + .32*gap + .12*gap**2/radius
            u = (coords[:, 0] - x)/radius * (-1 if start == 0 else 1)
            coords[:, 1] += min(centers) - center - radius*lift*np.maximum(u, 0)**2
            for j, y in enumerate(coords[:, 1], start):
                key.data[j].co.y = y
                if key.name == 'Basis':
                    face.vertices[j].co.y = y
    face.update()


def clean_blush_seams(face, flush):
    """Fill bright atlas fringes near the eyes from adjacent warm skin texels."""
    image = next(n.image for n in flush.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE')
    w, h = image.size
    pixels = np.empty((h, w, 4), dtype='f')
    image.pixels.foreach_get(pixels.ravel())
    mask = np.zeros((h, w), bool)
    uv = flush.uv_layers.active.data
    for start in (0, 5369):
        x = face.vertices[start + 24].co.x
        z = face.vertices[start].co.z
        radius = x - face.vertices[start].co.x
        for polygon in flush.polygons:
            a, b, c = polygon.center
            if b > -.016 or (a-x)**2 + (c-z)**2 > (1.53*radius)**2:
                continue
            tri = np.array([uv[j].uv[:] for j in polygon.loop_indices])*[w, h]
            left, top = np.maximum(0, tri.min(0).astype(int)-3)
            right, bottom = tri.max(0).astype(int)+4
            mask[top:bottom, left:right] = True
    red, blue = pixels[:, :, 0], pixels[:, :, 2]
    rows, cols = np.where(mask & ((red-blue < .32) | (blue > .31)))
    offsets = np.arange(-4, 5)
    samples = pixels[(rows[:, None, None] + offsets[:, None]) % h,
                     (cols[:, None, None] + offsets) % w, :3].reshape(len(rows), 81, 3)
    skin = (samples[:, :, 0]-samples[:, :, 2] > .42) & (samples[:, :, 1] < .52)
    valid = skin.sum(1) > 7
    if valid.any():
        nearby = np.where(skin[valid, :, None], samples[valid], np.nan)
        pixels[rows[valid], cols[valid], :3] = np.nanmedian(nearby, axis=1)
        image.pixels.foreach_set(pixels.ravel())
        image.update()
        image.pack()
