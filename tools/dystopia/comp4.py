"""Dystopia, Home round 4: the raw composite on the low-angle photo (black and white).

  python -I tools/dystopia/comp4.py <photo.jpg> <render dir> <out dir>

The render dir holds parts4.py's renders: socket.png, socket-depth.png, brow.png, tag.png, screw.png and the three film
passes (film-w.png, film-b.png, film-bare.png). Writes home-raw4.png (the 2.4 : 1 band at full size), a 1920-wide band,
100% crops beside the source, a 25% side-by-side, and a difference mask.

What it does, in order (layout4.py has the geometry):
  1. fills in the eye, its lids and lashes, and the brow's stray hairs, under the housing (a push-pull fill: smooth, the
     grain goes back on in step 9)
  2. panels: the photo's own pixels, each lifted or lowered a few levels by which way it faces the light
  3. gaps between panels, and between panels and skin: GAP px wide (wider at corners), black inside; a 1-2 px lit lip on
     the panel edges that face the light, a soft 4-8 px roll-off on those that face away, and a little occlusion
  4. screws, set in: a dark recess ring, the rendered head
  5. the socket, the brow steel and the tag: rendered, laid on with contact shadows (cast away from the light); the
     socket's insides darken with depth (from socket-depth.png)
  6. the film on the newest panels: its reflection added, what it lets through multiplied in
  7. the photo's own hair put back on top, strand by strand, where it lies over the hardware
  8. the synthetic parts blurred to the photo's focus
  9. grain on the synthetic parts, its texture measured from the photo's forehead and its strength matched per brightness
"""
import sys, os, site
sys.path.append(site.getusersitepackages())
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import cv2
import layout4 as L

PHOTO, RDIR, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(4)

BX0, BY0, BX1, BY1 = L.BAND
WY1 = BY1 + 60                          # work on the photo from its top to just under the band
src8 = cv2.imread(PHOTO, cv2.IMREAD_GRAYSCALE)
SRC = src8[:WY1].astype(np.float32) / 255.0      # sRGB, 0..1
H, W = SRC.shape
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
LX, LY = L.LIGHT2                       # towards the light, in the picture


def lin(s): return np.clip(s, 0, None) ** 2.2
def srgb(l): return np.clip(l, 0, None) ** (1 / 2.2)
def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)


# ── geometry ──
def poly_sdf(poly, box=None):
    """signed distance to a polygon (positive inside), and for each pixel the index of the nearest edge"""
    P = np.array(poly, np.float32); n = len(P)
    mask = np.zeros((H, W), np.uint8)
    cv2.fillPoly(mask, [np.round(P * 16).astype(np.int32)], 1, lineType=cv2.LINE_8, shift=4)
    x0, y0 = max(int(P[:, 0].min()) - 80, 0), max(int(P[:, 1].min()) - 80, 0)
    x1, y1 = min(int(P[:, 0].max()) + 80, W), min(int(P[:, 1].max()) + 80, H)
    sd = np.full((H, W), -999.0, np.float32); idx = np.zeros((H, W), np.int16)
    if x1 <= x0 or y1 <= y0:
        return sd, idx
    xs, ys = XX[y0:y1, x0:x1] + 0.5, YY[y0:y1, x0:x1] + 0.5
    best = np.full(xs.shape, 1e9, np.float32); bi = np.zeros(xs.shape, np.int16)
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]; d = b - a; ll = float(d @ d)
        t = np.clip(((xs - a[0]) * d[0] + (ys - a[1]) * d[1]) / ll, 0, 1)
        dist = np.hypot(xs - (a[0] + t * d[0]), ys - (a[1] + t * d[1]))
        upd = dist < best; best[upd] = dist[upd]; bi[upd] = i
    inside = mask[y0:y1, x0:x1] > 0
    sd[y0:y1, x0:x1] = np.where(inside, best, -best); idx[y0:y1, x0:x1] = bi
    return sd, idx


