"""Cybergrunge, Home: the eyeball on the bench. One rendered picture, built as a real scene in a headless Blender.

  "C:/Program Files/Blender Foundation/Blender 4.2/blender.exe" -b --factory-startup -P tools/grunge/eyeball.py -- <out folder> [samples] [size %] [mode]

writes <out folder>/eyeball.png (greyscale, 2400 x 1800 at 100 %), eyeball-mask.png (the eye and its cables, white on
black: for the fade and for an alpha), eyeball-spots.json (where its parts are in the picture, for the crops) and
cables.npz (the cables' rest, kept so a second run does not work it out again; EYE_RESIM=1 works it out again).
mode: render (default), check (builds everything, runs the intersection test, renders nothing), clay (one grey material).
tools/grunge/eyeball_print.py makes the framings, the crops and the one-ink halftone previews from eyeball.png.

  py -I tools/grunge/eyeball.py sim <out folder>     the cables alone, without Blender: cables.npz and two line drawings

Nothing is downloaded and nothing is drawn by hand: the scene is geometry, lamps and procedural materials, and the only
bitmap is the tag's marking, which this script makes from random cells (see tag_bitmap: it is not a code of any standard
and decodes to nothing). No words, no maker's name.

WHAT IS IN IT (one unit is the eye's radius; think 12 mm)

  the shell     a sphere of grey anodised plates on a dark inner frame. The plates are separate parts: the grooves between
                them are real (a gap down to the frame, a chamfer on each plate's edge), cut into the mesh, not painted.
                Four plates round the front, three round the back (their joints staggered, the belt between them with a
                step in it), a cap at the back that carries the cable collar, and one small access cover let into a
                front plate. Each plate is held by hex-socket dome screws in counterbores near its corners.
  the bezel     a dark turned ring let into the front of the sphere, held by six small screws. It carries the light
                ring, and its bore is the mouth of the well the lens is down (a chamfer round the mouth).
  the light     where an iris would be: one ring, a frosted light pipe in a channel of the bezel (LEDs under it: it is a
                little brighter over each). It is the brightest thing in the picture and lights what is next to it.
  the lens      sunk, not standing out: nothing of it passes the sphere's surface. A hood is screwed into the bezel's
                bore (four spanner notches in its rim): five steps going down and in, to a floor a quarter of a radius
                below the mouth. Out of the floor comes the front tube's bare turned lip, with a retaining ring (two
                spanner slots) holding the front element; close behind that a seven-bladed aperture, then a baffled
                bore, a second element in a clip, a third element and the sensor at the bottom. From the camera the
                well's near edge hides part of the lens: that, and the lit far wall, are what say it is sunk.
  the tag       laser-marked in a milled pocket on a front plate: a block of cells with corner brackets, a strip of bars
                and a short invented serial in a dot-matrix face.
  the collar    on the back cap, off the axis as an optic nerve is: a flange in a seat with six screws, a neck, a hexagonal
                gland nut, a rubber boot. The cables leave through the boot (a web inside it has a hole for each).
  the cables    seventeen, of three gauges, bound into a loom by two ties outside the boot. Their rest on the bench is
                worked out, not drawn: each is a chain of beads paid out of the collar while the eye rolls to where it
                lies, and left to fall, buckle and pile up (position-based dynamics: stretch, a least bend radius, the
                bench, the eye, the collar, and every bead against every other; a last pass on the contacts alone, so no
                cable is left inside another). Seven end in crimped ferrules, two in small round plugs, eight are cut.
  the bench     a dark painted bench top, a little glossy, so the eye has a shadow and a faint reflection.
  the lamps     a soft key from the upper left, a rim from the back right, a low strip on the left (the window in the
                lens's glass: it stands where the camera's line is mirrored in the lens's axis, or the well's rim would
                shade it), a snooted spot down the well (so its far wall and the lens can be seen), another on the
                cables where they hang, a low fill in front; the world is black.

THE CHECK (mode check): every part's mesh against every other part's near it, in world space (a BVH overlap test): the
shell, the bezel, the light pipe, each piece of the lens, each screw, the collar's pieces, the ties, every cable and
every end fitting. Parts that bear on one another are built a hair apart, so a touch shows too. It must print 0 clash.
"""
import sys, os, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
try:
    import bpy
except ImportError:
    bpy = None

# ── the pose (world: z up, the bench at z = 0, the camera on the -y side) ──
R = 1.0
C = np.array([0.0, 0.0, R + 0.0008])                       # the eye's centre: it lies on the bench


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def sph(az, el):
    """a direction: az degrees round from -y (towards the camera) to +x (frame right), el degrees up"""
    a, e = math.radians(az), math.radians(el)
    return np.array([math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e)])


CAM_EL = 15.0
VIEW = sph(0, CAM_EL)                                      # from the scene to the camera
AXIS = sph(-40.0, 22.0)                                    # the lens looks to frame left, towards the camera, and up: the loom's weight on the back has tipped it
NERVE = 30.0                                               # the collar is this far off the back pole (degrees)
_w = np.array([0.42, -0.42, 0.8])
_t = unit(_w - AXIS * (_w @ AXIS))                         # ... moved up and towards the camera
COLLAR = unit(-AXIS * math.cos(math.radians(NERVE)) + _t * math.sin(math.radians(NERVE)))
# the eye's own frame: z along the lens, x towards the collar's side
EYE_Z = AXIS; EYE_X = _t; EYE_Y = np.cross(EYE_Z, EYE_X)
EYE_M = np.stack([EYE_X, EYE_Y, EYE_Z], 1)                 # local to world (columns)

CAM_LOOK = np.array([1.05, 0.25, 0.72])
CAM_DIST = 13.7
CAM_POS = CAM_LOOK + VIEW * CAM_DIST
CAM_F, CAM_SENSOR = 85.0, 36.0
RES = (2400, 1800)

# ── the collar's measures (along COLLAR, from the eye's centre) ──
BOOT_LIP = 1.36                                            # where the cables leave the rubber boot
BOOT_IN = 0.235                                            # the boot's bore
# The cables leave as one bound loom: straight for LOOM_S, then bent over (a radius of LOOM_R, through LOOM_A) by its own
# weight, with a tie near each end of that. Past the second tie each cable goes its own way.
LOOM_S, LOOM_R, LOOM_A = 0.15, 0.55, math.radians(50)
TIES = (0.19, LOOM_S + LOOM_R * LOOM_A - 0.16)             # along the loom's middle, from the lip


def loom_frame():
    cz = COLLAR
    cx = unit(np.cross(cz, [0, 0, 1.0])); cy = np.cross(cz, cx)         # cy: downwards, square to the collar
    return cx, cy, cz


def loom(sc, off2):
    """a cable's point in the loom: sc along the cable from the boot's lip, off2 its place in the packing (n, 2).
    Returns the point (from the lip), the angle the loom has turned through there, and whether it is still bound"""
    cx, cy, cz = loom_frame()
    rad = LOOM_R - off2[:, 1]                               # a cable on the inside of the bend turns tighter
    be = np.clip((sc - LOOM_S) / rad, 0, LOOM_A)
    s_str = np.minimum(sc, LOOM_S)
    g = cz[None] * s_str[:, None] + LOOM_R * (cz[None] * np.sin(be)[:, None] + cy[None] * (1 - np.cos(be))[:, None])
    nrm = -cz[None] * np.sin(be)[:, None] + cy[None] * np.cos(be)[:, None]
    p = g + off2[:, 0, None] * cx[None] + off2[:, 1, None] * nrm
    return p, be, sc <= LOOM_S + rad * LOOM_A

# ── the cables: radius, length out of the boot, what the end is ──
CABLES = [
    (0.058, 5.6, 'plug'), (0.058, 4.3, 'cut'), (0.058, 6.6, 'plug'),
    (0.042, 3.4, 'ferrule'), (0.042, 5.2, 'cut'), (0.042, 4.4, 'ferrule'), (0.042, 6.2, 'cut'), (0.042, 2.9, 'cut'),
    (0.042, 5.8, 'ferrule'),
    (0.030, 2.6, 'ferrule'), (0.030, 3.8, 'cut'), (0.030, 4.9, 'ferrule'), (0.030, 3.1, 'cut'), (0.030, 5.5, 'cut'),
    (0.030, 4.2, 'ferrule'), (0.030, 6.0, 'cut'), (0.030, 3.5, 'ferrule'),
]
SPACING = 0.8                                              # a bead every 0.8 of the cable's radius
RC = 1.09                                                  # a bead's collision radius: beads this far apart keep the
#                                                            tubes drawn through them from touching (1.09^2 - 0.4^2 > 1)
END_R = {'plug': 1.75, 'ferrule': 1.12, 'cut': 1.0}        # the end fitting's radius, in cable radii
END_L = {'plug': 0.30, 'ferrule': 0.18, 'cut': 0.0}        # and its length


def pack_circles(radii, rb, seed=4):
    """the cables' places in the boot: circles pushed apart until none overlaps, kept inside the bore"""
    rng = np.random.default_rng(seed)
    n = len(radii)
    p = rng.normal(size=(n, 2)) * rb * 0.35
    for _ in range(6000):
        d = p[:, None, :] - p[None, :, :]
        dist = np.hypot(d[..., 0], d[..., 1]) + np.eye(n)
        ov = np.clip(radii[:, None] + radii[None, :] - dist, 0, None)
        np.fill_diagonal(ov, 0)
        p += ((d / dist[..., None]) * ov[..., None] * 0.5).sum(1) * 0.6
        p *= 0.9995                                        # drawn gently together
        rr = np.hypot(p[:, 0], p[:, 1]); lim = rb - radii
        out = rr > lim
        p[out] *= (lim[out] / rr[out])[:, None]
    for _ in range(3000):                                  # and a last settling with nothing drawing them together
        d = p[:, None, :] - p[None, :, :]
        dist = np.hypot(d[..., 0], d[..., 1]) + np.eye(n)
        ov = np.clip(radii[:, None] + radii[None, :] + 1e-5 - dist, 0, None)
        np.fill_diagonal(ov, 0)
        p += ((d / dist[..., None]) * ov[..., None] * 0.5).sum(1) * 0.6
        rr = np.hypot(p[:, 0], p[:, 1]); lim = rb - radii
        out = rr > lim
        p[out] *= (lim[out] / rr[out])[:, None]
    d = p[:, None, :] - p[None, :, :]
    dist = np.hypot(d[..., 0], d[..., 1]) + np.eye(n) * 9
    worst = float((radii[:, None] + radii[None, :] - dist).max())
    return p, worst


