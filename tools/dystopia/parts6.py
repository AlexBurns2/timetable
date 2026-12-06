"""Dystopia, Home round 6: the boxy camera module on its pan-tilt gimbal, and the face plates' sheet metal.

Imported inside a background Blender (module6.py, scene6.py). Units are mm. Reuses parts5.py's mesh helpers.

Every part has a job:
  faceplate     the sub-frame the optics are screwed to: one large lens, two small cameras stacked on its right with a
                light sensor between them, four corner screws holding it to the body
  body          behind the faceplate: holds the sensor boards; the electronics housing behind it (it stands proud of the
                faceplate's top) takes the flex that leaves for the base
  tilt          the head turns on a shaft across its sides: on the right a bearing boss in the yoke arm with the tilt
                gearmotor's drum bolted outboard of it; on the left the shaft's free end carries the angle encoder
  yoke          one bent arm: down from the tilt bearing, its foot bolted to the pan turntable
  pan           the turntable's rim is the pan gear; the pinion of the pan gearmotor (under the base plate) meshes it; the
                turntable runs on the bearing hub, which stands on the fixed base plate
  cables        the camera's flex from the housing, and the tilt motor's pair, both go back into the dark

Frame: origin on the tilt axis; x along the tilt axis (to the picture's right), y up, z out along the lens axis. The
pan axis is y through the origin. The faceplate's front is FZ in front of the tilt axis."""
import math
import bpy
import numpy as np
from mathutils import Vector, Matrix
import parts5 as P5
from parts5 import nrm, frame, axis_frame, turn, prism, place, lathe, ring_prism, gear_loop, circle, tube, bezier, ribbon

FZ = 9.0                        # the faceplate's front, in front of the tilt axis
YC = 2.5                        # the faceplate's centre, above the tilt axis
FW, FH = 15.0, 11.6             # the faceplate's half width and half height
LENS = (-4.6, YC + 1.4, 11.0)   # the main lens: centre x, y and its outer radius
OPT_A = (11.0, YC + 5.6)        # the upper small camera
OPT_B = (10.4, YC - 6.0)        # the lower one
OPT_R = 3.65                    # round 6: 3.8 -> 3.65, so the corner screw clears the upper one's bezel
SENSOR = (11.0, YC - 0.3)       # the light sensor between them
BODY_Z0 = -6.0                  # the body's back
ARM_X = (21.5, 25.0)            # the yoke arm's plate, across x (the drum round its top spans DRUM_X); round 6 moved the
DRUM_X = (19.6, 26.7)           # arm 4 in so the drum's cap clears the temple plate's wall and the socket's ledge
DRUM_R = 7.9
FOOT_Y = (-21.5, -18.5)         # the arm's foot, turned in under the camera to the pan axis
GEAR_Y = (-17.0, -15.5)         # the fixed pan gear on the hub, above the foot
GEAR_R = 11.4
PINION = (14.65, 0.0)           # the pan pinion's axis (x, z), its teeth just clear of the gear's: the gearmotor rides on the foot


def rrect(hx, hy, r, n=6, cx=0.0, cy=0.0):
    """a rounded rectangle's outline, counter-clockwise"""
    pts = []
    for (sx, sy, a0) in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        c = (cx + sx * (hx - r), cy + sy * (hy - r))
        for k in range(n + 1):
            a = math.radians(a0 + 90.0 * k / n)
            pts.append((c[0] + r * math.cos(a), c[1] + r * math.sin(a)))
    return np.array(pts)


def bevelled(m, radius=0.25):
    """soft machined edges: a Bevel node on the normal, after any bump"""
    n = m.node_tree.nodes; l = m.node_tree.links; b = n['Principled BSDF']
    bv = n.new('ShaderNodeBevel'); bv.samples = 8; bv.inputs['Radius'].default_value = radius
    old = [lk for lk in l if lk.to_socket == b.inputs['Normal']]
    for lk in old:
        l.new(lk.from_socket, bv.inputs['Normal']); l.remove(lk)
    l.new(bv.outputs['Normal'], b.inputs['Normal'])
    return m


