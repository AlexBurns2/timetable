"""Dystopia, Home round 7: the composite on the photo (black and white), from scene7.py's renders and the nose-fitted s0
(comp6.py with one change at her nose, below, and round 7's crops).

  python -I tools/dystopia/comp7.py <photo.jpg> <s0 render dir> <round 7 render dir> <plan6b.json> <out dir> [target]

Round 7, her nose: where the bridge plate's seam comes down to her nose's outline, the plate thins to a sliver along the
outline, and s1 shows its edge's shading on her skin beside it, inside the outline (on the near side of her nose): that
was the hook the owner saw. Within a band along the outline there, her skin and the plate are the photo as it is; the
groove drawn in step 4 alone shows the seam, and it is cut by the photo's outline (it runs on behind her nose).

Needs s0.exr, aux-pos.exr and expo.json from round 5 (scene5.py s0 and aux, comp5.py prep), s1.exr and mask.exr from
scene7.py s1 (with seams7.json beside them). Writes home-raw7.png (the band at the photo's size), home-raw7-page-1360.png, 100% crops of the opening, the
nose-bridge plate, the under-eye seam and the grate, and, with the target given, home-compare7-target.png: mine beside it,
the same crop at the same size (the target goes into that comparison and nowhere else).

In order:
  1. her skin: the photo times s1 / s0 near the hardware (the plates' shadows on her)
  2. the skin plates (forehead, nose bridge, rim): the photo's own pixels, times only what s1 adds at their edges (s1 / s0
     with its slow part taken out: the bevel's light, the gap, the contact shadow). Where s0 shows the far side of her
     fitted head (past its outline at the temple), the plate's own s1 over its slow part
  3. the metal plates, the opening and the camera: s1 at the photo's exposure
  4. the seams, drawn here (scene6.py writes their curves to seams6.json, with how far the groove reaches either side of
     the line at each point: one real width seen in perspective, so narrower where her face turns away), lit by the key
     (the wall facing it lit, the other in soft shade, the bottom darkest), unioned where they meet, cut by her nose's
     outline (they carry on behind it), never on the metal; past her far cheek's outline, the photo as it is
  5. her hair back over the plates' ends (round 5's matte), 6. the synthetic parts blurred to the photo's focus,
  7. grain matched to the photo's, on the synthetic parts only (the skin plates keep the photo's own)
"""
import sys, os, site, json, math
os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
sys.path.append(site.getusersitepackages())
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import cv2
import layout5 as L

PHOTO, R5, R6, PLAN_PATH, OUT = sys.argv[1:6]
TARGET = sys.argv[6] if len(sys.argv) > 6 else None
os.makedirs(OUT, exist_ok=True)
PLAN = json.load(open(PLAN_PATH))
BX0, BY0, BX1, BY1 = L.BAND
WY1 = BY1 + 60
src8 = cv2.imread(PHOTO, cv2.IMREAD_GRAYSCALE)
SRC = src8[:WY1].astype(np.float32) / 255.0
H, W = SRC.shape
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)


def lin(s): return np.clip(s, 0, None) ** 2.2
def srgb(l): return np.clip(l, 0, None) ** (1 / 2.2)
def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
def blur(a, s): return cv2.GaussianBlur(a, (0, 0), s)
def disk(d): return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (d, d))


def exr(d, name):
    """a band render (Blender's B, G, R, A) laid into the work area's frame"""
    im = cv2.imread(os.path.join(d, name), cv2.IMREAD_UNCHANGED).astype(np.float32)
    out = np.zeros((H, W, im.shape[2]), np.float32)
    h, w = min(im.shape[0], BY1 - BY0), min(im.shape[1], BX1 - BX0)
    out[BY0:BY0 + h, BX0:BX0 + w] = im[:h, :w]
    return out


def gray(im): return im[..., :3].mean(2)


