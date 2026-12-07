"""Cybergrunge: a plate's print step. A greyscale picture in, the web picture out: a one-ink halftone on the plate's red,
the way the sheet's pictures are printed (a 45 degree dot screen over a little continuous tone, a hard poster curve, faint
scan lines; the screen tools/dystopia's art is made for). The same file serves the night and the day sheet: the plate is
its own ink on its own ground, whatever the paper.

The dots are made at the size the picture is shown, so two files are written: <name>.webp for the larger size and
<name>-s.webp for the smaller (a finer screen). skins/grunge.css lays them over the page's placeholder (--gr-plate, and
--gr-eye for Home's second plate; center / cover, --gr-plate-pos moves the part kept).

usage: py -I tools/grunge/plate.py <grey image> <name> [x0,y0,x1,y1] [--sizes W:PITCH,W:PITCH] [--lift] [--tone T] [--quality Q]
       (numpy + Pillow)
       x0,y0,x1,y1   the part of the image to print, in its own pixels (all of it if left out)
       --sizes       the two files' widths and their screens' pitches, px of the file (1400:4.3,800:3.3 if left out)
       --lift        for a dark picture (a lit object in a dark room): the shadows are opened, the edges hardened and
                     the ink held under solid for everything but the brightest light, instead of the poster curve
       --tone        the share of continuous tone under the dots (0.4 if left out; more keeps a small picture's detail)
       --quality     the WebP quality (40 if left out; a small file can afford more)

Home's two plates:
  py -I tools/grunge/plate.py home-raw7.png home
  py -I tools/grunge/plate.py eyeball-2x1-fade.png eye 0,150,2400,1073 --lift --sizes 468:2.6,300:2.3 --tone 0.6 --quality 72
(the eyeball is tools/grunge/eyeball.py's render, framed 2 : 1 and faded to black by eyeball_print.py; the box here cuts
it to the second plate's 2.6 : 1)"""
import os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(ROOT, 'images', 'grunge')
WIDE, SMALL = 1400, 800
CELL = {WIDE: 4.3, SMALL: 3.3}       # the screen's pitch, px of the file
QUALITY = 40
# the plate's ink, from none (the plate's dark ground) to all of it
STOPS = [(0, (10, 2, 5)), (0.3, (118, 8, 30)), (0.6, (212, 28, 54)), (0.85, (255, 118, 108)), (1, (255, 214, 190))]

def ramp(t, stops=STOPS):
    t = np.clip(t, 0, 1); xs = [s[0] for s in stops]
    return np.stack([np.interp(t, xs, [s[1][k] for s in stops]) for k in range(3)], -1)

def halftone(g, cell, ang=45, soft=0.10, grain=0.10, seed=7):
    """g: 0 (dark) to 1 (light). Returns 1 where the paper shows and 0 where a dot is."""
    rng = np.random.default_rng(seed); h, w = g.shape
    y, x = np.mgrid[0:h, 0:w].astype(float); a = np.deg2rad(ang)
    u = (x * np.cos(a) + y * np.sin(a)) / cell; v = (-x * np.sin(a) + y * np.cos(a)) / cell
    d = np.sqrt((u - np.round(u)) ** 2 + (v - np.round(v)) ** 2) / 0.7071      # 0 at a dot's centre, 1 at its cell's corner
    ink = 1 - g + rng.normal(0, grain, g.shape)                                # how much ink this spot wants
    return 1 - np.clip((ink - d) / soft + 0.5, 0, 1)

def blur(a, sigma):
    """a Gaussian blur (in the frequency domain, on a mirrored copy so the edges do not wrap)"""
    h, w = a.shape; b = np.pad(a, ((0, h), (0, w)), mode='symmetric')
    fy = np.fft.fftfreq(2 * h)[:, None]; fx = np.fft.rfftfreq(2 * w)[None, :]
    return np.fft.irfft2(np.fft.rfft2(b) * np.exp(-2 * (np.pi * sigma) ** 2 * (fy ** 2 + fx ** 2)), s=b.shape)[:h, :w]

def lift(g, px, gamma=0.75, sharp=0.9, top=0.83):
    """the curve for a dark picture, the one tools/grunge/eyeball_print.py worked out for the eyeball (printed straight,
    its cables and the lower half of the ball are lost in the plate's ground): black point to the ground, an unsharp mask
    so a seam a dot wide still breaks the screen, the shadows opened (gamma), and solid ink kept for the brightest light
    alone (everything else stops at top). px: the picture's width as a share of 700, which the mask's radius follows."""
    lo, hi = np.percentile(g, 0.5), np.percentile(g, 99.8)
    t = np.clip((g - lo) / (hi - lo), 0, 1)
    t = np.clip(t + sharp * (t - blur(t, 2.4 * px)), 0, 1)
    s = np.clip((t - 0.86) / 0.125, 0, 1)
    return top * t ** gamma + (1 - top) * s * s * (3 - 2 * s)

def print_plate(grey, w, cell, lifted=False, tone=0.4):
    h = round(w * grey.height / grey.width)
    g = np.asarray(grey.resize((w, h), Image.LANCZOS), float) / 255
    if lifted: g = lift(g, w / 700)
    else:
        g = np.clip((g - 0.04) / 0.72, 0, 1) ** 0.85
        g = g * g * (3 - 2 * g)                                                # the poster curve
    t = (1 - tone) * halftone(g, cell) + tone * g                              # a little continuous tone under the dots
    rgb = ramp(t) * (1 - (np.arange(h) % 3 == 0)[:, None, None] * 0.06)        # faint scan lines
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))

def main():
    args = sys.argv[1:]; opt = {'sizes': '%d:%s,%d:%s' % (WIDE, CELL[WIDE], SMALL, CELL[SMALL]), 'tone': '0.4', 'quality': str(QUALITY)}
    lifted = '--lift' in args
    if lifted: args.remove('--lift')
    for k in list(opt):
        if '--' + k in args: i = args.index('--' + k); opt[k] = args[i + 1]; del args[i:i + 2]
    if len(args) < 2: print(__doc__); return
    src = Image.open(args[0]); name = args[1]
    if src.mode.startswith('I'):                                              # a 16-bit picture (convert('L') would clip it white)
        grey = Image.fromarray(np.clip(np.asarray(src, np.float32) / 257.0, 0, 255).astype(np.uint8))
    else: grey = src.convert('L')
    if len(args) > 2: grey = grey.crop(tuple(int(v) for v in args[2].split(',')))
    sizes = [(int(s.split(':')[0]), float(s.split(':')[1])) for s in opt['sizes'].split(',')]
    os.makedirs(OUT, exist_ok=True)
    for (w, cell), suffix in zip(sizes, ('', '-s')):
        im = print_plate(grey, w, cell, lifted, float(opt['tone'])); p = os.path.join(OUT, name + suffix + '.webp')
        im.save(p, 'WEBP', quality=int(opt['quality']), method=6)
        print('%s  %d x %d  %d bytes' % (os.path.relpath(p, ROOT), im.width, im.height, os.path.getsize(p)))

if __name__ == '__main__': main()
