"""Dystopia, Home round 5: the composite on the low-angle photo (black and white), from scene5.py's renders.

  python -I tools/dystopia/comp5.py prep  <photo.jpg> <render dir>
  python -I tools/dystopia/comp5.py final <photo.jpg> <render dir> <out dir> [tag.png]

prep   needs s0.exr. Works out the exposure (the render's light -> the photo's, expo.json) and writes albedo.exr: her skin's
       own tone, the photo over s0 with the eye and the lashes filled in, which scene5.py's s1 puts on the hatches' skin.
final  needs aux-pos.exr, aux-nor.exr, s0.exr, s1.exr, mask.exr, depth.exr, film.exr, seams5.json and expo.json; tag.png is
       round 4's tag render (parts4.py tag). Writes, as round 4 did: home-raw5.png (the band at full size), the band at
       1920 and at 1360 wide (the page's size), 100% crops beside the source, a 25% side-by-side and a difference mask.

What final does, in order:
  1. takes out the brow's stray hairs above the steel (a push-pull fill; grain goes back on in step 9)
  2. closed panels: the photo's own pixels, each a little lighter or darker as a flat plane there would be lit; fine
     scuffs on the older ones, mostly near their edges
  3. their seams, along her face (scene5.py seams): black inside, 2 to 3 px of lit far wall on the side the camera looks
     into, wider at the corners and narrower where the face turns away; a little occlusion round them
  4. her skin round the hardware: the photo times s1 / s0 (the hatches' and the steel's shadows, the opening's edge)
  5. the hardware from s1 at the photo's exposure; the cavity goes to black with depth
  6. the film: a thin haze, its reflection (the peeled corner's fold catches the window), a fine light edge
  7. the tag, then her hair back on top (a matte from the photo: full over the hair's mass, strand by strand at its edge)
  8. the synthetic parts blurred to the photo's focus, 9. grain matched to the photo's
"""
import sys, os, site, json, math
os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
sys.path.append(site.getusersitepackages())
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import cv2
import layout5 as L

STAGE, PHOTO, RDIR = sys.argv[1], sys.argv[2], sys.argv[3]
BX0, BY0, BX1, BY1 = L.BAND
WY1 = BY1 + 60
src8 = cv2.imread(PHOTO, cv2.IMREAD_GRAYSCALE)
SRC = src8[:WY1].astype(np.float32) / 255.0
H, W = SRC.shape
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
l2 = np.array([L.LIGHT3[0], -L.LIGHT3[1]]); LX, LY = l2 / np.linalg.norm(l2)       # towards the light, in the picture


def lin(s): return np.clip(s, 0, None) ** 2.2
def srgb(l): return np.clip(l, 0, None) ** (1 / 2.2)
def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
def blur(a, s): return cv2.GaussianBlur(a, (0, 0), s)


def exr(name):
    """a band render (Blender's B, G, R, A) laid into the work area's frame"""
    im = cv2.imread(os.path.join(RDIR, name), cv2.IMREAD_UNCHANGED).astype(np.float32)
    out = np.zeros((H, W, im.shape[2]), np.float32)
    h, w = min(im.shape[0], BY1 - BY0), min(im.shape[1], BX1 - BX0)
    out[BY0:BY0 + h, BX0:BX0 + w] = im[:h, :w]
    return out


def gray(im): return im[..., :3].mean(2)


def fill_poly(poly, val=1.0):
    m = np.zeros((H, W), np.float32)
    cv2.fillPoly(m, [np.round(np.asarray(poly, np.float32) * 16).astype(np.int32)], val, lineType=cv2.LINE_AA, shift=4)
    return m