def pushpull(v, known):
    I = [v * known]; Wt = [known.astype(np.float32)]
    while min(I[-1].shape) > 6:
        h, w = I[-1].shape
        I.append(cv2.resize(I[-1], (w // 2, h // 2), interpolation=cv2.INTER_AREA))
        Wt.append(cv2.resize(Wt[-1], (w // 2, h // 2), interpolation=cv2.INTER_AREA))
    est = I[-1] / np.maximum(Wt[-1], 1e-6)
    for k_ in range(len(I) - 2, -1, -1):
        h, w = I[k_].shape
        up = blur(cv2.resize(est, (w, h), interpolation=cv2.INTER_LINEAR), 1.2)
        wk = np.clip(Wt[k_] * 2.0, 0, 1)
        est = (I[k_] / np.maximum(Wt[k_], 1e-6)) * wk + up * (1 - wk)
    return est


def normblur(v, wt, s):
    """v averaged over the pixels wt picks, s px round each"""
    return blur(v * wt, s) / np.maximum(blur(wt, s), 1e-4), blur(wt, s)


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


def chaikin(poly, n=2, closed=False):
    P = np.asarray(poly, float)
    for _ in range(n):
        if closed:
            Q = np.roll(P, -1, 0); R = np.empty((2 * len(P), 2)); R[0::2] = 0.75 * P + 0.25 * Q; R[1::2] = 0.25 * P + 0.75 * Q
        else:
            a, b = P[:-1], P[1:]; R = np.empty((2 * len(a), 2)); R[0::2] = 0.75 * a + 0.25 * b; R[1::2] = 0.25 * a + 0.75 * b
            R = np.vstack([P[:1], R, P[-1:]])
        P = R
    return P


DON = SRC[0:128, 1950:3200].astype(np.float64)           # the forehead above the band, clean skin: its grain
don_grain = DON - cv2.GaussianBlur(DON, (0, 0), 4)
G = spectral(don_grain, (H, W), 5)
Ps = lin(SRC)
k = json.load(open(os.path.join(R5, 'expo.json')))['k']

s0 = exr(R5, 's0.exr'); s1 = exr(R6, 's1.exr'); mk = exr(R6, 'mask.exr'); pos = exr(R5, 'aux-pos.exr')
S0, S1 = gray(s0), gray(s1)
aR = np.clip(mk[..., 2], 0, 1)          # her skin (red)
aG = np.clip(mk[..., 1], 0, 1)          # metal, the opening, the camera (green)
aB = np.clip(mk[..., 0], 0, 1)          # the skin plates (blue)
aE = np.clip(1 - aR - aG - aB, 0, 1)    # nothing rendered
pR, pB = aR > 0.995, aB > 0.995

# the seams (scene6.py's curves, each with how far its groove reaches on either side of the line, point by point: one
# real width cut into her head, seen in perspective). Where a groove is drawn (step 4), it alone shows the seam; s1's own
# thin line there (the plates' edges and contact shadow at a seam) is left out
SM = json.load(open(os.path.join(R6, 'seams7.json')))
HW = 12.5                                                 # the half width where her skin faces the camera most
far_side = np.zeros((H, W), np.uint8)
fp = np.array(SM['nose'] + [[0, SM['nose'][-1][1]], [0, SM['nose'][0][1]]], np.float32)
cv2.fillPoly(far_side, [np.round(fp * 8).astype(np.int32)], 1, lineType=cv2.LINE_AA, shift=3)
far_side = blur(far_side.astype(np.float32), 0.7)
# her far cheek's outline in the photo (measured: halfway from her hair to her skin, row by row): past it, her hair and
# the wall as the photo has them, nothing of the plates or the seams (the fitted head reaches a little further out)
CHEEK_EDGE = [(700, 1230), (688, 1260), (667, 1300), (646, 1340), (630, 1380), (614, 1420), (605, 1460), (600, 1500),
              (594, 1540), (591, 1580), (590, 1620), (589, 1660), (589, 1700), (591, 1748)]
out_ck = np.zeros((H, W), np.uint8)
cp = np.array(CHEEK_EDGE + [(591, H), (0, H), (0, 1230)], np.float32)
cv2.fillPoly(out_ck, [np.round(cp * 8).astype(np.int32)], 1, lineType=cv2.LINE_AA, shift=3)
out_ck = blur(out_ck.astype(np.float32), 1.5)

# The grooves: a flat-bottomed trough (the bottom a quarter of the width each side of the line, then rounded walls up to
# rounded shoulders), as wide on each side as the seam's curve says there (narrower where her face turns away, to nothing
# at an outline it runs round), as deep as it is wide (so its walls keep their slope). They are unioned (the deepest wins,
# so two meeting at a T join without fattening) and lit by the key from its direction in the picture but lower in the sky
# than it is (0.6 of its height: a soft window's light reaches into a groove from its lower edge too); the wall turned
# away gets bounce off the lit one (it falls only halfway to what the key alone gives it), the bottom is darkest
# (occlusion) but not black, the lit shoulder carries a little sheen
DEP, SS, FLAT = 8.0, 3, 0.25
Lt = np.array(SM['light'], np.float64); Lt = Lt / np.linalg.norm(Lt)
L_img = np.array([Lt[0], -Lt[1], Lt[2]])               # in picture axes: x right, y down, z toward the camera
L_g = np.array([L_img[0], L_img[1], L_img[2] * 0.6]); L_g /= np.linalg.norm(L_g)
Hh = L_img + np.array([0, 0, 1.0]); Hh /= np.linalg.norm(Hh)


def grooves(curves, seed):
    """the grooves' light factor and their footprint over the curves' box (supersampled, brought down)"""
    allp = np.vstack([np.asarray(c['c'], np.float64) for c in curves])
    R = 1.1 * max(max(max(c['hp']), max(c['hm'])) for c in curves) + 3
    x0, y0 = max(int(allp[:, 0].min() - R - 8), 0), max(int(allp[:, 1].min() - R - 8), 0)
    x1, y1 = min(int(allp[:, 0].max() + R + 8), W), min(int(allp[:, 1].max() + R + 8), H)
    ny, nx = (y1 - y0) * SS, (x1 - x0) * SS
    h = np.zeros((ny, nx), np.float32); cov = np.zeros((ny, nx), np.float32)
    rng = np.random.default_rng(seed)
    for c in curves:
        C = np.asarray(c['c'], np.float64); hp = np.asarray(c['hp'], np.float64); hm = np.asarray(c['hm'], np.float64)
        best = np.full((ny, nx), np.inf, np.float32); par = np.zeros((ny, nx), np.float32)
        sg = np.ones((ny, nx), np.float32)
        for i in range(len(C) - 1):                      # each segment over its own neighbourhood only
            a, b = C[i], C[i + 1]; dv = b - a; ll = float(dv @ dv)
            if ll < 1e-9: continue
            r_ = 1.1 * max(hp[i], hm[i], hp[i + 1], hm[i + 1]) + 8
            ia = max(int((min(a[0], b[0]) - r_ - x0) * SS), 0); ib = min(int((max(a[0], b[0]) + r_ - x0) * SS) + 1, nx)
            ja = max(int((min(a[1], b[1]) - r_ - y0) * SS), 0); jb = min(int((max(a[1], b[1]) + r_ - y0) * SS) + 1, ny)
            if ia >= ib or ja >= jb: continue
            px = (x0 + (np.arange(ia, ib, dtype=np.float64) + 0.5) / SS)[None, :]
            py = (y0 + (np.arange(ja, jb, dtype=np.float64) + 0.5) / SS)[:, None]
            t = np.clip(((px - a[0]) * dv[0] + (py - a[1]) * dv[1]) / ll, 0, 1)
            ex, ey = px - (a[0] + t * dv[0]), py - (a[1] + t * dv[1])
            d = np.hypot(ex, ey)
            bw = best[ja:jb, ia:ib]; u = d < bw
            bw[u] = d[u]
            par[ja:jb, ia:ib][u] = (i + t)[u]
            # which side of the line: + is where scene6's 'hp' reaches (the tangent in the picture turned +90 degrees)
            sg[ja:jb, ia:ib][u] = np.where(-dv[1] * ex + dv[0] * ey >= 0, 1.0, -1.0)[u]
        ok = np.isfinite(best)
        k0 = np.clip(np.floor(par).astype(np.int32), 0, len(C) - 2); f0 = par - k0
        hpi = hp[k0] * (1 - f0) + hp[k0 + 1] * f0; hmi = hm[k0] * (1 - f0) + hm[k0 + 1] * f0
        cum = np.r_[0, np.cumsum(np.hypot(*np.diff(C, axis=0).T))]
        arc = cum[k0] + f0 * (cum[k0 + 1] - cum[k0])
        ph = rng.uniform(0, 2 * np.pi, 2)
        hw0 = np.where(sg > 0, hpi, hmi)
        hw = hw0 * (1 + 0.05 * np.sin(arc / 83 + ph[0]) + 0.03 * np.sin(arc / 29 + ph[1]))     # a little uneven, by hand
        dep = DEP * np.clip(0.5 * (hpi + hmi) / HW, 0, 1)
        u = np.where(ok, np.clip(best / np.maximum(hw, 1e-3), 0, 1), 1.0)
        h = np.minimum(h, (-dep * (1 - smooth(FLAT, 1.0, u))).astype(np.float32))
        uf = np.where(ok, best / np.maximum(hw0, 6.0), 9.0)
        cov = np.maximum(cov, (1 - smooth(0.76, 1.4, uf)).astype(np.float32))
    hy_, hx_ = np.gradient(h, 1.0 / SS)
    n = np.stack([-hx_, -hy_, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    lam = np.clip(n @ L_g, 0, None) / L_g[2]
    lam = np.where(lam < 1, 1 - (1 - lam) * 0.45, lam)
    dpt = np.clip(-h / DEP, 0, 1)
    sheen = 0.6 * np.clip(np.clip(n @ Hh, 0, None) ** 12 - Hh[2] ** 12, 0, None) * (1 - dpt) ** 2
    ao = 1 - 0.72 * dpt ** 1.2
    f = ao * (lam + sheen)
    f = cv2.resize(f.astype(np.float32), (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    cov = cv2.resize(cov, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    return blur(f, 0.6), cov, (x0, y0, x1, y1)


GRV = []
foot = np.zeros((H, W), np.float32)
for key_, side_, seed_ in (('near', 1 - far_side, 21), ('far', far_side, 22)):
    f_, cov_, bx_ = grooves(SM[key_], seed_)
    x0_, y0_, x1_, y1_ = bx_
    foot[y0_:y1_, x0_:x1_] = np.maximum(foot[y0_:y1_, x0_:x1_], cov_ * side_[y0_:y1_, x0_:x1_])
    GRV.append((f_, side_, bx_))

# her nose's outline where the bridge plate's seam comes down to it: a band along the outline on her near side, from
# above where the seam meets it to below the end of the plate's sliver (round 7)
ne_ = np.array(SM['nose'], np.float32)
_nm = np.zeros((H, W), np.uint8)
cv2.polylines(_nm, [np.round(ne_ * 8).astype(np.int32)], False, 1, 1, cv2.LINE_8, 3)
d_ne = cv2.distanceTransform((1 - _nm).astype(np.uint8), cv2.DIST_L2, 5)
NOSE_Y = (950.0, 1135.0)
nose_band = (1 - smooth(70.0, 95.0, d_ne)) * smooth(NOSE_Y[0] - 20, NOSE_Y[0] + 10, YY) * \
    (1 - smooth(NOSE_Y[1] - 10, NOSE_Y[1] + 20, YY)) * (1 - smooth(1480.0, 1500.0, XX))
nose_band = blur(nose_band.astype(np.float32), 3.0)

# ── 1. her skin round the hardware ──
near = cv2.dilate(((aG + aB) > 0.02).astype(np.uint8), disk(301))
near = blur(near.astype(np.float32), 40)
okR = pR & (S0 > 1e-3)
rS = np.where(okR, np.clip(blur(S1, 1.0) / np.maximum(blur(S0, 1.0), 1e-4), 0.08, 1.4), 1.0)
rS = pushpull(rS, okR.astype(np.float32))
rS = 1 + (rS - 1) * near * (1 - foot) * (1 - nose_band)

# ── 2. the skin plates ──
# where s0 jumps from her near side to the far side of her head (her fitted head's outline at the temple)
depth = -pos[..., 0] / np.maximum(pos[..., 3], 1e-6)
hasd = pos[..., 3] > 0.5
dd = np.where(hasd, depth, 0).astype(np.float32)
jump = ((cv2.dilate(dd, disk(5)) - cv2.erode(np.where(hasd, dd, 1e4).astype(np.float32), disk(5))) > 8.0) & hasd
jz = np.clip(blur(cv2.dilate(jump.astype(np.uint8), disk(61)).astype(np.float32), 12), 0, 1)
innerB = cv2.erode(pB.astype(np.uint8), disk(41)).astype(np.float32)
okB = pB & (S0 > 1e-3)
r = np.where(okB, blur(S1, 1.0) / np.maximum(blur(S0, 1.0), 1e-4), 1.0)
good = innerB * okB * (np.abs(r - 1) < 0.3) * (jz < 0.05)
lf, cov = normblur(r, good, 30)
rB = r / np.where(cov > 0.02, lf, 1.0)
ls1, cov1 = normblur(S1, innerB, 30)
r2 = S1 / np.where(cov1 > 0.02, ls1, np.maximum(S1, 1e-4))
rB = np.where(okB, rB * (1 - jz) + r2 * jz, r2)
# the edges' light a little stronger than the soft window gives it (the target's bevels read at the page's size)
rB = 1 + (rB - 1) * 1.6
# where a skin plate runs on behind her nose (its 'wrap' edges), nothing of its edge may show
wrap_d = np.full((H, W), 1e9, np.float32)
_wm = np.zeros((H, W), np.uint8)
for C in json.load(open(os.path.join(R6, 'seams7.json')))['wrap']:
    cv2.polylines(_wm, [np.round(np.asarray(C, np.float32) * 8).astype(np.int32)], False, 1, 1, cv2.LINE_8, 3)
wrap_d = cv2.distanceTransform((1 - _wm).astype(np.uint8), cv2.DIST_L2, 5)
rB = 1 + (rB - 1) * smooth(12, 45, wrap_d)
# only the plate's edges change her skin's light: further in than its bevel and contact shadow (and a screw's), the photo
# as it is (the fitted head is not her face: its small differences from the plate's surface are not hers to show)
pBc = cv2.morphologyEx((aB > 0.5).astype(np.uint8), cv2.MORPH_CLOSE, disk(5))     # (the mask's odd stray sample closed)
dB = cv2.distanceTransform(pBc, cv2.DIST_L2, 5)
# and nothing at all near a seam: there the plate is flush with her skin (its edge is the groove drawn in step 4), so any
# change s1 shows beside it is the fitted head's, not hers (a smudge in the photo's skin)
seamz = np.clip(blur(cv2.dilate((foot > 0.3).astype(np.uint8), disk(61)).astype(np.float32), 8), 0, 1)
rB = 1 + (rB - 1) * (1 - smooth(22, 44, dB)) * (1 - seamz)
rB = pushpull(np.clip(rB, 0.04, 1.6), pB.astype(np.float32))
rB = 1 + (rB - 1) * (1 - nose_band)

# ── 3. the metal, the opening, the camera ──
S1R = pushpull(S1, pR.astype(np.float32)); S1B = pushpull(S1, pB.astype(np.float32))
partp = np.clip(S1 - aR * S1R - aB * S1B, 0, None)
# the slit a seam leaves between two flush plates (or a plate and her skin) shows the dark under it in s1: a hairline.
# The groove drawn in step 4 is the seam; inside its footprint any such thin line of 'the rest' goes back to her skin
aGs = cv2.morphologyEx(aG, cv2.MORPH_OPEN, disk(7))
thin = np.clip(aG - aGs, 0, 1) * foot
aGe = np.clip(aG - thin, 0, 1)
# where nothing was rendered inside the hardware (a narrow gap between two plates near the opening, where her skin is cut
# away and the socket does not reach), the gap shows the dark behind the plates, not the photo
hw_ = ((aG + aB) > 0.5).astype(np.uint8)
cl_ = cv2.morphologyEx(hw_, cv2.MORPH_CLOSE, disk(25))
reg_ = (cl_ * cv2.dilate(cl_ * (1 - hw_) * (aE > 0.02).astype(np.uint8), disk(5))).astype(np.float32)
# (not at a seam: two skin plates' corners there leave a speck with nothing behind it, and that is her skin)
gapd = reg_ * aE * (1 - smooth(0.2, 0.5, foot))
# and a speck of her skin seen down such a gap (the skin round it is cut away; this bit of her is the far wall of the
# hole, which the light does not reach)
mt_ = (aG > 0.5).astype(np.uint8)
clm_ = cv2.morphologyEx(mt_, cv2.MORPH_CLOSE, disk(25))
gapr = (clm_ * cv2.dilate(clm_ * (1 - mt_) * (aR > 0.02).astype(np.uint8) *
                          cv2.dilate((aE > 0.5).astype(np.uint8), disk(9)), disk(3))).astype(np.float32)
gapr = gapr * aR * (1 - smooth(0.2, 0.5, foot))
DARK_GAP = 0.006
Lb = (aR - gapr) * Ps * rS + aB * Ps * rB + thin * Ps + k * partp * (aGe / np.maximum(aG, 1e-4)) + (aE - gapd) * Ps + \
    (gapd + gapr) * DARK_GAP
gapd = gapd + gapr
# (all of such a pixel: what s1 shows at a partly covered pixel there is her lit skin, not the gap)
gall = np.clip(blur((gapd > 0.25).astype(np.float32), 0.7), 0, 1)
Lb = Lb * (1 - gall) + DARK_GAP * gall
gapd = np.maximum(gapd, gall)
# the plates' corners at a seam's T leave a speck of the dark under them in s1, too big for the slit's clean-up above:
# small separate bits of 'the rest' inside a seam's footprint go back to her skin as well
cc_n, cc_l, cc_s, _ = cv2.connectedComponentsWithStats((aGe > 0.3).astype(np.uint8), connectivity=8)
small_ = np.zeros(cc_n, bool); small_[1:] = cc_s[1:, cv2.CC_STAT_AREA] < 400
sp_ = cv2.dilate((small_[cc_l] & (foot > 0.3)).astype(np.uint8), disk(3)).astype(np.float32) * aGe
Lb = Lb - k * partp * (sp_ / np.maximum(aG, 1e-4)) + sp_ * Ps
aGe = aGe - sp_
synth = np.clip(aGe + gapd, 0, 1)

# ── 4. the seams cut in her skin and between the skin plates: the grooves (above), drawn here ──
# The seams on her near side stop at her nose's outline (they carry on behind it); the under-eye seam, on her far cheek,
# is cut by the same outline from the other side. Nothing is drawn on the metal or in the opening.
keep_off = np.clip(1 - aGe, 0, 1)                        # not on the metal, not in the opening
gm = np.ones((H, W), np.float32)
for f, side, (x0, y0, x1, y1) in GRV:
    gm[y0:y1, x0:x1] *= 1 + (f - 1) * side[y0:y1, x0:x1] * keep_off[y0:y1, x0:x1]
Lb *= gm
# past her far cheek's outline: the photo
Lb = Lb * (1 - out_ck) + Ps * out_ck
synth *= 1 - out_ck
if os.environ.get('COMP_DEBUG'):
    for nm_, arr_ in (('gm', gm), ('keep', keep_off), ('far', far_side), ('noseband', nose_band)):
        cv2.imwrite(os.path.join(OUT, 'dbg-%s.png' % nm_), np.clip(arr_[530:1190, 1430:2070] * 180, 0, 255).astype(np.uint8))
    np.savez_compressed(os.path.join(OUT, 'dbg-nose.npz'), **{k_: v_[780:1350, 1300:2050] for k_, v_ in
                        (('rS', rS), ('S0', S0), ('S1', S1), ('aR', aR), ('aB', aB), ('aG', aG), ('near', near), ('foot', foot))})

# ── 5. her hair ──
he = np.array(L.HAIR_EDGE, np.float32)
edge_x = np.interp(YY[:, 0], he[:, 1], he[:, 0])[:, None]
cl = cv2.morphologyEx(blur(SRC, 2.0), cv2.MORPH_CLOSE, disk(31))
skin_l = lin(blur(cl, 4))
HAIR_L = lin(np.float32(30 / 255))
a_h = np.clip((skin_l - blur(Ps, 1.2)) / np.maximum(skin_l - HAIR_L, 1e-3), 0, 1)
a_h = smooth(0.2, 0.8, a_h)
mass = smooth(10, 60, XX - edge_x)
zone = np.maximum(smooth(-110, -40, XX - edge_x), smooth(760, 700, XX))
a_h = np.maximum(a_h * zone, mass)
Lb = Ps + (1 - a_h) * (Lb - Ps)
synth *= 1 - a_h

# ── 6. focus, 7. grain ──
S = srgb(Lb)
sy = blur(synth, 1.0)
S = S * (1 - sy) + blur(S, 0.85) * sy
level = np.clip(S, 0, 1) * 255
sd_lvl = np.interp(level, [20, 40, 90, 130, 185, 235, 255], [4.2, 4.6, 6.2, 7.0, 7.4, 5.5, 3.0]).astype(np.float32)
S = np.clip(S + G * sd_lvl / 255.0 * np.sqrt(np.clip(sy, 0, 1)), 0, 1)

# ── out ──
band = (S[BY0:BY1, BX0:BX1] * 255 + 0.5).astype(np.uint8)
cv2.imwrite(os.path.join(OUT, 'home-raw7.png'), band)
rs = lambda im, w: cv2.resize(im, (w, round(w * im.shape[0] / im.shape[1])), interpolation=cv2.INTER_AREA)
page = rs(band, 1360)
cv2.imwrite(os.path.join(OUT, 'home-raw7-page-1360.png'), page)
CROPS = {'opening': (1880, 220, 3240, 1748), 'bridge': (1430, 530, 2070, 1190), 'nose-end': (1240, 880, 1640, 1180),
         'park-lock': (1960, 560, 2420, 1300), 'mount-bracket': (2150, 1180, 3000, 1560), 'roof-board': (2050, 330, 2900, 760),
         'right-wall': (2850, 380, 3200, 1300), 'lower-plate': (2150, 1400, 3100, 1748), 'temple-marks': (2960, 380, 3320, 760),
         'cheekbone-stamp': (3050, 1350, 3330, 1650)}
for name, (cx0, cy0, cx1, cy1) in CROPS.items():
    cv2.imwrite(os.path.join(OUT, 'home-raw7-100-%s.png' % name), (S[cy0:cy1, cx0:cx1] * 255 + 0.5).astype(np.uint8))
if TARGET:
    T = cv2.imread(TARGET, cv2.IMREAD_GRAYSCALE).astype(np.float32)
    # the target is the photo at 1 / 3.83: brought up to the photo's size, the band's box cut out, down to the page's size
    T = cv2.resize(T, (L.W, L.H), interpolation=cv2.INTER_CUBIC)[BY0:BY1, BX0:BX1]
    tp = rs(np.clip(T, 0, 255).astype(np.uint8), 1360)
    cv2.imwrite(os.path.join(OUT, 'home-compare7-target.png'),
                np.hstack([page, np.full((page.shape[0], 12), 255, np.uint8), tp]))
print('k %.3f; written to %s' % (k, OUT))
