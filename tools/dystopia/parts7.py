"""Dystopia, Home round 7: the camera module's mounting made whole and visible (parts6.py's module, changed here).

Imported inside a background Blender (scene7.py). Units and frame as parts6.py: x along the tilt axis (to the picture's
right), y up, z out along the lens axis; the pan axis is y through the origin.

What changed, and why each part is there:
  yoke      a U now. The right arm, its tilt drum (the tilt gearmotor) and the pan gearmotor on the crossbar are as in
            round 6; a left arm carries the tilt shaft's other end in a bearing boss, and the crossbar under the camera
            joins the two arms and turns on the pan hub. The head is held at both ends of its axis
  encoder   shorter, inboard of the left arm (it reads the tilt shaft's angle)
  park lock on the left arm: a notched ring on the tilt shaft; a pawl pivoted on the arm, its tooth in a notch; a small
            open-frame solenoid on the arm above it, its plunger pinned to the pawl's front end through a clevis, a
            return spring on the plunger. Unpowered, the spring holds the pawl down and the head cannot droop; powered,
            the solenoid lifts the pawl and the head is free to tilt. Its pair of wires goes up to the board on the roof
  bracket   the pan hub's fixed support: an L-bracket, its upright bolted to the socket's back wall through four rubber
            bobbin mounts (the dampers: they keep the head's own buzz, and the plates', out of the picture), its shelf
            under the hub, two gussets between the two
"""
import math
import bpy
import numpy as np
from mathutils import Vector, Matrix
import parts5 as P5
import parts6 as P6
from parts5 import nrm, frame, axis_frame, turn, prism, place, ring_prism, gear_loop, circle, tube

FW, FH, FZ, YC = P6.FW, P6.FH, P6.FZ, P6.YC
FOOT_Y = P6.FOOT_Y
ARM_L = (-24.7, -21.2)          # the left arm's plate, across x (outer face, inner face)
ENC_END = -18.1                 # the encoder's outer end (it starts at the body's side, x = -14.3)
RING_X = (-19.6, -18.7)         # the park lock's notched ring on the shaft
RING_R, RING_NOTCH = 5.6, 0.6
PAWL_X = (-19.45, -18.85)       # the pawl's plate (in the ring's plane)
PLUNGER = (-19.15, 0.7)         # the solenoid's axis (x, z), along y
PAWL_PIVOT = (7.3, -3.4)        # (y, z) of the pawl's pivot pin in the arm
SOL_Y = (9.4, 14.9)             # the solenoid's frame, bottom plate to top plate
SHELF_Y = (-27.2, -25.4)        # the bracket's shelf under the pan hub
PLATE_Z = (-25.8, -24.4)        # the bracket's upright, in front of the dampers
BACK_Z = -27.0
DAMPERS = [(-6.0, -13.0), (6.0, -13.0), (-6.0, -28.6), (6.0, -28.6)]
EAR_R, DAMP_R = 1.3, 1.95       # the upright's ears round the upper mounts, and the rubber bobbins (wider than the ears)


def materials7(M):
    M['rubber7'] = P5.principled('rubber7', 0.035, 0.0, 0.78, spec=0.3)
    M['coil'] = P5.principled('coil', 0.2, 0.0, 0.42, spec=0.45)                # the coil's tape wrap
    M['zinc'] = P6.bevelled(P5.textured(P5.principled('zinc', 0.36, 1.0, 0.36), scale=9.0, bump=0.03, rough_var=0.08,
                                        grime=0.25), 0.08)                     # the solenoid's plated frame
    M['spring'] = P5.principled('spring', 0.45, 1.0, 0.3)
    M['bracket'] = P6.bevelled(P5.textured(P5.principled('bracket', 0.20, 0.9, 0.5), scale=5.0, bump=0.05,
                                           rough_var=0.08, grime=0.45), 0.3)    # cast, a little darker than the yoke
    return M


def yz_frame(x):
    """a frame whose local (x, y) is the module's (z, y) and local z runs along -x from the module's x"""
    return frame((x, 0.0, 0.0), np.array([0, 0, 1.0]), np.array([0, 1.0, 0]), np.array([-1.0, 0, 0]))


def xz_frame(y):
    """local (x, y) = the module's (x, -z), local z along +y from the module's y"""
    return frame((0.0, y, 0.0), np.array([1.0, 0, 0]), np.array([0, 0, -1.0]), np.array([0, 1.0, 0]))