def materials6(M):
    """the module's finishes, added to parts5.build_materials()"""
    M['gun'] = bevelled(P5.textured(P5.principled('gun', 0.30, 0.85, 0.44), scale=6.0, bump=0.05, rough_var=0.08,
                                    grime=0.35))                      # the faceplate: satin mid-grey sheet metal, worn
    M['housing'] = bevelled(P5.textured(P5.principled('housing', 0.14, 0.6, 0.5), scale=8.0, bump=0.05, grime=0.3))
    M['yoke6'] = bevelled(P5.textured(P5.principled('yoke6', 0.30, 1.0, 0.42), scale=5.0, bump=0.06, rough_var=0.06,
                                      grime=0.4), 0.35)              # the arm, drum, base: bead-blasted alloy
    M['drum'] = bevelled(P5.textured(P5.turned('drum', 0.26, 0.32, aniso=0.5), bump=0.0, grime=0.3), 0.3)
    M['lensblk'] = bevelled(P5.textured(P5.turned('lensblk', 0.045, 0.34), bump=0.0, grime=0.15), 0.12)
    M['screw6'] = bevelled(P5.turned('screw6', 0.42, 0.34, aniso=0.15), 0.06)
    return M


def screw6(name, pos, axis, M, d=2.0, cross=True, head=None):
    """the one screw used everywhere: a small low dome with a hex socket, seated on its surface (the dome's rim meets
    the surface; a short skirt under it goes into the part, so it never floats); no washer, no counterbore. pos is
    on the surface, axis its normal; cross is ignored (kept so the callers need not change)"""
    obs = []
    ax = nrm(axis); ref = np.array([1.0, 0, 0]) if abs(ax[0]) < 0.9 else np.array([0, 1.0, 0])
    x = nrm(np.cross(ref, ax)); y = np.cross(ax, x)
    mw = frame(np.asarray(pos, float), x, y, ax)
    r = d / 2
    obs.append(turn(name, [(0, 0.17 * d), (r * 0.45, 0.155 * d), (r * 0.75, 0.115 * d), (r * 0.93, 0.05 * d), (r, 0.0),
                           (r, -0.12 * d), (0, -0.12 * d)], head or M['screw6'], mw, 32, sharp=50.0))
    hx = [(0.36 * r * math.cos(math.radians(a + 30)), 0.36 * r * math.sin(math.radians(a + 30))) for a in range(0, 360, 60)]
    obs.append(prism(name + '-hex', hx, 0.06 * d, 0.172 * d, M['void'], mw))     # the socket: dark, just in the dome
    return obs


def screw_cs(name, pos, axis, M, d=1.9, head=None):
    """(the plates' screws: the same screw as every other)"""
    return screw6(name, pos, axis, M, d, head=head)


