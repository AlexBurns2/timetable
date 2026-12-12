"""Cybergrunge: the hand that writes. One rendered picture, built as a real scene in a headless Blender: a left hand,
mechanical throughout, resting on a ruled page and writing with a stick ballpoint.

  "C:/Program Files/Blender Foundation/Blender 4.2/blender.exe" -b --factory-startup -P tools/grunge/hand.py -- <out folder> [samples] [size %] [mode] [pose]

writes <out folder>/hand.png (greyscale, 16 bit, 2400 x 1800 at 100 %), hand-mask.png (the hand and the pen, white on
black), hand-spots.json (where its parts are in the picture, in the picture's own pixels, for the crops) and
hand-pose.json (the joint angles the grip was solved to).
  mode   render (default); clay (one grey material, plain light); check (builds everything, tests every part against
         every other for passing through it, renders nothing, exits non-zero on a clash or on a boolean left open)
  pose   write (the only one: POSES is the table)
  HAND_CAM picks another camera (CAMS: a the picture's, from the thumb's side a little behind; top, thumb and side for
  looking at the form and the grip); the files are then named hand-<pose>-<camera>.*; HAND_CAMX=az,el,dist,lx,ly,lz,lens
  tries a camera. HAND_ONLY=index,palm builds part of it; HAND_DEBUG=1 applies the booleans one cutter at a time and
  says which one fails (2: and lists the open edges); HAND_FSTOP, HAND_EXPOSURE, HAND_COVER, HAND_FRAME tune.
tools/grunge/hand_print.py makes the framings, the crops and the one-ink halftone previews from hand.png. This builds a
LEFT hand; the print mirrors it, so the published picture shows a right hand (the page's rows are written here from the
thumb's side, so that mirrored they run left to right, as a right-hander writes).

  py -I tools/grunge/hand.py pose <out folder>      the grip alone, without Blender: the solved angles and a dot drawing

Nothing is downloaded and nothing is drawn by hand: the scene is geometry, lamps and procedural materials; the only
bitmap is the tag's marking, made here from random cells and bars (it is no code of any standard and decodes to
nothing). No words, no letters, no digits, no maker's name. One unit of the scene is 100 mm; every mesh is made in
millimetres.

THE FORM is a real, slender hand's, cut into shells; the mechanism shows in the joints and along the tendons. Every
outside is a loft of sections (superellipses) along its part: the links' covers wrap the back and the flanks and taper
to a waist, the rubber pads complete the section underneath, one even groove (SEAM) between them along each flank. The
back of the hand is one dome; the thumb's first link lies in a mound as the thenar does.

THE HAND is driven by tendons, as a hand is: braided steel cables, 1 mm, in pairs. What pulls them is in the forearm,
out of the picture; there is no motor, gearbox or actuator anywhere in the hand. Every part, its job and its fixing:

  a link's frame      (two to a finger, dark anodised, machined) a round boss at its near end (the joint's drum: two
                      grooves, a tendon in each), a fork at its far end; trimmed to lie inside its cover and pad. Down
                      its back an open channel whose floor is the frame: the extensor pair lies in it from drum to drum.
                      Underneath, a channel with a floor of its own leads the flexors over the pad's tray
  a joint's pin       steel, through the fork's ears and the boss; a hex-socket dome head let into one ear, a spring
                      clip in a groove of the shaft let into the other
  a link's cover      pressed sheet, satin grey: the back and the flanks of the finger's section down to the seam,
                      open on the back over each drum. A slot down its back (chamfered) shows the channel and its
                      cables, under a short strap of the cover at each end; a window round each pin, where the fork's
                      ears and the pin's head show. Two small hex dome screws low on each flank, one near each end, in
                      counterbores a hair wider than the heads, into the frame's cheeks
  a link's pad        black rubber, the underside of the section up to the seam, seated on the frame's underside, its
                      ends cut back so the joint can close
  the last link       a boss (the last drum) and a core; its cover is the back of the fingertip, rounded in plan and in
                      profile, with a nail let into it, flush, in a groove of its own; a short slot over the drum, where
                      the tendons end. The fingertip pad wraps the core and the tip, finely ribbed. Each tendon ends in
                      a crimped ferrule that lies in a pocket of the core, in line with the tendon
  the tendons         four to a finger: an extensor pair along its back, taut from drum to drum and lying round each
                      drum as far as the joint is closed, and a flexor pair underneath. Across the back of the hand each
                      finger's pair lies in a channel of its own along the finger's line, as a metacarpal lies: the four
                      fan from the knuckles towards the wrist. At its wrist end each pair comes up from the chassis over
                      a radiused crest, under a bridge of the dome; inside, it comes from the sleeve's mouth, round its
                      flare. At the knuckle it runs on over the knuckle's drum
  the palm            one dome over the back of the hand (pressed sheet, as the covers; arched across, highest over the
                      index and middle fingers' knuckles, a rounded prominence over each knuckle) down to a side seam,
                      a rubber pad under it; a channel slot down it for each finger, a strap where it meets each
                      knuckle's opening; four screws low on its flanks; the tag (cells and bars, laser marked on a thin
                      plate) in a shallow pocket near the wrist
  the palm's chassis  one machined piece inside the dome and the pad: four knuckle forks (each a little askew, as a
                      hand's knuckles are), the channels' troughs and crests, two lugs for the wrist's pins, the bore
                      the thumb's yoke swivels in, a socket for the sleeve
  the thumb           a yoke whose journal swivels in the chassis (a plain pivot the cables turn about), its tendons
                      coming up through the journal's bore on the swivel's own line; its first link lies in the mound
                      (a cover on its back, a rubber pad on its palm side, its root a ball in the palm's socket: the
                      seam where it swivels); then two links as a finger's. A rubber web joins the mound to the palm's
                      side and the index finger's knuckle, as the skin between a thumb and a hand does
  the wrist           two axes: a cross (a ring: the sleeve passes through it) on two pins in the palm's lugs and two
                      more, square to them, in the forearm's fork; dome heads on all four
  the sleeve          ribbed rubber, from its socket in the palm through the cross into its socket in the forearm:
                      the tendons' way past the wrist's middle, where bending the wrist pulls them least
  the forearm         a core with the fork's two lugs, its end cut on a slant to clear the hand bent back, inside a
                      knitted jumper's sleeve: loose, slumped onto the desk and flattened where it rests, a few folds,
                      a ribbed cuff, tighter, its edge rolled; the wrist and the sleeve come out of the cuff
  the pen             a stick ballpoint: clear six-sided barrel, the ink's tube inside it, a brass point with its
                      ball, a plug in the end; no markings
  the page            a ruled pad a little askew, a margin line, rows of running loops and zigzags (a handwriting
                      drill: no letters), drawn as a hand draws them: their size, slant and spacing drift, the line
                      wanders off the rule and back, one loop comes out larger; the last row ends under the pen's
                      point. A dark desk with a fine grain

THE GRIP is worked out, not posed by eye. The hand's measures and POSES' joint angles feed one forward-kinematics
routine that the solver and the builders share. The solver (numpy only) moves the palm, the fingers' joints and the
pen's turn about its own length until the three pads bear on the pen (index from above, thumb from the side, its tip a
little further up the pen than the index's, the middle finger's last link under it), the pen leans on the index
finger's first link, the little finger and the heel of the palm rest on the paper, the thumb's mound stays in the palm,
and nothing passes through anything else; it keeps the angles near a person's own way of holding a pen. Parts that
bear on one another are built GAP apart, so a touch does not read as a clash. The wrist's bend is then worked out so
that the forearm lies along the desk.

THE CHECKS: every boolean's result is tested for open edges (a cutter that leaves a part open is reported, and check
fails); check then tests every part against every other with a BVH overlap, bores being real bores - nothing is let
off. hand.py check must print "0 clash".
"""
import sys, os, math, json
import numpy as np

try:
    import bpy
except ImportError:
    bpy = None

rad = math.radians


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


# ════════════════════════════════════════ the hand's measures (millimetres) ════════════════════════════════════════
# The palm's frame: x towards the thumb's side, y towards the fingers, z out of the back of the hand; its origin is the
# middle of the wrist. A link's frame: its origin on the joint it turns on, x along that joint's pin, y towards the
# next joint, z out of the back of the finger. A joint closes by turning its link about x, y going towards -z.
FINGERS = ('index', 'middle', 'ring', 'little')
DIGITS = FINGERS + ('thumb',)
LEN = {'index': (40.0, 23.0, 21.0), 'middle': (44.0, 27.0, 22.0), 'ring': (41.0, 26.0, 22.0), 'little': (32.0, 18.0, 20.0),
       'thumb': (42.0, 30.0, 26.0)}
# THE OUTSIDE is a slender hand's own form, cut into shells. A finger's widths (outside) at the knuckle, the middle joint,
# the last joint and the tip; the little finger is 85 % of the index. (The thumb's first width is its root, in the mound.)
OUTW = {'index': (17.0, 15.5, 13.0, 11.5), 'middle': (17.5, 15.8, 13.3, 11.8), 'ring': (16.6, 15.0, 12.6, 11.2),
        'little': (14.5, 13.2, 11.0, 9.8), 'thumb': (21.0, 19.0, 17.0, 15.0)}
T_SH, G_SH, SEAM = 0.9, 0.15, 0.5                          # a shell's thickness; parts one inside another this far apart; a seam's groove
# the frames inside: as wide as the outside, less a shell and a hair either side
WID = {fi: tuple(round(w - 2 * (T_SH + G_SH), 3) for w in v) for fi, v in OUTW.items()}
MCP = {'index': (27.0, 92.0, 3.5), 'middle': (8.0, 95.0, 4.5), 'ring': (-11.0, 90.0, 3.0), 'little': (-28.5, 80.0, 0.0)}
# each knuckle's pin is set a little askew in the palm, as a hand's are: yaw (the straight finger points this far towards
# the thumb's side), roll (closing, it swings this far towards the middle of the palm). They are built in, not posed.
CANT = {'index': (4.0, 7.0), 'middle': (0.0, 1.0), 'ring': (-4.0, -6.0), 'little': (-9.0, -13.0)}
# the thumb: a yoke that swivels on a pin in a bearing block at the palm's corner (the pin along TH_U), then three hinges.
# The swivel's line and the first hinge's pin cross at TH_C: the mound's root is a ball about that point
TH_U = unit([0.45, 0.60, -0.65])
TH_D = 9.0                                                 # from the block's face to the yoke's hinge, along the pin
TH_C = np.array([27.0, 24.0, -9.0])                        # (inside the palm: the ball's back is hidden in it)
TH_JW = 11.0                                               # the first hinge is small (its yoke is turned round, and fits the palm)
TH_O = TH_C - TH_D * TH_U
TH_Z = np.array([1.0, 0.0, 0.25])                          # the way the thumb's back faces at rest (square to the swivel)
# how far each joint can close (degrees): the links' ends are cut back to clear one another up to this
LIMIT = {'index': (90.0, 105.0, 75.0), 'middle': (90.0, 105.0, 75.0), 'ring': (90.0, 105.0, 75.0),
         'little': (90.0, 105.0, 75.0), 'thumb': (70.0, 70.0, 80.0)}

# ── the poses: one table. Angles in degrees, each joint's closing. 'solve' names what is then worked out from them ──
POSES = {
    'write': {
        'index': (42.17, 49.03, 23.32), 'middle': (48.70, 67.14, 28.32), 'ring': (68.00, 80.00, 38.00),
        'little': (60.56, 70.94, 33.72),
        'thumb': (41.12, 10.49, 27.34, 25.00),             # the yoke's swivel, then its three hinges
        'palm': (94.82, 23.10, -33.26, 41.20, 132.39, 20.91),    # heading, nose up, roll (thumb's side up), then where
        'wrist': (20.0, 12.0),                             # bent back (worked out: the forearm lies along the desk), and sideways
        'roll': -30.61,                                    # the pen's barrel turned about its own length
        'solve': 'grip',
        # what the solver holds the hand near while it fits the contacts: a person's own way of holding a pen
        'near': {'index': (55.0, 50.0, 15.0), 'middle': (60.0, 62.0, 25.0), 'ring': (68.0, 80.0, 38.0),
                 'little': (66.0, 66.0, 28.0), 'thumb': (0.0, 5.0, 25.0, 35.0), 'palm': (95.0, 25.0, -32.0, 0.0, 0.0, 0.0)},
    },
}

# 'photo': the writing hand's index as it is, its thumb nearly straight; nothing solved (for setting two digits into a
# photograph of a hand: the pencil photo's two front digits; see tools/grunge/hand_photo.py)
POSES['photo'] = {k: v for k, v in POSES['write'].items() if k not in ('solve', 'near')}
POSES['photo']['thumb'] = (41.12, 4.0, 9.0, 14.0)
# the Revision photo's pointer, fitted to the photo's own finger (tools/grunge/hand_photo.py): the last joint a touch over-straight, pressing
POSES['photo2'] = dict(POSES['photo']); POSES['photo2']['index'] = (22.23, 39.54, -3.46)

# ── the pen and the paper (world: z up, the desk at z = 0, millimetres) ──
Z_PAPER = 1.6                                              # the pad of paper is this thick
PEN_F = 7.5                                                # the barrel: a hexagon, this much across its flats
PEN_LEN = 148.0
BALL_R = 0.5
PEN_EL = 56.0                                              # the pen's angle to the paper
PEN_HEAD = 14.0                                            # which way its top leans: degrees round from +y towards +x
TIP = np.array([0.0, 0.0, Z_PAPER + BALL_R + 0.02])        # the ball's centre: it sits on the paper
PEN_D = np.array([math.cos(rad(PEN_EL)) * math.sin(rad(PEN_HEAD)), math.cos(rad(PEN_EL)) * math.cos(rad(PEN_HEAD)),
                  math.sin(rad(PEN_EL))])
PEN_E1 = unit(np.cross([0, 0, 1.0], PEN_D)); PEN_E2 = np.cross(PEN_D, PEN_E1)
GAP = 0.15                                                 # parts that bear on one another are built this far apart
WRIST_UP = 21.0                                            # the wrist's centre is at least this far above the desk


# ── a link's outside: what the solver and the builders both measure from ──
def lerp(a, b, t): return a + (b - a) * t
HT_K, HB_K = 0.33, 0.49                                    # a finger's back stands this far above its pins, its pad this far below (x its width)
PT, PB = 2.6, 2.3                                          # its section: two superellipses, the back's and the pad's
WAIST = 0.04                                               # a link is this much narrower half way along than at its joints
SEAM_K = 0.10                                              # the seam between a link's shell and its pad: this far below its pins (x its width)
DELTA = rad(11.0)                                          # a shell's end on the back: a plane through the pin, this far off upright
DPAD = rad(1.5)                                            # a pad's end: this far behind the plane that halves the closed joint
TIP_R, TIP_Q, TIP_Z = 0.64, 2.3, -0.07                     # the fingertip's rounding: its length (x the tip's width), power, and where it ends (height)
def ZB(w): return -0.25 * w                                # a frame's underside (w: the frame's width)
def EAR(w): return 0.30 * w                                # a fork's ears: their radius round the pin
def CHEEK(w): return 0.16 * w                              # an ear's thickness
def ZT(w): return HT_K * (w + 2 * (T_SH + G_SH)) - T_SH - G_SH      # the top of a frame: under its shell


def ow(fi, k, y):
    """the outside's width at y along link k"""
    t = min(max(y / LEN[fi][k], 0.0), 1.0)
    w = lerp(OUTW[fi][k], OUTW[fi][k + 1], t)
    return w * (1 - WAIST * math.sin(math.pi * t) ** 2) if k < 2 else w


def link_sec(fi, k, y):
    """the outside of link k at y along it: half width, back above the middle, pad below it, and the middle's height.
    The last link is rounded off at its end, in plan and in profile, towards a point a little below its pin's height"""
    w = ow(fi, k, y)
    if k < 2: return 0.5 * w, HT_K * w, HB_K * w, 0.0
    L = LEN[fi][2]; rt = TIP_R * OUTW[fi][3]
    s = min(max((y - (L - rt)) / rt, 0.0), 1.0)
    e = (1 - s ** TIP_Q) ** (1 / TIP_Q)
    return 0.5 * w * e, HT_K * w * e, HB_K * w * e, TIP_Z * OUTW[fi][3] * (1 - e)


def sec_pt(a, ht, hb, phi):
    """a point of a section: phi 0 is the middle of the back, +-pi/2 the sides (at the middle's height), +-pi the sole"""
    phi = np.asarray(phi, float); s, c = np.sin(phi), np.cos(phi)
    top = c >= 0
    pw = np.where(top, 2 / PT, 2 / PB)
    return a * np.sign(s) * np.abs(s) ** pw, np.where(top, ht, -hb) * np.abs(c) ** pw


def sec_top(a, ht, x):
    """the back's height over x"""
    return ht * np.clip(1 - np.abs(np.asarray(x, float) / a) ** PT, 0, 1) ** (1 / PT)


# the thumb's mound: its first link's housing. Its root is a ball about TH_C (the swivel's centre); it swells to the
# thenar's bulk and narrows to the thumb's own width at its middle joint
MOUND_R = 12.0
MOUND_IN = 4.0                                             # past its ball the mound lies no deeper than this inside the palm's outside
def mound_sec(y):
    t = min(max(y / LEN['thumb'][0], 0.0), 1.0); w1 = OUTW['thumb'][1]
    a = np.interp(t, [0.0, 0.3, 0.72, 1.0], [11.4, 12.6, 11.2, 0.5 * w1])
    ht = np.interp(t, [0.0, 0.3, 0.72, 1.0], [10.6, 9.0, 7.2, HT_K * w1])
    hb = np.interp(t, [0.0, 0.3, 0.72, 1.0], [11.4, 12.6, 11.6, HB_K * w1])
    return float(a), float(ht), float(hb), 0.0


def outer_sec(fi, k, y):
    return mound_sec(y) if (fi, k) == ('thumb', 0) else link_sec(fi, k, y)


# ── the palm's outside, in the palm's frame: sections along it, the knuckles standing up on its back ──
PALM_Y0, PALM_Y1 = 6.0, 104.0                             # made from the wrist's end to past the knuckles (cut back there)
PALM_P = 2.15                                              # the section's power
def palm_A(y): return float(np.interp(y, [6, 16, 34, 58, 76, 88, 104], [27.0, 31.5, 37.0, 38.8, 38.2, 37.0, 36.4]))
def palm_zeq(y): return float(np.interp(y, [6, 40, 80, 104], [-3.0, -3.0, -2.2, -0.5]))
def palm_top0(x, y):
    """the back of the hand without its knuckles: arched across, highest over the middle and index fingers' knuckles"""
    t0 = np.interp(y, [6, 30, 60, 84, 104], [15.0, 13.2, 11.6, 9.4, 8.6])
    kx = np.interp(y, [6, 40, 104], [0.0055, 0.0042, 0.0036])
    hm = np.interp(y, [6, 40, 80, 104], [-3.0, -3.0, -2.2, -0.5]) + np.interp(y, [6, 40, 104], [8.5, 7.8, 7.0])  # (its sides stay round: the back never falls to a lip)
    return smax(t0 - kx * (np.asarray(x, float) - 8.0) ** 2, hm, 1.6)
def palm_bot(x, y):
    """the palm's underside: the heel of the hand on the little finger's side fuller, the hollow of the palm"""
    x = np.asarray(x, float)
    b0 = np.interp(y, [6, 22, 46, 76, 104], [-20.0, -18.6, -16.6, -14.6, -12.6])
    hyp = -2.4 * np.exp(-((x + 25.0) / 13.0) ** 2) * np.exp(-((y - 38.0) / 28.0) ** 2)
    hol = 1.6 * np.exp(-((x - 4.0) / 15.0) ** 2) * np.exp(-((y - 58.0) / 20.0) ** 2)
    return b0 + hyp + hol
KH = {}
def hood_top(x, y, z0):
    """the knuckles: over each the back follows the first link's own section, carried back behind its pin and falling
    away there. Returns the height of the highest at (x, y), or -inf"""
    x = np.asarray(x, float); y = np.asarray(y, float) + 0 * x; best = np.full(x.shape, -1e9)
    for fi in FINGERS:
        if fi not in KH: KH[fi] = (knuckle(fi), np.linalg.inv(knuckle(fi)))
        K, Ki = KH[fi]; a0 = 0.5 * OUTW[fi][0]; h0 = HT_K * OUTW[fi][0]
        z = np.asarray(z0, float) + 0 * x
        for _ in range(3):
            q = np.stack([x, y, z], -1) @ Ki[:3, :3].T + Ki[:3, 3]
            fall = np.clip(1 - (np.maximum(-q[..., 1] - 1.5, 0) / 21.0) ** 2, 0, 1)
            zk = sec_top(a0, h0, q[..., 0]) * fall
            p = np.stack([q[..., 0], q[..., 1], zk], -1) @ K[:3, :3].T + K[:3, 3]
            z = p[..., 2]
        ok = (np.abs(q[..., 0]) < a0) & (fall > 0)
        best = np.where(ok, np.maximum(best, z), best)
    return best
def smax(a, b, k=2.5):
    m = np.maximum(a, b)
    return m + k * np.log(np.exp((a - m) / k) + np.exp((b - m) / k))
def palm_top(x, y):
    t0 = palm_top0(x, y)
    return smax(t0, hood_top(x, y, t0))


def palm_ring(y, phi, d=0.0):
    """the palm's outside round its section at y (phi as a link's): points (n, 3); with d, the same section drawn d
    inside it (narrower by d, its back lower and its underside higher by d: unlike an offset along the normals this never
    folds where the section's sides are tight)"""
    phi = np.asarray(phi, float); s, c = np.sin(phi), np.cos(phi)
    A = palm_A(y) - d; ze = palm_zeq(y)
    x = A * np.sign(s) * np.abs(s) ** (2 / PALM_P)
    k = np.abs(c) ** (2 / PALM_P)
    z = np.where(c >= 0, ze + (palm_top(x, y) - d - ze) * k, ze - (ze - palm_bot(x, y) - d) * k)
    return np.stack([x, np.full_like(x, y), z], -1)


def palm_level(p):
    """roughly how far points (n, 3) lie outside the palm's outside, in millimetres (negative inside)"""
    p = np.atleast_2d(p); x, y, z = p[:, 0], p[:, 1], p[:, 2]
    A = np.interp(y, [6, 16, 34, 58, 76, 88, 104], [27.0, 31.5, 37.0, 38.8, 38.2, 37.0, 36.4])
    ze = np.interp(y, [6, 40, 80, 104], [-3.0, -3.0, -2.2, -0.5])
    top = palm_top0(x, y); bot = palm_bot(x, y)
    u = np.abs(x) / A; v = np.where(z >= ze, (z - ze) / (top - ze), (ze - z) / (ze - bot))
    lv = (u ** PALM_P + np.abs(v) ** PALM_P) ** (1 / PALM_P) - 1.0
    d = lv * np.minimum(A, np.where(z >= ze, top - ze, ze - bot))
    return np.where((y < PALM_Y0) | (y > palm_front(x)), np.maximum(d, 1.0), d)


def palm_front(x):
    """the back of the hand's end, seen from above: round each knuckle it reaches past the pin (the knuckle's own cut
    ends it there), between them it falls back to the knuckles' line"""
    x = np.asarray(x, float)
    xs = [MCP[f][0] for f in FINGERS]; ys = [MCP[f][1] for f in FINGERS]
    o = np.argsort(xs); base = np.interp(x, np.array(xs)[o], np.array(ys)[o]) - 1.2
    yv = base.copy()
    for fi in FINGERS:
        a = 0.5 * OUTW[fi][0]; g = np.clip((a + 0.9 - np.abs(x - MCP[fi][0])) / 2.2, 0, 1); g = g * g * (3 - 2 * g)
        yv = np.maximum(yv, lerp(base, MCP[fi][1] + 14.0, g))
    return yv


