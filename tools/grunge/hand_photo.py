"""Cybergrunge: Revision's plate (the slab; it moves on when a better picture for Revision comes). A photograph of a hand writing in pencil, with its two front digits (the one hooked
over the pencil and the long one under it, which a viewer reads as the pointer and the thumb) taken out and the
mechanical hand's index and thumb (tools/grunge/hand.py, pose 'photo') set in their place. Everything else stays the
photograph: the pencil, the curled finger with its ring, the back of the hand, the paper.

  py -I tools/grunge/hand_photo.py <photo.jpg> <index render> <thumb render> <out folder> [--check]

<photo.jpg> is Poppy Thomas Hill's "Close-up photo of a pencil" (Pexels 6547044, 5616 x 3744; see PHOTO-LOG.md). The
render folders each hold hand-<pose>-x.png and its -mask.png. The index is posed and seen as the photo's own pointer is
(pose 'photo2' and this camera were fitted to its traced outline by tools/grunge/hand_fit.py: joints, camera, then one
uniform scale and turn, nothing stretched; its middle knuckle lies above the picture); the thumb from its own side:

  HAND_PADRIB=1 HAND_CAM=x HAND_CAMX="-146.56,30.11,317.6,-5.17,13.06,62.56,160" HAND_ONLY=index HAND_WORLD=0.5 HAND_TOP=110 \
    blender -b --factory-startup -P tools/grunge/hand.py -- <index render> 96 100 render photo2
  HAND_CAM=x HAND_CAMX="-100,12,760,62,6,30,160" HAND_ONLY=thumb HAND_WORLD=0.5 HAND_TOP=110 \
    blender -b --factory-startup -P tools/grunge/hand.py -- <thumb render> 96 60 render photo

Writes hand-plate.png (grey, 16-bit: the plate's source, mirrored so the hand comes in from the right and the point
writes towards the page's name, on the plate's left) and, with --check, hand-plate-check.jpg (the outlines over the photo).
Then (the slab, and a closer cut of the hand for a phone's band, renamed to revision-s.webp):
  py -I tools/grunge/plate.py <out>/hand-plate.png revision 0,0,3369,1300
  py -I tools/grunge/plate.py <out>/hand-plate.png revision-hand 1600,300,3369,1100 --sizes 800:3.3,400:2.6
"""
import sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

PREV_W = 1400.0                      # every point below is in a 1400 px wide copy of the photo
WORK_W = 2808                        # the work is done at half the photo's size
RENDER_W = 1440.0                    # and every render point in the render's own pixels (60 %: 1440 x 1080)

# the photo's parts (outlines)
# the pointer, traced: the top edge, its lit side, the tip, and its shaded underside down to the pencil's top facet
IDX = [(314, 0), (536, 0), (565, 21), (594, 58), (607, 100), (619, 137), (627, 175), (644, 208), (665, 237), (682, 262),
       (690, 292), (696, 317), (699, 330), (690, 338), (665, 340), (640, 338), (623, 335), (607, 329), (585, 318),
       (565, 308), (545, 295), (532, 283), (511, 258), (486, 225), (469, 194), (451, 174), (429, 151), (395, 122),
       (357, 83), (340, 54), (326, 34)]
THB = [(0, 268), (120, 272), (230, 280), (330, 286), (430, 300), (520, 320), (600, 345), (650, 360), (674, 385),
       (670, 427), (640, 447), (560, 452), (470, 454), (380, 452), (300, 447), (230, 442), (120, 432), (0, 430)]
RING = [(0, 432), (120, 434), (230, 444), (300, 449), (380, 454), (470, 456), (540, 462), (565, 478), (548, 502),
        (470, 540), (380, 572), (300, 580), (200, 574), (120, 568), (75, 545), (0, 525)]
BACK = [(0, 0), (120, 0), (250, 112), (380, 232), (445, 292), (330, 287), (230, 281), (120, 273), (0, 269)]   # the hand's back, over the thumb's root
PENBAND = [(100, 0), (255, 0), (778, 440), (748, 474), (705, 466)]          # the barrel's run (orange inside it is the pencil)
TIPCONE = [(745, 442), (770, 470), (862, 572), (850, 576), (742, 486), (720, 452)]     # the sharpened wood and the lead
# each digit: two render points and where they go in the photo (the knuckle's pivot, the tip)
FIT = {'index': (((360, 270), (420.6, -197.4)), ((1080, 810), (629.4, 459.5))),     # (pose photo2 and its camera, fitted: a uniform scale)
       'thumb': (((225, 510), (-18, 339)), ((1045, 578), (672, 405)))}      # (its root is beyond the picture's edge)
