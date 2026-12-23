"""Draft exterior-wall textures per building (Party Animals style, Himalayan village palette).
Run with: python3 make_wall_textures.py <repo>/MarmotSim/building/textures <out_dir>
Stone strips reuse each building's existing T_PA_Stone_H layout (geometry relief already follows it)."""
import sys, os, numpy as np
from PIL import Image
from scipy import ndimage

SRC, OUT = sys.argv[1], sys.argv[2]
rng = np.random.default_rng(7)

def hexc(h): h = h.lstrip('#'); return np.array([int(h[i:i+2], 16) / 255 for i in (0, 2, 4)])
def to_lin(c): return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def to_srgb(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)
def save(arr_lin, bldg, name):
    d = os.path.join(OUT, bldg); os.makedirs(d, exist_ok=True)
    Image.fromarray((to_srgb(arr_lin) * 255 + 0.5).astype(np.uint8)).save(os.path.join(d, name))

def pn(shape, scale, seed):   # periodic smooth noise 0..1 (tiles seamlessly)
    r = np.random.default_rng(seed); H, W = shape
    f = np.fft.fft2(r.standard_normal((H, W)))
    k = (np.fft.fftfreq(H) * H)[:, None] ** 2 + (np.fft.fftfreq(W) * W)[None, :] ** 2
    n = np.real(np.fft.ifft2(f * np.exp(-k / (2 * scale ** 2))))
    return (n - n.min()) / (n.max() - n.min())

def wash(shape, col, col2=None, seed=1, amt=0.12):
    n = pn(shape, 3, seed) * 0.7 + pn(shape, 10, seed + 1) * 0.3
    a = to_lin(hexc(col))[None, None] * (1 - amt / 2 + amt * n)[..., None]
    if col2:
        m = np.clip((pn(shape, 4, seed + 2) - 0.55) * 6, 0, 1)[..., None] * 0.45
        a = a * (1 - m) + to_lin(hexc(col2))[None, None] * m
    return a

