"""Cybergrunge: the wall behind the poster. Two concrete tiles for the window's margins (images/grunge/margin-d.webp for the
night sheet, margin-l.webp for the day one), made from the concrete scan the repo already has:
images/synth/ground-concrete.webp (tools/synth/ground.py; r = Poly Haven "Concrete Floor Worn 001" diffuse, b = "Scuffed
Cement" displacement, both CC0, PHOTO-LOG.md "Synthwave street"). Nothing is downloaded.

The scan is 512 px and tiles; laid plain it would show the same scratch every 512 px down a wide margin. So the tile made
here is 1024 px: four turned and shifted copies of the scan, each kept where one of four smooth random fields is the
strongest (all of period 1024, so the result still tiles), the large stains from the second scan laid over at twice their
size, and the scan's own darkest pits cut a little deeper. Then it is toned low and close, so the sheet stays the subject.

usage: py -I tools/grunge/margin.py            (numpy + Pillow)"""
import os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
SRC = os.path.join(ROOT, 'images', 'synth', 'ground-concrete.webp'); OUT = os.path.join(ROOT, 'images', 'grunge')
N = 1024
rng = np.random.default_rng(26)

def smooth_field(n, sigma):
    """a random field of period n, with nothing finer than about sigma px in it; mean 0, sd 1"""
    f = np.fft.fftfreq(n)
    k2 = f[:, None] ** 2 + f[None, :] ** 2
    a = np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n))) * np.exp(-2 * (np.pi * sigma) ** 2 * k2)).real
    return (a - a.mean()) / a.std()

def blur(a, sigma):
    f = np.fft.fftfreq(a.shape[0])
    k2 = f[:, None] ** 2 + f[None, :] ** 2
    return np.fft.ifft2(np.fft.fft2(a) * np.exp(-2 * (np.pi * sigma) ** 2 * k2)).real

src = np.asarray(Image.open(SRC).convert('RGB'), float) / 255
fine, stain = src[..., 0], src[..., 2]
fine = (fine - fine.mean()) / fine.std()                       # the worn surface: scratches, pits, mottle
t2 = lambda a: np.tile(a, (2, 2))

# four copies of the surface, turned and shifted, each kept where its own field is the strongest
copies = [t2(fine), np.roll(t2(np.rot90(fine)), (137, 291), (0, 1)), np.roll(t2(fine[::-1, ::-1]), (389, 61), (0, 1)),
          np.roll(t2(np.rot90(fine, 3)[:, ::-1]), (211, 433), (0, 1))]
fields = np.stack([smooth_field(N, 90) for _ in copies])
w = np.exp(9 * (fields - fields.max(0)))                       # steep, so little of the surface is a mix of two
w /= w.sum(0)
surf = sum(c * wi for c, wi in zip(copies, w))

# the large stains: the second scan at twice its size, and once more turned, at its own
big = np.asarray(Image.fromarray((stain * 255).astype(np.uint8)).resize((N, N), Image.BICUBIC), float) / 255
st = 0.7 * (big - big.mean()) / big.std() + 0.3 * (t2(np.rot90(stain)) - stain.mean()) / stain.std()
st = blur(st, 3)

# the surface's own darkest spots (chips and pits), a little deeper and a little wider
pit = np.clip((-1.9 - blur(surf, 1.2)) / 1.2, 0, 1)

def tile(base, k_surf, k_stain, k_pit, tint, name, q):
    v = base + k_surf * np.clip(surf, -3.2, 3.2) + k_stain * st - k_pit * pit
    rgb = np.clip(v[..., None] * np.array(tint)[None, None, :], 0, 255).astype(np.uint8)
    p = os.path.join(OUT, name); Image.fromarray(rgb).save(p, 'WEBP', quality=q, method=6)
    print(name, os.path.getsize(p), 'bytes; mean', rgb.reshape(-1, 3).mean(0).round(1), 'sd', round(float(v.std()), 1))

os.makedirs(OUT, exist_ok=True)
tile(38, 5.2, 5.0, 16, (1.02, 1.0, .95), 'margin-d.webp', 62)       # night: a dark wall, a shade above the near-black sheet
tile(139, 8.5, 8.0, 34, (1.0, .995, .93), 'margin-l.webp', 58)     # day: a mid-grey wall, well under the pale sheet
