"""Dystopia, Home: the posters, from the raw composites.

  light  a sheet printed in two inks on bone paper: the photo in a coarse black dot screen, finer round the seam and the
         fingers so the pores hold; the machine in a rigid cyan line screen; the plates a little out of register; photocopy
         grain, crushed shadows. Also the same sheet in one ink (navy on grey bone), folded, scuffed and worn at the edges,
         the band (1920 wide) and a side-by-side of the two sheets.
  dark   the radiograph (from xray.py) as a film: cold cyan and slate on black, same layout and furniture, with and
         without the hidden eye, and its band.

All the words on the sheet are the page name and invented technical codes. The QR code goes to the site's own home page
and nowhere else.

usage: python -I tools/dystopia/poster.py light <home-light-raw.png> <masks.npz> <fonts folder> <out folder>
       python -I tools/dystopia/poster.py light <home-light-raw3.png> - <fonts folder> <out folder> --one-screen --suffix 3
         (round 3: the merged picture in ONE dot screen and ONE ink; the second ink only in the furniture)
       python -I tools/dystopia/poster.py dark <film.png> <film-eye.png> <fonts folder> <out folder>
<fonts folder> holds SixCaps-Regular.ttf and Anton-Regular.ttf (Google Fonts, OFL); Bahnschrift and Consolas come from
Windows. Run with -I and never from inside a download folder."""
import os, sys, site, math
sys.path.append(site.getusersitepackages()); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import segno
import layout as L

MODE = sys.argv[1]
W, H = 2400, 3000
BAND = (150, 250, 2250, 1400)              # where the picture sits on the sheet
CROP = (300, 840, 2600, 2100)               # the part of the composite (region pixels) the band shows
S = (BAND[2] - BAND[0]) / (CROP[2] - CROP[0])
QR_URL = 'https://www.mscunofficial.com/'
X0, Y0 = L.REGION[:2]
rng = np.random.default_rng(11)


def font(name, size, var=None):
    f = ImageFont.truetype(name, size)
    if var:
        f.set_variation_by_name(var)
    return f


def fonts(fdir):
    return dict(six=os.path.join(fdir, 'SixCaps-Regular.ttf'), anton=os.path.join(fdir, 'Anton-Regular.ttf'),
                bahn='C:/Windows/Fonts/bahnschrift.ttf', mono='C:/Windows/Fonts/consola.ttf')


def to_band(img, box, size, interp=cv2.INTER_AREA):
    """a region-pixel crop of img, resized to size (w, h)"""
    x0, y0, x1, y1 = box
    return cv2.resize(img[y0:y1, x0:x1], size, interpolation=interp)


def poster_xy(x, y):
    """photo pixels to sheet pixels"""
    return (BAND[0] + (x - X0 - CROP[0]) * S, BAND[1] + (y - Y0 - CROP[1]) * S)


# ── screens ──
def spot_dot(h, w, period, angle, ox=0.0, oy=0.0):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    a = math.radians(angle); x = x + ox; y = y + oy
    u = (x * math.cos(a) + y * math.sin(a)) / period; v = (-x * math.sin(a) + y * math.cos(a)) / period
    return 0.5 - 0.25 * (np.cos(2 * np.pi * u) + np.cos(2 * np.pi * v))


def spot_line(h, w, period, angle, phase=0.0):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    a = math.radians(angle)
    u = (x * math.cos(a) + y * math.sin(a)) / period + phase
    return 0.5 - 0.5 * np.cos(2 * np.pi * u)


def ht(cov, spot, period):
    """ink where the coverage beats the screen, with a pixel of anti-aliasing"""
    return np.clip((cov - spot) / (2.2 / period) + 0.5, 0, 1).astype(np.float32)


def noise(h, w, sigma, seed):
    r = np.random.default_rng(seed)
    n = cv2.GaussianBlur(r.standard_normal((h, w)).astype(np.float32), (0, 0), sigma)
    return n / (n.std() + 1e-6)


# ── furniture, drawn as ink coverage (one L image per ink) ──
class Sheet:
    def __init__(self, w, h, inks):
        self.w, self.h = w, h
        self.layers = {k: Image.new('L', (w, h), 0) for k in inks}
        self.d = {k: ImageDraw.Draw(v) for k, v in self.layers.items()}

    def cov(self, ink):
        return np.asarray(self.layers[ink], np.float32) / 255