def shade_from_height(Hf, px_per_m, k=0.012):
    gx = (np.roll(Hf, -1, 1) - np.roll(Hf, 1, 1)) * px_per_m / 2 * k
    gy = (np.roll(Hf, -1, 0) - np.roll(Hf, 1, 0)) * px_per_m / 2 * k
    n = np.dstack([-gx, -gy, np.ones_like(Hf)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n, np.clip(n @ np.array([-0.35, 0.55, 0.76]), 0, 1)

# ---------- stone strips: same stone layout, new stones + mortar ----------
def stone_recolor(bldg_src, bldg_out, name, tones, mortar, mortar_over=0.0, seed=3, surround='#D8CAAE'):
    """mortar_over > 0 lets the mortar/earth plaster creep over stone edges (mud-pointed look)."""
    Hf = np.asarray(Image.open(os.path.join(SRC, bldg_src, 'T_PA_Stone_H.png')).convert('L'), dtype=np.float32) / 255
    # Image rows: PNG top = V=1 (Blender pixels are bottom-up, PIL top-down) - keep the same orientation as the file
    lab, n = ndimage.label(Hf > 0.02)
    r = np.random.default_rng(seed)
    T = np.array([to_lin(hexc(t)) for t in tones])
    pick = T[r.integers(0, len(T), n + 1)] * r.uniform(0.9, 1.1, (n + 1, 1))
    col = pick[lab]
    sz = Hf.shape
    col *= (0.93 + 0.14 * pn(sz, 6, seed + 5))[..., None]   # in-stone mottling
    m = to_lin(hexc(mortar)) * (0.95 + 0.1 * pn(sz, 4, seed + 6))[..., None]
    # wide stone-free zones (door/window surrounds) are plastered, not mortar
    far = np.clip((ndimage.distance_transform_edt(Hf <= 0.02) - 10) / 6, 0, 1)[..., None]
    m = m * (1 - far) + to_lin(hexc(surround)) * (0.95 + 0.1 * pn(sz, 4, seed + 8))[..., None] * far
    stone = np.clip((Hf - 0.02) / 0.10, 0, 1)
    if mortar_over:
        blot = pn(sz, 5, seed + 7)
        stone = np.clip(stone - mortar_over * (blot > 0.6) * (1 - Hf), 0, 1)
    nrm, sh = shade_from_height(Hf, 320)
    out = m * (1 - stone[..., None]) + col * stone[..., None]
    out = out * (0.66 + 0.46 * sh[..., None]) * (0.88 + 0.12 * Hf[..., None])
    bl = Hf.copy()
    for ax in (0, 1): bl = sum(np.roll(bl, k, ax) for k in range(-4, 5)) / 9
    cs = np.clip(np.roll(np.roll(bl, 5, 0), 4, 1) - Hf, 0, 1)   # PIL rows top-down: shadow falls toward larger row index
    save(out * (1 - 0.25 * cs[..., None]), bldg_out, name)

# ---------- flat strips for walls whose stone relief gets flattened (U = perimeter, V = band height) ----------
def strip_size(bldg_src):   # (W, H) at 320 px/m, same as the building's current stone strip
    for f in ('T_PA_Stone_H.png', 'T_VS_Stone_BC.png'):
        q = os.path.join(SRC, bldg_src, f)
        if os.path.exists(q): return Image.open(q).size
    raise FileNotFoundError(bldg_src)

def brick_strip(bldg_src, bldg_out, name, tones, mortar, bw=0.40, bh=0.15, seed=11):
    W, H = strip_size(bldg_src); PX = 320; r = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:H, 0:W]; v = (H - 1 - yy) / PX; u = xx / PX   # v from the bottom
    rows = int(np.ceil(H / PX / bh)) + 1
    row = np.floor(v / bh).astype(int)
    uo = u + (row % 2) * bw / 2
    col_i = np.floor(uo / bw).astype(int)
    fu = (uo / bw) % 1; fv = (v / bh) % 1
    gap = 0.02
    inb = (fu * bw > gap / 2) & (fu * bw < bw - gap / 2) & (fv * bh > gap / 2) & (fv * bh < bh - gap / 2)
    T = np.array([to_lin(hexc(t)) for t in tones])
    key = (row * 7919 + col_i * 104729) % 100003
    lut_t = r.integers(0, len(T), 100003); lut_s = r.uniform(0.88, 1.1, 100003)
    col = T[lut_t[key]] * lut_s[key][..., None]
    col *= (0.93 + 0.14 * pn((H, W), 5, seed))[..., None]
    # pillow-ish height so the painted shading reads rounded (Party Animals)
    du = np.minimum(fu * bw, bw - fu * bw); dv = np.minimum(fv * bh, bh - fv * bh)
    Hf = np.clip(np.minimum(du, dv) / 0.03, 0, 1) ** 0.6 * inb
    _, sh = shade_from_height(Hf, PX, 0.006)
    m = to_lin(hexc(mortar)) * (0.95 + 0.1 * pn((H, W), 4, seed + 1))[..., None]
    out = np.where(inb[..., None], col, m) * (0.72 + 0.36 * sh[..., None])
    save(out, bldg_out, name)

def rammed_strip(bldg_src, bldg_out, name, tones, seed=21):
    """rammed-earth / mud wall: wavy horizontal lifts with straw flecks"""
    W, H = strip_size(bldg_src); PX = 320; r = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:H, 0:W]; v = (H - 1 - yy) / PX
    wav = (pn((H, W), 30, seed) - 0.5) * 0.06
    lift = np.floor((v + wav) / 0.22).astype(int)
    T = np.array([to_lin(hexc(t)) for t in tones])
    col = T[(lift * 3 + 1) % len(T)] * (0.92 + 0.16 * pn((H, W), 3, seed + 1))[..., None]
    f = ((v + wav) / 0.22) % 1
    seam = np.clip(1 - np.minimum(f, 1 - f) / 0.06, 0, 1)
    col *= (1 - 0.22 * seam)[..., None]
    straw = (r.random((H, W)) > 0.9985)
    straw = ndimage.binary_dilation(straw, structure=np.ones((1, 9)))
    col = np.where(straw[..., None], to_lin(hexc('#D9BE7A')), col)
    save(col, bldg_out, name)

# ---------- 1 m tileable upper-wall textures (UV in metres) ----------
N = 512
def boards(bldg_out, name, tones, vertical=True, bw=0.2, batten=True, seed=31):
    r = np.random.default_rng(seed); yy, xx = np.mgrid[0:N, 0:N]
    a = (xx if vertical else (N - 1 - yy)) / N; b = (yy if vertical else xx) / N
    k = np.floor(a / bw).astype(int); f = (a / bw) % 1
    T = np.array([to_lin(hexc(t)) for t in tones]); nb = int(round(1 / bw))
    pal = T[r.integers(0, len(T), nb)] * r.uniform(0.9, 1.08, (nb, 1))
    col = pal[k % nb]
    grain = pn((N, N), 1.5, seed) if False else None
    g = np.sin((b * 40 + 3 * pn((N, N), 8, seed + 1)) * np.pi * 2 * (1 if vertical else 1)) * 0.5 + 0.5
    col *= (0.9 + 0.1 * g)[..., None] * (0.94 + 0.12 * pn((N, N), 4, seed + 2))[..., None]
    edge = np.clip(1 - np.minimum(f, 1 - f) * bw / 0.012, 0, 1)
    col *= (1 - 0.45 * edge)[..., None]
    lit = np.clip((f - 0.5) * 2, -1, 1)   # rounded board: one side lighter
    col *= (1 + 0.06 * lit)[..., None]
    if not vertical:   # lap siding: dark shadow under each board
        col *= (1 - 0.35 * np.clip(1 - f / 0.08, 0, 1))[..., None]
    save(col, bldg_out, name)

