"""Dystopia, Home round 4: where everything goes on the low-angle photo (Unsplash, 3847 x 6000, black and white).

Plain Python (no numpy), so Blender's scripts can import it too. All coordinates are the photo's own pixels.
Her left side is the viewer's right. The crop is a 2.4 : 1 band from the brows to under the nose tip.
The light, from the catchlights: a soft window above the camera and a little to the viewer's left, so towards the light
is (-0.17, 0.42, 0.89) with x right, y up and z towards the camera; in the picture (y down) that is (-0.37, -0.93)."""

W, H = 3847, 6000
BAND = (0, 145, 3847, 1748)                   # x0, y0, x1, y1: the 2.4 : 1 crop
LIGHT3 = (-0.17, 0.42, 0.89)
LIGHT2 = (-0.37, -0.93)

# her left eye (the viewer's right), which is gone: the socket
EYE_L = (2170, 950)        # inner corner
EYE_R = (3080, 940)        # outer corner
EYE_W = EYE_R[0] - EYE_L[0]
GAP = round(EYE_W / 50)    # about 18 px: the width of a seam's gap
SOCKET = (2680, 962)       # centre of the rim
RIM_IN = (322, 204)        # the rim's inner edge (x, y radii, px), where the bore begins
RIM_W = 70                 # px: the rim's width, the same all the way round
RIM_OUT = (RIM_IN[0] + RIM_W, RIM_IN[1] + RIM_W)   # its outer radii, near enough
BORE_DEPTH = 9.0           # Blender units (100 px each)

# the brow: the top edge of the socket housing, a sharp bevel with bare steel under it, where her left brow was. The top
# edge runs along the top of the real brow (measured: y 246 at x 2150, 166 at 2400, 152 at 2500, 168 at 2700, 213 at 2900,
# 250 at 3000, 337 at 3100, 433 at 3200, 472 at 3250), so the steel covers the brow and only stray hairs need filling in
BROW_TOP = [(2080, 318), (2330, 160), (2770, 142), (3060, 250), (3250, 450), (3340, 556)]
BROW_BEVEL = 26            # px: the bevel's width, measured down from the top edge
BROW_STEEL = 130           # px: bevel plus bare steel face, down to where the panels begin


def offset_line(pts, d):
    """the polyline pushed d px down the picture, square to its runs, with mitred corners (as parts4.sweep builds it)"""
    out = []
    n = len(pts)
    for i in range(n):
        a = pts[max(i - 1, 0)]; b = pts[min(i + 1, n - 1)]
        tx, ty = b[0] - a[0], b[1] - a[1]; tl = (tx * tx + ty * ty) ** 0.5; tx, ty = tx / tl, ty / tl
        nx, ny = -ty, tx
        if ny < 0: nx, ny = -nx, -ny
        k = 1.0
        if 0 < i < n - 1:
            ux, uy = pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]; ul = (ux * ux + uy * uy) ** 0.5
            mx, my = -uy / ul, ux / ul
            if my < 0: mx, my = -mx, -my
            k = 1.0 / max(nx * mx + ny * my, 0.5)
        out.append((round(pts[i][0] + nx * d * k), round(pts[i][1] + ny * d * k)))
    return out


BROW_BOT = offset_line(BROW_TOP, BROW_STEEL)

# the machine side's panels (straight runs, angled corners); each a polygon, a tone offset in levels (by which way it
# faces the light) and whether it is one of the newest panels, still in its protective film
PANELS = {
    # round the socket, under the brow steel: the housing (its surface is new: the eye and lids are gone from under it)
    'housing': (BROW_BOT[:-1] + [(3135, 900), (3150, 1235), (2900, 1318), (2500, 1330), (2160, 1290), (2105, 900)], +6, False),
    # beside the nose, from the bridge down
    'nose': ([(1557, 492), BROW_TOP[0], BROW_BOT[0], (2105, 900), (2160, 1290), (2205, 1748), (1964, 1748), (1817, 1280),
              (1750, 719)], -10, False),
    # the temple, out under the hair
    'temple': ([BROW_BOT[-2], BROW_BOT[-1], (3494, 700), (3520, 1180), (3150, 1235), (3135, 900)], -8, False),
    # the cheek, under the socket
    'cheek_in': ([(2160, 1290), (2500, 1330), (2700, 1326), (2760, 1748), (2205, 1748)], -4, False),
    'cheek_out': ([(2700, 1326), (2900, 1318), (3150, 1235), (3520, 1180), (3540, 1748), (2760, 1748)], -12, False),
    # the newest panels, still filmed: across the top of the nose bridge, and under her real (right) eye
    'bridge': ([(1557, 492), (1750, 719), (1770, 900), (1610, 930), (1490, 925)], +8, True),
    'noseside': ([(1490, 925), (1610, 930), (1440, 1165), (1340, 1170), (1420, 1075)], -2, True),
    'undereye_in': ([(880, 1200), (1340, 1170), (1300, 1200), (1265, 1440), (870, 1440)], +6, True),
    'undereye_out': ([(690, 1190), (880, 1200), (870, 1440), (600, 1440)], -4, True),
    'undereye_lo': ([(600, 1440), (1265, 1440), (1240, 1748), (560, 1748)], -8, True),
}
# the film's corner, peeling up by its pull tab: the under-eye panel's outer top corner
FILM_CORNER = (690, 1190)       # (the markup's corner lies under her hair; this is the first one on skin)

# screws, set into the surface
SCREWS = [(2200, 540), (3085, 640), (2215, 1235), (3105, 1180), (2470, 1395), (2810, 1690), (3250, 1130), (1880, 820),
          (1990, 1560), (1640, 870), (1180, 1240), (930, 1500)]
SCREW_R = 17               # px

# where the eye, its lids and lashes were: all of it is filled in under the housing (an ellipse: centre, radii)
EYE_ZONE = ((2625, 880), (530, 330))

# the inspection tag, riveted at the temple, half under the hair
TAG_C = (3282, 805)
TAG_SIZE = (200, 172)      # px
TAG_ROT = 6.0              # degrees, clockwise in the picture (near the panel edge's slope)

# where her hair lies over the hardware: right of this line the photo's own strands are kept on top
HAIR_EDGE = [(3215, 145), (3270, 500), (3300, 900), (3290, 1300), (3270, 1748)]