def pushpull(v, known):
    I = [v * known]; Wt = [known.astype(np.float32)]
    while min(I[-1].shape) > 6:
        h, w = I[-1].shape
        I.append(cv2.resize(I[-1], (w // 2, h // 2), interpolation=cv2.INTER_AREA))
        Wt.append(cv2.resize(Wt[-1], (w // 2, h // 2), interpolation=cv2.INTER_AREA))
    est = I[-1] / np.maximum(Wt[-1], 1e-6)
    for k in range(len(I) - 2, -1, -1):
        h, w = I[k].shape
        up = blur(cv2.resize(est, (w, h), interpolation=cv2.INTER_LINEAR), 1.2)
        wk = np.clip(Wt[k] * 2.0, 0, 1)
        est = (I[k] / np.maximum(Wt[k], 1e-6)) * wk + up * (1 - wk)
    return est


def spectral(donor, shape, seed, win=128):
    """a field of the given shape with the donor's radial spectrum (and unit spread)"""
    psd = np.zeros((win, win))
    for y in range(0, donor.shape[0] - win + 1, win // 2):
        for x in range(0, donor.shape[1] - win + 1, win // 2):
            psd += np.abs(np.fft.fft2(donor[y:y + win, x:x + win] * np.outer(np.hanning(win), np.hanning(win)))) ** 2
    r_d = np.hypot(np.fft.fftfreq(win)[:, None], np.fft.fftfreq(win)[None, :])
    bins = np.linspace(0, 0.71, 80); dig = np.digitize(r_d.ravel(), bins)
    prof = np.array([np.sqrt(psd.ravel()[dig == i].mean()) if np.any(dig == i) else 0 for i in range(len(bins) + 1)])
    prof[0] = 0
    h, w = shape
    nf = np.fft.fft2(np.random.default_rng(seed).standard_normal((h, w)))
    r = np.hypot(np.fft.fftfreq(h)[:, None], np.fft.fftfreq(w)[None, :])
    g = np.real(np.fft.ifft2(nf * prof[np.digitize(r, bins)])).astype(np.float32)
    return g / g.std()


def chaikin(poly, n=2):
    P = np.asarray(poly, float)
    for _ in range(n):
        Q = np.roll(P, -1, 0); R = np.empty((2 * len(P), 2)); R[0::2] = 0.75 * P + 0.25 * Q; R[1::2] = 0.25 * P + 0.75 * Q
        P = R
    return P


# the forehead above the band, clean skin: its grain (finer than 4 px) and its unevenness (4 to 24 px)
DON = SRC[0:128, 1950:3200].astype(np.float64)
don_grain = DON - cv2.GaussianBlur(DON, (0, 0), 4)
don_mid = cv2.GaussianBlur(DON, (0, 0), 2.5) - cv2.GaussianBlur(DON, (0, 0), 24)
MID_SD = float(don_mid[24:-24, 24:-24].std())
OPEN = chaikin(L.OPENING, 2)
Ps = lin(SRC)

# ═══════════════════ prep: the exposure and her skin's own tone for the hatches ═══════════════════
if STAGE == 'prep':
    s0 = exr('s0.exr'); S0 = gray(s0); A0 = s0[..., 3]
    face = (A0 > 0.999) & (S0 > 0.02) & (SRC > 0.4)
    face[:, :600] = False; face[:, 3200:] = False; face[:BY0] = False
    ratio = Ps[face] * 0.5 / S0[face]
    k = float(np.median(ratio) / 0.45)
    # the eye (its fissure, lashes and all), filled with the skin round it; and s0 there carried in from round it too (the
    # head is open at the eye, so s0 shows the eyeball)
    eye = np.vstack([L.TRACE['eyeL_upper'], L.TRACE['eyeL_lower'][::-1]])
    fm = blur(cv2.dilate(fill_poly(eye), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (131, 211))), 8)
    F = pushpull(SRC, (fm < 0.02).astype(np.float32))
    F = blur(F, 3.0) + spectral(don_mid, (H, W), 6) * MID_SD / 255.0 + spectral(don_grain, (H, W), 7) * 5.5 / 255.0
    filled = SRC * (1 - fm) + F * fm
    em = blur(cv2.dilate(fill_poly(eye), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41))), 6)
    S0f = S0 * (1 - em) + blur(pushpull(S0, ((em < 0.02) & (A0 > 0.999)).astype(np.float32)), 4) * em
    alb = lin(filled) * 0.5 / np.maximum(k * S0f, 1e-4)
    alb = np.where((A0 > 0.5) & (S0f > 0.01), np.clip(alb, 0, 1), 0.45).astype(np.float32)
    band = alb[BY0:BY1, BX0:BX1]
    cv2.imwrite(os.path.join(RDIR, 'albedo.exr'), np.repeat(band[..., None], 3, 2))
    cv2.imwrite(os.path.join(RDIR, 'albedo-check.png'), (srgb(np.clip(band * 0.9, 0, 1)) * 255).astype(np.uint8))
    json.dump({'k': k}, open(os.path.join(RDIR, 'expo.json'), 'w'))
    print('exposure k = %.3f (median skin albedo 0.45); albedo.exr written' % k)
    raise SystemExit

OUT = sys.argv[4]
TAG = sys.argv[5] if len(sys.argv) > 5 else None
os.makedirs(OUT, exist_ok=True)
k = json.load(open(os.path.join(RDIR, 'expo.json')))['k']
G = spectral(don_grain, (H, W), 5)
Mn = spectral(don_mid, (H, W), 6) * MID_SD

s0 = exr('s0.exr'); s1 = exr('s1.exr'); mk_ = exr('mask.exr'); dp = exr('depth.exr'); fl = exr('film.exr')
pos = exr('aux-pos.exr'); nor = exr('aux-nor.exr')
S0, S1 = gray(s0), gray(s1)
aS = np.clip(mk_[..., 2], 0, 1)                       # skin (red)
aP = np.clip(mk_[..., 1] + mk_[..., 0], 0, 1)         # parts (green) and the hatches' skin (blue)
aH = np.clip(mk_[..., 0], 0, 1)                       # the hatches' skin: the photo's own grain is in it already
POS = pos[..., 2::-1] / np.maximum(pos[..., 3:4], 1e-6)          # x, y, z (camera mm)
NOR = nor[..., 2::-1] / np.maximum(nor[..., 3:4], 1e-6)
NOR = NOR / np.maximum(np.linalg.norm(NOR, axis=2, keepdims=True), 1e-6)
FACE = pos[..., 3] > 0.5
LIGHT = np.array(L.LIGHT3) / np.linalg.norm(L.LIGHT3)

# ── 1. the brow's stray hairs above the steel ──
b1 = blur(SRC, 1.2)
skin = blur(SRC, 12)               # the skin's own level, the hairs left out (a local maximum would be too light: the
for _ in range(3):                 # fill came out in pale blotches)
    clean = (b1 > skin - 10 / 255).astype(np.float32)
    skin = blur(SRC * clean, 12) / np.maximum(blur(clean, 12), 1e-3)
dark = smooth(16 / 255, 30 / 255, skin - b1)
reach = np.zeros((H, W), np.uint8)
top = L.offset_line(L.BROW_TOP, -95); bot = L.offset_line(L.BROW_TOP, 30)
cv2.fillPoly(reach, [np.array(top + bot[::-1], np.int32)], 1)
reach[250:560, 1980:2200] = 1
reach[:, 3285:] = 0
reach = blur(reach.astype(np.float32), 6)
featm = cv2.dilate((dark * reach > 0.5).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
fillm = np.clip(blur(featm.astype(np.float32), 1.5), 0, 1)
Fh = pushpull(SRC, (fillm < 0.02).astype(np.float32))
Fh = blur(Fh, 3.0) + Mn / 255.0
base = SRC * (1 - fillm) + Fh * fillm
synth = fillm.copy()
Lb = lin(base)

# ── 2. closed panels: a little of a flat plane's light ──
seams = json.load(open(os.path.join(RDIR, 'seams5.json')))
SKIP = set(map(tuple, L.OPENING)) | set(map(tuple, L.BROW_TOP)) | set(map(tuple, L.BROW_BOT))
rng = np.random.default_rng(5)
for name, d in seams.items():
    loop = np.vstack([np.array(e)[:-1] for e in d['edges']])
    loop = [(x, y + 160 if y >= BY1 - 1 else y) for x, y in loop]          # edges on the band's bottom go out of it
    cov = fill_poly(loop) * FACE
    if cov.sum() < 100: continue
    nm = (NOR * cov[..., None]).sum((0, 1)); nm = nm / np.linalg.norm(nm)
    lit = np.clip(NOR @ LIGHT, 0.08, None)
    f = np.clip(max(nm @ LIGHT, 0.08) / lit, 0.75, 1.25)
    step = 1.0 + (0.0 if d['filmed'] else rng.uniform(-0.035, 0.035))
    Lb = Lb * (1 + cov * ((1 + 0.35 * (f - 1)) * step - 1))
    if d['filmed']: continue
    # the older panels' wear: fine scuffs, most of them near the edges, running roughly along them
    lp = np.array(loop, np.float32); per = np.r_[0, np.cumsum(np.hypot(*np.diff(np.vstack([lp, lp[:1]]), axis=0).T))]
    scr = np.zeros((H, W), np.float32)
    for _ in range(14):
        sp = rng.uniform(0, per[-1]); i = min(np.searchsorted(per, sp) - 1, len(lp) - 1); i = max(i, 0)
        a, b = lp[i], lp[(i + 1) % len(lp)]; t = (sp - per[i]) / max(per[i + 1] - per[i], 1e-3)
        q = a + (b - a) * t; tg = (b - a) / max(np.linalg.norm(b - a), 1e-3); nn = np.array([-tg[1], tg[0]])
        if cov[int(min(max(q[1] + nn[1] * 30, 0), H - 1)), int(min(max(q[0] + nn[0] * 30, 0), W - 1))] < 0.5: nn = -nn
        p0 = q + nn * rng.uniform(25, 140)
        ang = math.atan2(tg[1], tg[0]) + rng.normal(0, 0.35); ln = rng.uniform(30, 150); bend = rng.normal(0, 0.004)
        pts = [p0 + ln * s * np.array([math.cos(ang + bend * ln * s), math.sin(ang + bend * ln * s)]) for s in np.linspace(0, 1, 12)]
        cv2.polylines(scr, [np.round(np.array(pts) * 16).astype(np.int32)], False, float(rng.uniform(0.5, 1.0)),
                      int(rng.choice([1, 2])), cv2.LINE_AA, 4)
    scr = blur(scr, 0.7) * cov
    Lb = Lb * (1 + 0.09 * scr)
    synth = np.maximum(synth, np.clip(scr * 1.5, 0, 1))

# ── 3. the seams ──
edges, seen = [], set()
for name, d in seams.items():
    cs = [tuple(map(round, c)) for c in d['corners']]
    for i, e in enumerate(d['edges']):
        a, b = cs[i], cs[(i + 1) % len(cs)]
        if a in SKIP and b in SKIP: continue
        key = tuple(sorted([a, b]))
        if key in seen: continue
        seen.add(key); edges.append(np.array(e, np.float32))
DIST = np.full((H, W), 1e9, np.float32); TX = np.zeros((H, W), np.float32); TY = np.zeros((H, W), np.float32)
SX = np.zeros((H, W), np.float32); SY = np.zeros((H, W), np.float32)
for e in edges:
    x0, y0 = max(int(e[:, 0].min()) - 40, 0), max(int(e[:, 1].min()) - 40, 0)
    x1, y1 = min(int(e[:, 0].max()) + 40, W), min(int(e[:, 1].max()) + 40, H)
    if x1 <= x0 or y1 <= y0: continue
    xs, ys = XX[y0:y1, x0:x1] + 0.5, YY[y0:y1, x0:x1] + 0.5
    best = DIST[y0:y1, x0:x1]
    for i in range(len(e) - 1):
        a, b = e[i], e[i + 1]; dv = b - a; ll = float(dv @ dv)
        if ll < 1e-6: continue
        t = np.clip(((xs - a[0]) * dv[0] + (ys - a[1]) * dv[1]) / ll, 0, 1)
        qx, qy = a[0] + t * dv[0], a[1] + t * dv[1]
        dist = np.hypot(xs - qx, ys - qy)
        upd = dist < best
        best[upd] = dist[upd]
        SX[y0:y1, x0:x1][upd] = (xs - qx)[upd]; SY[y0:y1, x0:x1][upd] = (ys - qy)[upd]
    DIST[y0:y1, x0:x1] = best
# which side the camera looks into: the view's run along the face, in the picture
V = -POS / np.maximum(np.linalg.norm(POS, axis=2, keepdims=True), 1e-6)
vn = (V * NOR).sum(2, keepdims=True)
Tv = V - vn * NOR
tix, tiy = Tv[..., 0], -Tv[..., 1]
tl = np.maximum(np.hypot(tix, tiy), 1e-6); tix, tiy = tix / tl, tiy / tl
# the gap's half-width: GAP / 2, varied along the seams, wider at corners, narrower where the face turns away
corner = np.zeros((H, W), np.float32)
for d in seams.values():
    for vx, vy in d['corners']:
        x0, x1 = int(max(vx - 90, 0)), int(min(vx + 90, W)); y0, y1 = int(max(vy - 90, 0)), int(min(vy + 90, H))
        if x1 <= x0 or y1 <= y0: continue
        r2 = (XX[y0:y1, x0:x1] - vx) ** 2 + (YY[y0:y1, x0:x1] - vy) ** 2
        corner[y0:y1, x0:x1] = np.maximum(corner[y0:y1, x0:x1], np.exp(-r2 / (2 * 28.0 ** 2)))
vary = blur(rng.standard_normal((H, W)).astype(np.float32), 70); vary = vary / vary.std()
fs = 0.6 + 0.4 * np.clip(np.abs(vn[..., 0]), 0, 1)
HW = L.GAP / 2 * (1 + 0.22 * np.clip(vary, -1.5, 1.5)) * (1 + 0.5 * corner) * np.where(FACE, fs, 1.0)
gap = smooth(HW + 0.7, HW - 0.7, DIST)
side = SX * tix + SY * tiy                         # < 0: the far side, whose wall the camera sees
WALL = 2.6
wall = gap * smooth(HW - WALL - 0.7, HW - WALL + 0.7, DIST) * smooth(0.5, -0.5, side)
BLACK = lin(np.float32(20 / 255))
local = blur(Lb, 12)
ao = 1 - 0.16 * blur(gap, 5.0)
Lb = Lb * ao
Lb = Lb * (1 - gap) + gap * (BLACK * (1 - wall) + wall * 0.42 * local)
synth = np.maximum(synth, gap)

# ── 4. her skin round the hardware: times s1 / s0 ──
near = cv2.dilate((aP > 0.02).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (301, 301)))
near = blur(near.astype(np.float32), 40)
ratio = blur(S1, 1.0) / np.maximum(blur(S0, 1.0), 1e-4)
ratio = np.where(S0 > 1e-3, np.clip(ratio, 0.08, 1.4), 1.0)
ratio = 1 + (ratio - 1) * near
skinpure = (aS > 0.995) & (aP < 0.005)
Lb = Lb * ratio
synth = np.maximum(synth, np.clip(np.abs(ratio - 1) * 6, 0, 1) * near)

# ── 5. the hardware ──
S1skin = pushpull(S1, skinpure.astype(np.float32))
partp = np.clip(S1 - aS * S1skin, 0, None)             # the parts' own light, premultiplied
h = dp[..., 0] / np.maximum(dp[..., 3], 1e-6) - 100.0  # height above the socket's face (mm)
inside = blur(fill_poly(OPEN), 6)
fall = np.exp(-np.clip(-h - 11.0, 0, None) / 8.0)
partp = partp * (1 - inside + inside * fall)
Lb = Lb * (1 - aP) + k * partp
synth = np.maximum(synth, aP)

# ── 6. the film ──
fa = np.clip(fl[..., 3], 0, 1); fr = gray(fl)
haze = 0.04 * fa * (1 + 0.25 * blur(rng.standard_normal((H, W)).astype(np.float32), 30) / 0.02 * 0.02)
# its reflection: the window's broad sheen on the flat film kept faint (at full strength it read as paper), the bright
# fold and the tab's edge kept
rf = k * fr; med = float(np.median(rf[fa > 0.5])) if np.any(fa > 0.5) else 0.0
rf = 0.45 * rf + 0.55 * np.clip(rf - 1.5 * med, 0, None)
Lb = Lb * (1 - haze) + haze * lin(np.float32(0.82)) + rf
fe = (fa > 0.5).astype(np.uint8)
edge = (cv2.dilate(fe, np.ones((3, 3), np.uint8)) - cv2.erode(fe, np.ones((3, 3), np.uint8))).astype(np.float32)
Lb = Lb + 0.02 * blur(edge, 0.7) * blur(Lb, 6) / np.maximum(blur(Lb, 6), 1e-3) * 0.6
synth = np.maximum(synth, np.clip(fa * 0.6 + np.clip(k * fr * 20, 0, 1), 0, 1))


# ── 7. the tag (round 4's render), then her hair back on top ──
def over(Lb, synth, prem, a, box, shadow=None):
    x0, y0, x1, y1 = [int(v) for v in box]
    cx0, cy0, cx1, cy1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
    sx, sy = cx0 - x0, cy0 - y0
    p = prem[sy:sy + cy1 - cy0, sx:sx + cx1 - cx0]; aa = a[sy:sy + cy1 - cy0, sx:sx + cx1 - cx0]
    if shadow:
        dist, sig, kk = shadow
        Mx = np.float32([[1, 0, -LX * dist], [0, 1, -LY * dist]])
        pad = int(dist + 4 * sig + 4)
        big = np.zeros((cy1 - cy0 + 2 * pad, cx1 - cx0 + 2 * pad), np.float32)
        big[pad:-pad, pad:-pad] = aa
        sh = blur(cv2.warpAffine(big, Mx, big.shape[::-1]), sig)
        ys, xs = slice(max(cy0 - pad, 0), min(cy1 + pad, H)), slice(max(cx0 - pad, 0), min(cx1 + pad, W))
        sh = sh[ys.start - (cy0 - pad):ys.stop - (cy0 - pad), xs.start - (cx0 - pad):xs.stop - (cx0 - pad)]
        Lb[ys, xs] *= 1 - kk * sh
    Lb[cy0:cy1, cx0:cx1] = p + Lb[cy0:cy1, cx0:cx1] * (1 - aa)
    synth[cy0:cy1, cx0:cx1] = np.maximum(synth[cy0:cy1, cx0:cx1], aa)


if TAG and os.path.exists(TAG):
    cx, cy = L.TAG_C; box = (cx - 150, cy - 140, cx + 150, cy + 140)
    im = cv2.imread(TAG, cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535
    c = im[..., :3].mean(2); a = im[..., 3]
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4) * 4.0
    c = np.where(c > 0.72, 0.72 + 0.28 * (1 - np.exp(-(c - 0.72) / 0.28)), c)
    size = (box[2] - box[0], box[3] - box[1])
    pr, al = cv2.resize(c * a, size, interpolation=cv2.INTER_AREA), cv2.resize(a, size, interpolation=cv2.INTER_AREA)
    # lit as her skin there is (the temple is darker than the tag's own render)
    tone = float(np.median(Lb[box[1]:box[3], box[0]:box[0] + 60])) / 0.30
    over(Lb, synth, pr * min(max(tone, 0.5), 1.0) * 0.95, al, box, shadow=(4, 2.5, 0.6))

# the hair: how much of each pixel is hair, by mixing in linear light: the photo = a * hair + (1 - a) * the skin behind it,
# the skin behind carried in from the bare skin round it. Over the hair's mass it is all hair; at its edge, strand by strand
he = np.array(L.HAIR_EDGE, np.float32)
edge_x = np.interp(YY[:, 0], he[:, 1], he[:, 0])[:, None]
# the skin behind: a closing (lighter than any strand narrower than 31 px), so the temple's shadow stays skin
cl = cv2.morphologyEx(blur(SRC, 2.0), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31)))
skin_l = lin(blur(cl, 4))
HAIR_L = lin(np.float32(30 / 255))
a_h = np.clip((skin_l - blur(Ps, 1.2)) / np.maximum(skin_l - HAIR_L, 1e-3), 0, 1)
a_h = smooth(0.2, 0.8, a_h)
mass = smooth(10, 60, XX - edge_x)                          # inside the hair's mass on her left
zone = np.maximum(smooth(-110, -40, XX - edge_x), smooth(760, 700, XX))
steelm = blur(fill_poly(L.BROW_TOP + L.BROW_BOT[::-1]), 3)   # the brow's own tail hairs stay under the steel; only the
zone = zone * (1 - steelm * (1 - smooth(-60, -25, XX - edge_x)))   # head hair's strands next to its mass come over it
a_h = np.maximum(a_h * zone, mass)
Lb = Ps + (1 - a_h) * (Lb - Ps)
synth *= 1 - a_h

# ── 8. focus ──
S = srgb(Lb)
S = S * (1 - synth) + blur(S, 0.85) * synth

# ── 9. grain: the forehead's own texture, as strong as the photo's at each brightness ──
level = np.clip(S, 0, 1) * 255
sd_lvl = np.interp(level, [20, 40, 90, 130, 185, 235, 255], [4.2, 4.6, 6.2, 7.0, 7.4, 5.5, 3.0]).astype(np.float32)
S = S + G * sd_lvl / 255.0 * np.sqrt(np.clip(synth - aH, 0, 1))
S = np.clip(S, 0, 1)

# ── out ──
band = (S[BY0:BY1, BX0:BX1] * 255 + 0.5).astype(np.uint8)
srcb = src8[BY0:BY1, BX0:BX1]
cv2.imwrite(os.path.join(OUT, 'home-raw5.png'), band)
rs = lambda im, w: cv2.resize(im, (w, round(w * im.shape[0] / im.shape[1])), interpolation=cv2.INTER_AREA)
cv2.imwrite(os.path.join(OUT, 'home-raw5-band-1920.png'), rs(band, 1920))
cv2.imwrite(os.path.join(OUT, 'home-source5-band-1920.png'), rs(srcb, 1920))
cv2.imwrite(os.path.join(OUT, 'home-raw5-page-1360.png'), rs(band, 1360))
q = lambda im: cv2.resize(im, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA)
cv2.imwrite(os.path.join(OUT, 'home-compare5-25pct.png'),
            np.vstack([q(srcb), np.full((12, q(band).shape[1]), 255, np.uint8), q(band)]))
CROPS = {'socket': (1980, 150, 3340, 1560), 'brow': (1980, 100, 3420, 700), 'undereye': (540, 460, 1830, 1748),
         'tag-hair': (3060, 440, 3700, 1060)}
for name, (x0, y0, x1, y1) in CROPS.items():
    a8 = (S[y0:y1, x0:x1] * 255 + 0.5).astype(np.uint8); b8 = src8[y0:y1, x0:x1]
    cv2.imwrite(os.path.join(OUT, 'home-raw5-100-%s.png' % name), a8)
    cv2.imwrite(os.path.join(OUT, 'home-compare5-100pct-%s.png' % name),
                np.hstack([b8, np.full((a8.shape[0], 12), 255, np.uint8), a8]))
d = np.abs(S - SRC)[BY0:BY1, BX0:BX1] * 255
cv2.imwrite(os.path.join(OUT, 'home-diff5-x8.png'), np.clip(d * 8, 0, 255).astype(np.uint8))
cv2.imwrite(os.path.join(OUT, 'home-diffmask5.png'), ((blur(d, 2) > 4) * 255).astype(np.uint8))
print('changed %.1f%% of the band' % (100 * (blur(d, 2) > 4).mean()))