def simulate(log=print, seed=11):
    """the cables at rest: for each, its centre line from the cut end back into the boot (world coordinates)"""
    rng = np.random.default_rng(seed)
    cx, cy, cz = loom_frame()
    E0 = C + cz * BOOT_LIP
    rad = np.array([c[0] for c in CABLES])
    off2, worst = pack_circles(rad * RC + 0.002, BOOT_IN, seed)
    log('packing: worst overlap %.4f (must be <= 0)' % worst)
    # the beads
    cab, idx, r, rc, dl, s0, endk = [], [], [], [], [], [], []
    FEED = 2.6 * rng.uniform(0.88, 1.12, len(CABLES))        # each is paid out at its own rate
    INSIDE = 0.16                                          # the root ends this far inside the boot
    for k, (rk, Lk, kind) in enumerate(CABLES):
        d = rk * SPACING
        n = int(math.ceil((Lk + INSIDE) / d)) + 1
        nend = int(math.ceil(END_L[kind] / d)) + (1 if kind != 'cut' else 0)
        for j in range(n):
            cab.append(k); idx.append(j); r.append(rk); dl.append(d)
            rc.append(rk * (END_R[kind] if j < nend else 1.0) * RC)
            endk.append(1 if j < nend + 1 else 0)
    cab = np.array(cab); idx = np.array(idx); r = np.array(r); rc = np.array(rc); dl = np.array(dl); endk = np.array(endk)
    N = len(cab)
    Lk = np.array([c[1] for c in CABLES])
    # The eye has just rolled in from frame right and its cables were paid out behind it as it came: every cable
    # finishes at the same moment, the eye slows to a stop as they do, so the first of each lies out along its path
    # and the last of each heaps up behind it
    T_FEED = float((Lk / FEED).max())
    delay = T_FEED - Lk / FEED
    CAME = np.array([2.5, 0.5, 0.0])                        # where it came from, from where it lies
    BOW = np.array([-0.16, 1.0, 0.0]) * 0.75                # its path bowed, not straight
    spray = rng.normal(0, 0.45, (len(CABLES), 2))           # each cable leaves a little to one side

    def drift(t):
        u = (1 - min(max(t / T_FEED, 0.0), 1.0)) ** 1.5
        return CAME * u - BOW * math.sin(math.pi * u)
    log('%d cables, %d beads' % (len(CABLES), N))

    # constraints, as index lists (each in batches that share no bead, so a batch is solved at once)
    same = cab[:-1] == cab[1:]
    A1 = np.nonzero(same)[0]
    st = [(A1[idx[A1] % 2 == p], A1[idx[A1] % 2 == p] + 1) for p in (0, 1)]
    A2 = np.nonzero(cab[:-2] == cab[2:])[0]
    b2 = [(A2[idx[A2] % 4 // 2 == p], A2[idx[A2] % 4 // 2 == p] + 2) for p in (0, 1)]
    KB = 8                                                 # the least bend radius is held over this many beads
    A8 = np.nonzero(cab[:-KB] == cab[KB:])[0]
    b8 = [(A8[idx[A8] % (2 * KB) // KB == p], A8[idx[A8] % (2 * KB) // KB == p] + KB) for p in (0, 1)]
    RHO = 9.0                                              # least bend radius, in cable radii
    arc = KB * SPACING
    chord8 = 2 * RHO * math.sin(arc / (2 * RHO))            # in cable radii

    P = np.zeros((N, 3)); V = np.zeros((N, 3))
    G = np.array([0, 0, -22.0])
    SUB = 6; DT = 1 / 60 / SUB
    T_END = T_FEED + 3.0
    steps = int(T_END / DT)
    pairs = (np.zeros(0, int), np.zeros(0, int))
    NECK_A, NECK_B, NECK_R = C + cz * 0.9, C + cz * (BOOT_LIP - 0.02), 0.41
    # an end fitting is rigid: its beads (and the one behind it) are kept in a straight row
    first = np.concatenate([[0], np.cumsum(np.bincount(cab))[:-1]])
    rods = []
    for k, (rk, _, kind) in enumerate(CABLES):
        if kind != 'cut':
            ne = int(math.ceil(END_L[kind] / (rk * SPACING))) + 1
            rods.append((int(first[k]), ne, rk * SPACING))

    def project(a, b, rest, k=1.0, mode=0, w=None):
        d = P[b] - P[a]
        L = np.sqrt((d * d).sum(1)) + 1e-12
        err = L - rest
        if mode == 1: err = np.minimum(err, 0)             # only when closer than rest (a least distance)
        ws = w[a] + w[b]
        ok = ws > 0
        cor = (d / L[:, None]) * (k * err / np.where(ok, ws, 1))[:, None] * ok[:, None]
        P[a] += cor * w[a][:, None]; P[b] -= cor * w[b][:, None]

    def straighten(kin):
        for i0, ne, d in rods:
            if kin[i0:i0 + ne + 1].any(): continue          # still in the loom
            q = P[i0:i0 + ne + 1]
            ax = q[-1] - q[0]; ax /= np.linalg.norm(ax) + 1e-12
            P[i0:i0 + ne + 1] = q.mean(0)[None] + ax[None] * ((np.arange(ne + 1) - ne / 2) * d)[:, None]

    def neighbours(live, w, skin):
        """who is near whom (kept a few steps, with a margin)"""
        li = np.nonzero(live)[0]
        Q = P[li].astype(np.float32)
        ia, ib = [], []
        for c0 in range(0, len(li), 512):
            d2 = ((Q[c0:c0 + 512, None, :] - Q[None, :, :]) ** 2).sum(2)
            need = (rc[li][c0:c0 + 512, None] + rc[li][None, :] + skin) ** 2
            a_, b_ = np.nonzero(d2 < need)
            a_ = a_ + c0
            keep = a_ < b_
            ia.append(li[a_[keep]]); ib.append(li[b_[keep]])
        ia = np.concatenate(ia); ib = np.concatenate(ib)
        far = (cab[ia] != cab[ib]) | (np.abs(idx[ia] - idx[ib]) * dl[ia] > 2.6 * (rc[ia] + rc[ib]))
        both = (w[ia] + w[ib]) > 0
        return ia[far & both], ib[far & both]

    def apart(pairs, w, k):
        """push every pair of beads that overlap apart; returns the deepest overlap found"""
        a, b = pairs
        if not len(a): return 0.0
        d = P[b] - P[a]; L = np.sqrt((d * d).sum(1)) + 1e-12
        pen = np.clip(rc[a] + rc[b] - L, 0, None)
        cor = (d / L[:, None]) * (pen / (w[a] + w[b]))[:, None] * k
        for ax in range(3):
            P[:, ax] -= np.bincount(a, cor[:, ax] * w[a], N)
            P[:, ax] += np.bincount(b, cor[:, ax] * w[b], N)
        return float(pen.max())

    def solids(kin, Cn, D):
        """the bench, the eye, the collar's neck and nut (a capsule): returns who is on the bench"""
        low = (P[:, 2] < rc) & ~kin
        P[low, 2] = rc[low]
        d = P - Cn; L = np.sqrt((d * d).sum(1)); hit = (L < R + rc + 0.004) & ~kin
        P[hit] = Cn + d[hit] / L[hit][:, None] * (R + rc[hit] + 0.004)[:, None]
        ab = NECK_B - NECK_A
        tt = np.clip(((P - NECK_A - D) @ ab) / (ab @ ab), 0, 1)
        d = P - (NECK_A + D + tt[:, None] * ab); L = np.sqrt((d * d).sum(1)) + 1e-12
        hit = (L < NECK_R + rc) & ~kin
        P[hit] += d[hit] / L[hit][:, None] * (NECK_R + rc[hit] - L[hit])[:, None]
        return low

    for step in range(steps):
        t = step * DT
        tip = np.clip(FEED * (t - delay), 0, Lk)            # how much of each cable is out
        s = tip[cab] - idx * dl
        D = drift(t); Cn = C + D
        Pk, be, kin = loom(s, off2[cab])
        Pk += (E0 + D)[None]
        tan = cz[None] * np.cos(be)[:, None] + cy[None] * np.sin(be)[:, None]
        w = (~kin).astype(float)
        live = s > -0.06                                   # beads still inside the eye take no part
        P[kin] = Pk[kin]; V[kin] = 0
        fresh = (~kin) & loom(s - FEED[cab] * DT, off2[cab])[2] & (tip[cab] < Lk[cab])
        V[fresh] = (tan[fresh] * FEED[cab][fresh][:, None] + (drift(t) - drift(t - DT)) / DT +
                    spray[cab[fresh], 0, None] * cx[None] + spray[cab[fresh], 1, None] * cy[None])
        P0 = P.copy()
        damp = 1.2 if t < T_FEED else 4.0
        V[~kin] = (V[~kin] + G * DT) * math.exp(-damp * DT)
        sp = np.sqrt((V * V).sum(1)); lim = 0.35 * r / DT
        fast = sp > lim
        V[fast] *= (lim[fast] / sp[fast])[:, None]
        P[~kin] += V[~kin] * DT
        if step % 4 == 0: pairs = neighbours(live, w, 0.05)
        ground = np.zeros(N, bool)
        for it in range(5):
            for a, b in st: project(a, b, dl[a], 1.0, 0, w)
            for a, b in b2: project(a, b, 2 * dl[a], 0.5, 1, w)
            for a, b in b8: project(a, b, chord8 * r[a], 1.0, 1, w)
            straighten(kin)
            ground |= solids(kin, Cn, D)
            apart(pairs, w, 0.55)
        dyn = ~kin
        dP = P - P0
        g_ = ground & dyn                                  # friction on the bench
        dP[g_, :2] *= 0.55 if t < T_FEED else 0.3
        P[g_, :2] = P0[g_, :2] + dP[g_, :2]
        V[dyn] = dP[dyn] / DT
        if step % 400 == 0:
            log('  t %.2f / %.2f  out %.0f%%  speed %.3f' % (t, T_END, 100 * tip.sum() / Lk.sum(),
                                                             float(np.sqrt((V * V).sum(1)).max())))
    # at rest. A last pass with no weight on anything, on the contacts alone, until no bead is left inside another:
    # the beads' collision spheres are a little larger than the cables, so cables drawn through beads that clear
    # one another cannot touch
    w = (~kin).astype(float); live = s > -0.06
    worst = 1.0
    for it in range(4000):
        if it % 25 == 0: pairs = neighbours(live, w, 0.03)
        for a, b in st: project(a, b, dl[a], 1.0, 0, w)
        for a, b in b8: project(a, b, chord8 * r[a], 1.0, 1, w)
        straighten(kin)
        solids(kin, C, np.zeros(3))
        worst = apart(pairs, w, 0.5)
        if worst < 2e-5 and it % 25 == 24: break
    for a, b in st: project(a, b, dl[a], 1.0, 0, w)
    straighten(kin)
    pairs = neighbours(live, w, 0.03)
    worst = apart(pairs, w, 0.0)
    out = {}
    for k in range(len(CABLES)):
        m = (cab == k) & (s > -0.14)
        out['c%02d' % k] = P[m]
    out['offsets'] = off2
    stretch = max(float(np.abs(np.sqrt(((P[b] - P[a]) ** 2).sum(1)) - dl[a]).max() / dl[a].min()) for a, b in st)
    log('at rest after %d passes: fastest bead %.4f a second; deepest overlap between collision spheres %.5f (the spheres '
        'stand %.4f proud of the thinnest cable); lowest bead %.4f above the bench; worst stretch %.3f of a spacing'
        % (it + 1, float(np.sqrt((V * V).sum(1)).max()), worst, (RC - 1.0) * 0.030, float((P[:, 2] - r)[s > 0].min()), stretch))
    return out


def project_cam(p):
    """world points to pixels (x right, y down) and depth, through the camera"""
    f = -VIEW
    rt = unit(np.cross(f, [0, 0, 1.0])); up = np.cross(rt, f)
    d = np.asarray(p) - CAM_POS
    z = d @ f
    k = CAM_F / CAM_SENSOR * RES[0]
    return np.stack([RES[0] / 2 + k * (d @ rt) / z, RES[1] / 2 - k * (d @ up) / z], -1), z


if bpy is None:
    if len(sys.argv) > 2 and sys.argv[1] == 'sim':
        from PIL import Image, ImageDraw
        OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
        cb = simulate()
        np.savez_compressed(os.path.join(OUT, 'cables.npz'), **cb)
        S = 0.5
        im = Image.new('L', (int(RES[0] * S), int(RES[1] * S)), 20); d = ImageDraw.Draw(im)
        th = np.linspace(0, 2 * np.pi, 90)
        f = -VIEW; rt = unit(np.cross(f, [0, 0, 1.0])); up = np.cross(rt, f)
        ring = C[None] + np.cos(th)[:, None] * rt[None] + np.sin(th)[:, None] * up[None]
        d.polygon([tuple(q * S) for q in project_cam(ring)[0]], fill=70)
        order = sorted(range(len(CABLES)), key=lambda k: -project_cam(cb['c%02d' % k])[1].mean())
        for k in order:
            px, z = project_cam(cb['c%02d' % k])
            wpx = max(1, int(round(2 * CABLES[k][0] * CAM_F / CAM_SENSOR * RES[0] / z.mean() * S)))
            d.line([tuple(q * S) for q in px], fill=90 + (k * 37) % 150, width=wpx, joint='curve')
        im.save(os.path.join(OUT, 'sim-camera.png'))
        im = Image.new('L', (1000, 800), 20); d = ImageDraw.Draw(im)
        tp = lambda q: (200 + q[0] * 120, 560 - q[1] * 120)
        d.ellipse((*tp((-1, 1)), *tp((1, -1))), fill=70)
        for k in range(len(CABLES)):
            wpx = max(1, int(round(2 * CABLES[k][0] * 120)))
            d.line([tp(q) for q in cb['c%02d' % k]], fill=90 + (k * 37) % 150, width=wpx, joint='curve')
        im.save(os.path.join(OUT, 'sim-top.png'))
        print('written to', OUT)
    else:
        print(__doc__)
    sys.exit(0)


# ════════════════════════════════════════════ from here on, in Blender ════════════════════════════════════════════
import bmesh
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
if not argv:
    print(__doc__); sys.exit(1)
OUT = os.path.abspath(argv[0]); os.makedirs(OUT, exist_ok=True)
SAMPLES = int(argv[1]) if len(argv) > 1 else 320
PCT = int(argv[2]) if len(argv) > 2 else 100
MODE = argv[3] if len(argv) > 3 else 'render'
rad = math.radians

for _o in list(bpy.data.objects): bpy.data.objects.remove(_o, do_unlink=True)
sc = bpy.context.scene
PARTS = []                                                 # every solid part, for the clash test: (object, group)


def M4(cols, origin):
    m = Matrix.Identity(4)
    for c_ in range(3):
        for r_ in range(3): m[r_][c_] = float(cols[c_][r_])
    for r_ in range(3): m[r_][3] = float(origin[r_])
    return m


EYE_W = M4((EYE_X, EYE_Y, EYE_Z), C)                       # the eye's frame: z along the lens
LX, LY, LZ = loom_frame()
COL_W = M4((LX, LY, LZ), C)                                # the collar's frame: z out along the collar
I4 = Matrix.Identity(4)


def P(th, rho):
    """a profile point from its angle off the axis and its distance from the eye's centre: (r, z)"""
    return (rho * math.sin(th), rho * math.cos(th))


# ───────────────────────────── materials ─────────────────────────────
def new_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    return m, m.node_tree, m.node_tree.nodes['Principled BSDF']


def nd(nt, kind, ins=None, **props):
    n = nt.nodes.new(kind)
    for k, v in props.items(): setattr(n, k, v)
    for k, v in (ins or {}).items():
        if isinstance(v, bpy.types.NodeSocket): nt.links.new(v, n.inputs[k])
        else: n.inputs[k].default_value = v
    return n


def mth(nt, op, a, b=None, c=None, clamp=False):
    ins = {0: a}
    if b is not None: ins[1] = b
    if c is not None: ins[2] = c
    return nd(nt, 'ShaderNodeMath', ins, operation=op, use_clamp=clamp).outputs[0]


def grain(nt, b, scale=320.0, strength=0.07, dist=0.002, after=None):
    """the fine tooth of a blasted or anodised face: a small bump from noise fixed to the part"""
    tc = nd(nt, 'ShaderNodeTexCoord')
    nz = nd(nt, 'ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': scale, 'Detail': 2.0})
    ins = {'Height': nz.outputs['Fac'], 'Strength': strength, 'Distance': dist}
    if after is not None: ins['Normal'] = after
    bp = nd(nt, 'ShaderNodeBump', ins)
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return tc


def plain(name, grey, metal=0.0, rough=0.5, tooth=None, **ins):
    m, nt, b = new_mat(name)
    b.inputs['Base Color'].default_value = (grey, grey, grey, 1)
    b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    for k, v in ins.items(): b.inputs[k.replace('_', ' ')].default_value = v
    if tooth: grain(nt, b, *tooth)
    return m


def turned(name, grey, rough, pitch=260.0, strength=0.12, axis='Z'):
    """a lathe-turned face: fine rings round the part's axis (a bump), over a little tooth"""
    m, nt, b = new_mat(name)
    b.inputs['Base Color'].default_value = (grey, grey, grey, 1)
    b.inputs['Metallic'].default_value = 1.0; b.inputs['Roughness'].default_value = rough
    tc = nd(nt, 'ShaderNodeTexCoord')
    wv = nd(nt, 'ShaderNodeTexWave', {'Vector': tc.outputs['Object'], 'Scale': pitch, 'Distortion': 0.0},
            wave_type='RINGS', rings_direction=axis, wave_profile='SIN')
    b1 = nd(nt, 'ShaderNodeBump', {'Height': wv.outputs['Fac'], 'Strength': strength, 'Distance': 0.0015})
    nz = nd(nt, 'ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': 500.0, 'Detail': 2.0})
    b2 = nd(nt, 'ShaderNodeBump', {'Height': nz.outputs['Fac'], 'Strength': 0.04, 'Distance': 0.001,
                                   'Normal': b1.outputs['Normal']})
    nt.links.new(b2.outputs['Normal'], b.inputs['Normal'])
    return m


def tag_bitmap(seed=19):
    """The tag's marking, made here: a block of square cells inside corner brackets, a strip of bars, a short serial in
    a dot-matrix face. The cells and the bars are random: no finder pattern, no clock track, no start or stop bars, no
    check digits, so it is not a code of any standard and a reader finds nothing in it. Red: marked; green: unused."""
    W_, H_ = 1536, 736
    a = np.zeros((H_, W_), np.float32)
    rng = np.random.default_rng(seed)
    # the block: 7 x 7 cells
    n, cell = 7, 76
    x0, y0 = 96, (H_ - n * cell) // 2
    cells = rng.random((n, n)) < 0.5
    cells[0, 0] = cells[n - 1, n - 1] = True; cells[0, n - 1] = False; cells[3, 3] = True
    for i in range(n):
        for j in range(n):
            if cells[i, j]: a[y0 + i * cell:y0 + (i + 1) * cell - 6, x0 + j * cell:x0 + (j + 1) * cell - 6] = 1
    bx0, by0, bx1, by1 = x0 - 40, y0 - 40, x0 + n * cell + 34, y0 + n * cell + 34
    for (cx_, cy_, sx, sy) in ((bx0, by0, 1, 1), (bx1, by0, -1, 1), (bx0, by1, 1, -1), (bx1, by1, -1, -1)):   # brackets
        xs = slice(min(cx_, cx_ + sx * 110), max(cx_, cx_ + sx * 110)); ys = slice(min(cy_, cy_ + sy * 14), max(cy_, cy_ + sy * 14))
        a[ys, xs] = 1
        xs = slice(min(cx_, cx_ + sx * 14), max(cx_, cx_ + sx * 14)); ys = slice(min(cy_, cy_ + sy * 110), max(cy_, cy_ + sy * 110))
        a[ys, xs] = 1
    # the bars
    x = 760; top, bot = y0 - 26, y0 + 300
    while x < W_ - 150:
        w_ = int(rng.choice([18, 18, 36, 54]))
        a[top:bot, x:x + w_] = 1
        x += w_ + int(rng.choice([18, 18, 36]))
    a[bot + 22:bot + 34, 760:W_ - 110] = 1                                           # a rule under them
    # the serial
    F = {'0': '01110 10001 10011 10101 11001 10001 01110', '1': '00100 01100 00100 00100 00100 00100 01110',
         '2': '01110 10001 00001 00010 00100 01000 11111', '4': '00010 00110 01010 10010 11111 00010 00010',
         '7': '11111 00001 00010 00100 01000 01000 01000', '9': '01110 10001 10001 01111 00001 00010 01100',
         '-': '00000 00000 00000 11111 00000 00000 00000', 'Q': '01110 10001 10001 10001 10101 10010 01101',
         'X': '10001 10001 01010 00100 01010 10001 10001', 'R': '11110 10001 10001 11110 10100 10010 10001'}
    yy, xx = np.mgrid[0:H_, 0:W_]

    def write(text, x, y, pitch):
        for ch in text:
            if ch != ' ':
                for r_, row in enumerate(F[ch].split()):
                    for c_, bit in enumerate(row):
                        if bit == '1':
                            cx_, cy_ = x + c_ * pitch + pitch / 2, y + r_ * pitch + pitch / 2
                            sl = (slice(int(cy_ - pitch), int(cy_ + pitch)), slice(int(cx_ - pitch), int(cx_ + pitch)))
                            a[sl] = np.maximum(a[sl], ((xx[sl] - cx_) ** 2 + (yy[sl] - cy_) ** 2 < (pitch * 0.43) ** 2))
            x += pitch * 6
    write('Q7X-0419', 760, bot + 62, 14)
    write('R-22', 760, bot + 62 + 14 * 8 + 8, 14)
    # a soft edge (the mark's own bleed), then into an image
    k = np.array([1, 4, 6, 4, 1], np.float32) / 16
    for ax in (0, 1):
        a = sum(np.roll(a, s_ - 2, ax) * k[s_] for s_ in range(5))
    img = bpy.data.images.new('tag', W_, H_, alpha=False, float_buffer=True, is_data=True)
    px = np.zeros((H_, W_, 4), np.float32); px[..., 0] = a[::-1]; px[..., 3] = 1
    img.pixels.foreach_set(px.ravel()); img.pack()
    return img, W_ / H_


def build_materials():
    Mt = {}
    # the plates: grey anodised aluminium, bead-blasted. Per plate a small step of tone (an attribute); the groove's
    # floor is the dark frame under them (an attribute); the tag is marked into it (a bitmap, on its own UV map)
    m, nt, b = new_mat('plate')
    tc = nd(nt, 'ShaderNodeTexCoord')
    gap = nd(nt, 'ShaderNodeAttribute', attribute_name='gap').outputs['Fac']
    tone = nd(nt, 'ShaderNodeAttribute', attribute_name='tone').outputs['Fac']
    uv = nd(nt, 'ShaderNodeUVMap', uv_map='tag')
    img, _ = TAG_IMG
    tx = nd(nt, 'ShaderNodeTexImage', {'Vector': uv.outputs['UV']}, image=img, extension='CLIP', interpolation='Cubic')
    mark = nd(nt, 'ShaderNodeSeparateColor', {'Color': tx.outputs['Color']}).outputs[0]
    slow = nd(nt, 'ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': 5.0, 'Detail': 3.0}).outputs['Fac']
    base = mth(nt, 'MULTIPLY', tone, 0.36)
    base = nd(nt, 'ShaderNodeMix', {'Factor': mth(nt, 'MULTIPLY', mark, 0.86), 'A': base, 'B': 0.035}).outputs['Result']
    base = nd(nt, 'ShaderNodeMix', {'Factor': gap, 'A': base, 'B': 0.012}).outputs['Result']
    nt.links.new(base, b.inputs['Base Color'])
    rough = mth(nt, 'ADD', mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', slow, 0.5), 0.16), 0.47)
    rough = mth(nt, 'ADD', rough, mth(nt, 'MULTIPLY', mark, 0.22))
    rough = nd(nt, 'ShaderNodeMix', {'Factor': gap, 'A': rough, 'B': 0.75}).outputs['Result']
    nt.links.new(rough, b.inputs['Roughness'])
    nt.links.new(mth(nt, 'SUBTRACT', 1.0, mth(nt, 'MULTIPLY', gap, 0.8)), b.inputs['Metallic'])
    b0 = nd(nt, 'ShaderNodeBump', {'Height': mark, 'Strength': 0.6, 'Distance': 0.004}, invert=True)
    nz = nd(nt, 'ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': 190.0, 'Detail': 3.0})
    b1 = nd(nt, 'ShaderNodeBump', {'Height': nz.outputs['Fac'], 'Strength': 0.16, 'Distance': 0.002,
                                   'Normal': b0.outputs['Normal']})
    nt.links.new(b1.outputs['Normal'], b.inputs['Normal'])
    Mt['plate'] = m
    Mt['bezel'] = turned('bezel', 0.11, 0.30, 300.0, 0.10)                 # dark anodised, turned
    Mt['barrel'] = plain('barrel', 0.05, 1.0, 0.36, tooth=(420.0, 0.05, 0.001))        # black anodised
    Mt['hood'] = turned('hood', float(os.environ.get('EYE_HOOD', 0.07)), 0.40, 300.0, 0.10)   # the well's wall: black, turned
    Mt['bare'] = turned('bare', 0.72, 0.22, 340.0, 0.10)                   # bare turned aluminium (the front lip)
    Mt['steel'] = plain('steel', 0.62, 1.0, 0.28, tooth=(500.0, 0.03, 0.001))           # screws, ferrules, plugs
    Mt['collar'] = turned('collar', 0.34, 0.33, 280.0, 0.09)               # the collar and its nut: grey, turned
    Mt['void'] = plain('void', 0.004, 0.0, 0.9)
    Mt['rubber'] = plain('rubber', 0.016, 0.0, 0.62, tooth=(260.0, 0.06, 0.002))
    Mt['nylon'] = plain('nylon', 0.55, 0.0, 0.45)                          # the ties
    Mt['iris'] = plain('iris', 0.30, 1.0, 0.40)                            # blued steel blades
    Mt['pin'] = plain('pin', 0.75, 1.0, 0.2)
    Mt['strand'] = plain('strand', 0.8, 1.0, 0.3, tooth=(900.0, 0.3, 0.002))             # a cut cable's conductor
    # the bore of the lens: matt black, ringed (the baffles' fine thread)
    m, nt, b = new_mat('bore')
    b.inputs['Base Color'].default_value = (0.022, 0.022, 0.022, 1); b.inputs['Roughness'].default_value = 0.55
    b.inputs['Metallic'].default_value = 0.0
    tc = nd(nt, 'ShaderNodeTexCoord')
    sx = nd(nt, 'ShaderNodeSeparateXYZ', {'Vector': tc.outputs['Object']}).outputs['Z']
    wv = mth(nt, 'SINE', mth(nt, 'MULTIPLY', sx, 900.0))
    bp = nd(nt, 'ShaderNodeBump', {'Height': wv, 'Strength': 0.5, 'Distance': 0.002})
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    Mt['bore'] = m
    # glass (coated: a shade less reflective than bare glass would be, as a camera's elements are)
    m, nt, b = new_mat('glass')
    b.inputs['Base Color'].default_value = (1, 1, 1, 1); b.inputs['Roughness'].default_value = 0.0
    b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['IOR'].default_value = 1.52
    Mt['glass'] = m
    Mt['sensor'] = plain('sensor', 0.05, 0.9, 0.12)
    Mt['board'] = plain('board', 0.02, 0.0, 0.5)
    # the light pipe: frosted, lit from under by a ring of LEDs (a little brighter over each)
    m = bpy.data.materials.new('light'); m.use_nodes = True; nt = m.node_tree
    nt.nodes.remove(nt.nodes['Principled BSDF'])
    tc = nd(nt, 'ShaderNodeTexCoord')
    s3 = nd(nt, 'ShaderNodeSeparateXYZ', {'Vector': tc.outputs['Object']})
    ang = mth(nt, 'ARCTAN2', s3.outputs['Y'], s3.outputs['X'])
    led = mth(nt, 'ADD', mth(nt, 'MULTIPLY', mth(nt, 'COSINE', mth(nt, 'MULTIPLY', ang, 28.0)), 0.16), 1.0)
    em = nd(nt, 'ShaderNodeEmission', {'Strength': mth(nt, 'MULTIPLY', led, LIGHT_STRENGTH)})
    nt.links.new(em.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
    Mt['light'] = m
    # the cables' jackets
    for name, grey, rough in (('jk-black', 0.03, 0.36), ('jk-dark', 0.10, 0.44), ('jk-grey', 0.25, 0.40),
                              ('jk-light', 0.48, 0.40), ('jk-white', 0.70, 0.36)):
        Mt[name] = plain(name, grey, 0.0, rough, tooth=(240.0, 0.035, 0.002))
    # a braided sleeve on one thick cable: a weave, as a bump, from the tube's own UVs
    m, nt, b = new_mat('jk-braid')
    b.inputs['Base Color'].default_value = (0.14, 0.14, 0.14, 1); b.inputs['Roughness'].default_value = 0.5
    uvn = nd(nt, 'ShaderNodeUVMap', uv_map='tube')
    s2 = nd(nt, 'ShaderNodeSeparateXYZ', {'Vector': uvn.outputs['UV']})
    u_, v_ = s2.outputs['X'], s2.outputs['Y']
    w1 = mth(nt, 'SINE', mth(nt, 'MULTIPLY', mth(nt, 'ADD', mth(nt, 'MULTIPLY', u_, 6.2832), mth(nt, 'MULTIPLY', v_, 6.2832)), 12.0))
    w2 = mth(nt, 'SINE', mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', mth(nt, 'MULTIPLY', u_, 6.2832), mth(nt, 'MULTIPLY', v_, 6.2832)), 12.0))
    bp = nd(nt, 'ShaderNodeBump', {'Height': mth(nt, 'MAXIMUM', w1, w2), 'Strength': 0.9, 'Distance': 0.004})
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    Mt['jk-braid'] = m
    # the bench: dark paint with a soft gloss, a little uneven, lightly scuffed along its length
    m, nt, b = new_mat('bench')
    tc = nd(nt, 'ShaderNodeTexCoord')
    n1 = nd(nt, 'ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': 1.3, 'Detail': 4.0}).outputs['Fac']
    mp = nd(nt, 'ShaderNodeMapping', {'Vector': tc.outputs['Object'], 'Scale': (1.5, 60.0, 1.0)})
    n2 = nd(nt, 'ShaderNodeTexNoise', {'Vector': mp.outputs['Vector'], 'Scale': 4.0, 'Detail': 3.0}).outputs['Fac']
    b.inputs['Base Color'].default_value = (0.012, 0.012, 0.012, 1)
    rough = mth(nt, 'ADD', mth(nt, 'ADD', mth(nt, 'MULTIPLY', n1, 0.12), mth(nt, 'MULTIPLY', n2, 0.10)), 0.21)
    nt.links.new(rough, b.inputs['Roughness'])
    n3 = nd(nt, 'ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': 90.0, 'Detail': 3.0})
    bp = nd(nt, 'ShaderNodeBump', {'Height': n3.outputs['Fac'], 'Strength': 0.03, 'Distance': 0.004})
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    Mt['bench'] = m
    if MODE == 'clay':
        clay = plain('clay', 0.5, 0.0, 0.6)
        for k in Mt:
            if k not in ('light', 'glass'): Mt[k] = clay
    return Mt


# ───────────────────────────── geometry helpers ─────────────────────────────
def mesh_obj(name, verts, faces, mats, world=I4, sharp=None, group=None, index=1, uv=None, fmat=None, clash=True):
    """a mesh object from arrays. faces: an (n, 3 or 4) array, or a list of such arrays; uv: per face corner"""
    if isinstance(faces, np.ndarray): faces = [faces]
    faces = [f for f in faces if len(f)]
    me = bpy.data.meshes.new(name)
    verts = np.asarray(verts, np.float32)
    me.vertices.add(len(verts)); me.vertices.foreach_set('co', verts.ravel())
    loops = np.concatenate([f.ravel() for f in faces]).astype(np.int32)
    starts, at = [], 0
    for f in faces:
        starts.append(at + np.arange(len(f), dtype=np.int32) * f.shape[1]); at += f.size
    starts = np.concatenate(starts)
    me.loops.add(len(loops)); me.loops.foreach_set('vertex_index', loops)
    me.polygons.add(len(starts)); me.polygons.foreach_set('loop_start', starts)
    if fmat is not None: me.polygons.foreach_set('material_index', np.asarray(fmat, np.int32))
    me.update(calc_edges=True); me.validate()
    if uv is not None:
        me.uv_layers.new(name=uv[0]).data.foreach_set('uv', np.asarray(uv[1], np.float32).ravel())
    for m in (mats if isinstance(mats, (list, tuple)) else [mats]): me.materials.append(m)
    me.shade_smooth()
    if sharp is not None: me.set_sharp_from_angle(angle=rad(sharp))
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    ob.matrix_world = world; ob.pass_index = index
    if clash: PARTS.append((ob, group or name))
    return ob


def rounded(prof, r=0.004, k=3):
    """a closed profile with every corner eased (the tool's radius, or a broken edge)"""
    prof = [np.array(p, float) for p in prof]; n = len(prof); out = []
    for i in range(n):
        a, b, c_ = prof[i - 1], prof[i], prof[(i + 1) % n]
        u, v = a - b, c_ - b; lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        if lu < 1e-9 or lv < 1e-9 or b[0] < 1e-7 or r <= 0:
            out.append(b); continue
        u, v = u / lu, v / lv
        ang = math.acos(max(-1.0, min(1.0, float(u @ v))))
        if ang > rad(160):
            out.append(b); continue
        t = min(r / math.tan(ang / 2), 0.42 * lu, 0.42 * lv)
        p0, p1 = b + u * t, b + v * t
        for s_ in np.linspace(0, 1, k + 1): out.append((1 - s_) ** 2 * p0 + 2 * s_ * (1 - s_) * b + s_ * s_ * p1)
    return np.array(out)


def lathe(name, prof, mats, n=128, world=EYE_W, sharp=38, r=0.004, ribs=None, matf=None, group=None, index=1,
          offset=(0, 0, 0), clash=True):
    """a turned part: a closed profile of (radius, height) spun round z. ribs: (count, depth, r_from) cuts flutes into
    every profile point at least r_from out. matf(radius, height) picks a face's material."""
    prof = rounded(prof, r) if r else np.array(prof, float)
    m = len(prof)
    area = 0.5 * float(np.sum(prof[:, 0] * np.roll(prof[:, 1], -1) - np.roll(prof[:, 0], -1) * prof[:, 1]))
    if area < 0: prof = prof[::-1]                          # counter-clockwise in (r, z): the faces then point outwards
    a = np.arange(n) / n * 2 * np.pi
    rr = np.repeat(prof[:, 0][:, None], n, 1)
    if ribs:
        cnt, dep, r_from = ribs
        rr = rr - (prof[:, 0][:, None] >= r_from) * dep * (0.5 - 0.5 * np.cos(cnt * a))[None, :] ** 0.7
    v = np.stack([rr * np.cos(a)[None] + offset[0], rr * np.sin(a)[None] + offset[1],
                  np.repeat(prof[:, 1][:, None], n, 1) + offset[2]], -1).reshape(-1, 3)
    i = np.arange(m)[:, None]; j = np.arange(n)[None, :]
    i2 = (i + 1) % m; j2 = (j + 1) % n
    f = np.stack([i * n + j + 0 * j2, i * n + j2 + 0 * i, i2 * n + j2, i2 * n + j + 0 * i2], -1).reshape(-1, 4)
    fm = None
    if matf:
        rm = 0.5 * (prof[:, 0] + np.roll(prof[:, 0], -1)); zm = 0.5 * (prof[:, 1] + np.roll(prof[:, 1], -1))
        fm = np.repeat(np.array([matf(float(a_), float(b_)) for a_, b_ in zip(rm, zm)]), n)
    ob = mesh_obj(name, v, f, mats, world, sharp, group, index, fmat=fm, clash=clash)
    if np.any(prof[:, 0] < 1e-7):                           # it reaches the axis: close the ends properly
        bm = bmesh.new(); bm.from_mesh(ob.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(ob.data); bm.free(); ob.data.update()
        ob.data.shade_smooth(); ob.data.set_sharp_from_angle(angle=rad(sharp))
    return ob


def prism(name, pts2, z0, z1, mats, world=EYE_W, group=None, sharp=30, index=1, clash=True, frame=None):
    """a flat outline (convex, counter-clockwise) pushed from z0 to z1; frame = (origin, x, y, z) places it instead"""
    pts2 = np.asarray(pts2, float); n = len(pts2)
    v = np.concatenate([np.c_[pts2, np.full(n, z0)], np.c_[pts2, np.full(n, z1)]])
    if frame is not None:
        o, fx, fy, fz = [np.asarray(q, float) for q in frame]
        v = o[None] + v[:, 0, None] * fx[None] + v[:, 1, None] * fy[None] + v[:, 2, None] * fz[None]
    j = np.arange(n); j2 = (j + 1) % n
    side = np.stack([j, j2, j2 + n, j + n], 1)
    me_faces = [side]
    ob = mesh_obj(name, v, me_faces, mats, world, None, group, index, clash=clash)
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table()
    bm.faces.new([bm.verts[i] for i in range(n - 1, -1, -1)]); bm.faces.new([bm.verts[i + n] for i in range(n)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data); bm.free(); ob.data.update()
    ob.data.shade_smooth(); ob.data.set_sharp_from_angle(angle=rad(sharp))
    return ob


def cut(ob, cutters, sharp=38):
    """take the cutters out of the part (they are used up)"""
    for c_ in cutters:
        md = ob.modifiers.new('cut', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.object = c_
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    old = ob.data; ob.modifiers.clear(); ob.data = me; bpy.data.meshes.remove(old)
    me.shade_smooth(); me.set_sharp_from_angle(angle=rad(sharp))
    for c_ in cutters:
        PARTS[:] = [p for p in PARTS if p[0] is not c_]
        bpy.data.objects.remove(c_, do_unlink=True)
    return ob


def frame_of(n, spin=0.0):
    """two unit vectors square to n (and to each other), turned by spin"""
    n = unit(n)
    a = unit(np.cross(n, [0.3, 0.5, 0.81])); b = np.cross(n, a)
    return math.cos(spin) * a + math.sin(spin) * b, -math.sin(spin) * a + math.cos(spin) * b, n


_SCREW = [None]


def screw(name, n_loc, rho, scale, world=EYE_W, spin=0.0, group='screws'):
    """the one screw used everywhere: a low dome head with a hex socket (a mesh made once, placed many times).
    n_loc: the direction from the frame's origin it sits on; rho: how far out its seat is; scale: the head's radius"""
    if _SCREW[0] is None:
        prof = [(0.0, 0.0), (1.0, 0.0), (1.0, 0.10)] + [(math.cos(t) * 1.0, 0.10 + math.sin(t) * 0.30)
                                                         for t in np.linspace(0.12, math.pi / 2, 9)[:-1]] + [(0.0, 0.40)]
        base = lathe('screw-mesh', prof, [MAT['steel'], MAT['void']], n=40, world=I4, sharp=50, r=0.03, clash=False)
        hexp = [(0.52 * math.cos(a), 0.52 * math.sin(a)) for a in np.arange(6) * math.pi / 3]
        cutter = prism('hex', hexp, 0.14, 0.7, [MAT['void']], world=I4, clash=False)
        cut(base, [cutter], 40)
        _SCREW[0] = base.data
        bpy.data.objects.remove(base, do_unlink=True)
    ex, ey, ez = frame_of(n_loc, spin)
    ob = bpy.data.objects.new(name, _SCREW[0]); sc.collection.objects.link(ob)
    L = M4((ex * scale, ey * scale, ez * scale), ez * rho)
    ob.matrix_world = world @ L; ob.pass_index = 1
    PARTS.append((ob, group))
    return ob


def bore_cutter(n_loc, rho0, radius, world, length=0.08):
    """a round cutter along n_loc, from rho0 outwards: for a screw's counterbore in a turned part"""
    ex, ey, ez = frame_of(n_loc)
    a = np.arange(24) / 24 * 2 * np.pi
    ob = prism('cb', np.c_[np.cos(a) * radius, np.sin(a) * radius], 0.0, length, [MAT['void']], world, clash=False,
               frame=(ez * rho0, ex, ey, ez))
    return ob


# ───────────────────────────── the shell ─────────────────────────────
TB = rad(37.0)                                             # the seam between the bezel and the plates
GAP, WALL, CHAM, DEP, CHD = 0.017, 0.004, 0.014, 0.036, 0.008     # a seam: half its floor, the wall, the chamfer; depths
ROLL = 12.0                                                # the plates' whole layout turned round the lens: it has rolled
EQ, EQ_STEP, EQ_A, EQ_B, EQ_RAMP = 100.0, 90.0, 300.0 + ROLL, 20.0 + ROLL, 6.0   # the seam round the middle, and its step
FRONT = tuple(a + ROLL for a in (322.0, 52.0, 142.0, 232.0)); JOG = 7.0   # the front plates' joints, and their dog-leg
REAR = tuple(a + ROLL for a in (290.0, 50.0, 170.0))       # the back plates' joints, staggered from the front ones
CAP = 38.0                                                 # the back cap: this far round the collar
COLLAR_L = EYE_M.T @ COLLAR                                # the collar's direction in the eye's frame
SEAT = 0.4893 + 0.010                                      # the collar's seat in the cap (an angle from its axis)
TAG_AT, TAG_W, TAG_H, TAG_TURN = (62.0, 289.0 + ROLL), 0.62, 0.30, -90.0
COVER_AT, COVER_W, COVER_H = (74.0, 349.0 + ROLL), 0.22, 0.125
INSET = 0.075                                              # a plate's screws: this far in from its edges
SCREW_R = 0.030


def dir_l(th, ph):
    th, ph = np.radians(th), np.radians(ph)
    return np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)], -1)


def eq_theta(ph):
    """where the middle seam runs at each angle round (degrees)"""
    x = (np.asarray(ph, float) - EQ_A) % 360
    span = (EQ_B - EQ_A) % 360
    f = np.where(x <= span, np.minimum(np.clip(x / EQ_RAMP, 0, 1), np.clip((span - x) / EQ_RAMP, 0, 1)), 0.0)
    return EQ + (EQ_STEP - EQ) * f


def front_phi(k, th):
    """where front joint k runs at each angle off the axis (degrees): straight, a dog-leg, straight"""
    return FRONT[k] + JOG * np.clip((np.asarray(th, float) - 60.0) / 8.0, 0, 1)


def path(way, step=0.3):
    pts = []
    for (t0, p0), (t1, p1) in zip(way[:-1], way[1:]):
        n = max(2, int(max(abs(t1 - t0), abs(p1 - p0)) / step) + 1)
        for s_ in np.linspace(0, 1, n, endpoint=False): pts.append((t0 + (t1 - t0) * s_, p0 + (p1 - p0) * s_))
    pts.append(way[-1])
    a = np.array(pts)
    return dir_l(a[:, 0], a[:, 1])


def tangent_frame(th, ph, turn=0.0):
    """at a point of the sphere: its direction, 'east' (round the axis) and 'north' (towards the lens), turned"""
    n = dir_l(th, ph)
    e = np.array([-math.sin(rad(ph)), math.cos(rad(ph)), 0.0]); nth = np.cross(n, e)
    c_, s_ = math.cos(rad(turn)), math.sin(rad(turn))
    return n, c_ * e + s_ * nth, -s_ * e + c_ * nth


def rrect(x, y, hw, hh, r):
    """signed distance to a rounded rectangle (negative inside)"""
    qx, qy = np.abs(x) - (hw - r), np.abs(y) - (hh - r)
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r


def build_shell():
    d = min(0.012, 0.0030 * 100 / max(PCT, 25)) if MODE != 'check' else 0.0030
    TH0, TH1 = rad(35.3), math.pi - 0.012
    nth = int((TH1 - TH0) / d) + 1; nph = int(2 * math.pi / d) // 8 * 8
    th = np.linspace(TH0, TH1, nth); dph = 2 * math.pi / nph; ph = np.arange(nph) * dph
    TH, PH = np.meshgrid(th, ph, indexing='ij')
    U = np.stack([np.sin(TH) * np.cos(PH), np.sin(TH) * np.sin(PH), np.cos(TH)], -1)
    THd, PHd = np.degrees(TH), np.degrees(PH)
    print('shell: %d x %d' % (nth, nph))

    def patch(c_, reach):
        t = math.acos(max(-1.0, min(1.0, float(c_[2])))); p = math.atan2(c_[1], c_[0])
        i0 = int(np.searchsorted(th, t - reach)); i1 = int(np.searchsorted(th, t + reach))
        lo, hi = t - reach, t + reach
        if lo < 0.03 or hi > math.pi - 0.03: return i0, i1, np.arange(nph)
        m = reach / min(math.sin(lo), math.sin(hi)) * 1.15
        if m > 3.0: return i0, i1, np.arange(nph)
        return i0, i1, np.arange(int(math.floor((p - m) / dph)), int(math.ceil((p + m) / dph)) + 1) % nph

    def seam_field(paths, reach):
        """for every vertex, how far the nearest of these seams is (chords: the same thing at this size)"""
        D = np.full((nth, nph), 9.0)
        for pl in paths:
            for a in range(0, len(pl) - 1, 6):
                seg = pl[a:a + 7]
                mid = unit(seg.mean(0)); ext = float(np.arccos(np.clip(seg @ mid, -1, 1)).max())
                i0, i1, js = patch(mid, ext + reach)
                if i0 >= i1: continue
                V = U[i0:i1][:, js]
                best = np.full(V.shape[:2], 9.0)
                for q in range(len(seg) - 1):
                    p0, p1 = seg[q], seg[q + 1]; ab = p1 - p0; ll = float(ab @ ab)
                    if ll < 1e-14: continue
                    t = np.clip(((V - p0) @ ab) / ll, 0, 1)
                    e = V - p0 - t[..., None] * ab
                    best = np.minimum(best, np.sqrt((e * e).sum(-1)))
                ix = np.ix_(np.arange(i0, i1), js)
                D[ix] = np.minimum(D[ix], best)
        return D

    def groove(D, gap, wall, cham, dep, chd):
        """a seam's section: the floor (the frame under the plates), the plate's edge, its chamfer"""
        x = np.clip((D - gap) / wall, 0, 1); y = np.clip((D - gap - wall) / cham, 0, 1)
        return -dep + (dep - chd) * x + chd * (y * y * (3 - 2 * y))

    # the seams
    capc = COLLAR_L
    c1, c2, _ = frame_of(capc)
    aa = np.radians(np.arange(0, 360.01, 0.3))
    cap_path = capc[None] * math.cos(rad(CAP)) + math.sin(rad(CAP)) * (np.cos(aa)[:, None] * c1[None] + np.sin(aa)[:, None] * c2[None])
    pp = np.arange(0, 360.01, 0.25)
    seams = [dir_l(eq_theta(pp), pp), dir_l(np.full_like(pp, math.degrees(TB)), pp), cap_path]
    for k in range(4):
        pj = FRONT[k] + JOG
        seams.append(path([(math.degrees(TB), FRONT[k]), (60.0, FRONT[k]), (68.0, pj), (float(eq_theta(pj)), pj)]))
    for p_ in REAR:
        pl = path([(float(eq_theta(p_)), p_), (179.0, p_)])
        seams.append(pl[(pl @ capc) < math.cos(rad(CAP))])
    D = seam_field(seams, GAP + WALL + CHAM + 0.01)
    g_main = groove(D, GAP, WALL, CHAM, DEP, CHD)
    in_cap = (U @ capc) > math.cos(rad(CAP))

    # which plate each vertex is on
    front = (THd < eq_theta(PHd)) & ~in_cap
    pid = np.where(front, ((PHd - (FRONT[0] + JOG * np.clip((THd - 60.0) / 8.0, 0, 1))) % 360) // 90,
                   4 + ((PHd - REAR[1]) % 360) // 120).astype(int)
    pid[in_cap] = 7
    # the access cover: a small plate let into a front plate, with its own narrow joint
    cn, ce, cnn = tangent_frame(*COVER_AT)
    i0, i1, js = patch(cn, 0.3); ix = np.ix_(np.arange(i0, i1), js); V = U[ix]
    den = V @ cn
    sd = rrect((V @ ce) / den, (V @ cnn) / den, COVER_W / 2, COVER_H / 2, 0.028)
    g_cov = np.zeros((nth, nph)); gc = groove(np.abs(sd), 0.006, 0.003, 0.007, 0.022, 0.004)
    g_cov[ix] = gc
    pp_ = pid[ix]; pp_[sd < 0] = 8; pid[ix] = pp_
    TONE = np.array([1.00, 1.07, 0.95, 1.04, 0.96, 1.05, 1.00, 0.93, 1.10])
    LIFT = np.array([0.0, -0.0025, -0.0005, -0.003, -0.001, -0.0035, -0.0005, -0.002, -0.005])   # none stands proud
    g_ = np.minimum(g_main, g_cov)
    H = LIFT[pid] * (1 - np.clip(-g_ / CHD, 0, 1)) + g_
    gapf = np.clip((-np.minimum(g_main, g_cov * 1.5) - 0.018) / 0.012, 0, 1)
    H[TH < TB] = -DEP; gapf[TH < TB] = 1
    # the collar's seat in the cap
    seat = (U @ capc) > math.cos(SEAT)
    H[seat] = -0.012
    # the tag's pocket (milled a few thousandths into the plate) and its UVs
    tn, te, tnn = tangent_frame(*TAG_AT, TAG_TURN)
    den = np.maximum(U @ tn, 1e-3)
    tx_, ty_ = (U @ te) / den, (U @ tnn) / den
    near = (U @ tn) > 0.6
    sdt = rrect(tx_, ty_, TAG_W / 2 + 0.022, TAG_H / 2 + 0.022, 0.03)
    y = np.clip(-sdt / 0.005, 0, 1)
    H = np.where(near, H - 0.0045 * (y * y * (3 - 2 * y)), H)
    uvv = np.where(near[..., None], np.stack([tx_ / TAG_W + 0.5, ty_ / TAG_H + 0.5], -1), -1.0)

    # the screws: one near each corner of each plate, each in a counterbore (a flat spot face a head deep)
    spots = []                                             # (direction, head radius)
    ia = math.degrees(INSET)
    for k in range(4):                                     # front plates: either side of each joint, at both ends
        for sgn in (-1, 1):
            t = math.degrees(TB) + ia
            spots.append((dir_l(t, FRONT[k] + sgn * ia / math.sin(rad(t))), SCREW_R))
            pj = FRONT[k] + JOG + sgn * ia / math.sin(rad(EQ - ia))
            spots.append((dir_l(float(eq_theta(pj)) - ia, pj), SCREW_R))
    for p_ in REAR:                                        # back plates: either side of each joint, at the middle seam
        for sgn in (-1, 1):                                # ... and where the joint meets the cap
            pj = p_ + sgn * ia / math.sin(rad(EQ + ia))
            spots.append((dir_l(float(eq_theta(pj)) + ia, pj), SCREW_R))
            for t in np.arange(110.0, 179.0, 0.25):
                if math.degrees(math.acos(float(dir_l(t, p_) @ capc))) < CAP + ia + 1.2:
                    spots.append((dir_l(t, p_ + sgn * ia / max(math.sin(rad(t)), 0.2)), SCREW_R)); break
    for a in np.arange(5) * 72.0 + 20.0:                   # the cap: five, just inside its edge
        spots.append((capc * math.cos(rad(CAP) - INSET) + math.sin(rad(CAP) - INSET) *
                      (math.cos(rad(a)) * c1 + math.sin(rad(a)) * c2), SCREW_R))
    for sgn in (-1, 1):                                    # the cover: two small ones
        spots.append((unit(cn + sgn * ce * (COVER_W / 2 - 0.036)), 0.017))
    rng = np.random.default_rng(5)
    for q, (s_, hr) in enumerate(spots):
        s_ = unit(s_); dep = 0.4 * hr + 0.0006; rcb = hr + 0.0075
        i0, i1, js = patch(s_, rcb + 0.01); ix = np.ix_(np.arange(i0, i1), js)
        cs = U[ix] @ s_
        Hs = H[ix]; inside = cs > math.cos(rcb)
        Hs[inside] = (1 - dep) / cs[inside] - 1
        H[ix] = Hs
        g_ = gapf[ix]; g_[inside] = 0; gapf[ix] = g_
        screw('screw-shell-%02d' % q, s_, 1 - dep + 0.0004, hr, EYE_W, float(rng.uniform(0, 6.28)))

    verts = (U * (1 + H)[..., None]).reshape(-1, 3)
    verts = np.concatenate([verts, [[0, 0, -1.0]]])
    i = np.arange(nth - 1)[:, None]; j = np.arange(nph)[None, :]; j2 = (j + 1) % nph
    quads = np.stack([i * nph + j, (i + 1) * nph + j, (i + 1) * nph + j2, i * nph + j2], -1).reshape(-1, 4)
    jj = np.arange(nph); pole = nth * nph
    tris = np.stack([(nth - 1) * nph + jj, np.full(nph, pole), (nth - 1) * nph + (jj + 1) % nph], 1)
    uvl = np.concatenate([uvv.reshape(-1, 2)[quads.ravel()], np.full((tris.size, 2), -1.0)])
    ob = mesh_obj('shell', verts, [quads, tris], MAT['plate'], EYE_W, None, 'shell', uv=('tag', uvl))
    for nm, arr in (('gap', gapf), ('tone', TONE[pid])):
        at = ob.data.attributes.new(nm, 'FLOAT', 'POINT')
        at.data.foreach_set('value', np.concatenate([arr.ravel(), [0.0]]).astype(np.float32))
    return ob


# ───────────────────────────── the bezel, the lights, the lens ─────────────────────────────
TL1, TL2 = rad(25.0), rad(31.5)                            # the light channel in the bezel (angles off the axis)
R_M, CH_M = 0.368, 0.018                                   # the mouth of the well in the bezel, and the chamfer round it
Z_BORE = math.sqrt(1 - (R_M + CH_M) ** 2) - CH_M           # where the chamfer ends and the bezel's straight bore begins
Z_RIM = Z_BORE - 0.022                                     # the hood's rim: a band of the bezel's bore shows over it
STEPS, DROP = 5, 0.040                                     # the hood's steps, and how far down each goes
Z_FLOOR = Z_RIM - STEPS * DROP                             # the floor of the well
LENS_S = 0.82                                              # the lens's size, against the one its parts are written in
LIP_UP = 0.026                                             # its bare lip stands this far out of the floor
LENS_W = EYE_W @ Matrix.Translation((0.0, 0.0, Z_FLOOR + LIP_UP - 1.268 * LENS_S)) @ Matrix.Scale(LENS_S, 4)
#                                                            (1.268: the lip's top as the tube's profile has it)


def build_front():
    to = TB - GAP                                          # the bezel's outer wall
    tm = math.asin(R_M + CH_M)                             # where the mouth's chamfer leaves the sphere
    prof = [P(to, 0.969), P(to, 0.992), P(to - 0.010, 1.0)]
    prof += [P(t, 1.0) for t in np.linspace(to - 0.02, TL2 + 0.012, 5)]
    prof += [P(TL2 + 0.006, 1.0), P(TL2, 0.995), P(TL2, 0.962), P(0.5 * (TL1 + TL2), 0.962), P(TL1, 0.962), P(TL1, 0.995),
             P(TL1 - 0.006, 1.0)]
    prof += [P(t, 1.0) for t in np.linspace(TL1 - 0.014, tm + 0.006, 3)]
    prof += [P(tm, 1.0), (R_M, Z_BORE), (R_M, 0.80), P(0.612, 0.90), P(0.612, 0.969)]
    bz = lathe('bezel', prof, MAT['bezel'], n=192, r=0.0035, group='bezel')
    # six screws hold it, in counterbores, on the land outside the light
    ts, hr = 0.5855, 0.019
    cutters, dep = [], 0.4 * hr + 0.0006
    for q in range(6):
        n_ = dir_l(math.degrees(ts), 30.0 + q * 60.0)
        cutters.append(bore_cutter(n_, 1 - dep, hr * 1.22, EYE_W))
    cut(bz, cutters)
    for q in range(6):
        screw('screw-bezel-%d' % q, dir_l(math.degrees(ts), 30.0 + q * 60.0), 1 - dep + 0.0004, hr, EYE_W, q * 1.3)
    # the light pipe in its channel
    ta, tb = TL1 + 0.004, TL2 - 0.004
    lp = [P(t, 0.9642) for t in np.linspace(ta, tb, 9)] + [P(tb, 0.980)] + [P(t, 0.980 + 0.0065 * math.sin(math.pi * s_))
                                                         for s_, t in zip(np.linspace(0, 1, 9)[1:-1], np.linspace(tb, ta, 9)[1:-1])] + [P(ta, 0.980)]
    lathe('light-pipe', lp, MAT['light'], n=192, r=0.002, group='light')

    # the hood: the lens does not stand out of the eye, it is down a well. The hood is the well's wall, one turned part
    # screwed into the bezel's bore (four spanner notches in its rim): steps going down and in, as a lens's own hood
    # has, to a floor with the bore the lens's front tube comes up through.
    r0, ra, rb = R_M - 0.003, R_M - 0.022, 0.318 * LENS_S + 0.003
    tread = (ra - rb) / STEPS
    hood = [(r0, Z_FLOOR - 0.075), (r0, Z_RIM), (ra, Z_RIM)]
    r_, z_ = ra, Z_RIM
    for k in range(STEPS):
        hood += [(r_ - 0.30 * tread, z_ - DROP), (r_ - tread, z_ - DROP)]
        r_, z_ = r_ - tread, z_ - DROP
    hood += [(rb, Z_FLOOR - 0.075)]
    hd = lathe('lens-hood', hood, MAT['hood'], n=192, r=0.0022, group='lens-hood')
    vw = EYE_M.T @ VIEW; far = math.atan2(-vw[1], -vw[0])  # the side of the well the camera looks at
    nts = []
    for q in range(4):
        a = far + rad(45.0 + 90.0 * q); ca, sa = math.cos(a), math.sin(a); rn = ra + 0.004
        nts.append(prism('notch', [(-0.017, -0.010), (0.017, -0.010), (0.017, 0.010), (-0.017, 0.010)], Z_RIM - 0.011,
                         Z_RIM + 0.02, MAT['void'], clash=False, frame=((ca * rn, sa * rn, 0), (-sa, ca, 0), (-ca, -sa, 0), (0, 0, 1))))
    cut(hd, nts)

    # the lens, at the bottom of the well. The tube is the core: the front tube and its bare lip outside, the stepped and
    # baffled bore inside, a floor under the sensor. Only the lip shows: the rest of the tube is in the hood's bore.
    tube = [(0.258, 0.70), (0.258, 1.101), (0.305, 1.101), (0.305, 1.212), (0.318, 1.226), (0.318, 1.268), (0.277, 1.268),
            (0.277, 1.174), (0.226, 1.174), (0.226, 1.108), (0.190, 1.108), (0.190, 1.072), (0.178, 1.072), (0.178, 1.036),
            (0.150, 1.036), (0.150, 0.900), (0.125, 0.900), (0.125, 0.72), (0.0, 0.72), (0.0, 0.70)]

    def tube_mat(r_, z_):
        if z_ > 1.214 and r_ > 0.2765: return 1            # the lip and the front face: bare, turned
        if r_ < 0.2775 and z_ > 0.705 and not (r_ > 0.2575 and z_ < 1.1): return 2      # the bore
        return 0
    lathe('lens-tube', tube, [MAT['barrel'], MAT['bare'], MAT['bore']], n=160, r=0.0028, matf=tube_mat, group='lens-tube',
          world=LENS_W)
    # the retaining ring over the front element's edge, with two slots for the spanner that screws it in
    rr_ = lathe('lens-retainer', [(0.214, 1.207), (0.2745, 1.207), (0.2745, 1.232), (0.224, 1.232)], MAT['barrel'], n=128,
                r=0.002, group='lens-retainer', world=LENS_W)
    sl = [prism('slot', [(-0.011, -0.017), (0.011, -0.017), (0.011, 0.017), (-0.011, 0.017)], 1.221, 1.25, MAT['void'],
                world=LENS_W, clash=False, frame=((sg * 0.249, 0, 0), (0, 1, 0), (-1, 0, 0), (0, 0, 1))) for sg in (-1, 1)]
    cut(rr_, sl)

    def lens_prof(r_edge, z_top, z_bot, rc_f, rc_b=None, r_flat=None, k=22):
        """glass: a convex front down to its edge, the ground edge, a flat ring at the back and a convex back in it"""
        sag = lambda r_, rc: rc - math.sqrt(rc * rc - r_ * r_)
        zf = z_top + sag(r_edge, rc_f)
        pts = [(r_edge * i / k, zf - sag(r_edge * i / k, rc_f)) for i in range(k + 1)]
        pts.append((r_edge, z_bot))
        if rc_b is None: pts.append((0.0, z_bot))
        else:
            zb = z_bot - sag(r_flat, rc_b)
            pts += [(r_flat * i / k, zb + sag(r_flat * i / k, rc_b)) for i in range(k, -1, -1)]
        return pts
    lathe('glass-1', lens_prof(0.2745, 1.1834, 1.176, 0.80, 1.111, 0.22), MAT['glass'], n=128, r=0, sharp=30, group='glass-1',
          world=LENS_W)
    lathe('glass-2', lens_prof(0.174, 1.056, 1.038, 0.45, 0.60, 0.148), MAT['glass'], n=96, r=0, sharp=30, group='glass-2',
          world=LENS_W)
    lathe('glass-2-clip', [(0.166, 1.0605), (0.176, 1.0605), (0.176, 1.066), (0.166, 1.066)], MAT['barrel'], n=96,
          r=0.001, group='glass-2-clip', world=LENS_W)
    lathe('glass-3', lens_prof(0.146, 0.918, 0.902, 0.45), MAT['glass'], n=96, r=0, sharp=30, group='glass-3', world=LENS_W)
    # the aperture, close behind the front element: seven blades, each a segment of a disc, stacked a hair apart;
    # together they leave a heptagon
    nb, hole, rb = 7, 0.105, 0.222
    for q in range(nb):
        a0 = q * 2 * math.pi / nb + 0.2
        half = math.acos(hole / rb)
        arc = [(rb * math.cos(a0 + t), rb * math.sin(a0 + t)) for t in np.linspace(-half, half, 18)]
        prism('blade-%d' % q, arc, 1.1150 + q * 0.0031, 1.1150 + q * 0.0031 + 0.0022, MAT['iris'], world=LENS_W,
              group='blade-%d' % q)
    # the sensor on its board, on the floor of the tube
    prism('sensor-board', [(-0.085, -0.085), (0.085, -0.085), (0.085, 0.085), (-0.085, 0.085)], 0.7208, 0.726, MAT['board'],
          world=LENS_W, group='sensor-board')
    prism('sensor', [(-0.062, -0.047), (0.062, -0.047), (0.062, 0.047), (-0.062, 0.047)], 0.7266, 0.734, MAT['sensor'],
          world=LENS_W, group='sensor')


# ───────────────────────────── the collar ─────────────────────────────
def build_collar(off2):
    W = COL_W
    tf = 0.4893                                            # the flange's rim (an angle off the collar's axis)
    zb = 0.9895 * math.cos(math.asin(0.265 / 0.9895))
    t_n = math.asin(0.315 / 1.022)
    prof = [P(tf, 0.9895), P(tf, 1.014), P(tf - 0.010, 1.022)]
    prof += [P(t, 1.022) for t in np.linspace(tf - 0.03, t_n + 0.03, 5)]
    prof += [P(t_n, 1.022), (0.315, 1.14), (0.280, 1.14), (0.280, 1.25), (0.265, 1.25), (0.265, zb)]
    prof += [P(t, 0.9895) for t in np.linspace(math.asin(0.265 / 0.9895) + 0.03, tf - 0.03, 6)]
    fl = lathe('collar', prof, MAT['collar'], n=160, world=W, r=0.006, group='collar')
    ts, hr = 0.412, 0.026
    dep = 0.4 * hr + 0.0006
    dirs_ = [np.array([math.sin(ts) * math.cos(a), math.sin(ts) * math.sin(a), math.cos(ts)]) for a in np.arange(6) * math.pi / 3 + 0.4]
    cut(fl, [bore_cutter(n_, 1.022 - dep, hr * 1.22, W) for n_ in dirs_])
    for q, n_ in enumerate(dirs_):
        screw('screw-collar-%d' % q, n_, 1.022 - dep + 0.0004, hr, W, q * 0.9)
    # the gland nut: a hexagon below, a dome above with the hole the boot comes through
    hexp = [(0.385 * math.cos(a), 0.385 * math.sin(a)) for a in np.arange(6) * math.pi / 3]
    nut = prism('gland-nut', hexp, 1.146, 1.2150, MAT['collar'], world=W, group='gland-nut', sharp=30)
    a = np.arange(48) / 48 * 2 * np.pi
    cut(nut, [prism('nb', np.c_[np.cos(a) * 0.2865, np.sin(a) * 0.2865], 1.0, 1.3, MAT['void'], world=W, clash=False)], 30)
    md = nut.modifiers.new('bevel', 'BEVEL'); md.width = 0.007; md.segments = 3; md.limit_method = 'ANGLE'
    md.angle_limit = rad(40)
    lathe('gland-dome', [(0.2865, 1.2158), (0.335, 1.2158), (0.335, 1.232), (0.302, 1.270), (0.268, 1.276), (0.268, 1.258),
                         (0.2865, 1.258)], MAT['collar'], n=128, world=W, r=0.004, group='gland-dome')
    lathe('boot', [(0.2385, 1.19), (0.260, 1.19), (0.260, 1.322), (0.270, 1.332), (0.270, 1.350), (0.262, BOOT_LIP),
                   (0.2385, BOOT_LIP)], MAT['rubber'], n=128, world=W, r=0.004, group='boot')
    # the web across the boot: the cables go through it, each in its own hole
    web = prism('boot-web', np.c_[np.cos(a) * 0.2375, np.sin(a) * 0.2375], 1.318, 1.338, MAT['rubber'], world=W, group='boot-web')
    holes = []
    b = np.arange(20) / 20 * 2 * np.pi
    for k, (rk, _, _) in enumerate(CABLES):
        holes.append(prism('wh', np.c_[off2[k, 0] + np.cos(b) * (rk + 0.0016), off2[k, 1] + np.sin(b) * (rk + 0.0016)],
                           1.30, 1.36, MAT['void'], world=W, clash=False))
    cut(web, holes, 30)


def build_ties(off2):
    """the ties round the loom: a band drawn tight round the cables' outline, with its head"""
    rk = np.array([c_[0] for c_ in CABLES])
    E0 = C + LZ * BOOT_LIP
    for q, s_ in enumerate(TIES):
        be = min(max((s_ - LOOM_S) / LOOM_R, 0.0), LOOM_A)
        g = LZ * min(s_, LOOM_S) + LOOM_R * (LZ * math.sin(be) + LY * (1 - math.cos(be)))
        tan = LZ * math.cos(be) + LY * math.sin(be); nrm = -LZ * math.sin(be) + LY * math.cos(be)
        o = E0 + g
        th_ = np.arange(240) / 240 * 2 * np.pi
        u = np.stack([np.cos(th_), np.sin(th_)], 1)
        ks = np.argmax(off2 @ u.T + rk[:, None], 0)
        hull = off2[ks] + (rk[ks] + 0.0018)[:, None] * u     # the cables' convex outline, a hair clear of them
        hw, thick = 0.021, 0.008
        n = len(hull)
        v = []
        for (dz, dr) in ((-hw, 0), (hw, 0), (hw, thick), (-hw, thick)):
            p2 = hull + u * dr
            v.append(o[None] + p2[:, 0, None] * LX[None] + p2[:, 1, None] * nrm[None] + dz * tan[None])
        v = np.concatenate(v)
        j = np.arange(n); j2 = (j + 1) % n
        f = [np.stack([c0 * n + j, c0 * n + j2, c1 * n + j2, c1 * n + j], 1) for c0, c1 in ((0, 1), (1, 2), (2, 3), (3, 0))]
        # the head: a small block on the band, on the side away from the bench
        ih = int(np.argmax(u @ np.array([0.5, -0.85])))
        hc = hull[ih] + u[ih] * (thick + 0.014); tg = np.array([-u[ih, 1], u[ih, 0]])
        bx = []
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    p2 = hc + tg * sx * 0.03 + u[ih] * sy * 0.0165
                    bx.append(o + p2[0] * LX + p2[1] * nrm + tan * sz * 0.027)
        b0 = len(v)
        v = np.concatenate([v, np.array(bx)])
        bf = np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]) + b0
        ob = mesh_obj('tie-%d' % q, v, f + [bf], MAT['nylon'], I4, 35, 'tie-%d' % q)
        bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(ob.data); bm.free()
        ob.data.shade_smooth(); ob.data.set_sharp_from_angle(angle=rad(35))


# ───────────────────────────── the cables ─────────────────────────────
JACKET = ['jk-black', 'jk-braid', 'jk-dark',
          'jk-grey', 'jk-grey', 'jk-light', 'jk-dark', 'jk-grey', 'jk-black',
          'jk-light', 'jk-light', 'jk-white', 'jk-dark', 'jk-grey', 'jk-light', 'jk-white', 'jk-white']


def smooth_line(pts, sub=3):
    """a smooth line through the beads (Catmull-Rom), sub points a bead"""
    p = np.concatenate([[2 * pts[0] - pts[1]], pts, [2 * pts[-1] - pts[-2]]])
    out = []
    for i in range(1, len(p) - 2):
        for s_ in np.arange(sub) / sub:
            out.append(0.5 * ((2 * p[i]) + (-p[i - 1] + p[i + 1]) * s_ + (2 * p[i - 1] - 5 * p[i] + 4 * p[i + 1] - p[i + 2]) * s_ ** 2 +
                              (-p[i - 1] + 3 * p[i] - 3 * p[i + 1] + p[i + 2]) * s_ ** 3))
    out.append(pts[-1])
    return np.array(out)


def sweep(name, line, r, mats, nseg=16, tip=None, group=None):
    """a tube along a line (line[0] is the cable's far end). tip: extra rings at that end, as (radius, how far past
    the end, material); the far end is then closed. The near end (inside the boot) is closed flat."""
    m = len(line)
    T = np.gradient(line, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    nrm = np.zeros((m, 3)); n0 = np.cross(T[0], [0, 0, 1.0])
    if np.linalg.norm(n0) < 1e-6: n0 = np.cross(T[0], [1.0, 0, 0])
    nrm[0] = unit(n0)
    for i in range(1, m):
        v = nrm[i - 1] - T[i] * (nrm[i - 1] @ T[i]); nrm[i] = v / np.linalg.norm(v)
    bn = np.cross(T, nrm)
    a = np.arange(nseg) / nseg * 2 * np.pi
    ring = lambda c_, n_, b_, rr: c_[None] + rr * (np.cos(a)[:, None] * n_[None] + np.sin(a)[:, None] * b_[None])
    rings, mat_of = [], []
    for (rr, dz, mi) in (tip or [])[::-1]:
        rings.append(ring(line[0] - T[0] * dz, nrm[0], bn[0], max(rr, 1e-5))); mat_of.append(mi)
    ntip = len(rings)
    for i in range(m): rings.append(ring(line[i], nrm[i], bn[i], r)); mat_of.append(0)
    rings.append(ring(line[-1], nrm[-1], bn[-1], 1e-5)); mat_of.append(0)
    if ntip == 0: rings.insert(0, ring(line[0], nrm[0], bn[0], 1e-5)); mat_of.insert(0, 0); ntip = 1
    v = np.concatenate(rings)
    k = len(rings)
    i = np.arange(k - 1)[:, None]; j = np.arange(nseg)[None, :]; j2 = (j + 1) % nseg
    f = np.stack([i * nseg + j, i * nseg + j2 + 0 * i, (i + 1) * nseg + j2, (i + 1) * nseg + j + 0 * i], -1).reshape(-1, 4)
    fm = np.repeat(np.array(mat_of[:-1]), nseg)
    s_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]) / (2 * math.pi * r)
    uu = np.concatenate([np.full(ntip, 0.0), s_, [s_[-1]]])
    U0 = np.repeat(uu[:-1][:, None], nseg, 1); U1 = np.repeat(uu[1:][:, None], nseg, 1)
    V0 = np.repeat((np.arange(nseg) / nseg)[None], k - 1, 0); V1 = V0 + 1 / nseg
    uv = np.stack([np.stack([U0, V0], -1), np.stack([U0, V1], -1), np.stack([U1, V1], -1), np.stack([U1, V0], -1)], 2).reshape(-1, 2)
    return mesh_obj(name, v, f, mats, I4, 40, group, uv=('tube', uv), fmat=fm)


def build_cables(cb):
    for k, (r, L, kind) in enumerate(CABLES):
        pts = np.array(cb['c%02d' % k], float)
        d = r * SPACING
        nend = int(math.ceil(END_L[kind] / d)) + 1
        if kind != 'cut':                                   # the fitting is rigid: the cable's end is laid dead straight
            for j in range(1, nend): pts[j] = pts[nend] + (pts[0] - pts[nend]) * (1 - j / nend)
        ax = unit(pts[0] - pts[min(nend, len(pts) - 1)]) if kind != 'cut' else unit(pts[0] - pts[2])
        tipP = pts[0].copy()
        jm = MAT[JACKET[k]]
        if kind == 'cut':
            line = smooth_line(pts)
            sweep('cable-%02d' % k, line, r, [jm, MAT['strand'], MAT['jk-white']], group='cable-%02d' % k,
                  tip=[(r * 0.995, 0.0, 0), (0.60 * r, 0.0, 2), (0.60 * r, 0.10 * r, 1), (0.0, 0.10 * r, 1)])
            continue
        back = 0.10 if kind == 'ferrule' else 0.14           # the jacket stops this far short of the fitting's end
        keep = pts[int(round(back / d)):]
        keep[0] = tipP - ax * back
        line = smooth_line(keep)
        sweep('cable-%02d' % k, line, r, [jm], group='cable-%02d' % k)
        ex, ey, ez = frame_of(ax)
        Wf = M4((ex, ey, ez), tipP)
        if kind == 'ferrule':                               # a crimped ferrule: a plastic collar, a tinned tube
            b0 = -back
            prof = [(r + 0.0016, b0 - 0.07), (1.10 * r, b0 - 0.07), (1.10 * r, b0 + 0.008), (0.60 * r, b0 + 0.024), (0.60 * r, 0.0),
                    (0.44 * r, 0.0), (0.44 * r, -0.03), (0.0, -0.03), (0.0, b0 + 0.004), (r + 0.0016, b0 + 0.004)]
            lathe('ferrule-%02d' % k, prof, [MAT['steel'], MAT['jk-light' if k % 2 else 'jk-dark']], n=24, world=Wf, r=0.0012,
                  matf=lambda r_, z_, b0=b0, r=r: 1 if (z_ < b0 + 0.0085 and r_ > 0.8 * r) else 0, group='ferrule-%02d' % k)
        else:                                               # a small round plug: boot, knurled body, a pin in its face
            prof = [(r + 0.002, -0.30), (1.22 * r, -0.30), (1.45 * r, -0.21), (1.68 * r, -0.20), (1.68 * r, -0.075),
                    (1.45 * r, -0.068), (1.45 * r, 0.0), (1.22 * r, 0.0), (1.22 * r, -0.03), (0.30 * r, -0.03),
                    (0.30 * r, -0.005), (0.0, -0.005), (0.0, -0.125), (r + 0.002, -0.125)]
            lathe('plug-%02d' % k, prof, [MAT['steel'], MAT['rubber'], MAT['pin'], MAT['void']], n=96, world=Wf, r=0.0025,
                  ribs=(24, 0.006, 1.67 * r), group='plug-%02d' % k,
                  matf=lambda r_, z_, r=r: (1 if z_ < -0.205 else (2 if (r_ < 0.31 * r and z_ > -0.031) else
                                                                  (3 if (z_ < -0.028 and r_ < 1.21 * r and z_ > -0.06) else 0))))


# ───────────────────────────── the bench, the camera, the light ─────────────────────────────
FOCUS_ON = C + AXIS * 0.75 + VIEW * 0.41                   # focus on the near side of the light ring (the lens is behind it)
FSTOP = 3.4                                                # (one unit is a radius, so this is not a real lens's number)
LIGHT_STRENGTH = 14.0
KICKER = float(os.environ.get('EYE_KICKER', 1600.0))         # the lamp on the hanging cables (watts)
EXPOSURE = 0.0
# The strip is the window in the lens's glass. The glass is down a well now, so the strip stands where the camera's own
# line is mirrored in the lens's axis (about 79 degrees round, low): from anywhere else the well's rim shades the glass
# or hides the reflection.
STRIP_AZ, STRIP_EL = float(os.environ.get('EYE_STRIP_AZ', -82.0)), float(os.environ.get('EYE_STRIP_EL', 14.0))
STRIP_W = float(os.environ.get('EYE_STRIP_W', 50.0))
SNOOT_W, SNOOT_DEG = float(os.environ.get('EYE_SNOOT_W', 700.0)), float(os.environ.get('EYE_SNOOT_DEG', 8.5))


def area(name, az, el, dist, aim, size, power, spread=180.0, size_y=None):
    L = bpy.data.lights.new(name, 'AREA')
    L.shape = 'RECTANGLE' if size_y else 'DISK'; L.size = size
    if size_y: L.size_y = size_y
    L.energy = power; L.spread = rad(spread)
    aim = np.asarray(aim, float)
    pos = aim + sph(az, el) * dist
    z = unit(pos - aim); x = unit(np.cross([0, 0, 1.0], z)); y = np.cross(z, x)
    ob = bpy.data.objects.new(name, L); sc.collection.objects.link(ob)
    ob.matrix_world = M4((x, y, z), pos)
    return ob


def build_stage():
    s_ = 80.0
    mesh_obj('bench', np.array([[-s_, -s_, 0], [s_, -s_, 0], [s_, s_, 0], [-s_, s_, 0]], float), np.array([[0, 1, 2, 3]]),
             MAT['bench'], I4, None, 'bench', index=0)
    cam = bpy.data.cameras.new('cam'); cam.lens = CAM_F; cam.sensor_width = CAM_SENSOR; cam.sensor_fit = 'HORIZONTAL'
    cam.clip_start = 1.0; cam.clip_end = 200.0
    co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co)
    f = -VIEW; rt = unit(np.cross(f, [0, 0, 1.0])); up = np.cross(rt, f)
    co.matrix_world = M4((rt, up, -f), CAM_POS)
    cam.dof.use_dof = True; cam.dof.focus_distance = float((FOCUS_ON - CAM_POS) @ f); cam.dof.aperture_fstop = FSTOP
    cam.dof.aperture_blades = 0
    sc.camera = co
    # The light: as on the face, from the upper left, with deep shadow. A soft key high on the left, in front; a rim
    # from behind on the right, to lift the eye's far edge and run a line of light along every cable; a low strip on
    # the left that the lens's glass shows as its window; almost nothing else. Each is a narrowed lamp (a softbox with
    # a grid), so its pool on the bench dies away before the picture's edge.
    area('key', -62.0, 50.0, 11.0, (0.4, 0.1, 0.7), 4.0, 165.0, spread=48.0)
    area('rim', 150.0, 50.0, 11.0, (1.2, 0.2, 0.6), 3.0, 300.0, spread=46.0, size_y=5.0)
    area('strip', STRIP_AZ, STRIP_EL, 8.0, C + AXIS * 0.9, 1.6, STRIP_W, spread=50.0, size_y=4.5)
    # and a snooted lamp by the camera, on the well alone: it is what lets you see down into it
    sp = bpy.data.lights.new('snoot', 'SPOT'); sp.energy = SNOOT_W; sp.spot_size = rad(SNOOT_DEG); sp.spot_blend = 0.7
    sp.shadow_soft_size = 0.25
    aim = C + AXIS * 0.80; pos = aim + sph(-6.0, 21.0) * 9.0
    z = unit(pos - aim); x = unit(np.cross([0, 0, 1.0], z))
    so = bpy.data.objects.new('snoot', sp); sc.collection.objects.link(so); so.matrix_world = M4((x, np.cross(z, x), z), pos)
    # and another on the cables where they hang, from the front right: they face the camera, away from the key and the rim
    sp = bpy.data.lights.new('kicker', 'SPOT'); sp.energy = KICKER; sp.spot_size = rad(11.0); sp.spot_blend = 0.6
    sp.shadow_soft_size = 0.5
    aim = np.array([1.75, 1.0, 0.6]); pos = aim + sph(40.0, 28.0) * 9.0
    z = unit(pos - aim); x = unit(np.cross([0, 0, 1.0], z))
    so = bpy.data.objects.new('kicker', sp); sc.collection.objects.link(so); so.matrix_world = M4((x, np.cross(z, x), z), pos)
    area('fill', 18.0, 7.0, 12.0, (0.6, 0.0, 0.5), 6.0, 40.0, spread=80.0)
    w = bpy.data.worlds.new('dark'); w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (0, 0, 0, 1)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.0
    sc.world = w


