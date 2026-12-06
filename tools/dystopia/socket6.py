"""Dystopia, Home round 6: the socket behind the opening, built round the camera module (scene6.py imports it).

Everything here is in the module's frame (parts6.py: x along the tilt axis to the picture's right, y up, z out of the
socket toward the viewer) and in the module's units (SCALE6 mm each); it is parented to the module's base empty.

What each part is, what holds it, and why it is there:
  ledge      the housing's front flange, just inside the opening: the plates' open edges stand on it
  housing    one cast pocket from the ledge back to a flat back wall; its sides and floor open out under the plates (out
             of sight), its roof slopes down toward the back; the floor is flat where the pan base stands
  bosses     four cast bosses on the roof, the board's standoffs
  board      the camera's interface board, screwed to the bosses; the camera's flex comes up to it in a loose loop (the
             head pans and tilts) and plugs into its connector
  loom       from the board's other connector along the roof, held by a screwed clip, out through a grommet in the back
             wall toward the temple
  tilt pair  the tilt gearmotor's two wires from the drum's cap, back to their own grommet in the back wall
  pan pair   the pan gearmotor's two wires, down to the floor and back along it to a grommet low in the back wall

One sentence: the camera's flex loops up to a board on the roof and a loom leaves that board for the temple; the tilt
motor sits in the drum on the right arm, the pan motor drives the big gear through its pinion, and their wires leave
through grommets in the back wall.
"""
import math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import parts5 as P5
import parts6 as P6
from parts5 import nrm, frame, turn, prism, tube, ribbon, bezier, place

BACK_Z = -27.0                  # the back wall
FLOOR_Y = -33.0                 # the floor (the pan base stands on it)
ROOF_Y = 23.0                   # the roof where it meets the back wall
BOX_X = (-29.5, 34.0)           # the side walls at the back
BOX_R = 6.0
C_BOX = np.array([2.5, -3.0])   # the pocket's axis (x, y), for matching the opening's ring to the back wall's


def rrect_loop(x0, x1, y0, y1, r, step=0.25):
    pts = []
    for (cx, cy, a0) in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for a in np.linspace(a0, a0 + 90, max(4, int(r * math.pi / 2 / step)), endpoint=False):
            pts.append((cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))))
        # the straight side after this corner
        a1 = math.radians(a0 + 90); p0 = np.array([cx + r * math.cos(a1), cy + r * math.sin(a1)])
        nxt = {(-90): (x1, y1 - r), 0: (x0 + r, y1), 90: (x0, y0 + r), 180: (x1 - r, y0)}[a0]
        L_ = np.linalg.norm(np.array(nxt) - p0)
        for t in np.linspace(0, 1, max(2, int(L_ / step)), endpoint=False):
            pts.append(tuple(p0 + (np.array(nxt) - p0) * t))
    return np.array(pts)


def ring_angle(P, c=C_BOX):
    return np.arctan2(P[:, 1] - c[1], P[:, 0] - c[0])


def back_points(S, c=C_BOX):
    """where the back wall's outline meets the ray from the pocket's axis through each ring point (x, y)"""
    B = rrect_loop(BOX_X[0], BOX_X[1], FLOOR_Y, ROOF_Y, BOX_R)
    aB = ring_angle(B, c); o = np.argsort(aB); aB = aB[o]; B = B[o]
    aB = np.concatenate([aB - 2 * np.pi, aB, aB + 2 * np.pi]); B = np.concatenate([B, B, B])
    a = ring_angle(S, c)
    return np.stack([np.interp(a, aB, B[:, 0]), np.interp(a, aB, B[:, 1])], 1)


def rim_ring(W, N, step=0.6):
    """the plates' open-edge wall bottoms (module frame), in order round the pocket's axis and evenly spaced; with their
    normals and the inward direction along her face"""
    a = ring_angle(W); o = np.argsort(a); W = W[o]; N = N[o]
    # even spacing along the ring
    Wc = np.vstack([W, W[:1]]); seg = np.linalg.norm(np.diff(Wc, axis=0), axis=1); s = np.concatenate([[0], np.cumsum(seg)])
    n = int(s[-1] / step); t = np.linspace(0, s[-1], n, endpoint=False)
    Nc = np.vstack([N, N[:1]])
    W2 = np.stack([np.interp(t, s, Wc[:, k]) for k in range(3)], 1)
    N2 = nrm(np.stack([np.interp(t, s, Nc[:, k]) for k in range(3)], 1))
    # a light smoothing (two plates meet at the opening's corners, their walls a little apart)
    for _ in range(1):
        W2 = 0.25 * np.roll(W2, 1, 0) + 0.5 * W2 + 0.25 * np.roll(W2, -1, 0)
        N2 = nrm(0.25 * np.roll(N2, 1, 0) + 0.5 * N2 + 0.25 * np.roll(N2, -1, 0))
    T = nrm(np.roll(W2, -3, 0) - np.roll(W2, 3, 0))                # over a few points: the corners stay calm
    inw = nrm(np.cross(N2, T))
    in2 = np.stack([-T[:, 1], T[:, 0]], 1)                       # inward in x, y for a counter-clockwise ring
    flip = (inw[:, :2] * in2).sum(1) < 0
    inw[flip] *= -1
    for _ in range(3):
        inw = nrm(0.25 * np.roll(inw, 1, 0) + 0.5 * inw + 0.25 * np.roll(inw, -1, 0))
    inw = nrm(inw - N2 * (inw * N2).sum(1, keepdims=True))
    return W2, N2, inw