BEYOND = [(0, -20), (95, -20), (560, 352), (520, 322), (430, 302), (330, 288), (230, 282), (120, 274), (0, 270)]   # the digit beyond the pencil
SHADE = 0.74                         # how far it is darkened
PINCH = (680, 370)                   # where the light is: the two mechanical tips on the pencil
BURN, GAMMA, PAPER_BURN = 0.36, 1.35, 0.42            # how far the paper is burnt down at the band's far end; the print's mid-tones darkened
EXTEND = 0.20                        # paper added on the side away from the hand, as a share of the photo's width


def gblur(a, s):
    """a Gaussian blur of a float array (three box blurs, each way)"""
    if s <= 0: return a
    r = max(1, int(round(s * 0.87)))
    for ax in (0, 1):
        for _ in range(3):
            p = np.pad(a, [(r + 1, r) if i == ax else (0, 0) for i in range(2)], mode='edge')
            c = np.cumsum(p, axis=ax, dtype=np.float64)
            a = ((np.take(c, range(2 * r + 1, c.shape[ax]), axis=ax) - np.take(c, range(0, c.shape[ax] - 2 * r - 1), axis=ax)) / (2 * r + 1)).astype(np.float32)
    return a


def poly_mask(pts, k, size, blur=0.0):
    m = Image.new('L', size, 0)
    ImageDraw.Draw(m).polygon([(x * k, y * k) for x, y in pts], fill=255)
    return gblur(np.asarray(m, np.float32) / 255.0, blur)