def plaster(bldg_out, name, c1, c2=None, seed=41, amt=0.12, drips=False):
    a = wash((N, N), c1, c2, seed, amt)
    if drips:   # faint vertical lime-wash streaks
        s = pn((N, N), 1, seed + 9); s = ndimage.uniform_filter1d(s, 60, axis=0)
        a *= (0.96 + 0.06 * s)[..., None]
    save(a, bldg_out, name)

def cobble_tile(bldg_out, name, tones, mortar, seed=51):
    """1 m tile of rounded river stones (fruit shop base)"""
    r = np.random.default_rng(seed); Hf = np.zeros((N, N)); lab = np.zeros((N, N), int)
    pts = []
    for row in range(8):
        y = (row + 0.5) / 8; x = r.uniform(0, 0.1)
        while x < 1:
            w = r.uniform(0.09, 0.15); pts.append((x + w / 2, y + r.uniform(-0.01, 0.01), w / 2 - 0.008, 1 / 16 - 0.007)); x += w
    yy, xx = np.mgrid[0:N, 0:N] / N
    for i, (cx, cy, a, b) in enumerate(pts, 1):
        for sx in (-1, 0, 1):
            for sy in (-1, 0, 1):
                d = np.sqrt(((xx - cx - sx) / a) ** 2 + ((yy - cy - sy) / b) ** 2)
                h = np.sqrt(np.clip(1 - d ** 2, 0, 1)) ** 0.6
                upd = h > Hf; Hf = np.where(upd, h, Hf); lab = np.where(upd & (h > 0), i, lab)
    T = np.array([to_lin(hexc(t)) for t in tones])
    col = T[r.integers(0, len(T), len(pts) + 1)][lab] * r.uniform(0.9, 1.1, (len(pts) + 1, 1))[lab]
    _, sh = shade_from_height(Hf, N, 0.02)
    m = to_lin(hexc(mortar))
    st = np.clip(Hf / 0.15, 0, 1)[..., None]
    out = (m * (1 - st) + col * st) * (0.66 + 0.46 * sh[..., None])
    save(out, bldg_out, name)

