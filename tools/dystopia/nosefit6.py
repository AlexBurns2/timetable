"""Dystopia, Home round 6: the fitted head's nose brought in to her nose's outline in the photo (scene6.py imports it).

Round 5's fit leaves the left flank of the mesh's nose 30 to 70 px outside her real outline (its nose is wider there than
hers), so a seam that wraps round her nose cannot narrow to nothing where her nose turns away from the camera. This moves
the flank's vertices sideways, square to the camera's ray (each keeps its distance from the camera, so only where it
shows changes), by what the outline is out on its row: in full at the outline and on the hidden side just behind it,
easing to nothing about 200 px in toward the ridge and back toward her far cheek behind the nose. Two passes.

Runs inside Blender (mathutils). Coordinates: the camera at the origin looking down -z, as scene5.py; photo pixels from
layout5.py."""
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# her nose's outline in the photo, from where it starts to hide her far cheek (the inner corner of her eye) down to the
# wing of her nose (scene6.py's NOSE_EDGE)
NOSE_EDGE = [(1557.0, 844.0), (1480.0, 912.0), (1408.6, 982.6), (1350.0, 1040.0), (1300.0, 1095.0), (1262.0, 1160.0),
             (1245.0, 1220.0), (1246.3, 1259.1), (1243.0, 1320.0)]
ROWS = np.arange(846.0, 1296.0, 10.0)
Y_FADE = (1262.0, 1292.0)           # below this the outline is the wing of her nose: left as it is


def smooth01(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def outline_rows(V, F, L):
    """per row: the mesh's nose outline x (the first jump of 6 mm or more going left from the ridge), the depth just on
    the nose side of it, and the depth of what lies behind (her far cheek)"""
    bvh = BVHTree.FromPolygons([tuple(p) for p in V], [tuple(t) for t in F])
    ne = np.array(NOSE_EDGE)
    out = []
    for y in ROWS:
        xp = float(np.interp(y, ne[:, 1], ne[:, 0]))
        xs = np.arange(xp + 260.0, xp - 260.0, -1.0)
        dist = []
        for x in xs:
            loc, nor, idx, t = bvh.ray_cast(Vector((0, 0, 0)), Vector(L.ray(x, y)).normalized(), 5000.0)
            dist.append(np.nan if loc is None else t)
        dist = np.array(dist)
        j = np.nonzero(np.nan_to_num(np.diff(dist), nan=99.0) > 6.0)[0]
        if not len(j):
            out.append((y, np.nan, xp, np.nan, np.nan)); continue
        j = j[0]
        out.append((y, xs[j], xp, dist[j], dist[min(j + 3, len(dist) - 1)]))
    return np.array(out)


def fit_nose(V, F, L, passes=2, log=print):
    V = np.array(V, float)
    for ps in range(passes):
        R = outline_rows(V, F, L)
        ok = ~np.isnan(R[:, 1])
        y, xh, xp, tc, tb = (R[ok, k] for k in range(5))
        dx = xp - xh                                     # px to move the outline by (+: to the right)
        dx = np.convolve(np.pad(dx, 2, mode='edge'), np.ones(5) / 5, mode='valid')
        dx = dx * (1 - smooth01(*Y_FADE, y))
        log('nose fit pass %d: outline out by %s px (rows %d..%d)' % (
            ps + 1, ' '.join('%.0f' % v for v in (xp - xh)[::5]), y[0], y[-1]))
        P = np.array([L.project(p) for p in V])
        dist = np.linalg.norm(V, axis=1)
        vy = P[:, 1]
        inrow = (vy > y[0] - 15) & (vy < y[-1] + 15)
        xh_v = np.interp(vy, y, xh); dx_v = np.interp(vy, y, dx)
        tc_v = np.interp(vy, y, tc); tb_v = np.interp(vy, y, tb)
        s = P[:, 0] - xh_v                                # px right of the mesh's outline
        w_lat = 1 - smooth01(25.0, 200.0, s)
        w_lat = np.where(s < -80.0, 0.0, w_lat)
        # in depth: the flank (as deep as the outline or a little deeper: the hidden side behind it) moves in full, her
        # far cheek behind does not
        w_dep = 1 - smooth01(tc_v + 2.0, np.maximum(tb_v - 2.0, tc_v + 3.0), dist)
        w_row = smooth01(y[0] - 15, y[0] + 15, vy) * (1 - smooth01(y[-1] - 15, y[-1] + 15, vy))
        w = np.where(inrow, w_lat * w_dep * w_row, 0.0)
        mv = np.nonzero(w * np.abs(dx_v) > 0.05)[0]
        for i in mv:
            u2 = P[i, 0] + w[i] * dx_v[i]
            d2 = np.array(L.ray(u2, P[i, 1]), float); d2 /= np.linalg.norm(d2)
            V[i] = d2 * dist[i]
        log('nose fit pass %d: %d vertices moved' % (ps + 1, len(mv)))
    R = outline_rows(V, F, L)
    ok = ~np.isnan(R[:, 1])
    log('nose fit: now out by %s px' % ' '.join('%.0f' % v for v in (R[ok, 2] - R[ok, 1])[::5]))
    return V
