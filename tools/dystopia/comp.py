"""Dystopia, Home: put the rendered cheek panel into the photo (the raw composite, before any print treatment).

  - the photo is multiplied by the shadow catcher pass, so the panel's shadows and occlusion fall on the real skin;
  - the panel shows inside its outline, with the skin's edge cracked: the outline roughened, flakes of skin gone at the edge,
    fine cracks running out into the skin (most where the fingertips press), the edge catching the light on one side and
    throwing a thin shadow onto the metal on the other;
  - the skin round the seam is a little red and irritated, and pulled taut towards it;
  - the fingers are the photo's, in front of everything; their shadows on the cheek are carried over onto the metal (the
    photo against the clay render of the same light says where the photo is in shadow);
  - the metal is graded to the photo: its warmth, its contrast and its grain.
No blood, no open flesh: the skin cracks like a glaze, it is not cut.

usage: python -I tools/dystopia/comp.py <photo.jpeg> <render folder (hw_rgba.exr, hw_shadow.exr, clay_rgba.exr)> <out folder>
writes <out>/home-light-raw.png (the region layout.REGION, 2600 x 2100) and <out>/masks.npz (the masks poster.py needs).
Run with -I and never from inside the download folder: the photo is data."""
import os, sys, site
os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
sys.path.append(site.getusersitepackages()); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from PIL import Image
import layout as L

PHOTO, RDIR, OUT = sys.argv[1:4]
os.makedirs(OUT, exist_ok=True)
X0, Y0, X1, Y1 = L.REGION
rng = np.random.default_rng(5)


def lin(x): return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
def srgb(x): x = np.clip(x, 0, 1); return np.where(x <= 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055)


def exr(name):
    a = cv2.imread(os.path.join(RDIR, name), cv2.IMREAD_UNCHANGED)
    if a is None: raise SystemExit('missing ' + name)
    a = a[..., [2, 1, 0, 3]] if a.shape[-1] == 4 else a[..., ::-1]
    if a.shape[:2] != (Y1 - Y0, X1 - X0):
        a = cv2.resize(a, (X1 - X0, Y1 - Y0), interpolation=cv2.INTER_LINEAR)
    return a.astype(np.float32)


photo = np.asarray(Image.open(PHOTO).convert('RGB'), np.float32)[Y0:Y1, X0:X1] / 255
P = lin(photo)
hw = exr('hw_rgba.exr'); sh = exr('hw_shadow.exr')[..., :3]; clay = exr('clay_rgba.exr')[..., :3]
H, W = P.shape[:2]
yy, xx = np.mgrid[Y0:Y1, X0:X1].astype(np.float32)