def setup_render():
    sc.render.engine = 'CYCLES'
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
        for d_ in prefs.devices: d_.use = d_.type == 'OPTIX'
        sc.cycles.device = 'GPU' if any(d_.use for d_ in prefs.devices) else 'CPU'
    except Exception as e:
        print('no GPU:', e); sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.01
    sc.cycles.use_denoising = True
    try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    sc.cycles.max_bounces = 14; sc.cycles.glossy_bounces = 8; sc.cycles.transmission_bounces = 14
    sc.cycles.diffuse_bounces = 3; sc.cycles.transparent_max_bounces = 16
    sc.cycles.sample_clamp_indirect = 10.0; sc.cycles.blur_glossy = 0.4
    sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
    sc.cycles.seed = 7
    sc.render.resolution_x, sc.render.resolution_y = RES; sc.render.resolution_percentage = PCT
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Base Contrast'
    sc.view_settings.exposure = EXPOSURE
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'BW'
    sc.render.image_settings.color_depth = '16'
    sc.render.filepath = os.path.join(OUT, 'eyeball.png')
    vl = bpy.context.view_layer; vl.use_pass_object_index = True
    # the compositor: a little glow round what is brightest (the light pipe: its halo is what says 'lit' once the picture
    # is one ink), and the eye and cables' outline as a mask
    sc.use_nodes = True
    nt = sc.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    rl = nt.nodes.new('CompositorNodeRLayers')
    gl = nt.nodes.new('CompositorNodeGlare'); gl.glare_type = 'FOG_GLOW'; gl.quality = 'HIGH'; gl.threshold = 2.5; gl.size = 8
    gl.mix = -0.35
    out = nt.nodes.new('CompositorNodeComposite')
    nt.links.new(rl.outputs['Image'], gl.inputs['Image']); nt.links.new(gl.outputs['Image'], out.inputs['Image'])
    idm = nt.nodes.new('CompositorNodeIDMask'); idm.index = 1; idm.use_antialiasing = True
    nt.links.new(rl.outputs['IndexOB'], idm.inputs['ID value'])
    fo = nt.nodes.new('CompositorNodeOutputFile'); fo.base_path = OUT
    fo.format.file_format = 'PNG'; fo.format.color_mode = 'BW'; fo.format.color_depth = '8'
    fo.file_slots[0].path = 'eyeball-mask-'
    try: fo.file_slots[0].save_as_render = False
    except Exception: pass
    nt.links.new(idm.outputs['Alpha'], fo.inputs[0])


