"""Dystopia, Home round 3: hairline panel seams cut into the photo's own cheek (the raw composite, before any print).

The photo's skin stays the panels' surface. Four seams are cut along the face's own lines: where the lower lid meets the
cheek, along the side of the nose, under the cheekbone (above the index fingertip, so the fingertip rests on real skin) and
down towards the nasolabial line. Each seam is where a plane meets the face proxy (layout.py), so it curves with the cheek
instead of running straight across it. Each one has:
  - a narrow dark groove (about 3 px), anti-aliased from its exact distance, never stair-stepped;
  - a 1 px lit lip on the edge whose bevel turns to the key light (up and to the left), and a soft occlusion of a few px
    on the other edge, which turns away from it;
  - two short stretches that open wider (up to about 14 px), with a little rendered steel at the bottom (gapmetal.py strip);
  - a few tiny rivets (gapmetal.py rivet) with their contact shadows;
  - contact shadow where it runs under a finger.
Each panel's skin sits a pixel or two off its neighbour's, so the pores break at the seam as at a real joint. The panels
are re-toned only lightly: the pores a little softer and a faint sheen where the key light already falls, so they
read as moulded skin-coloured plastic. Everything added is blurred to the cheek's focus and given the photo's own grain,
measured per brightness band.

usage: python -I tools/dystopia/seams.py <photo.jpeg> <folder with strip.png and rivet.png> <out folder>
writes <out>/home-light-raw3.png (the region layout.REGION, 2600 x 2100). Run with -I, never from inside the download folder."""
import os, sys, site
sys.path.append(site.getusersitepackages()); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from PIL import Image
import layout as L

PHOTO, RDIR, OUT = sys.argv[1:4]
os.makedirs(OUT, exist_ok=True)
X0, Y0, X1, Y1 = L.REGION
rng = np.random.default_rng(3)


def lin(x): return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4).astype(np.float32)
def srgb(x): x = np.clip(x, 0, 1); return np.where(x <= 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055)
def smooth(a, b, x): return L.smooth(a, b, x).astype(np.float32)


src8 = np.asarray(Image.open(PHOTO).convert('RGB'))[Y0:Y1, X0:X1]
P = lin(src8.astype(np.float32) / 255)
H, W = P.shape[:2]
yy, xx = np.mgrid[Y0:Y1, X0:X1].astype(np.float64)
lum = P @ np.array([0.2126, 0.7152, 0.0722], np.float32)
lum_lp = cv2.GaussianBlur(lum, (0, 0), 25)

# the face proxy, everywhere: its 3D points and normals
P3, N3 = L.surface(xx, yy)

# the light, as the photo has it: from about 40 degrees left and 25 up (the eye's catchlight)
LIGHT2 = np.array([-0.78, -0.62]); LIGHT2 /= np.linalg.norm(LIGHT2)          # towards the light, in the picture
l3 = np.array([-np.sin(np.radians(40)) * np.cos(np.radians(25)), np.sin(np.radians(25)),
               np.cos(np.radians(40)) * np.cos(np.radians(25))])


def plane_seam(pts):
    """the seam where the plane through three points on the face meets the face: signed distance in px, and the
    direction (in the picture) in which it grows"""
    Q = np.array([L.point(u, v, L.depth_mm(u, v)) for u, v in pts])
    n = np.cross(Q[1] - Q[0], Q[2] - Q[0])
    s = P3 @ n - n @ Q[0]
    gy, gx = np.gradient(s)
    g = np.hypot(gx, gy) + 1e-12
    return (s / g).astype(np.float32), (gx / g).astype(np.float32), (gy / g).astype(np.float32)


def side(sd, x, y):
    return np.sign(sd[int(y - Y0), int(x - X0)])