def reg_target(d, cx, cy, r, width=3):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=255, width=width)
    d.ellipse((cx - r * 0.55, cy - r * 0.55, cx + r * 0.55, cy + r * 0.55), outline=255, width=width)
    d.line((cx - r * 1.45, cy, cx + r * 1.45, cy), fill=255, width=width)
    d.line((cx, cy - r * 1.45, cx, cy + r * 1.45), fill=255, width=width)
    d.pieslice((cx - r * 0.55, cy - r * 0.55, cx + r * 0.55, cy + r * 0.55), 0, 90, fill=255)
    d.pieslice((cx - r * 0.55, cy - r * 0.55, cx + r * 0.55, cy + r * 0.55), 180, 270, fill=255)


def crop_marks(d, box, gap=24, ln=60, width=3):
    x0, y0, x1, y1 = box
    for (x, y, sx, sy) in ((x0, y0, -1, -1), (x1, y0, 1, -1), (x0, y1, -1, 1), (x1, y1, 1, 1)):
        d.line((x + sx * gap, y, x + sx * (gap + ln), y), fill=255, width=width)
        d.line((x, y + sy * gap, x, y + sy * (gap + ln)), fill=255, width=width)


def seal(d, cx, cy, r):
    """an invented classification seal: rings, a scale, codes round the rim, plain geometry inside"""
    for rr, wd in ((r, 6), (r - 14, 2), (r * 0.70, 3), (r * 0.66, 2)):
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=255, width=wd)
    for k in range(120):
        a = 2 * math.pi * k / 120; l0 = r * 0.70 + 4; l1 = l0 + (16 if k % 10 == 0 else 8)
        d.line((cx + math.cos(a) * l0, cy + math.sin(a) * l0, cx + math.cos(a) * l1, cy + math.sin(a) * l1), fill=255,
               width=3 if k % 10 == 0 else 2)
    # inside: a heptagon, a square turned in it, a small solid triangle and a bar code of rules
    pts = [(cx + math.cos(-math.pi / 2 + 2 * math.pi * k / 7) * r * 0.55, cy + math.sin(-math.pi / 2 + 2 * math.pi * k / 7) * r * 0.55)
           for k in range(7)]
    d.polygon(pts, outline=255, width=4)
    q = r * 0.30
    d.polygon([(cx, cy - q), (cx + q, cy), (cx, cy + q), (cx - q, cy)], outline=255, width=4)
    t = r * 0.12
    d.polygon([(cx - t, cy + t * 0.6), (cx + t, cy + t * 0.6), (cx, cy - t * 1.1)], fill=255)
    for k in range(9):
        x = cx - r * 0.22 + k * r * 0.055
        d.rectangle((x, cy + r * 0.36, x + (5 if k % 3 else 10), cy + r * 0.47), fill=255)


def paste_text_ring(layer, cx, cy, r, fnt, text):
    n = len(text)
    for i, ch in enumerate(text):
        a = -math.pi / 2 + 2 * math.pi * i / n
        im = Image.new('L', (70, 70), 0); ImageDraw.Draw(im).text((35, 35), ch, font=fnt, fill=255, anchor='mm')
        im = im.rotate(-math.degrees(a) - 90, resample=Image.BICUBIC)
        x, y = cx + math.cos(a) * r, cy + math.sin(a) * r
        layer.paste(255, (int(round(x - 35)), int(round(y - 35))), im)


def qr(d, x, y, size):
    q = segno.make(QR_URL, error='m')
    m = [list(row) for row in q.matrix]
    n = len(m); cell = size / (n + 0)
    for j, row in enumerate(m):
        for i, v in enumerate(row):
            if v:
                d.rectangle((x + i * cell, y + j * cell, x + (i + 1) * cell - 0.5, y + (j + 1) * cell - 0.5), fill=255)
    return n


def small_print(seed, lines, width):
    """dense invented technical codes"""
    r = np.random.default_rng(seed)
    al = 'ABCDEFHKLMNPRTVXZ'
    out = []
    for _ in range(lines):
        toks = []
        while sum(len(t) + 1 for t in toks) < width:
            k = r.integers(0, 6)
            if k == 0: toks.append(f'{al[r.integers(len(al))]}{al[r.integers(len(al))]}-{r.integers(10, 99)}')
            elif k == 1: toks.append(f'{r.integers(100, 999)}.{r.integers(0, 9)}')
            elif k == 2: toks.append(f'{al[r.integers(len(al))]}{r.integers(1, 9)}/{r.integers(10, 99)}')
            elif k == 3: toks.append(f'{r.integers(0, 99):02d}:{r.integers(0, 99):02d}')
            elif k == 4: toks.append(f'{al[r.integers(len(al))]}{al[r.integers(len(al))]}{al[r.integers(len(al))]}')
            else: toks.append(f'{r.integers(1, 9)}{al[r.integers(len(al))]}{r.integers(0, 9)}')
        out.append(' '.join(toks)[:width])
    return out


