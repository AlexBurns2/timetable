"""Surrealism's seventh place (skins/surreal.css, data-su="forest"): a misty clearing in a pine forest after dark, and an
oversized billboard standing out in it on three legs, lit from inside, still advertising Opaline Systems (the made-up 90s
company of the Vaporwave theme): its opal tile lit like a sign on an ALWAYS ON plate, plugged into a socket, and "It's
[clock]. Still running." The clock's window is left dark here: skins/surreal.js draws the time in it, live.
Run twice: FRIGHT=1810 for wide screens (the board clear of the picture's edge: forest.webp, its sky, the sky's mask and
the upright cut) and FSUF=-n FRIGHT=1952 for laptops (at the edge, its face clear of the page column: forest-n*.webp).

The photograph: "Karachay-Cherkessia, Arkhyz, Taulu forest clearings after dusk", Vyacheslav Argenberg, CC BY 4.0
(Commons; credited in Home > About), its 1920 px copy saved as su-forest.jpg.

How it's made (all in linear light, at the photograph's own size):
  - the night: the photograph after dusk taken down to night (less exposure, colour drained toward blue, the near
    meadow a little darker still), as a shorter exposure of the same scene would be;
  - a pinhole camera matched to it (f 4000 px, horizon at row 612, eye 1.6 m over the meadow: the pines' feet at about
    220 m, 25-33 m tall, the near dock stalks about a metre);
  - the board: oversized (20 x 6.2 m; a big real one is 14.6 x 4.3 m) on three 11 m legs with ties and X-braces, a
    catwalk and a frame behind, 130 m out on the meadow, turned hard toward the clearing (67 degrees from the line to the
    camera, so it's a clear trapezoid, its near end taller) with its near end just past the picture's right edge (so on a
    laptop its face is clear of the page column). It's traced through that camera at 3x (boxes in the board's own frame);
    the face is the artwork, lit from behind by rows of tubes (uneven: brighter in the middle, falling off to the corners,
    faint bands); the steel is lit by the face where it can see it, otherwise by the night and the lit mist;
  - its light on the world: the face (and the back face, out of sight) as small emitters; the meadow (grass blades
    mostly upright, so lit from the side too), its wet sheen (a faint smear of the face's light on the grass toward
    us), and the pines' fronts get what reaches them, inverse square, times their own colour from the photograph;
  - the glow in the air: light scattered toward us by the ground mist (thick near the grass, thinning upward) and a
    faint haze, marched along every ray (more finely near the board), droplets scattering mostly forward; the board
    itself is seen through the same mist (dimmed and veiled as the trees at that distance are);
  - matched to the photograph: the near stalks stay in front of its legs; the board softened, its grain added (more
    on the bright face, as a sensor's is); the brightest parts (the neon crescent, the white words) bloom in the lens.
Also written: forest-p.webp (upright phones: the same picture cut round the board) and forest-dim.webp (black whose
opacity is the share of each pixel's light that comes from the board: surreal.js shows it for a moment when the
backlight flickers). What surreal.js needs (the clock window as a projective map, boxes) is printed (LAYOUT).

usage: python forest.py <folder with su-forest.jpg> <out folder: images/surreal> [<folder for previews>]"""
import sys, os, math, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import gaussian_filter

SRC, OUT = sys.argv[1], sys.argv[2]
PREV = sys.argv[3] if len(sys.argv) > 3 else None
FONTS = 'C:/Windows/Fonts/'
ENV = lambda k, d: float(os.environ.get(k, d))

# ── the camera, matched to the photograph ──
F, YH, EYE = 4000.0, 612.0, 1.6
ZT = 220.0                                   # the pines' front
# ── the board, in its own frame: a along its face (to the right seen from the front), y up, c into the box ──
ZC = 130.0                                   # how far out (its face's middle)
YAW = math.radians(78)                       # its face turned this far from square-on (toward the clearing, on the left):
                                             # 67 degrees from the line to the camera, so it's a clear trapezoid
BW, BH, BY0, FR, DEPTH = 20.0, 6.2, 11.0, .3, 1.2   # oversized (a big real one is 14.6 x 4.3 m) on 11 m legs
FW, FH = BW - 2 * FR, BH - 2 * FR            # the face (19.4 x 5.6 m)
RIGHT = ENV('FRIGHT', 1952.0)                              # its near end, in photo px: a little past the picture's edge (laptops: its far end clear of the page column)
TV = np.array([math.cos(YAW), 0, -math.sin(YAW)])        # along the face
NV = np.array([-math.sin(YAW), 0, -math.cos(YAW)])       # out of the face
BV = -NV                                                 # into the box
UP = np.array([0.0, 1.0, 0.0])
CW_Y, CW_C = BY0 - .4, -1.2                  # the catwalk: its floor's top, how far in front of the face
PPM = 80                                     # artwork px per metre

def srgb2lin(a): a = np.asarray(a, np.float32) / 255; return np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
def lin2srgb(a): a = np.clip(a, 0, 1); return np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055)
def lum_of(a): return a @ np.array([.2126, .7152, .0722], np.float32)