def loft(rings, closed=True):
    """quads between consecutive rings of equal length"""
    n = len(rings[0]); V = np.vstack(rings); F = []
    for k in range(len(rings) - 1):
        for i in range(n if closed else n - 1):
            i2 = (i + 1) % n
            F.append((k * n + i, k * n + i2, (k + 1) * n + i2, (k + 1) * n + i))
    return V, F


def housing(W, N, inw, k, M):
    """the ledge and the pocket; k: module units per mm. Returns the objects and (V, F) of the pocket for ray casts"""
    obs = []
    lift = -N * 0.15 * k                                         # the plates' walls stop just above it
    F0 = W - inw * 0.7 * k + lift                                 # under the walls' feet
    F1 = W + lift
    F2 = W + inw * 1.0 * k + lift
    F3 = W + inw * 1.3 * k - N * 0.31 * k
    F4 = W + inw * 1.42 * k - N * 0.69 * k
    rings = [F0, F1, F2, F3, F4]
    S = F4
    B = back_points(S[:, :2])
    d = B - S[:, :2]
    out = (nrm(d) * nrm(S[:, :2] - C_BOX)).sum(1)
    a = np.clip(out * 2.0, 0, 1)                                  # 1: the wall opens out (under the plates)
    K = 22
    t0 = np.minimum(0.25, 2.5 / np.maximum(S[:, 2] - BACK_Z, 5.0))   # straight back 2.5 first: clear of the plates' walls
    for j in range(1, K + 1):
        t = j / K
        u = np.clip((t - t0) / 0.3, 0, 1); fast = u * u * (3 - 2 * u)
        e = a * fast + (1 - a) * t
        P = np.column_stack([S[:, :2] + d * e[:, None], S[:, 2] + (BACK_Z - S[:, 2]) * t])
        rings.append(P)
    V, F = loft(rings)
    # the back wall: a fan from the axis
    nB = len(S); base = len(V) - nB
    V = np.vstack([V, [[C_BOX[0], C_BOX[1], BACK_Z]]]); ci = len(V) - 1
    for i in range(nB):
        F.append((base + (i + 1) % nB, base + i, ci))
    ob = place('socket-housing', V, F, M['socket'], None, sharp=40.0)
    obs.append(ob)
    return obs, (V, F)


def cast_bvh(V, F):
    tris = []
    for f in F:
        if len(f) == 4: tris += [(f[0], f[1], f[2]), (f[0], f[2], f[3])]
        else: tris.append(tuple(f))
    return BVHTree.FromPolygons([tuple(map(float, v)) for v in V], tris)


def hit(tree, o, d):
    loc, nor, idx, dist = tree.ray_cast(Vector(o), Vector(d), 200.0)
    return None if loc is None else (np.array(loc), np.array(nor))


