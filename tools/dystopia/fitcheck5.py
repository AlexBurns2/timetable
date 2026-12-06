"""Dystopia, Home round 5: the three pictures that say whether the head fit is good enough to build on.

  python -I tools/dystopia/fitcheck5.py <photo.jpg> <fit dir> <out dir>

reads, from the fit dir: face5.npz, fit-points.npz (fit5.py), clay.png, clay-pos.exr, clay-id.exr (scene5.py clay), and
fitted-front.png, fitted-threeq.png, fitted-side.png, base-front.png, base-threeq.png, base-side.png (views5.py)
writes
  fitcheck-camera.png   the photo beside the fitted head as clay, through the matched camera, the same size
  fitcheck-overlay.png  the fitted head's visible outlines (silhouette, eye openings, nostril rims, lip line) over the
                        photo, with the landmarks: green where they are in the photo, magenta where the fit puts them
  fitcheck-views.png    the fitted head from the front, three-quarter and side, over the base head the same way
  fitcheck-local.png    where the hardware goes, at half size: the fitted head's eye openings and nose outline against
                        her lines (layout5.TRACE, green), her measured brow, the landmarks, and how far apart they are"""
import sys, os, site
sys.path.append(site.getusersitepackages()); os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
import numpy as np
import cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layout5 as L

PHOTO, FIT, OUT = sys.argv[1:4]
Q = 0.25                                          # the clay renders are a quarter of the photo's size
g = cv2.imread(PHOTO, cv2.IMREAD_GRAYSCALE)
H, W = g.shape
small = cv2.resize(g, (int(round(W * Q)), int(round(H * Q))), interpolation=cv2.INTER_AREA)
clay = cv2.imread(os.path.join(FIT, 'clay.png'), cv2.IMREAD_GRAYSCALE)
clay = cv2.resize(clay, (small.shape[1], small.shape[0]))
gap = np.full((small.shape[0], 16), 255, np.uint8)
cv2.imwrite(os.path.join(OUT, 'fitcheck-camera.png'), np.concatenate([small, gap, clay], 1))

# ── the outlines ──
d = np.load(os.path.join(FIT, 'face5.npz'))
V, F, f = d['head_v'], d['head_f'], float(d['F_PX'])
cx, cy = W / 2.0, H / 2.0
uv = np.stack([cx + f * V[:, 0] / -V[:, 2], cy - f * V[:, 1] / -V[:, 2]], 1)
n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
facing = (n * -V[F].mean(1)).sum(1) > 0
E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); Fi = np.tile(np.arange(len(F)), 3)
key = np.sort(E, 1); order = np.lexsort((key[:, 1], key[:, 0])); ks = key[order]
same = np.all(ks[1:] == ks[:-1], 1)
EF = np.stack([Fi[order][:-1][same], Fi[order][1:][same]], 1); EV = ks[:-1][same]
sil = EV[facing[EF[:, 0]] != facing[EF[:, 1]]]
pos = cv2.imread(os.path.join(FIT, 'clay-pos.exr'), cv2.IMREAD_UNCHANGED)
depth = np.where(pos[..., 3] > 0.5, -pos[..., 0], np.inf)          # EXR channels come as B, G, R, A: z is channel 0
mid = (V[sil[:, 0]] + V[sil[:, 1]]) / 2; mz = -mid[:, 2]
mp = (uv[sil[:, 0]] + uv[sil[:, 1]]) / 2 * Q
ix = np.clip(mp[:, 0].astype(int), 0, depth.shape[1] - 1); iy = np.clip(mp[:, 1].astype(int), 0, depth.shape[0] - 1)
# an edge is hidden only if everything round its pixel is well in front of it (the outer outline touches the background)
win = np.max(np.stack([depth[np.clip(iy + a, 0, depth.shape[0] - 1), np.clip(ix + b, 0, depth.shape[1] - 1)]
                       for a in (-2, 0, 2) for b in (-2, 0, 2)]), 0)
vis = mz <= win + 2.0
S = 0.4
im = cv2.cvtColor(cv2.resize(g, None, fx=S, fy=S, interpolation=cv2.INTER_AREA), cv2.COLOR_GRAY2BGR)
im = (im * 0.85).astype(np.uint8)
for a, b in sil[vis]:
    cv2.line(im, tuple(np.round(uv[a] * S * 16).astype(int)), tuple(np.round(uv[b] * S * 16).astype(int)), (255, 255, 0), 1,
             cv2.LINE_AA, shift=4)