def edge_facing(poly):
    """for each edge, how much its outward normal faces the light (-1..1)"""
    P = np.array(poly, np.float64); n = len(P)
    area = 0.5 * sum(P[i, 0] * P[(i + 1) % n, 1] - P[(i + 1) % n, 0] * P[i, 1] for i in range(n))
    out = []
    for i in range(n):
        d = P[(i + 1) % n] - P[i]; d /= np.linalg.norm(d)
        nrm = np.array([d[1], -d[0]]) if area > 0 else np.array([-d[1], d[0]])     # outward (y down)
        out.append(nrm @ np.array([LX, LY]))
    return np.array(out, np.float32)


panels = {}
for k, (poly, off, filmed) in L.PANELS.items():
    poly = [(x, y + 120 if y >= BY1 else y) for x, y in poly]        # edges on the band's bottom go out of it
    poly = [(x + 120 if x >= 3480 else x, y) for x, y in poly]       # and those under the far hair go further in
    panels[k] = (poly, off, filmed)
verts = np.array([v for poly, _, _ in panels.values() for v in poly], np.float32)

# the gap's half-width: GAP / 2, wider near the corners and junctions
corner = np.zeros((H, W), np.float32)
for vx, vy in verts:
    x0, x1 = int(max(vx - 90, 0)), int(min(vx + 90, W)); y0, y1 = int(max(vy - 90, 0)), int(min(vy + 90, H))
    if x1 <= x0 or y1 <= y0: continue
    r2 = (XX[y0:y1, x0:x1] - vx) ** 2 + (YY[y0:y1, x0:x1] - vy) ** 2
    corner[y0:y1, x0:x1] = np.maximum(corner[y0:y1, x0:x1], np.exp(-r2 / (2 * 26.0 ** 2)))
HW = L.GAP / 2 * (1 + 0.45 * corner)

panelcov = np.zeros((H, W), np.float32); zone = np.zeros((H, W), np.float32)
offset = np.zeros((H, W), np.float32); lip = np.zeros((H, W), np.float32); roll = np.zeros((H, W), np.float32)
filmzone = np.zeros((H, W), np.float32)
for k, (poly, off, filmed) in panels.items():
    sd, idx = poly_sdf(poly)
    f = edge_facing(poly)[idx]
    cov = smooth(-0.75, 0.75, sd - HW)
    zone = np.maximum(zone, smooth(-0.75, 0.75, sd + HW))
    panelcov = np.maximum(panelcov, cov)
    offset += cov * off / 255.0
    di = np.maximum(sd - HW, 0)
    inside = cov > 0
    lip += inside * cov * np.clip(f, 0, 1) * np.exp(-((di - 0.9) / 0.85) ** 2)
    roll += inside * cov * np.clip(-f, 0, 1) * np.exp(-di / 5.5)
    if filmed: filmzone = np.maximum(filmzone, cov)
gapcov = np.clip(zone - panelcov, 0, 1)