SEAMS = {
    'lid':   [(760, 2335), (1350, 2468), (1965, 2372)],       # where the lower lid meets the cheek
    'nose':  [(700, 2180), (668, 2600), (705, 3000)],         # along the side of the nose
    'bone':  [(700, 2800), (1300, 2595), (1975, 2508)],       # under the cheekbone, above the index fingertip
    'naso':  [(1060, 2690), (965, 2850), (905, 3000)],        # down towards the nasolabial line
}
F = {k: plane_seam(v) for k, v in SEAMS.items()}
A_IN = (1200, 2530); B_IN = (820, 2900)                       # a point inside each panel
sg = {k: side(F[k][0], *A_IN) for k in ('lid', 'nose', 'bone')}
sg['naso'] = side(F['naso'][0], *B_IN)


def s_in(k):
    """signed distance, positive on the panel's side"""
    return F[k][0] * sg[k]


# where each seam runs: it stops where it meets another (the groove there covers the join) and at the picture's edge
# (a plane meets the curved face twice, so each test is only made near the junction it is for)
near_nose = xx < 1300; near_lid = yy < 2700
in_nose = np.where(near_nose, smooth(-1.0, 1.0, s_in('nose')), 1).astype(np.float32)
in_lid = np.where(near_lid, smooth(-1.0, 1.0, s_in('lid')), 1).astype(np.float32)
below_bone = np.where(xx < 1500, smooth(-1.0, 1.0, -s_in('bone')), 0).astype(np.float32)
valid = {
    'lid':  in_nose * smooth(500, 700, xx),
    'nose': in_lid * smooth(560, 620, xx),
    'bone': in_nose * smooth(500, 700, xx),
    'naso': below_bone * in_nose,
}
for k in valid:                                               # and only near its own control points (one branch)
    xs, ys = zip(*SEAMS[k])
    valid[k] = valid[k] * smooth(min(xs) - 420, min(xs) - 300, xx) * (1 - smooth(max(xs) + 300, max(xs) + 420, xx)) \
        * smooth(min(ys) - 420, min(ys) - 300, yy) * (1 - smooth(max(ys) + 300, max(ys) + 420, yy))


def wobble(t, seed, amp=0.25):
    r = np.random.default_rng(seed); k = np.arange(0, 4000, 40.0); v = r.normal(0, 1, len(k))
    return amp * np.interp(t, k, np.convolve(v, np.ones(3) / 3, 'same')).astype(np.float32)


# half-width of each groove along its length: about 1.4 px, opening wider in two places
hw = {
    'lid':  1.45 + wobble(xx, 1) + 1.9 * smooth(860, 980, xx) * (1 - smooth(1100, 1240, xx)),
    'nose': 1.30 + wobble(yy, 2),
    'bone': 1.45 + wobble(xx, 3) + 3.6 * smooth(1760, 1960, xx),
    'naso': 1.25 + wobble(yy, 4),
}

fingers = np.maximum(*(cv2.GaussianBlur(np.asarray(cv2.fillPoly(np.zeros((H, W), np.uint8),
                       [((np.asarray(p, float) - [X0, Y0]) * 16).astype(np.int32)], 255, cv2.LINE_AA, shift=4), np.float32) / 255,
                       (0, 0), 1.4) for p in (L.FINGER_MID, L.FINGER_IDX)))
# the middle finger's traced outline runs a few px inside its real edge here: grow it out to the edge the photo shows
# (the finger is bright, the crevice beside it dark)
g_src = cv2.GaussianBlur(src8.astype(np.float32).mean(-1), (0, 0), 1.0)
mid = (cv2.fillPoly(np.zeros((H, W), np.uint8), [((np.asarray(L.FINGER_MID, float) - [X0, Y0]) * 16).astype(np.int32)],
                    255, cv2.LINE_AA, shift=4) > 127).astype(np.uint8)
grown = cv2.dilate(mid, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (61, 61))).astype(np.float32)
bright = smooth(62, 105, g_src) * grown * (xx > 1900)
bright = cv2.morphologyEx((bright > 0.5).astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)).astype(np.float32)
fingers = np.maximum(fingers, cv2.GaussianBlur(bright, (0, 0), 1.2))
fin_out = cv2.distanceTransform((fingers < 0.5).astype(np.uint8), cv2.DIST_L2, 5).astype(np.float32)

