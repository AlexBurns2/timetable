"""Cybergrunge: the writing hand's framings, its crops and its one-ink previews, from hand.py's render.

  py -I tools/grunge/hand_print.py <render folder> <out folder> [render's name]

The render folder holds hand.png (greyscale, 16 bit, 2400 x 1800), hand-mask.png (the hand and the pen, white on black)
and hand-spots.json (where its parts are in the picture); another camera's render is named as hand.py names it
(hand-write-b for hand-write-b.png and its mask and spots). hand.py builds a left hand; everything here is mirrored left
to right first (the picture, the mask and the spots), so what is written shows a right hand: the pen's point on the
left, the sleeve leaving to the right, the page's rows written left to right (HAND_MIRROR=0 keeps the render as it is).
Written to the out folder:

  hand-26x10.png, hand-3x1.png, hand-square.png, hand-2x5.png, hand-4x3.png
                                    the greyscale picture in each framing: the 2.6 : 1 and the 3 : 1 band across the
                                    whole width, the square (it can be cut to a circle: hand-square-circle.png shows
                                    it), the 2 : 5 strip of the fingers and the pen, and the whole frame
  hand-*-fade.png, hand-*-alpha.png the same, dying away to pure black before every edge (and as grey + alpha)
  hand-*-print-dark.png, -print-light.png
                                    printed in the theme's one red ink as a halftone, on the dark sheet and on the pale
                                    one (the bands and the whole frame 700 wide, the square 520, the strip 320)
  hand-plate-468.png                the 2.6 : 1 band as the page's plate would carry it: plate.py's own print, 468 wide,
                                    its screen's pitch 2.6
  crop-*.png                        100 % crops of every place hand-spots.json names
  crop-*-print-x3.png               the same places in the whole frame's dark print, enlarged three times

The halftone is eyeball_print.py's: a round-dot screen at 45 degrees, ink wherever the tone beats the screen, with a
pixel of softening. On the dark sheet the ink is the light; on the pale sheet the ink is the dark, and dies away with
the fade. Before the screen the picture gets what a plate gets: its shadows opened (HAND_GAMMA), an unsharp mask
(HAND_SHARP), and a ceiling on the ink (HAND_TOP) for all but the brightest light. numpy and Pillow only.
"""
import sys, os, json, math
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plate import print_plate

SRC, OUT = sys.argv[1], sys.argv[2]
STEM = sys.argv[3] if len(sys.argv) > 3 else 'hand'
os.makedirs(OUT, exist_ok=True)
INK = np.array([0xd2, 0x1c, 0x36], np.float32) / 255
DARK = np.array([0x0c, 0x0b, 0x0a], np.float32) / 255
PALE = np.array([0xe6, 0xe3, 0xc4], np.float32) / 255
PERIOD = 4.6                                               # the screen's pitch in a print 700 wide


def load(name):
    a = np.asarray(Image.open(os.path.join(SRC, name))).astype(np.float32)
    if a.ndim == 3: a = a[..., 0]
    return a / (65535.0 if a.max() > 255 else 255.0)


def save(a, name):
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, name))


def resize(a, w, h=None, how=Image.LANCZOS):
    h = h or round(w * a.shape[0] / a.shape[1])
    if a.ndim == 3: return np.stack([resize(a[..., c], w, h, how) for c in range(a.shape[2])], -1)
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


img = load(STEM + '.png'); mask = load(STEM + '-mask.png')
H, W = img.shape
if mask.shape != img.shape: mask = resize(mask, W, H)
spots = json.load(open(os.path.join(SRC, STEM + '-spots.json')))
K = W / 2400.0                                             # (a smaller test render: everything scales)
S = {k: (v[0], v[1]) for k, v in spots.items()}            # (the spots are already in this render's pixels)
if os.environ.get('HAND_MIRROR', '1') != '0':              # a right hand: mirrored left to right, its spots with it
    img = np.ascontiguousarray(img[:, ::-1]); mask = np.ascontiguousarray(mask[:, ::-1])
    S = {k: (W - 1 - x, y) for k, (x, y) in S.items()}
print('render %d x %d; black point %.4f, mean %.3f, 99.9th %.3f' % (W, H, float(np.percentile(img, 1)), float(img.mean()),
                                                                     float(np.percentile(img, 99.9))))

# ── the fade: full round the hand and the pen, gone before the frame's edge ──
small = resize(mask, W // 8, H // 8, Image.BOX)
near = resize(np.clip(blur(small, 26 * K) * 2.6, 0, 1), W, H, Image.BILINEAR)


def fade_for(x0, y0, x1, y1):
    """the fade inside a framing (a box of the render)"""
    h, w = y1 - y0, x1 - x0
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    edge = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))      # how far from the frame
    f = np.maximum(smooth(0.03, 0.55, near[y0:y1, x0:x1]), mask[y0:y1, x0:x1])
    return np.clip(f * smooth(8 * K, 120 * K, edge), 0, 1)


# ── the framings: each is placed by what must be in it ──
def box(cx, cy, w, h):
    w, h = int(round(min(w, W))), int(round(min(h, H)))
    x0 = int(round(min(max(cx - w / 2, 0), W - w))); y0 = int(round(min(max(cy - h / 2, 0), H - h)))
    return x0, y0, x0 + w, y0 + h