# ── 1. fill in the eye and the brow's stray hairs ──
def pushpull(v, known):
    I = [v * known]; Wt = [known.astype(np.float32)]
    while min(I[-1].shape) > 6:
        h, w = I[-1].shape
        I.append(cv2.resize(I[-1], (w // 2, h // 2), interpolation=cv2.INTER_AREA))
        Wt.append(cv2.resize(Wt[-1], (w // 2, h // 2), interpolation=cv2.INTER_AREA))
    est = I[-1] / np.maximum(Wt[-1], 1e-6)
    for k in range(len(I) - 2, -1, -1):
        h, w = I[k].shape
        up = cv2.GaussianBlur(cv2.resize(est, (w, h), interpolation=cv2.INTER_LINEAR), (0, 0), 1.2)
        wk = np.clip(Wt[k] * 2.0, 0, 1)
        est = (I[k] / np.maximum(Wt[k], 1e-6)) * wk + up * (1 - wk)
    return est


def spectral(donor, shape, seed, win=128):
    """a field of the given shape with the donor's radial spectrum (and unit spread): its texture, at any size, no seams"""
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


# the forehead above the band, clean skin: its grain (finer than 4 px) and its unevenness (4 to 24 px)
DON = SRC[0:128, 1950:3200].astype(np.float64)
don_grain = DON - cv2.GaussianBlur(DON, (0, 0), 4)
don_mid = cv2.GaussianBlur(DON, (0, 0), 2.5) - cv2.GaussianBlur(DON, (0, 0), 24)
MID_SD = float(don_mid[24:-24, 24:-24].std())
G = spectral(don_grain, (H, W), 5)
M = spectral(don_mid, (H, W), 6, win=128) * MID_SD

(ecx, ecy), (erx, ery) = L.EYE_ZONE
eye = np.clip(1 - (((XX - ecx) / erx) ** 2 + ((YY - ecy) / ery) ** 2), 0, 1)
eye = smooth(0.0, 0.12, eye)
# the housing is made new, all of it, and so is the skin under the brow steel (the eye, lids, lashes and brow are gone)
whole = np.zeros((H, W), np.uint8)
cv2.fillPoly(whole, [np.array(panels['housing'][0], np.int32)], 1)
cv2.fillPoly(whole, [np.array(L.offset_line(L.BROW_TOP, -14) + L.offset_line(L.BROW_TOP, L.BROW_STEEL + 14)[::-1], np.int32)], 1)
whole = cv2.dilate(whole, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))).astype(np.float32)
# dark features (stray brow hairs, lashes) round the brow and the eye: darker than the skin round them by 14+ levels
b1 = cv2.GaussianBlur(SRC, (0, 0), 1.2)
skin = cv2.GaussianBlur(cv2.dilate(b1, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))), (0, 0), 10)
dark = smooth(14 / 255, 26 / 255, skin - b1)
reach = np.zeros((H, W), np.uint8)
top = L.offset_line(L.BROW_TOP, -95); bot = L.offset_line(L.BROW_TOP, L.BROW_STEEL + 40)
cv2.fillPoly(reach, [np.array(top + bot[::-1], np.int32)], 1)
reach[250:580, 1980:2220] = 1          # the brow's head, left of the steel's end
reach[:, 3285:] = 0                    # not into the hair at the temple
reach = cv2.GaussianBlur(reach.astype(np.float32), (0, 0), 6)
featm = cv2.dilate((dark * reach > 0.3).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)))
fillm = np.maximum(np.maximum(eye, whole), cv2.GaussianBlur(featm.astype(np.float32), (0, 0), 2.0))
fillm = np.clip(fillm, 0, 1)
F = pushpull(SRC, (fillm < 0.02).astype(np.float32))
F = cv2.GaussianBlur(F, (0, 0), 3.0) + M / 255.0          # smooth, then the skin's own unevenness back in
base = SRC * (1 - fillm) + F * fillm
synth = fillm.copy()                    # how much of each pixel is made, not photographed

# ── 2. panels: tone offsets ──
base = base + offset
Lb = lin(base)

# the housing dips towards the socket, as a moulded panel would: shade it by that form, lit from the catchlights' window
hcov = np.zeros((H, W), np.uint8); cv2.fillPoly(hcov, [np.array(panels['housing'][0], np.int32)], 1)
hcov = cv2.GaussianBlur(hcov.astype(np.float32), (0, 0), 1.0)
(scx, scy), (srx, sry) = L.SOCKET, L.RIM_OUT
dd = (np.sqrt(((XX - scx) / srx) ** 2 + ((YY - scy) / sry) ** 2) - 1) * (srx + sry) / 2
hgt = -32.0 * np.exp(-np.maximum(dd, 0) / 120.0)
gy_, gx_ = np.gradient(hgt)
l3 = np.array([L.LIGHT3[0], -L.LIGHT3[1], L.LIGHT3[2]])           # y down, as in the picture
form = (-gx_ * l3[0] - gy_ * l3[1] + l3[2]) / np.sqrt(gx_ ** 2 + gy_ ** 2 + 1) / l3[2]
Lb = Lb * (1 + (np.clip(form, 0.7, 1.3) - 1) * hcov)