def board(tree, M, cx=4.0, cz=-9.0, w=15.0, dpt=11.0, k=1.15):
    """the interface board on the roof: four cast bosses, the board on them, its parts on the underside. Returns the
    objects and the connector points the flex and the loom plug into"""
    obs = []
    # the roof over the board's corners (rays straight up), and its plane
    cs = []
    for sx in (-1, 1):
        for sz in (-1, 1):
            h = hit(tree, (cx + sx * w / 2, 10.0, cz + sz * dpt / 2), (0, 1, 0)); cs.append(h[0])
    cs = np.array(cs); c0 = cs.mean(0)
    n = nrm(np.cross(cs[3] - cs[0], cs[1] - cs[2]))
    if n[1] > 0: n = -n                                            # n: down from the roof, into the room
    ex = nrm(np.array([1.0, 0, 0]) - n * n[0]); ez = np.cross(ex, n)
    if ez[2] > 0: ez = -ez; ex = -ex                               # keep a right-handed frame, ez toward the back
    # the roof's lowest point under the board's corners, along n
    roof = c0 + n * max(((p - c0) @ n) for p in cs)
    boss_h = 2.2 * k; pcb_t = 1.0 * k
    Fr = frame(roof, ex, ez, n)                                    # local z = n (down into the room)
    ins = 1.5 * k
    corners = [(sx * (w / 2 - ins), sz * (dpt / 2 - ins)) for sx in (-1, 1) for sz in (-1, 1)]
    for (x_, z_) in corners:
        # each boss starts 0.4 inside the roof (cast with it) and stands boss_h proud of the roof's lowest corner point
        obs.append(turn('socket-boss', [(0, -0.6), (1.05 * k, -0.6), (1.05 * k, boss_h - 0.15), (0.95 * k, boss_h),
                                        (0, boss_h)], M['socket'], Fr @ Matrix.Translation((x_, z_, 0)), 32))
    z0 = boss_h + 0.01
    Fb = Fr @ Matrix.Translation((0, 0, z0))
    obs.append(prism('board-pcb', P6.rrect(w / 2, dpt / 2, 0.5 * k), 0.0, pcb_t, M['pcb'], Fb, bevel=0.08))
    under = z0 + pcb_t                                             # the board's underside, in the roof frame
    Fu = Fr @ Matrix.Translation((0, 0, under))
    for (x_, z_) in corners:
        obs += P6.screw6('board-screw', tuple(Fu @ Vector((x_, z_, 0.0))), tuple(n), M, 1.5 * k, cross=True)
    # the parts on the underside (local z down)
    def box(nm, x_, z_, bw, bd, bh, m):
        obs.append(prism(nm, P6.rrect(bw / 2, bd / 2, min(bw, bd) * 0.12, cx=x_, cy=z_), 0.0, bh, m, Fu, bevel=0.05))
    box('board-chip', -0.5 * k, 0.3 * k, 3.6 * k, 3.6 * k, 0.8 * k, M['chip'])
    box('board-chip2', 3.6 * k, -2.0 * k, 2.2 * k, 1.6 * k, 0.7 * k, M['chip'])
    rng = np.random.default_rng(4)
    for i in range(7):
        box('board-part', (-4.6 + 1.25 * i) * k, (-3.3 + 0.2 * (i % 2)) * k, 0.9 * k, 0.5 * k, 0.45 * k, M['chip'])
    for i in range(4):
        box('board-part', (2.8 + 1.2 * i) * k, 2.4 * k, 0.5 * k, 0.9 * k, 0.45 * k, M['chip'])
    # the flex's connector at the board's back edge on the left, the loom's on its right edge
    fx, fz = (-3.2 * k, dpt / 2 - 1.6 * k)
    box('board-fpc', fx, fz, 5.6 * k, 2.0 * k, 1.2 * k, M['conn'])
    box('board-fpc-latch', fx, fz - 0.95 * k, 5.2 * k, 0.4 * k, 1.35 * k, M['conn2'])
    jx, jz = (w / 2 - 1.8 * k, -0.8 * k)
    box('board-jst', jx, jz, 3.2 * k, 4.0 * k, 2.4 * k, M['conn'])
    fpc_in = np.array(Fu @ Vector((fx, fz + 0.2 * k, 1.2 * k)))      # the flex goes in from below
    jst_out = np.array(Fu @ Vector((jx + 1.6 * k, jz, 1.3 * k)))      # the loom leaves sideways, to the right
    return obs, dict(fpc=fpc_in, jst=jst_out, n=n, ex=ex, ez=ez, roof=roof)


def grommet(tree, M, x, y, k, r_in):
    """a rubber grommet on the back wall at (x, y), the hole's dark inside it: returns the objects and the point where a
    cable going in ends (just in front of the dark)"""
    p = np.array([x, y, BACK_Z])
    Fg = frame(p, np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0]))
    obs = [turn('socket-grommet', [(r_in, 0.02), (r_in + 0.95 * k, 0.02), (r_in + 0.95 * k, 0.25 * k),
                                   (r_in + 0.75 * k, 0.45 * k), (r_in + 0.2 * k, 0.45 * k), (r_in, 0.25 * k)], M['rubber'],
                Fg, 48, closed=True),
           turn('socket-grommet-hole', [(0, 0.012), (r_in + 0.01, 0.012)], M['void'], Fg, 32)]
    return obs, p + np.array([0, 0, 0.03])


