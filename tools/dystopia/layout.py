"""Dystopia, Home: where everything is, in the photo's own pixels (2600 x 3900, the Pexels download at w=2600).

Shared by face.py (inside Blender) and comp.py / poster.py (plain Python). NumPy only, so both can import it.

  - landmarks traced from the photo (the eye's opening, the iris, the brow, the fingers, the edge of the scarf);
  - the face proxy: a depth for every pixel, made of a few smooth shapes (the head's curve, the brow ridge, the eyelids
    over the eyeball, the cheekbone, the side of the nose), so that the hardware follows the face and casts its shadows on it;
  - the camera that took it (fitted by hand: a 100 mm lens on a full-frame body, about 36 cm from the eye);
  - the outlines of the implants, drawn in the same pixels, so the 3D parts, the seams and the print marks all line up.
Nothing here reads the photo."""
import numpy as np

W, H = 2600, 3900                 # the photo
REGION = (0, 900, 2600, 3000)     # what is rendered and composited (x0, y0, x1, y1)

# ── the camera: 100 mm lens, 36 mm across the photo's long side, the eye 36.1 cm away (1 Blender unit = 1 cm) ──
FOCAL, SENSOR = 100.0, 36.0
D0 = 36.1
K = (SENSOR / 2 / FOCAL) / (H / 2)            # tan of the angle per pixel
PX_MM = (H / 2) / (D0 * 10 * SENSOR / 2 / FOCAL)   # pixels per mm at the eye's depth (about 30)


def ray(u, v):
    """direction through pixel (u, v), with z = -1 (the camera looks down -Z, +Y up)"""
    u = np.asarray(u, float); v = np.asarray(v, float)
    return np.stack([(u - W / 2) * K, -(v - H / 2) * K, -np.ones_like(u)], -1)


def point(u, v, z_mm):
    """the 3D point (cm) seen at pixel (u, v), z_mm behind the eye's depth"""
    Z = D0 + np.asarray(z_mm, float) / 10.0
    return ray(u, v) * Z[..., None]


def project(p):
    """3D point(s) (cm) -> pixel (u, v)"""
    p = np.asarray(p, float)
    Z = -p[..., 2]
    return np.stack([p[..., 0] / Z / K + W / 2, -p[..., 1] / Z / K + H / 2], -1)


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def curve(pts, x):
    xs, ys = zip(*pts)
    return np.interp(x, xs, ys)


# ── landmarks (traced at 100 %) ──
IRIS = (1193.0, 1965.0, 166.0)    # centre x, y, radius
# the eye's opening: where the lids meet the eyeball (the caruncle at the inner corner stays outside)
APERTURE = [
    (820, 2034), (836, 1998), (866, 1965), (904, 1938), (952, 1915), (1000, 1898), (1050, 1886), (1100, 1876),
    (1150, 1870), (1200, 1868), (1250, 1870), (1300, 1877), (1350, 1890), (1400, 1910), (1446, 1940), (1484, 1974),
    (1510, 2010), (1526, 2044),
    (1500, 2072), (1450, 2095), (1400, 2113), (1350, 2127), (1300, 2138), (1250, 2146), (1200, 2150), (1150, 2150),
    (1100, 2146), (1050, 2138), (1000, 2126), (950, 2110), (900, 2091), (860, 2071), (836, 2052),
]
BROW_UP = [(850, 1340), (900, 1330), (1000, 1315), (1100, 1310), (1200, 1315), (1300, 1325), (1400, 1340), (1500, 1355),
           (1600, 1375), (1700, 1400), (1750, 1420), (1800, 1450), (1850, 1480), (1900, 1505), (1950, 1520)]
BROW_LO = [(850, 1535), (900, 1530), (1000, 1525), (1100, 1515), (1200, 1500), (1300, 1490), (1400, 1485), (1500, 1485),
           (1600, 1480), (1700, 1480), (1750, 1485), (1800, 1495), (1850, 1510), (1900, 1522), (1950, 1528)]
BROW_MID = [(x, (a + b) / 2) for (x, a), (_, b) in zip(BROW_UP, BROW_LO)]
SCARF = [(1850, 1000), (1905, 1100), (1960, 1200), (2005, 1300), (2050, 1400), (2115, 1500), (2180, 1600), (2240, 1700),
         (2300, 1800)]
# the fingers in front of the cheek (only their edges towards the face matter)
FINGER_MID = [(2600, 2000), (2330, 2040), (2250, 2160), (2180, 2128), (2100, 2128), (2058, 2143), (2028, 2168),
              (2000, 2208), (1982, 2250), (1972, 2300), (1968, 2380), (1978, 2450), (1998, 2520), (2023, 2600),
              (2050, 2700), (2070, 2800), (2062, 2900), (2058, 3000), (2600, 3000)]
