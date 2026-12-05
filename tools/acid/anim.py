"""Acid graphics (skins/acid.css, fx/acid.js): the chrome objects' moving frames, packed for the web; and their stills.

  python tools/acid/anim.py <renders folder> <out folder: images/acid> [heart chain star thorns]

The renders folder holds render.py's moving scenes (heart-beat/, chain-swing/, star-spin/, thorns-twirl/: numbered PNGs and a
meta.json each). Final settings used: render.py at 1600 px and 400 samples; heart 8 frames, chain 15, star 90, thorns 36 (its defaults).
The stills come from here now, not from pack.py: run pack.py's objects again and they no longer match the frames' first.

writes, for each object
  <object>.webp       the still: frame 0, cut to its outline and resized premultiplied (no fringe), with a touch of grain, as
                      pack.py used to make it. It is what the page shows with Animation off, and what it shows first: the frames
                      take over from it without a jump because frame 0 is the same picture
  <object>-anim.bin   every frame, each its own small WebP (cut to its own outline), one after another, after a header:
                        4 bytes  "ACF1"
                        4 bytes  the header's length (little-endian), then the header, JSON:
                                 W, H       the frames' common canvas, in its own pixels
                                 still      [x, y, w, h]: where the still lies on that canvas (the page lines the canvas up on
                                            the still it shows)
                                 px         the still's own width and height in pixels (its shape, as the page fits it)
                                 frames     [[offset, length, x, y, w, h], ...]: each frame's bytes (counted from the start of
                                            the file) and where it lies on the canvas
                                 kind       beat | swing | spin | twirl, and each one's settings from meta.json (the swell
                                            levels, or the angles); a twirl's centre (where the camera's axis meets the picture,
                                            on the canvas) and radius (the furthest the vine reaches from it)
                      The frames are drawn at about the size the page shows the object at on a big screen (its widest box in
                      acid.css), so each is drawn about one to one there and smaller below.

The frames' grain is one fixed pattern on the canvas, so it stays put while the object moves under it (each frame drawing its
own would shimmer)."""
import sys, os, json, struct, io, zlib
import numpy as np
from PIL import Image
import cv2

SRC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)

# object: (scene, the still's long side, the frames' long side (the still's, on their canvas), grain)
OBJECTS = {
    'heart':  ('heart-beat',   900, 600, 0.018),
    'chain':  ('chain-swing', 1000, 651, 0.018),
    'star':   ('star-spin',    860, 601, 0.018),
    'thorns': ('thorns-twirl', 960, 620, 0.018),
}

def load(p):
    im = Image.open(p)
    a = np.asarray(im, np.float32)
    a = a / (65535 if a.max() > 255.5 else 255)
    if a.shape[2] == 3: a = np.concatenate([a, np.ones_like(a[..., :1])], -1)
    return a

def premul(a): return np.concatenate([a[..., :3] * a[..., 3:], a[..., 3:]], -1)

def unpremul(pm):
    al = pm[..., 3:]
    return np.concatenate([np.where(al > 1e-4, pm[..., :3] / np.maximum(al, 1e-4), 0), al], -1)

def resize_pm(pm, k):
    h, w = pm.shape[:2]
    return cv2.resize(pm, (max(1, round(w * k)), max(1, round(h * k))), interpolation=cv2.INTER_AREA)

def grain(shape, seed, amt):
    return np.random.default_rng(seed).standard_normal(shape).astype(np.float32) * amt

def webp(a, q=82, aq=90):
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA')
    b = io.BytesIO(); im.save(b, 'WEBP', quality=q, alpha_quality=aq, method=6); return b.getvalue()

def alpha_box(al, thr=0.004, pad=0):
    ys, xs = np.where(al > thr)
    return (int(max(0, ys.min() - pad)), int(min(al.shape[0], ys.max() + pad + 1)),
            int(max(0, xs.min() - pad)), int(min(al.shape[1], xs.max() + pad + 1)))