def camera_box(M):
    """the camera head, in the module frame"""
    obs = []
    T0 = Matrix.Translation((0, YC, 0))
    # the body and the faceplate
    obs.append(prism('body', rrect(FW - 0.7, FH - 0.8, 1.2), BODY_Z0, FZ - 3.2, M['housing'], T0, bevel=0.3))
    obs.append(prism('faceplate', rrect(FW, FH, 1.6), FZ - 3.2, FZ, M['gun'], T0, bevel=0.55))
    # the electronics housing behind, proud of the faceplate's top
    obs.append(prism('elec-housing', rrect(8.5, 9.0, 1.0, cx=-2.0, cy=YC + FH - 5.2), -20.0, BODY_Z0 + 0.5,
                     M['housing'], None, bevel=0.4))
    obs.append(prism('elec-lid', rrect(8.1, 0.35, 0.3, cx=-2.0, cy=YC + FH + 3.85), -19.4, BODY_Z0 + 0.2,
                     M['yoke6'], None, bevel=0.1))
    # four corner screws
    for sx in (1, -1):
        for sy in (1, -1):
            obs += screw6('fp-screw', (sx * (FW - 1.65), YC + sy * (FH - 1.65), FZ), (0, 0, 1), M, 1.4)
    # ── the main lens ──
    lx, ly, R = LENS
    T = Matrix.Translation((lx, ly, 0)); z = FZ
    obs.append(turn('lens-mount', [(0, z), (R, z), (R, z + 0.7), (R - 0.3, z + 0.9), (0, z + 0.9)], M['lensblk'], T, 128))
    obs.append(turn('lens-barrel', [(R - 0.3, z + 0.9), (R - 0.3, z + 4.3), (R - 0.55, z + 4.75), (R - 1.0, z + 4.75),
                                    (R - 1.0, z + 4.2), (R - 2.9, z + 4.2), (R - 2.9, z + 4.55), (R - 3.3, z + 4.55),
                                    (R - 3.3, z + 3.6)], M['lensblk'], T, 160))
    obs.append(turn('lens-edge', [(R - 0.3, z + 4.3), (R - 0.55, z + 4.75)], M['bright'], T, 160))
    obs.append(turn('lens-ring-edge', [(R - 2.9, z + 4.55), (R - 3.3, z + 4.55)], M['gun'], T, 160))
    # the grooved ring between them (a name ring's knurl, no writing)
    obs.append(turn('lens-grooves', [(R - 1.0, z + 4.2), (R - 2.9, z + 4.2)], M['knurl'], T, 256,
                    fn=lambda a, r, zz: (r, zz + 0.04 * math.sin(r * 18.0))))
    # inside: flocked baffles down to the iris, then the front element over them
    ri = R - 3.3
    inner = [(ri, z + 3.6)]
    zz = z + 3.4
    while zz > z + 1.2:
        inner += [(ri - 0.15, zz), (ri - 0.5, zz - 0.15)]; zz -= 0.45
    inner += [(ri - 0.2, z + 1.0), (0, z + 1.0)]
    obs.append(turn('lens-inner', inner, M['inner'], T, 96))
    obs += P5.iris(M, (lx, ly), z + 1.9, 1.5, ri - 0.3)
    obs.append(turn('lens-element2', [(0, z + 2.9), (ri * 0.8, z + 2.75), (ri * 0.8, z + 2.5), (0, z + 2.6)], M['glass'],
                    T, 64, sharp=None))
    obs.append(turn('lens-front', [(0, z + 4.25), (ri * 0.6, z + 4.12), (ri - 0.05, z + 3.85), (ri - 0.05, z + 3.55),
                                   (0, z + 3.55)], M['coat'], T, 128, sharp=None))
    # ── the two small cameras and the light sensor ──
    for nm, (ox, oy) in (('cam-a', OPT_A), ('cam-b', OPT_B)):
        T = Matrix.Translation((ox, oy, 0))
        r = OPT_R
        obs.append(turn(nm + '-bezel', [(0, z), (r, z), (r, z + 0.3), (r - 0.3, z + 0.4), (r - 0.3, z + 1.55),
                                        (r - 0.6, z + 1.85), (r - 1.3, z + 1.85), (r - 1.3, z + 1.1), (0, z + 1.1)],
                        M['lensblk'], T, 96))
        obs.append(turn(nm + '-edge', [(r - 0.3, z + 1.55), (r - 0.6, z + 1.85)], M['bright'], T, 96))
        obs.append(turn(nm + '-ring', [(r - 1.3, z + 1.1), (r - 1.3, z + 1.45), (r - 1.6, z + 1.45), (r - 1.6, z + 1.0)],
                        M['lensblk'], T, 96))
        obs.append(turn(nm + '-inner', [(r - 1.6, z + 1.0), (r - 2.0, z + 0.9), (0, z + 0.9)], M['inner'], T, 48))
        obs.append(turn(nm + '-glass', [(0, z + 1.55), (1.2, z + 1.5), (r - 1.65, z + 1.3), (r - 1.65, z + 1.1),
                                        (0, z + 1.1)], M['coat'], T, 64, sharp=None))
    T = Matrix.Translation((SENSOR[0], SENSOR[1], 0))
    obs.append(turn('sensor-ring', [(0, z), (1.25, z), (1.25, z + 0.45), (1.1, z + 0.55), (0.75, z + 0.55), (0.75, z + 0.3),
                                    (0, z + 0.3)], M['lensblk'], T, 48))
    obs.append(turn('sensor-edge', [(1.25, z + 0.45), (1.1, z + 0.55)], M['bright'], T, 48))
    obs.append(turn('sensor-window', [(0, z + 0.48), (0.75, z + 0.44), (0.75, z + 0.32), (0, z + 0.32)], M['tint'], T, 32,
                    sharp=None))
    # ── the tilt shaft's two ends: the encoder on the left, the collar into the arm's bearing on the right ──
    L = axis_frame((-(FW - 0.7), 0, 0), (-1, 0, 0))
    obs.append(turn('encoder', [(0, 0), (3.2, 0), (3.2, 0.9), (6.6, 0.9), (6.8, 1.1), (6.8, 2.1), (6.6, 2.3), (5.0, 2.3),
                                (5.0, 2.9), (6.9, 2.9), (7.1, 3.1), (7.1, 4.3), (6.9, 4.5), (5.6, 4.5), (5.6, 5.7),
                                (5.3, 6.0), (1.6, 6.0), (1.6, 6.9), (1.4, 7.1), (0, 7.1)], M['drum'], L, 96))
    obs.append(turn('encoder-edge', [(6.8, 1.1), (6.8, 2.1)], M['bright'], L, 96))
    Rr = axis_frame((FW - 0.7, 0, 0), (1, 0, 0))
    L_ = DRUM_X[0] - FW + 0.7 + 0.1
    obs.append(turn('tilt-collar', [(0, 0), (3.9, 0), (3.9, 1.2), (3.5, 1.4), (3.5, 2.2), (3.9, 2.4), (3.9, 2.8), (2.2, 2.8),
                                    (2.2, L_ - 1.8), (3.2, L_ - 1.6), (3.2, L_ - 0.5), (2.2, L_ - 0.3), (2.2, L_), (0, L_)],
                    M['drum'], Rr, 64))
    return obs