# ── kinematics ──
def Rx(a):
    c, s = math.cos(a), math.sin(a); m = np.eye(4); m[1, 1] = c; m[1, 2] = -s; m[2, 1] = s; m[2, 2] = c; return m
def Ry(a):
    c, s = math.cos(a), math.sin(a); m = np.eye(4); m[0, 0] = c; m[0, 2] = s; m[2, 0] = -s; m[2, 2] = c; return m
def Rz(a):
    c, s = math.cos(a), math.sin(a); m = np.eye(4); m[0, 0] = c; m[0, 1] = -s; m[1, 0] = s; m[1, 1] = c; return m
def Tr(v):
    m = np.eye(4); m[:3, 3] = v; return m


def knuckle(fi):
    yaw, roll = CANT[fi]
    return Tr(MCP[fi]) @ Rz(-rad(yaw)) @ Ry(rad(roll))


def thumb_block():
    """the bearing block's frame in the palm: y along the swivel pin, z the way the thumb's back faces at rest"""
    y = TH_U
    z = unit(TH_Z - y * (TH_Z @ y))
    x = np.cross(y, z)
    m = np.eye(4); m[:3, 0] = x; m[:3, 1] = y; m[:3, 2] = z; m[:3, 3] = TH_O
    return m


def palm_world(p):
    """heading (which way the fingers point: degrees round from -x towards -y), nose up, roll, then where the wrist is"""
    h, pitch, roll, x, y, z = p
    B0 = np.eye(4); B0[:3, 0] = (0, 1, 0); B0[:3, 1] = (-1, 0, 0); B0[:3, 2] = (0, 0, 1)
    return Tr((x, y, z)) @ Rz(rad(h)) @ B0 @ Rx(rad(pitch)) @ Ry(rad(roll))


def forward(pose):
    """every part's frame in the world (4 x 4, millimetres): 'palm', (finger, link), 'yoke', 'cross', 'forearm'"""
    F = {}
    P = palm_world(pose['palm']); F['palm'] = P
    for fi in FINGERS:
        T = P @ knuckle(fi)
        for k in range(3):
            T = T @ Rx(-rad(pose[fi][k])); F[(fi, k)] = T
            T = T @ Tr((0, LEN[fi][k], 0))
        F[(fi, 'tip')] = T
    th = pose['thumb']
    T = P @ thumb_block() @ Ry(rad(th[0])); F['yoke'] = T
    T = T @ Tr((0, TH_D, 0))
    for k in range(3):
        T = T @ Rx(-rad(th[k + 1])); F[('thumb', k)] = T
        T = T @ Tr((0, LEN['thumb'][k], 0))
    F[('thumb', 'tip')] = T
    ext, dev = pose['wrist']
    F['cross'] = P @ Rz(-rad(dev))                         # the wrist's cross-piece turns on the palm's pins (about z)
    F['forearm'] = F['cross'] @ Rx(-rad(ext))               # and on the forearm's (about x)
    return F


# ── the clouds: points on the parts' outsides, in each part's own frame, for the solver ──
def in_sector(fi, k, y, z):
    """is the point (in link k's own (y, z)) inside what the link's shells keep at its two joints?"""
    L = LEN[fi][k]
    ok = np.ones(np.shape(y), bool)
    if (fi, k) != ('thumb', 0):
        a = np.arctan2(y, z); ok &= (a >= DELTA) & (a <= math.pi - rad(LIMIT[fi][k]) / 2 - DPAD)
    if k < 2:
        b = np.arctan2(L - y, z)
        ok &= (b >= DELTA) & (b <= math.pi - rad(LIMIT[fi][k + 1]) / 2 - DPAD)
    return ok


def surf_cloud(fi, k, ny, nphi, y0=0.0):
    """points on a link's outside, with where each is: how far along (0..1), how far round from the sole (radians, + towards +x)"""
    L = LEN[fi][k]; pts, par = [], []
    for y in np.linspace(y0, L, ny):
        a, ht, hb, z0 = outer_sec(fi, k, y)
        if a < 1e-3: continue
        phi = np.linspace(-math.pi, math.pi, nphi, endpoint=False)
        x, z = sec_pt(a, ht, hb, phi)
        for xi, zi, ph in zip(x, z + z0, phi):
            pts.append((xi, y, zi)); par.append((y / L, math.atan2(math.sin(math.pi - ph), math.cos(math.pi - ph))))
    pts = np.array(pts); par = np.array(par)
    keep = in_sector(fi, k, pts[:, 1], pts[:, 2])
    return pts[keep], par[keep]


def heel_cloud():
    """the palm's outside below its side seams: its underside and the edge it can rest on"""
    pts = []
    for y in np.arange(PALM_Y0, 96.0, 1.25):
        r = palm_ring(y, np.linspace(math.pi * 0.55, math.pi * 1.45, 40))
        pts += list(r)
    pts = np.array(pts)
    keep = (pts[:, 1] < palm_front(pts[:, 0]) - 1.0) & (np.linalg.norm(pts - TH_C, axis=1) > MOUND_R + 1.5)
    return pts[keep]


CLOUD = {}
def clouds():
    if not CLOUD:
        for fi in DIGITS:
            CLOUD[(fi, 2)], CLOUD[(fi, 'par')] = surf_cloud(fi, 2, 30, 40)
            for k in (0, 1): CLOUD[(fi, k)] = surf_cloud(fi, k, max(8, int(LEN[fi][k] / 1.5)), 26)[0]
        CLOUD['heel'] = heel_cloud()
        m = surf_cloud('thumb', 0, 24, 24)[0]; CLOUD['mound'] = m[m[:, 1] > MOUND_R + 1.0]
        for fi in DIGITS:                                   # and a few balls down each finger, to keep fingers apart
            b = []
            for k in range(3):
                L = LEN[fi][k]
                for t in (0.12, 0.38, 0.64, 0.9):
                    a, ht, hb, z0 = outer_sec(fi, k, t * L); b.append((k, 0.0, t * L, z0 + (ht - hb) / 2 * 0.6, 0.96 * a))
            CLOUD[(fi, 'balls')] = np.array(b)
    return CLOUD


def to_world(T, p): return p @ T[:3, :3].T + T[:3, 3]


def hex_dist(Pw, om):
    """how far points are from the pen's barrel (negative inside), and how far up the pen they are"""
    q = Pw - TIP
    u = q @ PEN_E1; v = q @ PEN_E2; s = q @ PEN_D
    ang = np.arctan2(v, u) - om
    k = np.round(ang / (math.pi / 3)); a = ang - k * math.pi / 3
    rr = np.hypot(u, v); xn = rr * np.cos(a); xt = np.abs(rr * np.sin(a))
    h = PEN_F / 2; half = h * math.tan(math.pi / 6)
    d = np.where(xt <= half, xn - h, np.hypot(xn - h, xt - half))
    over = s - (PEN_LEN - 1.0)                              # past the pen's top end
    d = np.where(over > 0, np.hypot(np.maximum(d, 0), over), d)
    return d, s


def softmin(d, tau=0.03):
    m = d.min()
    w = np.exp(-(d - m) / tau)
    return m - tau * math.log(w.sum()), w / w.sum()


# ── the grip: the pen is fixed; the hand is fitted to it and to the paper ──
VARS = ([('palm', i) for i in range(6)] + [(fi, k) for fi in FINGERS for k in range(3)] +
        [('thumb', k) for k in range(4)] + [('roll', 0)])
# the thumb: its middle joint closed at least 15 degrees, its last between 25 and 50 (a thumb pressing with its pad)
LO = {'palm': (-400, -5, -70, -300, -300, 5), 'thumb': (-100.0, -35.0, 15.0, 25.0)}
HI = {'palm': (400, 50, 10, 300, 300, 150), 'thumb': (100.0, 60.0, 60.0, 50.0)}
# where on the pen each finger should hold it (mm up from the ball), and where on each pad
HOLD = {'index': (31.0, 0.66, 0.0), 'thumb': (38.0, 0.62, 0.0), 'middle': (24.0, 0.42, 1.25)}
TURN_MID = rad(110.0)                                     # seen down the pen: the middle finger this far round from the index, the thumb opposite it
W_ROUND = {'index': 1.2, 'thumb': 2.0, 'middle': 1.2}      # how firmly each pad is held to its place round the pen
THUMB_UP = (5.5, 11.5)                                    # the thumb's tip is this much further up the pen than the index's


def pack(pose, roll=0.0):
    x = []
    for name, k in VARS:
        x.append(roll if name == 'roll' else pose[name][k] if name in pose else 0.0)
    return np.array(x, float)


def unpack(x, pose):
    p = {k: (list(v) if isinstance(v, (tuple, list)) else v) for k, v in pose.items()}
    for (name, k), v in zip(VARS, x):
        if name != 'roll': p[name][k] = float(v)
    return p, float(x[-1])


def bounds():
    lo, hi = [], []
    for name, k in VARS:
        if name == 'roll': lo.append(-60.0); hi.append(60.0)
        elif name in LO: lo.append(LO[name][k]); hi.append(HI[name][k])
        else: lo.append((-10.0, 0.0, -5.0)[k]); hi.append(LIMIT[name][k] - 3.0)
    return np.array(lo, float), np.array(hi, float)


def grip_report(pose, roll, log=print):
    """the solved grip's real clearances (hard minima, not the solver's soft ones)"""
    F = forward(pose); C = clouds(); om = rad(roll); out = {}
    for fi in ('index', 'thumb', 'middle'):
        d, s = hex_dist(to_world(F[(fi, 2)], C[(fi, 2)]), om); i = int(d.argmin())
        out[fi] = (float(d[i]), float(s[i]), C[(fi, 'par')][i])
        log('  %-6s pad to pen %.3f mm, %.1f mm up the pen, at %.2f along the pad, %.0f deg round it'
            % (fi, d[i], s[i], C[(fi, 'par')][i][0], math.degrees(C[(fi, 'par')][i][1])))
    up = float((F[('thumb', 'tip')][:3, 3] - F[('index', 'tip')][:3, 3]) @ PEN_D)
    log('  the thumb\'s tip %.1f mm further up the pen than the index\'s' % up)
    d, s = hex_dist(to_world(F[('index', 0)], C[('index', 0)]), om)
    log('  pen to the index finger\'s first link %.3f mm (%.1f mm up the pen)' % (d.min(), s[d.argmin()]))
    hz = to_world(F['palm'], C['heel'])[:, 2]
    log('  heel of the hand to the paper %.3f mm, at %s of the palm' % (hz.min() - Z_PAPER, np.round(C['heel'][hz.argmin()], 1)))
    z = min(to_world(F[('little', k)], C[('little', k)])[:, 2].min() for k in range(3))
    log('  little finger to the paper %.3f mm' % (z - Z_PAPER))
    for fi in DIGITS:
        z = min(to_world(F[(fi, k)], C[(fi, k)])[:, 2].min() for k in range(3))
        dmin = min(hex_dist(to_world(F[(fi, k)], C[(fi, k)]), om)[0].min() for k in range(3))
        log('  %-6s lowest %.2f mm over the paper; nearest the pen %.3f mm' % (fi, z - Z_PAPER, dmin))
    return out


W_JOINT = np.array([0.0] * 6 + [0.045] * 12 + [0.02, 0.04, 0.04, 0.04] + [0.0])   # how firmly each angle is held to the table's
W_PALM = np.array([0.02, 0.06, 0.06, 0, 0, 0])


def grip_residual(table):
    """what the grip has to satisfy, as a list of errors to be driven to nothing: built once for a pose table's entry"""
    C = clouds()
    x0 = pack(table['near'])

    def res(x):
        p, roll = unpack(x, table); om = rad(roll)
        F = forward(p); r = []; az = {}
        # the three pads on the pen
        for fi in ('index', 'thumb', 'middle'):
            pw = to_world(F[(fi, 2)], C[(fi, 2)])
            d, s = hex_dist(pw, om)
            m, w = softmin(d)
            r.append(12.0 * (m - GAP))
            par = C[(fi, 'par')]
            r.append(0.25 * (float(w @ s) - HOLD[fi][0]))
            r.append(6.0 * (float(w @ par[:, 0]) - HOLD[fi][1]))
            r.append(W_ROUND[fi] * (float(w @ par[:, 1]) - HOLD[fi][2]))
            # the pad should meet a flat of the barrel squarely: its nearest point near the middle of a flat
            q = (w @ pw) - TIP; ang = math.atan2(q @ PEN_E2, q @ PEN_E1); az[fi] = ang
            r.append(1.5 * math.sin(3 * (ang - om)))
        # round the pen (seen from its top): the index on it, the middle finger under it, the thumb's pad opposite the middle
        for e in (az['middle'] - az['index'] - TURN_MID, az['thumb'] - az['middle'] - math.pi):
            r.append(1.2 * math.atan2(math.sin(e), math.cos(e)))
        # the thumb's tip a little further up the pen than the index finger's
        up = float((F[('thumb', 'tip')][:3, 3] - F[('index', 'tip')][:3, 3]) @ PEN_D)
        r.append(2.0 * (max(0.0, THUMB_UP[0] - up) + max(0.0, up - THUMB_UP[1])) + 0.2 * (up - sum(THUMB_UP) / 2))
        # the shaft leans on the index finger's first link, and passes clear of everything else
        d, s = hex_dist(to_world(F[('index', 0)], C[('index', 0)]), om)
        m, w = softmin(d, 0.06)
        r.append((12.0 if m < 0.25 else 3.0) * (m - 0.25))
        for fi in DIGITS:
            for k in range(3):
                if (fi, k) in (('index', 2), ('thumb', 2), ('middle', 2), ('index', 0)): continue
                d, _ = hex_dist(to_world(F[(fi, k)], C[(fi, k)]), om)
                r.append(12.0 * max(0.0, 0.6 - softmin(d, 0.06)[0]))
        d, _ = hex_dist(to_world(F['palm'], C['heel']), om)
        r.append(12.0 * max(0.0, 1.0 - d.min()))
        # the thumb's mound comes out of the palm (the palm is cut back round it): past its ball it is not buried deep
        Pi = np.linalg.inv(F['palm']); q = to_world(Pi @ F[('thumb', 0)], C['mound'])
        r.append(3.0 * float(np.sqrt(np.mean(np.clip(-MOUND_IN - palm_level(q), 0, None) ** 2))))
        # the hand rests on the paper: the heel of the palm's pad, and the little finger
        zh = to_world(F['palm'], C['heel'])[:, 2]
        r.append(12.0 * (softmin(zh)[0] - Z_PAPER - GAP))
        zl = np.concatenate([to_world(F[('little', k)], C[('little', k)])[:, 2] for k in range(3)])
        r.append(12.0 * (softmin(zl)[0] - Z_PAPER - GAP))
        for fi in ('index', 'middle', 'ring', 'thumb'):
            z = np.concatenate([to_world(F[(fi, k)], C[(fi, k)])[:, 2] for k in range(3)])
            r.append(12.0 * max(0.0, Z_PAPER + 0.8 - softmin(z, 0.06)[0]))
        r.append(6.0 * max(0.0, WRIST_UP - p['palm'][5]))      # the wrist's joint clears the desk
        # fingers keep out of one another
        B = {}
        for fi in DIGITS:
            b = C[(fi, 'balls')]
            B[fi] = (np.array([to_world(F[(fi, int(k))], np.array([[x_, y_, z_]]))[0] for k, x_, y_, z_, _ in b]), b[:, 4])
        for a, b_ in (('index', 'middle'), ('middle', 'ring'), ('ring', 'little'), ('thumb', 'index'), ('thumb', 'middle'),
                      ('thumb', 'ring'), ('index', 'ring'), ('middle', 'little')):
            dd = np.linalg.norm(B[a][0][:, None] - B[b_][0][None], axis=2) - B[a][1][:, None] - B[b_][1][None]
            r += list(3.0 * np.clip(0.5 - dd, 0, None).ravel())
        # and stays near the table: a hand's own way of holding a pen
        r += list(W_JOINT * (x - x0))
        r += list(W_PALM * (x[:6] - x0[:6]))
        return np.array(r)
    return res


def lm(res, x, free, passes):
    """least squares by Levenberg and Marquardt's method, over the variables marked free, inside their limits"""
    lo, hi = bounds(); lam = 1e-2
    x = np.clip(x, lo, hi)
    r = res(x); c = float(r @ r); it = 0
    idx = np.nonzero(free)[0]
    for it in range(passes):
        J = np.empty((len(r), len(idx)))
        for jj, j in enumerate(idx):
            xp = x.copy(); xp[j] += 1e-3
            J[:, jj] = (res(xp) - r) / 1e-3
        A = J.T @ J; g = J.T @ r
        ok = False
        for _ in range(14):
            dx = np.linalg.solve(A + lam * (np.diag(np.diag(A)) + 1e-6 * np.eye(len(idx))), -g)
            xn = x.copy(); xn[idx] = np.clip(x[idx] + dx, lo[idx], hi[idx]); rn = res(xn); cn = float(rn @ rn)
            if cn < c:
                gain = c - cn; x, r, c = xn, rn, cn; lam = max(lam / 3, 1e-7); ok = True; break
            lam *= 4
        if not ok or gain < 1e-10: break
    return x, c, it + 1


def solve_grip(pose, log=print):
    """the table's angles are already close (they were found by a wider search, and a long settling, while the hand was being made);
    this settles them onto the contacts exactly"""
    res = grip_residual(pose)
    x = pack(pose, pose.get('roll', 0.0))
    x, c, n = lm(res, x, np.ones(len(x), bool), 40)
    p, roll = unpack(x, pose)
    log('grip: %d passes, cost %.5f; the barrel turned %.1f deg' % (n, c, roll))
    return p, roll


def solve_wrist(pose):
    """the forearm lies along the desk, rising a little towards the elbow: how far back the wrist is bent to put it so.
    (Its sideways bend is the table's: the forearm comes in from the writer's own side.)"""
    dev = pose['wrist'][1]; best = None
    for ext in np.arange(-10, 60.01, 0.25):
        p = dict(pose); p['wrist'] = (float(ext), dev)
        ax = -forward(p)['forearm'][:3, 1]                  # from the wrist towards the elbow
        c = abs(float(ax[2]) - math.sin(rad(FOREARM_RISE)))
        if best is None or c < best[0]: best = (c, float(ext))
    return best[1], dev


FOREARM_RISE = 4.0


def get_pose(name, log=print):
    pose = {k: (list(v) if isinstance(v, (tuple, list)) else v) for k, v in POSES[name].items()}
    roll = 0.0
    if pose.get('solve') == 'grip':
        pose, roll = solve_grip(pose, log)
        pose['wrist'] = list(solve_wrist(pose))
        grip_report(pose, roll, log)
    pose['roll'] = roll
    for k in DIGITS + ('palm', 'wrist'):
        log('  %-6s ' % k + '  '.join('%7.2f' % v for v in pose[k]))
    return pose


if bpy is None:
    if len(sys.argv) > 2 and sys.argv[1] == 'pose':
        from PIL import Image, ImageDraw
        OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
        name = sys.argv[3] if len(sys.argv) > 3 else 'write'
        pose = get_pose(name)
        F = forward(pose); C = clouds()
        views = {'top': ((1, 0, 0), (0, 1, 0)), 'front': ((1, 0, 0), (0, 0, 1)), 'side': ((0, -1, 0), (0, 0, 1)),
                 'thumb': (tuple(unit([-0.5, -0.87, 0])), (0, 0, 1))}
        S = 5.0
        for vn, (ex, ey) in views.items():
            im = Image.new('RGB', (1500, 1100), (16, 16, 16)); d = ImageDraw.Draw(im)
            ex = np.array(ex, float); ey = np.array(ey, float); ez = np.cross(ex, ey)
            items = []
            cols = {'index': (230, 90, 90), 'middle': (90, 220, 110), 'ring': (90, 140, 240), 'little': (230, 200, 80),
                    'thumb': (220, 110, 220)}
            for fi in DIGITS:
                for k in range(3):
                    pw = to_world(F[(fi, k)], C[(fi, k)])
                    sh = (1.0, 0.8, 0.62)[k]
                    items += [(float(q @ ez), float(q @ ex), float(q @ ey), tuple(int(c_ * sh) for c_ in cols[fi])) for q in pw]
            for q in to_world(F['palm'], C['heel']): items.append((float(q @ ez), float(q @ ex), float(q @ ey), (120, 120, 120)))
            om = rad(pose['roll'])
            for s in np.arange(0, PEN_LEN, 0.7):
                for kk in range(6):
                    a = om + kk * math.pi / 3 + math.pi / 6
                    q = TIP + PEN_D * s + (PEN_F / 2 / math.cos(math.pi / 6)) * (math.cos(a) * PEN_E1 + math.sin(a) * PEN_E2)
                    if s < 10: q = TIP + PEN_D * s + (q - TIP - PEN_D * s) * (0.15 + 0.085 * s)
                    items.append((float(q @ ez), float(q @ ex), float(q @ ey), (240, 240, 240)))
            items.sort()
            for _, u, v, col in items:
                x_, y_ = 600 + u * S, 800 - v * S
                d.rectangle((x_ - 1, y_ - 1, x_ + 1, y_ + 1), fill=col)
            if vn != 'top': d.line((0, 800 - Z_PAPER * S, 1500, 800 - Z_PAPER * S), fill=(90, 90, 90))
            im.save(os.path.join(OUT, 'pose-%s-%s.png' % (name, vn)))
        json.dump({k: v for k, v in pose.items() if k != 'solve'}, open(os.path.join(OUT, 'hand-pose.json'), 'w'), indent=1)
        print('written to', OUT)
    else:
        print(__doc__)
    sys.exit(0)


# ════════════════════════════════════════════ from here on, in Blender ════════════════════════════════════════════
import bmesh
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
if not argv:
    print(__doc__); sys.exit(1)
OUT = os.path.abspath(argv[0]); os.makedirs(OUT, exist_ok=True)
SAMPLES = int(argv[1]) if len(argv) > 1 else 320
PCT = int(argv[2]) if len(argv) > 2 else 100
MODE = argv[3] if len(argv) > 3 else 'render'
POSE_NAME = argv[4] if len(argv) > 4 else 'write'

for _o in list(bpy.data.objects): bpy.data.objects.remove(_o, do_unlink=True)
sc = bpy.context.scene
PARTS = []                                                 # every solid part, for the clash test: (object, group)
MM = 0.01                                                  # the scene's unit is 100 mm; every mesh is made in millimetres
I4 = Matrix.Identity(4)
AXM = Matrix.Rotation(math.pi / 2, 4, 'Y')                 # turns a lathe's axis (z) along a link's pin (x)
E4 = np.eye(4)
HAIR = 0.03                                                # fixed parts that sit on one another: this far apart (mm)


def W(T):
    """a part's frame (4 x 4, millimetres) as its object's matrix"""
    return Matrix.Scale(MM, 4) @ Matrix(np.asarray(T).tolist())


# ───────────────────────────── materials ─────────────────────────────
def new_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    return m, m.node_tree, m.node_tree.nodes['Principled BSDF']


