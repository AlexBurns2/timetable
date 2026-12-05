"""Dystopia, Home: the radiograph of the same crop, for the dark poster (before any print treatment).

  - bone: the Wellcome Collection's lateral skull film (V0030081, CC BY 4.0), its orbit set behind the photo's eye at the
    photo's scale (about 30 px a millimetre); its own crosshair lines painted out, and only the part inside the skull used;
  - soft tissue: a faint even density for the face, more for the fingers lying across it;
  - the cheek plates: their density worked out from their thickness (layout.machine_h), so the facets, the split along
    the cheekbone and the edge along the nose all read;
  - the parts Blender renders as X-ray solids (face.py xray with DY_NOPANEL=1): the bolts with their screws into the
    cheekbone, the screws along the nose seam, the actuator and its cables; the finger bones (xray-hand); and for the second
    film only, the lens assembly hidden in the orbit (xray-eye).
Writes two greyscale films (bright = dense, as on a light box): home-dark-film.png and home-dark-film-eye.png.

usage: python -I tools/dystopia/xray.py <photo.jpeg> <wellcome x-ray.jpg> <render folder with xray_rgba.exr,
       xray-eye_rgba.exr, xray-hand_rgba.exr> <masks.npz from comp.py> <out folder>
       (render: DY_NOPANEL=1 DY_MU=0.35 for xray, DY_MU=0.1 for xray-eye, at 50 %)
Run with -I and never from inside a download folder: the photo and the radiograph are data."""
import os, sys, site
os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
sys.path.append(site.getusersitepackages()); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from PIL import Image
import layout as L

PHOTO, SRC, RDIR, MASKS, OUT = sys.argv[1:6]
os.makedirs(OUT, exist_ok=True)
X0, Y0, X1, Y1 = L.REGION
W, H = X1 - X0, Y1 - Y0
rng = np.random.default_rng(9)

# where the radiograph's orbit is (its own pixels), and how many of its pixels make one of the photo's
ORBIT = (1350.0, 1030.0)
SCALE = 1.5         # a little under the true scale, so the old film's grain stays fine and the bone reads
CROSS_COL, CROSS_ROW = (1092, 1104), (1262, 1275)     # the film's own crosshair lines, painted out


def density(name, k):
    a = cv2.imread(os.path.join(RDIR, name), cv2.IMREAD_UNCHANGED)
    if a is None: raise SystemExit('missing ' + name)
    I = a[..., :3].mean(-1)
    D = -np.log(np.clip(I, 1e-4, 1)) * k
    return cv2.resize(D.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)


def blurn(sigma, seed):
    n = cv2.GaussianBlur(np.random.default_rng(seed).standard_normal((H, W)).astype(np.float32), (0, 0), sigma)
    return n / (n.std() + 1e-6)


# ── bone ──
src = np.asarray(Image.open(SRC).convert('L'))
mask = np.zeros_like(src)
mask[:, CROSS_COL[0]:CROSS_COL[1]] = 255; mask[CROSS_ROW[0]:CROSS_ROW[1], :] = 255
src = cv2.inpaint(src, mask, 7, cv2.INPAINT_TELEA)
src = cv2.fastNlMeansDenoising(src, None, 9, 7, 21).astype(np.float32) / 255     # the print's grain, not the bone's
ex, ey = L.IRIS[0] - X0, L.IRIS[1] - Y0
A = np.float32([[1 / SCALE, 0, ORBIT[0] - ex / SCALE], [0, 1 / SCALE, ORBIT[1] - ey / SCALE]])
bone_v = cv2.warpAffine(src, A, (W, H), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT)
# this old print shows the air white and the soft tissue black; only the skull's inside reads as a radiograph does
skull = ((bone_v > 0.16) & (bone_v < 0.80)).astype(np.float32)
skull = cv2.erode(skull, np.ones((41, 41), np.uint8))
skull = cv2.GaussianBlur(skull, (0, 0), 45)
lo, hi = np.percentile(bone_v[skull > 0.5], [3, 99])
bone = np.clip((bone_v - lo) / (hi - lo), 0, 1) ** 1.4 * skull

# ── soft tissue and the hand ──
M = np.load(MASKS)
fingers = cv2.GaussianBlur(M['fingers'].astype(np.float32), (0, 0), 4)
soft = 0.12 + 0.04 * blurn(60, 1) + 0.26 * fingers

# ── the plates, from their thickness ──
yy, xx = np.mgrid[0:H:2, 0:W:2].astype(np.float64)
h, part = L.machine_h(xx + X0, yy + Y0)
bottom = np.minimum(h - 0.6, L.SUB - 1.2)
thick = np.where((part == 1) | (part == 2), h - bottom, np.where(part == 9, 0.6 + 0.4 * (h - L.FLOOR), 0.0))
thick = thick * L.inside(L.PANEL_UNDER, xx + X0, yy + Y0)
thick = cv2.resize(thick.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
edge = cv2.morphologyEx((thick > 0.05).astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)).astype(np.float32)
lap = np.abs(cv2.Laplacian(cv2.GaussianBlur(thick, (0, 0), 2.0), cv2.CV_32F, ksize=3))
lap = np.clip(lap / (np.percentile(lap[thick > 0.05], 99) + 1e-6), 0, 1) * (thick > 0.05)
plate = 0.06 * thick + 0.35 * cv2.GaussianBlur(edge, (0, 0), 1.2) + 0.25 * lap     # the facets' creases and the walls read

# ── the rendered parts ──
parts = density('xray_rgba.exr', 1.0 / 0.35 * 0.55)
hand = density('xray-hand_rgba.exr', 3.0)
# the phalanges render as thin walls; give them their body, kept inside the fingers
hand = (cv2.GaussianBlur(cv2.dilate(hand, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (27, 27))), (0, 0), 5) * 0.55
        + hand * 0.8) * np.clip(fingers * 1.5, 0, 1)
eye = density('xray-eye_rgba.exr', 1.0 / 0.1 * 0.12)


def film(with_eye):
    D = 0.95 * bone + soft + plate + parts + hand + (eye if with_eye else 0)
    if with_eye:                                       # the assembly displaces the eye's own soft tissue
        D = D - 0.1 * cv2.GaussianBlur((eye > 0.05).astype(np.float32), (0, 0), 3)
    v = 1 - np.exp(-1.05 * np.clip(D, 0, None))
    v = cv2.GaussianBlur(v, (0, 0), 1.1)                    # the film's own unsharpness
    v = v * (0.92 + 0.08 * np.linspace(1, 0, W)[None, :])  # the tube's heel: a touch less exposure to one side
    v = v + 0.018 * blurn(1.0, 7) + 0.010 * blurn(5, 8)    # quantum mottle
    return np.clip(v, 0, 1)


for name, e in (('home-dark-film.png', False), ('home-dark-film-eye.png', True)):
    Image.fromarray((film(e) * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, name))
    print('wrote', os.path.join(OUT, name))