def clash_test():
    """every part against every other it could touch: none may pass through another. (Parts that bear on one another are
    built a hair apart, so a touch shows here too.)"""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    items = []
    for ob, grp in PARTS:
        bm = bmesh.new(); bm.from_object(ob, dg); bm.transform(ob.matrix_world)
        co = np.array([v.co[:] for v in bm.verts]) if len(bm.verts) < 400000 else None
        if co is None:
            me = ob.evaluated_get(dg).data
            a = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', a)
            a = a.reshape(-1, 3); m = np.array(ob.matrix_world)
            co = a @ m[:3, :3].T + m[:3, 3]
        cen = np.array([f.calc_center_median()[:] for f in bm.faces]) if len(bm.faces) < 200000 else None
        items.append((ob.name, grp, BVHTree.FromBMesh(bm, epsilon=0.0), co.min(0), co.max(0), cen))
        bm.free()
    bad = 0; tested = 0
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            a, b = items[i], items[j]
            if a[1] == b[1]: continue
            if np.any(a[3] > b[4]) or np.any(b[3] > a[4]): continue
            tested += 1
            ov = a[2].overlap(b[2]); n = len(ov)
            if n:
                where = np.mean([a[5][i_] for i_, _ in ov], 0).round(3) if a[5] is not None else '-'
                bad += 1; print('  CLASH %-18s x %-18s %d face pairs, about' % (a[0], b[0], n), where)
    print('clash test: %d parts, %d near pairs tested, %d clash' % (len(items), tested, bad))
    return bad