def stadium(p0, p1, r, n=10):
    """a bar with round ends from p0 to p1 (2D), counter-clockwise"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = nrm(p1 - p0); a0 = math.atan2(d[1], d[0])
    pts = [p1 + r * np.array([math.cos(a), math.sin(a)]) for a in np.linspace(a0 - math.pi / 2, a0 + math.pi / 2, n)]
    pts += [p0 + r * np.array([math.cos(a), math.sin(a)]) for a in np.linspace(a0 + math.pi / 2, a0 + 3 * math.pi / 2, n)]
    return np.array(pts)


def ccw(P):
    P = np.asarray(P, float)
    a = 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
    return P if a > 0 else P[::-1]


def box(name, x, y, z, m, bevel=0.05):
    """an axis-aligned box (module frame): x, y, z are (min, max)"""
    hx, hy = (x[1] - x[0]) / 2, (y[1] - y[0]) / 2
    return prism(name, [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)], z[0], z[1], m,
                 Matrix.Translation(((x[0] + x[1]) / 2, (y[0] + y[1]) / 2, 0)), bevel=bevel)


def helix(name, c, axis_y0, axis_y1, R, r, turns, m):
    """a coil spring round the y axis at (x, z) = c, from y0 to y1"""
    n = int(turns * 24) + 1
    t = np.linspace(0, 1, n)
    a = t * turns * 2 * math.pi
    P = np.stack([c[0] + R * np.cos(a), axis_y0 + (axis_y1 - axis_y0) * t, c[1] + R * np.sin(a)], 1)
    return tube(name, P, r, m, up0=(0, 1, 0), n=8)


def camera_box7(M):
    """parts6's camera head with the encoder made shorter, the tilt shaft's left stub into the arm's bearing, and the
    park lock's notched ring on it"""
    obs = P6.camera_box(M)
    keep = []
    for o in obs:
        if o.name.split('.')[0] in ('encoder', 'encoder-edge'):
            bpy.data.objects.remove(o, do_unlink=True)
        else:
            keep.append(o)
    obs = keep
    x0 = -(FW - 0.7)
    Lf = axis_frame((x0, 0, 0), (-1, 0, 0))
    e = -ENC_END + x0                      # its length along -x (its first step clear of the faceplate, as round 6)
    obs.append(turn('encoder', [(0, 0), (3.2, 0), (3.2, 0.9), (6.6, 0.9), (6.8, 1.1), (6.8, 1.8), (6.6, 2.0), (5.0, 2.0),
                                (5.0, 2.3), (6.9, 2.3), (7.1, 2.5), (7.1, 3.3), (6.9, 3.5), (1.9, 3.5), (1.9, e), (0, e)],
                    M['drum'], Lf, 96))
    obs.append(turn('encoder-edge', [(6.8, 1.1), (6.8, 1.8)], M['bright'], Lf, 96))
    # the shaft's stub, on into the arm's bearing
    obs.append(turn('tilt-shaft-l', [(0, e - 0.02), (1.5, e - 0.02), (1.5, -ARM_L[1] + x0 + 1.6), (1.3, -ARM_L[1] + x0 + 1.8),
                                     (0, -ARM_L[1] + x0 + 1.8)], M['steel'], Lf, 32))
    # the notched ring (16 V notches), keyed on the shaft
    n = 720; a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    r = np.full(n, RING_R)
    half = math.radians(7.0)
    for k in range(16):
        ak = math.pi / 2 + k * 2 * math.pi / 16
        da = np.abs((a - ak + math.pi) % (2 * math.pi) - math.pi)
        r = np.where(da < half, RING_R - RING_NOTCH * (1 - da / half), r)
    G = np.stack([r * np.cos(a), r * np.sin(a)], 1)              # in the frame below: local x = module z, y = module y
    Fr = yz_frame(RING_X[1])
    obs.append(ring_prism('lock-ring', G, circle(1.5, n), 0.0, RING_X[1] - RING_X[0], M['gear'], Fr))
    return obs


