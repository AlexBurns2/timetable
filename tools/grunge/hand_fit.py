"""Cybergrunge: fits the mechanical index (its three joints) and the camera to the Revision photo's real pointer, by
its outline, so the render can be set in by one uniform scale and turn (nothing stretched). The outline (TGT) is the
same as IDX in hand_photo.py; the last joint, the tip and the middle knuckle (above the picture) are held near where
the photo shows them, the camera on the finger's flank and its pad towards the pencil.

  py -I tools/grunge/hand_fit.py tools/grunge/hand.py <photo.jpg> <out dir> [fit.json to refine]

Prints the best fits; writes fit.json and fit.jpg (the traced outline red, the links green). The pose goes into
hand.py (POSES['photo2']); it also prints the camera (HAND_CAMX) and the index's two FIT points for hand_photo.py."""
import sys, os, math, json, time
import numpy as np
from PIL import Image, ImageDraw

HAND, PHOTO, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)
src = open(HAND, encoding='utf-8').read()
g = {'__name__': 'handfit', '__file__': HAND}
exec(compile(src[:src.index('\nif bpy is None:')], 'hand.py', 'exec'), g)
exec(compile(src[src.index('\nRES = (2400, 1800)'):src.index('\ndef area(')], 'hand-cam', 'exec'), g)
g['CAM_NAME'] = 'x'
base = {k: (list(v) if isinstance(v, (tuple, list)) else v) for k, v in g['POSES']['photo'].items()}
base['roll'] = 0.0
C = g['clouds']()
LIM = g['LIMIT']['index']

# the real pointer, traced (1400-wide photo px, unmirrored): top edge, lit edge, tip, the shaded underside along the pencil
TGT = [(314, 0), (536, 0), (565, 21), (594, 58), (607, 100), (619, 137), (627, 175), (644, 208), (665, 237), (682, 262),
       (690, 292), (696, 317), (699, 330), (690, 338), (665, 340), (640, 338), (623, 335), (607, 329), (585, 318),
       (565, 308), (545, 295), (532, 283), (511, 258), (486, 225), (469, 194), (451, 174), (429, 151), (395, 122),
       (357, 83), (340, 54), (326, 34)]
DOM = (150, 0, 900, 520)          # the scored window (its top is the photo's top: the finger beyond it is free)
SC = 0.5


def raster(polys):
    im = Image.new('L', (int((DOM[2] - DOM[0]) * SC), int((DOM[3] - DOM[1]) * SC)), 0); d = ImageDraw.Draw(im)
    for p in polys:
        if len(p) >= 3: d.polygon([((x - DOM[0]) * SC, (y - DOM[1]) * SC) for x, y in p], fill=255)
    return np.asarray(im) > 127


T_M = raster([TGT]); T_A = T_M.sum()


