"""Cybergrunge: each page's name, cut into its plate. Step two of two: the corners and the masks.
tools/grunge/words.mjs set the names (Anybody, wdth 50 / wght 900, squeezed) as white-on-black PNGs. Here every outer corner
is rounded to OUTER and every inner one to INNER, so the letters go with the plate's rounded corner, and each name is traced
and written as one small vector mask, images/grunge/w-<page>.svg, which skins/grunge.css colours with the sheet's ink (so one
file serves the night and the day sheet).

  outer corners: an opening by a disk of radius OUTER (what a disk that size cannot reach inside a letter is taken off: the
                 corners, and nothing else, as no stroke here is thinner than two radii)
  inner corners: a closing by a disk of radius INNER, of which only the small fillets are kept: the closing also fills every
                 slit narrower than two radii (the counters and the gaps between letters are 8 to 10 px wide here), and
                 those fills, being long, are thrown away again

usage: py -I tools/grunge/words.py <work folder>          (numpy + Pillow; the folder words.mjs wrote to)
prints each mask's size and its width / height, which grunge.css needs (--gr-ar)."""
import json, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(ROOT, 'images', 'grunge')
OUTER = 0.034          # the outer corners' radius, as a share of the capitals' height
INNER = 0.016          # the inner corners' radius, the same way
TOL = 0.6              # how far, in px of the working size, a traced outline may stray from the (smoothed) pixels' edge

def disk_sum(a, r):
    """how many pixels of a lie within r of each pixel (FFT; the PNGs have a black border wider than any r used here)"""
    n = int(np.ceil(r)); y, x = np.mgrid[-n:n + 1, -n:n + 1]; d = (x * x + y * y <= r * r).astype(float)
    k = np.zeros(a.shape); k[:2 * n + 1, :2 * n + 1] = d; k = np.roll(k, (-n, -n), (0, 1))
    return np.fft.irfft2(np.fft.rfft2(a.astype(float)) * np.fft.rfft2(k), a.shape), d.sum()

def dilate(a, r): s, _ = disk_sum(a, r); return s > 0.5
def erode(a, r): s, n = disk_sum(a, r); return s > n - 0.5

def fillets(fill, longest):
    """the parts of fill (a mask) that are no longer than longest either way: the corners' fillets, not the filled slits"""
    H, W = fill.shape; parent = []; box = []                 # union-find over the rows' runs
    def find(i):
        while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
        return i
    prev = []; runs = []
    for y in range(H):
        row = fill[y]
        if not row.any(): prev = []; continue
        d = np.diff(np.concatenate(([0], row.view(np.int8), [0]))); s = np.nonzero(d == 1)[0]; e = np.nonzero(d == -1)[0]
        cur = []
        for x0, x1 in zip(s.tolist(), e.tolist()):
            i = len(parent); parent.append(i); box.append([x0, x1, y, y + 1]); cur.append((x0, x1, i)); runs.append((y, x0, x1, i))
            for a0, a1, j in prev:
                if a0 < x1 and x0 < a1:
                    ri, rj = find(i), find(j)
                    if ri != rj:
                        parent[ri] = rj; b, c = box[rj], box[ri]; box[rj] = [min(b[0], c[0]), max(b[1], c[1]), min(b[2], c[2]), max(b[3], c[3])]
        prev = cur
    out = np.zeros_like(fill)
    for y, x0, x1, i in runs:
        b = box[find(i)]
        if b[1] - b[0] <= longest and b[3] - b[2] <= longest: out[y, x0:x1] = True
    return out