# ── the artwork on the face (and where the clock's window is on it, in metres from its top left) ──
def artwork():
    """The poster: an ad for Opaline Systems (the made-up 90s company of the Vaporwave theme: its boot screen in
    tools/vapor/scenes.js, its icon in fx/vapor.js, its popup in fx/vapor-entity.js), still advertising out here: its
    lilac-to-pink face with faint rays, the opal tile (pink to cyan to lilac, a white ring, a four-point glint) lit like a
    sign on an ALWAYS ON plate, plugged into a socket; "It's [clock]. Still running."; the name small and letterspaced,
    and its promise in italic. The clock's window is left dark (surreal.js lights it)."""
    S = 2; W, H = int(FW * PPM * S), int(FH * PPM * S); m = PPM * S
    hexc = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32)
    top, bot = hexc('#d6c6ff'), hexc('#ffc6e2')
    g = np.linspace(0, 1, H)[:, None] * (bot - top) + top
    a = np.repeat(g[:, None, :], W, 1)
    # faint rays from behind the tile
    cx, cy, T = 2.6, 2.05, 3.1
    yy_, xx_ = np.mgrid[0:H, 0:W].astype(np.float32)
    ang = np.arctan2(yy_ / m - cy, xx_ / m - cx); k = np.floor((ang + math.pi) / (2 * math.pi) * 48).astype(int)
    ray = (k % 2 == 0)
    a = np.where(((k // 2) % 2 == 0)[..., None] & ray[..., None], a * .84 + 255 * .16, np.where(ray[..., None], a * .88 + np.array([170, 236, 246]) * .12, a))
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    # the tile: rounded, its opal gradient on the diagonal, a soft shadow under it
    tx0, ty0 = cx - T / 2, cy - T / 2
    sh = Image.new('L', (W, H), 0); ImageDraw.Draw(sh).rounded_rectangle(((tx0 + .05) * m, (ty0 + .2) * m, (tx0 + T + .05) * m, (ty0 + T + .2) * m), radius=.55 * m, fill=90)
    sh = np.asarray(sh.filter(ImageFilter.GaussianBlur(.18 * m)), np.float32)[..., None] / 255
    a = np.asarray(im, np.float32); a = a * (1 - sh) + np.array([90, 60, 150]) * sh
    msk = Image.new('L', (W, H), 0); ImageDraw.Draw(msk).rounded_rectangle((tx0 * m, ty0 * m, (tx0 + T) * m, (ty0 + T) * m), radius=.55 * m, fill=255)
    mk = np.asarray(msk, np.float32)[..., None] / 255
    t_ = np.clip(((xx_ / m - tx0) + (yy_ / m - ty0)) / (2 * T), 0, 1)[..., None]
    c0, c1, c2 = hexc('#ffb3d9'), hexc('#a9ecf6'), hexc('#cdb6f6')
    opal = np.where(t_ < .5, c0 + (c1 - c0) * (t_ / .5), c1 + (c2 - c1) * ((t_ - .5) / .5))
    a = a * (1 - mk) + opal * mk
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    rr, rw = .78, .3                                                              # the white ring
    d.ellipse(((cx - rr) * m, (cy - rr) * m, (cx + rr) * m, (cy + rr) * m), outline=(255, 255, 255), width=int(rw * m))
    gx_, gy_, gr_ = cx + .95, cy - .72, .32                                       # the glint: four points
    pts = []
    for i in range(64):
        th = i / 64 * 2 * math.pi; r = gr_ * (abs(math.cos(th)) ** 3 + abs(math.sin(th)) ** 3) ** -1 * .0 + gr_ * (1 - .82 * abs(math.sin(2 * th)) ** .5)
        pts.append(((gx_ + r * math.cos(th)) * m, (gy_ + r * math.sin(th)) * m))
    d.polygon(pts, fill=(255, 255, 255))
    lit = np.asarray(msk, np.float32) / 255                                       # (the tile is a lit sign: brighter than the print)
    # its plate, and the cord down to a socket
    vio = (91, 63, 158)
    px0, px1, py0, py1 = cx - 1.75, cx + 1.75, 3.95, 4.7
    d.rounded_rectangle((px0 * m, py0 * m, px1 * m, py1 * m), radius=.08 * m, fill=vio)
    vb = lambda px: ImageFont.truetype(FONTS + 'verdanab.ttf', int(px))
    fz = 10
    while (vb(fz).getbbox('H')[3] - vb(fz).getbbox('H')[1]) / m < .34: fz += 2
    txt = 'ALWAYS ON'; sp = .12 * m
    while sum(vb(fz).getlength(ch) for ch in txt) + sp * (len(txt) - 1) > (px1 - px0 - .45) * m: fz -= 2   # (inside the plate)
    f_ = vb(fz)
    wtot = sum(f_.getlength(ch) for ch in txt) + sp * (len(txt) - 1); x_ = (px0 + px1) / 2 * m - wtot / 2
    for ch in txt: d.text((x_, (py0 + py1) / 2 * m), ch, font=f_, fill=(255, 255, 255), anchor='lm'); x_ += f_.getlength(ch) + sp
    for bx in (cx - .7, cx + .7): d.rectangle(((bx - .035) * m, (cy + T / 2) * m, (bx + .035) * m, py0 * m), fill=(70, 56, 110))
    cps = []
    for k2 in range(41):
        s = k2 / 40; p0, p1, p2, p3 = (px1 - .2, py1), (px1 - .1, py1 + .45), (px1 + .3, py1 + .05), (px1 + .85, py1 + .25)
        q = [(1 - s) ** 3 * p0[i] + 3 * (1 - s) ** 2 * s * p1[i] + 3 * (1 - s) * s * s * p2[i] + s ** 3 * p3[i] for i in (0, 1)]
        cps.append((q[0] * m, q[1] * m))
    d.line(cps, fill=(40, 30, 62), width=int(.07 * m), joint='curve')
    sx, sy, ss = px1 + .85, py1 + .25, .48
    d.rounded_rectangle(((sx - .02) * m, (sy - ss / 2) * m, (sx + ss) * m, (sy + ss / 2) * m), radius=.06 * m, fill=(250, 248, 252))
    d.rectangle(((sx - .04) * m, (sy - .09) * m, (sx + .17) * m, (sy + .09) * m), fill=(40, 30, 62))
    # the words: "It's [clock]." / "Still running."
    ink = (46, 31, 99)
    U0, U1 = 7.6, FW - .5
    fs = 20
    while vb(fs * S).getlength("Still running.") / m < U1 - U0: fs += 1
    f = vb(fs * S); cap = (f.getbbox('H')[3] - f.getbbox('H')[1]) / m
    b1, b2 = .5 + cap + .38, .5 + cap + .38 + cap * 1.6
    d.text((U0 * m, b1 * m), "It's", font=f, fill=ink, anchor='ls')
    d.text((U0 * m, b2 * m), "Still running.", font=f, fill=ink, anchor='ls')
    dotw = f.getlength('.') / m
    wx0 = U0 + f.getlength("It's ") / m + .1; wx1 = U1 - dotw - .2
    wy0, wy1 = b1 - cap - .38, b1 + .38
    d.text(((wx1 + .12) * m, b1 * m), '.', font=f, fill=ink, anchor='ls')
    d.rounded_rectangle((wx0 * m, wy0 * m, wx1 * m, wy1 * m), radius=.08 * m, fill=(70, 60, 96))
    d.rectangle(((wx0 + .1) * m, (wy0 + .1) * m, (wx1 - .1) * m, (wy1 - .1) * m), fill=(10, 7, 16))
    # the name, small and letterspaced; the promise, in italic
    vr = ImageFont.truetype(FONTS + 'verdanab.ttf', int(.3 * m)); x_ = U0 * m; yb = (b2 + .72) * m
    for ch in 'OPALINE SYSTEMS': d.text((x_, yb), ch, font=vr, fill=(106, 79, 168), anchor='ls'); x_ += vr.getlength(ch) + .1 * m
    gi = ImageFont.truetype(FONTS + 'georgiai.ttf', int(.42 * m))
    d.text((U1 * m, yb), 'Thank you for choosing tomorrow.', font=gi, fill=(106, 79, 168), anchor='rs')
    art = im.resize((int(FW * PPM), int(FH * PPM)), Image.LANCZOS)
    tile = Image.fromarray((lit * 255).astype(np.uint8)).resize(art.size, Image.LANCZOS)
    return art, np.asarray(tile, np.float32) / 255, dict(u0=wx0, u1=wx1, v0=wy0, v1=wy1)

def main():
    ph = Image.open(os.path.join(SRC, 'su-forest.jpg')).convert('RGB'); W, H = ph.size
    P = srgb2lin(ph); lum = lum_of(P)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    # ── the night ──
    dry = P * .38 + lum[..., None] * .62
    N = dry * np.array([.55, .72, 1.25], np.float32) * ENV('FEXP', .1)
    N = N * (1 - .4 * np.clip((yy - 760) / 516, 0, 1) ** 1.3)[..., None]
    N = N * (1 - .25 * np.clip((360 - xx) / 360, 0, 1) ** 2)[..., None] * (1 - .2 * np.clip((280 - yy) / 280, 0, 1) ** 2)[..., None]
    # ── where the board stands: its right-hand end at RIGHT ──
    def world(a, y, c, XC): return np.array([XC, 0, ZC]) + a * TV + y * UP + c * BV
    def proj(p): return W / 2 + F * p[0] / p[2], YH - F * (p[1] - EYE) / p[2]
    XC = (RIGHT - W / 2) * ZC / F
    for _ in range(8):
        xs_ = [proj(world(a, y, c, XC))[0] for a in (-BW / 2, BW / 2) for y in (0, BY0 + BH) for c in (CW_C, DEPTH + .6)]
        XC += (RIGHT - max(xs_)) * ZC / F
    C0 = np.array([XC, 0, ZC])
    print('board middle', round(XC, 2), 'm right,', ZC, 'm out; feet at row', round(proj(world(0, 0, 0, XC))[1], 1))
    # ── the art, the face's light ──
    art, neon, win = artwork()
    A = srgb2lin(art.filter(ImageFilter.GaussianBlur(.6))) * ENV('FFACE', .55)
    A = A * (1 + .5 * neon[..., None])                                       # (the tile is a lit sign on the print, brightest)
    va, ua = np.mgrid[0:A.shape[0], 0:A.shape[1]].astype(np.float32); va /= A.shape[0]; ua /= A.shape[1]
    rng = np.random.default_rng(5)
    mott = gaussian_filter(rng.standard_normal(A.shape[:2]).astype(np.float32), 60); mott /= mott.std() + 1e-6
    even = ((1 - .3 * (2 * ua - 1) ** 4 - .32 * (2 * va - 1) ** 4) * (1 - .07 * np.cos(va * 2 * math.pi * 3) ** 2)
            * (1 + .08 * np.exp(-((ua - .52) ** 2 + (va - .42) ** 2) / .06)) * (1 + .04 * mott))
    A = A * even[..., None]
    GX, GY = 8, 3
    ah, aw = A.shape[:2]; EP, EI = [], []
    for j in range(GY):
        for i in range(GX):
            cell = A[j * ah // GY:(j + 1) * ah // GY, i * aw // GX:(i + 1) * aw // GX].reshape(-1, 3).mean(0)
            a_ = -FW / 2 + (i + .5) * FW / GX; y_ = BY0 + FR + FH - (j + .5) * FH / GY
            EP.append(world(a_, y_, 0, XC)); EI.append(cell * (FW / GX) * (FH / GY))
    EP = np.array(EP, np.float32); EI = np.array(EI, np.float32)
    # the clock's LEDs: a little red light of their own, from the window's middle
    wcu, wcv = (win['u0'] + win['u1']) / 2, (win['v0'] + win['v1']) / 2
    EP = np.vstack([EP, world(-FW / 2 + wcu, BY0 + FR + FH - wcv, 0, XC)[None].astype(np.float32)])
    EI = np.vstack([EI, np.array([[.9, .22, .62]], np.float32) * (win['u1'] - win['u0']) * (win['v1'] - win['v0']) * .25])
    EPB = EP[:-1] + (BV * DEPTH).astype(np.float32)                         # the back face (another poster, as bright)
    print('face mean radiance', A.reshape(-1, 3).mean(0))
    # ── the board traced through the camera (any ray grid) ──
    def trace(rx, ry):
        o = np.array([0, EYE, 0]) - C0
        oa, oy, oc = o @ TV, EYE, o @ BV
        da = rx * TV[0] + TV[2]; dy = ry + 0 * rx; dc = rx * BV[0] + BV[2] + 0 * ry
        da = da + 0 * ry
        tmin = np.full(rx.shape, np.inf, np.float32); ax = np.zeros(rx.shape, np.int8); sg = np.zeros(rx.shape, np.float32); kind = np.zeros(rx.shape, np.int8)
        # (rx varies only across the grid, ry only down it: each box is tested only on the rays near where it projects)
        cx_, cy_ = rx[0, :], ry[:, 0]
        def box(a0, a1, y0, y1, c0, c1, kd):
            pts = [C0 + a * TV + yv * UP + c * BV for a in (a0, a1) for yv in (y0, y1) for c in (c0, c1)]
            ux = [p[0] / p[2] for p in pts]; uy = [(p[1] - EYE) / p[2] for p in pts]
            j0, j1 = np.searchsorted(cx_, min(ux) - 1e-5), np.searchsorted(cx_, max(ux) + 1e-5)
            i0, i1 = np.searchsorted(-cy_, -max(uy) - 1e-5), np.searchsorted(-cy_, -min(uy) + 1e-5)
            if j1 <= j0 or i1 <= i0: return
            S_ = (slice(i0, i1), slice(j0, j1))
            da_, dy_, dc_ = da[S_], dy[S_], dc[S_]
            with np.errstate(divide='ignore', invalid='ignore'):
                ta0, ta1 = (a0 - oa) / da_, (a1 - oa) / da_; ty0, ty1 = (y0 - oy) / dy_, (y1 - oy) / dy_; tc0, tc1 = (c0 - oc) / dc_, (c1 - oc) / dc_
            na, xa = np.minimum(ta0, ta1), np.maximum(ta0, ta1); ny, xy = np.minimum(ty0, ty1), np.maximum(ty0, ty1); nc, xc = np.minimum(tc0, tc1), np.maximum(tc0, tc1)
            tn = np.maximum(np.maximum(na, ny), nc); tf = np.minimum(np.minimum(xa, xy), xc)
            tm = tmin[S_]
            hit = (tn <= tf) & (tn > 0) & (tn < tm)
            axis = np.where(tn == na, 0, np.where(tn == ny, 1, 2))
            sign = np.where(axis == 0, -np.sign(da_), np.where(axis == 1, -np.sign(dy_), -np.sign(dc_)))
            tm[hit] = tn[hit]; ax[S_][hit] = axis[hit]; sg[S_][hit] = sign[hit]; kind[S_][hit] = kd
        L_, R_ = -BW / 2, BW / 2
        def strut(a0, y0, c0, a1, y1, c1, t, kd, n=40):          # a diagonal member, as a run of short pieces
            for i in range(n):
                f0, f1 = i / n, (i + 1) / n
                A0, A1 = a0 + (a1 - a0) * f0, a0 + (a1 - a0) * f1; Y0_, Y1_ = y0 + (y1 - y0) * f0, y0 + (y1 - y0) * f1; C0_, C1_ = c0 + (c1 - c0) * f0, c0 + (c1 - c0) * f1
                box(min(A0, A1) - t, max(A0, A1) + t, min(Y0_, Y1_) - t, max(Y0_, Y1_) + t, min(C0_, C1_) - t, max(C0_, C1_) + t, kd)
        box(L_, R_, BY0, BY0 + BH, 0, DEPTH, 1)
        LEGS = (-BW / 2 + 2.2, 0.0, BW / 2 - 2.2); LC = DEPTH / 2             # three legs, under the box
        for la in LEGS:
            box(la - .45, la + .45, 0, BY0 + BH * .7, LC - .45, LC + .45, 3)
            strut(la, BY0 - 3.4, LC + .45, la, BY0 + .1, DEPTH + .5, .1, 3, 40)            # a kicker up to the frame behind
            box(la - .12, la + .12, CW_Y - 1.0, CW_Y - .12, CW_C + .2, LC, 3)              # the catwalk's bracket
        for a0, a1 in ((LEGS[0], LEGS[1]), (LEGS[1], LEGS[2])):
            for yb in (3.6, 7.4): box(a0, a1, yb, yb + .3, LC - .15, LC + .15, 3)            # ties
            strut(a0, .8, LC, a1, 3.6, LC, .08, 3, 110); strut(a0, 3.6, LC, a1, .8, LC, .08, 3, 110)     # X-braces
            strut(a0, 3.9, LC, a1, 7.4, LC, .08, 3, 110); strut(a0, 7.4, LC, a1, 3.9, LC, .08, 3, 110)
        for k in range(9):                                                          # the frame behind the face
            box(L_ + .2 + k * (BW - .4) / 8 - .08, L_ + .2 + k * (BW - .4) / 8 + .08, BY0, BY0 + BH, DEPTH, DEPTH + .35, 3)
        for yb in (BY0 + .4, BY0 + BH / 2, BY0 + BH - .4): box(L_, R_, yb - .08, yb + .08, DEPTH + .35, DEPTH + .55, 3)
        box(L_, R_, CW_Y - .12, CW_Y, CW_C, 0, 4)
        for k in range(13):
            pa = L_ + .05 + k * (BW - .1) / 12
            box(pa - .03, pa + .03, CW_Y, CW_Y + 1.05, CW_C, CW_C + .06, 5)
        box(L_, R_, CW_Y + 1.0, CW_Y + 1.05, CW_C, CW_C + .05, 5); box(L_, R_, CW_Y + .5, CW_Y + .54, CW_C, CW_C + .045, 5)
        # a ladder up the near leg, round to the catwalk
        la = LEGS[2]
        for s in (-1, 1): box(la + s * .25 - .02, la + s * .25 + .02, .4, CW_Y, LC - .8, LC - .76, 5)
        for k in range(int(CW_Y / .3)): box(la - .25, la + .25, .4 + k * .3, .4 + k * .3 + .025, LC - .79, LC - .77, 5)
        n = np.zeros(rx.shape + (3,), np.float32)
        for i, vec in enumerate((TV, UP, BV)): n += ((ax == i) * sg)[..., None] * vec.astype(np.float32)
        return tmin, n, kind, (oa, oy, oc, da, dy, dc)
    # ── what each pixel of the photograph sees: pines (at their front), the meadow, or sky ──
    dxf = (xx + .5 - W / 2) / F; dyf = -(yy + .5 - YH) / F
    yfoot = YH + F * EYE / ZT
    tree = (yy < yfoot) & ((lum < .16) | (yy > 520))
    ground = yy >= yfoot
    Z = np.where(ground, F * EYE / np.maximum(yy + .5 - YH, 1e-3), np.where(tree, ZT, 340.0)).astype(np.float32)
    # ── the board's light on the meadow and the pines ──
    X = dxf * Z; Y = EYE + dyf * Z
    Eg = np.zeros(X.shape + (3,), np.float32); Sp = np.zeros_like(Eg)
    vcx, vcy, vcz = -X, EYE - Y, -Z; vcn = np.sqrt(vcx ** 2 + vcy ** 2 + vcz ** 2); vcx, vcy, vcz = vcx / vcn, vcy / vcn, vcz / vcn
    for EPs, nrm_ in ((EP, NV), (EPB, BV)):
        for k in range(len(EPs)):
            vx, vy, vz = X - EPs[k][0], Y - EPs[k][1], Z - EPs[k][2]
            d2 = np.maximum(vx * vx + vy * vy + vz * vz, 4.0); dd = np.sqrt(d2)
            cosE = np.clip((vx * nrm_[0] + vz * nrm_[2]) / dd, 0, None)
            lx, ly, lz = -vx / dd, -vy / dd, -vz / dd                         # toward the light
            cg = .55 * np.clip(ly, 0, None) + .45 * .64 * np.sqrt(lx * lx + lz * lz)   # grass: upright blades as well as the ground
            ct = .3 + .7 * np.clip(-lz, 0, None)                              # needles: fronts toward us, some light every way
            cosS = np.where(ground, cg, np.where(tree, ct, 0))
            Eg += (cosE * cosS / d2 * np.exp(-.004 * dd))[..., None] * EI[k]
            # the meadow's wet sheen: the face's light glancing off the grass toward us (rough, so a soft smear)
            hx_, hy_, hz_ = lx + vcx, ly + vcy, lz + vcz; hn = np.sqrt(hx_ ** 2 + hy_ ** 2 + hz_ ** 2) + 1e-6
            sp = np.clip(hy_ / hn, 0, 1) ** 24 * ground
            Sp += (cosE * sp / d2)[..., None] * EI[k]
    # (the meadow isn't a plane seen edge-on: tussocks and grass tops at every distance catch it, so its light is spread
    # up and down a little, while the grass's own texture still comes from the photograph)
    Eg = np.where(ground[..., None], np.stack([gaussian_filter(Eg[..., i], (7, 2.5)) for i in range(3)], -1), Eg)
    Pr = P; lr = lum_of(Pr)[..., None]
    cap_ = np.where(tree[..., None], .05, .12)
    alb = Pr * np.minimum(1, cap_ / np.maximum(lr, 1e-5)) / .55
    SURF = alb * Eg / math.pi * ENV('FSURF', 28) * np.where(tree, ENV('FTREE', 2.4), ENV('FGROUND', 1.6))[..., None] + Sp * ENV('FSPEC', 8)
    SURF = np.stack([gaussian_filter(SURF[..., i], .8) for i in range(3)], -1)   # (light on needles and grass: never sharper than they are)
    # the dark stalks catch a rim of it on the side toward the board (up and to the right of them)
    stk = np.clip((gaussian_filter(lum, 5) - lum - .01) / .03, 0, 1) * (yy > yfoot)
    edge = np.clip(stk - np.roll(stk, -2, 1) * .9, 0, 1) * np.clip(stk - np.roll(stk, 2, 0) * .5, 0, 1) ** .5
    SURF = SURF + gaussian_filter(edge, .6)[..., None] * Eg / math.pi * ENV('FRIM', 260) * .3
    # ── the glow in the air: marched along each ray at a third of the size, finer near the board ──
    q = 3; hq, wq = H // q, W // q
    yq, xq = np.mgrid[0:hq, 0:wq].astype(np.float32) * q + q / 2
    dxq = (xq - W / 2) / F; dyq = -(yq - YH) / F
    Zq = np.where(yq >= yfoot, F * EYE / np.maximum(yq - YH, 1e-3), np.where(np.asarray(Image.fromarray(tree.astype(np.uint8) * 255).resize((wq, hq), Image.BILINEAR)) > 127, ZT, 340)).astype(np.float32)
    sm = np.clip((yq - yfoot) / 75, 0, 1); sm = sm * sm * (3 - 2 * sm)       # (the meadow rolls: mist lies in its hollows)
    Zq = np.where(yq >= yfoot, ZT * (1 - sm * 0) + np.minimum(Zq, ZT) * 1, Zq) if False else np.where(yq >= yfoot, np.minimum(Zq, ZT), Zq)
    tb, _, kb, _ = trace(dxq, dyq)
    Zq = np.where(kb > 0, np.minimum(Zq, tb), Zq)                             # (the board hides what's behind it)
    nrm = np.sqrt(dxq ** 2 + dyq ** 2 + 1)
    RHO_M, H_M, RHO_A = ENV('FRHO', .012), 3.0, ENV("FAIR", .0018)
    hg = lambda c, g: (1 - g * g) / (1 + g * g - 2 * g * c) ** 1.5
    # (the photograph's mist lies over the far meadow and the pines' feet; the near meadow is clear, its stalks crisp)
    bank = lambda Zv: np.clip((Zv - ENV("FB0", 105)) / 60, 0, 1) ** 2 * (3 - 2 * np.clip((Zv - ENV("FB0", 105)) / 60, 0, 1))
    # (and a thin layer lying right on the grass, further toward us, so the glow fades out over the meadow, not at a line)
    low = lambda Zv: np.clip((Zv - 30) / 80, 0, 1)
    rngm = np.random.default_rng(21); NZ = gaussian_filter(rngm.standard_normal((64, 64)).astype(np.float32), 2.2); NZ = (NZ - NZ.mean()) / (NZ.std() + 1e-6)
    def wisp(Xv, Zv, Yv):                                                   # (smooth noise over a 400 m square, 6 m cells)
        u_ = np.clip((Xv + 200) / 6.25, 0, 62.99); v_ = np.clip((Zv + Yv * 3) / 6.25, 0, 62.99); i_, j_ = u_.astype(int), v_.astype(int); fu_, fv_ = u_ - i_, v_ - j_
        n_ = (NZ[j_, i_] * (1 - fu_) + NZ[j_, i_ + 1] * fu_) * (1 - fv_) + (NZ[j_ + 1, i_] * (1 - fu_) + NZ[j_ + 1, i_ + 1] * fu_) * fv_
        return np.clip(1 + .55 * n_, .2, 2.2)
    mist0 = lambda Yv, Xv, Zv: (RHO_M * np.exp(-np.maximum(Yv, 0) / H_M) * bank(Zv) + ENV('FLOW', .022) * np.exp(-np.maximum(Yv, 0) / .5) * low(Zv)) * wisp(Xv, Zv, Yv) + RHO_A
    mist = mist0
    acc = np.zeros(yq.shape + (3,), np.float32); tau = mist(EYE + dyq * 10, dxq * 10, 10.0) * 20 * nrm
    Tb = np.ones(yq.shape, np.float32)
    edges = [(20, ZC - 40, 30), (ZC - 40, ZC + 25, 96), (ZC + 25, 340, 40)]
    for z0, z1, n_ in edges:
        dz = (z1 - z0) / n_
        for s in range(n_):
            z = z0 + (s + .5) * dz
            live = (z < Zq).astype(np.float32)
            if not live.any(): continue
            px, py = dxq * z, EYE + dyq * z
            rho = mist(py, px, z); ds = dz * nrm * live
            T = np.exp(-tau - rho * ds * .5)
            Lin = np.zeros_like(acc)
            for EPs, nrm_ in ((EP, NV), (EPB, BV)):
                for k in range(len(EPs)):
                    vx, vy, vz = px - EPs[k][0], py - EPs[k][1], z - EPs[k][2]
                    d2 = np.maximum(vx * vx + vy * vy + vz * vz, 1.5); dd = np.sqrt(d2)
                    # (in mist this thick the light doesn't stop at the face's edge: scattered again and again, some of it
                    # reaches the mist beside and behind the board, which is what its legs stand dark against)
                    cosE = ENV('FWRAP', .45) + (1 - ENV('FWRAP', .45)) * np.clip((vx * nrm_[0] + vz * nrm_[2]) / dd, 0, None)
                    c = -(vx * dxq + vy * dyq + vz) / (dd * nrm)
                    ph_ = (.25 * hg(c, .85) + .35 * hg(c, .35) + .4) / (4 * math.pi)
                    Lin += (cosE * ph_ / d2 * np.exp(-ENV('FEXT', .011) * dd))[..., None] * EI[k]    # (the mist eats it as it goes)
            acc += (rho * ds * T)[..., None] * Lin
            tau = tau + rho * ds
            Tb = np.where(z < Zq, np.exp(-tau), Tb)
    def up(a):
        chans = [a] if a.ndim == 2 else [a[..., i] for i in range(a.shape[2])]
        res = [np.asarray(Image.fromarray(c_.astype(np.float32), 'F').resize((W, H), Image.BICUBIC)) for c_ in chans]
        return res[0] if a.ndim == 2 else np.stack(res, -1)
    GL = up(acc) * ENV('FGLOW', 26); TB = np.clip(up(Tb), 0, 1)
    # ── the board, traced at 3x over its box ──
    SS = 3
    corners = [proj(world(a, y, c, XC)) for a in (-BW / 2, BW / 2) for y in (0, BY0 + BH + .1) for c in (CW_C - .1, DEPTH + .7)]
    BX0, BY0p = int(min(p[0] for p in corners)) - 3, int(min(p[1] for p in corners)) - 3
    BX1, BY1p = int(max(p[0] for p in corners)) + 4, int(max(p[1] for p in corners)) + 4
    BX0, BY0p, BX1, BY1p = max(0, BX0), max(0, BY0p), min(W, BX1), min(H, BY1p)       # (the near end may run off the picture)
    sy, sx = np.mgrid[0:(BY1p - BY0p) * SS, 0:(BX1 - BX0) * SS].astype(np.float32)
    rx = (BX0 + (sx + .5) / SS - W / 2) / F; ry = -(BY0p + (sy + .5) / SS - YH) / F
    tmin, nrmv, kind, (oa, oy, oc, da, dy, dc) = trace(rx, ry)
    tm_ = np.where(np.isfinite(tmin), tmin, ZC)
    la_, ly_, lc_ = oa + da * tm_, oy + dy * tm_, oc + dc * tm_                # the hit in the board's frame
    hx, hy, hz = rx * tm_, EYE + ry * tm_, tm_
    face = (kind == 1) & (np.abs(lc_) < 1e-3) & (np.abs(la_) < FW / 2) & (ly_ > BY0 + FR) & (ly_ < BY0 + FR + FH)
    kind[face] = 2
    col = np.zeros(rx.shape + (3,), np.float32)
    u = np.clip((la_ + FW / 2) * PPM, 0, A.shape[1] - 1.001); v = np.clip((BY0 + FR + FH - ly_) * PPM, 0, A.shape[0] - 1.001)
    u0, v0 = np.floor(u).astype(int), np.floor(v).astype(int); fu, fv = (u - u0)[..., None], (v - v0)[..., None]
    samp = (A[v0, u0] * (1 - fu) + A[v0, u0 + 1] * fu) * (1 - fv) + (A[v0 + 1, u0] * (1 - fu) + A[v0 + 1, u0 + 1] * fu) * fv
    col[face] = samp[face]
    st = (kind > 0) & ~face
    Est = np.zeros(rx.shape + (3,), np.float32)
    for k in range(len(EP)):
        vx, vy, vz = hx - EP[k][0], hy - EP[k][1], hz - EP[k][2]
        d2 = np.maximum(vx * vx + vy * vy + vz * vz, .2); dd = np.sqrt(d2)
        cosE = np.clip((vx * NV[0] + vz * NV[2]) / dd, 0, None)
        cosS = np.clip(-(nrmv[..., 0] * vx + nrmv[..., 1] * vy + nrmv[..., 2] * vz) / dd, 0, None)
        Est += (cosE * cosS / d2)[..., None] * EI[k]
    # (the night, and the lit mist round the board, from all round: more on what faces us and down to the glowing mist)
    amb = np.array([.006, .008, .014], np.float32) * (1 + .6 * (nrmv[..., 1:2] > .5)) + np.array([.012, .011, .016], np.float32) * (1 + .8 * (nrmv[..., 1:2] < -.5)) * ENV('FAMB', .8)
    albs = np.where(kind[..., None] == 4, .2, np.where(kind[..., None] == 5, .18, .14))              # (dark, weathered steel)
    col[st] = (albs * (Est / math.pi + amb))[st]
    rim = (kind == 1) & ~face & (np.abs(lc_) < 1e-3)
    col[rim] = col[rim] + np.array([.03, .04, .07], np.float32)
    cov = (kind > 0).astype(np.float32)
    def down(a):
        hh, ww = a.shape[0] // SS, a.shape[1] // SS
        return a.reshape(hh, SS, ww, SS, *a.shape[2:]).mean((1, 3))
    bc = down(col * cov[..., None]); ba = down(cov); bf = down(face.astype(np.float32) * cov)
    bc = np.where(ba[..., None] > 1e-4, bc / np.maximum(ba[..., None], 1e-4), 0)
    soft = lambda a_, s_: gaussian_filter(a_.astype(np.float32), s_)
    bc = np.stack([soft(bc[..., i], .7) for i in range(3)], -1); ba = soft(ba, .6)
    # the near stalks (the photograph's own, darker than the mist behind them) stay in front of the legs
    Lb = lum[BY0p:BY1p, BX0:BX1]
    stalk = np.clip((gaussian_filter(Lb, 5) - Lb - .012) / .03, 0, 1) * (yy[BY0p:BY1p, BX0:BX1] > yfoot - 2)
    ba = ba * (1 - stalk)
    # ── put it together ──
    base = N + SURF * TB[..., None]
    out = base.copy()
    sl = (slice(BY0p, BY1p), slice(BX0, BX1))
    out[sl] = out[sl] * (1 - ba[..., None]) + bc * ba[..., None] * TB[sl][..., None]
    COV = np.zeros((H, W), np.float32); COV[sl] = ba
    out = out + GL
    # the lens: a little of every bright thing spreads, the brightest most (the neon, the white words)
    em_ = np.zeros_like(out); em_[sl] = bc * (bf * ba)[..., None] * TB[sl][..., None]
    hot = np.clip(em_ - .5, 0, None)
    out = out + np.stack([gaussian_filter(em_[..., i], 2.0) * .06 + gaussian_filter(em_[..., i], 8) * .05
                          + gaussian_filter(hot[..., i], 1.4) * .35 + gaussian_filter(hot[..., i], 5) * .22 + gaussian_filter(hot[..., i], 18) * .1
                          + gaussian_filter(em_[..., i], 45) * .1 * ENV('FWIDE', 1)
                          for i in range(3)], -1) * ENV('FBLOOM', 1.6)
    # grain: the photograph's own in its dark sky; a sensor's noise grows with the light, so more on the lit face
    N8 = lin2srgb(N); sk = N8[30:150, 200:1100].mean(-1)
    GR = float(np.clip((sk - gaussian_filter(sk, 1.5)).std(), .003, .02)); print('grain', round(GR, 4))
    o8 = lin2srgb(out)
    newl = np.clip((o8 - N8) * 6, 0, 1).mean(-1)
    rng = np.random.default_rng(11)
    gl = rng.standard_normal((H, W)).astype(np.float32); gc = rng.standard_normal((H, W, 3)).astype(np.float32)
    amp = GR * newl + .022 * np.sqrt(np.clip(lum_of(out), 0, 1)) * (COV > .05)
    o8 = o8 + (gaussian_filter(gl, .45) * 1.6)[..., None] * amp[..., None] + gaussian_filter(gc, (.6, .6, 0)) * (amp * .5)[..., None]
    img = Image.fromarray((np.clip(o8, 0, 1) * 255 + .5).astype(np.uint8))
    SUF = os.environ.get('FSUF', '')
    img.save(os.path.join(OUT, 'forest' + SUF + '.webp'), quality=78, method=6)
    sky_outputs(o8, lum, SUF)
    pw = round(H * .46); x0 = max(0, min(W - pw, round(RIGHT - 100 - pw / 2)))         # (narrow, so any upright phone sees the whole board)
    if not SUF: img.crop((x0, 0, x0 + pw, H)).save(os.path.join(OUT, 'forest-p.webp'), quality=76, method=6)
    # the share of each pixel's light that is the board's (for the flicker), only where it's a good part of it
    lo, hi = gaussian_filter(lum_of(N), 2), gaussian_filter(lum_of(out), 2)
    frac = np.clip((hi - lo * (1 - COV)) / np.maximum(hi, 1e-5), 0, 1); frac = np.where(hi > 1e-4, frac, 0)
    k_ = np.clip((frac - .2) / .3, 0, 1); frac = frac * k_ * k_ * (3 - 2 * k_)
    ys, xs = np.where(frac > .02)
    DX0, DY0, DX1, DY1 = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
    DX0 -= DX0 % 2; DY0 -= DY0 % 2; DX1 += DX1 % 2; DY1 += DY1 % 2
    dim = np.zeros((DY1 - DY0, DX1 - DX0, 4), np.uint8); dim[..., 3] = (frac[DY0:DY1, DX0:DX1] * 255 + .5).astype(np.uint8)
    Image.fromarray(dim, 'RGBA').resize(((DX1 - DX0) // 2, (DY1 - DY0) // 2), Image.LANCZOS).save(os.path.join(OUT, 'forest' + SUF + '-dim.webp'), quality=70, method=6)
    # the clock's window: a projective map from the window (u across, v down, 0..1) to the photograph's pixels
    a0 = -FW / 2 + win['u0']; a1 = -FW / 2 + win['u1']; y0 = BY0 + FR + FH - win['v0']; y1 = BY0 + FR + FH - win['v1']
    src = [(0, 0), (1, 0), (1, 1), (0, 1)]
    dst = [proj(world(a0, y0, 0, XC)), proj(world(a1, y0, 0, XC)), proj(world(a1, y1, 0, XC)), proj(world(a0, y1, 0, XC))]
    M = []; bvec = []
    for (u_, v_), (X_, Y_) in zip(src, dst):
        M.append([u_, v_, 1, 0, 0, 0, -u_ * X_, -v_ * X_]); bvec.append(X_)
        M.append([0, 0, 0, u_, v_, 1, -u_ * Y_, -v_ * Y_]); bvec.append(Y_)
    hm = list(np.linalg.solve(np.array(M), np.array(bvec))) + [1.0]
    wc = (lambda p: (float(TB[int(p[1]), int(p[0])])))(dst[0])
    print('LAYOUT', json.dumps({ 'w':W, 'h':H, 'win':[round(v_, 6) for v_ in hm], 'wm':[round(win['u1'] - win['u0'], 3), round(win['v1'] - win['v0'], 3)],
        'quad':[[round(p[0], 1), round(p[1], 1)] for p in dst], 'haze':round(wc, 2), 'dim':[DX0, DY0, DX1 - DX0, DY1 - DY0], 'p':[x0, pw],
        'board':[BX0, BY0p, BX1, BY1p], 'face':[[round(v_, 1) for v_ in proj(world(a_, y_, 0, XC))] for a_, y_ in ((-FW / 2, BY0 + FR + FH), (FW / 2, BY0 + FR + FH), (FW / 2, BY0 + FR), (-FW / 2, BY0 + FR))] }))
    if PREV:
        img.crop((1400, 40, 1920, 760)).resize((780, 1080), Image.LANCZOS).save(os.path.join(PREV, 'forest-zoom.jpg'), quality=90)
        img.save(os.path.join(PREV, 'forest-full.jpg'), quality=90)

def sky_outputs(o8, lum, SUF):
    """The sky, for its clouds to drift (surreal.js): the sky over the left and middle (where the page sits), with the pines
    (and a few pixels round them) painted out of it, so nothing dark is dragged across, padded both sides; and, once, where
    the sky shows clear of the trees (a mask: nothing at the pines' edges, which stay exactly as photographed)."""
    from scipy.ndimage import binary_erosion, binary_dilation
    SX, SY, PAD = 1400, 470, 40
    sk8 = o8[:SY, :SX]
    L_ = lum[:SY, :SX]
    trees = binary_dilation(L_ < .21, iterations=3)
    hard = (~trees).astype(np.float32)
    num = np.stack([gaussian_filter(sk8[..., i] * hard, 18) for i in range(3)], -1); den = gaussian_filter(hard, 18)[..., None]
    strip = sk8 * hard[..., None] + num / np.maximum(den, 1e-3) * (1 - hard[..., None])
    strip = np.concatenate([strip[:, PAD:0:-1], strip, strip[:, -2:-PAD - 2:-1]], 1)
    Image.fromarray((np.clip(strip, 0, 1) * 255 + .5).astype(np.uint8)).save(os.path.join(OUT, 'forest' + SUF + '-sky.webp'), quality=82, method=6)
    if not SUF:
        core = binary_erosion(L_ > .22, iterations=4).astype(np.float32)
        sm_ = gaussian_filter(core, 1.5) * core                                  # (soft inside, exactly nothing at the edges)
        yy_, xx_ = np.mgrid[0:SY, 0:SX].astype(np.float32)
        sm_ = sm_ * np.clip((SX - xx_) / 160, 0, 1) * np.clip((SY - yy_) / 60, 0, 1)
        mk_ = np.zeros((SY, SX, 4), np.uint8); mk_[..., 3] = (sm_ * 255 + .5).astype(np.uint8)
        Image.fromarray(mk_, 'RGBA').save(os.path.join(OUT, 'forest-skym.webp'), lossless=True, method=6)

def sky_only():
    """(FSKY=1: just the sky's files, from a picture already rendered)"""
    SUF = os.environ.get('FSUF', '')
    o8 = np.asarray(Image.open(os.path.join(OUT, 'forest' + SUF + '.webp')).convert('RGB'), np.float32) / 255
    lum = lum_of(srgb2lin(Image.open(os.path.join(SRC, 'su-forest.jpg')).convert('RGB')))
    sky_outputs(o8, lum, SUF)

if __name__ == '__main__':
    if os.environ.get('FSKY'): sky_only()
    else: main()