def pack(name):
    scene, L_still, L_anim, G = OBJECTS[name]
    d = os.path.join(SRC, scene)
    if not os.path.isdir(d): print('no frames for', name); return
    meta = json.load(open(os.path.join(d, 'meta.json')))
    files = sorted(f for f in os.listdir(d) if f.endswith('.png'))
    assert len(files) == meta['frames'], (name, len(files), meta['frames'])
    seed = zlib.crc32(name.encode()) & 0xffff
    # the still: frame 0 cut to its outline (6 px about it), resized premultiplied, grained
    f0 = load(os.path.join(d, files[0]))
    y0, y1, x0, x1 = alpha_box(f0[..., 3], pad=6)
    k_still = L_still / max(y1 - y0, x1 - x0)
    st = unpremul(resize_pm(premul(f0[y0:y1, x0:x1]), k_still))
    st[..., :3] = np.clip(st[..., :3] + grain(st.shape[:2] + (1,), seed, G), 0, 1)
    with open(os.path.join(OUT, name + '.webp'), 'wb') as f: f.write(webp(st, 84, 90))
    print(name, 'still', st.shape[1], 'x', st.shape[0], os.path.getsize(os.path.join(OUT, name + '.webp')) // 1024, 'KB')
    # the frames, on one canvas at the frames' scale: the whole render scaled, then cut to the frames' joint outline
    k = L_anim / max(y1 - y0, x1 - x0)
    frames = []
    for fn in files:
        a = load(os.path.join(d, fn))
        frames.append(resize_pm(premul(a), k))
    H0, W0 = frames[0].shape[:2]
    kx, ky = W0 / f0.shape[1], H0 / f0.shape[0]          # (k as it came out, each way, once rounded to whole pixels)
    joint = np.max([f[..., 3] for f in frames], 0)
    cy0, cy1, cx0, cx1 = alpha_box(joint, pad=2)
    sx, sy, sw, sh = x0 * kx - cx0, y0 * ky - cy0, (x1 - x0) * kx, (y1 - y0) * ky
    g = grain((cy1 - cy0, cx1 - cx0, 1), seed + 1, G)
    blobs, boxes = [], []
    for f in frames:
        f = f[cy0:cy1, cx0:cx1]
        by0, by1, bx0, bx1 = alpha_box(f[..., 3], pad=1)
        s = unpremul(f[by0:by1, bx0:bx1])
        s[..., :3] = np.clip(s[..., :3] + g[by0:by1, bx0:bx1], 0, 1)
        blobs.append(webp(s)); boxes.append((bx0, by0, bx1 - bx0, by1 - by0))
    head = {'W': cx1 - cx0, 'H': cy1 - cy0, 'still': [round(v, 3) for v in (sx, sy, sw, sh)], 'px': [st.shape[1], st.shape[0]],
            'kind': scene.split('-')[1]}
    for key in ('levels', 'angles', 'turn', 'swell', 'swing'):
        if key in meta: head[key] = meta[key]
    if 'centre' in meta:
        c = [meta['centre'][0] * W0 / meta['size'] - cx0, meta['centre'][1] * H0 / meta['size'] - cy0]
        head['centre'] = [round(v, 3) for v in c]
        ys, xs = np.where(joint[cy0:cy1, cx0:cx1] > 0.004)
        head['radius'] = round(float(np.sqrt(((xs - c[0]) ** 2 + (ys - c[1]) ** 2).max())) + 2, 1)
    # the offsets depend on the header's length, which depends on the offsets: go round until they agree
    head['frames'] = [[0, 0, *b] for b in boxes]
    for _ in range(8):
        hb = json.dumps(head, separators=(',', ':')).encode()
        off, fr = 8 + len(hb), []
        for b, bx in zip(blobs, boxes): fr.append([off, len(b), *bx]); off += len(b)
        if fr == head['frames']: break
        head['frames'] = fr
    assert head['frames'][0][0] == 8 + len(hb)
    p = os.path.join(OUT, name + '-anim.bin')
    with open(p, 'wb') as f:
        f.write(b'ACF1' + struct.pack('<I', len(hb)) + hb)
        for b in blobs: f.write(b)
    tot = sum(w * h * 4 for _, _, _, _, w, h in head['frames'])
    print(name, len(blobs), 'frames on', head['W'], 'x', head['H'], '|', os.path.getsize(p) // 1024, 'KB |',
          'decoded all', round(tot / 2 ** 20, 1), 'MB, one', round(max(w * h * 4 for _, _, _, _, w, h in head['frames']) / 2 ** 20, 2), 'MB')

if __name__ == '__main__':
    for n in (sys.argv[3:] or list(OBJECTS)): pack(n)