def yoke7(M):
    """the U yoke: right arm and drum (parts6), the left arm with its bearing boss and the park lock's ear, the crossbar
    under the camera to both, the pan gearmotor on the crossbar"""
    obs = []
    x0, x1 = P6.ARM_X; f0, f1 = FOOT_Y
    l0, l1 = ARM_L
    ear = SOL_Y[1] + 0.6
    U = [(x1, 0.0), (x1, -16.5), (x1 - 4.5, f0), (l0 + 4.5, f0), (l0, -16.5), (l0, ear - 0.9), (l0 + 0.9, ear),
         (l1, ear), (l1, -16.0), (l1 + 2.3, f1), (x0 - 2.3, f1), (x0, -16.0), (x0, 0.0)]
    obs.append(prism('yoke-arm', ccw(U), -4.0, 4.0, M['yoke6'], None, bevel=0.45))
    Ry = Matrix.Rotation(math.radians(-90), 4, 'X')
    obs.append(turn('foot-boss', [(3.4, f0 - 1.6), (5.2, f0 - 1.6), (5.4, f0 - 1.4), (5.4, f0 + 0.1), (3.4, f0 + 0.1)],
                    M['yoke6'], Ry, 64, closed=True))
    # the right arm's drum, cap and screws, as round 6
    D = axis_frame((P6.DRUM_X[0], 0, 0), (1, 0, 0))
    Lx = P6.DRUM_X[1] - P6.DRUM_X[0]; R = P6.DRUM_R
    obs.append(turn('tilt-drum', [(2.3, 0), (R - 0.4, 0), (R, 0.4), (R, 2.3), (R - 0.35, 2.6), (R - 0.35, 2.9), (R, 3.2),
                                  (R, Lx - 0.5), (R - 0.5, Lx), (0, Lx)], M['drum'], D, 128))
    obs.append(turn('tilt-bearing', [(2.25, -0.02), (3.6, -0.02), (3.6, 0.3), (2.25, 0.3)], M['steel'], D, 64, closed=True))
    C = axis_frame((P6.DRUM_X[1], 0, 0), (1, 0, 0))
    obs.append(turn('tilt-cap', [(0, 0), (4.2, 0), (4.2, 0.6), (3.9, 0.9), (0, 0.9)], M['cap'], C, 64))
    for a in (40, 160, 280):
        q = C @ Vector(((R - 1.4) * math.cos(math.radians(a)), (R - 1.4) * math.sin(math.radians(a)), 0.0))
        obs += P6.screw6('drum-screw', tuple(q), (1, 0, 0), M, 1.3, cross=False)
    # the left arm's bearing boss round the shaft's stub, a little proud of both faces, its bearing's outer ring inboard
    B = axis_frame((l1 + 0.25, 0, 0), (-1, 0, 0))
    Lb = l1 - l0 + 0.5
    obs.append(turn('tilt-boss-l', [(1.52, 0), (4.3, 0), (4.6, 0.3), (4.6, Lb - 0.3), (4.3, Lb), (1.52, Lb)], M['yoke6'], B,
                    96, closed=True))
    obs.append(turn('tilt-bearing-l', [(1.52, -0.25), (3.0, -0.25), (3.0, 0.02), (1.52, 0.02)], M['steel'], B, 64, closed=True))
    # the pan gearmotor on the crossbar, its pinion up through it (parts6)
    mobs, mlen = P5.gearmotor(M, 'pan', 2.6, 4.2, 2.8)
    mw = Matrix.Translation((P6.PINION[0], f0, P6.PINION[1])) @ Matrix.Rotation(math.radians(90), 4, 'X')
    for o in mobs: o.matrix_world = mw @ o.matrix_world
    obs += mobs
    Gp = gear_loop(18, 2.75, 0.3)
    T = Matrix.Translation((P6.PINION[0], 0, P6.PINION[1])) @ Ry
    obs.append(prism('pinion', Gp, P6.GEAR_Y[0] + 0.05, P6.GEAR_Y[1] - 0.05, M['gear'], T))
    obs.append(turn('pinion-shaft', [(0, f1), (0.7, f1), (0.7, P6.GEAR_Y[1] + 0.4), (0.5, P6.GEAR_Y[1] + 0.6),
                                     (0, P6.GEAR_Y[1] + 0.6)], M['steel'], T, 24))
    for xs in (P6.PINION[0] - 3.4, P6.PINION[0] + 3.4):
        obs += P6.screw6('motor-screw', (xs, f1, 0.0), (0, 1, 0), M, 1.2, cross=False)
    obs += park_lock(M)
    return obs, mlen