# ───────────────────────────── build, check, render ─────────────────────────────
cache = os.path.join(OUT, 'cables.npz')
if os.path.exists(cache) and os.environ.get('EYE_RESIM') != '1':
    CB = dict(np.load(cache)); print('cables: from', cache)
else:
    CB = simulate(); np.savez_compressed(cache, **CB)
TAG_IMG = tag_bitmap()
MAT = build_materials()
build_shell()
build_front()
build_collar(CB['offsets'])
build_ties(CB['offsets'])
build_cables(CB)
build_stage()
setup_render()

# where things are in the picture (for the crops), at 100 %
import json
tn_ = EYE_M @ tangent_frame(*TAG_AT)[0]
pile = np.concatenate([CB['c%02d' % k] for k in range(len(CABLES))]); pile = pile[pile[:, 2] < 0.2]
spots2d = {
    'lens': C + AXIS * 0.92, 'ring': C + EYE_M @ dir_l(28.0, 330.0), 'seam': C + EYE_M @ dir_l(46.0, FRONT[0]),
    'tag': C + tn_, 'collar': C + COLLAR * 1.25, 'pile': np.median(pile, 0), 'cover': C + EYE_M @ dir_l(*COVER_AT),
    'centre': C, 'contact': np.array([0, 0, 0.0]),
}
px, _ = project_cam(np.array(list(spots2d.values())))
json.dump({k: [float(a), float(b)] for k, (a, b) in zip(spots2d, px)}, open(os.path.join(OUT, 'eyeball-spots.json'), 'w'), indent=1)

if MODE == 'check':
    n_bad = clash_test()
    sys.exit(1 if n_bad else 0)
if os.environ.get('EYE_SAVE'):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'eyeball-scene.blend'))
bpy.ops.render.render(write_still=True)
mk = os.path.join(OUT, 'eyeball-mask-%04d.png' % sc.frame_current)
if os.path.exists(mk): os.replace(mk, os.path.join(OUT, 'eyeball-mask.png'))
print('written to', OUT)