def nd(nt, kind, ins=None, **props):
    n = nt.nodes.new(kind)
    for k, v in props.items(): setattr(n, k, v)
    for k, v in (ins or {}).items():
        if isinstance(v, bpy.types.NodeSocket): nt.links.new(v, n.inputs[k])
        else: n.inputs[k].default_value = v
    return n


def mth(nt, op, a, b=None, c=None, clamp=False):
    ins = {0: a}
    if b is not None: ins[1] = b
    if c is not None: ins[2] = c
    return nd(nt, 'ShaderNodeMath', ins, operation=op, use_clamp=clamp).outputs[0]


def grain(nt, b, scale=27.0, strength=0.07, dist=0.00024, after=None):
    """the fine tooth of a blasted or anodised face: a small bump from noise fixed to the part (scale: per millimetre)"""
    tc = nd(nt, 'ShaderNodeTexCoord')
    nz = nd(nt, 'ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': scale, 'Detail': 2.0})
    ins = {'Height': nz.outputs['Fac'], 'Strength': strength, 'Distance': dist}
    if after is not None: ins['Normal'] = after
    bp = nd(nt, 'ShaderNodeBump', ins)
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return tc


def plain(name, grey, metal=0.0, rough=0.5, tooth=None, **ins):
    m, nt, b = new_mat(name)
    b.inputs['Base Color'].default_value = (grey, grey, grey, 1)
    b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    for k, v in ins.items(): b.inputs[k.replace('_', ' ')].default_value = v
    if tooth: grain(nt, b, *tooth)
    return m


def tag_bitmap(seed=23):
    """The tag's marking, made here: a block of square cells, a strip of bars over a rule, a row of ticks. The cells and the bars are random: no finder pattern, no clock track, no start or stop bars, no check digits,
    so it is not a code of any standard and a reader finds nothing in it. There are no characters in it at all."""
    W_, H_ = 1024, 512
    a = np.zeros((H_, W_), np.float32)
    rng = np.random.default_rng(seed)
    n, cell = 14, 26                                        # (fine and dense, so no group of cells reads as a sign)
    x0, y0 = 70, (H_ - n * cell) // 2
    cells = rng.random((n, n)) < 0.55
    for i in range(n):
        for j in range(n):
            if cells[i, j]: a[y0 + i * cell:y0 + (i + 1) * cell - 3, x0 + j * cell:x0 + (j + 1) * cell - 3] = 1
    x = 540; top, bot = y0 - 20, y0 + 230
    while x < W_ - 90:                                      # the bars
        w_ = int(rng.choice([14, 14, 28, 42]))
        a[top:bot, x:x + w_] = 1
        x += w_ + int(rng.choice([14, 14, 28]))
    a[bot + 20:bot + 30, 540:W_ - 60] = 1                    # a rule under them
    for i, x in enumerate(range(540, W_ - 70, 22)):          # and ticks, every fifth one long
        a[bot + 52:bot + (120 if i % 5 == 0 else 86), x:x + 8] = 1
    k = np.array([1, 4, 6, 4, 1], np.float32) / 16
    for ax in (0, 1):
        a = sum(np.roll(a, s_ - 2, ax) * k[s_] for s_ in range(5))
    img = bpy.data.images.new('tag', W_, H_, alpha=False, float_buffer=True, is_data=True)
    px = np.zeros((H_, W_, 4), np.float32); px[..., 0] = a[::-1]; px[..., 3] = 1
    img.pixels.foreach_set(px.ravel()); img.pack()
    return img