FINGER_IDX = [(1347, 3000), (1347, 2980), (1350, 2880), (1354, 2805), (1362, 2755), (1375, 2720), (1392, 2687),
              (1415, 2662), (1445, 2647), (1485, 2640), (1525, 2642), (1560, 2655), (1590, 2675), (1615, 2705),
              (1632, 2745), (1645, 2805), (1652, 2880), (1655, 3000)]

# ── the face proxy ──
XM = 260.0         # the face's midline (px)
RH = 72.0          # the head's horizontal radius (mm)
EYE_APEX = 0.4     # the eyeball's front, mm behind the smooth face at the eye
RE = 16.0          # the artificial eyeball's radius (mm): a little wider than a real one, to fill the opening
LID_AX, LID_AY, LID_T = 17.0, 14.0, 0.8


def base_mm(u, v):
    u = np.asarray(u, float); v = np.asarray(v, float)
    d = (u - XM) / PX_MM
    zh = RH - np.sqrt(np.maximum(RH * RH - d * d, 9.0))
    e = (v - 1990) / PX_MM
    zv = np.where(e < 0, 0.0042 * e * e, 0.0016 * e * e)
    yb = curve(BROW_MID, u)
    zb = -2.4 * np.exp(-((v - yb - 25) / 185.0) ** 2) * smooth(350, 750, u) * (1 - smooth(1850, 2200, u))
    zc = -2.2 * np.exp(-(((u - 1500) / 430.0) ** 2 + ((v - 2500) / 300.0) ** 2))
    zn = -9.0 * smooth(700, 40, u) * smooth(1900, 2550, v)
    return zh + zv + zb + zc + zn


_E0 = float(base_mm(IRIS[0], IRIS[1]))


def apex_mm():
    return _E0 + EYE_APEX


def depth_mm(u, v):
    """the skin's depth (mm behind the eye's reference depth) at pixel (u, v): the eyelids lie over the eyeball"""
    u = np.asarray(u, float); v = np.asarray(v, float)
    b = base_mm(u, v)
    dx = (u - IRIS[0]) / PX_MM; dy = (v - IRIS[1]) / PX_MM
    q2 = (dx / LID_AX) ** 2 + (dy / LID_AY) ** 2
    zl = apex_mm() + RE - RE * np.sqrt(np.maximum(1 - q2, 0)) - LID_T
    w = 1 - smooth(0.55, 1.0, np.sqrt(q2))
    return w * zl + (1 - w) * b


def surface(u, v):
    """3D points of the skin (cm) and its unit normals (towards the camera)"""
    u = np.asarray(u, float); v = np.asarray(v, float)
    p = point(u, v, depth_mm(u, v))
    e = 1.5
    pu = point(u + e, v, depth_mm(u + e, v)) - point(u - e, v, depth_mm(u - e, v))
    pv = point(u, v + e, depth_mm(u, v + e)) - point(u, v - e, depth_mm(u, v - e))
    n = np.cross(pv, pu)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    n *= np.sign(n[..., 2:3] + 1e-12)
    return p, n


def eye_centre():
    """the artificial eyeball's centre (cm): behind the iris, on the camera's ray through it"""
    r = ray(IRIS[0], IRIS[1]); r = r / np.linalg.norm(r)
    front = point(IRIS[0], IRIS[1], apex_mm())
    return front + r * (RE / 10.0)


# ── geometry helpers (2D, pixels) ──
def inside(poly, x, y):
    """even-odd test: is each (x, y) inside the polygon"""
    P = np.asarray(poly, float); x = np.asarray(x, float); y = np.asarray(y, float)
    res = np.zeros(np.broadcast(x, y).shape, bool)
    j = len(P) - 1
    for i in range(len(P)):
        xi, yi = P[i]; xj, yj = P[j]
        c = ((yi > y) != (yj > y)) & (x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi)
        res ^= c
        j = i
    return res


def edge_dist(poly, x, y):
    """distance from each (x, y) to the polygon's outline"""
    P = np.asarray(poly, float); x = np.asarray(x, float); y = np.asarray(y, float)
    d = np.full(np.broadcast(x, y).shape, 1e9)
    for i in range(len(P)):
        a = P[i]; b = P[(i + 1) % len(P)]
        ab = b - a; L2 = max(ab @ ab, 1e-9)
        t = np.clip(((x - a[0]) * ab[0] + (y - a[1]) * ab[1]) / L2, 0, 1)
        d = np.minimum(d, np.hypot(x - a[0] - t * ab[0], y - a[1] - t * ab[1]))
    return d


