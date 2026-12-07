"""Cybergrunge, Home: the eyeball's framings, its crops and its one-ink previews, from eyeball.py's render.

  py -I tools/grunge/eyeball_print.py <render folder> <out folder>

The render folder holds eyeball.png (greyscale, 16 bit, 2400 x 1800), eyeball-mask.png (the eye and its cables, white on
black) and eyeball-spots.json (where its parts are in the picture). Written to the out folder:

  eyeball-4x3.png, eyeball-2x1.png              the greyscale picture, 2400 wide, in both framings
  eyeball-4x3-fade.png, eyeball-2x1-fade.png    the same, dying away to pure black before every edge
  eyeball-4x3-alpha.png, eyeball-2x1-alpha.png  the same again as grey + alpha (the alpha is the fade)
  eyeball-4x3-700.png, eyeball-2x1-700.png      the faded picture at 700 wide
  eyeball-*-print-dark.png, -print-light.png    700 wide, printed in the theme's one red ink as a halftone, on the dark
                                                sheet and on the pale one
  eyeball-*-print-dark-1400.png                 the dark print at twice the size, its screen half as coarse again
  crop-*.png                                    100 % crops of the lens, the light ring, a seam with its screws, the
                                                tag, the cable collar, the cable pile, the access cover and where the
                                                eye meets the bench
  crop-*-print-x3.png                           the same places in the 4:3 dark print, enlarged three times

The halftone is the plates' own: a round-dot screen at 45 degrees, ink wherever the tone beats the screen, with a pixel
of softening (worked out at three times the size and brought down, so the dots are smooth). On the dark sheet the ink
is the light: the picture's lights print as dots that grow until they join, and its darks are left as sheet. On the pale
sheet it is the other way about, and the ink dies away with the fade, so the bench does not print as a red rectangle.
Before the screen the picture gets what a plate gets: its shadows opened (EYE_GAMMA), an unsharp mask (EYE_SHARP), and
a ceiling on the ink (EYE_TOP) for everything but the lit ring, which alone prints solid. numpy and Pillow only.
"""
import sys, os, json, math
import numpy as np
from PIL import Image

SRC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
INK = np.array([0xd2, 0x1c, 0x36], np.float32) / 255
DARK = np.array([0x0c, 0x0b, 0x0a], np.float32) / 255
PALE = np.array([0xe6, 0xe3, 0xc4], np.float32) / 255
PERIOD = 4.6                                               # the screen's pitch at the size it is printed (700 wide)


def load(name):
    im = Image.open(os.path.join(SRC, name))
    a = np.asarray(im).astype(np.float32)
    if a.ndim == 3: a = a[..., 0]
    return a / (65535.0 if a.max() > 255 else 255.0)


def save(a, name):
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, name))


def resize(a, w, h=None, how=Image.LANCZOS):
    h = h or round(w * a.shape[0] / a.shape[1])
    if a.ndim == 3:
        return np.stack([resize(a[..., c], w, h, how) for c in range(a.shape[2])], -1)
    return np.asarray(Image.fromarray(a.astype(np.float32)).resize((w, h), how))


def blur(a, sigma):
    """a Gaussian blur (in the frequency domain, on a mirrored copy so the edges do not wrap)"""
    h, w = a.shape
    b = np.pad(a, ((0, h), (0, w)), mode='symmetric')
    fy = np.fft.fftfreq(2 * h)[:, None]; fx = np.fft.rfftfreq(2 * w)[None, :]
    g = np.exp(-2 * (np.pi * sigma) ** 2 * (fy ** 2 + fx ** 2))
    return np.fft.irfft2(np.fft.rfft2(b) * g, s=b.shape)[:h, :w].astype(np.float32)


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


img = load('eyeball.png')
mask = load('eyeball-mask.png')
H, W = img.shape
if mask.shape != img.shape: mask = resize(mask, W, H)
spots = json.load(open(os.path.join(SRC, 'eyeball-spots.json')))
K = W / 2400.0                                             # (a smaller test render: everything scales)
print('render %d x %d; black point %.4f, mean %.3f, 99.9th %.3f' % (W, H, float(np.percentile(img, 1)), float(img.mean()),
                                                                     float(np.percentile(img, 99.9))))

# ── the fade: full round the eye and its cables, gone before the frame's edge ──
small = resize(mask, W // 8, H // 8, Image.BOX)
near = resize(np.clip(blur(small, 24 * K) * 2.6, 0, 1), W, H, Image.BILINEAR)


def fade_for(y0, y1, x0=0, x1=None, reach=130):
    """the fade inside a framing (rows y0 to y1, columns x0 to x1 of the render); reach: how far in from the frame's
    edge it has come back to full"""
    x1 = W if x1 is None else x1
    h, w = y1 - y0, x1 - x0
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    edge = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))      # how far from the frame
    f = np.maximum(smooth(0.03, 0.55, near[y0:y1, x0:x1]), mask[y0:y1, x0:x1])
    return np.clip(f * smooth(8 * K, reach * K, edge), 0, 1)