def build_materials():
    Mt = {}
    # the covers: pressed sheet, grey anodised, bead-blasted satin: a slow unevenness in the gloss, a fine tooth; each
    # cover a small step of tone from the next. The back plate is the same, with the tag marked into it
    for name in ('cover', 'plate'):
        m, nt, b = new_mat(name)
        tc = nd(nt, 'ShaderNodeTexCoord')
        slow = nd(nt, 'ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': 0.05, 'Detail': 3.0}).outputs['Fac']
        rnd = nd(nt, 'ShaderNodeObjectInfo').outputs['Random']
        base = mth(nt, 'ADD', mth(nt, 'MULTIPLY', rnd, 0.04), COVER_TONE)
        rough = mth(nt, 'ADD', mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', slow, 0.5), 0.16), 0.45)
        after = None
        if name == 'plate':
            x0, y0, x1, y1 = TAG
            mp = nd(nt, 'ShaderNodeMapping', {'Vector': tc.outputs['Object'], 'Scale': (1 / (x1 - x0), 1 / (y1 - y0), 1.0),
                                              'Location': (-x0 / (x1 - x0), -y0 / (y1 - y0), 0.0)})
            tx = nd(nt, 'ShaderNodeTexImage', {'Vector': mp.outputs['Vector']}, image=tag_bitmap(), extension='CLIP', interpolation='Cubic')
            mark = nd(nt, 'ShaderNodeSeparateColor', {'Color': tx.outputs['Color']}).outputs[0]
            base = nd(nt, 'ShaderNodeMix', {'Factor': mth(nt, 'MULTIPLY', mark, 0.88), 'A': base, 'B': 0.03}).outputs['Result']
            rough = mth(nt, 'ADD', rough, mth(nt, 'MULTIPLY', mark, 0.22))
            after = nd(nt, 'ShaderNodeBump', {'Height': mark, 'Strength': 0.5, 'Distance': 0.0004}, invert=True).outputs['Normal']
        nt.links.new(base, b.inputs['Base Color'])
        b.inputs['Metallic'].default_value = 1.0
        nt.links.new(rough, b.inputs['Roughness'])
        nz = nd(nt, 'ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': 2.2, 'Detail': 3.0})
        ins = {'Height': nz.outputs['Fac'], 'Strength': 0.15, 'Distance': 0.002}
        if after is not None: ins['Normal'] = after
        bp = nd(nt, 'ShaderNodeBump', ins)
        nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
        Mt[name] = m
    # the nail: the same sheet, polished
    m, nt, b = new_mat('nail')
    b.inputs['Base Color'].default_value = (COVER_TONE * 1.12,) * 3 + (1,); b.inputs['Metallic'].default_value = 1.0
    b.inputs['Roughness'].default_value = 0.26
    Mt['nail'] = m
    Mt['frame'] = plain('frame', FRAME_TONE, 1.0, 0.38, tooth=(4.5, 0.05, 0.001))       # machined, dark anodised
    Mt['steel'] = plain('steel', 0.62, 1.0, 0.28, tooth=(5.0, 0.03, 0.001))             # pins, screws, ferrules, the comb
    Mt['clip'] = plain('clip', 0.22, 1.0, 0.34)                                         # spring steel
    Mt['void'] = plain('void', 0.004, 0.0, 0.9)
    Mt['rubber'] = plain('rubber', 0.018, 0.0, 0.6, tooth=(2.6, 0.06, 0.002))
    # the fingertips' rubber: finely ribbed across the finger
    m, nt, b = new_mat('rubber-rib')
    b.inputs['Base Color'].default_value = (0.018, 0.018, 0.018, 1); b.inputs['Roughness'].default_value = 0.58
    tc = nd(nt, 'ShaderNodeTexCoord')
    sy = nd(nt, 'ShaderNodeSeparateXYZ', {'Vector': tc.outputs['Object']}).outputs['Y']
    wv = mth(nt, 'SINE', mth(nt, 'MULTIPLY', sy, 2 * math.pi / 0.8))
    bp = nd(nt, 'ShaderNodeBump', {'Height': wv, 'Strength': 0.5, 'Distance': 0.0016})
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    Mt['rubber-rib'] = m
    # the tendons: braided steel cable (the braid is a bump, from the tube's own UVs: along it in turns of its girth)
    m, nt, b = new_mat('cable')
    b.inputs['Base Color'].default_value = (0.70, 0.70, 0.70, 1); b.inputs['Roughness'].default_value = 0.34
    b.inputs['Metallic'].default_value = 1.0
    uvn = nd(nt, 'ShaderNodeUVMap', uv_map='tube')
    s2 = nd(nt, 'ShaderNodeSeparateXYZ', {'Vector': uvn.outputs['UV']})
    u_, v_ = s2.outputs['X'], s2.outputs['Y']
    w1 = mth(nt, 'SINE', mth(nt, 'MULTIPLY', mth(nt, 'ADD', u_, v_), 6.2832 * 5))
    w2 = mth(nt, 'SINE', mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', u_, v_), 6.2832 * 5))
    bp = nd(nt, 'ShaderNodeBump', {'Height': mth(nt, 'MAXIMUM', w1, w2), 'Strength': 0.7, 'Distance': 0.0010})
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    Mt['cable'] = m
    # the pen: a clear barrel, the ink in its tube, a brass point, a dark plug
    m, nt, b = new_mat('clear')
    b.inputs['Base Color'].default_value = (1, 1, 1, 1); b.inputs['Roughness'].default_value = 0.04
    b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['IOR'].default_value = 1.56
    Mt['clear'] = m
    Mt['tube'] = plain('tube', 0.55, 0.0, 0.3)
    Mt['inkwell'] = plain('inkwell', 0.006, 0.0, 0.18)
    Mt['brass'] = plain('brass', 0.52, 1.0, 0.24, tooth=(5.0, 0.03, 0.001))
    Mt['plug'] = plain('plug', 0.02, 0.0, 0.32)
    # the paper: ruled every 8 mm, with a margin line; the ink on it
    m, nt, b = new_mat('paper')
    tc = nd(nt, 'ShaderNodeTexCoord')
    s3 = nd(nt, 'ShaderNodeSeparateXYZ', {'Vector': tc.outputs['Object']})
    v = mth(nt, 'ABSOLUTE', mth(nt, 'SUBTRACT', mth(nt, 'FRACT', mth(nt, 'ADD', mth(nt, 'DIVIDE', s3.outputs['Y'], RULE), 100.5)), 0.5))
    rule = mth(nt, 'LESS_THAN', v, 0.5 * 0.3 / RULE)
    rule = mth(nt, 'MULTIPLY', rule, mth(nt, 'LESS_THAN', s3.outputs['Y'], PAGE_TOP - 19.0))          # no rules in the head of the page
    marg = mth(nt, 'LESS_THAN', mth(nt, 'ABSOLUTE', mth(nt, 'SUBTRACT', s3.outputs['X'], MARGIN_X)), 0.2)
    line = mth(nt, 'MAXIMUM', mth(nt, 'MULTIPLY', rule, 0.5), mth(nt, 'MULTIPLY', marg, 0.6))
    fib = nd(nt, 'ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': 0.35, 'Detail': 4.0}).outputs['Fac']
    base = mth(nt, 'ADD', PAPER_GREY, mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', fib, 0.5), 0.05))
    base = mth(nt, 'MULTIPLY', base, mth(nt, 'SUBTRACT', 1.0, line))
    nt.links.new(base, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.7
    nz = nd(nt, 'ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': 1.2, 'Detail': 3.0})
    bp = nd(nt, 'ShaderNodeBump', {'Height': nz.outputs['Fac'], 'Strength': 0.06, 'Distance': 0.002})
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    Mt['paper'] = m
    Mt['paper-edge'] = plain('paper-edge', PAPER_GREY * 0.8, 0.0, 0.8)
    Mt['ink'] = plain('ink', 0.012, 0.0, 0.3)
    # the desk: a dark laminate with a soft gloss, a fine grain along its length
    m, nt, b = new_mat('desk')
    tc = nd(nt, 'ShaderNodeTexCoord')
    n1 = nd(nt, 'ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': 0.012, 'Detail': 4.0}).outputs['Fac']
    mp = nd(nt, 'ShaderNodeMapping', {'Vector': tc.outputs['Object'], 'Scale': (0.02, 1.0, 1.0)})
    n2 = nd(nt, 'ShaderNodeTexNoise', {'Vector': mp.outputs['Vector'], 'Scale': 1.2, 'Detail': 3.0}).outputs['Fac']
    b.inputs['Base Color'].default_value = (0.014, 0.014, 0.014, 1)
    rough = mth(nt, 'ADD', mth(nt, 'ADD', mth(nt, 'MULTIPLY', n1, 0.10), mth(nt, 'MULTIPLY', n2, 0.12)), 0.22)
    nt.links.new(rough, b.inputs['Roughness'])
    bp = nd(nt, 'ShaderNodeBump', {'Height': n2, 'Strength': 0.04, 'Distance': 0.002})
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    Mt['desk'] = m
    # the jumper: a mid-dark wool knit. Its stitches (columns of small v's, in the sleeve's own frame: y along it, the
    # angle round it) as a bump; a soft sheen; a slow unevenness in the yarn's tone
    m, nt, b = new_mat('knit')
    tc = nd(nt, 'ShaderNodeTexCoord'); sx = nd(nt, 'ShaderNodeSeparateXYZ', {'Vector': tc.outputs['Object']})
    u = sx.outputs['Y']; v = mth(nt, 'MULTIPLY', mth(nt, 'ARCTAN2', mth(nt, 'ADD', sx.outputs['Z'], 4.0), sx.outputs['X']), KNIT_R)
    wale = mth(nt, 'ABSOLUTE', mth(nt, 'SUBTRACT', mth(nt, 'FRACT', mth(nt, 'DIVIDE', v, KNIT_W)), 0.5))           # 0 mid-column, 0.5 between
    course = mth(nt, 'FRACT', mth(nt, 'ADD', mth(nt, 'DIVIDE', u, KNIT_C), mth(nt, 'MULTIPLY', wale, 1.4)))             # (each leg leans in)
    # each stitch two legs, side by side and leaning together: two rounded lobes making a v, packed so they touch
    dx = mth(nt, 'DIVIDE', mth(nt, 'SUBTRACT', wale, 0.25), 0.26); dt = mth(nt, 'DIVIDE', mth(nt, 'SUBTRACT', course, 0.5), 0.62)
    r2 = mth(nt, 'ADD', mth(nt, 'MULTIPLY', dx, dx), mth(nt, 'MULTIPLY', dt, dt))
    hgt = mth(nt, 'POWER', mth(nt, 'MAXIMUM', mth(nt, 'SUBTRACT', 1.0, r2), 0.0), 0.8)
    fz = nd(nt, 'ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': 1.6, 'Detail': 6.0}).outputs['Fac']
    hgt = mth(nt, 'ADD', hgt, mth(nt, 'MULTIPLY', fz, 0.35))
    # on the cuff the rib (in the mesh) carries it: the stitches there only faint
    oncuff = mth(nt, 'MINIMUM', mth(nt, 'MAXIMUM', mth(nt, 'DIVIDE', mth(nt, 'SUBTRACT', u, JUMP_Y[0] - CUFF - 3.0), 3.0), 0.0), 1.0)
    hgt = mth(nt, 'MULTIPLY', hgt, mth(nt, 'SUBTRACT', 1.0, mth(nt, 'MULTIPLY', oncuff, 0.7)))
    slow = nd(nt, 'ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': 0.03, 'Detail': 3.0}).outputs['Fac']
    base = mth(nt, 'ADD', KNIT_TONE, mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', slow, 0.5), 0.012))
    base = mth(nt, 'MULTIPLY', base, mth(nt, 'ADD', 0.72, mth(nt, 'MULTIPLY', hgt, 0.28)))                              # (the valleys a little darker)
    nt.links.new(base, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.88
    b.inputs['Sheen Weight'].default_value = 0.9; b.inputs['Sheen Roughness'].default_value = 0.45
    b.inputs['Sheen Tint'].default_value = (0.7, 0.7, 0.7, 1.0)
    bp = nd(nt, 'ShaderNodeBump', {'Height': hgt, 'Strength': 0.6, 'Distance': 0.005})
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    Mt['knit'] = m
    if MODE == 'clay':
        clay = plain('clay', 0.5, 0.0, 0.6)
        for k in Mt:
            if k not in ('clear',): Mt[k] = clay
    return Mt


COVER_TONE = float(os.environ.get('HAND_COVER', 0.34))
PADRIB = bool(os.environ.get('HAND_PADRIB'))                   # the links' pads ribbed like the tips' (close up, a smooth pad reads as skin)
FRAME_TONE = float(os.environ.get('HAND_FRAME', 0.07))
KNIT_TONE = 0.075                                          # the jumper: a mid-dark wool
KNIT_R, KNIT_W, KNIT_C = 25.0, 3.0, 2.5                    # its stitches: mm to a radian round the sleeve; a column's width; a row's height


# ───────────────────────────── geometry helpers ─────────────────────────────
def mesh_obj(name, verts, faces, mats, world=I4, sharp=None, group=None, index=1, uv=None, fmat=None, clash=True):
    """a mesh object from arrays. faces: an (n, 3 or 4) array, or a list of such arrays; uv: per face corner"""
    if isinstance(faces, np.ndarray): faces = [faces]
    faces = [f for f in faces if len(f)]
    me = bpy.data.meshes.new(name)
    verts = np.asarray(verts, np.float32)
    me.vertices.add(len(verts)); me.vertices.foreach_set('co', verts.ravel())
    loops = np.concatenate([f.ravel() for f in faces]).astype(np.int32)
    starts, at = [], 0
    for f in faces:
        starts.append(at + np.arange(len(f), dtype=np.int32) * f.shape[1]); at += f.size
    starts = np.concatenate(starts)
    me.loops.add(len(loops)); me.loops.foreach_set('vertex_index', loops)
    me.polygons.add(len(starts)); me.polygons.foreach_set('loop_start', starts)
    if fmat is not None: me.polygons.foreach_set('material_index', np.asarray(fmat, np.int32))
    me.update(calc_edges=True); me.validate()
    if uv is not None:
        me.uv_layers.new(name=uv[0]).data.foreach_set('uv', np.asarray(uv[1], np.float32).ravel())
    for m in (mats if isinstance(mats, (list, tuple)) else [mats]): me.materials.append(m)
    me.shade_smooth()
    if sharp is not None: me.set_sharp_from_angle(angle=rad(sharp))
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    ob.matrix_world = world; ob.pass_index = index
    if clash: PARTS.append((ob, group or name))
    return ob


def rounded(prof, r=0.15, k=3):
    """a closed profile with every corner eased (the tool's radius, or a broken edge)"""
    prof = [np.array(p, float) for p in prof]; n = len(prof); out = []
    for i in range(n):
        a, b, c_ = prof[i - 1], prof[i], prof[(i + 1) % n]
        u, v = a - b, c_ - b; lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        if lu < 1e-9 or lv < 1e-9 or b[0] < 1e-7 or r <= 0:
            out.append(b); continue
        u, v = u / lu, v / lv
        ang = math.acos(max(-1.0, min(1.0, float(u @ v))))
        if ang > rad(160):
            out.append(b); continue
        t = min(r / math.tan(ang / 2), 0.42 * lu, 0.42 * lv)
        p0, p1 = b + u * t, b + v * t
        for s_ in np.linspace(0, 1, k + 1): out.append((1 - s_) ** 2 * p0 + 2 * s_ * (1 - s_) * b + s_ * s_ * p1)
    return np.array(out)


def lathe(name, prof, mats, n=64, world=I4, sharp=38, r=0.15, matf=None, group=None, index=1, clash=True, a0=0.0):
    """a turned part: a closed profile of (radius, height) spun round z. matf(radius, height) picks a face's material."""
    prof = rounded(prof, r) if r else np.array(prof, float)
    m = len(prof)
    area_ = 0.5 * float(np.sum(prof[:, 0] * np.roll(prof[:, 1], -1) - np.roll(prof[:, 0], -1) * prof[:, 1]))
    if area_ < 0: prof = prof[::-1]                         # counter-clockwise in (r, z): the faces then point outwards
    a = a0 + np.arange(n) / n * 2 * np.pi
    rr = np.repeat(prof[:, 0][:, None], n, 1)
    v = np.stack([rr * np.cos(a)[None], rr * np.sin(a)[None], np.repeat(prof[:, 1][:, None], n, 1)], -1).reshape(-1, 3)
    i = np.arange(m)[:, None]; j = np.arange(n)[None, :]
    i2 = (i + 1) % m; j2 = (j + 1) % n
    f = np.stack([i * n + j + 0 * j2, i * n + j2 + 0 * i, i2 * n + j2, i2 * n + j + 0 * i2], -1).reshape(-1, 4)
    fm = None
    if matf:
        rm = 0.5 * (prof[:, 0] + np.roll(prof[:, 0], -1)); zm = 0.5 * (prof[:, 1] + np.roll(prof[:, 1], -1))
        fm = np.repeat(np.array([matf(float(a_), float(b_)) for a_, b_ in zip(rm, zm)]), n)
    ob = mesh_obj(name, v, f, mats, world, sharp, group, index, fmat=fm, clash=clash)
    if np.any(prof[:, 0] < 1e-7):                           # it reaches the axis: close the ends properly
        bm = bmesh.new(); bm.from_mesh(ob.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(ob.data); bm.free(); ob.data.update()
        ob.data.shade_smooth(); ob.data.set_sharp_from_angle(angle=rad(sharp))
    return ob


def prism(name, pts2, z0, z1, mats, world=I4, group=None, sharp=30, index=1, clash=True, frame=None):
    """a flat outline pushed from z0 to z1; frame = (origin, x, y, z) places it instead"""
    pts2 = np.asarray(pts2, float); n = len(pts2)
    v = np.concatenate([np.c_[pts2, np.full(n, z0)], np.c_[pts2, np.full(n, z1)]])
    if frame is not None:
        o, fx, fy, fz = [np.asarray(q, float) for q in frame]
        v = o[None] + v[:, 0, None] * fx[None] + v[:, 1, None] * fy[None] + v[:, 2, None] * fz[None]
    j = np.arange(n); j2 = (j + 1) % n
    side_ = np.stack([j, j2, j2 + n, j + n], 1)
    ob = mesh_obj(name, v, [side_], mats, world, None, group, index, clash=clash)
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table()
    bm.faces.new([bm.verts[i] for i in range(n - 1, -1, -1)]); bm.faces.new([bm.verts[i + n] for i in range(n)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data); bm.free(); ob.data.update()
    ob.data.shade_smooth(); ob.data.set_sharp_from_angle(angle=rad(sharp))
    return ob


YZX = ((0, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0))            # an outline drawn in (y, z), pushed along x


def side(name, pts_yz, x0, x1, mats, world, **kw):
    return prism(name, pts_yz, x0, x1, mats, world, frame=YZX, **kw)


def circle(c, r, n=32, a0=0.0):
    a = a0 + np.arange(n) / n * 2 * np.pi
    return np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a)]


TURN = 0.0412                                              # (a cutter's flats are turned off the angles the parts' own faces lie at)


def xcyl(y, z, r, x0, x1, world, n=32):
    """a round cutter along x"""
    return side('cyl', circle((y, z), r, n, TURN), x0, x1, MAT['void'], world, clash=False)


def zcyl(x, y, r, z0, z1, world, n=24, frame=None):
    return prism('cyl', circle((x, y), r, n, TURN), z0, z1, MAT['void'], world, clash=False, frame=frame)


DEBUG = bool(os.environ.get('HAND_DEBUG'))
BAD = []                                                   # parts a boolean left open (it must stay empty)


def open_edges(me):
    """how many of a mesh's edges do not join exactly two faces (a closed solid has none), and how many faces it has"""
    bm = bmesh.new(); bm.from_mesh(me)
    op = [e for e in bm.edges if len(e.link_faces) != 2]; n = len(op); f = len(bm.faces)
    if n and DEBUG:
        co = np.array([v.co[:] for e in op for v in e.verts])
        print('    open edges from', co.min(0).round(3), 'to', co.max(0).round(3))
        if os.environ.get('HAND_DEBUG') == '2':
            for e in op[:14]: print('     ', len(e.link_faces), np.round(e.verts[0].co[:], 4), np.round(e.verts[1].co[:], 4))
    bm.free()
    return n, f


def boolean(ob, others, op='DIFFERENCE', sharp=38):
    """take the cutters out of the part (or join them to it, or keep what they share): they are used up. The result is
    checked: a boolean that leaves the part open has gone wrong, and is reported"""
    for grp in ([[c_] for c_ in others] if DEBUG else [others]):
        for c_ in grp:
            md = ob.modifiers.new('b', 'BOOLEAN'); md.operation = op; md.solver = 'EXACT'; md.object = c_
        bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        old = ob.data; ob.modifiers.clear(); ob.data = me; bpy.data.meshes.remove(old)
        n, f = open_edges(me)
        if n or not f:
            print('  BOOLEAN: %s left open (%d edges, %d faces) by %s of %s' % (ob.name, n, f, op, ', '.join(c_.name for c_ in grp)))
            BAD.append(ob.name)
    me.shade_smooth(); me.set_sharp_from_angle(angle=rad(sharp))
    for c_ in others:
        PARTS[:] = [p for p in PARTS if p[0] is not c_]
        bpy.data.objects.remove(c_, do_unlink=True)
    return ob


def cut(ob, cutters, sharp=38): return boolean(ob, cutters, 'DIFFERENCE', sharp)


def bevel(ob, width=0.22, seg=1, sharp=30, angle=40.0):
    """break the part's edges: one flat for machined metal, a few for rubber"""
    if os.environ.get('HAND_NOBEVEL'): return ob
    md = ob.modifiers.new('bevel', 'BEVEL'); md.width = width; md.segments = seg; md.limit_method = 'ANGLE'
    md.angle_limit = rad(angle); md.use_clamp_overlap = True
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    old = ob.data; ob.modifiers.clear(); ob.data = me; bpy.data.meshes.remove(old)
    me.shade_smooth(); me.set_sharp_from_angle(angle=rad(sharp))
    return ob


def loft(name, rings, mats, world=I4, group=None, sharp=40, index=1, clash=True, closed=False, fmat=None):
    """a skin over a row of rings (each the same number of points); its two ends are capped, or the row closes on itself"""
    rings = [np.asarray(r_, float) for r_ in rings]; k = len(rings); n = len(rings[0])
    v = np.concatenate(rings)
    kk = k if closed else k - 1
    i = np.arange(kk)[:, None]; j = np.arange(n)[None, :]; j2 = (j + 1) % n; i2 = (i + 1) % k
    f = np.stack([i * n + j, i * n + j2 + 0 * i, i2 * n + j2, i2 * n + j + 0 * i], -1).reshape(-1, 4)
    ob = mesh_obj(name, v, [f], mats, world, None, group, index, clash=clash, fmat=fmat)
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table()
    if not closed:
        bm.faces.new([bm.verts[i_] for i_ in range(n - 1, -1, -1)])
        bm.faces.new([bm.verts[(k - 1) * n + i_] for i_ in range(n)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data); bm.free(); ob.data.update()
    ob.data.shade_smooth(); ob.data.set_sharp_from_angle(angle=rad(sharp))
    return ob


def frame_of(n, spin=0.0):
    """two unit vectors square to n (and to each other), turned by spin"""
    n = unit(n)
    a = unit(np.cross(n, [0.3, 0.5, 0.81])); b = np.cross(n, a)
    return math.cos(spin) * a + math.sin(spin) * b, -math.sin(spin) * a + math.cos(spin) * b, n


_SCREW = [None]


def screw_at(name, T, o, n, hr, spin=0.0, group='screws'):
    """the one screw used everywhere: a low dome head with a hex socket (a mesh made once, placed many times).
    T: the frame it is given in; o: the middle of its seat; n: the way it faces; hr: the head's radius (mm)"""
    if _SCREW[0] is None:
        prof = [(0.0, 0.0), (1.0, 0.0), (1.0, 0.10)] + [(math.cos(t) * 1.0, 0.10 + math.sin(t) * 0.30)
                                                         for t in np.linspace(0.12, math.pi / 2, 9)[:-1]] + [(0.0, 0.40)]
        base = lathe('screw-mesh', prof, [MAT['steel'], MAT['void']], n=40, world=I4, sharp=50, r=0.03, clash=False)
        hexp = [(0.52 * math.cos(a), 0.52 * math.sin(a)) for a in np.arange(6) * math.pi / 3]
        cutter = prism('hex', hexp, 0.14, 0.7, [MAT['void']], world=I4, clash=False)
        cut(base, [cutter], 40)
        _SCREW[0] = base.data
        bpy.data.objects.remove(base, do_unlink=True)
    ex, ey, ez = frame_of(n, spin)
    Lm = np.eye(4); Lm[:3, 0] = ex * hr; Lm[:3, 1] = ey * hr; Lm[:3, 2] = ez * hr; Lm[:3, 3] = o
    ob = bpy.data.objects.new(name, _SCREW[0]); sc.collection.objects.link(ob)
    ob.matrix_world = W(np.asarray(T) @ Lm); ob.pass_index = 1
    PARTS.append((ob, group))
    return ob


def counterbore(o, n, hr, depth=None, length=6.0):
    """a round cutter for a screw's seat: from depth below o (a point of the surface), outwards along n"""
    ex, ey, ez = frame_of(n)
    depth = 0.4 * hr + 0.05 if depth is None else depth
    o = np.asarray(o, float) - ez * depth
    return prism('cb', circle((0, 0), hr * 1.22, 24), 0.0, length, MAT['void'], CUR[0], clash=False, frame=(o, ex, ey, ez)), o


CUR = [I4]                                                 # the frame the cutters being made belong to


def sweep(name, line, r, mats, nseg=12, group=None, world=None, index=1, clash=True):
    """a tube along a line (millimetres, in the given frame), its two ends closed flat"""
    line = np.asarray(line, float); m = len(line)
    T = np.gradient(line, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    nrm = np.zeros((m, 3)); n0 = np.cross(T[0], [0, 0, 1.0])
    if np.linalg.norm(n0) < 1e-6: n0 = np.cross(T[0], [1.0, 0, 0])
    nrm[0] = unit(n0)
    for i in range(1, m):
        v = nrm[i - 1] - T[i] * (nrm[i - 1] @ T[i]); nrm[i] = v / np.linalg.norm(v)
    bn = np.cross(T, nrm)
    a = np.arange(nseg) / nseg * 2 * np.pi
    ring = lambda c_, n_, b_, rr: c_[None] + rr * (np.cos(a)[:, None] * n_[None] + np.sin(a)[:, None] * b_[None])
    rings = [ring(line[0], nrm[0], bn[0], 1e-4)] + [ring(line[i], nrm[i], bn[i], r) for i in range(m)] + \
            [ring(line[-1], nrm[-1], bn[-1], 1e-4)]
    v = np.concatenate(rings); k = len(rings)
    i = np.arange(k - 1)[:, None]; j = np.arange(nseg)[None, :]; j2 = (j + 1) % nseg
    f = np.stack([i * nseg + j, i * nseg + j2 + 0 * i, (i + 1) * nseg + j2, (i + 1) * nseg + j + 0 * i], -1).reshape(-1, 4)
    s_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]) / (2 * math.pi * r)
    uu = np.concatenate([[0.0], s_, [s_[-1]]])
    U0 = np.repeat(uu[:-1][:, None], nseg, 1); U1 = np.repeat(uu[1:][:, None], nseg, 1)
    V0 = np.repeat((np.arange(nseg) / nseg)[None], k - 1, 0); V1 = V0 + 1 / nseg
    uv = np.stack([np.stack([U0, V0], -1), np.stack([U0, V1], -1), np.stack([U1, V1], -1), np.stack([U1, V0], -1)], 2).reshape(-1, 2)
    return mesh_obj(name, v, f, mats, world if world is not None else W(E4), 40, group, index, uv=('tube', uv), clash=clash)


def dense(pts, step=1.0):
    """a polyline with points put in along its straights, so a tube swept along it keeps its section"""
    out = [np.asarray(pts[0], float)]
    for a, b in zip(pts[:-1], pts[1:]):
        a = np.asarray(a, float); b = np.asarray(b, float); d = np.linalg.norm(b - a)
        n = max(1, int(d / step))
        for s_ in np.arange(1, n + 1) / n: out.append(a + (b - a) * s_)
    return np.array(out)


def round_poly(pts, r, k=5):
    """a polygon with its corners rounded to r"""
    pts = [np.array(p, float) for p in pts]; n = len(pts); out = []
    for i in range(n):
        a, b, c_ = pts[i - 1], pts[i], pts[(i + 1) % n]
        u, v = unit(a - b), unit(c_ - b)
        ang = math.acos(max(-1.0, min(1.0, float(u @ v))))
        if ang > rad(172): out.append(b); continue
        t = min(r / math.tan(ang / 2), 0.45 * np.linalg.norm(a - b), 0.45 * np.linalg.norm(c_ - b))
        rr = t * math.tan(ang / 2)
        cen = b + unit(u + v) * (rr / math.sin(ang / 2))
        p0, p1 = b + u * t, b + v * t
        a0 = math.atan2(*(p0 - cen)[::-1]); a1 = math.atan2(*(p1 - cen)[::-1])
        da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        for s_ in np.linspace(0, 1, k + 1): out.append(cen + rr * np.array([math.cos(a0 + da * s_), math.sin(a0 + da * s_)]))
    return np.array(out)


def inset_poly(pts, d):
    """a convex-cornered outline moved inwards by d (counter-clockwise outline; negative d moves it out)"""
    pts = np.asarray(pts, float); n = len(pts); out = []
    for i in range(n):
        a, b, c_ = pts[i - 1], pts[i], pts[(i + 1) % n]
        e0, e1 = unit(b - a), unit(c_ - b)
        n0 = np.array([-e0[1], e0[0]]); n1 = np.array([-e1[1], e1[0]])
        out.append(b + d * (n0 + n1) / (1 + float(n0 @ n1)))
    return np.array(out)


# ───────────────────────────── the skins: shells and pads made from the outside's sections ─────────────────────────────
NPHI = 72                                                  # points round a finger's section


def grid_solid(name, P, mats, world, apex=None, group=None, clash=True, sharp=50, index=1):
    """a closed solid from a grid of rings (ny, n, 3), each ring closed: its first ring capped flat, its last capped flat
    or drawn to one point (apex)"""
    P = np.asarray(P, float); ny, n = P.shape[:2]
    v = P.reshape(-1, 3)
    i = np.arange(ny - 1)[:, None]; j = np.arange(n)[None, :]; j2 = (j + 1) % n
    f = np.stack([i * n + j, i * n + j2 + 0 * i, (i + 1) * n + j2, (i + 1) * n + j + 0 * i], -1).reshape(-1, 4)
    faces = [f]
    if apex is not None:
        v = np.concatenate([v, np.asarray(apex, float)[None]]); a = len(v) - 1; jj = np.arange(n)
        faces.append(np.stack([(ny - 1) * n + jj, (ny - 1) * n + (jj + 1) % n, np.full(n, a)], 1))
    ob = mesh_obj(name, v, faces, mats, world, None, group, index, clash=clash)
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table()
    bm.faces.new([bm.verts[q] for q in range(n - 1, -1, -1)])
    if apex is None: bm.faces.new([bm.verts[(ny - 1) * n + q] for q in range(n)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bm.calc_volume(signed=True) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)     # (outwards, whatever the rings' turn)
    bm.to_mesh(ob.data); bm.free(); ob.data.update()
    ob.data.shade_smooth(); ob.data.set_sharp_from_angle(angle=rad(sharp))
    return ob


def offset_grid(P, off, keep_last=True):
    """the grid moved inwards by off along its own normals (its first ring, and its last, kept in their planes)"""
    if callable(off): off = np.asarray([off(y) for y in P[:, 0, 1]], float)[:, None, None]
    elif off == 0: return P.copy()
    dy = np.gradient(P, axis=0); dp = (np.roll(P, -1, 1) - np.roll(P, 1, 1)) / 2
    n = np.cross(dy, dp); n /= np.linalg.norm(n, axis=2)[..., None] + 1e-12
    if np.mean(np.sum((P - P.mean(1, keepdims=True)) * n, -1)) < 0: n = -n          # (outwards)
    Q = P - n * off
    Q[0, :, 1] = P[0, :, 1]
    if keep_last: Q[-1, :, 1] = P[-1, :, 1]
    return Q


def link_grid(fi, k, y0, y1, dy=0.5, n=NPHI):
    """a link's outside as rings along it; for the last link the rings run into the tip, which is returned as its apex"""
    phi = np.linspace(-math.pi, math.pi, n, endpoint=False) + math.pi / n
    ys = np.linspace(y0, y1, max(3, int((y1 - y0) / dy) + 1))
    if k == 2:                                             # (closer rings where the tip rounds off)
        L = LEN[fi][2]; yr = L - TIP_R * OUTW[fi][3]
        ys = np.concatenate([ys[ys < yr], yr + (L - yr) * np.sin(np.linspace(0, math.pi / 2, 26))[:-1]])
    rings = []
    for y in ys:
        a, ht, hb, z0 = outer_sec(fi, k, y)
        x, z = sec_pt(a, ht, hb, phi)
        rings.append(np.stack([x, np.full(n, y), z + z0], -1))
    apex = None
    if k == 2: apex = np.array([0.0, LEN[fi][2], TIP_Z * OUTW[fi][3]])
    return np.array(rings), apex


def skin_solid(fi, k, off, world, name='hull', mats=None, group=None, clash=False, y0=None, y1=None):
    """link k's outside (off 0) or the surface off inside it, as a closed solid"""
    L = LEN[fi][k]
    e = 3.0 + (0.8 if (callable(off) or off) else 0.0)     # (an inner surface runs on past the outside's ends: no shared caps)
    y0 = -e if y0 is None else y0; y1 = (L + e if k < 2 else L) if y1 is None else y1
    P, apex = link_grid(fi, k, y0, y1)
    P = offset_grid(P, off, keep_last=(k < 2))
    if k == 2:
        oL = off(L) if callable(off) else off
        if oL > 0:                                         # (inside, the rounded tip's last rings would fold over: stop short)
            ys = P[:, 0, 1]; keep = np.array([min(outer_sec(fi, 2, y)[:3]) - oL > 0.7 for y in ys])
            m_ = len(keep) if keep.all() else max(3, int(np.argmin(keep)))
            P = P[:m_]; apex = np.array([0.0, P[-1, 0, 1] + 0.6 * oL, float(P[-1, :, 2].mean())])
        else: apex = apex - np.array([0.0, oL, 0.0])
    return grid_solid(name, P, mats or [MAT['void']], world, apex=apex, group=group, clash=clash)


def frame_off(y_a=1.0, y_b=2.0, out=-0.3):
    """the offset a frame is trimmed to: T_SH + G_SH inside the outside, except over its boss at the near end, where the
    trim stands clear outside (the boss is round, and a trim grazing it leaves slivers)"""
    off = T_SH + G_SH
    return lambda y: off if y >= y_b else out + (off - out) * min(max((y - y_a) / (y_b - y_a), 0.0), 1.0)


def wedge(world, yp, delta, psim, back=False, r=40.0, x=30.0):
    """a cutter round a joint's pin at yp (a link's frame): everything outside the sector a link keeps there. Angles from
    upright, towards the link (forwards for its near joint, backwards for its far one): kept from delta to psim"""
    a = np.linspace(delta, psim - 2 * math.pi, 64)
    sg = -1.0 if back else 1.0
    pts = [(yp, 0.0)] + [(yp + sg * r * math.sin(t), r * math.cos(t)) for t in a]
    return side('wedge', pts, -x, x, MAT['void'], world, clash=False)


def windows(world, yp, rw, xw, xo=30.0):
    """two round cutters about a pin, from xw outwards either side: the shells' windows on the joint"""
    return [xcyl(yp, 0.0, rw, s_ * xw, s_ * xo, world, 48) for s_ in (-1, 1)]


def halfspace(world, pts_yz, up, x=30.0, far=40.0):
    """a cutter: everything above (up) or below a line drawn in a link's (y, z)"""
    pts = [tuple(p) for p in pts_yz]
    zz = far if up else -far
    return side('half', pts + [(pts[-1][0], zz), (pts[0][0], zz)], -x, x, MAT['void'], world, clash=False)


def stadium(y0, y1, hw, n=10):
    """a slot's outline seen from above (counter-clockwise), from y0 to y1 overall, hw wide either side; and its normals"""
    pts, nrm = [], []
    for t in np.linspace(0.0, math.pi, n):                 # (the far end's half round, then the near end's)
        pts.append((hw * math.cos(t), y1 - hw + hw * math.sin(t))); nrm.append((math.cos(t), math.sin(t)))
    for t in np.linspace(math.pi, 2 * math.pi, n):
        pts.append((hw * math.cos(t), y0 + hw + hw * math.sin(t))); nrm.append((math.cos(t), math.sin(t)))
    return np.array(pts), np.array(nrm)


CHAM = 0.4                                                 # a slot's chamfer, and every seam's edge


def chamfer_slot(world, outline, normals, ztop, cham=CHAM, bot=-8.0):
    """a cutter for a slot through a shell, its mouth chamfered: outline seen from above, ztop(x, y) the shell's outside"""
    o = np.asarray(outline, float); nn = np.asarray(normals, float)
    zt = np.array([ztop(p[0], p[1]) for p in o])
    r0 = np.c_[o, np.full(len(o), bot)]
    r1 = np.c_[o, zt - cham]
    r2 = np.c_[o + nn * (cham + 2.0), zt + 2.0]
    return loft('slot', [r0, r1, r2], MAT['void'], world, clash=False)


def surf_screw(name, T, p, n, hr, spin, cbs, group='screws'):
    """a screw on a shell: a counterbore a hair wider than its head, as deep as the head's foot, the head on its floor"""
    n = unit(n); depth = 0.10 * hr + 0.03
    ex, ey, ez = frame_of(n)
    o = np.asarray(p, float) - ez * depth
    cbs.append(prism('cb', circle((0, 0), hr + 0.06, 32), 0.0, 6.0, MAT['void'], CUR[0], clash=False, frame=(o, ex, ey, ez)))
    screw_at(name, T, o + n * HAIR, n, hr, spin=spin, group=group)


def flank_point(fi, k, y, z, side_):
    """the point of a link's outside on its flank at height z (its own frame), and the outside's normal there"""
    a, ht, hb, z0 = outer_sec(fi, k, y); zz = z - z0
    if zz >= 0: p, h = PT, ht
    else: p, h = PB, hb
    x = a * max(1 - abs(zz / h) ** p, 1e-6) ** (1 / p)
    n = np.array([side_ * abs(x) ** (p - 1) / a ** p, 0.0, math.copysign(abs(zz) ** (p - 1) / h ** p, zz)])
    return np.array([side_ * x, y, z]), unit(n)
# ───────────────────────────── a finger ─────────────────────────────
RC = 0.5                                                   # a tendon's radius: braided cable, 1 mm across
SLOT = 1.5                                                 # the width of a groove or slot a tendon runs in


def FERR(fi): return max(0.068 * WID[fi][2], RC + 0.32), 0.16 * WID[fi][2]   # the crimped ferrule on a tendon's end: its radius, its length
def tray_z(fi, k): return lerp(ZB(WID[fi][k]), ZB(WID[fi][k + 1]), 0.5) + 1.6      # the floor of a link's pad tray
def chan_z(fi, k): return tray_z(fi, k) + 1.15             # the middle of the channel above it (a floor lies between)
def tip_zc(fi): return -0.24 * WID[fi][2]                  # the underside of a last link's core


def PINR(w): return max(1.0, 0.085 * w)
def GX(fi): return 0.13 * WID[fi][2]                       # a finger's two tendons run this far either side of its middle


def joint(w):
    """a joint's measures from the finger's width there: the fork's ears, the gap between them, the boss that turns in
    it (a drum: its flanges' radius and its grooves' floor), the pin and its head, and the height a tendon rides at"""
    re = EAR(w); c = CHEEK(w); g = w - 2 * c; rb = re - 0.35; rp = PINR(w); rf = max(rb - 1.5, rp + 0.5)     # (the grooves' floor 0.4 clear of the pin's bore)
    return dict(re=re, c=c, g=g, b=g - 0.5, rb=rb, rf=rf, rp=rp, hr=rp * 1.5, h=rf + RC + 0.05, R1=re + 0.4, R2=rb + 0.6,
                cb=0.4 * rp * 1.5 + 0.1)


def JWID(fi, k):
    """the width a link's near joint is made to: the frame's own, but the thumb's first hinge is small"""
    return TH_JW if (fi, k) == ('thumb', 0) else WID[fi][k]


def arc_pts(c, r, a0, a1, step=7.5):
    n = max(2, int(abs(a1 - a0) / rad(step)) + 1)
    return [(c[0] + r * math.cos(a), c[1] + r * math.sin(a)) for a in np.linspace(a0, a1, n)]


def pin_parts(name, T, w, j, side_=1):
    """a joint's pin: a shaft through the fork's ears and the boss, a hex-socket dome head let into one ear, and on the
    other end a spring clip in a groove, let into the other ear. side_: which ear (+x or -x) the head is in"""
    Wd = W(T) @ AXM if side_ > 0 else W(T) @ Matrix.Rotation(math.pi, 4, 'Y') @ AXM      # z of the lathe: towards the head
    rp, hr, cb = j['rp'], j['hr'], j['cb']
    xh = w / 2 - cb                                          # the head's seat (a counterbore's floor), and the clip's
    prof = [(0.0, -xh - 0.62), (rp - 0.15, -xh - 0.62), (rp, -xh - 0.47), (rp, -xh - 0.40), (rp - 0.36, -xh - 0.40), (rp - 0.36, -xh - 0.04),
            (rp, -xh - 0.04), (rp, xh + HAIR), (0.0, xh + HAIR)]
    lathe(name + '-pin', prof, MAT['steel'], n=24, world=Wd, r=0.0, group=name + '-pin')
    n_ = np.array([side_, 0.0, 0.0])
    screw_at(name + '-pin-head', T, n_ * (xh + HAIR), n_, hr, spin=0.4, group=name + '-pin')
    # the clip: a C of spring steel in the shaft's groove, on the counterbore's floor
    a = np.linspace(rad(38), rad(322), 30)
    ri, ro = rp - 0.30, hr * 0.96
    cpts = [(ro * math.cos(t), ro * math.sin(t)) for t in a] + [(ri * math.cos(t), ri * math.sin(t)) for t in a[::-1]]
    prism(name + '-clip', cpts, -xh - 0.36, -xh - 0.08, MAT['clip'], Wd, group=name + '-clip')


def pin_cuts(w, j, y, world, both=True):
    """the cutters for a pin through a fork at y along the frame: the bore, and a counterbore in each ear's outer face"""
    cs = [xcyl(y, 0.0, j['rp'] + 0.1, -w, w, world, 24)]
    for s_ in (-1, 1):
        cs.append(xcyl(y, 0.0, j['hr'] + 0.07, s_ * (w / 2 - j['cb']), s_ * (w / 2 + 3.0), world, 32))
    return cs


def groove_cuts(j, gx, world, y=0.0, out=2.0):
    """the cutters for a drum's two grooves (rings round the pin; a hair wider than the slots that lead to them)"""
    cs = []
    for s_ in (-1, 1):
        x1, x2 = s_ * gx - SLOT / 2 - 0.04, s_ * gx + SLOT / 2 + 0.04
        c_ = lathe('gr', [(j['rf'], x1), (j['rb'] + out, x1), (j['rb'] + out, x2), (j['rf'], x2)], MAT['void'], n=48,
                   world=world @ Matrix.Translation((0, y, 0)) @ AXM, r=0.2, clash=False, a0=TURN)
        cs.append(c_)
    return cs


FERR_AT = 0.45                                             # a last link's tendons end this far along it (the nail beyond)


def ferrule_seat(fi, up):
    """where a tendon ends in the last link, in the link's own (y, z): the mouth of its ferrule's pocket (the ferrule bears
    on the pocket's wall there), and the way the tendon comes to it: straight from where it leaves the drum, so that the
    ferrule lies in line with the pull. up: 1 for the tendon along the back, -1 for the one underneath"""
    w0 = WID[fi][2]; j = joint(w0); h = j['h']; fr_, fl_ = FERR(fi)
    zf = min(h - 0.7, ZT(w0) - fr_ - 0.25) if up > 0 else min(h - 0.7, -tip_zc(fi) - fr_ - 0.15)
    yf = max(math.sqrt((j['rb'] + 1.2) ** 2 - zf ** 2), FERR_AT * LEN[fi][2])
    if up < 0 and 2 * zf < 2 * fr_ + 0.6: yf += fl_ + 0.7          # (in a thin finger the two would meet: the one underneath ends further on)
    a = math.atan2(zf, yf) + math.acos(h / math.hypot(yf, zf))
    M = np.array([yf, zf]); u = unit(M - np.array([h * math.cos(a), h * math.sin(a)]))
    if up < 0: M = M * (1, -1); u = u * (1, -1)
    return M, u


def frame_side(L, r0, r1, zb0, zb1, th0, th1, ztop=12.0):
    """a link's frame seen from its side, counter-clockwise in (y, z): the boss round its near pin (the drum), the ears
    round its far one, the body between them up to its shell (cut to it after). The body's top stands back from both
    drums so that each shows in its joint's gap; underneath it is cut back at each end to the plane that halves the
    closed joint's angle"""
    zb = lambda y: lerp(zb0, zb1, y / L)
    pts = []
    yb = -zb0 * math.tan(th0 / 2); yb = -zb(yb) * math.tan(th0 / 2)
    yc = math.sqrt(max(r0 * r0 - zb0 * zb0, 0.0))
    if yb > yc + 0.05:
        pts += arc_pts((0, 0), r0, rad(60), 2 * math.pi - math.pi / 2 + th0 / 2); pts.append((yb, zb(yb)))
    else:
        pts += arc_pts((0, 0), r0, rad(60), 2 * math.pi + math.atan2(zb0, yc))
    ye = -zb1 * math.tan(th1 / 2); ye = -zb(L - ye) * math.tan(th1 / 2)
    yf = math.sqrt(max(r1 * r1 - zb1 * zb1, 0.0))
    if ye > yf + 0.05:
        pts.append((L - ye, zb(L - ye))); pts += arc_pts((L, 0), r1, -math.pi / 2 - th1 / 2, rad(120))
    else:
        pts += arc_pts((L, 0), r1, math.atan2(zb1, -yf), rad(120))
    pts += [(L - r1 - 0.3, ztop), (r0 + 0.3, ztop)]
    return np.array(pts)


def taper_plan(L, w0, w1, y0, y1, inset=0.0):
    """a link's outline from above between y0 and y1: its width runs from w0 at one pin to w1 at the next"""
    h = lambda y: lerp(w0, w1, y / L) / 2 - inset
    return np.array([(-h(y0), y0), (h(y0), y0), (h(y1), y1), (-h(y1), y1)])


STRAP = 2.4                                               # a strap of the shell across its slot, at each end
def chan_w(fi): return 2 * GX(fi) + SLOT + 0.9             # the slot down a finger's back (the tendons' channel), across
def seam_line(fi, k, y): return -SEAM_K * ow(fi, k, y)     # the seam along a link's flank (its own z)
def win_r(w): return EAR(w) + 0.5                          # a joint's window in the shells: its radius round the pin


def joint_clear(Wd, y, j, near):
    """cutters that keep a shell or a pad clear of a joint's round parts as it turns: the boss (the next link's, or this
    link's own) and, at a link's near end, the ears of the fork it turns in"""
    cs = [xcyl(y, 0.0, j['rb'] + G_SH, -(j['b'] / 2 + G_SH), j['b'] / 2 + G_SH, Wd, 48)]
    if near: cs += [xcyl(y, 0.0, j['re'] + G_SH, s_ * (j['g'] / 2 - G_SH), s_ * 30.0, Wd, 48) for s_ in (-1, 1)]
    return cs


def trough_cut(fi, k, y0, y1, Wd):
    """the tendons' channel in a frame's back, its floor at the tendons' own height (they lie half sunk in its slots)"""
    L = LEN[fi][k]; h0, h1 = joint(JWID(fi, k))['h'], joint(WID[fi][min(k + 1, 3)])['h'] if k < 2 else joint(WID[fi][2])['h']
    fl = lambda y: lerp(h0, h1, y / L) - 0.12
    cw = chan_w(fi) / 2
    return side('trough', [(y0, fl(y0)), (y1, fl(y1)), (y1, 30.0), (y0, 30.0)], -cw, cw, MAT['void'], Wd, clash=False)


def shell_slot(fi, k, ys0, ys1, Wd):
    hw = chan_w(fi) / 2
    o, nn = stadium(ys0, ys1, hw)
    def zt(x, y):
        a, ht, hb, z0 = outer_sec(fi, k, y); return z0 + float(sec_top(a, ht, x))
    return chamfer_slot(Wd, o, nn, zt)


def shell_screws(fi, k, name, T, ys, cbs, sp=0.0):
    """the shell's screws: one low on each flank near each end, into the frame's cheek"""
    hr = SCREW_HR
    for q, y in enumerate(ys):
        z = seam_line(fi, k, y) + SEAM / 2 + CHAM + hr + 0.45
        for s_ in (-1, 1):
            p, n = flank_point(fi, k, y, z, s_)
            surf_screw('%s-screw-%d%s' % (name, q, 'ab'[s_ > 0]), T, p, n, hr, sp + q * 1.9 + s_, cbs)


SCREW_HR = 0.72


def build_link(fi, k, T):
    """a first or second link: frame, shell and its screws, pad, and the pin of the joint at its far end"""
    Wd = W(T); CUR[0] = Wd
    L = LEN[fi][k]; w0, w1 = WID[fi][k], WID[fi][k + 1]; wm = max(w0, w1)
    j0, j1 = joint(JWID(fi, k)), joint(w1); gx = GX(fi)
    th0, th1 = rad(LIMIT[fi][k]), rad(LIMIT[fi][k + 1])
    name = '%s-%d' % (fi, k)
    zb0, zb1 = ZB(w0), ZB(w1)
    mound = (fi, k) == ('thumb', 0)
    out = frame_side(L, j0['rb'], j1['re'], zb0, zb1, th0, th1)
    fr = side(name + '-frame', out, -wm / 2 - 1, wm / 2 + 1, MAT['frame'], Wd, group=name + '-frame')
    trim = [skin_solid(fi, k, frame_off(0.25 * j0['rb'], 0.48 * j0['rb']), Wd)]
    if mound: trim.append(prism('plan', taper_plan(L, w0, w1, -j0['rb'] - 2, L + j1['re'] + 2), -30, 30, MAT['void'], Wd, clash=False))
    boolean(fr, trim, 'INTERSECT')
    cs = []
    for s_ in (-1, 1):                                       # the shoulders: the boss is narrower than the link
        cs.append(xcyl(0, 0, j0['R1'], s_ * j0['b'] / 2, s_ * (wm / 2 + 3), Wd, 48))
    cs.append(xcyl(L, 0, j1['R2'], -j1['g'] / 2, j1['g'] / 2, Wd, 48))                 # the fork's gap
    cs.append(xcyl(0, 0, j0['rp'] + 0.1, -wm, wm, Wd, 24))                              # the boss's bore
    cs += pin_cuts(w1, j1, L, Wd)
    cs += groove_cuts(j0, gx, Wd)
    # the tendons' slots: along the back; and underneath a channel with a floor of its own, open below only at each
    # end, where the tendon drops to the drum (it turns over the floor's edge there)
    ym0 = j0['R1'] + 1.2; ym1 = L - j1['R2'] - 1.2
    zfl = chan_z(fi, k) - RC - 0.05; zce = chan_z(fi, k) + RC + 0.1
    yb = out[np.argmin(out[:, 1] + 0.01 * out[:, 0])][0]
    ys = max(math.sqrt(max((j0['rf'] + 0.3) ** 2 - zce ** 2, 0.0)), min(ym0 - 2.6, yb - 0.8))
    if abs(ys - yb) < 0.5: ys = yb + 0.6
    zf = lambda y: lerp(j0['rf'], j1['rf'], y / L)
    for s_ in (-1, 1):
        x1, x2 = s_ * gx - SLOT / 2, s_ * gx + SLOT / 2
        cs.append(side('slot', [(1.5, zf(1.5)), (L, j1['rf']), (L, 20.0), (1.5, 20.0)], x1, x2, MAT['void'], Wd, clash=False))
        cs.append(side('slot', [(ys, zce), (ys, -20.0), (ym0, -20.0), (ym0, zfl - 0.7), (ym0 + 0.7, zfl), (ym1 - 0.7, zfl), (ym1, zfl - 0.7),
                                (ym1, -20.0), (L, -20.0), (L, zce)], x1, x2, MAT['void'], Wd, clash=False))
    cs.append(trough_cut(fi, k, j0['rb'] + 0.25, L + 5.0, Wd))
    cut(fr, cs)
    bevel(fr, 0.2)
    pin_parts('%s-%d' % (fi, k + 1), T @ Tr((0, L, 0)), w1, j1, side_=-1 if fi != 'thumb' else 1)
    if mound: return

    # the shell: the back and the flanks, down to the seam; a slot down its back, a strap across it at each end; a
    # window round each pin, where the joint's ears and the pin's head show; open on the back at each joint
    psi0, psi1 = math.pi - th0 / 2 - DPAD, math.pi - th1 / 2 - DPAD
    sz = lambda y: seam_line(fi, k, y)
    ys0 = max(HT_K * OUTW[fi][k] * math.tan(DELTA) + STRAP, j0['rb'] + 0.8)
    ys1 = L - (HT_K * OUTW[fi][k + 1] * math.tan(DELTA) + STRAP)
    sh = skin_solid(fi, k, 0.0, Wd, name=name + '-shell', mats=[MAT['cover']], group=name + '-shell', clash=True)
    cbs = []
    shell_screws(fi, k, name, T, (win_r(w0) + SCREW_HR + 1.3, L - win_r(w1) - SCREW_HR - 1.3), cbs, sp=k)
    cut(sh, [skin_solid(fi, k, T_SH, Wd), halfspace(Wd, [(-10, sz(-10) + SEAM / 2), (L + 10, sz(L + 10) + SEAM / 2)], False),
             wedge(Wd, 0.0, DELTA, psi0), wedge(Wd, L, DELTA, psi1, back=True)] + windows(Wd, 0.0, win_r(w0), w0 / 2 - 0.3) +
        windows(Wd, L, win_r(w1), w1 / 2 - 0.3) + [shell_slot(fi, k, ys0, ys1, Wd)] + cbs +
        joint_clear(Wd, 0.0, j0, True) + joint_clear(Wd, L, j1, False), 50)
    bevel(sh, 0.22, seg=2, sharp=50, angle=35.0)
    # the pad: rubber, round the underside and up the flanks to the seam, on the frame's underside
    pd = skin_solid(fi, k, 0.0, Wd, name=name + '-pad', mats=[MAT['rubber-rib' if PADRIB else 'rubber']], group=name + '-pad', clash=True)
    cav = skin_solid(fi, k, T_SH, Wd)
    boolean(cav, [halfspace(Wd, [(-10, lerp(zb0, zb1, -10 / L) - G_SH), (L + 10, lerp(zb0, zb1, (L + 10) / L) - G_SH)], True)], 'INTERSECT')
    cut(pd, [cav, halfspace(Wd, [(-10, sz(-10) - SEAM / 2), (L + 10, sz(L + 10) - SEAM / 2)], True),
             wedge(Wd, 0.0, DELTA, psi0), wedge(Wd, L, DELTA, psi1, back=True)] + windows(Wd, 0.0, win_r(w0), w0 / 2 - 0.3) +
        windows(Wd, L, win_r(w1), w1 / 2 - 0.3) + joint_clear(Wd, 0.0, j0, True) + joint_clear(Wd, L, j1, False), 50)
    bevel(pd, 0.3, seg=2, sharp=50, angle=35.0)


TIP_BETA = rad(55.0)                                       # the last link's seam rises over its tip at this angle
NAIL_BAND = 1.3                                            # the shell left round the nail's free edge


def tip_seam(fi):
    """the last link's seam: along each flank, then up over the tip on a plane rising forwards (its trace on the rounded
    tip is a curve like a nail's free edge). Returns the corner, the plane's way up and its normal (forwards, down)"""
    L = LEN[fi][2]; yr = L - TIP_R * OUTW[fi][3]
    c = np.array([yr + 0.6, seam_line(fi, 2, yr + 0.6)])
    d = np.array([math.cos(TIP_BETA), math.sin(TIP_BETA)]); n = np.array([d[1], -d[0]])
    return c, d, n


def tip_region(fi, Wd, off, keep):
    """a cutter for the last link: keep=True gives what lies above the flank's seam and behind the tip's plane (the
    shell's side of the seam, grown by off); keep=False gives the rest (the pad's side, grown by off)"""
    c, d, n = tip_seam(fi); zs = c[1]
    if keep:                                               # above z = zs - off, behind the plane moved forwards by off
        # the corner: z = zs - off on the plane n.(p - c) = off
        y = c[0] + (off - n[1] * (-off)) / n[0]
        k_ = np.array([y, zs - off])
        return side('reg', [(-12.0, zs - off), tuple(k_), tuple(k_ + d * 40), (-12.0, (k_ + d * 40)[1])], -30, 30, MAT['void'], Wd, clash=False)
    y = c[0] + (-off - n[1] * off) / n[0]                 # the corner: z = zs + off on the plane n.(p - c) = -off
    k_ = np.array([y, zs + off])
    far = k_ + d * 40
    return side('reg', [(-12.0, -40.0), (-12.0, zs + off), tuple(k_), tuple(far), (far[0] + 40, far[1]), (far[0] + 40, -40.0)],
                -30, 30, MAT['void'], Wd, clash=False)


def nail_cut(fi, Wd, grow):
    """the nail's outline: a plan (straight sides, a rounded back by the slot's end) and, at its free edge, the tip's
    seam plane moved back by NAIL_BAND; grown by grow"""
    L = LEN[fi][2]; w0 = WID[fi][2]
    c, d, n = tip_seam(fi)
    xn = 0.29 * OUTW[fi][2] + grow
    yb = nail_back(fi) - grow
    plan = round_poly([(-xn, yb), (xn, yb), (xn, L + 8.0), (-xn, L + 8.0)], 2.4 + grow, 8)
    pr = prism('nail-plan', plan, -20, 30, MAT['void'], Wd, clash=False)
    off = -(SEAM / 2 + NAIL_BAND) + grow                     # the plane n.(p - c) = off
    y = c[0] + (off - n[1] * (-20 - c[1])) / n[0]
    k_ = np.array([y, -20.0])
    pl = side('nail-front', [(-12.0, -20.0), tuple(k_), tuple(k_ + d * 60), (-12.0, (k_ + d * 60)[1])], -30, 30, MAT['void'], Wd, clash=False)
    boolean(pr, [pl], 'INTERSECT')
    return pr


def tip_slot_end(fi):
    fr_, fl_ = FERR(fi); M, u = ferrule_seat(fi, 1)
    return M[0] + u[0] * fl_ + 1.0


def nail_back(fi): return tip_slot_end(fi) + 1.4


def build_tip(fi, T):
    """a last link: frame (the boss, and a core the pad wraps), its shell (round the nail) and the nail, the fingertip
    pad, and the tendons' ferrules in their pockets"""
    k = 2; Wd = W(T); CUR[0] = Wd
    L = LEN[fi][2]; w0 = WID[fi][2]
    j0 = joint(w0); gx = GX(fi); th0 = rad(LIMIT[fi][2])
    name = '%s-2' % fi
    zc = tip_zc(fi)                                          # the core's underside
    rb = j0['rb']; yv = -zc * math.tan(th0 / 2)
    out = arc_pts((0, 0), rb, rad(60), 2 * math.pi - math.pi / 2 + th0 / 2) + [(yv, zc + 0.06), (L + 5, zc + 0.06), (L + 5, 12.0), (rb + 0.3, 12.0)]
    fr = side(name + '-frame', out, -j0['b'] / 2, j0['b'] / 2, MAT['frame'], Wd, group=name + '-frame')
    core = side('core', [(rb * 0.8, zc), (L + 5, zc), (L + 5, 12.0), (rb * 0.8, 12.0)], -20, 20, MAT['frame'], Wd, clash=False)
    cut(core, [xcyl(0, 0, j0['R1'], s_ * (j0['b'] / 2 - 0.06), s_ * 30, Wd, 48) for s_ in (-1, 1)])
    fo = frame_off(0.25 * rb, 0.48 * rb)                     # (the fork's part a hair inside the core's: no two faces of the union coincide)
    boolean(core, [skin_solid(fi, 2, fo, Wd)], 'INTERSECT')
    boolean(fr, [skin_solid(fi, 2, lambda y: fo(y) + 0.06 * (y >= 0.48 * rb), Wd)], 'INTERSECT')
    boolean(fr, [core], 'UNION')
    ye = tip_slot_end(fi)
    cs = [xcyl(0, 0, j0['rp'] + 0.1, -30, 30, Wd, 24)] + groove_cuts(j0, gx, Wd, out=2.0)
    cs.append(trough_cut(fi, 2, rb + 0.25, ye + 0.3, Wd))
    # each tendon's end: a slot from its groove, straight as the tendon leaves the drum, to a pocket its ferrule lies in
    fr_, fl_ = FERR(fi); seats = []
    for s_ in (-1, 1):
        for up in (1, -1):
            M, u = ferrule_seat(fi, up); n_ = np.array([-u[1], u[0]]) * up      # (square to the tendon, outwards)
            run = math.sqrt(float(M @ M) - j0['h'] ** 2)                         # from where it leaves the drum to the mouth
            fm = ((s_ * gx, M[0], M[1]), (0.0, u[0], u[1]), (0.0, n_[0], n_[1]), (1.0, 0.0, 0.0))
            cs.append(prism('slot', [(-(run - 0.6), -(RC + 0.15)), (0.3, -(RC + 0.15)), (0.3, 20.0), (-(run - 0.6), 20.0)], -(RC + 0.08), RC + 0.08,
                            MAT['void'], Wd, clash=False, frame=fm))
            cs.append(prism('pocket', [(0.0, -(fr_ + 0.08)), (fl_ + 0.45, -(fr_ + 0.08)), (fl_ + 0.45, 20.0), (0.0, 20.0)], -(fr_ + 0.12), fr_ + 0.12,
                            MAT['void'], Wd, clash=False, frame=fm))
            seats.append((s_, up, M, u))
    cut(fr, cs)
    bevel(fr, 0.2)
    for s_, up, M, u in seats:
        o = T @ Tr((s_ * gx, M[0] + u[0] * HAIR, M[1] + u[1] * HAIR)) @ Rx(-math.atan2(u[0], u[1]))      # the ferrule's axis: the tendon's
        prof = [(RC + 0.05, 0.0), (fr_ - 0.15, 0.0), (fr_, 0.15), (fr_, 0.36 * fl_), (fr_ - 0.14, 0.36 * fl_ + 0.1), (fr_ - 0.14, 0.62 * fl_),
                (fr_, 0.62 * fl_ + 0.1), (fr_, fl_ - 0.15), (fr_ - 0.15, fl_), (0.0, fl_), (0.0, fl_ - 0.5), (RC + 0.05, fl_ - 0.5)]
        lathe('%s-ferrule-%d%d' % (name, s_ > 0, up > 0), prof, MAT['steel'], n=20, world=W(o), r=0.0,
              group='%s-ferrule-%d%d' % (name, s_ > 0, up > 0))

    # the shell: back and flanks, open over the drum and down a short slot where the tendons end; the nail let into it
    psi0 = math.pi - th0 / 2 - DPAD
    ys0 = max(HT_K * OUTW[fi][2] * math.tan(DELTA) + STRAP, rb + 0.8)
    sh = skin_solid(fi, 2, 0.0, Wd, name=name + '-shell', mats=[MAT['cover']], group=name + '-shell', clash=True)
    cbs = []
    shell_screws(fi, 2, name, T, (win_r(w0) + SCREW_HR + 1.3,), cbs, sp=2.0)
    cut(sh, [skin_solid(fi, 2, T_SH, Wd), tip_region(fi, Wd, SEAM / 2, False), wedge(Wd, 0.0, DELTA, psi0)] +
        windows(Wd, 0.0, win_r(w0), w0 / 2 - 0.3) + [shell_slot(fi, 2, ys0, ye, Wd)] + cbs + joint_clear(Wd, 0.0, j0, True), 50)
    nl = sh.copy(); nl.data = sh.data.copy(); sc.collection.objects.link(nl); nl.name = name + '-nail'
    PARTS.append((nl, name + '-nail'))
    boolean(nl, [nail_cut(fi, Wd, -SEAM / 2)], 'INTERSECT', 50)
    nl.data.materials.clear(); nl.data.materials.append(MAT['nail'])
    cut(sh, [nail_cut(fi, Wd, SEAM / 2)], 50)
    bevel(sh, 0.22, seg=2, sharp=50, angle=35.0)
    bevel(nl, 0.22, seg=2, sharp=50, angle=35.0)
    # the fingertip's pad: wraps the tip and the core's underside, up to the seam; finely ribbed
    pd = skin_solid(fi, 2, 0.0, Wd, name=name + '-pad', mats=[MAT['rubber-rib']], group=name + '-pad', clash=True)
    cav = skin_solid(fi, 2, T_SH, Wd)
    boolean(cav, [halfspace(Wd, [(-12, zc - G_SH), (L + 12, zc - G_SH)], True)], 'INTERSECT')
    fg = []                                                  # (the tendons underneath dip below the core near the drum: a groove in the pad's top for each)
    for s_, up, M, u in seats:
        if up > 0: continue
        n_ = -np.array([-u[1], u[0]]); run = math.sqrt(float(M @ M) - j0['h'] ** 2); r_ = RC + 0.15
        fm = ((s_ * gx, M[0], M[1]), (0.0, u[0], u[1]), (0.0, n_[0], n_[1]), (1.0, 0.0, 0.0))
        fg.append(prism('fgroove', [(-run - 1.0, -20.0), (0.3, -20.0), (0.3, r_), (-run - 1.0, r_)], -r_, r_, MAT['void'], Wd, clash=False, frame=fm))
        fg.append(xcyl(0.0, 0.0, j0['h'] + r_, s_ * gx - r_, s_ * gx + r_, Wd, 48))
        a2 = rad((POSE[fi] if fi != 'thumb' else POSE[fi][1:])[2]); c2, s2 = math.cos(a2), math.sin(a2)
        q = (-(j0['R2'] + 1.2), chan_z(fi, 1)); pa = np.array([c2 * q[0] - s2 * q[1], s2 * q[0] + c2 * q[1]])     # (where it comes from, when it runs clear of the drum)
        dd = unit(M - pa); nz = np.array([dd[1], -dd[0]]) * (1 if dd[0] > 0 else -1); pa = pa - dd; pb = M + dd * 0.3
        fg.append(side('fgroove', [tuple(pa + nz * r_), tuple(pb + nz * r_), (pb[0], 20.0), (pa[0], 20.0)], s_ * gx - r_, s_ * gx + r_, MAT['void'], Wd,
                       clash=False))
    cut(pd, [cav, tip_region(fi, Wd, SEAM / 2, True), wedge(Wd, 0.0, DELTA, psi0)] + windows(Wd, 0.0, win_r(w0), w0 / 2 - 0.3) +
        joint_clear(Wd, 0.0, j0, True) + fg, 50)
    bevel(pd, 0.3, seg=2, sharp=50, angle=35.0)
def wrap(P1, P2, h, top):
    """a taut line from P1 to P2 in a joint's (y, z) plane, the pin at the origin, P1 on the fork's side: the points where
    it lies on the drum (radius h, to the tendon's middle), over the top of it or underneath; none if it runs clear"""
    a1 = math.atan2(P1[1], P1[0]) % (2 * math.pi); a2 = math.atan2(P2[1], P2[0])
    b1 = math.acos(min(1.0, h / math.hypot(*P1))); b2 = math.acos(min(1.0, h / math.hypot(*P2)))
    if top:
        t1, t2 = a1 - b1, a2 + b2
        if t1 <= t2 + rad(0.5): return []
    else:
        a2 = a2 % (2 * math.pi)
        if a2 < math.pi / 2: a2 += 2 * math.pi
        t1, t2 = a1 + b1, a2 - b2
        if t2 <= t1 + rad(0.5): return []
    return [(h * math.cos(t), h * math.sin(t)) for t in np.linspace(t1, t2, max(2, int(abs(t1 - t2) / rad(4)) + 1))]


def tendon_lines(fi, F, A0, starts):
    """the lines a finger's four tendons take (millimetres, world): a pair along its back, a pair underneath.
    A0: the frame of the fork its first link turns in. starts[(side, up)]: the world points a tendon comes by before that
    fork, and the last of them again in the fork's own (y, z).
    Along the back a tendon runs straight from drum to drum and lies on each, in its groove, round as much of it as the
    joint is closed. Underneath it runs in a channel above each pad's tray, and from one channel's mouth round under the
    drum to the next: straight across once the joint has closed far enough to clear the drum. Both end in a ferrule in
    the last link, which lies in line with them"""
    ang = [rad(a) for a in (POSE[fi] if fi != 'thumb' else POSE[fi][1:])]
    gx = GX(fi); js = [joint(JWID(fi, k)) for k in range(3)]; lines = {}
    for s_ in (-1, 1):
        for up in (1, -1):
            x = s_ * gx
            pre, P1 = starts[(s_, up)]
            pts = [np.asarray(p, float) for p in pre]
            for k in range(3):
                j = js[k]; h = j['h']; c_, s2 = math.cos(ang[k]), math.sin(ang[k])
                A = A0 if k == 0 else F[(fi, k - 1)] @ Tr((0, LEN[fi][k - 1], 0))        # the fork's frame at this joint
                put = lambda q: to_world(A, np.array([[x, q[0], q[1]]]))[0]
                if up > 0:
                    if k > 0: P1 = (-LEN[fi][k - 1], js[k - 1]['h'])
                    pb = (LEN[fi][k], js[k + 1]['h']) if k < 2 else tuple(ferrule_seat(fi, 1)[0])
                else:
                    if k > 0: P1 = (-(j['R2'] + 1.2), chan_z(fi, k - 1)); pts.append(put(P1))
                    pb = (j['R1'] + 1.2, chan_z(fi, k)) if k < 2 else tuple(ferrule_seat(fi, -1)[0])
                P2 = (c_ * pb[0] + s2 * pb[1], -s2 * pb[0] + c_ * pb[1])               # the link's point, in the fork's frame
                for q in wrap(P1, P2, h, up > 0): pts.append(put(q))
                if up < 0 or k == 2: pts.append(put(P2))
            M, u = ferrule_seat(fi, up); e = M + u * (HAIR + FERR(fi)[1] - 0.7)        # into the ferrule
            pts.append(to_world(F[(fi, 2)], np.array([[x, e[0], e[1]]]))[0])
            lines[(s_, up)] = dense(pts, 1.0)
    return lines


def build_tendons(fi, F, A0, starts):
    for (s_, up), ln in tendon_lines(fi, F, A0, starts).items():
        nm = 'tendon-%s-%s%s' % (fi, 'a' if s_ > 0 else 'b', 'x' if up > 0 else 'f')
        sweep(nm, ln, RC, MAT['cable'], group=nm)


def build_finger(fi, F):
    for k in (0, 1): build_link(fi, k, F[(fi, k)])
    build_tip(fi, F[(fi, 2)])


# ───────────────────────────── the palm ─────────────────────────────
XZY = ((0, 0, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0))            # an outline drawn in (x, z), pushed along y
AYM = Matrix.Rotation(-math.pi / 2, 4, 'X')                 # turns a lathe's axis (z) along a frame's y


def across(name, pts_xz, y0, y1, mats, world, **kw):
    return prism(name, pts_xz, y0, y1, mats, world, frame=XZY, **kw)


def superellipse(a, b, n=40, p=2.5, c=(0.0, 0.0)):
    t = np.arange(n) / n * 2 * np.pi
    return np.c_[c[0] + a * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** (2 / p), c[1] + b * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** (2 / p)]


NPAL = 160                                                 # points round the palm's section
PG = {}


def palm_solid(off, world, name='palm-hull', mats=None, group=None, clash=False):
    """the palm's outside (off 0), or the surface off inside it (negative: outside it), as a closed solid from the
    wrist's end to past the knuckles (any other surface runs on past both ends)"""
    return grid_solid(name, palm_grid(off), mats or [MAT['void']], world, group=group, clash=clash)


def palm_grid(d=0.0):
    """the palm's outside as rings (palm's frame), from the wrist's end to past the knuckles (the end is cut away); for
    a surface d inside it, from before the wrist's end to further past (no cap of one meets the other)"""
    d = float(d)
    if d not in PG:
        y0, y1 = (PALM_Y0 - 0.8, PALM_Y1 + 1.6) if d else (PALM_Y0, PALM_Y1 + 0.37)
        phi = np.linspace(-math.pi, math.pi, NPAL, endpoint=False) + math.pi / NPAL
        PG[d] = np.array([palm_ring(y, phi, d) for y in np.linspace(y0, y1, int(round(y1 - y0)) + 1)])
    return PG[d]


def palm_plan(world, grow=0.0):
    """a cutter to keep what lies behind the palm's end seen from above (round each knuckle it reaches past the pin)"""
    xs = np.linspace(60.0, -60.0, 241)
    return prism("plan", [(-60.0, -40.0), (60.0, -40.0)] + [(x, min(float(palm_front(x)), PALM_Y1 - 0.6) + grow) for x in xs], -60.0, 60.0,
                 MAT['void'], world, clash=False)


PSEAM = (-4.31, 0.0371, 0.0519)                             # the palm's side seam: the plane z = a + b x + c y (palm's frame)


def seam_cut(world, off, up):
    """a cutter: everything above (up) or below the seam's plane, moved up by off"""
    a, b, c = PSEAM; n = unit([-b, -c, 1.0])
    o = np.array([0.0, 0.0, a + off]); ex = unit(np.cross([0.0, 1.0, 0.0], n)); ey = np.cross(n, ex)
    sq = [(-200.0, -200.0), (200.0, -200.0), (200.0, 200.0), (-200.0, 200.0)]
    return prism('half', sq, 0.0 if up else -200.0, 200.0 if up else 0.0, MAT['void'], world, clash=False, frame=(o, ex, ey, n))


def knuckle_cuts(fi, P, chassis=False):
    """at a knuckle the palm is its finger's fork: open over the drum, cut back below to clear the finger closing, a
    window round the pin on each side; inside, the chassis keeps the fork's ears round the pin"""
    Wk = W(P @ knuckle(fi)); w = WID[fi][0]; j = joint(w); xo = OUTW[fi][0] / 2 + 1.5
    psi = math.pi - rad(LIMIT[fi][0]) / 2 - DPAD
    wd = wedge(Wk, 0.0, DELTA, psi, back=True, r=40.0, x=xo)
    if chassis:                                            # (one cutter: the gap round the drum joined to the wedge, then the ears kept out of both)
        boolean(wd, [xcyl(0.0, 0.0, j['R2'], -(j['g'] / 2 + 0.5), j['g'] / 2 + 0.5, Wk, 48)], 'UNION')
        cut(wd, [xcyl(0.0, 0.0, j['re'], s_ * j['g'] / 2, s_ * (xo + 1.0), Wk, 48) for s_ in (-1, 1)])
        return [wd] + pin_cuts(w, j, 0.0, Wk)
    return [wd] + windows(Wk, 0.0, win_r(w), w / 2 - 0.317, xo + 0.021) + joint_clear(Wk, 0.0, j, False)


def ball(name, r, world, mats=None, group=None, clash=False, n=NPHI, m=48):
    """a ball about a frame's origin, its poles on the frame's y (sections as a link's: phi 0 on the back)"""
    phi = np.linspace(-math.pi, math.pi, n, endpoint=False) + math.pi / n
    P = np.array([np.stack([r * math.sin(t) * np.sin(phi), np.full(n, -r * math.cos(t)), r * math.sin(t) * np.cos(phi)], -1)
                  for t in np.linspace(rad(4.0), math.pi - rad(4.0), m)])
    return grid_solid(name, P, mats or [MAT['void']], world, group=group, clash=clash)


def mound_solid(world, grow, name='mound', mats=None, group=None, clash=False):
    """the thumb's mound, in its first link's frame: the ball about the swivel's centre and the loft along the link,
    grown by grow (negative: the surface inside it)"""
    b = ball(name, MOUND_R + grow, world, mats=mats, group=group, clash=clash)
    boolean(b, [skin_solid('thumb', 0, -grow, world, y0=0.0)], 'UNION')
    return b


TAG = (5.5, 9.0, 23.5, 18.0)                                # the tag's marking (palm's x, y): in a shallow pocket on the dome near the wrist, on the thumb's side
REC_R, REC_Z = 16.8, 8.6                                    # the recess the wrist's cross turns in
LUG = (8.6, 11.2, 5.5)                                      # the palm's two lugs for the wrist's pins: from, to, radius
SLEEVE_Y, SLEEVE_Z = 18.3, 0.0                              # where the sleeve's mouth is, in the chassis
SLEEVE_A, SLEEVE_B = 6.9, 4.2                               # the sleeve's section: half its width, half its height
JOURNAL = 4.0                                               # the radius of the journal the thumb's yoke swivels on
JBORE = 2.8                                                 # and of the bore through it, which the thumb's tendons come up
YOKE_R = 6.5                                                # the yoke is turned round to this radius about the swivel


def yoke_clear(F, world_of=None):
    """a cutter round the yoke as it swivels: from the block's face to past the hinge"""
    Wy = W(F['yoke']); j = joint(TH_JW)
    return lathe('yclear', [(0.0, -0.3), (YOKE_R + G_SH, -0.3), (YOKE_R + G_SH, TH_D + j['re'] + 0.4), (0.0, TH_D + j['re'] + 0.4)],
                 MAT['void'], n=48, world=Wy @ AYM, r=0.0, clash=False, a0=TURN)


ORDER = ('little', 'ring', 'middle', 'index')
CH_Y0 = 30.0                                               # each channel's crest (palm's y): the extensors come up over it from the sleeve
CH_D = 3.0                                                 # how deep under the back of the hand a tendon lies there (to its middle)
CH_BR = 3.6                                                # the dome's bridge over the crest, along the channel
SADDLE = 4.0                                               # the radius a tendon is turned over the crest at
MOUTH_R = 3.0                                              # and the radius of the flare it turns round out of the sleeve's mouth


def kz_top(K, x, y):
    """the height of the back of the hand over a knuckle's frame's (x, y), in that frame"""
    z = 8.0
    for _ in range(6):
        p = to_world(K, np.array([[x, y, z]]))[0]
        z -= (p[2] - float(palm_top(np.array([p[0]]), p[1])[0])) / K[2, 2]
    return z


def fan():
    """the extensors' ways over the back of the hand. Each finger's pair lies in a channel down the back, along the
    finger's own line (its knuckle's y) back from the knuckle, as a metacarpal lies; straight from the crest at the
    channel's wrist end to the knuckle's drum. Before the crest each comes up inside the chassis from the sleeve's mouth
    and turns over the crest's round. For each (finger, side), in the palm's frame: where it enters the sleeve (W), the
    corner over the crest (A), the round it turns on there (over), and its start in the knuckle's own (y, z)"""
    out = {}
    for n, fi in enumerate(ORDER):
        K = knuckle(fi); Ki = np.linalg.inv(K); j = joint(WID[fi][0]); gx = GX(fi); h = j['h']
        yk, zk = -60.0, 6.0
        for _ in range(12):                                # (the crest: on the knuckle's middle plane, at CH_Y0, CH_D under the back)
            p = to_world(K, np.array([[0.0, yk, zk]]))[0]
            yk += (CH_Y0 - p[1]) / K[1, 1]
            zk = kz_top(K, 0.0, yk) - CH_D
        for m, s_ in enumerate((-1, 1)):
            Ap = to_world(K, np.array([[s_ * gx, yk, zk]]))[0]
            a1 = math.atan2(zk, yk) % (2 * math.pi) - math.acos(h / math.hypot(yk, zk))
            Tp = to_world(K, np.array([[s_ * gx, h * math.cos(a1), h * math.sin(a1)]]))[0]
            # out of the sleeve along its line, then round the flare of its mouth towards the crest
            x0 = (2 * n + m - 3.5) * 1.35; z0 = SLEEVE_Z - 0.3 + (0.5 - m) * 1.3 * np.sign(MCP[fi][0] + 1e-6); ey = np.array([0.0, 1.0, 0.0]); tw = 1.0      # (each pair one over the other)
            for _ in range(6):
                Wp = np.array([x0, SLEEVE_Y + 0.2 + tw, z0]); d1 = unit(Ap - Wp)
                pw = math.acos(min(1.0, float(d1 @ ey))); tw = MOUTH_R * math.tan(pw / 2)
            nw = unit(d1 - ey * float(d1 @ ey)); cw_ = Wp - ey * tw + nw * MOUTH_R
            route = [Wp - ey * (tw + 5.0)] + [cw_ - nw * MOUTH_R * math.cos(b) + ey * MOUTH_R * math.sin(b) for b in np.linspace(0, pw, 7)]
            d2 = unit(Tp - Ap)
            phi = math.acos(min(1.0, float(d1 @ d2))); tl = SADDLE * math.tan(phi / 2)
            n1 = unit((d2 - d1) - d1 * float((d2 - d1) @ d1)); cen = Ap - d1 * tl + n1 * SADDLE
            over = [cen - n1 * SADDLE * math.cos(b) + d1 * SADDLE * math.sin(b) for b in np.linspace(0, phi, 9)]
            e = to_world(Ki, over[-1][None])[0]
            out[(fi, s_)] = dict(W=Wp, route=route, A=Ap, over=over, start=(float(e[1]), float(e[2])), cen=cen)
        out[fi] = dict(yk=yk, zk=zk, T=(h * math.cos(a1), h * math.sin(a1)))
    return out


def tube_cut(line, r, world, nseg=12):
    """a round cutter along a line (palm's frame), its ends capped"""
    line = np.asarray(line, float); T = np.gradient(line, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    n0 = unit(np.cross(T[0], [0.0, 0.0, 1.0])); rings = []
    for i in range(len(line)):
        n0 = unit(n0 - T[i] * float(n0 @ T[i])); b = np.cross(T[i], n0)
        a = np.arange(nseg) / nseg * 2 * math.pi + math.pi / nseg
        rings.append(line[i][None] + r * (np.cos(a)[:, None] * n0[None] + np.sin(a)[:, None] * b[None]))
    return loft('tube', rings, MAT['void'], world, clash=False)


def channel_cuts(fi, P, FAN, chassis):
    """a finger's channel down the back of the hand: in the dome, a slot (its mouth chamfered) from the bridge over the
    crest to a strap behind the knuckle's opening; in the chassis, a trough under the tendons (its floor their own line)
    and, hidden, the ways up from the sleeve and those of the tendons underneath"""
    K = knuckle(fi); Wk = W(P @ K); Wd = W(P); f = FAN[fi]; j = joint(WID[fi][0]); h = j['h']; gx = GX(fi); cw = chan_w(fi) / 2
    if not chassis:
        ys0 = f['yk'] + CH_BR / K[1, 1]
        zo = kz_top(K, 0.0, 0.0); ys1 = -(zo * math.tan(DELTA) + STRAP)
        o, nn = stadium(ys0, ys1, cw)
        return [chamfer_slot(Wk, o, nn, lambda x, y: kz_top(K, x, y))]
    ln = np.array(FAN[(fi, 1)]['start']); T = np.array(f['T']); d = unit(T - ln); nd_ = np.array([d[1], -d[0]])     # (square to the line, down)
    fl = lambda p: p + nd_ * (RC + 0.12)
    y1 = 0.3; p1 = ln + d * ((y1 - ln[0]) / d[0])          # (on to the pin: the gap round the drum takes over there)
    cs = [side('trough', [tuple(fl(ln)), tuple(fl(p1)), (y1, 30.0), (ln[0], 30.0)], -cw, cw, MAT['void'], Wk, clash=False)]
    for s_ in (-1, 1):
        g = FAN[(fi, s_)]
        line = list(g['route']) + list(g['over']) + [to_world(K, np.array([[s_ * gx, ln[0] + d[0] * 0.8, ln[1] + d[1] * 0.8]]))[0]]
        cs.append(tube_cut(dense(line, 0.8), RC + 0.15, Wd))
        r_ = RC + 0.15
        zc = chan_z(fi, 0)
        ym = -(j['R2'] + 1.2)                                # (from the mouth it drops round under the drum)
        cs.append(side('fl', [(-26.0, zc - r_), (ym - 0.5, zc - r_), (0.3, -h - r_ - 2.5), (0.3, zc + r_), (-26.0, zc + r_)], s_ * gx - r_, s_ * gx + r_,
                       MAT['void'], Wk, clash=False))
    return cs


def palm_flank(y, side_, z):
    """the point of the palm's outside on its flank (side_ +1: the thumb's) at height z, and the outside's normal there"""
    lo, hi = (0.02, math.pi - 0.02)
    f = lambda ph: float(palm_ring(y, np.array([side_ * ph]))[0, 2]) - z
    for _ in range(50):                                     # (z falls as phi runs from the back round to the palm)
        m = (lo + hi) / 2
        if f(m) > 0: lo = m
        else: hi = m
    ph = side_ * (lo + hi) / 2; e = 1e-3
    p = palm_ring(y, np.array([ph]))[0]
    dphi = (palm_ring(y, np.array([ph + e]))[0] - palm_ring(y, np.array([ph - e]))[0]) / (2 * e)
    dy = (palm_ring(y + e, np.array([ph]))[0] - palm_ring(y - e, np.array([ph]))[0]) / (2 * e)
    n = unit(np.cross(dy, dphi))
    if float(n @ np.array([side_, 0.0, 0.0])) < 0: n = -n
    return p, n


DOME_SCREWS = ((-1, 14.0), (-1, 72.0), (1, 11.0), (1, 80.0))     # the dome's screws: low on each flank near each end (side, palm's y)


def tag_cuts(Wd):
    """the tag's pocket in the dome (a hair larger than the tag), and the tag: a thin plate let into it"""
    x0, y0, x1, y1 = TAG; r = 1.2
    def rr(g):                                              # a rounded rectangle, g bigger all round
        pts = []
        for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
            pts += [(cx + (r + g) * math.cos(rad(a)), cy + (r + g) * math.sin(rad(a))) for a in np.linspace(a0, a0 + 90, 7)]
        return pts
    pocket = prism('pocket', rr(0.6), -5.0, 40.0, MAT['void'], Wd, clash=False)
    cut(pocket, [palm_solid(0.38, Wd)])
    plate = prism('tag', rr(0.45), -5.0, 40.0, MAT['plate'], Wd, group='tag')
    boolean(plate, [palm_solid(0.08, Wd)], 'INTERSECT')
    cut(plate, [palm_solid(0.32, Wd)])
    plate.data.shade_smooth(); plate.data.set_sharp_from_angle(angle=rad(50))
    bevel(plate, 0.05, seg=1, sharp=50, angle=35.0)
    return [pocket]


def build_palm(F):
    """the back of the hand (one dome, down to the side seams), the palm's pad (rubber, the palm side), the chassis
    inside them (one machined piece: the knuckles' forks, the wrist's two lugs, the block the thumb's yoke turns in)"""
    P = F['palm']; Wd = W(P); CUR[0] = Wd
    Wm = W(F[('thumb', 0)])

    def outside(name, mat):
        ob = palm_solid(0.0, Wd, name=name, mats=[mat], group=name, clash=True)
        boolean(ob, [palm_plan(Wd)], 'INTERSECT')
        return ob

    def kc(chassis=False):
        out = []
        for fi in FINGERS: out += knuckle_cuts(fi, P, chassis)
        return out

    FAN = fan()
    dome = outside('palm-dome', MAT['cover'])
    cbs = []
    for q, (s_, y) in enumerate(DOME_SCREWS):              # (just over the side seam, into the chassis)
        a, b, c = PSEAM; xg = s_ * palm_A(y)
        p, n = palm_flank(y, s_, a + b * xg + c * y + SEAM / 2 + CHAM + SCREW_HR + 0.45)
        surf_screw('palm-screw-%d' % q, P, p, n, SCREW_HR, 0.7 * q + 0.3, cbs)
    cut(dome, [palm_solid(T_SH, Wd), seam_cut(Wd, SEAM / 2, False), mound_solid(Wm, SEAM)] + kc() +
        sum([channel_cuts(fi, P, FAN, False) for fi in FINGERS], []) + cbs + tag_cuts(Wd), 50)
    bevel(dome, 0.22, seg=2, sharp=50, angle=35.0)
    pad = outside('palm-pad', MAT['rubber'])
    cut(pad, [palm_solid(T_SH, Wd), seam_cut(Wd, -SEAM / 2, True), mound_solid(Wm, SEAM)] + kc(), 50)
    bevel(pad, 0.3, seg=2, sharp=50, angle=35.0)

    # the chassis: the palm's shape inside the shells
    ch = palm_solid(T_SH + G_SH, Wd, name='palm-chassis', mats=[MAT['frame']], group='palm-chassis', clash=True)
    boolean(ch, [palm_plan(Wd)], 'INTERSECT')
    tongue = [(-LUG[2], 9.0), (LUG[2], 9.0)] + arc_pts((0, 0), LUG[2], 0.0, -math.pi, 9)
    add = [prism('lug', tongue, LUG[0] - 1.0, LUG[1], MAT['frame'], Wd, clash=False), prism('lug', tongue, -LUG[1], -LUG[0] + 1.0, MAT['frame'], Wd, clash=False)]
    boolean(ch, add, 'UNION')                              # (the lugs first, run into the recess: its cut makes their inner faces)
    cs = kc(True) + [mound_solid(Wm, G_SH), yoke_clear(F)] + sum([channel_cuts(fi, P, FAN, True) for fi in FINGERS], [])
    cs.append(zcyl(0.0, 0.0, REC_R, -REC_Z, REC_Z, Wd, 72))
    cs.append(across('socket', superellipse(SLEEVE_A + 0.15, SLEEVE_B + 0.15, 40, 2.5, (0.0, SLEEVE_Z)), PALM_Y0 - 2.0, SLEEVE_Y + 4.0, MAT['void'], Wd,
                     clash=False))
    cut(ch, cs)
    Wy = W(F['yoke'])
    cut(ch, [zcyl(0.0, 0.0, 1.7, -30.0, 30.0, Wd, 24),
             lathe('bore', [(0.0, -14.0), (JOURNAL + 0.15, -14.0), (JOURNAL + 0.15, 2.0), (0.0, 2.0)], MAT['void'], n=40, world=Wy @ AYM, r=0.0,
                   clash=False, a0=TURN)])
    bevel(ch, 0.25)
    for fi in FINGERS:
        pin_parts('%s-0' % fi, P @ knuckle(fi), WID[fi][0], joint(WID[fi][0]), side_=-1)
    return FAN


def build_finger_tendons(F, FAN):
    """each finger's four tendons: the pair along its back from the sleeve's mouth, over the crest and down its channel
    to the knuckle's drum; the pair underneath from inside the palm"""
    P = F['palm']
    for fi in FINGERS:
        K = P @ knuckle(fi); j = joint(WID[fi][0]); starts = {}
        for s_ in (-1, 1):
            f = FAN[(fi, s_)]
            starts[(s_, 1)] = ([to_world(P, np.array(q)[None])[0] for q in list(f['route']) + list(f['over'])], f['start'])
            ym, zc = -(j['R2'] + 1.2), chan_z(fi, 0)              # (underneath: from a channel's mouth near the drum, as between links)
            starts[(s_, -1)] = ([to_world(K, np.array([[s_ * GX(fi), y, zc]]))[0] for y in (-24.0, ym)], (ym, zc))
        build_tendons(fi, F, K, starts)
# ───────────────────────────── the thumb's base: the yoke, the mound ─────────────────────────────
def build_thumb_base(F, tendons=True):
    """the thumb's yoke: turned round about the swivel, a fork at its end for the first hinge; its journal turns in the
    chassis's block. The thumb's tendons come up through the journal, on the swivel's own line, so that swivelling
    does not pull them"""
    Y = F['yoke']; Wy = W(Y); CUR[0] = Wy
    w = TH_JW; j = joint(w); re = j['re']
    out = [(0.2, -re), (TH_D, -re)] + arc_pts((TH_D, 0.0), re, -math.pi / 2, math.pi / 2)[1:] + [(0.2, re)]
    yk = side('thumb-yoke', out, -w / 2, w / 2, MAT['frame'], Wy, group='thumb-yoke')
    boolean(yk, [lathe('round', [(0.0, -1.0), (YOKE_R, -1.0), (YOKE_R, TH_D + re + 1.0), (0.0, TH_D + re + 1.0)], MAT['void'], n=48, world=Wy @ AYM,
                       r=0.0, clash=False, a0=TURN)], 'INTERSECT')
    jn = lathe('journal', [(0.0, -9.6), (JOURNAL, -9.6), (JOURNAL, 0.4), (0.0, 0.4)], MAT['frame'], n=40, world=Wy @ AYM, r=0.0, clash=False, a0=TURN)
    boolean(yk, [jn], 'UNION')
    cs = [prism('gap', [(-j['g'] / 2, 3.2), (j['g'] / 2, 3.2), (j['g'] / 2, 30.0), (-j['g'] / 2, 30.0)], -30, 30, MAT['void'], Wy, clash=False),
          lathe('bore', [(0.0, -12.0), (JBORE, -12.0), (JBORE, 4.0), (0.0, 4.0)], MAT['void'], n=32, world=Wy @ AYM, r=0.0, clash=False, a0=TURN)]
    cs += pin_cuts(w, j, TH_D, Wy)
    cut(yk, cs)
    bevel(yk, 0.25)
    A0 = Y @ Tr((0, TH_D, 0))
    pin_parts('thumb-0', A0, w, j, side_=1)
    if not tendons: return
    starts = {}
    for s_ in (-1, 1):
        for up in (1, -1):
            pre = [to_world(Y, np.array([[s_ * GX('thumb'), y, up * 0.75]]))[0] for y in (-8.0, 3.2)]
            starts[(s_, up)] = (pre, (3.2 - TH_D, up * 0.75))
    build_tendons('thumb', F, A0, starts)


def build_mound(F):
    """the thumb's mound, the housing of its first link: a shell on its back and a rubber pad on its palm side, the seam
    between them along its flanks. Its root is a ball about the swivel's centre, in the palm's socket (the seam where it
    swivels); inside the palm the ball is open, round the yoke"""
    fi = 'thumb'; T = F[(fi, 0)]; Wd = W(T); CUR[0] = Wd
    L = LEN[fi][0]; w1 = WID[fi][1]; j1 = joint(w1); psi1 = math.pi - rad(LIMIT[fi][1]) / 2 - DPAD
    sz = lambda y: seam_line(fi, 0, y)
    inner = lambda: [palm_solid(3.0, W(F['palm'])), yoke_clear(F)]
    ys0, ys1 = MOUND_R - 1.0, L - (HT_K * OUTW[fi][1] * math.tan(DELTA) + STRAP)
    sh = mound_solid(Wd, 0.0, name='thumb-0-shell', mats=[MAT['cover']], group='thumb-0-shell', clash=True)
    cbs = []
    shell_screws(fi, 0, 'thumb-0', T, (MOUND_R + 3.5, L - win_r(w1) - SCREW_HR - 1.3), cbs, sp=0.4)
    cut(sh, [mound_solid(Wd, -T_SH), halfspace(Wd, [(-20, sz(-20) + SEAM / 2), (L + 10, sz(L + 10) + SEAM / 2)], False),
             wedge(Wd, L, DELTA, psi1, back=True)] + windows(Wd, L, win_r(w1), w1 / 2 - 0.3) + [shell_slot(fi, 0, ys0, ys1, Wd)] + cbs +
        joint_clear(Wd, L, j1, False) + inner(), 50)
    bevel(sh, 0.22, seg=2, sharp=50, angle=35.0)
    pd = mound_solid(Wd, 0.0, name='thumb-0-pad', mats=[MAT['rubber']], group='thumb-0-pad', clash=True)
    cut(pd, [mound_solid(Wd, -T_SH), halfspace(Wd, [(-20, sz(-20) - SEAM / 2), (L + 10, sz(L + 10) - SEAM / 2)], True),
             wedge(Wd, L, DELTA, psi1, back=True)] + windows(Wd, L, win_r(w1), w1 / 2 - 0.3) + joint_clear(Wd, L, j1, False) + inner(), 50)
    bevel(pd, 0.3, seg=2, sharp=50, angle=35.0)


WEB_REACH = 24.0                                           # how far from the mound's line the palm's outside is taken into the web
WEB_SAG = 0.24                                             # how far the web's free edge dips back between the thumb and the index finger (of the span)


def build_web(F):
    """the web: rubber, between the mound and the palm's side, on the back of the hand and under it (as the skin
    between a thumb and a hand). It is what a skin stretched over the two (their convex hull) would fill between them,
    its edges a seam's width off each, its free edge a curve dipping back from the thumb's middle joint to the index
    finger's knuckle"""
    P = F['palm']; Pi = np.linalg.inv(P); Wd = W(P); CUR[0] = Wd
    Mp = Pi @ F[('thumb', 0)]; L = LEN['thumb'][0]
    mp, _ = link_grid('thumb', 0, 6.0, L - 5.0, dy=1.0, n=48)
    mp = to_world(Mp, mp.reshape(-1, 3))
    a_, h1 = TH_C, to_world(Mp, np.array([[0.0, L, 0.0]]))[0]
    pg = palm_grid()[::2, ::2].reshape(-1, 3)
    t_ = np.clip((pg - a_) @ (h1 - a_) / float((h1 - a_) @ (h1 - a_)), 0, 1)
    dseg = np.linalg.norm(pg - (a_ + t_[:, None] * (h1 - a_)), axis=1)
    kp = np.array(MCP['index'], float)
    pp = pg[(dseg < WEB_REACH) & (pg[:, 1] < kp[1] + 2.0) & (pg[:, 0] > kp[0] - 6.0)]
    bm = bmesh.new()
    for q in np.concatenate([mp, pp]): bm.verts.new(q)
    res = bmesh.ops.convex_hull(bm, input=bm.verts[:])
    bmesh.ops.delete(bm, geom=[v for v in res['geom_interior'] if isinstance(v, bmesh.types.BMVert)], context='VERTS')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('web'); bm.to_mesh(me); bm.free()
    v = np.array([x.co[:] for x in me.vertices]); f = [list(p.vertices) for p in me.polygons]
    bpy.data.meshes.remove(me)
    web = mesh_obj('web', v, [np.array([q for q in f if len(q) == 3])] + [np.array(q)[None] for q in f if len(q) != 3], [MAT['rubber']], Wd,
                   group='web', clash=True)
    # (the hull's long facets remade as an even mesh and eased, so the skin it stands for curves smoothly between the two)
    web.data.remesh_voxel_size = 0.45; web.data.use_remesh_preserve_volume = True
    with bpy.context.temp_override(object=web, active_object=web, selected_objects=[web], selected_editable_objects=[web]):
        bpy.ops.object.voxel_remesh()
    md = web.modifiers.new('ease', 'SMOOTH'); md.factor = 0.8; md.iterations = 12
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(web.evaluated_get(dg))
    web.modifiers.clear(); old_me = web.data; web.data = me; bpy.data.meshes.remove(old_me); me.materials.clear(); me.materials.append(MAT['rubber'])
    # the free edge: an arc in the web's plane through the thumb's middle joint and the index finger's knuckle
    n = unit(np.cross(h1 - a_, kp - a_)); ch = kp - h1; c = float(np.linalg.norm(ch)); mid = (kp + h1) / 2
    uo = unit(np.cross(n, ch))
    if float((a_ - mid) @ uo) > 0: uo = -uo
    s_ = WEB_SAG * c; R = (c * c / 4 + s_ * s_) / (2 * s_); o = mid + uo * (R - s_)
    ex = unit(ch); ey = np.cross(n, ex)
    free = prism('free', circle((0.0, 0.0), R, 120), -40.0, 40.0, MAT['void'], Wd, clash=False, frame=(o, ex, ey, n))
    Wm = W(F[('thumb', 0)])
    cut(web, [mound_solid(Wm, SEAM), palm_solid(-SEAM, Wd), skin_solid('index', 0, -SEAM, W(F[('index', 0)])),
              skin_solid('thumb', 1, -SEAM, W(F[('thumb', 1)])), free] + joint_clear(Wm, L, joint(WID['thumb'][1]), False), 50)
    web.data.shade_smooth(); web.data.set_sharp_from_angle(angle=rad(50))
    bevel(web, 0.4, seg=3, sharp=50, angle=35.0)
# ───────────────────────────── the wrist, the forearm ─────────────────────────────
CROSS = (12.0, 8.4, 4.0, 8.9, 5.6)                         # the wrist's cross: half its width, height and depth; its hole's halves
WPIN = 1.6                                                 # the wrist's four pins
FLUG = (12.2, 15.6, 4.6)                                   # the forearm's two lugs: from, to (across), and their radius
FA_END = ((-11.0, -16.0), (-19.0, 9.0))                    # the forearm's end is cut on a slant, to clear the hand bent back: two points of it (y, z)
FA_SOCK = -5.0                                             # the sleeve's socket in the forearm's end: this far below the wrist's middle


def fa_sec(y):
    """the forearm's section at y along it (0 at the wrist, falling towards the elbow): half its width, half its
    thickness, and how far its middle lies below the wrist's (a forearm is flat on top, as the back of the hand is)"""
    t = min(max((-y - 12.0) / 158.0, 0.0), 1.0)
    return lerp(21.0, 29.0, t), lerp(14.0, 20.5, t), lerp(-3.5, -5.5, t)


def fa_rings(y0, y1, inset, n=56):
    rings = []
    for y in np.linspace(y0, y1, max(2, int(abs(y1 - y0) / 6.0) + 1)):
        a, b, zc = fa_sec(y); r2 = superellipse(a - inset, b - inset, n, 2.6, (0.0, zc))
        rings.append(np.c_[r2[:, 0], np.full(n, y), r2[:, 1]])
    return rings


def fa_slant(world, back=0.0):
    """a cutter: everything in front of the forearm's slanted end (moved back by back)"""
    (y0, z0), (y1, z1) = FA_END; d = unit([y1 - y0, z1 - z0])
    a = np.array([y0 - back, z0]) - d * 25.0; b = np.array([y1 - back, z1]) + d * 25.0
    return side('slant', [a, a + (40.0, 0.0), b + (40.0, 0.0), b], -60, 60, MAT['void'], world, clash=False)


def build_wrist(F):
    """the wrist: a cross (a ring: the tendons' sleeve passes through its middle) that turns on two pins in the palm's
    lugs, the forearm's fork on two more pins square to them; the sleeve; the forearm's end: a core, the fork, two shells"""
    P = F['palm']; X = F['cross']; Ff = F['forearm']; Wx = W(X); Wf = W(Ff); CUR[0] = Wf
    hw, hh, hd, ow, oh = CROSS
    ring = across('wrist-cross', round_poly([(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)], 3.2), -hd, hd, MAT['frame'], Wx, group='wrist-cross')
    cut(ring, [across('o', round_poly([(-ow, -oh), (ow, -oh), (ow, oh), (-ow, oh)], 2.8), -hd - 1, hd + 1, MAT['void'], Wx, clash=False),
               zcyl(0, 0, WPIN + 0.1, -30, 30, Wx, 24), xcyl(0, 0, WPIN + 0.1, -30, 30, Wx, 24)])
    bevel(ring, 0.3)
    hr = WPIN * 1.45
    for s_ in (-1, 1):                                       # the palm's pins: through a lug into the cross
        Wp = W(P) if s_ > 0 else W(P) @ Matrix.Rotation(math.pi, 4, 'X')
        lathe('wrist-pin-%s' % ('a' if s_ > 0 else 'b'), [(0.0, oh + 0.4), (WPIN - 0.15, oh + 0.4), (WPIN, oh + 0.55), (WPIN, LUG[1] + HAIR),
                                                           (0.0, LUG[1] + HAIR)], MAT['steel'], n=24, world=Wp, r=0.0, group='wrist-pin-%d' % s_)
        screw_at('wrist-pin-head-%d' % s_, P, np.array([0, 0, s_ * (LUG[1] + HAIR)]), np.array([0, 0, 1.0 * s_]), hr, spin=0.5, group='wrist-pin-%d' % s_)
    cb = 0.4 * hr + 0.1
    for s_ in (-1, 1):                                       # the forearm's pins: through a lug of its fork into the cross
        Wp = Wx @ AXM if s_ > 0 else Wx @ Matrix.Rotation(math.pi, 4, 'Y') @ AXM
        lathe('wrist-pin-%s' % ('c' if s_ > 0 else 'd'), [(0.0, ow + 0.4), (WPIN - 0.15, ow + 0.4), (WPIN, ow + 0.55), (WPIN, FLUG[1] - cb + HAIR),
                                                           (0.0, FLUG[1] - cb + HAIR)], MAT['steel'], n=24, world=Wp, r=0.0, group='wrist-xpin-%d' % s_)
        screw_at('wrist-xpin-head-%d' % s_, X, np.array([s_ * (FLUG[1] - cb + HAIR), 0, 0]), np.array([1.0 * s_, 0, 0]), hr, spin=0.2,
                 group='wrist-xpin-%d' % s_)

    # the forearm's core, with the fork's two lugs and the sleeve's socket
    core = loft('forearm-core', fa_rings(-8.0, -172.0, 1.75), MAT['frame'], Wf, group='forearm-core')
    cut(core, [fa_slant(Wf)])
    r_ = FLUG[2]
    lug = [(-24.0, r_), (0.0, r_)] + arc_pts((0, 0), r_, math.pi / 2, -math.pi / 2)[1:] + [(-24.0, -7.0)]
    boolean(core, [side('lug', lug, s_ * FLUG[0], s_ * FLUG[1], MAT['frame'], Wf, clash=False) for s_ in (-1, 1)], 'UNION')
    cs = [xcyl(0, 0, WPIN + 0.1, -30, 30, Wf, 24),
          across('socket', superellipse(SLEEVE_A + 0.15, SLEEVE_B + 0.15, 40, 2.5, (0.0, FA_SOCK)), -24.5, -4.0, MAT['void'], Wf, clash=False)]
    for s_ in (-1, 1): cs.append(xcyl(0, 0, hr + 0.28, s_ * (FLUG[1] - cb), s_ * 30.0, Wf, 32))
    cut(core, cs)
    bevel(core, 0.3)

    build_jumper(Ff)

    # the sleeve: ribbed rubber, from its socket in the palm through the cross to its socket in the forearm
    # straight through the cross, on the palm's own line; then round to the forearm's, and straight into its socket
    a0 = to_world(P, np.array([[0.0, SLEEVE_Y, SLEEVE_Z]]))[0]; a1 = to_world(P, np.array([[0.0, -4.0, SLEEVE_Z]]))[0]
    b0 = to_world(Ff, np.array([[0.0, -12.0, FA_SOCK]]))[0]; b1 = to_world(Ff, np.array([[0.0, -22.0, FA_SOCK]]))[0]
    yp = P[:3, 1]; yf = Ff[:3, 1]; k = 0.42 * float(np.linalg.norm(b0 - a1))
    t = np.linspace(0, 1, 50)[:, None]
    bez = (1 - t) ** 3 * a1 + 3 * t * (1 - t) ** 2 * (a1 - yp * k) + 3 * t * t * (1 - t) * (b0 + yf * k) + t ** 3 * b0
    line = np.concatenate([dense([a0, a1], 0.3)[:-1], bez, dense([b0, b1], 0.3)[1:]])
    s_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]); Ls = s_[-1]
    tg = np.gradient(line, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]

    def rings(a, b, ribbed):
        out = []
        for i in range(len(line)):
            ref = unit(lerp(P[:3, 0], Ff[:3, 0], s_[i] / Ls)); ex = unit(ref - tg[i] * float(ref @ tg[i])); ez = np.cross(ex, tg[i])
            d = 0.35 * (0.5 - 0.5 * math.cos(2 * math.pi * s_[i] / 2.4)) if ribbed and 6.5 < s_[i] < Ls - 9.0 else 0.0
            r2 = superellipse(a + d, b + d, 36, 2.5)
            out.append(line[i][None] + r2[:, 0, None] * ex[None] + r2[:, 1, None] * ez[None])
        return out
    sl = loft('sleeve', rings(SLEEVE_A, SLEEVE_B, True), MAT['rubber'], W(E4), group='sleeve', sharp=60)
    inner = rings(SLEEVE_A - 0.8, SLEEVE_B - 0.8, False)
    inner = [inner[0] + unit(line[0] - line[1])[None] * 3] + inner + [inner[-1] + unit(line[-1] - line[-2])[None] * 3]
    cut(sl, [loft('in', inner, MAT['void'], W(E4), clash=False)], 60)




# the jumper's sleeve over the forearm (the hand's own forearm, its core, is under it)
JUMP_Y = (-13.0, -330.0)                                   # from its cuff's edge (forearm's y) back out of the picture
CUFF = 40.0                                                # the ribbed cuff's length
NJ = 288                                                   # points round it (four to each of the cuff's ribs)
FOLDS = ((-62.0, 2.6, 0.9, 0.4), (-79.0, 3.1, -0.7, 1.9), (-101.0, 2.4, 1.2, 3.3), (-127.0, 1.9, -0.4, 5.0))   # y, height, slant, where round it peaks


def jumper_floor(p):
    """what the sleeve would rest on under world points (mm): the paper, or the desk"""
    T = page_frame(); q = to_world(np.linalg.inv(T), p)
    x0, x1 = PAGE_X0, PAGE_X1; y1 = PAGE_TOP; y0 = y1 - PAGE_H
    on = (q[:, 0] > x0 - 1.0) & (q[:, 0] < x1 + 1.0) & (q[:, 1] > y0 - 1.0) & (q[:, 1] < y1 + 1.0)
    return np.where(on, Z_PAPER, 0.0)


def build_jumper(Ff):
    """a knitted jumper's sleeve: a soft tube, loose on the arm and slumped onto the desk (flattened where it rests,
    spread a little there); a few folds where it has been pushed up the arm; a ribbed cuff, tighter, its edge rolled
    round. Inside it the arm's own outside, a little clear of the forearm. A closed solid: outside, inside, the cuff's
    edge, the far end"""
    phi = np.linspace(-math.pi, math.pi, NJ, endpoint=False) + math.pi / NJ
    c, s = np.cos(phi), np.sin(phi); pw = 2 / 2.6
    ex_, ez_ = np.sign(c) * np.abs(c) ** pw, np.sign(s) * np.abs(s) ** pw
    ys = np.concatenate([np.linspace(JUMP_Y[0], JUMP_Y[0] - 3.0, 9)[:-1], np.arange(JUMP_Y[0] - 3.0, JUMP_Y[0] - CUFF - 14.0, -0.8),
                         np.arange(JUMP_Y[0] - CUFF - 14.0, JUMP_Y[1] - 0.1, -1.4)])
    outs, ins = [], []
    for y in ys:
        a, b, zc = fa_sec(max(y, -172.0))
        d = JUMP_Y[0] - y                                   # how far back from the cuff's edge
        lip = math.sqrt(max(0.0, 1.0 - (max(0.0, 1.6 - d) / 1.6) ** 2))       # (the edge rolled round)
        rib = 0.3 * np.cos(72 * phi) if d < CUFF else 0.0
        cuff = 0.6 + 2.3 * lip + rib
        t = min(max((d - CUFF + 1.0) / 9.0, 0.0), 1.0); t = t * t * (3 - 2 * t)          # (the body balloons over the cuff)
        fold = 0.0
        for yf, hf, sl, pk in FOLDS:
            yy = y - yf - sl * 6.0 * np.cos(phi - pk)
            fold = fold + hf * np.exp(-(yy / 3.4) ** 2) * (0.45 + 0.55 * np.cos(phi - pk) ** 2)
        da = (1 - t) * cuff + t * (6.2 + fold); db = (1 - t) * cuff + t * (4.6 + 0.8 * fold)
        spread = 1.0 + t * 0.13 * np.clip(-ez_, 0, 1) ** 2                                # (spread where it lies on the desk)
        o = np.stack([(a + da) * ex_ * spread, np.full(NJ, y), zc + (b + db) * ez_], -1)
        i_ = np.stack([(a + 0.6) * ex_, np.full(NJ, y), zc + (b + 0.6) * ez_], -1)
        # slumped onto what is under it: a soft floor (world z), never through it
        wo = to_world(Ff, o); fl = jumper_floor(wo) + 0.15; k = 1.1
        wo[:, 2] = fl + k * np.logaddexp(0.0, (wo[:, 2] - fl) / k)
        outs.append(to_world(np.linalg.inv(Ff), wo)); ins.append(i_)
    O = np.array(outs); I_ = np.array(ins); ny = len(ys)
    v = np.concatenate([O.reshape(-1, 3), I_.reshape(-1, 3)]); off = ny * NJ
    i = np.arange(ny - 1)[:, None]; j = np.arange(NJ)[None, :]; j2 = (j + 1) % NJ
    fo = np.stack([i * NJ + j, i * NJ + j2 + 0 * i, (i + 1) * NJ + j2, (i + 1) * NJ + j + 0 * i], -1).reshape(-1, 4)
    fi_ = fo[:, ::-1] + off
    jj = np.arange(NJ)
    cap0 = np.stack([jj, off + jj, off + (jj + 1) % NJ, (jj + 1) % NJ], 1)
    e = (ny - 1) * NJ; cap1 = np.stack([e + (jj + 1) % NJ, off + e + (jj + 1) % NJ, off + e + jj, e + jj], 1)
    ob = mesh_obj('jumper', v, [fo, fi_, cap0, cap1], MAT['knit'], W(Ff), 60, 'jumper')
    bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bm.calc_volume(signed=True) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(ob.data); bm.free(); ob.data.shade_smooth()
    return ob
# ───────────────────────────── the pen, the paper, the desk ─────────────────────────────
RULE = 8.0; MARGIN = 28.0
PAGE_W, PAGE_H = 148.0, 210.0                               # the pad: A5, upright
PAPER_GREY = 0.42


def pen_frame(roll):
    om = rad(roll)
    ex = math.cos(om) * PEN_E1 + math.sin(om) * PEN_E2; ey = np.cross(PEN_D, ex)
    m = np.eye(4); m[:3, 0] = ex; m[:3, 1] = ey; m[:3, 2] = PEN_D; m[:3, 3] = TIP
    return m


def build_pen(roll):
    T = pen_frame(roll); Wd = W(T)
    h = PEN_F / 2; rc = h / math.cos(math.pi / 6)
    hexp = [(rc * math.cos(a), rc * math.sin(a)) for a in np.arange(6) * math.pi / 3 + math.pi / 6]
    z0, z1 = 12.0, PEN_LEN - 3.0
    brl = prism('pen-barrel', hexp, z0, z1, MAT['clear'], Wd, group='pen-barrel')
    cut(brl, [zcyl(0, 0, 2.3, z0 - 1, z1 + 1, Wd, 32)], 30)
    bevel(brl, 0.25)
    # the nose: the barrel's own plastic, turned down to the point
    lathe('pen-nose', [(2.3, z0 - HAIR), (h - 0.1, z0 - HAIR), (2.0, 5.2), (1.25, 5.2), (1.25, 9.0), (2.3, 9.0)], MAT['clear'], n=48, world=Wd,
          r=0.1, group='pen-nose')
    # the point: a brass cone with the ball in its end
    lathe('pen-point', [(0.0, 0.25), (0.42, 0.18), (0.62, 0.6), (1.2, 4.2), (1.2, 11.0), (0.0, 11.0)], MAT['brass'], n=40, world=Wd, r=0.05,
          group='pen-point')
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=BALL_R)
    me = bpy.data.meshes.new('pen-ball'); bm.to_mesh(me); bm.free(); me.materials.append(MAT['steel']); me.shade_smooth()
    ob = bpy.data.objects.new('pen-ball', me); sc.collection.objects.link(ob); ob.matrix_world = Wd; ob.pass_index = 1
    # the ink's tube, most of the way up the barrel, and the plug in the end
    lathe('pen-tube', [(0.0, 11.0 + HAIR), (1.5, 11.0 + HAIR), (1.5, 118.0), (0.0, 118.0)], [MAT['inkwell'], MAT['tube']], n=32, world=Wd, r=0.1,
          group='pen-tube', matf=lambda r_, z_: 1 if z_ > 104.0 else 0)
    lathe('pen-cap', [(0.0, z1 + HAIR), (h - 0.3, z1 + HAIR), (h - 0.3, PEN_LEN - 0.6), (h - 0.9, PEN_LEN), (0.0, PEN_LEN)], MAT['plug'], n=48,
          world=Wd, r=0.15, group='pen-cap')


def page_frame():
    """the paper's own frame: x along the rules (the way the writing runs), y up the page; its origin under the pen's
    point. The page lies a little askew of the hand"""
    h = rad(POSE['palm'][0] + PAGE_SKEW)
    ux = np.array([-math.sin(h), math.cos(h), 0.0]); uy = np.array([-math.cos(h), -math.sin(h), 0.0])
    m = np.eye(4); m[:3, 0] = ux; m[:3, 1] = uy; m[:3, 3] = (TIP[0], TIP[1], 0.0)
    return m


PAGE_SKEW = -8.0
ROW_AT = 58.0                                              # how far along the last row the pen has got (from the margin)
PAGE_LEFT = -(MARGIN + ROW_AT)                             # the page's edges, from the pen's point
PAGE_TOP = 27.0 + 2 * 2 * RULE + 0.0
HANDED = -1                                                # the rows run along the page frame's -x: in the print (mirrored, a right hand) left to right
PAGE_X0, PAGE_X1 = sorted([HANDED * PAGE_LEFT, HANDED * (PAGE_LEFT + PAGE_W)])
MARGIN_X = HANDED * (PAGE_LEFT + MARGIN)                   # the margin's rule


def wander(t, seed, k=3, f0=0.05):
    """a slow, smooth, irregular drift (about -1..1) along t"""
    r = np.random.default_rng(seed); out = 0.0
    for i in range(k):
        out = out + np.sin(t * f0 * (1.7 ** i) * r.uniform(0.8, 1.25) + r.uniform(0, 2 * math.pi)) / (1.4 ** i)
    return out / 1.8


def hand_row(kind, length, seed, big=None):
    """a row as drawn by hand along a rule (x along it, y up, from 0): running loops or a zigzag. Its size, slant and
    spacing drift as it goes, its line wanders off the rule and back; one loop may come out larger"""
    if kind == 'loops':
        adv, rx, ry = 2.35, 2.4, 3.0
        n = int(length / adv) + 2; t = np.linspace(0, n * 2 * math.pi, n * 48)
        g = 1 + 0.13 * wander(t, seed, f0=0.09) + 0.05 * wander(t, seed + 1, f0=0.6)
        if big is not None:                                 # the odd larger loop
            g = g * (1 + 0.42 * np.exp(-((t - (big + 0.5) * 2 * math.pi) / 3.2) ** 2))
        a_ = adv * (1 + 0.16 * wander(t, seed + 2, f0=0.12)) * np.sqrt(g)
        X = np.concatenate([[0.0], np.cumsum(a_[1:] * np.diff(t))]) / (2 * math.pi)
        x = X - rx * g * np.cos(t) + rx; y = -ry * g * np.sin(t) + ry * g + 0.4
        sl = 0.2 + 0.07 * wander(t, seed + 3, f0=0.07)
        x = x + sl * y
        y = y + 0.55 * wander(x, seed + 4, f0=0.045) + 0.004 * x            # (off the rule and back, a little uphill)
        pts = np.c_[x, y]
        return pts[pts[:, 0] <= length]
    n = int(length / 3.0); xs, ys = [], []
    rng = np.random.default_rng(seed); xc = 0.0
    for i in range(n * 2 + 1):
        h_ = 5.1 * (1 + 0.12 * wander(xc, seed, f0=0.08)); xc += 1.5 * (1 + 0.18 * wander(xc, seed + 1, f0=0.11)) + rng.normal(0, 0.06)
        base = 0.5 + 0.5 * wander(xc, seed + 2, f0=0.05)
        xs.append(xc + 0.25 * h_ * (i % 2)); ys.append(base + (h_ if i % 2 else 0.0) + rng.normal(0, 0.1))
    c_ = np.c_[xs, ys]; pts = []
    for i in range(len(c_) - 1):                            # a pen does not turn a corner sharply: each turn is rounded
        for s_ in np.linspace(0, 1, 9)[:-1]: pts.append(c_[i] + (c_[i + 1] - c_[i]) * s_)
    pts = np.array(pts)
    for _ in range(3): pts[1:-1] = 0.25 * pts[:-2] + 0.5 * pts[1:-1] + 0.25 * pts[2:]
    return pts[pts[:, 0] <= length]


def build_paper():
    T = page_frame(); Wd = W(T)
    x0, x1 = PAGE_X0, PAGE_X1; y1 = PAGE_TOP; y0 = y1 - PAGE_H
    out = round_poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 0.6, 2)
    prism('paper', out, 0.02, Z_PAPER, [MAT['paper-edge'], MAT['paper']], Wd, group='paper', index=0)
    ob = bpy.data.objects['paper']
    me = ob.data
    for p in me.polygons: p.material_index = 1 if p.normal.z > 0.9 else 0
    # what the pen has drawn: rows of running loops and of zigzags (a ribbon a hair above the paper)
    rng = np.random.default_rng(12)
    rows = [('loops', PAGE_W - MARGIN - 16.0, 2 * 2 * RULE, 7, 23), ('zigzag', PAGE_W - MARGIN - 21.0, 2 * RULE, 11, None), ('loops', ROW_AT, 0.0, 5, 9)]
    for q, (kind, ln, up, seed, big) in enumerate(rows):
        pts = hand_row(kind, ln, seed, big)
        if q == len(rows) - 1: pts = pts - pts[-1]          # the last row ends at the pen's point
        else: pts = pts + np.array([PAGE_LEFT + MARGIN + 3.0, up])
        pts[:, 0] *= HANDED
        tg = np.gradient(pts, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None] + 1e-12
        nr = np.c_[-tg[:, 1], tg[:, 0]] * 0.2
        v = np.concatenate([np.c_[pts + nr, np.full(len(pts), Z_PAPER + 0.012)], np.c_[pts - nr, np.full(len(pts), Z_PAPER + 0.012)]])
        m = len(pts); i = np.arange(m - 1)
        f = np.stack([i, i + 1, i + 1 + m, i + m], 1)
        mesh_obj('ink-%d' % q, v, [f], MAT['ink'], Wd, None, index=0, clash=False)
    s_ = 900.0
    mesh_obj('desk', np.array([[-s_, -s_, 0], [s_, -s_, 0], [s_, s_, 0], [-s_, s_, 0]], float), np.array([[0, 1, 2, 3]]), MAT['desk'],
             W(page_frame() @ Rz(rad(11.0))), None, 'desk', index=0)