def furniture(sheet, F, key, second, band=BAND, eye=True, film=False):
    """everything round the picture; key and second are the two inks' names (the same one for a one-ink sheet)"""
    dk, d2 = sheet.d[key], sheet.d[second]
    w, h = sheet.w, sheet.h
    mono = font(F['mono'], 30); mono_s = font(F['mono'], 24); bahn = font(F['bahn'], 34, 'Bold Condensed')
    bahn_l = font(F['bahn'], 64, 'Bold Condensed')
    # crop marks, registration targets (in both inks, so a slip of the plates shows), colour bars
    crop_marks(dk, (90, 90, w - 90, h - 90))
    for cx, cy in ((w / 2, 45), (w / 2, h - 45), (45, h / 2), (w - 45, h / 2)):
        reg_target(dk, cx, cy, 20, 2)
        if second != key:
            reg_target(d2, cx, cy, 20, 2)
    bx = w - 150 - 12 * 44
    for i, v in enumerate((255, 204, 153, 102, 51)):
        dk.rectangle((bx + i * 44, h - 72, bx + i * 44 + 40, h - 32), fill=v)
        d2.rectangle((bx + (i + 6) * 44, h - 72, bx + (i + 6) * 44 + 40, h - 32), fill=v)
    dk.rectangle((bx + 11 * 44, h - 72, bx + 11 * 44 + 40, h - 32), fill=255)
    d2.rectangle((bx + 11 * 44, h - 72, bx + 11 * 44 + 40, h - 32), fill=255)
    dk.text((150, h - 52), 'PL K/C 01-02   RUN 0418/2000   STK BN-210/90   ISS 06.12.26   SCR K45-32L C15-40L',
            font=mono_s, fill=255, anchor='lm')
    # header: codes and a heavy rule
    dk.text((150, 175), 'DY-H 01', font=bahn_l, fill=255, anchor='ls')
    dk.text((470, 172), 'REF 7/0418   SER 00217   CLS K-7   LOT 4418-2   MAT BN-210', font=mono, fill=255, anchor='ls')
    dk.text((w - 150, 172), '01/07', font=bahn_l, fill=255, anchor='rs')
    dk.rectangle((150, 196, w - 150, 212), fill=255)
    d2.rectangle((150, 222, 900, 228), fill=255)
    # the picture's frame, and a scale along its foot
    x0, y0, x1, y1 = band
    dk.rectangle((x0 - 2, y0 - 2, x1 + 2, y1 + 2), outline=255, width=3)
    for k, x in enumerate(np.arange(x0, x1 + 1, 21)):
        ln = 26 if k % 10 == 0 else (16 if k % 5 == 0 else 9)
        dk.line((x, y1 + 8, x, y1 + 8 + ln), fill=255, width=2)
        if k % 10 == 0:
            dk.text((x + 4, y1 + 46), f'{k // 10:02d}', font=mono_s, fill=255, anchor='lt')
    for k, y in enumerate(np.arange(y0, y1 + 1, 21)):
        ln = 26 if k % 10 == 0 else (16 if k % 5 == 0 else 9)
        dk.line((x0 - 8, y, x0 - 8 - ln, y), fill=255, width=2)
    # the reticle over the eye: a registration mark, in the second ink, a little off the black one
    if eye:
        ex, ey = poster_xy(L.IRIS[0], L.IRIS[1]); ex += band[0] - BAND[0]; ey += band[1] - BAND[1]
        for dd, ox, oy, r0 in ((d2, 0, 0, 1.0), (dk, -7, 5, 1.0)) if second != key else ((dk, 0, 0, 1.0),):
            cx, cy = ex + ox, ey + oy; r = 205 * r0
            dd.ellipse((cx - r, cy - r, cx + r, cy + r), outline=255, width=4)
            dd.ellipse((cx - r * 0.24, cy - r * 0.24, cx + r * 0.24, cy + r * 0.24), outline=255, width=3)
            for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                dd.line((cx + sx * r * 0.36, cy + sy * r * 0.36, cx + sx * r * 1.35, cy + sy * r * 1.35), fill=255, width=4)
            for k in range(36):
                a = 2 * math.pi * k / 36; l0 = r; l1 = r + (22 if k % 9 == 0 else 10)
                dd.line((cx + math.cos(a) * l0, cy + math.sin(a) * l0, cx + math.cos(a) * l1, cy + math.sin(a) * l1),
                        fill=255, width=3)
            if dd is d2 or second == key:
                dd.text((cx + r * 0.72, cy - r * 0.78), 'R-01', font=mono, fill=255, anchor='lm')