def chamfer(poly, cuts):
    """cut each corner i by cuts[i] px (0: sharp)"""
    P = [np.asarray(p, float) for p in poly]; out = []
    n = len(P)
    for i in range(n):
        c = cuts[i] if i < len(cuts) else 0
        if not c:
            out.append(tuple(P[i])); continue
        a = P[i - 1]; b = P[i]; d = P[(i + 1) % n]
        u1 = (a - b) / np.linalg.norm(a - b); u2 = (d - b) / np.linalg.norm(d - b)
        out.append(tuple(b + u1 * c)); out.append(tuple(b + u2 * c))
    return out


def resample(poly, step, closed=True):
    """points every `step` px along a polyline"""
    P = np.asarray(poly, float)
    if closed: P = np.vstack([P, P[:1]])
    seg = np.hypot(*np.diff(P, axis=0).T); L = np.concatenate([[0], np.cumsum(seg)])
    n = max(int(L[-1] / step), 3)
    t = np.linspace(0, L[-1], n, endpoint=not closed)
    return np.stack([np.interp(t, L, P[:, 0]), np.interp(t, L, P[:, 1])], -1)


# ── the implant: one big angular cheek panel ──
# The eye, its lashes, the brow, the nose and the hand stay as they are. The panel takes the cheek below the eye, from the
# side of the nose to the fingers. Its inner edge is a seam down the side of the nose; its top runs under the lower lashes;
# the middle fingertip sits on its top corner; its lower edge runs under the index fingertip and then down beside that
# finger, so the hand rests on the metal. Where the index fingertip presses, the plate's edge is lifted. It is split along
# the cheekbone, onto a dark cavity of mechanism. The plates are faceted: flat planes meeting at creases.

# the panel's outline, where flesh meets machine (the skin's cracked edge follows it, roughened in comp.py). Clockwise from
# the top of the nose seam; the part under the fingers and below the picture is hidden.
NOSE_SEAM = [(850, 3200), (848, 3080), (845, 2962), (826, 2920), (796, 2820), (772, 2720), (761, 2620), (751, 2520),
             (736, 2420), (708, 2320), (690, 2242)]
PANEL = [(690, 2242), (1100, 2405), (1700, 2335), (2072, 2188), (2330, 2260), (2300, 2420), (1990, 2562), (1700, 2640),
         (1560, 2668), (1385, 2688), (1352, 2800), (1342, 2950), (1340, 3200)] + NOSE_SEAM[:-1]
MACHINE = PANEL
SUB = -5.0          # the chassis under the plates, mm off the skin's old surface
FLOOR = -9.5        # the floor of the cavity
# the split along the cheekbone: its middle line, and its half-width (it is prised open towards the fingers)
SPLIT = [(700, 2588), (900, 2575), (1100, 2560), (1300, 2545), (1500, 2528), (1700, 2508), (1900, 2482), (2400, 2430)]
SPLIT_W = [3, 14, 24, 32, 40, 48, 54, 58]
# the plates' faces: planes (a point, its height in mm, the slope in mm per px across and down); each plate is the lowest
# of its planes, so they meet at straight creases
FACETS = {
    'cheek': [((1250, 2462), 2.6, 0.0, 0.0125), ((1250, 2462), 2.6, 0.0, -0.016),
              ((1250, 2462), 2.6, 0.0052, 0.0), ((1250, 2462), 2.6, -0.0026, 0.0),
              ((1720, 2400), 2.2, -0.0055, 0.008), ((860, 2420), 1.9, 0.004, 0.009)],
    'jaw': [((1060, 2780), 2.4, 0.0, 0.0125), ((1060, 2780), 2.4, 0.0, -0.0062),
            ((1060, 2780), 2.4, 0.0062, 0.0), ((1060, 2780), 2.4, -0.0068, 0.0),
            ((1280, 2640), 2.0, -0.0065, 0.0075), ((900, 2950), 1.8, 0.006, -0.007)],
}
# a few bolts, big enough to read
BOLTS = [(900, 2432), (1450, 2440), (1880, 2348), (1000, 2722), (1150, 2930)]
# where the hand presses: lifts (x, y, half-width, half-height px, mm): the index fingertip on the lower edge, the middle
# fingertip on the top corner
TOUCH = [(1505, 2676, 150.0, 55.0, 1.0), (2050, 2222, 95.0, 70.0, 0.7)]
# in the cavity: an actuator (its body, then its polished rod) and two cables along the floor: (x, y, mm off the skin)
ACT_BODY = ((820, 2590, -5.6), (1450, 2540, -5.3))
ACT_ROD = ((1400, 2544, -5.3), (2300, 2450, -5.5))
CABLES = [[(760, 2612, -7.0), (1200, 2575, -7.2), (1700, 2530, -7.2), (2200, 2470, -7.1), (2800, 2400, -7.0)],
          [(770, 2575, -7.6), (1200, 2535, -7.8), (1700, 2485, -7.8), (2200, 2430, -7.7), (2800, 2360, -7.6)]]