# ───────────────────────────── the camera, the light ─────────────────────────────
RES = (2400, 1800)
# the cameras: how far round from straight in front of the hand towards its outer (little finger's) side, how high,
# how far away (mm), and what it looks at (mm from the pen's point: along the hand towards the wrist, to its outer
# side, up); then the lens
CAMS = {
    'a': (-115.0, 45.0, 700.0, (62.0, 6.0, 30.0), 80.0),    # the picture's: from the thumb's side, a little behind, raised
    'top': (38.0, 88.0, 900.0, (62.0, 6.0, 30.0), 80.0),
    'thumb': (-78.0, 14.0, 760.0, (62.0, 6.0, 30.0), 80.0),
    'side': (88.0, 8.0, 760.0, (62.0, 6.0, 30.0), 80.0),
    'deck': (24.0, 60.0, 250.0, (84.0, 26.0, 40.0), 80.0),  # close on the knuckles and the tendons' fan
}
if os.environ.get('HAND_CAMX'):                               # a camera to try: HAND_CAM=x HAND_CAMX=az,el,dist,lx,ly,lz,lens
    _c = [float(v) for v in os.environ['HAND_CAMX'].split(',')]
    CAMS['x'] = (_c[0], _c[1], _c[2], tuple(_c[3:6]), _c[6])