def clip(M, p, along, n, k, r):
    """a P-clip holding a cable of radius r against a surface (p on the surface, n out of it into the room), the strap
    round the cable and flat on the surface on both sides, the tab on one side screwed down"""
    obs = []
    along = nrm(along - n * (along @ n)); s = nrm(np.cross(n, along))
    th = 0.24 * k; R = r + th / 2 + 0.08
    C = p + n * (r + 0.3)                                       # the cable's centre
    pts = [p + s * (R + 2.2 * k) + n * th / 2, p + s * (R + 0.4 * k) + n * th / 2]
    for a in np.linspace(0, 180, 15):
        pts.append(C + s * R * math.cos(math.radians(a)) + n * R * math.sin(math.radians(a)))
    pts += [p - s * (R + 0.4 * k) + n * th / 2]
    pts = np.array(pts)
    # the strap's section: across = along (its width), up = the curve's own normal (its thickness)
    t = np.gradient(pts, axis=0); t = nrm(t)
    up = nrm(np.cross(along[None, :], t))
    side = np.repeat(along[None, :], len(pts), 0)
    V, F = P5.sweep(pts, side, up, [(-0.8 * k, -th / 2), (0.8 * k, -th / 2), (0.8 * k, th / 2), (-0.8 * k, th / 2)])
    obs.append(place('socket-clip', V, F, M['clipm'], None, sharp=60.0))
    obs += P6.screw6('socket-clip-screw', tuple(p + s * (R + 1.4 * k) + n * th), tuple(n), M, 1.0 * k, cross=False)
    return obs


def spline(P, n=10):
    """a Catmull-Rom curve through the points P, n samples per span"""
    P = np.asarray(P, float); P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2])
    return np.array(out)


def cables(M, brd, k, roof_tree, lid_top):
    """the flex, the loom and the motors' wires, laid in the module frame for the pose pan 0, tilt 0"""
    obs = []
    YC = P6.YC
    # the flex: out of the electronics housing's back, back toward the wall, curled up behind the housing, forward over
    # its lid and up into the board's connector (the loose loop lets the head pan and tilt)
    c = brd['fpc']; n = brd['n']
    c_in = c - n * 0.5 * k                                       # pushed home in the connector
    y_run = lid_top + 1.2
    rb = max(0.8, min(1.8, (c[1] - y_run) * 0.8))
    P = [[-2.0, YC + 6.5, -20.06], [-2.0, YC + 6.5, -22.5], [-2.0, YC + 8.5, -25.6], [-2.0, 14.5, -25.9],
         [-2.0, 18.4, -25.2], [-1.6, y_run, -22.0], [c[0] - 0.3, y_run, c[2] - rb - 2.0], [c[0], y_run, c[2] - rb],
         [c[0], y_run + rb * 0.7, c[2] - rb * 0.3], [c[0], c[1] - 0.6 * k, c[2]], c_in]
    path = spline(P, 10)
    obs.append(ribbon('flex', path, 4.0, 0.14, M['ffc'], (0, 1.0, 0)))
    # the loom: out of the board's right-hand connector, up to a clip on the roof, back down to the grommet
    g_obs, g1 = grommet(roof_tree, M, 22.0, 17.0, k, 0.9 * k)
    obs += g_obs
    j = brd['jst']; ex = brd['ex']
    rl = 0.75 * k
    roof_c, roof_n = hit(roof_tree, (17.0, 10.0, -15.0), (0, 1, 0))
    nd = roof_n if roof_n[1] < 0 else -roof_n                     # out of the roof, down into the room
    qc = roof_c + nd * (rl + 0.3)
    al = np.array([g1[0] - j[0], 0.0, g1[2] - j[2]]); al = nrm(al - nd * (al @ nd))      # along the roof, toward the grommet
    P = [j - ex * 0.8 * k, j + ex * 1.2, qc - al * 2.6, qc - al * 1.2, qc, qc + al * 1.2, qc + al * 2.6,
         g1 + np.array([0, 0.8, 4.5]), g1 + np.array([0, 0, 1.6]), g1 + np.array([0, 0, 0.6]), g1]
    path = spline(P, 10)
    obs.append(tube('loom', path, rl, M['loom'], up0=(0, 1, 0), n=14))
    obs += clip(M, roof_c, al, nd, k, rl)
    # the tilt gearmotor's pair, from the drum's cap round behind the drum to their grommet
    g_obs, g2 = grommet(roof_tree, M, 28.0, 9.5, k, 0.6 * k)
    obs += g_obs
    x0 = P6.DRUM_X[1] + 0.9 - 0.3                               # into the cap's face
    P = [[x0, 1.6, 0.0], [x0 + 1.4, 1.6, -0.3], [29.4, 3.0, -5.5], [29.0, 6.4, -13.5], [28.2, 9.0, -21.5],
         [28.0, 9.5, -25.5], list(g2)]
    path = spline(P, 10)
    for i, m in enumerate((M['cable'], M['cable2'])):
        off = np.array([0, 0.24 * (2 * i - 1), 0])
        obs.append(tube('tilt-wire', path + off, 0.22, m, up0=(0, 1, 0), n=8))
    # the pan gearmotor's pair, down from its tabs to the floor and back along it to a grommet low in the back wall
    g_obs, g3 = grommet(roof_tree, M, P6.PINION[0], FLOOR_Y + 2.2, k, 0.6 * k)
    obs += g_obs
    for i, m in enumerate((M['cable'], M['cable2'])):
        sx = 1.3 * (2 * i - 1); ex_ = 0.24 * (2 * i - 1)
        x_ = P6.PINION[0]
        P = [[x_ + sx, -29.8, P6.PINION[1]], [x_ + sx, -31.0, -0.3], [x_ + sx * 0.6, -32.4, -2.8],
             [x_ + ex_ * 1.5, -32.4, -12.0], [x_ + ex_, -31.6, -22.0], [x_ + ex_, FLOOR_Y + 2.2, -25.5],
             list(g3 + np.array([ex_, 0, 0]))]
        obs.append(tube('pan-wire', spline(P, 10), 0.22, m, up0=(0, 0, 1), n=8))
    return obs


