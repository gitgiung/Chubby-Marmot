# Worn soot-black paint on lime plaster (ref board 5/7 Kibber, 24 Lhasa): brush streaks, plaster grain, chips.
# 512px tile = 0.5 m. Writes T_PA_WindowBlack_BC.png + T_PA_WindowBlack_N.png (OpenGL normal, from the height).
import numpy as np, sys
from PIL import Image
N = 512; rng = np.random.default_rng(7)
def pnoise(scale_x, scale_y, power=2.0):
    """tileable noise via FFT, anisotropic (scale_* = feature size in px)"""
    fx = np.fft.fftfreq(N)[None, :] * scale_x; fy = np.fft.fftfreq(N)[:, None] * scale_y
    f = np.sqrt(fx**2 + fy**2); f[0, 0] = 1
    spec = (rng.normal(size=(N, N)) + 1j * rng.normal(size=(N, N))) / f**power
    spec[0, 0] = 0; n = np.real(np.fft.ifft2(spec)); return (n - n.mean()) / n.std()
grain = pnoise(1, 1, 1.2)                  # fine plaster grain
lumps = pnoise(6, 6, 2.2)                  # soft plaster undulation
streak = pnoise(2, 40, 1.6)                # vertical brush strokes (long in y)
blot = pnoise(4, 4, 2.6)                   # patchy paint thickness
chips = pnoise(1, 1, 1.5); wear = pnoise(5, 5, 2.4)
chip = np.clip((chips + 0.8 * wear - 2.3) * 4, 0, 1)    # small bare-plaster flecks, clustered
v = 0.115 + 0.035 * streak + 0.025 * blot + 0.014 * grain    # charcoal, not pure black (sRGB)
v = np.clip(v, 0.05, 0.2)
rgb = np.stack([v * 1.04, v * 1.0, v * 0.95], -1)
plaster = np.array([0.80, 0.77, 0.70]) * (0.9 + 0.05 * grain[..., None])
rgb = rgb * (1 - chip[..., None]) + plaster * chip[..., None]
Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8)).save(sys.argv[1] + '/T_PA_WindowBlack_BC.png')
h = 1.0 * lumps + 0.35 * grain + 0.25 * streak - 1.5 * chip
gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5
s = 0.9; nrm = np.stack([-gx * s, gy * s, np.ones_like(h)], -1); nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
Image.fromarray(((nrm * 0.5 + 0.5) * 255).astype(np.uint8)).save(sys.argv[1] + '/T_PA_WindowBlack_N.png')
print('chip %', round(chip.mean() * 100, 2), 'v range', round(v.min(), 3), round(v.max(), 3))