# ── the panels' surface: the photo's own skin, a touch smoother, a faint sheen where the key light already falls ──
nose2 = np.where(near_nose, smooth(-1, 2, s_in('nose')), 1) * smooth(560, 620, xx)    # (and not the plane's far branch)
pA = smooth(-1, 2, s_in('lid')) * nose2 * smooth(-1, 2, s_in('bone')) * (xx < 2300)
pB = np.where(xx < 1500, smooth(-1, 2, -s_in('bone')), 0) * nose2 * smooth(-1, 2, s_in('naso'))
panel = np.clip(pA + pB, 0, 1) * (1 - fingers)
# each panel is its own moulding: its skin sits a pixel or two off the skin beside it, so the pores do not run on
# across the seam as they would over a drawn line
def shifted(dx, dy):
    return cv2.warpAffine(P, np.float32([[1, 0, dx], [0, 1, dy]]), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)


Ps = shifted(1.6, -1.1) * np.clip(pA, 0, 1)[..., None] + shifted(-1.3, 1.2) * np.clip(pB, 0, 1)[..., None]
Ps = Ps + P * (1 - np.clip(pA + pB, 0, 1))[..., None]
low = cv2.GaussianBlur(Ps, (0, 0), 2.2)
toned = low + (Ps - low) * 0.62                                # pores softened, not removed
hvec = l3 + np.array([0, 0, 1.0]); hvec /= np.linalg.norm(hvec)
spec = np.clip(N3 @ hvec, 0, 1).astype(np.float32) ** 36
keylit = np.clip((lum_lp - np.percentile(lum_lp, 40)) / (np.percentile(lum_lp, 99) - np.percentile(lum_lp, 40)), 0, 1)
sheen = 0.11 * spec * keylit ** 1.5
toned = toned + sheen[..., None] * lum_lp[..., None] * np.array([1.0, 0.95, 0.91], np.float32) * 2.2
img = P * (1 - panel[..., None]) + toned * panel[..., None]