CAM_NAME = os.environ.get('HAND_CAM', 'a')
CAM_SENSOR = 36.0
FSTOP = float(os.environ.get('HAND_FSTOP', 3.2))            # (one unit is 100 mm, so this is not a real lens's number)


def hand_axes():
    h = rad(POSE['palm'][0])
    f = np.array([-math.cos(h), -math.sin(h), 0.0])          # the way the fingers point, on the desk
    ul = np.array([math.sin(h), -math.cos(h), 0.0])          # towards the little finger's side
    return f, ul


def camera():
    az, el, dist, look, lens = CAMS[CAM_NAME]
    f, ul = hand_axes()
    hz = math.cos(rad(az)) * f + math.sin(rad(az)) * ul
    view = hz * math.cos(rad(el)) + np.array([0, 0, 1.0]) * math.sin(rad(el))        # from the scene to the camera
    at = TIP - f * look[0] + ul * look[1] + np.array([0, 0, look[2]])
    return view, at, at + view * dist, lens


def project_cam(p):
    """world points (mm) to pixels (x right, y down) and depth, through the camera"""
    view, at, pos, lens = camera()
    f = -view
    rt = unit(np.cross(f, [0, 0, 1.0])); up = np.cross(rt, f)
    d = np.asarray(p, float) - pos
    z = d @ f
    k = lens / CAM_SENSOR * RES[0]
    return np.stack([RES[0] / 2 + k * (d @ rt) / z, RES[1] / 2 - k * (d @ up) / z], -1), z