def home_block(sheet, F, ink, box):
    """HOME, as big as the box allows, in Six Caps, letter-spaced to the box's width"""
    x0, y0, x1, y1 = box
    six = ImageFont.truetype(F['six'], 100)
    bb = six.getbbox('H'); hh = bb[3] - bb[1]
    size = int(100 * (y1 - y0) / hh)
    six = ImageFont.truetype(F['six'], size)
    widths = [six.getbbox(c)[2] - six.getbbox(c)[0] for c in 'HOME']
    if sum(widths) + 3 * 0.03 * size > x1 - x0:               # too wide for the box: as big as its width allows
        size = int(size * (x1 - x0) / (sum(widths) + 3 * 0.03 * size))
        six = ImageFont.truetype(F['six'], size)
        widths = [six.getbbox(c)[2] - six.getbbox(c)[0] for c in 'HOME']
    gap = (x1 - x0 - sum(widths)) / 3
    x = x0
    for c, wd in zip('HOME', widths):
        bb = six.getbbox(c)
        sheet.d[ink].text((x - bb[0], y0 - bb[1]), c, font=six, fill=255)
        x += wd + gap


def column(sheet, F, key, second, x0, y0, x1, y1, seed):
    """the right-hand column: the seal, the QR code, the specifications and a block of dense codes"""
    dk, d2 = sheet.d[key], sheet.d[second]
    mono = font(F['mono'], 26); mono_s = font(F['mono'], 19); bahn = font(F['bahn'], 40, 'Bold Condensed')
    cw = x1 - x0
    r = cw * 0.36; cx = x0 + cw / 2; cy = y0 + r + 6
    seal(dk, cx, cy, r)
    paste_text_ring(sheet.layers[key], cx, cy, r * 0.85, font(F['mono'], 24), 'CLS-7 0418 K/C 06.12 DY-H 217 ' * 1)
    d2.ellipse((cx - r * 0.12 + 5, cy - r * 0.12 - 4, cx + r * 0.12 + 5, cy + r * 0.12 - 4), outline=255, width=4)
    y = cy + r + 40
    dk.rectangle((x0, y, x1, y + 8), fill=255); y += 30
    spec = [('REF', 'DY-07/H'), ('SCR', 'K 45 32L / C 15 40L'), ('DOT', 'EU 0.55'), ('DNS', 'K 1.62 C 1.31'),
            ('TAC', '210'), ('REG', '+-0.10'), ('LOT', '4418-2'), ('MAT', 'BN 210/90'), ('CHK', '07 12 33')]
    for k, v in spec:
        dk.text((x0, y), k, font=bahn, fill=255, anchor='lt'); dk.text((x0 + 110, y + 6), v, font=mono, fill=255, anchor='lt')
        y += 38
    y += 40
    qs = cw * 0.5
    n = qr(dk, x0, y, qs)
    qbox = (x0, y, qs, n)
    dk.text((x0 + qs + 40, y + 4), 'QR-01', font=bahn, fill=255, anchor='lt')
    for i, t in enumerate(small_print(seed + 1, 7, 13)):
        dk.text((x0 + qs + 40, y + 58 + i * 26), t, font=mono_s, fill=255, anchor='lt')
    y += qs + 44
    for i, t in enumerate(small_print(seed, max(int((y1 - y) / 24), 0), 44)):
        dk.text((x0, y + i * 24), t, font=mono_s, fill=255, anchor='lt')
    return qbox


def footer_codes(sheet, F, key, box, seed):
    x0, y0, x1, y1 = box
    mono_s = font(F['mono'], 19)
    for i, t in enumerate(small_print(seed, max(int((y1 - y0) / 24), 1), int((x1 - x0) / 10.6))):
        sheet.d[key].text((x0, y0 + i * 24), t, font=mono_s, fill=255, anchor='lt')


# ── paper and inks ──
def paper(h, w, base, seed, mottle=0.025, fibre=0.02):
    m = noise(h, w, 60, seed) * mottle + noise(h, w, 9, seed + 1) * mottle * 0.4 + noise(h, w, 0.8, seed + 2) * fibre
    p = np.asarray(base, np.float32)[None, None] / 255 * (1 + m[..., None])
    return np.clip(p, 0, 1)


def print_inks(pap, layers):
    """overprint: each ink filters the light the paper sends back"""
    out = pap.copy()
    for cov, ink in layers:
        ink = np.asarray(ink, np.float32) / 255
        out = out * (1 - cov[..., None] * (1 - ink[None, None]))
    return out


def save(img, path):
    Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)).save(path)
    print('wrote', path)


# ── the light sheet ──
ONE_SCREEN = '--one-screen' in sys.argv
SUFFIX = sys.argv[sys.argv.index('--suffix') + 1] if '--suffix' in sys.argv else ''
ONE_PERIOD = 6.0


