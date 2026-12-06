"""Dystopia, Home round 5: the camera that took the low-angle photo, and where the hardware goes on her face.

Plain Python and NumPy, so Blender's scripts can import it as well as fit5.py and comp5.py. Nothing here reads the photo.

Coordinates
  photo    pixels (u right, v down) of the full Unsplash photo, 3847 x 6000; the band is rows 145 to 1748
  head     the base head's mm: x towards her left (the viewer's right), y up, z out of the face; the nose tip at 0
  camera   Blender's: mm, x right, y up, the camera at the origin looking down -z

The camera and the head's pose come from fit5.py (camera5.py). Everything below is drawn in photo pixels and laid onto the
fitted head in Blender by casting each pixel's ray onto it, so every part sits on her face, follows its curves and is
seen in the photo's own perspective."""
import numpy as np

W, H = 3847, 6000
BAND = (0, 145, 3847, 1748)
CX, CY = W / 2.0, H / 2.0          # principal point: the middle of the frame
LIGHT3 = (-0.17, 0.42, 0.89)       # towards the window (camera axes), from the catchlights

# ── landmarks: where each one is in the photo (pixels, read off zoomed crops) and how far to trust it; and where the same
#    point is on the base head, picked by eye on its clay views (fit5.py ray-casts these onto the mesh):
#      ('front', x, y)    head mm, seen straight from the front
#      ('below', px, py)  pixels of views5.py's 'below' view (from 35 degrees under the chin, 5 px per mm)
#    her right is the viewer's left. Brows are where the hair's middle line runs; on the mesh, along the brow ridge.
#    She looks to her left, so the lid points are taken half way between the eye's corners, not at the iris. ──
LANDMARKS = {
    #  name           photo (u, v)   weight   mesh pick
    'exR':          ((770, 1020),    1.0,   ('front', 1416.6, 766.6)),
    'lidR_up':      ((1165, 871),    0.6,   ('front', 1430.3, 770.0)),
    'lidR_lo':      ((1165, 1071),   0.5,   ('front', 1430.3, 760.6)),
    'enL':          ((2145, 960),    1.0,   ('front', 1479.6, 763.1)),
    'exL':          ((3020, 1005),   1.0,   ('front', 1508.8, 766.6)),
    'lidL_up':      ((2583, 853),    1.0,   ('front', 1494.2, 770.2)),
    'lidL_lo':      ((2583, 1042),   0.7,   ('front', 1494.2, 760.4)),
    'browR_out':    ((857, 421),     0.4,   ('front', 1412.5, 783.0)),
    'browR_peak':   ((1200, 329),    0.4,   ('front', 1430.3, 789.0)),
    'browR_in':     ((1529, 479),    0.4,   ('front', 1445.0, 786.0)),
    'browL_in':     ((2167, 383),    0.4,   ('front', 1480.2, 786.0)),
    'browL_peak':   ((2617, 250),    0.4,   ('front', 1494.9, 789.0)),
    'browL_out':    ((3217, 517),    0.4,   ('front', 1512.7, 783.0)),
    'nasion':       ((1790, 570),    0.3,   ('front', 1462.6, 772.0)),
    'midbridge':    ((1660, 820),    0.3,   ('front', 1462.6, 750.0)),
    'tip':          ((1500, 1080),   0.5,   ('front', 1462.6, 731.0)),
    'nostril_r':    ((1316, 1350),   0.7,   ('below', 554, 261)),
    'nostril_l':    ((1640, 1370),   0.7,   ('below', 644, 261)),
    'subnasale':    ((1455, 1510),   1.0,   ('below', 600, 287)),
    'alar_r':       ((1235, 1620),   0.6,   ('below', 518, 300)),
    'alar_l':       ((1835, 1640),   0.6,   ('below', 687, 300)),
    'cheilion_r':   ((858, 2315),    1.0,   ('front', 1435.8, 693.4)),
    'cheilion_l':   ((2087, 2325),   1.0,   ('front', 1487.6, 693.4)),
    'ls':           ((1483, 1950),   0.8,   ('front', 1462.6, 699.5)),
    'stomion':      ((1470, 2190),   1.0,   ('front', 1462.6, 691.2)),
    'li':           ((1483, 2400),   0.7,   ('front', 1462.6, 683.0)),
    'pogonion':     ((1442, 2800),   0.4,   ('front', 1462.6, 665.0)),
}
# the face's outline against her hair and neck (photo pixels): the mesh's silhouette should run through these
# her lines where the hardware goes (photo pixels, traced on zoomed crops), for checking the local fit: the eye openings'
# lid margins (corner to corner; her right eye's inner corner is behind her nose) and her nose's outline against her
# right eye and cheek
TRACE = {
    'eyeL_upper': [(2128, 961), (2200, 925), (2300, 898), (2400, 885), (2500, 876), (2583, 868), (2700, 868), (2800, 885),
                   (2900, 925), (3020, 1005)],
    'eyeL_lower': [(2128, 961), (2200, 985), (2300, 1000), (2400, 1012), (2500, 1025), (2583, 1035), (2700, 1035),
                   (2800, 1030), (2900, 1020), (3020, 1005)],
    'eyeR_upper': [(770, 1020), (850, 960), (950, 920), (1050, 893), (1150, 882), (1250, 885), (1330, 905)],
    'eyeR_lower': [(770, 1020), (850, 1050), (950, 1065), (1050, 1072), (1150, 1075), (1250, 1070), (1310, 1062)],
    'nose_side': [(1520, 910), (1450, 955), (1400, 993), (1350, 1040), (1300, 1093), (1236, 1193), (1205, 1300),
                  (1193, 1450), (1229, 1579)],
}
OUTLINE = [(596, 2015), (617, 2433), (762, 2850), (908, 3058), (1096, 3267),
           (3117, 2017), (2950, 2640), (2783, 2850), (2658, 3060), (2533, 3267)]

