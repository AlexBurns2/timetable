"""Acid Graphix (skins/acid.css): everything it shows, made offline and packed small for the web.

  python tools/acid/pack.py <renders folder> <out folder: images/acid> [objects fields liquid type words grain]

  The renders folder holds render.py's PNGs (heart, chain, star, thorns) and words.mjs's word-*.png. Run with -I from the
  repo root, never from inside a download folder. Final settings used: render.py at 1600 px and 400 samples.

writes
  heart.webp, chain.webp, star.webp, thorns.webp
          the chrome objects, cut to their outline (alpha), resized premultiplied (no fringe), with a touch of grain.
          Superseded: tools/acid/anim.py writes these now, from the first frame of each moving scene, so they match the
          frames fx/acid.js takes over with. Leave 'objects' out here unless the moving scenes are dropped
  field-<object>-l.webp, field-<object>-d.webp
          the field behind each: by day lilac with acid green smeared through it in streaks, as if dragged across a
          scanner, the green pooled where the page puts the object; after dark the same, sunk nearly to black
  liquid-l.webp, liquid-d.webp (and -p: upright, for phones)
          the timetable's liquid: a smooth height pushed through three rounds of large slow warps (noise fed through
          noise), cut into fine bands and lit as if it were a poured surface. Day: lilac, violet, acid green. Night:
          violet, green and orange on black
  word-<page>.webp
          each page's name, poured (word()): letters swell and shrink along it, it rides a slow wave, drips run off
          its feet; turned on end; an alpha mask that the stylesheet colours
  type-l.webp, type-d.webp
          a strip of the same liquid, for the letters of the big titles to be filled with (background-clip:text): the part
          of the pour with the most green in it by day, green and orange after dark
  grain.webp
          a tile of film grain (grey, clumped a little), laid over the page with soft light

Nothing here is drawn from the references: the shapes are rendered (render.py) and the textures are noise."""
import sys, os, math
import numpy as np
from PIL import Image
from scipy import ndimage
import cv2

SRC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(11)

def hexrgb(h): h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255

def srgb_to_lin(c): return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def lin_to_srgb(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)

def ramp(v, stops):
    """v (0..1) through colour stops [(pos, '#hex'), ...], mixed in linear light"""
    pos = np.array([p for p, _ in stops], np.float32); cols = srgb_to_lin(np.stack([hexrgb(c) for _, c in stops]))
    out = np.zeros(v.shape + (3,), np.float32)
    for ch in range(3): out[..., ch] = np.interp(v, pos, cols[:, ch])
    return out

def smooth_noise(h, w, sigma, seed):
    r = np.random.default_rng(seed).standard_normal((h, w)).astype(np.float32)
    n = ndimage.gaussian_filter(r, sigma, mode='wrap')
    n -= n.mean(); n /= (n.std() + 1e-6)
    return n

def fbm(h, w, base, seed, octaves=4):
    out = np.zeros((h, w), np.float32); amp = 1.0; tot = 0
    for o in range(octaves):
        out += amp * smooth_noise(h, w, base / 2 ** o, seed + o); tot += amp; amp *= 0.5
    return out / tot

