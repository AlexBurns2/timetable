"""Dystopia, Home round 5: match the camera to the photo and fit the base head to her.

  python -I tools/dystopia/fit5.py <head.npz from head5.py> <out dir> [picks]

1. Puts each landmark on the base head where layout5.LANDMARKS picks it (by eye, on the clay views), by casting a ray
   onto the mesh, and writes them as markers.npz so views5.py can show them for checking ('picks' stops there).
2. Poses the head: solvePnP over a scan of focal lengths (rigid), then a weighted least-squares refinement that also lets
   the head's width, height and depth scale by at most 12 % each, and pulls the mesh's silhouette onto the face's outline
   (layout5.OUTLINE; nearest silhouette points, re-found each round).
3. A small, smooth correction in 3D: each landmark's leftover error becomes a displacement square to its viewing ray,
   capped at 4 mm, spread over the head with a Gaussian RBF that fades to nothing 30 mm from the nearest landmark.
4. The local fit, where the hardware goes only (her left orbit and brow, the nose bridge, under her right eye): the same
   kind of correction from the landmarks there, larger (capped at 8 mm in all), in a few rounds, held still at the mouth
   and faded out 20-40 mm from those landmarks. Her right brow is matched only loosely (no hardware there, and pulling
   the mesh's brow to her brow hair creases it).
5. Writes camera5.py (next to this script), face5.npz (the fitted head in Blender camera mm: x right, y up, looking down
   -z), fitted-head.npz (the same head back in head coordinates, for views5.py) and the leftover errors."""
import sys, os, site
sys.path.append(site.getusersitepackages())
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import json
import numpy as np
import cv2
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
from scipy.interpolate import RBFInterpolator

HEAD, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
import layout5 as L

d = np.load(HEAD)
hv, hf = d['head_v'].astype(np.float64), d['head_f']
eyes = {s: d['eye_%s_v' % s].astype(np.float64) for s in 'LR'}
ef = {s: d['eye_%s_f' % s] for s in 'LR'}
C = (hv.min(0) + hv.max(0)) / 2                       # views5.py's centre


# ── 1. the mesh's landmarks ──
def raycast(o, dvec, V=hv, Fc=hf):
    """first hit of the ray o + t dvec on the mesh (Moller-Trumbore over every triangle)"""
    a, b, c = V[Fc[:, 0]], V[Fc[:, 1]], V[Fc[:, 2]]
    e1, e2 = b - a, c - a
    p = np.cross(dvec, e2); det = (e1 * p).sum(1)
    ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
    s = o - a; u = (s * p).sum(1) * inv
    q = np.cross(s, e1); v = (q @ dvec) * inv; t = (q * e2).sum(1) * inv
    hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0)
    if not hit.any(): return None
    return o + dvec * t[hit].min()


def view_axes(name):
    dv = {'front': np.array([0, 0, 1.0]), 'below': np.array([0, -np.sin(np.radians(35)), np.cos(np.radians(35))])}[name]
    up = np.array([0, 1.0, 0]); up = up - dv * (up @ dv); up /= np.linalg.norm(up)
    return dv, up, np.cross(up, dv)


def pick(spec):
    kind, a, b = spec
    dv, up, xr = view_axes(kind)
    if kind == 'front':
        o = np.array([a, b, C[2] + 1000.0])
    else:
        o = C + dv * 1000 + (a - 600) / 5.0 * xr - (b - 700) / 5.0 * up
    p = raycast(o, -dv)
    if p is None: raise SystemExit('no hit for %r' % (spec,))
    return p


names = list(L.LANDMARKS)
obj = np.array([pick(L.LANDMARKS[n][2]) for n in names])
img = np.array([L.LANDMARKS[n][0] for n in names], np.float64)
wts = np.array([L.LANDMARKS[n][1] for n in names])
np.savez(os.path.join(OUT, 'markers.npz'), p=obj)
with open(os.path.join(OUT, 'markers.json'), 'w') as fh:
    json.dump({n: [round(float(v), 2) for v in p] for n, p in zip(names, obj)}, fh, indent=0)
print('picked', len(names), 'landmarks on the mesh')
if len(sys.argv) > 3 and sys.argv[3] == 'picks':
    raise SystemExit