def park_lock(M):
    """the pawl on its pivot, the solenoid above it on the left arm's inner face, plunger, return spring, clevis, pin"""
    obs = []
    l1 = ARM_L[1]
    py, pz = PAWL_PIVOT
    cx, cz = PLUNGER
    # the pawl: a bar with round ends from the pivot to the clevis, its tooth down into the ring's top notch
    bar = stadium((pz, py), (cz + 0.5, py), 0.5, 10)
    # the tooth: a narrow V under the bar at z = 0 (one outline: the bar's lower edge broken by the tooth)
    th_top = py - 0.5
    P = []
    for p in bar:
        P.append(tuple(p))
    P = np.array(P)
    # insert the tooth into the bar's lower straight edge (between the two round ends)
    low = [i for i in range(len(P)) if abs(P[i][1] - th_top) < 1e-6]
    poly = list(map(tuple, P))
    i_ins = None
    for i in range(len(poly)):
        a_, b_ = poly[i], poly[(i + 1) % len(poly)]
        if abs(a_[1] - th_top) < 1e-6 and abs(b_[1] - th_top) < 1e-6 and min(a_[0], b_[0]) < 0 < max(a_[0], b_[0]):
            i_ins = i
    tooth = [(-0.55, th_top), (-0.05, 5.17), (0.05, 5.17), (0.55, th_top)]
    a_, b_ = poly[i_ins], poly[(i_ins + 1) % len(poly)]
    if a_[0] > b_[0]: tooth = tooth[::-1]
    poly = poly[:i_ins + 1] + tooth + poly[i_ins + 1:]
    obs.append(prism('lock-pawl', ccw(poly), -PAWL_X[1], -PAWL_X[0], M['steel'], yz_frame(0.0), bevel=0.08))
    # its pivot: a shouldered pin from the arm's face through the pawl, the one screw head on the pawl's face
    Pv = axis_frame((l1, py, pz), (1, 0, 0))
    obs.append(turn('lock-pivot', [(0, -0.3), (0.72, -0.3), (0.72, PAWL_X[0] - l1 - 0.01), (0.45, PAWL_X[0] - l1 - 0.01),
                                   (0.45, PAWL_X[1] - l1), (0, PAWL_X[1] - l1)], M['steel'], Pv, 32))
    obs += P6.screw6('lock-pivot-screw', (PAWL_X[1], py, pz), (1, 0, 0), M, 1.1)
    # the solenoid: a U frame (back plate on the arm with two screw tabs, top and bottom plates), the coil between them
    s0, s1 = SOL_Y
    obs.append(box('sol-frame-back', (l1, l1 + 0.3), (s0, s1), (-2.6, 4.0), M['zinc'], bevel=0.06))
    obs.append(box('sol-frame-top', (l1 + 0.3, cx + 1.75), (s1 - 0.3, s1), (cz - 1.7, cz + 1.7), M['zinc'], bevel=0.06))
    obs.append(box('sol-frame-bot', (l1 + 0.3, cx + 1.75), (s0, s0 + 0.3), (cz - 1.7, cz + 1.7), M['zinc'], bevel=0.06))
    Cy = frame((cx, s0 + 0.3, cz), np.array([1.0, 0, 0]), np.array([0, 0, -1.0]), np.array([0, 1.0, 0]))   # local z = +y
    hc = s1 - s0 - 0.6
    obs.append(turn('sol-coil', [(0.62, 0.0), (1.58, 0.0), (1.58, 0.16), (1.42, 0.2), (1.42, hc - 0.2), (1.58, hc - 0.16),
                                 (1.58, hc), (0.62, hc)], M['coil'], Cy, 64, closed=True))
    for zt in (-1.9, 3.3):
        obs += P6.screw6('sol-screw', (l1 + 0.3, (s0 + s1) / 2, zt), (1, 0, 0), M, 1.0)
    # the plunger out of the bottom plate, the collar, the return spring between them, the clevis on its end
    Cp = frame((cx, 0.0, cz), np.array([1.0, 0, 0]), np.array([0, 0, -1.0]), np.array([0, 1.0, 0]))
    obs.append(turn('sol-plunger', [(0, py + 0.8), (0.5, py + 0.8), (0.5, s0 + 2.0), (0.4, s0 + 2.1), (0, s0 + 2.1)],
                    M['steel'], Cp, 32))
    yc0 = py + 1.0
    obs.append(turn('sol-collar', [(0.5, yc0), (0.9, yc0), (0.9, yc0 + 0.25), (0.5, yc0 + 0.25)], M['steel'], Cp, 32,
                    closed=True))
    obs.append(helix('sol-spring', (cx, cz), yc0 + 0.34, s0 - 0.09, 0.72, 0.09, 3.0, M['spring']))
    # the clevis: two cheeks either side of the pawl, a bridge over it into the plunger
    gap = (PAWL_X[1] - PAWL_X[0]) / 2 + 0.02
    for sx in (-1, 1):
        xa = cx + sx * gap; xb = cx + sx * (gap + 0.26)
        obs.append(box('sol-clevis', (min(xa, xb), max(xa, xb)), (py - 0.45, py + 0.95), (cz - 0.48, cz + 0.48), M['steel'],
                       bevel=0.04))
    obs.append(box('sol-clevis', (cx - gap - 0.26, cx + gap + 0.26), (py + 0.7, py + 0.95), (cz - 0.48, cz + 0.48),
                   M['steel'], bevel=0.04))
    Pp = axis_frame((cx - gap - 0.4, py, cz), (1, 0, 0))
    obs.append(turn('sol-pin', [(0, 0), (0.26, 0), (0.26, 2 * gap + 0.8), (0, 2 * gap + 0.8)], M['steel'], Pp, 16))
    # the coil's two terminals on the top plate
    for zt in (cz - 0.55, cz + 0.55):
        obs.append(box('sol-term', (cx + 0.55, cx + 1.0), (s1, s1 + 0.7), (zt - 0.22, zt + 0.22), M['bright'], bevel=0.02))
    return obs