# ── 3. edges and gaps ──
ao = 1 - 0.22 * cv2.GaussianBlur(gapcov, (0, 0), 4.0)
Lb = Lb * ao * (1 - 0.5 * roll) * (1 + 1.1 * lip) + 0.03 * lip
BLACK = lin(np.float32(27 / 255))
Lb = Lb * (1 - gapcov) + BLACK * gapcov
synth = np.maximum(synth, gapcov)


# ── renders ──
def load(name, box, expo=4.0, fade=None):
    """a part's render, in linear light, taken down to the photo's size; premultiplied colour and alpha"""
    im = cv2.imread(os.path.join(RDIR, name), cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535
    if im.ndim == 2: im = im[..., None].repeat(4, 2)
    c = im[..., :3].mean(2); a = im[..., 3] if im.shape[2] == 4 else np.ones(c.shape, np.float32)
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4) * expo
    if fade is not None: c = c * fade
    c = np.where(c > 0.72, 0.72 + 0.28 * (1 - np.exp(-(c - 0.72) / 0.28)), c)      # the highlights roll off
    x0, y0, x1, y1 = box
    size = (int(x1 - x0), int(y1 - y0))
    return cv2.resize(c * a, size, interpolation=cv2.INTER_AREA), cv2.resize(a, size, interpolation=cv2.INTER_AREA)


def over(Lb, synth, prem, a, box, shadow=None):
    """lay a part on: its contact shadow first (shift px along the light, blur, strength), then the part"""
    x0, y0, x1, y1 = [int(v) for v in box]
    cx0, cy0, cx1, cy1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
    sx, sy = cx0 - x0, cy0 - y0
    p = prem[sy:sy + cy1 - cy0, sx:sx + cx1 - cx0]; aa = a[sy:sy + cy1 - cy0, sx:sx + cx1 - cx0]
    if shadow:
        dist, sig, k = shadow
        M = np.float32([[1, 0, -LX * dist], [0, 1, -LY * dist]])
        pad = int(dist + 4 * sig + 4)
        big = np.zeros((cy1 - cy0 + 2 * pad, cx1 - cx0 + 2 * pad), np.float32)
        big[pad:-pad, pad:-pad] = aa
        sh = cv2.GaussianBlur(cv2.warpAffine(big, M, big.shape[::-1]), (0, 0), sig)
        ys, xs = slice(max(cy0 - pad, 0), min(cy1 + pad, H)), slice(max(cx0 - pad, 0), min(cx1 + pad, W))
        sh = sh[ys.start - (cy0 - pad):ys.stop - (cy0 - pad), xs.start - (cx0 - pad):xs.stop - (cx0 - pad)]
        Lb[ys, xs] *= 1 - k * sh
    Lb[cy0:cy1, cx0:cx1] = p + Lb[cy0:cy1, cx0:cx1] * (1 - aa)
    synth[cy0:cy1, cx0:cx1] = np.maximum(synth[cy0:cy1, cx0:cx1], aa)


# parts4.py needs Blender, so the parts' boxes are worked out again here, the same way
def box(mode):
    if mode == 'socket':
        cx, cy = L.SOCKET; rx, ry = L.RIM_OUT; return (cx - rx - 40, cy - ry - 40, cx + rx + 40, cy + ry + 40)
    if mode == 'brow':
        xs = [p[0] for p in L.BROW_TOP]; ys = [p[1] for p in L.BROW_TOP]
        return (min(xs) - 30, min(ys) - 30, max(xs) + 30, max(ys) + L.BROW_STEEL + 40)
    if mode == 'tag':
        cx, cy = L.TAG_C; return (cx - 150, cy - 140, cx + 150, cy + 140)
    if mode == 'film':
        pts = [p for k, (poly, _, film) in L.PANELS.items() if film for p in poly]
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        return (min(xs) - 20, min(ys) - 20, max(xs) + 20, max(ys) + 20)