def poly_mask(poly, ss=2):
    m = np.zeros((H * ss, W * ss), np.uint8)
    pts = ((np.asarray(poly, float) - [X0, Y0]) * ss * 16).astype(np.int32)
    cv2.fillPoly(m, [pts], 255, lineType=cv2.LINE_AA, shift=4)
    return cv2.resize(m, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255


def noise(scale, octaves=4, seed=0):
    r = np.random.default_rng(seed); out = np.zeros((H, W), np.float32); amp = 1.0; tot = 0
    for o in range(octaves):
        s = max(int(scale / 2 ** o), 2)
        g = r.standard_normal((H // s + 3, W // s + 3)).astype(np.float32)
        out += amp * cv2.resize(g, (W + 3 * s, H + 3 * s), interpolation=cv2.INTER_CUBIC)[:H, :W]; tot += amp; amp *= 0.55
    return out / tot


# ── the fingers (in front of everything): traced at 100 %, with the photo's own soft edge ──
fingers = np.maximum(poly_mask(L.FINGER_MID), poly_mask(L.FINGER_IDX))
fingers = cv2.GaussianBlur(fingers, (0, 0), 1.4)


# ── the skin's cracked edge: the outline broken into short straight runs, jittered, with a few chips out of it ──
def cracked(poly, step, jit, seed):
    r = np.random.default_rng(seed)
    pts = L.resample(poly, step)
    Tn = np.roll(pts, -1, 0) - np.roll(pts, 1, 0); Tn /= np.linalg.norm(Tn, axis=1, keepdims=True)
    Nn = np.stack([Tn[:, 1], -Tn[:, 0]], -1)
    off = r.normal(0, jit, len(pts)) + 1.6 * np.convolve(r.normal(0, 1, len(pts) + 8), np.ones(9) / 3, 'valid')
    return pts + Nn * off[:, None]


edge_poly = cracked(L.PANEL, 12, 0.8, 1)
panel_m = poly_mask(edge_poly)
for (x, y) in L.resample(L.PANEL, 16):                 # chips: small angular flakes of skin gone at the edge
    if rng.random() < 0.035:
        r = rng.gamma(2.0, 1.8); ang = rng.uniform(0, 2 * np.pi); n = int(rng.integers(3, 6))
        pts = [(x + np.cos(ang + 2 * np.pi * k / n) * r * rng.uniform(0.6, 1.5),
                y + np.sin(ang + 2 * np.pi * k / n) * r * rng.uniform(0.6, 1.5)) for k in range(n)]
        panel_m = np.maximum(panel_m, poly_mask(pts))
inside = (poly_mask(L.PANEL) > 0.5).astype(np.uint8)
sdf = (cv2.distanceTransform(inside, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - inside, cv2.DIST_L2, 5)).astype(np.float32)
pin = (panel_m > 0.5).astype(np.uint8)
esdf = (cv2.distanceTransform(pin, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - pin, cv2.DIST_L2, 5)).astype(np.float32)
vis = panel_m * (1 - fingers)                       # where the metal is seen
gy, gx = np.gradient(cv2.GaussianBlur(sdf, (0, 0), 4))
touch = sum(np.exp(-((xx - t[0]) ** 2 + (yy - t[1]) ** 2) / (2 * 150.0 ** 2)) for t in L.TOUCH)

# ── crazing: the skin near the seam breaks into small polygons, like an old glaze; finer and denser at the edge ──
SS = 2
crack = np.zeros((H * SS, W * SS), np.float32)
seeds = []
for _ in range(26000):
    x = rng.uniform(X0, X1); y = rng.uniform(Y0, Y1)
    d = -sdf[int(y - Y0), int(x - X0)]
    t = touch[int(y - Y0), int(x - X0)]
    if d < -6 or d > 14 + 50 * t:
        continue
    if rng.random() < 0.55 * np.exp(-max(d, 0) / (9 + 26 * t)):
        seeds.append((x, y))
seeds = np.array(seeds)
sub = cv2.Subdiv2D((X0 - 10, Y0 - 10, X1 - X0 + 20, Y1 - Y0 + 20))
for p in seeds:
    sub.insert((float(p[0]), float(p[1])))
facets_, centres = sub.getVoronoiFacetList([])
for f, c in zip(facets_, centres):
    d = -sdf[int(np.clip(c[1] - Y0, 0, H - 1)), int(np.clip(c[0] - X0, 0, W - 1))]
    t = touch[int(np.clip(c[1] - Y0, 0, H - 1)), int(np.clip(c[0] - X0, 0, W - 1))]
    k = len(f)
    for i in range(k):
        if rng.random() > np.exp(-max(d, 0) / (10 + 30 * t)) * 0.75:
            continue                                      # an open network: not every edge has cracked
        if np.hypot(*(f[i] - f[(i + 1) % k])) > 18 + 10 * t:
            continue                                      # no long runs: those read as stray hairs
        a = ((f[i] - [X0, Y0]) * SS * 16).astype(np.int64); b = ((f[(i + 1) % k] - [X0, Y0]) * SS * 16).astype(np.int64)
        cv2.line(crack, tuple(map(int, a)), tuple(map(int, b)), float(rng.uniform(0.45, 0.9)), 1 + (rng.random() < 0.25),
                 cv2.LINE_AA, shift=4)
# a few longer cracks, straight runs with kinks, where the fingertips press
for (tx, ty, *_), n in zip(L.TOUCH, (6, 3)):
    for _ in range(n):
        x, y = tx + rng.normal(0, 70), ty + rng.normal(0, 25)
        ix, iy = int(np.clip(x - X0, 0, W - 1)), int(np.clip(y - Y0, 0, H - 1))
        ang = np.arctan2(-gy[iy, ix], -gx[iy, ix]) + rng.normal(0, 0.6)
        pts = [(x, y)]
        for seg in range(int(rng.integers(3, 7))):
            ang += rng.normal(0, 0.45); ln = rng.uniform(6, 18)
            x += ln * np.cos(ang); y += ln * np.sin(ang); pts.append((x, y))
        for i in range(len(pts) - 1):
            a = ((np.array(pts[i]) - [X0, Y0]) * SS * 16).astype(int); b = ((np.array(pts[i + 1]) - [X0, Y0]) * SS * 16).astype(int)
            cv2.line(crack, tuple(a), tuple(b), 0.8, 1, cv2.LINE_AA, shift=4)
crack = cv2.resize(crack, (W, H), interpolation=cv2.INTER_AREA)
crack *= (1 - panel_m) * (1 - fingers) * np.exp(-np.clip(-sdf, 0, None) / (8 + 26 * touch))

# ── the skin round the seam: irritated, taut ──
out_d = np.clip(-esdf, 0, None)
band = np.exp(-out_d / 30.0) * (1 - panel_m)
irrit = band * (0.5 + 0.5 * np.clip(noise(40, 3, 3) * 1.5 + 0.5, 0, 1)) * (0.6 + 0.6 * touch)
# pull the skin's texture towards the seam (it is stretched over the plate's edge)
pull = 4.0 * np.exp(-out_d / 40.0) * (1 - panel_m)
nx = -gx / (np.hypot(gx, gy) + 1e-6); ny = -gy / (np.hypot(gx, gy) + 1e-6)     # outward normal
mapx = (xx - X0 + nx * pull).astype(np.float32); mapy = (yy - Y0 + ny * pull).astype(np.float32)
Pw = cv2.remap(P, mapx, mapy, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
Pw = Pw * (1 - fingers[..., None]) + P * fingers[..., None]
skin = Pw * sh                                          # the panel's shadows on the skin
red = np.array([1.0, 0.88, 0.87], np.float32)
skin = skin * (1 - irrit[..., None] * (1 - red) * 0.55)
skin = skin * (1 - 0.15 * band[..., None])              # a little darker right at the seam
# the skin's own edge has thickness: a thin lit lip where it faces the light, a dark rim where it turns away
en = np.hypot(gx, gy) + 1e-6
facing = np.clip(-(gx * -0.78 + gy * -0.62) / en, -1, 1)       # outward normal against the light's direction (up-left)
rim = np.exp(-np.clip(-esdf, 0, None) / 2.4) * (1 - panel_m)
skin = skin * (1 + rim[..., None] * np.clip(facing, 0, 1)[..., None] * 0.2) * (1 - rim[..., None] * (0.22 + 0.45 * np.clip(-facing, 0, 1))[..., None])
# where the index fingertip has lifted the plate's edge, the skin below it is in the plate's shadow
lx, ly = L.TOUCH[0][:2]
lifted_edge = np.exp(-((xx - lx) / 200.0) ** 2 - ((yy - ly) / 90.0) ** 2) * (1 - panel_m)
skin = skin * (1 - 0.7 * lifted_edge[..., None] * np.exp(-out_d / 9.0)[..., None])
# cracks: dark, with a lit lip on their far side
lip = np.roll(np.roll(crack, 1, 0), 1, 1)
skin = skin * (1 - 0.5 * crack[..., None]) + 0.05 * np.clip(lip - crack, 0, 1)[..., None] * skin.mean(-1, keepdims=True) * 4

# ── the metal ──
metal = hw[..., :3].copy()
# the cavity along the cheekbone is deep: little of the room's light gets in
ds, wsp = L.split_dist(xx, yy)
cav = np.clip((wsp + 2 - np.abs(ds)) / 6.0, 0, 1) * (sdf > -2)
cav = cv2.GaussianBlur(cav.astype(np.float32), (0, 0), 2.0)
metal = metal * (1 - 0.45 * cav[..., None])
# the photo's light, not the render's: the photo against the clay render of the same light, low-passed, says how much
# brighter or darker the real light is at each place (the falloff to the right, the fingers' shadows); the metal follows it
ratio = cv2.GaussianBlur(P.mean(-1), (0, 0), 9) / (cv2.GaussianBlur(clay.mean(-1), (0, 0), 9) + 1e-4)
ref = np.median(ratio[(sdf > 20) & (fingers < 0.01)])
light = np.clip(ratio / ref, 0.1, 1.6)
light = cv2.GaussianBlur(light, (0, 0), 3) ** 0.85
metal = metal * light[..., None]
# the skin's edge throws a thin shadow onto the metal (light from the upper left: it falls down and right)
skin_edge = 1 - panel_m
cast = np.zeros_like(skin_edge)
for k, wgt in ((2, 0.45), (4, 0.3), (7, 0.25)):
    cast += wgt * np.roll(np.roll(skin_edge, k, 0), int(k * 0.8), 1)
ao = np.exp(-np.clip(esdf, 0, None) / 10.0)
metal = metal * (1 - 0.5 * cast[..., None] * panel_m[..., None]) * (1 - 0.4 * ao[..., None])
metal = metal * (1 - 0.65 * np.exp(-np.clip(esdf, 0, None) / 1.3))[..., None]      # the gap the skin's edge sits in
# the lifted edge catches the light along its lip
metal = metal * (1 + 1.2 * lifted_edge.max() * np.exp(-((xx - lx) / 200.0) ** 2 - ((yy - ly) / 90.0) ** 2)[..., None]
                 * np.exp(-np.clip(esdf, 0, None) / 3.0)[..., None] * np.clip(-facing, 0, 1)[..., None])
# grade: the metal sits in a warm room next to skin, so its reflections take the photo's local colour; its blacks are the
# photo's warm blacks; it is as soft as the photo's lens and as grainy as its sensor
lum_m = metal.mean(-1, keepdims=True)
metal = lum_m + (metal - lum_m) * 0.4
warm = cv2.GaussianBlur(P, (0, 0), 45); warm = warm / (warm.mean(-1, keepdims=True) + 1e-5)
metal = metal * (1 + 0.38 * (warm - 1))
metal = np.power(np.clip(metal, 0, None) / 0.5, 1.08) * 0.5
metal = metal * 0.72                                    # a dull steel in a dim room: a little under the render's exposure
black = np.percentile(P[(sdf < -40) & (fingers < 0.01)].reshape(-1, 3), 1, axis=0).astype(np.float32)
metal = black * 0.8 + metal * (1 - black * 0.8)
metal = cv2.GaussianBlur(metal, (0, 0), 0.8)
grain = cv2.GaussianBlur(rng.standard_normal((H, W)).astype(np.float32), (0, 0), 0.8) * 0.045
cgrain = cv2.GaussianBlur(rng.standard_normal((H, W, 3)).astype(np.float32), (0, 0), 1.2) * 0.012
metal = metal * (1 + grain[..., None] + cgrain)

comp = skin * (1 - vis[..., None]) + metal * vis[..., None]
comp = comp * (1 - fingers[..., None]) + P * fingers[..., None]
img = srgb(comp)
Image.fromarray((img * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, 'home-light-raw.png'))
np.savez_compressed(os.path.join(OUT, 'masks.npz'), metal=vis.astype(np.float16), panel=panel_m.astype(np.float16),
                    fingers=fingers.astype(np.float16), crack=crack.astype(np.float16), sdf=sdf.astype(np.float16))
print('wrote', OUT)