# ── the grooves: one gain map and one added-light map, built from exact distances, then put to the photo's focus ──
gain = np.ones((H, W), np.float32); add = np.zeros((H, W), np.float32)
core_all = np.zeros((H, W), np.float32); metal_a = np.zeros((H, W), np.float32); metal_c = np.zeros((H, W, 3), np.float32)
strip = np.asarray(Image.open(os.path.join(RDIR, 'strip.png')).convert('RGB'), np.float32) / 255
strip = cv2.resize(lin(strip), (strip.shape[1] // 2, strip.shape[0] // 2), interpolation=cv2.INTER_AREA)   # rendered at 2x
smed = float(np.median(strip.mean(-1)))
for k, (sd, nx, ny) in F.items():
    v = valid[k]; d = np.abs(sd); w = hw[k]
    toward = nx * LIGHT2[0] + ny * LIGHT2[1]                   # >0: the seam's distance grows towards the light
    near = (sd * toward) > 0                                   # this side of the groove is the one nearer the light
    face = 0.4 + 0.6 * np.abs(toward)
    R = 4.5                                                    # the panels' edges are rounded off over a few px
    e = np.clip((d - w) / R, 0, 1); shoulder = (d > w - 0.5) * (1 - e)
    core = (1 - smooth(w - 0.55, w + 0.55, d)) * v
    # the edge nearer the light rolls away from it into the groove; the far edge rolls towards it and catches a lip
    occ = np.where(near, 0.42 * face * shoulder ** 1.6, 0.12 * shoulder ** 2.5) * v
    lip = np.where(~near, 0.62 * face * np.exp(-((d - w - 1.0) / 0.75) ** 2), 0) * v
    gain = gain * (1 - occ) * (1 - 0.68 * core)
    add = np.maximum(add, lip)
    core_all = np.maximum(core_all, core)
    # where the groove opens wider than a hairline: the panels' walls (the far one lit, the near one in shadow) and, between
    # them, the steel bed, lit on its far half and in the near wall's shadow on the near half
    wide = smooth(2.2, 3.2, w) * core
    if wide.max() > 0:
        t = (xx - X0) if k in ('lid', 'bone') else (yy - Y0)
        across = np.where(near, -d, d)                         # px from the centre, positive towards the far (lit) wall
        mx = np.clip(t - (1500 if k == 'bone' else 600), 0, strip.shape[1] - 1).astype(np.float32)
        my = np.clip(strip.shape[0] / 2 + sd, 0, strip.shape[0] - 1).astype(np.float32)
        bed = cv2.remap(strip, mx, my, cv2.INTER_LINEAR)
        ww = np.clip(0.35 * (w - 1.5), 0, 3.0)
        inner = w - ww
        lit = 0.18 + 0.82 * smooth(-0.4 * inner, 0.6 * inner, across)
        expo = 0.9 * lum_lp / (smed + 1e-6)                   # as bright as the photo's light there allows
        mcol = bed * (expo * lit)[..., None]
        warm = cv2.GaussianBlur(P, (0, 0), 20); warm = warm / (warm.mean(-1, keepdims=True) + 1e-6)
        mcol = mcol * (1 + 0.3 * (warm - 1))                   # it reflects the skin round it
        wall = np.where(across > 0, 0.70, 0.18)[..., None] * img
        inw = smooth(inner + 0.5, inner - 0.5, d)[..., None]
        col = mcol * inw + wall * (1 - inw)
        metal_c = metal_c * (1 - wide[..., None]) + col * wide[..., None]
        metal_a = np.maximum(metal_a, wide)

# contact shadow where a seam runs in under a finger
near_seam = np.clip(core_all * 4, 0, 1)
contact = np.exp(-fin_out / 5.0) * cv2.GaussianBlur(near_seam, (0, 0), 6) * 3
gain = gain * (1 - 0.55 * np.clip(contact, 0, 1))

FOCUS = 0.85                                                   # the cheek's own softness, px
gain = cv2.GaussianBlur(gain, (0, 0), FOCUS); add = cv2.GaussianBlur(add, (0, 0), FOCUS)
img = img * gain[..., None] + add[..., None] * cv2.GaussianBlur(lum_lp, (0, 0), 3)[..., None] * np.array([1.0, 0.95, 0.91], np.float32) * 1.5

# ── the steel in the wide stretches, and the rivets ──
ma = cv2.GaussianBlur(metal_a, (0, 0), FOCUS)
mc = cv2.GaussianBlur(metal_c, (0, 0), FOCUS)
img = img * (1 - ma[..., None]) + mc

riv = np.asarray(Image.open(os.path.join(RDIR, 'rivet.png')).convert('RGBA'), np.float32) / 255
riv = cv2.resize(riv, (26, 26), interpolation=cv2.INTER_AREA)
rc = lin(riv[..., :3]); ra = riv[..., 3]
rmed = float(np.median(rc.mean(-1)[ra > 0.9]))


def seam_point(k, x=None, y=None):
    sd = F[k][0]
    if x is not None:
        col = np.abs(sd[:, int(x - X0)]) + (valid[k][:, int(x - X0)] < 0.5) * 1e6; iy = int(np.argmin(col)); return x, iy + Y0
    row = np.abs(sd[int(y - Y0), :]) + (valid[k][int(y - Y0), :] < 0.5) * 1e6; ix = int(np.argmin(row)); return ix + X0, y


RIVETS = [('lid', dict(x=1500)), ('bone', dict(x=1200)), ('bone', dict(x=1600))]
r_lay = np.zeros((H, W, 3), np.float32); r_a = np.zeros((H, W), np.float32)
for k, at in RIVETS:
    x, y = seam_point(k, **at)
    sd, nx, ny = F[k]
    ix, iy = int(x - X0), int(y - Y0)
    off = 14.0 * sg[k]
    cx, cy = x + nx[iy, ix] * off, y + ny[iy, ix] * off      # on the panel's side, clear of the groove
    px, py = int(round(cx - X0)) - 13, int(round(cy - Y0)) - 13
    fx, fy = cx - X0 - 13 - px, cy - Y0 - 13 - py
    M = np.float32([[1, 0, fx], [0, 1, fy]])
    a = cv2.warpAffine(ra, M, (26, 26)); c = cv2.warpAffine(rc, M, (26, 26))
    e = 1.1 * float(lum_lp[iy, ix]) / (rmed + 1e-6)
    lo = float(lum_lp[iy, ix]); c = c * e; c = c / (1 + c / (2.6 * lo))      # highlights roll off, never clip
    wc = P[iy, ix] / (P[iy, ix].mean() + 1e-6); c = c * (1 + 0.35 * (wc - 1))       # and take the skin's warmth
    r_lay[py:py + 26, px:px + 26] = r_lay[py:py + 26, px:px + 26] * (1 - a[..., None]) + c * a[..., None]
    r_a[py:py + 26, px:px + 26] = np.maximum(r_a[py:py + 26, px:px + 26], a)
ring = np.clip(cv2.dilate(r_a, np.ones((3, 3), np.uint8)) - r_a, 0, 1)
shadow = np.roll(np.roll(cv2.GaussianBlur(r_a, (0, 0), 1.8), 2, 0), 2, 1) * 0.8 + cv2.GaussianBlur(ring, (0, 0), 0.7) * 0.9
img = img * (1 - 0.45 * shadow[..., None] * (1 - r_a[..., None]))
ra_b = cv2.GaussianBlur(r_a, (0, 0), FOCUS)
img = img * (1 - ra_b[..., None]) + cv2.GaussianBlur(r_lay * r_a[..., None], (0, 0), FOCUS)

# ── the photo's grain on everything added, matched per brightness band (measured on the untouched skin) ──
out8 = srgb(img) * 255
g8 = src8.astype(np.float32).mean(-1)
hp = g8 - cv2.GaussianBlur(g8, (0, 0), 1.0)
skin = (fingers < 0.01) & (np.hypot(xx - L.IRIS[0], yy - L.IRIS[1]) > 420) & (core_all < 0.01)
lv = cv2.GaussianBlur(g8, (0, 0), 3)
bands = np.linspace(0, 255, 9)
sig = []
for a_, b_ in zip(bands[:-1], bands[1:]):
    m = skin & (lv >= a_) & (lv < b_)
    sig.append(1.4826 * np.median(np.abs(hp[m])) if m.sum() > 500 else np.nan)
sig = np.array(sig); centres = (bands[:-1] + bands[1:]) / 2
ok = ~np.isnan(sig); sig_at = lambda v: np.interp(v, centres[ok], sig[ok])
n = cv2.GaussianBlur(rng.standard_normal((H, W)).astype(np.float32), (0, 0), 0.55)
cal = 1.4826 * np.median(np.abs(n - cv2.GaussianBlur(n, (0, 0), 1.0)))
n = n / cal                                                    # now its fine-scale spread is 1, measured as the photo's was
synth = np.clip(np.maximum(np.maximum(ma, ra_b), core_all * 0.8), 0, 1)
lv_out = cv2.GaussianBlur(out8.mean(-1), (0, 0), 3)
out8 = out8 + (n * sig_at(lv_out) * synth)[..., None] * np.array([1.0, 0.97, 0.95], np.float32)
# the fingers, untouched, in front
out8 = out8 * (1 - fingers[..., None]) + src8.astype(np.float32) * fingers[..., None]
res = np.clip(out8 + 0.5, 0, 255).astype(np.uint8)
Image.fromarray(res).save(os.path.join(OUT, 'home-light-raw3.png'))
print('grain (8-bit, per band centre):', {int(c): round(float(s), 2) for c, s in zip(centres, sig) if not np.isnan(s)})

# a difference mask against the source: where anything changed, and by how much
diff = np.abs(res.astype(np.int16) - src8.astype(np.int16)).max(-1)
Image.fromarray(np.clip(diff * 8, 0, 255).astype(np.uint8)).save(os.path.join(OUT, 'home-diff3-x8.png'))
Image.fromarray(((diff > 2) * 255).astype(np.uint8)).save(os.path.join(OUT, 'home-diffmask3.png'))
print('wrote', OUT, 'changed px (>2):', int((diff > 2).sum()))