def area(name, pos, aim, size, power, spread=180.0, size_y=None):
    """a lamp: where it is and what it points at (mm), its size (mm), its power"""
    L = bpy.data.lights.new(name, 'AREA')
    L.shape = 'RECTANGLE' if size_y else 'DISK'; L.size = size * MM
    if size_y: L.size_y = size_y * MM
    L.energy = power; L.spread = rad(spread)
    aim = np.asarray(aim, float); pos = np.asarray(pos, float)
    z = unit(pos - aim); x = unit(np.cross([0, 0, 1.0], z)); y = np.cross(z, x)
    m = np.eye(4); m[:3, 0] = x; m[:3, 1] = y; m[:3, 2] = z; m[:3, 3] = pos
    ob = bpy.data.objects.new(name, L); sc.collection.objects.link(ob)
    m[:3, 3] *= MM                                           # (a lamp is placed, not scaled)
    ob.matrix_world = Matrix(m.tolist())
    return ob


def build_stage():
    view, at, pos, lens = camera()
    cam = bpy.data.cameras.new('cam'); cam.lens = lens; cam.sensor_width = CAM_SENSOR; cam.sensor_fit = 'HORIZONTAL'
    cam.clip_start = 0.5; cam.clip_end = 100.0
    co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co)
    f = -view; rt = unit(np.cross(f, [0, 0, 1.0])); up = np.cross(rt, f)
    m = np.eye(4); m[:3, 0] = rt; m[:3, 1] = up; m[:3, 2] = -f; m[:3, 3] = pos * MM
    co.matrix_world = Matrix(m.tolist())
    focus = FOCUS[0] if FOCUS[0] is not None else at
    cam.dof.use_dof = True; cam.dof.focus_distance = float((focus - pos) @ f) * MM; cam.dof.aperture_fstop = FSTOP
    cam.dof.aperture_blades = 0
    sc.camera = co
    # The light, laid out from the camera's own side of things: left is the camera's left, behind is away from it
    back = unit(np.array([f[0], f[1], 0.0])); right = np.array([back[1], -back[0], 0.0]); upz = np.array([0, 0, 1.0])
    c = at
    if MODE == 'clay':
        area('key', c - right * 500 + back * 250 + upz * 800, c, 600.0, 520.0)
        area('fill', c + right * 600 - back * 600 + upz * 300, c, 900.0, 160.0)
    else:
        area('key', c - right * 520 + back * 420 + upz * 760, c + right * 10, 420.0, 300.0, spread=70.0)
        area('fill', c + right * 300 - back * 800 + upz * 260, c, 900.0, 26.0, spread=110.0)
        area('rim', c + right * 700 + back * 520 + upz * 420, c + right * 120, 300.0, 150.0, spread=60.0, size_y=600.0)
        if os.environ.get('HAND_TOP'):                         # a big soft panel over the hand, a little beyond it: what the satin
            area('top', c + back * float(os.environ.get('HAND_TOPB', 300)) + upz * 900, c, 1400.0, float(os.environ['HAND_TOP']), spread=90.0)   # shells mirror
    w = bpy.data.worlds.new('dark'); w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (0, 0, 0, 1)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.0
    if os.environ.get('HAND_WORLD'):                         # a white room round it (for setting the hand into a bright photo)
        w.node_tree.nodes['Background'].inputs['Color'].default_value = (1, 1, 1, 1)
        w.node_tree.nodes['Background'].inputs['Strength'].default_value = float(os.environ['HAND_WORLD'])
    sc.world = w