def cobble_strip(bldg_src, bldg_out, name, tile_name):
    """fruit shop base band is strip-mapped like the others: repeat the 1 m cobble tile at 320 px/m"""
    W, H = strip_size(bldg_src)
    t = np.asarray(Image.open(os.path.join(OUT, bldg_out, tile_name)).resize((320, 320), Image.LANCZOS))
    big = np.tile(t, (H // 320 + 2, W // 320 + 2, 1))[-H:, :W]
    Image.fromarray(big).save(os.path.join(OUT, bldg_out, name))

def slate_recolor(bldg_src, bldg_out, name, tones, gap, seed=5, surround='#A89A86'):
    """dry-stacked flat slates (Ladakh): each relief stone gets 2-3 thin slabs split by dark gaps"""
    Hf = np.asarray(Image.open(os.path.join(SRC, bldg_src, 'T_PA_Stone_H.png')).convert('L'), dtype=np.float32) / 255
    lab, n = ndimage.label(Hf > 0.02); r = np.random.default_rng(seed); H, W = Hf.shape
    T = np.array([to_lin(hexc(t)) for t in tones])
    yy = np.arange(H)[:, None] + np.zeros((1, W))
    sl = ndimage.find_objects(lab)
    col = np.zeros((H, W, 3)) + to_lin(hexc(gap)); seam = np.zeros((H, W))
    for k, s_ in enumerate(sl, 1):
        if s_ is None: continue
        m = lab[s_] == k; y0, y1 = s_[0].start, s_[0].stop
        cuts = np.sort(r.uniform(0.22, 0.78, r.integers(2, 4))) * (y1 - y0) + y0
        band = np.searchsorted(cuts, yy[s_])
        tone = T[r.integers(0, len(T), len(cuts) + 1)] * r.uniform(0.88, 1.1, (len(cuts) + 1, 1))
        col[s_][m] = tone[band][m]
        for c in cuts:
            d = np.abs(yy[s_] - c); seam[s_] = np.where(m, np.maximum(seam[s_], np.clip(1 - d / 5, 0, 1)), seam[s_])
    col *= (0.92 + 0.16 * pn((H, W), 5, seed + 1))[..., None]
    _, sh = shade_from_height(Hf, 320)
    st = np.clip((Hf - 0.02) / 0.08, 0, 1)[..., None]
    far = np.clip((ndimage.distance_transform_edt(Hf <= 0.02) - 22) / 6, 0, 1)[..., None]   # only real door/window surrounds, not wide joints
    g = to_lin(hexc(gap)) * (1 - far) + to_lin(hexc(surround)) * (0.95 + 0.1 * pn((H, W), 4, seed + 8))[..., None] * far
    out = (g * (1 - st) + col * st) * (1 - 0.75 * seam[..., None]) * (0.66 + 0.46 * sh[..., None])
    save(out, bldg_out, name)

def mud_tile(bldg_out, name, c1, c2, seed, blocks=False):
    """bare mud wall (Kibber / Leh palace): soft wash, faint sun-dried block courses if blocks"""
    a = wash((N, N), c1, c2, seed, 0.18)
    if blocks:
        yy, xx = np.mgrid[0:N, 0:N] / N; row = np.floor(yy / 0.125).astype(int)
        fu = ((xx + (row % 2) * 0.2) / 0.4) % 1; fv = (yy / 0.125) % 1
        line = np.clip(1 - np.minimum(np.minimum(fu, 1 - fu) * 0.4, np.minimum(fv, 1 - fv) * 0.125) / 0.006, 0, 1)
        a *= (1 - 0.18 * line * (0.5 + pn((N, N), 3, seed + 3)))[..., None]
    save(a, bldg_out, name)

if __name__ == '__main__':
    # Draft B: every finish taken from the habitat_refs boards (S=building_style, V=village, T=street_detail)
    # 1 Ranch: dry-stacked flat slate base (S28, V11, V24) | bare grey-tan mud upper with block courses (V4, V20)
    slate_recolor('ranch', 'ranch', 'T_PA_StoneSlateStack_BC.png', ['#7E6A55', '#8C7660', '#6F5D4B', '#988169'], '#3B3027')
    mud_tile('ranch', 'T_PA_MudBare_BC.png', '#A89A86', '#978A77', 61, blocks=True)
    # 2 Ranch owner: grey dressed stone blocks under the wooden floor (S13 Leh museum, S22 Shigatse)
    stone_recolor('ranch_owner_house', 'ranch_owner_house', 'T_PA_StoneGreyBlock_BC.png', ['#8E8D89', '#9C9A95', '#82817D', '#A6A39C'], '#CFCAC0', surround='#D8D3C8')
    # 3 Bakery: mud-plastered lumpy stone base (S27 shape, earth colour as S3) | red-ochre upper (S12, V8, T32)
    stone_recolor('bakery', 'bakery', 'T_PA_StoneMudLump_BC.png', ['#B79C7C', '#B2967A', '#BDA283'], '#A88C6C', surround='#B79C7C')
    plaster('bakery', 'T_PA_RedOchre_BC.png', '#A4442F', '#8F3A29', seed=63, amt=0.16, drips=True)
    # 4 Fruit shop: dark grey rubble base (S22, V14 Shigatse) | Leh-palace tan mud upper (S1, S3)
    stone_recolor('fruit_shop', 'fruit_shop', 'T_PA_StoneDark_BC.png', ['#6E6A66', '#625F5B', '#7A746C', '#58554F'], '#8C8478', surround='#C9B79C')
    mud_tile('fruit_shop', 'T_PA_MudTan_BC.png', '#C8AC82', '#B99A70', 65)
    # 5 Vegetable shop: sun-dried mud-brick base (V5 Korzok, S9) | white lime upper stays
    brick_strip('vegetable_shop', 'vegetable_shop', 'T_PA_MudBrick_BC.png', ['#A88C6A', '#9E8262', '#B29673', '#A08566'], '#8E7558')
    # 6 Flat house: Kibber stone ground floor + white upper (S8) - unchanged
    # 7 Gable house: whitewashed lumpy stone base, all-white house (S24 Lhasa, S27, T31 Lo Manthang)
    stone_recolor('village_house', 'village_house', 'T_PA_StoneWhitewash_Gable_BC.png', ['#ECE7DD', '#E4DED3', '#F1ECE3'], '#CBC5BA', surround='#ECE7DD')