def bracket7(M):
    """the pan hub's support: the upright on four rubber bobbin mounts on the back wall, the shelf, two gussets; the hub's
    flange, the hub and the fixed pan gear on the shelf (parts6.base6 with the shelf for its floor)"""
    obs = []
    z0, z1 = PLATE_Z
    s0, s1 = SHELF_Y
    # the upright: a plate from under the shelf up to the upper pair of mounts, which stand up from its top edge as two
    # round-topped ears; each ear narrower than the rubber bobbin behind it, so the rubber shows round it
    hx, ylo, ytop = 8.0, -30.6, -14.6
    up = [(-6.8 + 1.2 * math.cos(a), -29.4 + 1.2 * math.sin(a)) for a in np.linspace(math.pi, 1.5 * math.pi, 6)]
    up += [(6.8 + 1.2 * math.cos(a), -29.4 + 1.2 * math.sin(a)) for a in np.linspace(1.5 * math.pi, 2 * math.pi, 6)]
    up += [(hx, ytop)]
    for ex_ in (6.0, -6.0):
        up += [(ex_ + EAR_R, ytop)]
        up += [(ex_ + EAR_R * math.cos(a), DAMPERS[0][1] + EAR_R * math.sin(a)) for a in np.linspace(0, math.pi, 13)]
        up += [(ex_ - EAR_R, ytop)]
    up += [(-hx, ytop)]
    obs.append(prism('pan-upright', ccw(up), z0, z1, M['bracket'], None, bevel=0.3))
    # the shelf: from the upright forward under the hub, its front end round the hub
    # (in xz_frame local y is -z: the back edge at z = z1 - 0.6, inside the upright, cast as one; the round end in front)
    sh = [(-7.0, -z1 + 0.6)] + [(7.0 * math.cos(a), 7.0 * math.sin(a)) for a in np.linspace(math.pi, 2 * math.pi, 25)] + \
         [(7.0, -z1 + 0.6)]
    obs.append(prism('pan-shelf', ccw(sh), 0.0, s1 - s0, M['bracket'], xz_frame(s0), bevel=0.3))
    # two gussets on the shelf against the upright
    for gx in (-5.0, 5.0):
        tri = [(z1 - 0.3, s1 - 0.3), (z1 - 0.3, -15.1), (z1 + 9.6, s1 - 0.3)]          # (z, y): the corner a little inside both
        obs.append(prism('pan-gusset', ccw(tri), -(gx + 0.5), -(gx - 0.5), M['bracket'], yz_frame(0.0), bevel=0.15))
    # the rubber bobbins between the wall and the upright, the bolts through the upright into them
    for (x_, y_) in DAMPERS:
        T = Matrix.Translation((x_, y_, 0.0))
        obs.append(turn('pan-damper', [(0, BACK_Z + 0.02), (DAMP_R - 0.15, BACK_Z + 0.02), (DAMP_R, BACK_Z + 0.25),
                                       (DAMP_R, z0 - 0.25), (DAMP_R - 0.15, z0 - 0.01), (0, z0 - 0.01)], M['rubber7'], T, 48))
        obs += P6.screw6('pan-bolt', (x_, y_, z1), (0, 0, 1), M, 1.4)
    obs += P6.base6(M, floor_y=s1)
    return obs


def module7(M):
    """the module: base (bracket, hub, gear), pan (the U yoke, motors, park lock), head (the camera, the lock's ring)"""
    eb = P5.empty('base6'); ep = P5.empty('pan6', eb); eh = P5.empty('head6', ep)
    P5.parent_all(camera_box7(M), eh)
    yobs, mlen = yoke7(M); P5.parent_all(yobs, ep)
    P5.parent_all(bracket7(M), eb)
    return eb, ep, eh, None