# ── the framings ──
cy = spots['centre'][1] * K
y2 = int(round(min(max(cy - 15 * K - 600 * K, 0), H - 1200 * K)))     # (the eye a little below the middle: room over it)
FRAMES = {'4x3': (0, H), '2x1': (y2, y2 + int(round(1200 * K)))}
# the band on Home (2.6 : 1), as tight as the eye allows: from just over the sphere to just under the bench's contact,
# the cables running out at the right; its fade comes back to full sooner, or the sphere's top would go with it
ys_ = np.nonzero(mask.max(1) > 0.5)[0]
t26 = int(ys_.min() - 14 * K); b26 = int(round(spots['contact'][1] * K + 26 * K))
w26 = int(round((b26 - t26) * 2.6)); x26 = max(0, W - w26)
FRAMES['26x10'] = (t26, b26, x26, x26 + w26)
faded = {}
for name, fr in FRAMES.items():
    y0, y1 = fr[:2]; x0, x1 = fr[2:] if len(fr) > 2 else (0, W)
    g = img[y0:y1, x0:x1]; f = fade_for(y0, y1, x0, x1, 40 if len(fr) > 2 else 130)
    print('  %-5s %d x %d at (%d, %d)' % (name, x1 - x0, y1 - y0, x0, y0))
    save(g, 'eyeball-%s.png' % name)
    save(g * f, 'eyeball-%s-fade.png' % name)
    la = np.stack([np.clip(g, 0, 1), f], -1)
    Image.fromarray((la * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, 'eyeball-%s-alpha.png' % name))
    faded[name] = (g, f)
    save(resize(g * f, 700), 'eyeball-%s-700.png' % name)


# ── the print ──
def spot_dot(h, w, period, angle):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    a = math.radians(angle)
    u = (x * math.cos(a) + y * math.sin(a)) / period; v = (-x * math.sin(a) + y * math.cos(a)) / period
    return 0.5 - 0.25 * (np.cos(2 * np.pi * u) + np.cos(2 * np.pi * v))


def halftone(cov, period, ss=3):
    """ink where the coverage beats the screen (a pixel of softening), worked out ss times too big and brought down"""
    h, w = cov.shape
    big = resize(cov, w * ss, h * ss, Image.BICUBIC)
    p = period * ss
    k = np.clip((big - spot_dot(h * ss, w * ss, p, 45.0)) / (2.2 / p) + 0.5, 0, 1)
    return resize(k, w, h, Image.BOX)


GAMMA = float(os.environ.get('EYE_GAMMA', 0.75))            # the press's tone curve (under 1 opens the shadows)
SHARP = float(os.environ.get('EYE_SHARP', 0.9))            # the plate maker's unsharp mask
TOP = float(os.environ.get('EYE_TOP', 0.83))               # the most ink anything but the lit ring gets


def tone_of(g, px):
    """the picture's tones for the press: black point to the sheet, edges a little harder than the picture has them (so
    a seam or a cable one dot wide still breaks the screen), and a curve that keeps solid ink for the lit ring alone:
    everything else stops at TOP, so the ring is the one place the dots close up"""
    lo, hi = np.percentile(g, 0.5), np.percentile(g, 99.8)
    t = np.clip((g - lo) / (hi - lo), 0, 1)
    t = np.clip(t + SHARP * (t - blur(t, 2.4 * px)), 0, 1)
    return TOP * t ** GAMMA + (1 - TOP) * smooth(0.86, 0.985, t)


def printed(g, f, w=700, period=PERIOD, sheet='dark', seed=3):
    gs = resize(g, w); fs = np.clip(resize(f, w), 0, 1)
    rng = np.random.default_rng(seed)
    t = tone_of(gs, w / 700.0)
    t = np.clip(t + blur(rng.standard_normal(t.shape).astype(np.float32), 0.8) * 0.035, 0, 1)   # the plate's own grain
    if sheet == 'dark':
        cov = np.clip((t * fs - 0.05) / 0.95, 0, 1)         # the ink is the light
        k = halftone(cov, period)
        return DARK[None, None] * (1 - k[..., None]) + INK[None, None] * k[..., None]
    cov = np.clip(((1 - t) - 0.03) / 0.92, 0, 1) * fs        # the ink is the dark, and it dies away with the fade
    k = halftone(cov, period)
    return PALE[None, None] * (1 - k[..., None]) + INK[None, None] * k[..., None]


prints = {}
for name, (g, f) in faded.items():
    for sheet in ('dark', 'light'):
        p = printed(g, f, 700, PERIOD, sheet)
        prints[(name, sheet)] = p
        save(p, 'eyeball-%s-print-%s.png' % (name, sheet))
    # and at twice the size (a sharper screen for a dense display: the same picture, the dots half as coarse on screen)
    save(printed(g, f, 1400, PERIOD * 1.5, 'dark'), 'eyeball-%s-print-dark-1400.png' % name)

# ── the crops, at 100 % (and the same places in the 4:3 print, enlarged three times so the dots can be judged) ──
CROPS = {'lens': (700, 700, 'lens'), 'ring': (620, 620, 'ring'), 'seam': (560, 560, 'seam'), 'tag': (640, 480, 'tag'),
         'collar': (760, 640, 'collar'), 'pile': (1100, 640, 'pile'), 'cover': (480, 420, 'cover'),
         'contact': (900, 420, 'contact')}
for name, (cw, ch, key) in CROPS.items():
    cx, cy_ = spots[key][0] * K, spots[key][1] * K
    cw, ch = int(cw * K), int(ch * K)
    x0 = int(round(min(max(cx - cw / 2, 0), W - cw))); y0 = int(round(min(max(cy_ - ch / 2, 0), H - ch)))
    save(img[y0:y0 + ch, x0:x0 + cw], 'crop-%s.png' % name)
    s = 700.0 / W
    p = prints[('4x3', 'dark')]
    px0, py0, px1, py1 = int(x0 * s), int(y0 * s), int(math.ceil((x0 + cw) * s)), int(math.ceil((y0 + ch) * s))
    c = p[py0:py1, px0:px1]
    c = np.asarray(Image.fromarray((np.clip(c, 0, 1) * 255 + 0.5).astype(np.uint8)).resize(((px1 - px0) * 3, (py1 - py0) * 3), Image.NEAREST))
    Image.fromarray(c).save(os.path.join(OUT, 'crop-%s-print-x3.png' % name))
print('written to', OUT)