def _dilate(poly, d):
    """the outline pushed d px outwards (each edge along its outward normal, corners re-met)"""
    P = np.asarray(poly, float); n = len(P)
    area = 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
    sgn = 1 if area > 0 else -1
    lines = []
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]
        t = (b - a) / np.linalg.norm(b - a); nrm = np.array([t[1], -t[0]]) * sgn
        lines.append((a + nrm * d, t))
    out = []
    for i in range(n):
        (p1, t1), (p2, t2) = lines[i - 1], lines[i]
        A = np.array([t1, -t2]).T
        if abs(np.linalg.det(A)) < 1e-6:
            out.append(tuple(p2)); continue
        k = np.linalg.solve(A, p2 - p1); out.append(tuple(p1 + t1 * k[0]))
    return out


PANEL_UNDER = _dilate(PANEL, 60)      # the plates run on this far under the skin
_SX = np.array([p[0] for p in SPLIT], float); _SY = np.array([p[1] for p in SPLIT], float)


def split_dist(x, y):
    """signed distance from the split's middle line (negative above it, towards the eye), and its half-width there"""
    x = np.asarray(x, float); y = np.asarray(y, float)
    ys = np.interp(x, _SX, _SY)
    slope = np.interp(x, (_SX[1:] + _SX[:-1]) / 2, np.diff(_SY) / np.diff(_SX))
    return (y - ys) / np.sqrt(1 + slope ** 2), np.interp(x, _SX, SPLIT_W)


def _line_dist(pts, x, y):
    return edge_dist(list(pts) + list(pts[::-1])[1:-1] if len(pts) > 2 else pts, x, y)


def edge_cap(d, chamfer=26.0, drop=0.85, top=6.0):
    """how high a plate may stand at distance d px inside its edge: a short wall up from the chassis, then a chamfer"""
    d = np.asarray(d, float)
    wall = smooth(0, 3.0, d)
    return SUB + (0.6 - SUB) * wall + (top - 0.6) * np.clip((d - 3.0) / (chamfer * (top - 0.6) / drop), 0, 1)


def facets(name, x, y):
    h = np.full(np.shape(x), 1e9)
    for (px, py), h0, gx, gy in FACETS[name]:
        h = np.minimum(h, h0 + gx * (x - px) + gy * (y - py))
    return h


def touch_lift(x, y):
    t = np.zeros(np.shape(x))
    for lx, ly, hw, hh, lift in TOUCH:
        t = t + lift * np.exp(-((x - lx) / hw) ** 2 - ((y - ly) / hh) ** 2)
    return t


def machine_h(x, y):
    """the machine's surface, mm off the skin's old surface, at pixels (x, y), and which part it is (0 none, 1 the cheek
    plate, 2 the lower (jaw) plate, 9 the cavity)"""
    x = np.asarray(x, float); y = np.asarray(y, float)
    h = np.full(x.shape, -0.5); part = np.zeros(x.shape, int)
    inP = inside(PANEL_UNDER, x, y)
    if not inP.any():
        return h, part
    xi, yi = x[inP], y[inP]
    dP = edge_dist(PANEL_UNDER, xi, yi)
    ds, w = split_dist(xi, yi)
    rib = np.abs(np.sin(xi / 11.0 + 0.7 * np.sin(xi / 53.0))) ** 5 * (np.sin(xi / 97.0) > -0.4)
    hh = np.full(xi.shape, FLOOR) + 0.8 * rib; pp = np.full(xi.shape, 9)
    for k, (name, sel, dd) in enumerate((('cheek', ds < -w, np.minimum(dP, -ds - w)),
                                         ('jaw', ds > w, np.minimum(dP, ds - w)))):
        hh[sel] = np.minimum(facets(name, xi[sel], yi[sel]), edge_cap(dd[sel])); pp[sel] = k + 1
    h[inP] = hh; part[inP] = pp
    # towards the flesh everything sinks under the skin's edge, so skin never stands over a void; but the plate stays
    # proud where a fingertip has lifted it
    dseam = edge_dist(PANEL, x, y) * np.where(inside(PANEL, x, y), 1, -1)
    lift = touch_lift(x, y)
    f = smooth(-10, 110, dseam)
    f = np.maximum(f, np.clip(lift / 0.8, 0, 1) * smooth(-45, 10, dseam))
    h = -0.5 + (h + 0.5) * f + lift * (part > 0) * (part < 9)
    return h, part
