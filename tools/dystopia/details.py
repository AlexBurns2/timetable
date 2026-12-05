"""Dystopia, Home: the fine wear on the cheek panel, drawn flat in the photo's pixels (face.py reads it as a bump map seen
from the camera, so every line lands where it is drawn here).

  - scratches and scuffs across both plates, thickest towards the fingers (where the hand rubs);
  - a hex socket in every bolt;
  - one small engraved code on the jaw plate, under the split.
The metal's own surface is level 0.75 (FLUSH in face.py); what is cut in goes down to 0.25.

usage: python -I tools/dystopia/details.py <out detail.png>      (needs Pillow, NumPy and OpenCV; reads nothing)"""
import sys, os, site, math
sys.path.append(site.getusersitepackages()); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import layout as L

OUT = sys.argv[1]
FLUSH, LOW = 0.75, 0.25
SS = 2
img = Image.new('F', (L.W * SS, L.H * SS), FLUSH)
d = ImageDraw.Draw(img)
rng = np.random.default_rng(11)


def P(pts):
    return [(x * SS, y * SS) for x, y in pts]


# scratches: short straight or slightly bent strokes, mostly along the cheek, more of them where the fingers rest
bx = [p[0] for p in L.PANEL]; by = [p[1] for p in L.PANEL]
n = 0
while n < 380:
    x = rng.uniform(min(bx), min(max(bx), 2300)); y = rng.uniform(min(by), max(by))
    if not L.inside(L.PANEL, x, y):
        continue
    near = min(math.hypot(x - 1492, y - 2690), math.hypot(x - 2040, y - 2214))
    if rng.random() > 0.35 + 0.65 * math.exp(-near / 260):
        continue
    ang = rng.normal(-14, 9); ln = rng.gamma(2.0, 26)
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    bend = rng.normal(0, 0.15)
    pts = [(x + c * ln * t - s * bend * ln * t * t, y + s * ln * t + c * bend * ln * t * t) for t in np.linspace(-0.5, 0.5, 6)]
    d.line(P(pts), fill=FLUSH - rng.uniform(0.03, 0.14), width=max(1, int(rng.uniform(0.5, 1.2) * SS)))
    n += 1
# scuffs: soft dull patches
a = np.asarray(img, np.float32).copy()
for _ in range(60):
    x = rng.uniform(min(bx), 2200); y = rng.uniform(min(by), max(by))
    r = rng.uniform(10, 40)
    yy, xx = np.ogrid[-int(r * 2 * SS):int(r * 2 * SS), -int(r * 2 * SS):int(r * 2 * SS)]
    g = np.exp(-(xx ** 2 + yy ** 2) / (2 * (r * SS) ** 2)) * rng.uniform(0.02, 0.06)
    X0, Y0 = int(x * SS) - g.shape[1] // 2, int(y * SS) - g.shape[0] // 2
    a[Y0:Y0 + g.shape[0], X0:X0 + g.shape[1]] -= g * (rng.random(g.shape) > 0.3)
img = Image.fromarray(a); d = ImageDraw.Draw(img)

# hex sockets
for x, y in L.BOLTS:
    hexa = [(x + 9 * math.cos(math.radians(30 + 60 * k)), y + 9 * math.sin(math.radians(30 + 60 * k))) for k in range(6)]
    d.polygon(P(hexa), fill=LOW)

# one small engraved code on the jaw plate, along its lower edge
f = ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf', 17 * SS)
try:
    f.set_variation_by_name('SemiBold SemiCondensed')
except Exception:
    pass
t = Image.new('L', (420 * SS, 40 * SS), 0)
ImageDraw.Draw(t).text((4, 4), 'C-07  4418 / 2', font=f, fill=255)
t = t.rotate(11, resample=Image.BICUBIC, expand=True)
img.paste(LOW + 0.15, (int(1150 * SS), int(2600 * SS)), t)

a = np.asarray(img, np.float32)
a = cv2.resize(a, (L.W, L.H), interpolation=cv2.INTER_AREA)
a = cv2.GaussianBlur(a, (0, 0), 0.6)
Image.fromarray((np.clip(a, 0, 1) * 65535).astype(np.uint16)).save(OUT)
print('wrote', OUT, a.shape)