def hull(P):
    P = sorted(map(tuple, P))
    if len(P) < 3: return P
    def cr(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in P:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(P):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


SUB = {k: C[('index', k)][::2] for k in range(3)}


def project(x):
    """x: index joints (3), camera az, el, log dist, then the similarity: log scale, turn, shift x, y.
    Returns the links' outlines in photo px, and the camera."""
    a0, a1, a2, az, el, ld, ls, th, tx, ty = x
    pose = dict(base); pose['index'] = [a0, a1, a2]
    g['POSE'] = pose
    F = g['forward'](pose)
    f, ul = g['hand_axes']()
    aim = F[('index', 2)][:3, 3]                     # the camera looks at the last joint (the finger's middle in the picture)
    d = aim - g['TIP']
    look = (-(d @ f), d @ ul, d[2])
    g['CAMS']['x'] = (az, el, math.exp(ld), look, 160.0)
    s, c, sn = math.exp(ls), math.cos(th), math.sin(th)
    out = []
    for k in range(3):
        px, z = g['project_cam'](g['to_world'](F[('index', k)], SUB[k]))
        if (z <= 1).any(): return None, None
        q = np.stack([s * (c * px[:, 0] - sn * px[:, 1]) + tx, s * (sn * px[:, 0] + c * px[:, 1]) + ty], -1)
        out.append(hull(q))
    return out, F


def cost(x):
    a0, a1, a2, az, el, ld = x[:6]
    pen = 0.0
    for v, lo, lim in zip((a0, a1, a2), (-10, 0, -15), LIM):
        pen += max(0, lo - v) * 0.05 + max(0, v - lim) * 0.05
    pen += max(0, el - 88) * 0.05 + max(0, -20 - el) * 0.05 + max(0, math.log(150) - ld) * 2 + max(0, ld - math.log(4000)) * 2
    hs, F = project(x)
    if hs is None: return 9.0
    M = raster(hs)
    miss = (T_M & ~M).sum() / T_A; over = (M & ~T_M).sum() / T_A
    return 3 * miss + over + pen + extra(x, F)


Q_DIP, Q_TIP, SIG = np.array([520.0, 134.0]), np.array([686.0, 322.0]), 35.0   # the last joint (from the crease) and the tip's end
Q_PIP = np.array([350.0, -106.0])
N_PALM = np.array([-0.78, 0.63])                                               # the pencil's side of the finger, in the photo


def to_photo(x, pts):
    px, _ = g['project_cam'](np.atleast_2d(pts))
    s, c, sn = math.exp(x[6]), math.cos(x[7]), math.sin(x[7])
    return np.stack([s * (c * px[:, 0] - sn * px[:, 1]) + x[8], s * (sn * px[:, 0] + c * px[:, 1]) + x[9]], -1)


def extra(x, F):
    T2 = F[('index', 2)]
    a, b, c_ = to_photo(x, [T2[:3, 3], F[('index', 'tip')][:3, 3], F[('index', 1)][:3, 3]])
    e = (np.sum((a - Q_DIP) ** 2) + np.sum((b - Q_TIP) ** 2)) / SIG ** 2
    e += np.sum((c_ - Q_PIP) ** 2) / 50.0 ** 2                                   # the middle knuckle: above the picture, in line
    view = g['camera']()[0]
    side = math.degrees(math.acos(np.clip(abs(view @ T2[:3, 0]), -1, 1)))     # the camera on a flank of the finger
    e += max(0.0, side - 35.0) * 0.02
    m = T2[:3, 3] + T2[:3, 1] * 10.0
    u, v = to_photo(x, [m, m - T2[:3, 2] * 6.0])                                 # the pad's way, in the picture
    w = (v - u) / max(1e-6, np.linalg.norm(v - u))
    e += max(0.0, 0.8 - w @ N_PALM) * 2.0
    return 0.3 * e


def nm(f, x0, step, iters=600, tol=1e-5):
    n = len(x0); X = [np.array(x0, float)]
    for i in range(n):
        e = np.array(x0, float); e[i] += step[i]; X.append(e)
    Y = [f(x) for x in X]
    for it in range(iters):
        o = np.argsort(Y); X = [X[i] for i in o]; Y = [Y[i] for i in o]
        if abs(Y[-1] - Y[0]) < tol: break
        cen = np.mean(X[:-1], 0)
        xr = cen + (cen - X[-1]); yr = f(xr)
        if yr < Y[0]:
            xe = cen + 2 * (cen - X[-1]); ye = f(xe)
            X[-1], Y[-1] = (xe, ye) if ye < yr else (xr, yr)
        elif yr < Y[-2]: X[-1], Y[-1] = xr, yr
        else:
            xc = cen + 0.5 * (X[-1] - cen); yc = f(xc)
            if yc < Y[-1]: X[-1], Y[-1] = xc, yc
            else:
                for i in range(1, len(X)): X[i] = X[0] + 0.5 * (X[i] - X[0]); Y[i] = f(X[i])
    i = int(np.argmin(Y)); return X[i], Y[i]


def init_sim(a, az, el, ld):
    """a similarity that puts the projected tip on the photo's and lays the last link along the photo's finger"""
    x = [*a, az, el, ld, 0.0, 0.0, 0.0, 0.0]
    hs, F = project(x)
    if hs is None: return None
    p_tip = g['project_cam'](F[('index', 'tip')][:3, 3][None])[0][0]
    p_pip = g['project_cam'](F[('index', 2)][:3, 3][None])[0][0]
    v = p_tip - p_pip; Lr = np.linalg.norm(v)
    if Lr < 1: return None
    q_tip, q_pip = Q_TIP, Q_DIP
    w = q_tip - q_pip
    s = np.linalg.norm(w) / Lr; th = math.atan2(w[1], w[0]) - math.atan2(v[1], v[0])
    c, sn = math.cos(th), math.sin(th)
    t = q_tip - s * np.array([c * p_tip[0] - sn * p_tip[1], sn * p_tip[0] + c * p_tip[1]])
    return np.array([*a, az, el, ld, math.log(s), th, t[0], t[1]])


t0 = time.time()
STEP = [8, 8, 6, 15, 10, 0.3, 0.08, 0.08, 15, 15]
starts = []
if len(sys.argv) > 4: starts = [np.array(json.load(open(sys.argv[4]))['x'])]
else:
    for a in ([24, 14, -4], [42, 49, 0], [10, 30, 8], [60, 30, -6]):
        for az in range(-180, -60, 20):
            for el in (10, 30, 50):
                for ld in (math.log(400), math.log(1000)):
                    x = init_sim(a, az, el, ld)
                    if x is not None: starts.append(x)
print(len(starts), 'starts')
res = []
for x0 in starts:
    x, y = nm(cost, x0, STEP, iters=250 if len(starts) > 1 else 1500)
    res.append((y, list(x)))
res.sort(key=lambda r: r[0])
print('coarse best', [round(r[0], 3) for r in res[:8]], '%.0f s' % (time.time() - t0))
best = []
for y, x in res[:6]:
    for _ in range(3):
        x, y = nm(cost, x, [s_ * 0.5 for s_ in STEP], iters=1500)
    best.append((y, list(map(float, x))))
best.sort(key=lambda r: r[0])
for y, x in best:
    hs, _ = project(x); M = raster(hs)
    _, F_ = project(x)
    print('extra %.3f' % extra(x, F_), end='  ')
    print('%.4f miss %.3f over %.3f  joints %s  az %.1f el %.1f dist %.0f  scale %.4f turn %.1f' % (
        y, (T_M & ~M).sum() / T_A, (M & ~T_M).sum() / T_A, [round(v, 1) for v in x[:3]], x[3], x[4], math.exp(x[5]),
        math.exp(x[6]), math.degrees(x[7])))
json.dump({'x': best[0][1], 'all': best}, open(os.path.join(OUT, 'fit.json'), 'w'), indent=1)

# a picture: the photo, the traced finger (red), the fitted links (green)
ph = Image.open(PHOTO).convert('L'); k = ph.width / 1400
x0_, y0_, x1_, y1_ = 220, 0, 820, 420; S2 = 1.5
im = ph.crop((int(x0_ * k), int(y0_ * k), int(x1_ * k), int(y1_ * k))).resize((int((x1_ - x0_) * S2), int((y1_ - y0_) * S2))).convert('RGB')
d = ImageDraw.Draw(im)
def P(p): return [((x - x0_) * S2, (y - y0_) * S2) for x, y in p]
d.line(P(TGT + TGT[:1]), fill=(255, 40, 40), width=2)
for y, x in best[:1]:
    hs, _ = project(x)
    for h in hs: d.line(P(h + h[:1]), fill=(40, 220, 60), width=2)
im.save(os.path.join(OUT, 'fit.jpg'), quality=85)
print('done %.0f s' % (time.time() - t0))

# what the render and the compositor take: the camera, and two render points (1440-wide px) with where they land
x = best[0][1]; project(x)
az, el, dist, look, lens = g['CAMS']['x']
print('pose photo2 index (%.2f, %.2f, %.2f)' % tuple(x[:3]))
print('HAND_CAMX="%.2f,%.2f,%.1f,%.2f,%.2f,%.2f,%.0f"' % (az, el, dist, look[0], look[1], look[2], lens))
s_, th = math.exp(x[6]), x[7]
for p in ((600, 450), (1800, 1350)):
    q = (s_ * (math.cos(th) * p[0] - math.sin(th) * p[1]) + x[8], s_ * (math.sin(th) * p[0] + math.cos(th) * p[1]) + x[9])
    print('FIT point', (p[0] * 0.6, p[1] * 0.6), '->', (round(q[0], 1), round(q[1], 1)))