def one_screen_layer(raw, box, size, seed=3):
    """round 3: the merged picture through one dot screen in one ink, so nothing in the print sets the edit apart"""
    w, h = size
    img = to_band(raw, box, size)
    lum = img @ np.array([0.30, 0.59, 0.11], np.float32)
    lum = lum + noise(h, w, 0.9, seed) * 0.03 + noise(h, w, 6, seed + 1) * 0.02
    lo, hi = np.percentile(lum, [0.5, 99.7])
    tone = np.clip((lum - lo) / (hi - lo), 0, 1) ** 0.72
    cov = np.clip((1 - tone - 0.04) / 0.84, 0, 1)
    k = ht(cov, spot_dot(h, w, ONE_PERIOD, 45), ONE_PERIOD)
    r = np.random.default_rng(seed + 7)
    k = np.clip(k + (r.random((h, w)) < 0.0012) * 0.8 * (1 - k), 0, 1)
    drop = cv2.dilate((r.random((h, w)) < 0.0009).astype(np.uint8), np.ones((2, 2), np.uint8)).astype(np.float32)
    return k * (1 - 0.85 * drop), np.zeros((h, w), np.float32)


def light_layers(raw, M, box, size, seed=3, coarse=9.0, fine=4.2):
    if ONE_SCREEN:
        return one_screen_layer(raw, box, size, seed)
    """the picture's two inks: black dots for the photo (fine round the seam and the fingers), cyan lines for the machine"""
    w, h = size
    img = to_band(raw, box, size)
    lum = img @ np.array([0.30, 0.59, 0.11], np.float32)
    metal = np.clip(to_band(M['metal'].astype(np.float32), box, size, cv2.INTER_LINEAR), 0, 1)
    sdf = to_band(M['sdf'].astype(np.float32), box, size, cv2.INTER_LINEAR) * size[0] / (box[2] - box[0])
    fing = np.clip(to_band(M['fingers'].astype(np.float32), box, size, cv2.INTER_LINEAR), 0, 1)
    sc = size[0] / (box[2] - box[0])
    # photocopy grain and crushed shadows
    lum = lum + noise(h, w, 0.9, seed) * 0.035 + noise(h, w, 6, seed + 1) * 0.02
    skin = metal < 0.5
    lo, hi = np.percentile(lum[skin], [0.5, 99.7])
    tone = np.clip((lum - lo) / (hi - lo), 0, 1) ** 0.72          # the low-key photo opened up for paper
    cov_k = np.clip((1 - tone - 0.04) / 0.84, 0, 1)                 # and its shadows crushed
    # a finer dot where the seam is and where the fingers touch it
    near = np.clip(1 - (np.abs(sdf) - 50 * sc) / (70 * sc), 0, 1)
    fz = cv2.dilate(fing, np.ones((5, 5), np.uint8)) * np.clip(1 - (np.abs(sdf) - 120 * sc) / (160 * sc), 0, 1)
    fine_m = cv2.GaussianBlur(np.maximum(near, fz), (0, 0), 6)
    k_coarse = ht(cov_k, spot_dot(h, w, coarse, 45), coarse)
    k_fine = ht(cov_k, spot_dot(h, w, fine, 45), fine)
    k = k_fine * fine_m + k_coarse * (1 - fine_m)
    # the machine: its own tone, stretched, in cyan lines; its deepest shadows in black lines between them
    sel = metal > 0.5
    m8 = (np.clip(img.mean(-1), 0, 1) * 255).astype(np.uint8)
    m8 = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8)).apply(m8).astype(np.float32) / 255
    lo, hi = np.percentile(m8[sel], [2, 98]) if sel.any() else (0, 1)
    ln = np.clip((m8 - lo) / (hi - lo + 1e-5), 0, 1)
    cov_c = 0.06 + 0.9 * (1 - ln) ** 1.3
    c_lines = ht(cov_c, spot_line(h, w, 6.0, 15), 6.0)
    k_lines = ht(np.clip((0.45 - ln) / 0.45, 0, 1) ** 0.8 * 0.95, spot_line(h, w, 6.0, 15, 0.5), 6.0)
    k = k * (1 - metal) + k_lines * metal
    c = c_lines * metal
    # toner: specks in the light, dropouts in the solids
    r = np.random.default_rng(seed + 7)
    k = np.clip(k + (r.random((h, w)) < 0.0012) * 0.8 * (1 - k), 0, 1)
    drop = cv2.dilate((r.random((h, w)) < 0.0009).astype(np.uint8), np.ones((2, 2), np.uint8)).astype(np.float32)
    k = k * (1 - 0.85 * drop)
    return k, c