F_PX = 15833.0
R_HEAD = np.eye(3)
T_HEAD = np.array([0.0, 0.0, 630.0])
try:
    from camera5 import F_PX, R_HEAD, T_HEAD   # written by fit5.py
    R_HEAD = np.array(R_HEAD); T_HEAD = np.array(T_HEAD)
except ImportError:
    pass
FOCAL_MM = F_PX * 36.0 / H                      # on a 36 mm tall frame


def ray(u, v):
    """the direction (Blender camera axes) through photo pixel (u, v), z = -1"""
    return np.array([(u - CX) / F_PX, -(v - CY) / F_PX, -1.0])


def project(p):
    """Blender camera mm -> photo pixels"""
    p = np.asarray(p, float)
    return np.stack([CX + F_PX * p[..., 0] / -p[..., 2], CY - F_PX * p[..., 1] / -p[..., 2]], -1)


def offset_line(pts, d):
    """the polyline pushed d px down the picture, square to its runs, with mitred corners"""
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


# ── the brow steel: along the top of her real left brow (measured), a sharp bevel over bare steel ──
BROW_TOP = [(2080, 318), (2330, 160), (2770, 142), (3060, 250), (3250, 450), (3330, 560)]
BROW_W = 120                # px, down the picture
BROW_BOT = offset_line(BROW_TOP, BROW_W)

# ── the socket: the opening is cut in her face itself, from under the brow steel down to the cheekbone, nose side to
#    temple, edged by a thin dark lip (a bead at the skin, and under it a ledge with a gasket in a groove, where the hatches
#    seat). Four hatches cut from her own face fill it round the camera (brow and lid, nose side, cheek, temple), each
#    hinged on the opening's outer edge; dark struts under the cuts between them carry their side edges. Behind, a cavity
#    that goes to black, and the camera on its gimbal, its base screwed to the cavity's back plate ──
OPENING = BROW_BOT[:-1] + [(3200, 640), (3195, 900), (3170, 1120), (3090, 1300), (2850, 1410), (2560, 1420), (2330, 1360),
                           (2180, 1240), (2120, 1050), (2105, 800), (2115, 560)]
MODULE_C = (2640, 905)      # where the camera's mount axis meets the face (her iris was here)
MODULE_VIEW = (1950, 180, 3450, 1640)   # the photo's pixels module5.py's camera view covers
APERTURE = (12.8, 12.8, 12.6, 12.8)   # mm: the camera's window between the hatches, in the socket's plane: its nose
                                      # side, temple side, top and bottom, from the camera's axis
# the hatches, cut from her face along her lid and cheek lines: the brow and lid above the camera's window, the cheek
# under it, and the nose side and the temple side between those cuts; each hinged on the opening's edge, and swung open
# by so many degrees (None = taken off)
HATCHES = {'lid': 14.0, 'nose': 104.0, 'cheek': 158.0, 'temple': None}

# ── closed panels, laid on the head (their seams follow her face): (outline, filmed?). The older ones on her left side
#    share the opening's corners; the newest, still in their film, are across the bridge and under her real (right) eye ──
_O = OPENING
PANELS = {
    'nose': ([(1557, 492), BROW_TOP[0], _O[0], _O[15], _O[14], _O[13], _O[12], (2215, 1500), (2205, 1760), (1964, 1760),
              (1817, 1280), (1770, 900), (1750, 719)], False),   # (1770, 900): the bridge's corner, so they share a seam
    'temple': ([_O[5], BROW_BOT[-1], BROW_TOP[-1], (3494, 700), (3520, 1200), _O[8], _O[7], _O[6]], False),
    'cheek_in': ([_O[12], _O[11], _O[10], (2700, 1416), (2760, 1760), (2205, 1760), (2215, 1500)], False),
    'cheek_out': ([(2700, 1416), _O[9], _O[8], (3520, 1200), (3540, 1760), (2760, 1760)], False),
    'bridge': ([(1557, 492), (1750, 719), (1770, 900), (1610, 930), (1505, 922)], True),
    # under the eye, kept off the nose: their nose side runs some way inside the nose's outline (TRACE['nose_side'])
    'undereye_in': ([(880, 1200), (1180, 1170), (1130, 1300), (1110, 1440), (870, 1440)], True),
    'undereye_out': ([(690, 1190), (880, 1200), (870, 1440), (600, 1440)], True),
    'undereye_lo': ([(600, 1440), (870, 1440), (1110, 1440), (1130, 1600), (1150, 1760), (560, 1760)], True),
}
FILM_PEEL = ('undereye_out', 2)       # the film's corner that peels: this panel, this outline point
GAP = 20                    # px: the seams' gap, give or take a quarter
TAG_C = (3350, 820)         # the inspection tag at the temple, half under her hair (its mass starts at about x 3340)
TAG_SIZE = (200, 172)
TAG_ROT = 6.0
HAIR_EDGE = [(3215, 145), (3270, 500), (3300, 900), (3290, 1300), (3270, 1748)]
