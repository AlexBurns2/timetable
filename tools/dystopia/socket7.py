"""Dystopia, Home round 7: the socket behind the opening (socket6.py's, with more in it). scene7.py imports it.

Module frame and units as socket6.py. What round 7 adds, and why:
  casting   the pocket is a casting painted mid-dark grey now, not near-black: the window's light that gets in shows its
            walls and the mounts at the page's size, darker the further back and the further from the window it goes
  seal      the ledge the plates' open edges stand on is a dark rubber seal (where two plates meet at the opening, a
            corner of it shows between them)
  ribs      the back wall's stiffening ribs, cast with it: a frame of ribs where the wall carries a load (the bracket's
            dampers, the board's bosses above), each meeting a wall or another rib
  board     the interface board on the roof gains a second, two-pin connector at its left end: the park lock's pair
  lock pair the park lock solenoid's two wires (it rides on the yoke, so they leave it in a loose loop), up to a clip on
            the roof and along it into that connector
"""
import math, os
import numpy as np
from mathutils import Vector, Matrix
import parts5 as P5
import parts6 as P6
import socket6 as S6
from socket6 import (BACK_Z, FLOOR_Y, ROOF_Y, BOX_X, BOX_R, C_BOX, rim_ring, housing, cast_bvh, hit, grommet, clip,
                     spline, clash_test, world_tris, SAMPLES)
from parts5 import nrm, frame, turn, prism, tube

# the ribs (x0, y0, x1, y1 on the back wall): two uprights from the roof down to the level of the bracket's upper mounts,
# and from there out to the side walls either side of the bracket; one more across the upper left, where the wall shows
# most (scene7.py vis maps what shows through the opening)
# the casting's paint (round 6: 0.035, part metal, which read as a black hole round the camera); SOCKET_ALBEDO and
# SOCKET_METAL override them for tests
SOCKET_ALBEDO = float(os.environ.get('SOCKET_ALBEDO', '0.30'))
SOCKET_METAL = float(os.environ.get('SOCKET_METAL', '0.0'))
RIBS = [(-14.0, -13.0, -14.0, 22.6), (12.0, -13.0, 12.0, 22.6), (-9.4, -13.0, -28.9, -13.0), (9.4, -13.0, 33.4, -13.0),
        (-14.0, 17.0, -28.9, 17.0)]


def materials(M, principled, textured=None):
    S6.materials(M, principled, textured)
    # cast and painted a mid-dark grey: what of the window's light gets in shows its walls and the mounts on them
    M['socket'] = principled('socket7', SOCKET_ALBEDO, SOCKET_METAL, 0.6, spec=0.3)
    if textured is not None: M['socket'] = textured(M['socket'], scale=7.0, bump=0.04, rough_var=0.08, grime=0.35)
    M['pcb'] = principled('pcb', 0.07, 0.0, 0.42, spec=0.5)
    return M


def gasket(ob, W, k, M, reach=2.0):
    """the housing's front flange, where the plates' open edges stand: a dark rubber seal (faces within reach mm of the
    ledge's ring W). Where two plates meet at the opening their walls leave a gap at the corner, and the flange shows
    there: the light-grey casting read as a stray wedge; the seal is dark, as round 6's whole socket was"""
    import bpy
    from mathutils.kdtree import KDTree
    M['gasket'] = M.get('gasket') or P5.principled('gasket', 0.035, 0.0, 0.75, spec=0.25)
    ob.data.materials.append(M['gasket'])
    kd = KDTree(len(W))
    for i, w in enumerate(W): kd.insert(Vector(tuple(map(float, w))), i)
    kd.balance()
    mw = np.array(ob.matrix_world)
    n = 0
    for poly in ob.data.polygons:
        c = Vector(tuple(map(float, np.array(poly.center[:]))))
        _, _, d = kd.find(c)
        if d < reach * k:
            poly.material_index = 1; n += 1
    return n


