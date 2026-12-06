"""Dystopia, Home round 5: the module's camera view for review, on plain grey and, beside it, over the photo (faded), so
its size and placement on her face can be judged before anything is composited.

  python -I tools/dystopia/modulecheck5.py <photo.jpg> <module5.py camera render (RGBA png)> <out.png>"""
import sys, os, site
sys.path.append(site.getusersitepackages())
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import cv2
import layout5 as L

PHOTO, RENDER, OUT = sys.argv[1:4]
X0, Y0, X1, Y1 = L.MODULE_VIEW
r = cv2.imread(RENDER, cv2.IMREAD_UNCHANGED).astype(np.float32) / 255.0
rgb, a = r[..., :3], r[..., 3:4]
if rgb.shape[:2] != (Y1 - Y0, X1 - X0):
    raise SystemExit('the render is %s, the view %s' % (rgb.shape[:2], (Y1 - Y0, X1 - X0)))
grey = np.full_like(rgb, 0.42)
left = rgb * a + grey * (1 - a)                               # PNG alpha is straight, not premultiplied
ph = cv2.imread(PHOTO).astype(np.float32)[Y0:Y1, X0:X1] / 255.0
ghost = 0.42 + (ph - 0.42) * 0.45                             # the photo, faded toward the grey
right = rgb * a + ghost * (1 - a)
# the socket's opening (from layout5), thin, on the right only
right8 = np.clip(right * 255, 0, 255).astype(np.uint8)
cv2.polylines(right8, [np.round((np.array(L.OPENING) - (X0, Y0)) * 16).astype(np.int32)], True, (235, 235, 235), 2,
              cv2.LINE_AA, shift=4)
gap = np.full((Y1 - Y0, 24, 3), 255, np.uint8)
cv2.imwrite(OUT, np.concatenate([np.clip(left * 255, 0, 255).astype(np.uint8), gap, right8], 1))
print('written', OUT)