def shift(a, dx, dy):
    m = np.float32([[1, 0, dx], [0, 1, dy]])
    return cv2.warpAffine(a, m, (a.shape[1], a.shape[0]), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)


BONE = (234, 227, 210); K_INK = (30, 33, 37); C_INK = (0, 196, 222)
GREY_BONE = (212, 208, 197); NAVY = (32, 42, 66)


def wear(inkcov, seed):
    """a sheet that has been folded in four, carried about and handled: folds, creases, scuffs, worn edges"""
    h, w = inkcov.shape[:2]
    r = np.random.default_rng(seed)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    rub = np.zeros((h, w), np.float32); shade = np.zeros((h, w), np.float32)
    speck = r.random((h, w)).astype(np.float32)
    # the folds: a ridge that has lost its ink, a soft valley beside it
    folds = [('v', w / 2 + 3), ('h', h / 2 - 5)]
    for kind, p in folds:
        wob = noise(h, w, 80, int(seed + p)) * 2.5
        d = (x - p + wob) if kind == 'v' else (y - p + wob)
        rub += np.exp(-(d / 2.2) ** 2) * (0.55 + 0.45 * (speck > 0.35))
        shade += np.exp(-(d / 2.0) ** 2) * 0.10 - np.exp(-((d - 7) / 9) ** 2) * 0.05 + np.exp(-((d + 6) / 10) ** 2) * 0.035
    # creases: a few short straight-ish lines
    for _ in range(9):
        x0, y0 = r.uniform(0, w), r.uniform(0, h); a = r.uniform(0, np.pi); ln = r.uniform(120, 520)
        dx, dy = math.cos(a), math.sin(a)
        t = np.clip((x - x0) * dx + (y - y0) * dy, 0, ln)
        dd = np.hypot(x - (x0 + t * dx), y - (y0 + t * dy))
        fade = np.clip(np.sin(np.pi * t / ln), 0, 1) ** 0.6
        rub += np.exp(-(dd / 1.2) ** 2) * fade * 0.5 * (speck > 0.5)
        shade += (np.exp(-(dd / 1.3) ** 2) * 0.06 - np.exp(-((dd - 3) / 3) ** 2) * 0.03) * fade
    # scuffs: patches where the ink has been rubbed thin
    sc = np.clip(noise(h, w, 70, seed + 3) - 1.3, 0, None) * np.clip(noise(h, w, 2, seed + 4) + 0.6, 0, 1)
    rub += sc * 0.6
    # the edges: worn, the paper's fibres showing, the corners rounded off
    e = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)) + noise(h, w, 4, seed + 5) * 3 + noise(h, w, 40, seed + 6) * 6
    rub += np.exp(-np.clip(e, 0, None) / 14) * (0.4 + 0.6 * (speck > 0.4))
    shade += np.exp(-np.clip(e, 0, None) / 40) * -0.06
    rub = np.clip(rub, 0, 1)
    ink = np.asarray(NAVY, np.float32) / 255
    pap = np.asarray(GREY_BONE, np.float32) / 255
    cov = inkcov * (1 - rub)
    out = paper(h, w, GREY_BONE, seed + 9, 0.035, 0.022) * (1 - cov[..., None] * (1 - ink[None, None]))
    out = out * (1 + shade[..., None])
    # yellowed towards the edges, and outside the sheet's worn outline, a dark table
    out = out * (1 - 0.07 * np.exp(-np.clip(e, 0, None) / 120)[..., None] * np.array([0.2, 0.5, 1.0], np.float32))
    cut = np.clip(e + 2.0, 0, 1)
    corner = np.ones((h, w), np.float32)
    for cx, cy in ((0, 0), (w, 0), (0, h), (w, h)):
        corner *= np.clip((np.hypot(x - cx, y - cy) - 26) / 2, 0, 1)
    cut = cut * corner
    table = np.array([0.16, 0.16, 0.17], np.float32)
    return out * cut[..., None] + table * (1 - cut[..., None])