# the head about the landmarks' middle, so scaling stretches it about there
O0 = obj.mean(0)
hv0, obj0 = hv - O0, obj - O0
eyes0 = {s: eyes[s] - O0 for s in 'LR'}
outline = np.array(L.OUTLINE, np.float64)
# each edge and the two triangles on it, for the silhouette
E = np.concatenate([hf[:, [0, 1]], hf[:, [1, 2]], hf[:, [2, 0]]]); Fi = np.tile(np.arange(len(hf)), 3)
key = np.sort(E, 1); order = np.lexsort((key[:, 1], key[:, 0])); ks = key[order]
same = np.all(ks[1:] == ks[:-1], 1)
EF = np.stack([Fi[order][:-1][same], Fi[order][1:][same]], 1); EV = ks[:-1][same]


def K_of(f):
    return np.array([[f, 0, L.CX], [0, f, L.CY], [0, 0, 1]])


def pose(x):
    R = cv2.Rodrigues(np.asarray(x[0:3], float))[0]; return R, np.asarray(x[3:6]), np.exp(x[6:9])


def to_cam(p, x):
    R, t, s = pose(x); return (p * s) @ R.T + t


def proj(c, f):
    return np.stack([f * c[..., 0] / c[..., 2] + L.CX, f * c[..., 1] / c[..., 2] + L.CY], -1)


def silhouette(x, f):
    """the mesh's outer silhouette: vertices on edges between triangles facing the camera and facing away, kept only
    where they lie on the outer edge of the projected head (so the nose's or the ear's own outlines don't count);
    returns their indices and where they fall in the photo"""
    c = to_cam(hv0, x)
    n = np.cross(c[hf[:, 1]] - c[hf[:, 0]], c[hf[:, 2]] - c[hf[:, 0]])
    facing = (n * c[hf].mean(1)).sum(1) < 0
    sil = facing[EF[:, 0]] != facing[EF[:, 1]]
    vi = np.unique(EV[sil].ravel())
    uv = proj(c, f); k = 1 / 8.0
    m = np.zeros((int(L.H * k) + 1, int(L.W * k) + 1), np.uint8)
    cv2.fillPoly(m, list(np.round(uv[hf[facing]] * k).astype(np.int32)), 255)
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    rim = np.vstack([q[:, 0] for q in cs]).astype(np.float64) / k
    dd = cKDTree(rim).query(uv[vi])[0]
    vi = vi[dd < 2.5 / k]
    return vi, uv[vi]


def residual(x, f, corr):
    pr = proj(to_cam(obj0, x), f)
    r = ((pr - img) * wts[:, None]).ravel()
    if corr is not None:
        vi, tgt = corr
        r = np.concatenate([r, 0.25 * (proj(to_cam(hv0[vi], x), f) - tgt).ravel()])
    return r


LIM = np.log(1.12)
span = np.linalg.norm(obj0[names.index('exL')] - obj0[names.index('exR')])
scan = []
for f_mm in np.arange(50, 161, 10):              # portrait lenses: a wide lens up close would bend her face far more
    f = f_mm * L.H / 36.0; K = K_of(f)
    best = None
    for pitch in range(-70, 71, 10):
        for yaw in range(-50, 51, 10):
            a, b = np.radians(pitch), np.radians(yaw)
            Rx = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
            Ry = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]])
            r0 = cv2.Rodrigues(np.diag([1.0, -1.0, -1.0]) @ Rx @ Ry)[0]
            t0 = np.array([[0.0], [0.0], [f * span / 2250.0]])
            ok, rv, tv = cv2.solvePnP(obj0, img, K, None, rvec=r0.copy(), tvec=t0, useExtrinsicGuess=True,
                                      flags=cv2.SOLVEPNP_ITERATIVE)
            if not ok or tv[2, 0] <= 0: continue
            x = np.concatenate([rv[:, 0], tv[:, 0], np.zeros(3)])
            e = np.abs(residual(x, f, None)).sum()
            if best is None or e < best[0]: best = (e, x)
    x = best[1]
    # refine: weighted, the head's proportions free within 12 %, the silhouette pulled to the outline
    lo = np.full(9, -np.inf); hi = np.full(9, np.inf); lo[6:] = -LIM; hi[6:] = LIM
    corr = None
    for it in range(4):
        x = least_squares(residual, x, args=(f, corr), bounds=(lo, hi)).x
        vi, sp = silhouette(x, f)
        j = cKDTree(sp).query(outline)[1]
        corr = (vi[j], outline)
    x = least_squares(residual, x, args=(f, corr), bounds=(lo, hi)).x
    err = np.hypot(*(proj(to_cam(obj0, x), f) - img).T)
    vi, sp = silhouette(x, f); oerr = cKDTree(sp).query(outline)[0]
    score = (err * wts).sum() / wts.sum() + 0.3 * oerr.mean()
    scan.append((score, f, x, err, oerr))
    print('f %3d mm  distance %4.0f mm  landmarks %5.1f px (weighted)  outline %5.1f px  scale %s' % (
        f_mm, x[5], (err * wts).sum() / wts.sum(), oerr.mean(), np.round(np.exp(x[6:9]), 3)), flush=True)