# ── 4. screws, set in ──
sp, sa = load('screw.png', (0, 0, 48, 48))
for (sx_, sy_) in L.SCREWS:
    r = np.hypot(XX - sx_, YY - sy_)
    Lb *= 1 - 0.85 * smooth(L.SCREW_R + 3.0, L.SCREW_R + 0.8, r)
    synth = np.maximum(synth, smooth(L.SCREW_R + 3.5, L.SCREW_R + 1.0, r))
    over(Lb, synth, sp * 0.8, sa, (sx_ - 24, sy_ - 24, sx_ + 24, sy_ + 24))

# ── 5. the socket, the brow steel, the tag ──
bx = box('socket')
dep = cv2.imread(os.path.join(RDIR, 'socket-depth.png'), cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535
fade = np.clip(dep[..., 0], 1e-6, 1) ** 0.8
pr, al = load('socket.png', bx, fade=fade)
# the rim sits in a gap of its own in the housing
rimgap = cv2.dilate((al > 0.5).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (19, 19))).astype(np.float32)
rimgap = cv2.GaussianBlur(rimgap, (0, 0), 0.8)
x0, y0, x1, y1 = bx
Lb[y0:y1, x0:x1] = Lb[y0:y1, x0:x1] * (1 - rimgap) + BLACK * rimgap
synth[y0:y1, x0:x1] = np.maximum(synth[y0:y1, x0:x1], rimgap)
over(Lb, synth, pr, al, bx, shadow=(7, 4.0, 0.55))

bx = box('brow')
pr, al = load('brow.png', bx)
bgap = cv2.dilate((al > 0.5).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))).astype(np.float32)
bgap = cv2.GaussianBlur(bgap, (0, 0), 0.8)
x0, y0, x1, y1 = bx
Lb[y0:y1, x0:x1] = Lb[y0:y1, x0:x1] * (1 - bgap) + BLACK * bgap
synth[y0:y1, x0:x1] = np.maximum(synth[y0:y1, x0:x1], bgap)
over(Lb, synth, pr, al, bx, shadow=(6, 3.5, 0.5))

bx = box('tag')
pr, al = load('tag.png', bx)
over(Lb, synth, pr * 0.92, al, bx, shadow=(4, 2.5, 0.6))

# ── 6. the film ──
bx = box('film')
def fl(name):
    im = cv2.imread(os.path.join(RDIR, name), cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535
    c = im[..., :3].mean(2)
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4) * 4.0
    return cv2.resize(c, (bx[2] - bx[0], bx[3] - bx[1]), interpolation=cv2.INTER_AREA)
Fw, Fb, Fbare = fl('film-w.png'), fl('film-b.png'), fl('film-bare.png')
T = np.clip((Fw - Fb) / np.maximum(Fbare, 1e-4), 0, 1.05)
x0, y0, x1, y1 = bx
Lb[y0:y1, x0:x1] = Fb + T * Lb[y0:y1, x0:x1]
synth[y0:y1, x0:x1] = np.maximum(synth[y0:y1, x0:x1], np.sqrt(np.clip(1 - T ** 2, 0, 1)))