def light(raw_p, masks_p, fdir, out):
    F = fonts(fdir)
    raw = np.asarray(Image.open(raw_p).convert('RGB'), np.float32) / 255
    M = None if masks_p == '-' else np.load(masks_p)
    bw, bh = BAND[2] - BAND[0], BAND[3] - BAND[1]
    k, c = light_layers(raw, M, CROP, (bw, bh))
    sheet = Sheet(W, H, ('k', 'c'))
    furniture(sheet, F, 'k', 'c')
    home_block(sheet, F, 'k', (150, 1500, 1640, 2720))
    column(sheet, F, 'k', 'c', 1720, 1500, 2250, 2720, 21)
    footer_codes(sheet, F, 'k', (150, 2760, 2250, 2880), 33)
    K = sheet.cov('k'); C = sheet.cov('c')
    K[BAND[1]:BAND[3], BAND[0]:BAND[2]] = np.maximum(K[BAND[1]:BAND[3], BAND[0]:BAND[2]], k)
    C[BAND[1]:BAND[3], BAND[0]:BAND[2]] = np.maximum(C[BAND[1]:BAND[3], BAND[0]:BAND[2]], c)
    C = shift(C, 5, -3)                                       # the cyan plate, a little out of register
    two = print_inks(paper(H, W, BONE, 1), [(C * 0.92, C_INK), (K * 0.96, K_INK)])
    save(two, os.path.join(out, f'home-light-poster-2ink{SUFFIX}.png'))
    one_cov = np.clip(1 - (1 - K) * (1 - C * 0.7), 0, 1)
    one = wear(one_cov, 5)
    save(one, os.path.join(out, f'home-light-poster-1ink-worn{SUFFIX}.png'))
    # side by side
    a = cv2.resize(two, (W // 2, H // 2), interpolation=cv2.INTER_AREA); b = cv2.resize(one, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
    pair = np.ones((H // 2 + 120, W + 180, 3), np.float32) * np.array([0.16, 0.16, 0.17], np.float32)
    pair[60:60 + H // 2, 60:60 + W // 2] = a; pair[60:60 + H // 2, 120 + W // 2:120 + W] = b
    save(pair, os.path.join(out, f'home-light-posters-side-by-side{SUFFIX}.png'))
    # 100 % crops of the sheet: the seam under the fingers, the nose seam
    for name, (x0, y0, x1, y1) in (('seam-fingers', (1250, 2350, 2150, 2850)), ('nose-seam', (550, 2150, 1150, 2950))):
        px0, py0 = poster_xy(x0, y0); px1, py1 = poster_xy(x1, min(y1, Y0 + CROP[3]))
        save(two[int(py0):int(py1), int(px0):int(px1)], os.path.join(out, f'home-light-poster{SUFFIX}-100-{name}.png'))
    band(raw, M, F, out, 'light')


BAND_W, BAND_H = 1920, 800
BAND_IMG = (640, 40, 1880, 760)              # inside the band: the picture
BAND_CROP = (300, 2100 - int(2300 * 720 / 1240), 2600, 2100)


def band(raw, M, F, out, kind, film=None):
    x0, y0, x1, y1 = BAND_IMG
    sz = (x1 - x0, y1 - y0)
    sheet = Sheet(BAND_W, BAND_H, ('k', 'c'))
    d = sheet.d['k']
    crop_marks(d, (24, 24, BAND_W - 24, BAND_H - 24), gap=6, ln=14, width=2)
    d.rectangle((x0 - 2, y0 - 2, x1 + 2, y1 + 2), outline=255, width=3)
    home_block(sheet, F, 'k', (40, 40, 600, 640))
    mono_s = font(F['mono'], 18); bahn = font(F['bahn'], 30, 'Bold Condensed')
    d.text((40, 690), 'DY-H 01   01/07', font=bahn, fill=255, anchor='ls')
    for i, t in enumerate(small_print(41, 3, 44)):
        d.text((40, 708 + i * 20), t, font=mono_s, fill=255, anchor='lt')
    for k_, x in enumerate(np.arange(x0, x1 + 1, 22)):
        ln = 14 if k_ % 5 == 0 else 7
        d.line((x, y1 + 6, x, y1 + 6 + ln), fill=255, width=2)
    reg_target(d, 615, 690, 12, 2); reg_target(sheet.d['c'], 615, 690, 12, 2)
    # the reticle on the eye
    s = sz[0] / (BAND_CROP[2] - BAND_CROP[0])
    ex = x0 + (L.IRIS[0] - X0 - BAND_CROP[0]) * s; ey = y0 + (L.IRIS[1] - Y0 - BAND_CROP[1]) * s
    for dd, ox, oy in ((sheet.d['c'], 0, 0), (d, -5, 4)):
        cx, cy = ex + ox, ey + oy; r = 205 * s
        dd.ellipse((cx - r, cy - r, cx + r, cy + r), outline=255, width=3)
        for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            dd.line((cx + sx * r * 0.36, cy + sy * r * 0.36, cx + sx * r * 1.35, cy + sy * r * 1.35), fill=255, width=3)
    K = sheet.cov('k'); C = sheet.cov('c')
    if kind == 'light':
        k, c = light_layers(raw, M, BAND_CROP, sz, seed=8)
        K[y0:y1, x0:x1] = np.maximum(K[y0:y1, x0:x1], k); C[y0:y1, x0:x1] = np.maximum(C[y0:y1, x0:x1], c)
        C = shift(C, 4, -3)
        img = print_inks(paper(BAND_H, BAND_W, BONE, 2), [(C * 0.92, C_INK), (K * 0.96, K_INK)])
        save(img, os.path.join(out, f'home-light-band-1920{SUFFIX}.png'))
    else:
        f = to_band(film, BAND_CROP, sz)
        img = film_sheet(K, C, f, (x0, y0, x1, y1), BAND_H, BAND_W, 6)
        save(img, os.path.join(out, f'home-dark-band-1920{kind}.png'))


# ── the dark sheet: a film on a light box, cold cyan and slate on black ──
FILM_BASE = (6, 9, 12); SLATE = (64, 86, 104); CYAN_L = (150, 236, 246)


def film_tone(v):
    """film brightness (0 clear base .. 1 fully exposed) to colour: black, slate, cold cyan, near white"""
    v = np.clip(v, 0, 1)[..., None]
    b = np.asarray(FILM_BASE, np.float32) / 255; s = np.asarray(SLATE, np.float32) / 255; c = np.asarray(CYAN_L, np.float32) / 255
    lo = b + (s - b) * np.clip(v / 0.45, 0, 1)
    return np.where(v < 0.45, lo, s + (c - s) * np.clip((v - 0.45) / 0.55, 0, 1) ** 0.9)


def film_sheet(K, C, f, box, h, w, seed):
    x0, y0, x1, y1 = box
    base = np.asarray(FILM_BASE, np.float32)[None, None] / 255 * (1 + noise(h, w, 50, seed)[..., None] * 0.15)
    img = np.broadcast_to(base, (h, w, 3)).copy()
    img[y0:y1, x0:x1] = film_tone(f)
    # the furniture is printed on the film's sleeve in slate, the second ink in cyan
    s = np.asarray(SLATE, np.float32) / 255 * 1.6; c = np.asarray((40, 210, 232), np.float32) / 255
    img = img * (1 - K[..., None] * 0.9) + K[..., None] * s * 0.9
    img = img * (1 - C[..., None] * 0.9) + C[..., None] * c * 0.9
    img = img + noise(h, w, 0.7, seed + 1)[..., None] * 0.012
    return np.clip(img, 0, 1)


def dark(film_p, film_eye_p, fdir, out):
    F = fonts(fdir)
    for suffix, p in (('', film_p), ('-eye', film_eye_p)):
        film = np.asarray(Image.open(p).convert('L'), np.float32) / 255
        bw, bh = BAND[2] - BAND[0], BAND[3] - BAND[1]
        f = to_band(film, CROP, (bw, bh))
        sheet = Sheet(W, H, ('k', 'c'))
        furniture(sheet, F, 'k', 'c', eye=True, film=True)
        home_block(sheet, F, 'k', (150, 1500, 1640, 2720))
        qx, qy, qs, qn = column(sheet, F, 'k', 'c', 1720, 1500, 2250, 2720, 21)
        footer_codes(sheet, F, 'k', (150, 2760, 2250, 2880), 33)
        K = sheet.cov('k'); C = shift(sheet.cov('c'), 5, -3)
        qz = qs / qn * 2
        ys, xs = slice(int(qy - qz), int(qy + qs + qz)), slice(int(qx - qz), int(qx + qs + qz))
        K[ys, xs] = 1 - K[ys, xs]                          # on film the code is read dark on a pale patch
        K[BAND[1]:BAND[3], BAND[0]:BAND[2]] *= 0          # the film itself is the picture; nothing printed over it but the reticle
        K = np.maximum(K, 0)
        img = film_sheet(K, C, f, BAND, H, W, 4)
        save(img, os.path.join(out, f'home-dark-poster{suffix}.png'))
        for name, (x0, y0, x1, y1) in (('seam-fingers', (1250, 2350, 2150, 2850)), ('nose-seam', (550, 2150, 1150, 2950))):
            px0, py0 = poster_xy(x0, y0); px1, py1 = poster_xy(x1, min(y1, Y0 + CROP[3]))
            save(img[int(py0):int(py1), int(px0):int(px1)], os.path.join(out, f'home-dark-poster{suffix}-100-{name}.png'))
        band(None, None, F, out, suffix, film=film)


if __name__ == '__main__':
    if MODE == 'light':
        light(*[a for a in sys.argv[2:] if not a.startswith('--') and a != SUFFIX][:4])
    elif MODE == 'dark':
        dark(*sys.argv[2:6])
    else:
        raise SystemExit(__doc__)