tip, knuckle, grip, wrist = S['pen-point'], S['knuckle'], S['pinch'], S['wrist']
sd = 1.0 if wrist[0] > tip[0] else -1.0                    # (the way from the pen's point to the wrist, across the picture)
mid_y = 0.5 * (tip[1] + 14 * K + min(knuckle[1], wrist[1]) - 60 * K)                # from over the knuckles to under the pen's point
FRAMES = {
    '26x10': box(W / 2, mid_y, W, W / 2.6),
    '3x1': box(W / 2, mid_y, W, W / 3.0),
    'square': box(0.5 * (tip[0] + wrist[0]) - sd * 40 * K, mid_y - 30 * K, 1300 * K, 1300 * K),
    '2x5': box(0.5 * (tip[0] + grip[0]) + sd * 150 * K, H / 2, H * 0.4, H),
    '4x3': (0, 0, W, H),
}
PRINT_W = {'26x10': 700, '3x1': 700, 'square': 520, '2x5': 320, '4x3': 700}
faded = {}
for name, (x0, y0, x1, y1) in FRAMES.items():
    g = img[y0:y1, x0:x1]; f = fade_for(x0, y0, x1, y1)
    save(g, 'hand-%s.png' % name)
    save(g * f, 'hand-%s-fade.png' % name)
    la = np.stack([np.clip(g, 0, 1), f], -1)
    Image.fromarray((la * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, 'hand-%s-alpha.png' % name))
    faded[name] = (g, f)
    print('  %-6s %4d x %4d at (%d, %d)' % (name, x1 - x0, y1 - y0, x0, y0))
g, f = faded['square']                                       # the square as a disc
yy, xx = np.mgrid[0:g.shape[0], 0:g.shape[1]].astype(np.float32)
rr = np.hypot(xx - g.shape[1] / 2, yy - g.shape[0] / 2) / (g.shape[0] / 2)
save(g * (1 - smooth(0.985, 1.0, rr)), 'hand-square-circle.png')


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


GAMMA = float(os.environ.get('HAND_GAMMA', 0.75))           # the press's tone curve (under 1 opens the shadows)
SHARP = float(os.environ.get('HAND_SHARP', 0.9))            # the plate maker's unsharp mask
TOP = float(os.environ.get('HAND_TOP', 0.83))               # the most ink anything but the brightest light gets
LO, HI = np.percentile(img, 0.5), np.percentile(img, 99.8)  # (one black and one white point for every framing)


def tone_of(g, px):
    """the picture's tones for the press: black point to the sheet, edges a little harder than the picture has them (so
    a seam or a tendon one dot wide still breaks the screen), and a curve that keeps solid ink for the brightest light"""
    t = np.clip((g - LO) / (HI - LO), 0, 1)
    t = np.clip(t + SHARP * (t - blur(t, 2.4 * px)), 0, 1)
    return TOP * t ** GAMMA + (1 - TOP) * smooth(0.86, 0.985, t)


def printed(g, f, w, period=PERIOD, sheet='dark', seed=3, scale=None):
    gs = resize(g, w); fs = np.clip(resize(f, w), 0, 1)
    rng = np.random.default_rng(seed)
    t = tone_of(gs, scale if scale is not None else w / 700.0)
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
    x0, y0, x1, y1 = FRAMES[name]
    for sheet in ('dark', 'light'):
        p = printed(g, f, PRINT_W[name], PERIOD, sheet, scale=PRINT_W[name] / 700.0 * W / (x1 - x0))
        prints[(name, sheet)] = p
        save(p, 'hand-%s-print-%s.png' % (name, sheet))

# the page's own plate: the 2.6 : 1 band, faded, through plate.py (a dark picture: lifted; its tone 0.6, as the eyeball's)
g, f = faded['26x10']
grey = Image.fromarray((np.clip(g * f, 0, 1) * 255 + 0.5).astype(np.uint8))
print_plate(grey, 468, 2.6, lifted=True, tone=0.6).save(os.path.join(OUT, 'hand-plate-468.png'))
print_plate(grey, 936, 2.6 * 1.5, lifted=True, tone=0.6).save(os.path.join(OUT, 'hand-plate-936.png'))    # (and for a dense display)

# ── the crops, at 100 % (and the same places in the whole frame's dark print, enlarged three times) ──
CROPS = {'pinch': (900, 760), 'channel': (640, 560), 'knuckle': (760, 640), 'fan': (900, 700), 'mound': (760, 640), 'cuff': (900, 760),
         'tag': (520, 420), 'pen-point': (760, 560), 'wrist': (760, 640)}
for key, (cx, cy) in S.items():
    cw, ch = CROPS.get(key, (640, 560)); cw, ch = int(cw * K), int(ch * K)
    x0 = int(round(min(max(cx - cw / 2, 0), W - cw))); y0 = int(round(min(max(cy - ch / 2, 0), H - ch)))
    save(img[y0:y0 + ch, x0:x0 + cw], 'crop-%s.png' % key)
    s = 700.0 / W
    p = prints[('4x3', 'dark')]
    px0, py0, px1, py1 = int(x0 * s), int(y0 * s), int(math.ceil((x0 + cw) * s)), int(math.ceil((y0 + ch) * s))
    c = (np.clip(p[py0:py1, px0:px1], 0, 1) * 255 + 0.5).astype(np.uint8)
    Image.fromarray(c).resize(((px1 - px0) * 3, (py1 - py0) * 3), Image.NEAREST).save(os.path.join(OUT, 'crop-%s-print-x3.png' % key))
print('written to', OUT)