score, f, x, err, oerr = min(scan, key=lambda s: s[0])
R, t, s = pose(x)
print('\nchosen: f %.0f px (%.0f mm on 36 mm), distance %.0f mm, scale (width, height, depth) %s' % (
    f, f * 36 / L.H, t[2], np.round(s, 3)))
for n, e, a, b in zip(names, err, proj(to_cam(obj0, x), f), img):
    print('  %-12s %6.1f px   (%+5.0f, %+5.0f)' % (n, e, a[0] - b[0], a[1] - b[1]))
print('  outline: %s px' % np.round(oerr, 0))
print('the face points (camera x right, y down, z away):', np.round(R @ np.array([0, 0, 1.0]), 3))

# ── 3. the small correction, in 3D ──
cam_v = to_cam(hv0, x); cam_obj = to_cam(obj0, x)
vi, sp = silhouette(x, f); j = cKDTree(sp).query(outline)[1]
anchors = np.vstack([cam_obj, cam_v[vi[j]]])
targets = np.vstack([img, outline])
cur = proj(anchors, f)
disp = np.zeros_like(anchors)
disp[:, 0] = (targets[:, 0] - cur[:, 0]) * anchors[:, 2] / f
disp[:, 1] = (targets[:, 1] - cur[:, 1]) * anchors[:, 2] / f
mag = np.linalg.norm(disp, axis=1); disp *= np.minimum(1.0, 4.0 / np.maximum(mag, 1e-9))[:, None]
SIG = 14.0
rbf = RBFInterpolator(anchors, disp, kernel='gaussian', epsilon=1.0 / SIG, smoothing=0.5)
atree = cKDTree(anchors)


def correct(p):
    dlt = rbf(p)
    near = atree.query(p)[0]
    fade = np.clip((30.0 - near) / 20.0, 0, 1); fade = fade * fade * (3 - 2 * fade)
    dlt *= fade[:, None]
    m = np.linalg.norm(dlt, axis=1); dlt *= np.minimum(1.0, 4.0 / np.maximum(m, 1e-9))[:, None]
    return p + dlt


fit_v = correct(cam_v)
fit_e = {s_: correct(to_cam(eyes0[s_], x)) for s_ in 'LR'}
after = np.hypot(*(proj(correct(cam_obj), f) - img).T)
print('after the 3D correction: landmarks %.1f px mean (weighted %.1f), max %.1f; largest move %.1f mm' % (
    after.mean(), (after * wts).sum() / wts.sum(), after.max(), np.linalg.norm(fit_v - cam_v, axis=1).max()))
for n, e in zip(names, after):
    if e > 25: print('  still off: %-12s %.0f px' % (n, e))

# ── 4. the local fit: where the hardware goes only (her left orbit and brow, the nose bridge, under her right eye) ──
# a larger smooth correction from the landmarks there plus the brows, iterated, each step square to the viewing ray,
# the mouth held still, faded out 20-40 mm from the nearest of those landmarks and capped at 8 mm in all
LOCAL = ['exR', 'lidR_up', 'lidR_lo', 'enL', 'exL', 'lidL_up', 'lidL_lo', 'browR_out', 'browR_peak', 'browR_in',
         'browL_in', 'browL_peak', 'browL_out', 'nasion', 'midbridge', 'tip', 'nostril_r', 'nostril_l', 'subnasale',
         'alar_r', 'alar_l']
HOLD = ['cheilion_r', 'cheilion_l', 'ls', 'stomion', 'li', 'pogonion']
loc = np.array([names.index(n) for n in LOCAL]); hold = np.array([names.index(n) for n in HOLD])
CAP_L = 8.0
pre_v, pre_e = fit_v.copy(), {s_: fit_e[s_].copy() for s_ in 'LR'}
lm = correct(cam_obj); lm0 = lm.copy()