def warp(field, dx, dy):
    h, w = field.shape
    gx, gy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    return cv2.remap(field, gx + dx, gy + dy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

def save_webp(arr, name, q=80, size=None):
    im = Image.fromarray((np.clip(arr, 0, 1) * 255 + 0.5).astype(np.uint8))
    if size: im = im.resize(size, Image.LANCZOS)
    p = os.path.join(OUT, name); im.save(p, quality=q, method=6)
    print(name, im.size, os.path.getsize(p) // 1024, 'KB')

# ── the chrome objects ──
def pack_object(name, long_side, pad=6):
    p = os.path.join(SRC, name + '.png')
    if not os.path.exists(p): print('no render for', name); return
    im = Image.open(p)
    a = np.asarray(im.convert('RGBA'), np.float32) / 255
    if im.mode in ('I;16', 'I;16B', 'RGBA') and np.asarray(im).dtype == np.uint16:
        a = np.asarray(im, np.float32) / 65535
    ys, xs = np.where(a[..., 3] > 0.004)
    y0, y1, x0, x1 = max(0, ys.min() - pad), min(a.shape[0], ys.max() + pad + 1), max(0, xs.min() - pad), min(a.shape[1], xs.max() + pad + 1)
    a = a[y0:y1, x0:x1]
    h, w = a.shape[:2]; k = long_side / max(h, w)
    # resize premultiplied, so the edge carries no dark or light fringe
    pm = np.concatenate([a[..., :3] * a[..., 3:], a[..., 3:]], -1)
    pm = cv2.resize(pm, (round(w * k), round(h * k)), interpolation=cv2.INTER_AREA)
    al = pm[..., 3:]; rgb = np.where(al > 1e-4, pm[..., :3] / np.maximum(al, 1e-4), 0)
    g = np.random.default_rng(hash(name) & 0xffff).standard_normal(al.shape).astype(np.float32) * 0.018
    rgb = np.clip(rgb + g, 0, 1)
    out = np.concatenate([rgb, al], -1)
    im = Image.fromarray((out * 255 + .5).astype(np.uint8), 'RGBA')
    path = os.path.join(OUT, name + '.webp'); im.save(path, quality=84, alpha_quality=90, method=6)
    print(name, im.size, os.path.getsize(path) // 1024, 'KB')

# ── the field: colour smeared in streaks ──
def field(dark, focus=(0.8, 0.45), W=1600, H=900, seed=3):
    """lilac, with a band of acid green through it that is strongest about `focus` (where the page puts the object), all of
    it smeared down in streaks of different lengths, as a gradient dragged across a scanner bed comes out"""
    gx, gy = np.meshgrid(np.linspace(0, 1, W, dtype=np.float32), np.linspace(0, 1, H, dtype=np.float32))
    asp = W / H
    # horizontal bands (smooth in x, quicker in y), and a soft pool of green round the focus
    r = np.random.default_rng(seed).standard_normal((H, W)).astype(np.float32)
    bands = ndimage.gaussian_filter(r, (H * 0.07, W * 0.22), mode='reflect'); bands = (bands - bands.mean()) / bands.std()
    d2 = ((gx - focus[0]) * asp) ** 2 + (gy - focus[1]) ** 2
    pool = np.exp(-d2 / (2 * 0.32 ** 2))
    g = np.clip(0.5 * pool + 0.22 * bands + 0.08 * fbm(H, W, 90, seed + 4), 0, None)
    # the smear: each column dragged down by its own amount (long in some, none in others), and fine streaks across all
    col = np.random.default_rng(seed + 7).standard_normal(W).astype(np.float32)
    col = ndimage.gaussian_filter1d(col, 1.2); col = (col - col.mean()) / col.std()
    drag = np.clip(ndimage.gaussian_filter1d(np.random.default_rng(seed + 8).standard_normal(W).astype(np.float32), 18) * 2.2 + 0.4 * col, 0, None)
    out = g.copy()
    for k, sig in enumerate((20, 60, 140)):
        blur = ndimage.gaussian_filter1d(g, sig, axis=0, mode='nearest')
        m = np.clip(drag - k * 0.55, 0, 1)[None, :]
        out = out * (1 - m) + blur * m
    out += 0.035 * col[None, :] * (0.5 + pool)
    v = np.clip(out, 0, 1)
    if not dark:
        rgb = ramp(v, [(0, '#b3a0f4'), (.18, '#c4b4f7'), (.3, '#d3c9f9'), (.4, '#cde9a0'), (.5, '#bdf04a'), (1, '#b4ec2c')])
        # a whiter haze in places, as the reference prints have
        haze = np.clip(fbm(H, W, 160, seed + 12) * 0.5 + 0.1, 0, 1)[..., None] * 0.18
        rgb = rgb * (1 - haze) + srgb_to_lin(hexrgb('#ece6fd')) * haze
    else:
        rgb = ramp(v, [(0, '#08070c'), (.16, '#0c0a13'), (.3, '#161027'), (.42, '#221641'), (.5, '#1e2a14'), (.62, '#23360f'), (1, '#2a4210')])
    return lin_to_srgb(rgb)

# ── the liquid ──
def liquid(dark, W=1920, H=1080, seed=5, freq=26.0):
    """long flowing stripes: a smooth height, pushed through three rounds of large slow warps so it swirls, cut into many
    fine bands; the bands lit as a poured surface. Where the warps crowd the bands closer than a few pixels they fade to
    their own average colour (otherwise they alias into moire), and the height is smoothed after the warps so no fold
    leaves a sharp corner in the lines (they had made little nested diamonds)."""
    v = fbm(H, W, 340, seed, octaves=2)
    for k, (amp, sc) in enumerate(((380, 420), (260, 260), (120, 140))):
        dx = fbm(H, W, sc, seed + 10 + 2 * k, octaves=2); dy = fbm(H, W, sc, seed + 11 + 2 * k, octaves=2)
        v = warp(v, amp * dx, amp * dy)
    v = ndimage.gaussian_filter(v, 4.0)
    v = (v - v.min()) / (v.max() - v.min())
    zone = fbm(H, W, 300, seed + 40, octaves=2); zone = np.clip(zone * 0.6 + 0.5, 0, 1)    # which colours where
    t = v * freq; band = t - np.floor(t)
    gy0, gx0 = np.gradient(t)
    dens = np.hypot(gx0, gy0)                                    # bands per pixel
    aa = np.clip((dens - 0.16) / 0.14, 0, 1)[..., None]          # (a band under about 6 px starts to fade; under 3.3 px it is gone)
    hgt = np.sin(2 * np.pi * t) * (1 - aa[..., 0])
    gy, gx = np.gradient(ndimage.gaussian_filter(hgt.astype(np.float32), 1.0))
    nrm = np.stack([-gx * 3.5, -gy * 3.5, np.ones_like(gx)], -1); nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    Lv = np.array([-0.5, -0.6, 0.62], np.float32); Lv /= np.linalg.norm(Lv)
    diff = np.clip((nrm * Lv).sum(-1), 0, 1)
    Hh = Lv + np.array([0, 0, 1], np.float32); Hh /= np.linalg.norm(Hh)
    spec = np.clip((nrm * Hh).sum(-1), 0, 1) ** 60
    if not dark:
        pa = [(0, '#2a1a5e'), (.12, '#5530c4'), (.4, '#9576f2'), (.62, '#cdc0f8'), (.8, '#8160ee'), (1, '#2a1a5e')]
        pb = [(0, '#2a1a5e'), (.15, '#6340d8'), (.38, '#b4f04a'), (.55, '#dcf79a'), (.7, '#a086f4'), (1, '#2a1a5e')]
    else:
        pa = [(0, '#030205'), (.2, '#140b2e'), (.42, '#5a2bd0'), (.55, '#8f62f5'), (.68, '#2a1666'), (1, '#030205')]
        pb = [(0, '#030205'), (.2, '#1d2d0c'), (.42, '#8fcf2e'), (.55, '#ff7a45'), (.68, '#3d1d48'), (1, '#030205')]
    mean = lambda p: ramp(np.linspace(0, 1, 512, dtype=np.float32), p).mean(0)
    A = ramp(band, pa) * (1 - aa) + mean(pa) * aa
    B = ramp(band, pb) * (1 - aa) + mean(pb) * aa
    z = zone[..., None]
    rgb = A * (1 - z) + B * z
    rgb = rgb * (0.62 + 0.5 * diff[..., None]) + spec[..., None] * (0.25 if dark else 0.35)
    return lin_to_srgb(rgb)

# ── the names in the margin: each page's name, poured ──
def word(src, seed):
    """the name (white on black, from words.mjs) bent as acid type is: its letters swell and shrink along it, it rides a
    slow wave, and here and there its lower edge runs down in drips. Returns the alpha (0..1), turned to read downward."""
    m = np.asarray(Image.open(src).convert('L'), np.float32) / 255
    h, w = m.shape
    pad_t, pad_b = int(h * .25), int(h * .75)
    m = np.pad(m, ((pad_t, pad_b), (40, 40)))
    H, W = m.shape
    r = np.random.default_rng(seed)
    def n1(n, sig):
        v = ndimage.gaussian_filter1d(r.standard_normal(n).astype(np.float32), sig, mode='reflect'); return v / (np.abs(v).max() + 1e-6)
    gx, gy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    xs = np.arange(W, dtype=np.float32)
    # along the word: some letters pulled wide, some squeezed (the inverse map runs through a smooth monotone warp)
    sw = 1 + 0.42 * n1(W, W * .06)
    fwd = np.cumsum(sw); fwd = (fwd - fwd[0]) / (fwd[-1] - fwd[0]) * (W - 1)
    srcx = np.interp(xs, fwd, xs).astype(np.float32)
    # up and down: a slow wave, and the letters taller where it crests
    base = pad_t + h * 0.62
    wave = (h * 0.16) * n1(W, W * .09) + (h * 0.05) * np.sin(xs / W * 2 * np.pi * 1.5 + r.uniform(0, 6))
    tall = 1 + 0.28 * n1(W, W * .08)
    srcy = base + (gy - base - wave[None, :]) / tall[None, :]
    # drips: in a few places the letters' foot runs on down, as paint does: below the foot, those columns repeat the
    # foot's own row (so a drip is as wide as the stroke it leaves), for a length that tapers off round at its ends
    drip = np.zeros(W, np.float32)
    for _ in range(max(2, W // 650)):
        c = r.uniform(.08, .92) * W; wid = r.uniform(.01, .02) * W; ln = r.uniform(.2, .42) * h
        drip += ln * np.exp(-((xs - c) / wid) ** 2)
    foot = pad_t + 0.762 * h                                     # (words.mjs sets the baseline at 0.77 of the height)
    low = base + (foot - base) * tall + wave                    # where the foot lands after the wave and the stretch
    below = gy > low[None, :]
    srcy = np.where(below, np.maximum(gy - drip[None, :], low[None, :] - 1.5), srcy)
    srcy = np.where(below & (gy - drip[None, :] > low[None, :]), base + (gy - drip[None, :] - base - wave[None, :]) / tall[None, :], srcy)
    out = cv2.remap(m, np.broadcast_to(srcx[None, :], (H, W)).astype(np.float32), srcy.astype(np.float32), cv2.INTER_LINEAR, borderValue=0)
    # the drips' ends rounded and the edges kept crisp: soften a touch, then pull back to a clean edge
    out = ndimage.gaussian_filter(out, 2.2)
    out = np.clip((out - 0.5) * 3.2 + 0.5, 0, 1)
    # (no specks: anything cut loose from the letters by the warp goes)
    lab, nl = ndimage.label(out > 0.35)
    if nl > 1:
        sizes = ndimage.sum(np.ones_like(out), lab, range(1, nl + 1)); keep = np.zeros(nl + 1, bool); keep[1:] = sizes > sizes.max() * 0.02
        out = out * ndimage.binary_dilation(keep[lab], iterations=3)
    ys, xs2 = np.where(out > 0.02)
    out = out[max(0, ys.min() - 8):ys.max() + 9, max(0, xs2.min() - 8):xs2.max() + 9]
    return np.rot90(out, -1)

def save_mask(a, name, long_side):
    h, w = a.shape; k = long_side / max(h, w)
    a = cv2.resize(a.astype(np.float32), (max(1, round(w * k)), max(1, round(h * k))), interpolation=cv2.INTER_AREA)
    rgba = np.zeros(a.shape + (4,), np.uint8); rgba[..., :3] = 255; rgba[..., 3] = (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
    path = os.path.join(OUT, name); Image.fromarray(rgba, 'RGBA').save(path, quality=80, alpha_quality=70, method=6)
    print(name, rgba.shape[1], 'x', rgba.shape[0], os.path.getsize(path) // 1024, 'KB')

def grain(n=256, seed=1):
    g = np.random.default_rng(seed).standard_normal((n, n)).astype(np.float32)
    g = ndimage.gaussian_filter(g, 0.6, mode='wrap') * 1.6 + np.random.default_rng(seed + 1).standard_normal((n, n)) * 0.35
    g = 0.5 + g * 0.075
    return np.repeat(np.clip(g, 0, 1)[..., None], 3, -1)

if __name__ == '__main__':
    what = sys.argv[3:] or ['objects', 'fields', 'liquid', 'type', 'words', 'grain']
    if 'objects' in what:
        for nm, size in (('heart', 900), ('chain', 1000), ('star', 860), ('thorns', 960)): pack_object(nm, size)
    if 'fields' in what:
        # one field for each object, its green pooling where the page puts the object (right of the page, about half
        # way down), each from its own seed so no two pages have the same ground
        for nm, seed, focus in (('heart', 3, (0.86, 0.42)), ('chain', 8, (0.84, 0.3)), ('star', 14, (0.86, 0.5)), ('thorns', 21, (0.84, 0.55))):
            save_webp(field(False, focus, seed=seed), 'field-%s-l.webp' % nm, q=78)
            save_webp(field(True, focus, seed=seed), 'field-%s-d.webp' % nm, q=78)
    if 'liquid' in what:
        for dark, nm in ((False, 'liquid-l'), (True, 'liquid-d')):
            img = liquid(dark)
            save_webp(img, nm + '.webp', q=74)
            # upright, for phones: the middle of it, as tall as it is
            h, w = img.shape[:2]; pw = round(h * 0.56); x0 = (w - pw) // 2
            save_webp(img[:, x0:x0 + pw], nm + '-p.webp', q=72)
    if 'type' in what:
        # the titles' fill: a strip of the liquid, 1200 x 330 of it, kept a little smaller (the stylesheet lays it at 1200 px
        # wide; the letters are big and outlined, and it is a liquid: the softness doesn't show)
        for dark, nm in ((False, 'type-l'), (True, 'type-d')):
            img = liquid(dark)
            save_webp(img[180:510, 60:1260], nm + '.webp', q=70, size=(960, 264))
    if 'words' in what:
        # (the raw words are rendered by tools/acid/words.mjs into the renders folder)
        for k, nm in enumerate(('msc', 'games', 'calendar', 'free', 'revision', 'resources', 'themes', 'notes', 'finder', 'mahjong')):
            src = os.path.join(SRC, 'word-%s.png' % nm)
            if os.path.exists(src): save_mask(word(src, 40 + k), 'word-%s.webp' % nm, 1300)
    if 'grain' in what:
        save_webp(grain(), 'grain.webp', q=60)