FOCUS = [None]
EXPOSURE = float(os.environ.get('HAND_EXPOSURE', 0.0))


def setup_render():
    sc.render.engine = 'CYCLES'
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
        for d_ in prefs.devices: d_.use = d_.type == 'OPTIX'
        sc.cycles.device = 'GPU' if any(d_.use for d_ in prefs.devices) else 'CPU'
    except Exception as e:
        print('no GPU:', e); sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.01
    sc.cycles.use_denoising = True
    try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    sc.cycles.max_bounces = 14; sc.cycles.glossy_bounces = 8; sc.cycles.transmission_bounces = 14
    sc.cycles.diffuse_bounces = 3; sc.cycles.transparent_max_bounces = 16
    sc.cycles.sample_clamp_indirect = 10.0; sc.cycles.blur_glossy = 0.4
    sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
    sc.cycles.seed = 7
    sc.render.resolution_x, sc.render.resolution_y = RES; sc.render.resolution_percentage = PCT
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Base Contrast'
    sc.view_settings.exposure = EXPOSURE
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'BW'
    sc.render.image_settings.color_depth = '16'
    sc.render.filepath = os.path.join(OUT, FILE + '.png')
    vl = bpy.context.view_layer; vl.use_pass_object_index = True
    sc.use_nodes = True
    nt = sc.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    rl = nt.nodes.new('CompositorNodeRLayers')
    out = nt.nodes.new('CompositorNodeComposite')
    nt.links.new(rl.outputs['Image'], out.inputs['Image'])
    idm = nt.nodes.new('CompositorNodeIDMask'); idm.index = 1; idm.use_antialiasing = True
    nt.links.new(rl.outputs['IndexOB'], idm.inputs['ID value'])
    fo = nt.nodes.new('CompositorNodeOutputFile'); fo.base_path = OUT
    fo.format.file_format = 'PNG'; fo.format.color_mode = 'BW'; fo.format.color_depth = '8'
    fo.file_slots[0].path = FILE + '-mask-'
    try: fo.file_slots[0].save_as_render = False
    except Exception: pass
    nt.links.new(idm.outputs['Alpha'], fo.inputs[0])


def clash_test():
    """every part against every other it could touch: none may pass through another. (Parts that bear on one another are
    built a hair apart, so a touch shows here too.)"""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    items = []
    for ob, grp in PARTS:
        bm = bmesh.new(); bm.from_object(ob, dg); bm.transform(ob.matrix_world)
        bmesh.ops.transform(bm, matrix=Matrix.Scale(1 / MM, 4), verts=bm.verts)          # back to millimetres
        co = np.array([v.co[:] for v in bm.verts])
        cen = np.array([f.calc_center_median()[:] for f in bm.faces])
        items.append((ob.name, grp, BVHTree.FromBMesh(bm, epsilon=0.0), co.min(0), co.max(0), cen))
        bm.free()
    bad = 0; tested = 0
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            a, b = items[i], items[j]
            if a[1] == b[1]: continue
            if np.any(a[3] > b[4]) or np.any(b[3] > a[4]): continue
            tested += 1
            ov = a[2].overlap(b[2]); n = len(ov)
            if n:
                where = np.mean([a[5][i_] for i_, _ in ov], 0).round(2); where2 = np.mean([b[5][j_] for _, j_ in ov], 0).round(2)
                bad += 1; print('  CLASH %-22s x %-22s %d face pairs, about' % (a[0], b[0], n), where, 'and', where2)
    print('clash test: %d parts, %d near pairs tested, %d clash' % (len(items), tested, bad))
    return bad


# ───────────────────────────── build, check, render ─────────────────────────────
import time
_t0 = time.time()
POSE = get_pose(POSE_NAME)
json.dump({k: v for k, v in POSE.items() if k not in ('solve', 'near')}, open(os.path.join(OUT, 'hand-pose.json'), 'w'), indent=1)
FK = forward(POSE)
FILE = 'hand' if CAM_NAME == 'a' and POSE_NAME == 'write' else 'hand-%s-%s' % (POSE_NAME, CAM_NAME)
MAT = build_materials()
ONLY = os.environ.get('HAND_ONLY', '').split(',') if os.environ.get('HAND_ONLY') else None      # (for looking at one part of it)
for fi in DIGITS:
    if not ONLY or fi in ONLY: build_finger(fi, FK)
if not ONLY or 'palm' in ONLY:
    FAN = build_palm(FK)
    if FAN: build_finger_tendons(FK, FAN)
if not ONLY or 'palm' in ONLY or 'thumb' in ONLY:
    build_thumb_base(FK)
    build_mound(FK)
    build_web(FK)
if not ONLY or 'wrist' in ONLY: build_wrist(FK)
if not ONLY or 'pen' in ONLY: build_pen(POSE['roll'])
build_paper()

# where things are in the picture (for the crops)
Pm = FK['palm']; om = rad(POSE['roll']); C_ = clouds()
spots = {}
pads = []
for fi in ('index', 'thumb', 'middle'):                     # where each of the three pads bears on the pen
    pw = to_world(FK[(fi, 2)], C_[(fi, 2)]); pads.append(pw[int(hex_dist(pw, om)[0].argmin())])
spots['pinch'] = (pads[0] + pads[1]) / 2                     # the index's and the thumb's pads on the pen
Li = LEN['thumb'][1]; a_, ht_, hb_, z0_ = outer_sec('thumb', 1, Li / 2)
spots['channel'] = to_world(FK[('thumb', 1)], np.array([[0.0, Li / 2, z0_ + ht_]]))[0]            # a link's channel and its straps (the thumb's faces the camera)
spots['knuckle'] = to_world(FK[('index', 0)], np.array([[0.0, -4.0, 5.0]]))[0]
spots['fan'] = to_world(Pm, np.array([[12.0, 52.0, float(palm_top(np.array([12.0]), 52.0)[0])]]))[0]   # the channels on the back of the hand
spots['mound'] = to_world(FK[('thumb', 0)], np.array([[0.0, 6.0, mound_sec(6.0)[1]]]))[0]          # the thumb's mound and its seam
a_, b_, zc_ = fa_sec(-16.0)
spots['cuff'] = to_world(FK['forearm'], np.array([[0.0, -16.0, zc_ + b_ + 3.0]]))[0]              # the wrist coming out of the cuff
spots['tag'] = to_world(Pm, np.array([[14.5, 13.5, float(palm_top(np.array([14.5]), 13.5)[0])]]))[0]
spots['pen-point'] = TIP                                    # the pen's point and the last loop
spots['wrist'] = to_world(Pm, np.array([[0.0, 0.0, 11.0]]))[0]
grip_ = (pads[0] + pads[1] + pads[2]) / 3
FOCUS[0] = 0.5 * (grip_ + spots['knuckle'])
build_stage()
setup_render()
print('built in %.1f s: %d parts' % (time.time() - _t0, len(PARTS)))
px, _ = project_cam(np.array(list(spots.values())))
json.dump({k: [round(float(a) * PCT / 100, 1), round(float(b) * PCT / 100, 1)] for k, (a, b) in zip(spots, px)},
          open(os.path.join(OUT, FILE + '-spots.json'), 'w'), indent=1)

if MODE == 'check':
    n_bad = clash_test()
    if BAD: print('booleans left open:', ', '.join(BAD))
    sys.exit(1 if n_bad or BAD else 0)
if os.environ.get('HAND_SAVE'):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, FILE + '-scene.blend'))
bpy.ops.render.render(write_still=True)
mk = os.path.join(OUT, FILE + '-mask-%04d.png' % sc.frame_current)
if os.path.exists(mk): os.replace(mk, os.path.join(OUT, FILE + '-mask.png'))
print('written to', OUT)