def yoke6(M):
    """the arm with the bearing drum round its top (the tilt gearmotor in the drum's outer half), its foot turned in under
    the camera to the pan axis, and the pan gearmotor riding on the foot (all of it pans together)"""
    obs = []
    x0, x1 = ARM_X; f0, f1 = FOOT_Y
    # down the arm, in along the foot, round its end at the pan axis, back along its top and up the arm's inner side
    foot_end = [(0.0 + 4.2 * math.cos(a), (f0 + f1) / 2 + 1.5 * math.sin(a)) for a in np.linspace(-math.pi / 2, -3 * math.pi / 2, 9)]
    arm = [(x1, 0.0), (x1, -16.5), (x1 - 4.5, f0), (0.0, f0)] + foot_end[1:-1] + [(0.0, f1), (x0 - 2.3, f1),
                                                                                   (x0, -16.0), (x0, 0.0)]
    A = np.array(arm)
    area = 0.5 * np.sum(A[:, 0] * np.roll(A[:, 1], -1) - np.roll(A[:, 0], -1) * A[:, 1])
    if area < 0: A = A[::-1]
    obs.append(prism('yoke-arm', A, -4.0, 4.0, M['yoke6'], None, bevel=0.45))
    # the foot's pan bearing: a boss round the hub under the foot
    Ry = Matrix.Rotation(math.radians(-90), 4, 'X')            # local z -> up (y)
    obs.append(turn('foot-boss', [(3.4, f0 - 1.6), (5.2, f0 - 1.6), (5.4, f0 - 1.4), (5.4, f0 + 0.1), (3.4, f0 + 0.1)],
                    M['yoke6'], Ry, 64, closed=True))
    # the drum round the arm's top: the tilt bearing (inner half) and the tilt gearmotor (outer half)
    D = axis_frame((DRUM_X[0], 0, 0), (1, 0, 0))
    Lx = DRUM_X[1] - DRUM_X[0]; R = DRUM_R
    obs.append(turn('tilt-drum', [(2.3, 0), (R - 0.4, 0), (R, 0.4), (R, 2.3), (R - 0.35, 2.6), (R - 0.35, 2.9), (R, 3.2),
                                  (R, Lx - 0.5), (R - 0.5, Lx), (0, Lx)], M['drum'], D, 128))
    obs.append(turn('tilt-bearing', [(2.25, -0.02), (3.6, -0.02), (3.6, 0.3), (2.25, 0.3)], M['steel'], D, 64, closed=True))
    C = axis_frame((DRUM_X[1], 0, 0), (1, 0, 0))
    obs.append(turn('tilt-cap', [(0, 0), (4.2, 0), (4.2, 0.6), (3.9, 0.9), (0, 0.9)], M['cap'], C, 64))
    for a in (40, 160, 280):
        q = C @ Vector(((R - 1.4) * math.cos(math.radians(a)), (R - 1.4) * math.sin(math.radians(a)), 0.0))
        obs += screw6('drum-screw', tuple(q), (1, 0, 0), M, 1.3, cross=False)
    # the pan gearmotor on the foot: its can under the foot (into the dark), its pinion up through it on the gear's level
    mobs, mlen = P5.gearmotor(M, 'pan', 2.6, 4.2, 2.8)
    mw = Matrix.Translation((PINION[0], f0, PINION[1])) @ Matrix.Rotation(math.radians(90), 4, 'X')
    for o in mobs: o.matrix_world = mw @ o.matrix_world
    obs += mobs
    Gp = gear_loop(18, 2.75, 0.3)
    T = Matrix.Translation((PINION[0], 0, PINION[1])) @ Ry
    obs.append(prism('pinion', Gp, GEAR_Y[0] + 0.05, GEAR_Y[1] - 0.05, M['gear'], T))
    obs.append(turn('pinion-shaft', [(0, f1), (0.7, f1), (0.7, GEAR_Y[1] + 0.4), (0.5, GEAR_Y[1] + 0.6), (0, GEAR_Y[1] + 0.6)],
                    M['steel'], T, 24))
    for xs in (PINION[0] - 3.4, PINION[0] + 3.4):
        obs += screw6('motor-screw', (xs, f1, 0.0), (0, 1, 0), M, 1.2, cross=False)
    return obs, mlen