# ── 7. her hair back on top ──
# how much hair covers each pixel, by mixing in linear light: the photo = a * hair + (1 - a) * the skin behind it, with
# the skin behind it carried in under the hair from the bare skin round it. Where the hardware changed a pixel, it shows
# through (1 - a) of it, so the strands lie over the hardware.
he = np.array(L.HAIR_EDGE, np.float32)
edge_x = np.interp(YY[:, 0], he[:, 1], he[:, 0])[:, None]
hz = np.maximum(smooth(-80, -30, XX - edge_x), smooth(760, 700, XX))      # near her hair, both sides
Ps = lin(SRC)
bare = (cv2.GaussianBlur(SRC, (0, 0), 3) > 0.47).astype(np.float32)
skin_l = lin(cv2.GaussianBlur(pushpull(SRC, bare), (0, 0), 6))
HAIR_L = lin(np.float32(28 / 255))
a_h = np.clip((skin_l - cv2.GaussianBlur(Ps, (0, 0), 1.2)) / np.maximum(skin_l - HAIR_L, 1e-3), 0, 1)
a_h = smooth(0.18, 0.85, a_h) * hz
Lb = Ps + (1 - a_h) * (Lb - Ps)
synth *= 1 - a_h

# ── 8. focus ──
S = srgb(Lb)
S = S * (1 - synth) + cv2.GaussianBlur(S, (0, 0), 0.85) * synth

# ── 9. grain: the forehead's own texture (its spectrum), as strong as the photo's at each brightness ──
level = np.clip(S, 0, 1) * 255
sd_lvl = np.interp(level, [20, 40, 90, 130, 185, 235, 255], [4.2, 4.6, 6.2, 7.0, 7.4, 5.5, 3.0]).astype(np.float32)
S = S + G * sd_lvl / 255.0 * np.sqrt(np.clip(synth, 0, 1))
S = np.clip(S, 0, 1)

# ── out ──
band = (S[BY0:BY1, BX0:BX1] * 255 + 0.5).astype(np.uint8)
srcb = src8[BY0:BY1, BX0:BX1]
cv2.imwrite(os.path.join(OUT, 'home-raw4.png'), band)
cv2.imwrite(os.path.join(OUT, 'home-raw4-band-1920.png'),
            cv2.resize(band, (1920, round(1920 * band.shape[0] / band.shape[1])), interpolation=cv2.INTER_AREA))
cv2.imwrite(os.path.join(OUT, 'home-source4-band-1920.png'),
            cv2.resize(srcb, (1920, round(1920 * band.shape[0] / band.shape[1])), interpolation=cv2.INTER_AREA))
q = lambda im: cv2.resize(im, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA)
cv2.imwrite(os.path.join(OUT, 'home-compare4-25pct.png'), np.vstack([q(srcb), np.full((12, q(band).shape[1]), 255, np.uint8), q(band)]))
CROPS = {'socket': (2160, 560, 3200, 1340), 'brow': (2000, 90, 3420, 600), 'undereye': (540, 460, 1830, 1748),
         'tag-hair': (3060, 440, 3700, 1060)}
for name, (x0, y0, x1, y1) in CROPS.items():
    a = S[y0:y1, x0:x1]; b = SRC[y0:y1, x0:x1]
    a8 = (a * 255 + 0.5).astype(np.uint8); b8 = (b * 255 + 0.5).astype(np.uint8)
    cv2.imwrite(os.path.join(OUT, 'home-raw4-100-%s.png' % name), a8)
    cv2.imwrite(os.path.join(OUT, 'home-compare4-100pct-%s.png' % name),
                np.hstack([b8, np.full((a8.shape[0], 12), 255, np.uint8), a8]))
d = np.abs(S - SRC)[BY0:BY1, BX0:BX1] * 255
cv2.imwrite(os.path.join(OUT, 'home-diff4-x8.png'), np.clip(d * 8, 0, 255).astype(np.uint8))
cv2.imwrite(os.path.join(OUT, 'home-diffmask4.png'), ((cv2.GaussianBlur(d, (0, 0), 2) > 4) * 255).astype(np.uint8))
print('changed %.1f%% of the band' % (100 * (cv2.GaussianBlur(d, (0, 0), 2) > 4).mean()))
