# Weathered painted plank door (ref building_style_board 26 Kibber old door; 12 Lo Manthang painted doors, 24 Lhasa).
# Vertical planks with dark seams, paint with vertical brush streaks peeling in blotches to an older under-coat and
# to sun-greyed/ochre bare wood, grime toward the foot. Tile = 0.5 m wide x 2.0 m tall (512 x 2048), so no vertical
# repeat on a door. Usage: make_door_wood.py OUTDIR NAME R G B [seed]  -> T_PA_<NAME>_BC.png / _N.png
import numpy as np, sys
from PIL import Image
W, H = 512, 2048
out, name = sys.argv[1], sys.argv[2]
paint_c = np.array([float(v) for v in sys.argv[3:6]])
rng = np.random.default_rng(int(sys.argv[6]) if len(sys.argv) > 6 else 5)
def pnoise(sx, sy, p=2.0):
    fx = np.fft.fftfreq(W)[None, :] * sx * W / 512; fy = np.fft.fftfreq(H)[:, None] * sy * H / 512
    f = np.sqrt(fx**2 + fy**2); f[0, 0] = 1
    s = (rng.normal(size=(H, W)) + 1j * rng.normal(size=(H, W))) / f**p; s[0, 0] = 0
    n = np.real(np.fft.ifft2(s)); return (n - n.mean()) / n.std()
x = np.arange(W)[None, :] / W; y = np.arange(H)[:, None] / H          # y = 0 top of image (= top of door)
NP = 4                                                                # planks per tile (12.5 cm)
px = x * NP; pid = np.floor(px).astype(int) % NP; fx = px - np.floor(px)
seam = np.clip(1 - np.minimum(fx, 1 - fx) * 128 / NP / 2.2, 0, 1)    # ~2 px dark gap each side
ptone = np.array([1.0, 0.93, 1.05, 0.97])[pid]
# grain runs vertically (along V): wavy rings across x
warp = pnoise(3, 1, 2.4)
rings = np.sin((x * 28 + 0.3 * pid + 0.9 * warp + 0.3 * pnoise(6, 1, 1.8)) * 2 * np.pi)
fibre = pnoise(1, 60, 1.4)
grain = 0.6 * fibre + 0.4 * rings
lines = np.clip((rings - 0.85) * 6, 0, 1)
# paint: brush streaks + peel mask (blotchy, stronger low on the door and along seams/edges)
streak = pnoise(1.5, 40, 1.3)
blot = pnoise(5, 3, 2.0) + 0.6 * pnoise(25, 12, 1.5) + 0.45 * pnoise(60, 30, 1.2) + 0.4 * fibre
bias = 0.45 * y**2 + 0.5 * seam + 0.15 * np.sin(pid * 1.7)
peel_top = np.clip((blot + 1.1 * bias - 1.05) * 3.5, 0, 1)            # top coat gone
peel_all = np.clip((blot + 1.1 * bias - 1.75) * 3.0, 0, 1)            # both coats gone -> bare wood
edge = np.clip(1 - np.abs(blot + 1.1 * bias - 1.05) * 6, 0, 1) * (1 - peel_all)   # thin lighter rim at paint edge
fade = np.clip(0.5 + 0.5 * pnoise(4, 2, 2.0), 0, 1)[..., None] * 0.35          # chalky sun-faded patches
paint = (paint_c * (1 - fade) + np.array([0.78, 0.76, 0.70]) * fade) * (1 + 0.08 * streak[..., None]) * (1 + 0.05 * grain[..., None])
under = np.array([0.62, 0.30, 0.12]) * (1 + 0.08 * streak[..., None])            # older ochre-red coat (ref 26)
bare = (np.array([0.58, 0.47, 0.34]) * (1 - 0.4 * lines[..., None])) * (1 + 0.10 * grain[..., None])
rgb = paint * (1 - peel_top[..., None]) + under * (peel_top - peel_all)[..., None] + bare * peel_all[..., None]
rgb = rgb * (1 + 0.18 * edge[..., None])
rgb *= ptone[..., None]
grime = np.clip((y - 0.78) * 4, 0, 1) * (0.6 + 0.4 * np.clip(pnoise(8, 3, 1.8) * 0.5 + 0.5, 0, 1))
rgb *= (1 - 0.45 * grime[..., None]) * (1 - 0.12 * np.clip(pnoise(10, 6, 1.8), 0, 2)[..., None])
rgb *= (1 - 0.75 * seam[..., None])
Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8)).save('%s/T_PA_%s_BC.png' % (out, name))
h = 0.35 * grain - 0.6 * lines * peel_all + 0.5 * (1 - peel_top) + 0.3 * (1 - peel_all) - 3.0 * seam + 0.15 * streak * (1 - peel_top)
gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5
s = 0.9; nrm = np.stack([-gx * s, gy * s, np.ones_like(h)], -1); nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
Image.fromarray(((nrm * 0.5 + 0.5) * 255).astype(np.uint8)).save('%s/T_PA_%s_N.png' % (out, name))
print(name, 'paint left %', round((1 - peel_top).mean() * 100, 1), 'bare %', round(peel_all.mean() * 100, 1))