def fade_l(p, tree):
    near = tree.query(p)[0]
    w = np.clip((40.0 - near) / 20.0, 0, 1); return w * w * (3 - 2 * w)


# how firmly each point is matched: the eye corners and the nose firmly; her left brow (where the steel goes) a little
# looser; her right brow (hair, not bone, and no hardware there) and the held mouth loosely, so the correction stays a
# smooth one and doesn't crease the brow
def firm(n):
    if n.startswith('browR'): return 30.0
    if n.startswith('browL'): return 2.0
    return 0.8
SM = np.array([firm(n) for n in LOCAL] + [3.0] * len(HOLD))
SIG_L, STEPS = 22.0, 6                       # the kernel's reach (mm) and how many rounds
for it in range(STEPS):
    cur = proj(lm, f)
    A = np.vstack([lm[loc], lm[hold]])
    D = np.zeros_like(A)
    D[:len(loc), :2] = (img[loc] - cur[loc]) * lm[loc, 2:3] / f
    rbf_l = RBFInterpolator(A, D, kernel='gaussian', epsilon=1.0 / SIG_L, smoothing=SM,
                            degree=1)
    ltree = cKDTree(lm[loc])
    step = lambda p: rbf_l(p) * fade_l(p, ltree)[:, None]
    fit_v = fit_v + step(fit_v)
    fit_e = {s_: fit_e[s_] + step(fit_e[s_]) for s_ in 'LR'}
    lm = lm + step(lm)
    # the cap, on the total local move
    for arr, ref in ((fit_v, pre_v), (fit_e['L'], pre_e['L']), (fit_e['R'], pre_e['R']), (lm, lm0)):
        dd = arr - ref; m = np.linalg.norm(dd, axis=1)
        arr[:] = ref + dd * np.minimum(1.0, CAP_L / np.maximum(m, 1e-9))[:, None]
    le = np.hypot(*(proj(lm, f) - img).T)
    print('local fit, step %d: region landmarks %.1f px mean, max %.1f (%s)' % (
        it + 1, le[loc].mean(), le[loc].max(), names[loc[np.argmax(le[loc])]]), flush=True)
le = np.hypot(*(proj(lm, f) - img).T)
print('after the local fit (largest local move %.1f mm):' % np.linalg.norm(fit_v - pre_v, axis=1).max())
for n, e in zip(names, le):
    print('  %-12s %6.1f px%s' % (n, e, '' if names.index(n) in loc else '   (outside the region)'))

with open(os.path.join(HERE, 'camera5.py'), 'w') as fh:
    fh.write('"""written by fit5.py: the camera that took the photo and the head\'s pose (head mm about LM_CENTRE, scaled by '
             'SCALE, -> OpenCV camera mm)"""\n')
    fh.write('F_PX = %.3f\n' % f)
    fh.write('R_HEAD = %r\n' % [[round(float(v), 6) for v in row] for row in R])
    fh.write('T_HEAD = %r\n' % [round(float(v), 3) for v in t])
    fh.write('SCALE = %r\n' % [round(float(v), 4) for v in s])
    fh.write('LM_CENTRE = %r\n' % [round(float(v), 3) for v in O0])
B = np.array([1.0, -1.0, -1.0])
np.savez(os.path.join(OUT, 'face5.npz'), head_v=fit_v * B, head_f=hf, eyeL_v=fit_e['L'] * B, eyeL_f=ef['L'],
         eyeR_v=fit_e['R'] * B, eyeR_f=ef['R'], eyeL_c=fit_e['L'].mean(0) * B, eyeR_c=fit_e['R'].mean(0) * B,
         F_PX=f, R=R, T=t)
# back to head coordinates (the pose undone, the fitted shape kept), to look at it from any side
back = lambda c: (c - t) @ R + O0
np.savez(os.path.join(OUT, 'fitted-head.npz'), v=back(fit_v), f=hf, base=hv)
np.savez(os.path.join(OUT, 'fit-points.npz'), names=np.array(names), img=img, outline=outline,
         fitted=proj(lm, f), posed=proj(cam_obj, f), local=np.array(LOCAL))
print('written', OUT)