def base6(M, floor_y=-40.0):
    """the fixed part: the hub (the pan axis) up from the socket's floor on a flange screwed to it, the pan gear fixed on
    the hub's top"""
    obs = []
    Ry = Matrix.Rotation(math.radians(-90), 4, 'X')
    f0 = floor_y + 0.03; f1 = f0 + 1.1
    obs.append(turn('pan-base', [(2.4, f0), (6.6, f0), (6.6, f1 - 0.3), (6.3, f1), (3.4, f1), (3.4, f1 + 0.01), (2.4, f1 + 0.01)],
                    M['yoke6'], Ry, 96, closed=True))
    obs.append(turn('pan-hub', [(2.4, f1), (3.4, f1), (3.4, GEAR_Y[0]), (2.4, GEAR_Y[0])], M['drum'], Ry, 64,
                    closed=True))
    for a in (90, 210, 330):
        obs += screw6('base-screw', (5.0 * math.cos(math.radians(a)), f1, 5.0 * math.sin(math.radians(a))), (0, 1, 0), M,
                      1.1, cross=False)
    G = gear_loop(96, GEAR_R, 0.24)
    obs.append(ring_prism('pan-gear', G, circle(3.0, len(G)), GEAR_Y[0], GEAR_Y[1], M['gear'], Ry))
    for a in (30, 150, 270):
        obs += screw6('gear-screw', (6.0 * math.cos(math.radians(a)), GEAR_Y[1], 6.0 * math.sin(math.radians(a))),
                      (0, 1, 0), M, 1.2, cross=False)
    obs.append(turn('hub-hole', [(0, 0.005), (2.4, 0.005), (2.4, -0.4), (0, -0.4)], M['void'],
                    Matrix.Translation((0, GEAR_Y[1], 0)) @ Ry, 32))
    return obs


def module6(M, floor_y=-40.0):
    """the module; returns the empties to pose (base: place it, pan: rotation about its y, head: tilt about x) and the
    cables laid for a pose"""
    eb = P5.empty('base6'); ep = P5.empty('pan6', eb); eh = P5.empty('head6', ep)
    P5.parent_all(camera_box(M), eh)
    yobs, mlen = yoke6(M); P5.parent_all(yobs, ep)
    P5.parent_all(base6(M, floor_y), eb)

    def cables(pan, tilt):
        out = []
        Ry_ = np.array(Matrix.Rotation(pan, 3, 'Y')); Rx_ = np.array(Matrix.Rotation(tilt, 3, 'X'))
        head = lambda p: Ry_ @ (Rx_ @ np.asarray(p, float))
        yk = lambda p: Ry_ @ np.asarray(p, float)
        # the flex: out of the electronics housing's back, down behind the body, into the hub's bore
        c0 = head((-2.0, YC + 6.0, -20.0)); c1 = head((-2.0, YC + 2.0, -27.0))
        h0 = np.array([0.0, GEAR_Y[1] - 0.2, 0.0]); h1 = np.array([0.0, GEAR_Y[1] + 4.0, -4.0])
        out.append(ribbon('flex', bezier(c0, c1, h1 + np.array([0, 0, -10.0]), h0, 36), 4.0, 0.12, M['ffc'],
                          up0=tuple(head((1.0, 0, 0)))))
        # the tilt motor's pair: from the drum's cap, back and down behind the arm into the dark
        e0 = yk((DRUM_X[1] + 0.95, 1.5, 0.0)); e1 = yk((DRUM_X[1] + 3.0, 0.5, -2.0))
        e3 = yk((ARM_X[1] - 1.0, FOOT_Y[0] - 6.0, -14.0)); e2 = e3 + yk((3.0, 8.0, 2.0))
        pth = bezier(e0, e1, e2, e3, 24)
        for k, m in enumerate((M['cable'], M['cable2'])):
            out.append(tube('tilt-wire', pth + np.array([0, 0.45 * k, 0]), 0.22, m, n=8))
        # the pan motor's pair, from its can under the foot, back into the dark
        m0 = np.array(yk((PINION[0], FOOT_Y[0] - mlen - 0.9, PINION[1])))
        pth = bezier(m0, m0 + yk((0, -2.0, 0)), m0 + yk((0, -4.0, -6.0)), m0 + yk((-2.0, -5.0, -20.0)), 20)
        for k, m in enumerate((M['cable'], M['cable2'])):
            out.append(tube('pan-wire', pth + yk((0.45 * k, 0, 0)), 0.22, m, n=8))
        return out
    return eb, ep, eh, cables