def materials(M, principled, textured=None):
    M['socket'] = principled('socket', 0.035, 0.25, 0.62, spec=0.3)          # cast, dark: behind the camera, darker than it
    if textured is not None: M['socket'] = textured(M['socket'], scale=7.0, bump=0.03, rough_var=0.06, grime=0.2)
    M['pcb'] = principled('pcb', 0.04, 0.0, 0.42, spec=0.5)
    M['chip'] = principled('chip', 0.022, 0.0, 0.32, spec=0.5)
    M['conn'] = principled('conn', 0.06, 0.0, 0.55, spec=0.4)
    M['conn2'] = principled('conn2', 0.035, 0.0, 0.5, spec=0.4)
    M['rubber'] = principled('rubber', 0.03, 0.0, 0.75, spec=0.3)
    M['loom'] = principled('loom', 0.03, 0.0, 0.62, spec=0.35)
    M['clipm'] = principled('clipm', 0.18, 0.9, 0.45, spec=0.5)
    return M


# ── the clash test ──
SAMPLES = []                    # (a, b, a's crossing triangles' centres, b's), for a closer look
def world_tris(ob, dg):
    ev = ob.evaluated_get(dg); me = ev.to_mesh()
    me.calc_loop_triangles()
    mw = np.array(ob.matrix_world)
    V = np.array([v.co[:] for v in me.vertices]); V = V @ mw[:3, :3].T + mw[:3, 3]
    T = [tuple(t.vertices) for t in me.loop_triangles]
    ev.to_mesh_clear()
    return V, T


def clash_test(groups, dg, pairs, margin=0.02):
    """groups: {group name: [objects]}; pairs: [(group a, group b)] to test (a == b: between different objects of that
    group). Returns [(a object, b object, intersecting triangle pairs)]"""
    cache = {}

    def tree(ob):
        if ob.name not in cache:
            V, T = world_tris(ob, dg)
            if not len(T): cache[ob.name] = None
            else: cache[ob.name] = (BVHTree.FromPolygons([tuple(v) for v in V], T), V.min(0) - margin, V.max(0) + margin,
                                    V, np.array(T))
        return cache[ob.name]

    out = []
    for ga, gb in pairs:
        A, B_ = groups.get(ga, []), groups.get(gb, [])
        for i, a in enumerate(A):
            ta = tree(a)
            if ta is None: continue
            for j, b in enumerate(B_):
                if ga == gb and j <= i: continue
                if a is b: continue
                tb = tree(b)
                if tb is None: continue
                if np.any(ta[2] < tb[1]) or np.any(tb[2] < ta[1]): continue
                ov = ta[0].overlap(tb[0])
                if ov:
                    ia = np.array([i_ for i_, _ in ov]); loc = ta[3][ta[4][ia]].mean(1).mean(0)
                    ib = np.array([j_ for _, j_ in ov])
                    SAMPLES.append((a.name, b.name, ta[3][ta[4][ia]].mean(1), tb[3][tb[4][ib]].mean(1), ta[3][ta[4][ia]], tb[3][tb[4][ib]]))
                    out.append((a.name, b.name, len(ov), loc))
    return out