def push_pull(img, known):
    """fill the unknown pixels from the known ones round them (a pyramid: averaged down, then filled back up)"""
    levels = [(img * known, known)]
    while min(levels[-1][0].shape) > 4:
        v, w = levels[-1]
        h2, w2 = v.shape[0] // 2 * 2, v.shape[1] // 2 * 2
        v = v[:h2, :w2].reshape(h2 // 2, 2, w2 // 2, 2).sum((1, 3)); w = w[:h2, :w2].reshape(h2 // 2, 2, w2 // 2, 2).sum((1, 3))
        levels.append((v, w))
    fill = levels[-1][0] / np.maximum(levels[-1][1], 1e-6)
    for v, w in reversed(levels[:-1]):
        up = np.asarray(Image.fromarray(fill.astype(np.float32)).resize((v.shape[1], v.shape[0]), Image.BILINEAR))
        a = np.clip(w, 0, 1); own = v / np.maximum(w, 1e-6)
        fill = own * a + up * (1 - a)
    return fill


def rebuild_pencil(grey, orange, gone, cone_t_pt):
    """the stretch of barrel the photo's fingertip hid: a hexagonal bar, so each line along it is one shade. The bar's
    axis and width come from the orange that shows; each hidden pixel takes the median shade of its line across the bar"""
    ys, xs = np.nonzero(orange > 0.5)
    P = np.stack([xs, ys], 1).astype(np.float64); c = P.mean(0)
    u = np.linalg.svd(P - c, full_matrices=False)[2][0]
    if u[0] < 0: u = -u                                          # towards the point (right and down)
    n = np.array([-u[1], u[0]])
    d = (P - c) @ n; lo, hi = np.percentile(d, 1.5), np.percentile(d, 98.5)   # (the skin by it glows orange here and there)
    yy, xx = np.mgrid[0:grey.shape[0], 0:grey.shape[1]]
    D = (xx - c[0]) * n[0] + (yy - c[1]) * n[1]; T = (xx - c[0]) * u[0] + (yy - c[1]) * u[1]
    t_cone = (np.asarray(cone_t_pt) - c) @ u
    bins = np.arange(np.floor(lo), np.ceil(hi) + 1)
    prof = np.array([np.median(grey[ys, xs][(d >= b0) & (d < b0 + 1)]) if ((d >= b0) & (d < b0 + 1)).any() else np.nan for b0 in bins])
    ok = ~np.isnan(prof); prof = np.interp(np.arange(len(bins)), np.nonzero(ok)[0], prof[ok])
    inside = np.clip(np.minimum(D - lo, hi - D) + 0.5, 0, 1) * (T < t_cone)
    fill = np.interp(D, bins + 0.5, prof)
    hid = inside * np.clip(gone, 0, 1) * (1 - orange)
    band = np.clip(np.minimum(D - lo, hi - D) + 1.5, 0, 1)      # the bar's run, the whole length (stray orange outside it is skin)
    return fill, hid, band


def similarity(p0, q0, p1, q1):
    """the map (scale, turn, move) taking p0 to q0 and p1 to q1, as a 2 x 3 matrix"""
    zp0, zp1, zq0, zq1 = complex(*p0), complex(*p1), complex(*q0), complex(*q1)
    a = (zq1 - zq0) / (zp1 - zp0); b = zq0 - a * zp0
    return np.array([[a.real, -a.imag, b.real], [a.imag, a.real, b.imag]])


def place(render, mask, M, size):
    """the render and its mask, carried by M (render px -> work px) onto a canvas of the work's size"""
    Mi = np.linalg.inv(np.vstack([M, [0, 0, 1]]))[:2]
    data = tuple(Mi.ravel())
    r = Image.fromarray(render).transform(size, Image.AFFINE, data, Image.BICUBIC)
    m = Image.fromarray((mask * 255).astype(np.uint8)).transform(size, Image.AFFINE, data, Image.BILINEAR)
    return np.asarray(r, np.float32), np.asarray(m, np.float32) / 255.0


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    photo_p, idir, tdir, out = args[:4]; os.makedirs(out, exist_ok=True)
    ph = Image.open(photo_p).convert('RGB')
    H = round(ph.height * WORK_W / ph.width); size = (WORK_W, H)
    ph = ph.resize(size, Image.LANCZOS)
    rgb = np.asarray(ph, np.float32) / 255.0
    grey = rgb @ np.array([0.30, 0.55, 0.15], np.float32)       # (the orange barrel prints a little darker than skin)
    k = WORK_W / PREV_W

    # the pencil: its orange, and the cone at its point
    r_, g_, b_ = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    pen = ((r_ - b_ > 0.28) & (r_ > 0.55) & (g_ > 0.25)).astype(np.float32) * (poly_mask(PENBAND, k, size) > 0.5)   # (skin by it glows orange too)
    pen = np.maximum(pen, poly_mask(TIPCONE, k, size))
    pen = np.asarray(Image.fromarray((pen * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255.0
    idx = np.asarray(Image.fromarray((poly_mask(IDX, k, size) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9)), np.float32) / 255.0
    idx = gblur(idx, 2.0); thb = poly_mask(THB, k, size, 2.0); ring = poly_mask(RING, k, size, 1.5)

    orange = ((r_ - b_ > 0.28) & (r_ > 0.55) & (g_ > 0.25) & (poly_mask(PENBAND, k, size) > 0.5)).astype(np.float32)
    fill, hid, band = rebuild_pencil(grey, orange, idx, (TIPCONE[0][0] * k, TIPCONE[0][1] * k))   # (only the fingertip on top hid any)
    pen = np.maximum(pen * np.maximum(band, poly_mask(TIPCONE, k, size)), hid)   # (and it lies in front of the thumb like the rest of it)
    # the photo without its two digits: filled from the paper round them (only the paper: no skin smeared in)
    gone = np.clip(idx + thb - pen, 0, 1)
    paper = ((b_ - r_ > -0.03) & (grey > 0.55)).astype(np.float32)
    base = push_pull(grey, paper * (gone < 0.02))
    rng = np.random.default_rng(3)
    grain = gblur(rng.normal(0, 1, (H, WORK_W)).astype(np.float32), 0.7)
    base = grey * (1 - gone) + (base + grain * 0.006) * gone
    base = base * (1 - hid) + (fill + grain * 0.006) * hid

    # the renders
    out_img = base.copy()
    layers = {}
    for name, rdir in (('thumb', tdir), ('index', idir)):
        fn = sorted(f for f in os.listdir(rdir) if f.startswith('hand-') and f.endswith('-x.png'))[0]   # (whichever pose it was)
        ren = np.asarray(Image.open(os.path.join(rdir, fn)), np.float32) / 65535.0
        m_ = np.asarray(Image.open(os.path.join(rdir, fn[:-4] + '-mask.png')))
        if m_.ndim == 3: m_ = m_[..., 0]
        m = m_.astype(np.float32) / (255.0 if m_.dtype == np.uint8 else 65535.0)
        rk = ren.shape[1] / RENDER_W
        ren = np.clip((ren - 0.04) * 1.55, 0, 1) ** 0.85         # to the photo's light: the satin shells as bright as the skin's shade
        (p0, q0), (p1, q1) = FIT[name]
        M = similarity((p0[0] * rk, p0[1] * rk), (q0[0] * k, q0[1] * k), (p1[0] * rk, p1[1] * rk), (q1[0] * k, q1[1] * k))
        r, a = place(ren.astype(np.float32), m, M, size)
        r = gblur(r, 1.1); a = gblur(a, 0.8)                     # the photo's hand is a little soft
        layers[name] = (r, a)
    r, a = layers['thumb']; out_img = out_img * (1 - a) + r * a
    back = poly_mask(BACK, k, size, 1.5)
    keep = np.maximum(np.maximum(ring, back), pen)               # the ring finger, the hand's back and the pencil lie in front of the thumb
    out_img = out_img * (1 - keep) + grey * keep
    # the pale digit beyond the pencil, between the two metal ones, put into the hand's shadow: lit, it reads as the
    # real pointer still lying under the metal one
    tv = layers['thumb'][1] * (1 - keep)
    shade = gblur(poly_mask(BEYOND, k, size), 28.0) * (1 - pen) * (1 - tv)
    out_img = out_img * (1 - SHADE * shade)
    r, a = layers['index']; out_img = out_img * (1 - a) + r * a
    hand = np.maximum.reduce([layers['thumb'][1], a, keep, poly_mask(BACK, k, size)])   # everything that is not the paper

    if '--check' in sys.argv:
        c = Image.fromarray((np.clip(out_img, 0, 1) * 255).astype(np.uint8)).convert('RGB'); d = ImageDraw.Draw(c)
        for pts, col in ((IDX, (255, 0, 0)), (THB, (0, 160, 255)), (RING, (0, 200, 0)), (BACK, (200, 0, 200)), (TIPCONE, (255, 160, 0))):
            d.line([(x * k, y * k) for x, y in pts + pts[:1]], fill=col, width=3)
        c.thumbnail((1400, 1400)); c.save(os.path.join(out, 'hand-plate-check.jpg'), quality=85)

    # more paper beyond the point (the same paper: its far column's light, with the photo's grain), then mirror
    ext = int(WORK_W * EXTEND)
    edge = gblur(out_img[:, -8:].mean(1, keepdims=True), 30.0)                   # the photo's last column of paper, smoothed down its length
    hp = out_img[:, -400:] - gblur(out_img[:, -400:], 3.0)
    grain2 = gblur(rng.normal(0, 1, (H, ext)).astype(np.float32), 0.7)
    grain2 *= 0.7 * float(hp[H // 3: 2 * H // 3].std()) / max(float(grain2.std()), 1e-6)      # the photo's own grain
    paper = edge + grain2
    full = np.concatenate([out_img, paper], 1)[:, ::-1]
    hand = np.concatenate([hand, np.zeros_like(paper)], 1)[:, ::-1]
    # printed, the white paper would be a glare of ink: it is burnt down away from the hand (a darkroom's vignette), so
    # the band reads dark and the metal and the skin take the light
    Hf, Wf = full.shape; cx = Wf - 1 - PINCH[0] * k; cy = PINCH[1] * k
    yy, xx = np.mgrid[0:Hf, 0:Wf]
    r = np.hypot(xx - cx, (yy - cy) * 1.3) / Wf
    sm = np.clip((r - 0.16) / (0.80 - 0.16), 0, 1); sm = sm * sm * (3 - 2 * sm)
    full = np.clip(full, 0, 1) * (1 - BURN * sm)
    soft = np.clip(gblur(hand, 6.0), 0, 1)                           # and the paper burnt down evenly, right up to the hand (no pool shaped like it)
    full = full * (1 - PAPER_BURN * (1 - soft))
    full = full ** GAMMA
    Image.fromarray((np.clip(full, 0, 1) * 65535).astype(np.uint16)).save(os.path.join(out, 'hand-plate.png'))
    print('written', full.shape[1], 'x', full.shape[0], 'to', out)


if __name__ == '__main__':
    main()
