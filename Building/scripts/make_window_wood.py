# Weathered window wood (ref board 5/7 Kibber frames, 26 old door): brown paint over grey sun-dried wood,
# grain along U, dark grain lines/cracks, worn patches. 512px tile = 0.5 m. Writes T_PA_WindowWood_BC/_N.png.
import numpy as np, sys
from PIL import Image
N = 512; rng = np.random.default_rng(11)
def pnoise(sx, sy, p=2.0):
    fx = np.fft.fftfreq(N)[None, :] * sx; fy = np.fft.fftfreq(N)[:, None] * sy
    f = np.sqrt(fx**2 + fy**2); f[0, 0] = 1
    s = (rng.normal(size=(N, N)) + 1j * rng.normal(size=(N, N))) / f**p; s[0, 0] = 0
    n = np.real(np.fft.ifft2(s)); return (n - n.mean()) / n.std()
y = np.arange(N)[:, None] / N
warp = pnoise(1, 3, 2.4)                                   # slow waviness of the grain
fibre = pnoise(60, 1, 1.4)                                 # long thin fibres along U (x)
rings = np.sin((y * 30 + 0.9 * warp + 0.25 * pnoise(8, 1, 1.8)) * 2 * np.pi)          # 34 grain lines per tile, wavy
grain = 0.6 * fibre + 0.4 * rings
lines = np.clip((rings - 0.85) * 6, 0, 1) * (0.5 + 0.5 * np.clip(pnoise(20, 2, 1.6), 0, 1))  # dark late-wood lines
crack = np.clip((np.abs(pnoise(40, 1.5, 1.8)) - 2.0) * 3, 0, 1)                             # a few split cracks
wear = np.clip((pnoise(30, 3, 1.5) + 0.6 * fibre - 1.4) * 1.5, 0, 1)                         # paint worn to bare wood
paint = np.array([0.36, 0.21, 0.145]) * (1 + 0.12 * grain[..., None])                         # existing dark-wood brown
bare = np.array([0.55, 0.47, 0.38]) * (1 + 0.10 * grain[..., None])                           # sun-greyed timber
rgb = paint * (1 - wear[..., None]) + bare * wear[..., None]
rgb *= (1 - 0.35 * lines[..., None]) * (1 - 0.6 * crack[..., None])
rgb *= 1 + 0.04 * pnoise(3, 3, 2)[..., None]
Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8)).save(sys.argv[1] + '/T_PA_WindowWood_BC.png')
h = 0.5 * grain - 1.2 * lines - 2.5 * crack - 0.6 * (1 - wear) * 0 + 0.4 * wear * fibre
gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5
s = 0.8; nrm = np.stack([-gx * s, gy * s, np.ones_like(h)], -1); nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
Image.fromarray(((nrm * 0.5 + 0.5) * 255).astype(np.uint8)).save(sys.argv[1] + '/T_PA_WindowWood_N.png')
print('wear %', round(wear.mean() * 100, 1), 'crack %', round(crack.mean() * 100, 2))