def ribs(M, segs, w=1.1, h=1.7):
    """ribs on the back wall: each a bar with round ends between two points (x, y) on the wall, standing h proud of it
    (from 0.3 inside it), w wide, its edges soft"""
    obs = []
    for (x0, y0, x1, y1) in segs:
        P = P6.rrect(0.5 * math.hypot(x1 - x0, y1 - y0) + w / 2, w / 2, w / 2 - 0.02)
        a = math.atan2(y1 - y0, x1 - x0)
        mw = Matrix.Translation(((x0 + x1) / 2, (y0 + y1) / 2, 0)) @ Matrix.Rotation(a, 4, 'Z')
        obs.append(prism('socket-rib', P, BACK_Z - 0.3, BACK_Z + h, M['socket'], mw, bevel=0.3))
    return obs


def board7(tree, M, cx=4.0, cz=-9.0, w=15.0, dpt=11.0, k=1.15):
    """socket6.board, and a two-pin connector at the board's left end for the park lock's pair"""
    obs, brd = S6.board(tree, M, cx=cx, cz=cz, w=w, dpt=dpt, k=k)
    n, ex, ez, roof = brd['n'], brd['ex'], brd['ez'], brd['roof']
    Fr = frame(roof, ex, ez, n)
    boss_h = 2.2 * k; pcb_t = 1.0 * k
    Fu = Fr @ Matrix.Translation((0, 0, boss_h + 0.01 + pcb_t))
    jx, jz = (-w / 2 + 1.5 * k, -0.3 * k)
    obs.append(prism('board-jst2', P6.rrect(1.1 * k, 1.5 * k, 0.15 * k, cx=jx, cy=jz), 0.0, 1.9 * k, M['conn'], Fu,
                     bevel=0.05))
    brd['jst2'] = np.array(Fu @ Vector((jx - 1.1 * k, jz, 1.0 * k)))         # the pair goes in from the left
    brd['Fu'] = Fu
    return obs, brd


def cables7(M, brd, k, roof_tree, lid_top, terms):
    """socket6's cables, and the park lock's pair: from the solenoid's terminals (terms: two points, module frame) up in
    a loose loop to a clip on the roof, along the roof into the board's left connector"""
    obs = S6.cables(M, brd, k, roof_tree, lid_top)
    j = brd['jst2']; ex = brd['ex']
    rp = 0.2
    roof_c, roof_n = hit(roof_tree, (-11.0, 10.0, -5.5), (0, 1, 0))
    nd = roof_n if roof_n[1] < 0 else -roof_n
    al = np.array([j[0] - roof_c[0], 0.0, j[2] - roof_c[2]]); al = nrm(al - nd * (al @ nd))
    qc = roof_c + nd * (0.45 + 0.3)
    t0 = np.mean(terms, 0)
    side = nrm(np.cross(al, nd))
    if side @ (terms[1] - terms[0]) < 0: side = -side             # each wire keeps its side: they never cross
    P = [t0 + np.array([0, 0.25, 0]), t0 + np.array([0.1, 1.6, -0.4]), t0 + np.array([1.2, 3.6, -2.0]),
         qc - al * 3.2 + nd * 0.6, qc - al * 1.2, qc, qc + al * 1.2, j - ex * 2.2 + nd * 0.1, j - ex * 0.9, j + ex * 0.3]
    path = spline(P, 12)
    # side by side across the path all the way (its own side vector, square to it), apart at the terminals' spacing
    # where they leave the solenoid, closing to touching-distance over the first tenth
    _, sv = P5.frames_along(path, nrm(terms[1] - terms[0]))
    sv = np.asarray(sv)
    u = np.linspace(0, 1, len(path))[:, None]
    half = 0.5 * np.linalg.norm(terms[1] - terms[0])
    sep = half + (rp * 1.15 - half) * np.clip(u / 0.1, 0, 1)
    for i, m in enumerate((M['cable'], M['cable2'])):
        s_ = (2 * i - 1)
        off = sv * sep * s_
        off[0] = terms[i] - t0                                     # (exactly on its terminal)
        obs.append(tube('lock-wire', path + off, rp, m, up0=(0, 1, 0), n=8))
    obs += clip(M, roof_c, al, nd, k, 0.45)
    return obs