def loops(a):
    """the outlines of a, as closed runs of pixel corners, ink on the left"""
    p = np.pad(a, 1); nxt = {}
    ys, xs = np.nonzero(p[1:, :] != p[:-1, :])              # an edge along the top of row y+1, between x and x+1
    for y, x in zip(ys.tolist(), xs.tolist()):
        if p[y + 1, x]: nxt.setdefault((x + 1, y + 1), []).append((x, y + 1))    # ink below: run right to left
        else: nxt.setdefault((x, y + 1), []).append((x + 1, y + 1))             # ink above: run left to right
    ys, xs = np.nonzero(p[:, 1:] != p[:, :-1])              # an edge down the left of column x+1, between y and y+1
    for y, x in zip(ys.tolist(), xs.tolist()):
        if p[y, x + 1]: nxt.setdefault((x + 1, y), []).append((x + 1, y + 1))    # ink to the right: run downwards
        else: nxt.setdefault((x + 1, y + 1), []).append((x + 1, y))             # ink to the left: run upwards
    out = []
    while nxt:
        start = next(iter(nxt)); cur = start; prev = None; run = [start]
        while True:
            opts = nxt[cur]
            if len(opts) == 1 or prev is None: b = opts.pop(0)
            else:                                            # two outlines meet at a corner: take the turn that keeps them apart
                dx, dy = cur[0] - prev[0], cur[1] - prev[1]
                opts.sort(key=lambda q: (q[0] - cur[0]) * dy - (q[1] - cur[1]) * dx); b = opts.pop(0)
            if not opts: del nxt[cur]
            prev, cur = cur, b
            if cur == start: break
            run.append(cur)
        out.append(np.array(run, float) - 1)                 # back out of the padding
    return out

def simplify(pts, tol):
    """Douglas-Peucker on a closed run"""
    n = len(pts)
    if n < 4: return pts
    far = int(np.argmax(((pts - pts[0]) ** 2).sum(1)))
    keep = np.zeros(n + 1, bool); ring = np.vstack([pts, pts[:1]]); keep[[0, far, n]] = True
    stack = [(0, far), (far, n)]
    while stack:
        i, j = stack.pop()
        if j - i < 2: continue
        a, b = ring[i], ring[j]; seg = ring[i + 1:j]; d = b - a; L = np.hypot(*d)
        dist = np.abs(d[0] * (seg[:, 1] - a[1]) - d[1] * (seg[:, 0] - a[0])) / L if L else np.hypot(*(seg - a).T)
        k = int(np.argmax(dist))
        if dist[k] > tol: m = i + 1 + k; keep[m] = True; stack += [(i, m), (m, j)]
    return ring[:-1][keep[:-1]]

def main():
    if len(sys.argv) < 2: print(__doc__); return
    work = sys.argv[1]; meta = json.load(open(os.path.join(work, 'words.json'))); cap = meta['cap']
    os.makedirs(OUT, exist_ok=True); css = []
    for pg, w in meta['words'].items():
        a = np.asarray(Image.open(os.path.join(work, 'word-%s.png' % pg)).convert('L')) > 127
        b = dilate(erode(a, OUTER * cap), OUTER * cap)                      # outer corners
        b = b | fillets(erode(dilate(b, INNER * cap), INNER * cap) & ~b, 1.5 * INNER * cap)     # inner corners
        ys, xs = np.nonzero(b); x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        b = b[y0:y1, x0:x1]; H, W = b.shape
        Image.fromarray((b * 255).astype(np.uint8)).save(os.path.join(work, 'round-%s.png' % pg))
        d = []; npts = 0
        for run in loops(b):
            run = sum(np.roll(run, k, 0) * wt for k, wt in zip((-2, -1, 0, 1, 2), (1, 4, 6, 4, 1))) / 16     # the pixels' stairs, smoothed off
            s = simplify(run, TOL); npts += len(s)
            d.append('M' + ' '.join('%d %d' % (x, y) for x, y in s.round().astype(int).tolist()) + 'z')
        svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d"><path fill-rule="evenodd" d="%s"/></svg>\n' % (W, H, ''.join(d))
        p = os.path.join(OUT, 'w-%s.svg' % pg); open(p, 'w', newline='\n').write(svg)
        lost = float((a[y0:y1, x0:x1] & ~b).sum()) / a.sum(); gained = float((b & ~a[y0:y1, x0:x1]).sum()) / a.sum()
        print('%-10s %-15s %4d x %4d  ar %.4f  %3d outlines %4d points %6d bytes   ink off %.2f%% on %.2f%%'
              % (pg, w['text'], W, H, W / H, len(d), npts, os.path.getsize(p), lost * 100, gained * 100))
        css.append('[data-pg="%s"]{--gr-ar:%.4f}' % (pg, W / H))
    print('\n'.join(css))

main()