ids = cv2.imread(os.path.join(FIT, 'clay-id.exr'), cv2.IMREAD_UNCHANGED)
eye = ((ids[..., 1] > 0.5) & (ids[..., 3] > 0.5)).astype(np.uint8)
eye = cv2.resize(eye, (im.shape[1], im.shape[0]), interpolation=cv2.INTER_NEAREST)
cs, _ = cv2.findContours(eye, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
cv2.drawContours(im, cs, -1, (0, 200, 255), 1, cv2.LINE_AA)
P = np.load(os.path.join(FIT, 'fit-points.npz'))
for (a, b), (c, e) in zip(P['img'], P['fitted']):
    cv2.circle(im, (int(a * S), int(b * S)), 7, (0, 255, 0), 2, cv2.LINE_AA)
    cv2.circle(im, (int(c * S), int(e * S)), 3, (255, 0, 255), -1, cv2.LINE_AA)
for a, b in P['outline']:
    cv2.drawMarker(im, (int(a * S), int(b * S)), (0, 255, 0), cv2.MARKER_CROSS, 14, 2)
cv2.imwrite(os.path.join(OUT, 'fitcheck-overlay.png'), im[: int(3600 * S)])


# ── the local check, where the hardware goes ──
def dense(pts, step=4.0):
    pts = np.asarray(pts, np.float64); out = [pts[:1]]
    for a, b in zip(pts[:-1], pts[1:]):
        k = max(1, int(np.ceil(np.linalg.norm(b - a) / step)))
        out.append(a + (b - a) * (np.arange(1, k + 1)[:, None] / k))
    return np.vstack(out)


# the mesh's lines in photo pixels: each eye's opening (the eyeball's visible outline), and the nose's own outline
lines = {}
eye_full = ((ids[..., 1] > 0.5) & (ids[..., 3] > 0.5)).astype(np.uint8)
cs, _ = cv2.findContours(eye_full, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
for c in cs:
    pts = c[:, 0].astype(np.float64) / Q
    if len(pts) < 8: continue
    k = 'eyeL' if pts[:, 0].mean() > 1800 else 'eyeR'          # her left eye is on the viewer's right
    lines[k] = np.vstack([lines.get(k, np.zeros((0, 2))), pts])
base = np.load(os.path.join(FIT, 'fitted-head.npz'))['base']
vs = sil[vis]
# at the corners the eyeball's outline stops short of the lids' (the inner corner's caruncle is skin): the lid margins
# there are the mesh's own visible outlines, so those count too, near each eye
for k in ('eyeL', 'eyeR'):
    if k not in lines: continue
    lo_, hi_ = lines[k].min(0) - 120, lines[k].max(0) + 120
    mid2 = (uv[vs[:, 0]] + uv[vs[:, 1]]) / 2
    near = np.all((mid2 > lo_) & (mid2 < hi_), 1)
    lid = (base[vs[:, 0], 2] > 126) & (np.abs(base[vs[:, 0], 1] - 765) < 9)       # the lids' band on the base head
    lines[k] = np.vstack([lines[k]] + [dense([uv[a], uv[b]], 2.0) for a, b in vs[near & lid]])
# the nose (bridge, sides, wings) on the base head
nose_v = (np.abs(base[:, 0] - 1462.6) < 22) & (base[:, 1] > 710) & (base[:, 1] < 772) & (base[:, 2] > 137)
nose_e = vs[nose_v[vs[:, 0]] & nose_v[vs[:, 1]]]
lines['nose'] = np.vstack([dense([uv[a], uv[b]], 2.0) for a, b in nose_e]) if len(nose_e) else np.zeros((0, 2))
pairs = {'eyeL_upper': 'eyeL', 'eyeL_lower': 'eyeL', 'eyeR_upper': 'eyeR', 'eyeR_lower': 'eyeR', 'nose_side': 'nose'}
report = []
for name, tr in L.TRACE.items():
    q = dense(tr); m = lines.get(pairs[name])
    if m is None or not len(m): report.append((name, None, None, None, None)); continue
    dd = np.sqrt(((q[:, None, :] - m[None, :, :]) ** 2).sum(-1)).min(1)
    report.append((name, dd.mean(), dd.max(), q, dd))
X0, Y0, X1, Y1, S2 = 600, 100, 3500, 1800, 0.5
col = cv2.cvtColor(cv2.imread(PHOTO), cv2.COLOR_BGR2GRAY)[Y0:Y1, X0:X1]
im2 = cv2.cvtColor((cv2.resize(col, None, fx=S2, fy=S2, interpolation=cv2.INTER_AREA) * 0.8).astype(np.uint8), cv2.COLOR_GRAY2BGR)
to2 = lambda p: tuple(np.round((np.asarray(p, float) - (X0, Y0)) * S2 * 16).astype(int))
for a, b in vs:
    cv2.line(im2, to2(uv[a]), to2(uv[b]), (200, 200, 0), 1, cv2.LINE_AA, shift=4)
for a, b in nose_e:
    cv2.line(im2, to2(uv[a]), to2(uv[b]), (255, 255, 0), 2, cv2.LINE_AA, shift=4)
for c in cs:
    pts = c[:, 0].astype(np.float64) / Q
    cv2.polylines(im2, [np.array([to2(p) for p in pts])], True, (0, 170, 255), 2, cv2.LINE_AA, shift=4)
for name, mn, mx, q, dd in report:          # her lines: green where the head's line is within 30 px, red where not
    if q is None: continue
    for a, b, e in zip(q[:-1], q[1:], dd[1:]):
        cv2.line(im2, to2(a), to2(b), (60, 255, 60) if e <= 30 else (40, 40, 255), 2, cv2.LINE_AA, shift=4)
# the socket's opening (all of it is cut away; its rim and what's round it are what must sit right)
cv2.polylines(im2, [np.array([to2(p) for p in L.OPENING])], True, (220, 220, 220), 1, cv2.LINE_AA, shift=4)
for ln in (L.BROW_TOP, L.BROW_BOT):
    cv2.polylines(im2, [np.array([to2(p) for p in ln])], False, (60, 255, 60), 1, cv2.LINE_AA, shift=4)
loc = set(P['local']) if 'local' in P.files else set()
for nm, (a, b), (c, e) in zip(P['names'], P['img'], P['fitted']):
    if nm not in loc: continue
    cv2.circle(im2, to2((a, b)), 6 * 16, (60, 255, 60), 1, cv2.LINE_AA, shift=4)
    cv2.circle(im2, to2((c, e)), 2 * 16, (255, 0, 255), -1, cv2.LINE_AA, shift=4)
    cv2.putText(im2, '%s %.0f' % (nm, np.hypot(a - c, b - e)), (int((a - X0) * S2) + 8, int((b - Y0) * S2) - 6),
                cv2.FONT_HERSHEY_SIMPLEX, 0.36, (255, 160, 255), 1, cv2.LINE_AA)
y = im2.shape[0] - 16 * (len(report) + 2)
cv2.rectangle(im2, (0, y - 20), (470, im2.shape[0]), (0, 0, 0), -1)
cv2.putText(im2, "her lines to the head's (full-size px): mean / max / % within 30", (8, y - 4),
            cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
for i, (name, mn, mx, q, dd) in enumerate(report):
    txt = '%-11s %s' % (name, 'no line' if mn is None else '%5.1f / %5.1f / %3.0f%%' % (mn, mx, 100 * (dd <= 30).mean()))
    cv2.putText(im2, txt, (8, y + 16 * (i + 1)), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
cv2.imwrite(os.path.join(OUT, 'fitcheck-local.png'), im2)
for name, mn, mx, q, dd in report:
    print('  %-11s %s' % (name, 'no line' if mn is None else 'mean %5.1f px, max %5.1f px, within 30 px: %3.0f %%' % (
        mn, mx, 100 * (dd <= 30).mean())))


# ── the views ──
def row(prefix):
    ims = []
    for v in ('front', 'threeq', 'side'):
        a = cv2.imread(os.path.join(FIT, '%s-%s.png' % (prefix, v)))
        ims.append(cv2.resize(a[150:1150, 100:1100], (500, 500), interpolation=cv2.INTER_AREA))
    r = np.concatenate(ims, 1)
    cv2.putText(r, 'fitted' if prefix == 'fitted' else 'base head', (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (40, 40, 40), 2)
    return r
cv2.imwrite(os.path.join(OUT, 'fitcheck-views.png'), np.concatenate([row('fitted'), row('base')], 0))
print('written', OUT)
