"""Dystopia, Home round 7: scene6.py with the camera's mounting made whole (parts7.py: a U yoke, the tilt park lock with
its solenoid, the pan hub's bracket on rubber mounts on the back wall), a fuller socket (socket7.py: a lighter casting
with ribs, the lock's pair to the board), and the metal plates marked (engraved part and serial numbers, a maker's
mark, an inspection stamp, a data-matrix tag) with an access cover on the lower plate. See README.md, round 7.

  "C:/Program Files/Blender Foundation/Blender 4.2/blender.exe" -b --factory-startup --disable-autoexec \\
      -P tools/dystopia/scene7.py -- <mode> <face5.npz> <out dir> <samples> <plan6b.json> [box] [hide]

modes
  aux, s0   as scene5.py, on the nose-fitted head (render them again for round 6; copy round 5's expo.json beside them)
  clash     builds everything and runs the intersection test (BVH overlap of every near pair of groups: plates, socket,
            board, cables, module, fixings, the dark substructure; her head where it is not cut away; the module's own
            parts against each other, which must all be designed joints), then stops; CLASH_DETAIL=1 lists triangles
  dims      the clash test, then the module's, rim's and plates' sizes
  wb        a quick solid render of the right side, for checking the build
  preview   the right side in Cycles at 40%
  zoom      a box of the photo at full size (box = "x0,y0,x1,y1"; hide = object name prefixes to leave out, comma
            separated)
  s1        the band with everything (s1.exr) and the mask (mask.exr: red her skin, blue the skin plates, green the rest),
            with seams7.json (the seams' curves for comp7.py) and the clash test's summary
  vis       what of the back wall shows through the opening (a map, for placing the ribs), then stops

Units are mm; the camera at the origin looking down -z, as scene5.py."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
import layout5 as L

argv = sys.argv[sys.argv.index('--') + 1:]
MODE, FACE, OUT = argv[0], argv[1], os.path.abspath(argv[2])
SAMPLES = int(argv[3]) if len(argv) > 3 else 256
PLAN_PATH = argv[4]
os.makedirs(OUT, exist_ok=True)
BX0, BY0, BX1, BY1 = L.BAND
RNG = np.random.default_rng(5)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system = 'NONE'

# ── render settings ──
sc.render.engine = 'CYCLES'
try:
    sc.cycles.device = 'GPU'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
    for d in prefs.devices: d.use = True
except Exception:
    sc.cycles.device = 'CPU'
sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 10; sc.cycles.glossy_bounces = 6; sc.cycles.transmission_bounces = 10
sc.cycles.diffuse_bounces = 5; sc.cycles.transparent_max_bounces = 16
sc.cycles.sample_clamp_indirect = 8.0; sc.cycles.blur_glossy = 0.6; sc.cycles.caustics_reflective = False
sc.cycles.caustics_refractive = False
sc.cycles.seed = 3
sc.view_settings.view_transform = 'Standard'
sc.render.image_settings.file_format = 'OPEN_EXR'
sc.render.image_settings.color_depth = '16'
sc.render.image_settings.color_mode = 'RGBA'
sc.render.image_settings.exr_codec = 'ZIP'
sc.render.film_transparent = True
sc.render.resolution_x, sc.render.resolution_y = L.W, L.H
sc.render.resolution_percentage = 100
sc.render.use_border = True; sc.render.use_crop_to_border = True
sc.render.border_min_x, sc.render.border_max_x = BX0 / L.W, BX1 / L.W
sc.render.border_min_y, sc.render.border_max_y = 1 - BY1 / L.H, 1 - BY0 / L.H

# ── the camera ──
cam = bpy.data.cameras.new('cam'); cam.sensor_fit = 'VERTICAL'; cam.sensor_height = 36.0; cam.sensor_width = 36.0 * L.W / L.H
cam.lens = L.FOCAL_MM; cam.clip_start = 5.0; cam.clip_end = 20000.0
co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co); sc.camera = co

# ── the head ──
D = np.load(FACE)
HV, HF = D['head_v'], D['head_f']
import nosefit6 as NF
HV = NF.fit_nose(HV, HF, L)          # the flank of the mesh's nose brought in to her nose's outline in the photo


def project(p):
    return np.asarray(L.project(np.asarray(p, float)))


def vertex_normals(v, f):
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    vn = np.zeros_like(v)
    for k in range(3): np.add.at(vn, f[:, k], fn)
    return vn / np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-9)


HN = vertex_normals(HV, HF)
BVH = BVHTree.FromPolygons([tuple(p) for p in HV], [tuple(t) for t in HF])


def surf(u, v):
    """photo pixel -> (point, smooth normal) on the head, or None"""
    d = Vector(L.ray(u, v)).normalized()
    loc, nor, idx, dist = BVH.ray_cast(Vector((0, 0, 0)), d, 5000.0)
    if loc is None: return None
    t = HF[idx]; a, b, c = (Vector(HV[i]) for i in t)
    w = np.array(bary(Vector(loc), a, b, c))
    n = Vector((HN[t] * w[:, None]).sum(0)).normalized()
    return np.array(loc), np.array(n)


def head_normals(D):
    """her head's smooth normal where each ray direction first meets it (nan where it misses)"""
    out = np.full((len(D), 3), np.nan)
    for i, d in enumerate(D):
        loc, nor, idx, dist = BVH.ray_cast(Vector((0, 0, 0)), Vector(tuple(map(float, d))), 5000.0)
        if loc is None: continue
        t = HF[idx]; w = np.array(bary(Vector(loc), *(Vector(HV[j]) for j in t)))
        out[i] = nrm((HN[t] * w[:, None]).sum(0))
    return out


def bary(p, a, b, c):
    v0, v1, v2 = b - a, c - a, p - a
    d00, d01, d11, d20, d21 = v0.dot(v0), v0.dot(v1), v1.dot(v1), v2.dot(v0), v2.dot(v1)
    den = d00 * d11 - d01 * d01
    v = (d11 * d20 - d01 * d21) / den; w = (d00 * d21 - d01 * d20) / den
    return (1 - v - w, v, w)


def nrm(v):
    v = np.asarray(v, float); return v / np.linalg.norm(v, axis=-1, keepdims=True)


# ── materials ──
def principled(name, base, metal=0.0, rough=0.5, spec=0.5, aniso=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (base, base, base, 1) if not isinstance(base, tuple) else base
    b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = spec
    if aniso: b.inputs['Anisotropic'].default_value = aniso
    m['cls'] = 'part'
    return m


def skin_material(name, hole=None):
    """her skin for s0/s1: plain white diffuse (comp5.py keeps the photo's own pixels and only takes the change in light);
    with a hole image the socket's opening is cut out of it (alpha 0), seen from the camera"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; l = nt.links
    for x in list(n): n.remove(x)
    out = n.new('ShaderNodeOutputMaterial'); df = n.new('ShaderNodeBsdfDiffuse')
    df.inputs['Color'].default_value = (0.5, 0.5, 0.5, 1); df.inputs['Roughness'].default_value = 0.0
    if hole is None:
        l.new(df.outputs[0], out.inputs['Surface'])
    else:
        uv = n.new('ShaderNodeUVMap'); uv.uv_map = 'proj'
        tx = n.new('ShaderNodeTexImage'); tx.image = hole; tx.interpolation = 'Closest'; tx.extension = 'CLIP'
        tx.image.colorspace_settings.name = 'Non-Color'
        l.new(uv.outputs[0], tx.inputs[0])
        tr = n.new('ShaderNodeBsdfTransparent'); mx = n.new('ShaderNodeMixShader')
        l.new(tx.outputs['Color'], mx.inputs[0]); l.new(df.outputs[0], mx.inputs[1]); l.new(tr.outputs[0], mx.inputs[2])
        l.new(mx.outputs[0], out.inputs['Surface'])
    m['cls'] = 'skin'
    return m


def mk(name, V, F, m, smooth=True, sharp=35.0, mw=None, mats=None, fmat=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, p)) for p in V], [], [tuple(map(int, f)) for f in F]); me.update()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    for mm in (mats or [m]): ob.data.materials.append(mm)
    if fmat is not None:
        me.polygons.foreach_set('material_index', np.asarray(fmat, np.int32))
    if smooth:
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
        if sharp:
            try: me.set_sharp_from_angle(angle=math.radians(sharp))
            except Exception: pass
    if mw is not None: ob.matrix_world = mw
    me.update()
    return ob


def proj_uv(ob, pts=None):
    """a UV layer 'proj' holding each vertex's photo position within the band (pts: the positions to project, if not the
    mesh's own, e.g. a hatch's closed position)"""
    me = ob.data
    if pts is None: pts = np.array([ob.matrix_world @ v.co for v in me.vertices])
    px = project(pts)
    uvv = np.stack([(px[:, 0] - BX0) / (BX1 - BX0), 1 - (px[:, 1] - BY0) / (BY1 - BY0)], 1)
    lay = me.uv_layers.new(name='proj')
    li = np.zeros(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', li)
    lay.data.foreach_set('uv', uvv[li].ravel().astype(np.float32))


def polygon_mask(poly, w, h, x0=0, y0=0):
    """even-odd fill of a pixel polygon over a w x h grid whose top left is (x0, y0) (pixel centres)"""
    ys, xs = np.mgrid[0:h, 0:w]; xs = xs + x0 + 0.5; ys = ys + y0 + 0.5
    inside = np.zeros((h, w), bool)
    P = np.asarray(poly, float)
    for i in range(len(P)):
        (x1, y1), (x2, y2) = P[i], P[(i + 1) % len(P)]
        if y1 == y2: continue
        c = ((y1 <= ys) & (ys < y2)) | ((y2 <= ys) & (ys < y1))
        xi = x1 + (ys - y1) * (x2 - x1) / (y2 - y1)
        inside ^= c & (xs < xi)
    return inside


def image_from(name, arr):
    """a float image (rows top to bottom) as a Blender image"""
    h, w = arr.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=True, float_buffer=True)
    rgba = np.zeros((h, w, 4), np.float32)
    a = arr if arr.ndim == 3 else np.repeat(arr[..., None], 3, 2)
    rgba[..., :3] = a[..., :3]; rgba[..., 3] = 1
    im.pixels.foreach_set(rgba[::-1].ravel())
    im.pack()
    return im


# ── light: the window and the room ──
FACE_C = np.array(HV[np.argmax(HV[:, 2])])           # about the nose tip
LIGHT = nrm(L.LIGHT3)
ld = bpy.data.lights.new('window', 'AREA'); ld.shape = 'RECTANGLE'; ld.size = 700.0; ld.size_y = 500.0
ld.energy = 1.9e7
lo = bpy.data.objects.new('window', ld); sc.collection.objects.link(lo)
lo.location = Vector(FACE_C + LIGHT * 1400.0)
lo.rotation_euler = Vector(tuple(-LIGHT)).to_track_quat('-Z', 'Y').to_euler()
world = bpy.data.worlds.new('room'); sc.world = world; world.use_nodes = True
wn = world.node_tree.nodes; wl = world.node_tree.links
bg = wn['Background']; bg.inputs['Color'].default_value = (1, 1, 1, 1)
tc = wn.new('ShaderNodeTexCoord'); sep = wn.new('ShaderNodeSeparateXYZ'); wl.new(tc.outputs['Generated'], sep.inputs[0])
mr = wn.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -1.0; mr.inputs['From Max'].default_value = 1.0
mr.inputs['To Min'].default_value = 0.06; mr.inputs['To Max'].default_value = 0.32
wl.new(sep.outputs['Y'], mr.inputs['Value']); wl.new(mr.outputs['Result'], bg.inputs['Strength'])


def head_object(m):
    ob = mk('head', HV, HF, m, sharp=None)
    proj_uv(ob)
    return ob


def eye_objects(m, which='LR'):
    obs = []
    for s in which:
        obs.append(mk('eye' + s, D['eye%s_v' % s], D['eye%s_f' % s], m, sharp=None))
    return obs


def render(path):
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print('written', path)


# ═══════════════════════════════ aux and s0 ═══════════════════════════════
if MODE == 'aux':
    # emission of the camera-space position, then of the normal; one pass each, no denoising
    def emit(name, socket):
        m = bpy.data.materials.new(name); m.use_nodes = True
        n = m.node_tree.nodes; l = m.node_tree.links
        for x in list(n): n.remove(x)
        out = n.new('ShaderNodeOutputMaterial'); em = n.new('ShaderNodeEmission'); g = n.new('ShaderNodeNewGeometry')
        l.new(g.outputs[socket], em.inputs['Color']); l.new(em.outputs[0], out.inputs['Surface'])
        return m
    sc.cycles.samples = 4; sc.cycles.use_denoising = False; sc.render.filter_size = 0.6
    sc.world = None
    mp = emit('pos', 'Position'); mn = emit('nor', 'Normal')
    head = head_object(mp); eyes = eye_objects(mp)
    render(os.path.join(OUT, 'aux-pos.exr'))
    for ob in [head] + eyes: ob.data.materials[0] = mn
    render(os.path.join(OUT, 'aux-nor.exr'))
    raise SystemExit

if MODE == 'clay':
    # the fitted head as clay through the photo's own camera, the whole frame at a quarter size, for checking the fit;
    # plus its camera-space position and which pixels are eyeball (for the outline overlay)
    sc.render.use_border = False; sc.render.resolution_percentage = 25
    sc.cycles.samples = SAMPLES
    m = skin_material('clay'); m.node_tree.nodes['Diffuse BSDF'].inputs['Color'].default_value = (0.6, 0.6, 0.6, 1)
    head = head_object(m); eyes = eye_objects(m)
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_depth = '8'
    sc.render.film_transparent = False
    render(os.path.join(OUT, 'clay.png'))
    sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '32'
    sc.render.film_transparent = True; sc.world = None; sc.cycles.samples = 4; sc.cycles.use_denoising = False
    sc.render.filter_size = 0.6
    def emit(name, col=None, socket=None):
        mm = bpy.data.materials.new(name); mm.use_nodes = True
        n = mm.node_tree.nodes; l = mm.node_tree.links
        for x_ in list(n): n.remove(x_)
        out = n.new('ShaderNodeOutputMaterial'); em = n.new('ShaderNodeEmission')
        if socket: g = n.new('ShaderNodeNewGeometry'); l.new(g.outputs[socket], em.inputs['Color'])
        else: em.inputs['Color'].default_value = col
        l.new(em.outputs[0], out.inputs['Surface']); return mm
    mp = emit('pos', socket='Position')
    for ob in [head] + eyes: ob.data.materials[0] = mp
    render(os.path.join(OUT, 'clay-pos.exr'))
    head.data.materials[0] = emit('h', (1, 0, 0, 1)); me_ = emit('e', (0, 1, 0, 1))
    for ob in eyes: ob.data.materials[0] = me_
    render(os.path.join(OUT, 'clay-id.exr'))
    raise SystemExit

if MODE == 's0':
    m = skin_material('skin')
    head_object(m); eye_objects(m)
    render(os.path.join(OUT, 's0.exr'))
    raise SystemExit






# ═══════════════════════════════ round 6: the plates, the opening, the camera ═══════════════════════════════
import json
import parts5 as P5
import socket6 as S6
import parts6 as P6
import socket7 as S7
import parts7 as P7


def densify(loop, step):
    """a closed loop with every side cut into pieces no longer than step, its corners kept"""
    out = []
    for i in range(len(loop)):
        a, b = loop[i], loop[(i + 1) % len(loop)]
        k = max(int(np.ceil(np.linalg.norm(b - a) / step)), 1)
        for j in range(k): out.append(a + (b - a) * j / k)
    return np.array(out)


def inside_poly(pts, poly):
    pts = np.asarray(pts, float); Q = np.asarray(poly, float)
    x, y = pts[:, 0], pts[:, 1]; ins = np.zeros(len(pts), bool)
    for i in range(len(Q)):
        (x1, y1), (x2, y2) = Q[i], Q[(i + 1) % len(Q)]
        if y1 == y2: continue
        c = ((y1 <= y) & (y < y2)) | ((y2 <= y) & (y < y1))
        ins ^= c & (x < x1 + (y - y1) * (x2 - x1) / (y2 - y1))
    return ins


def area2(Q):
    Q = np.asarray(Q, float)
    return 0.5 * np.sum(Q[:, 0] * np.roll(Q[:, 1], -1) - np.roll(Q[:, 0], -1) * Q[:, 1])
PLAN = json.load(open(PLAN_PATH))
HAIR_X = PLAN['hairline_x']


def tri_fill(loop2, interior_step):
    """a counter-clockwise 2D loop filled with triangles, its own points kept as the boundary: (points, tris, boundary ids)"""
    B = np.asarray(loop2, float)
    lo, hi = B.min(0), B.max(0)
    gx, gy = np.meshgrid(np.arange(lo[0], hi[0], interior_step), np.arange(lo[1], hi[1], interior_step * 0.866))
    gx = gx + (np.arange(gx.shape[0])[:, None] % 2) * interior_step / 2
    G = np.stack([gx.ravel(), gy.ravel()], 1); G = G[inside_poly(G, B)]
    if len(G):
        dmin = np.min(np.linalg.norm(G[:, None, :] - B[None, :, :], axis=2), axis=1); G = G[dmin > interior_step * 0.5]
    V = [Vector((float(x), float(y))) for x, y in np.vstack([B, G])]
    vo, eo, fo, ov, oe, of = delaunay_2d_cdt(V, [], [list(range(len(B)))], 1, 1e-7)
    pts = np.array([(v.x, v.y) for v in vo])
    inv = {}
    for j, orig in enumerate(ov):
        for o in orig: inv[o] = j
    return pts, [tuple(f) for f in fo], [inv[i] for i in range(len(B))]


def fillet(poly, r_px=10.0, n=4):
    """round each corner of a pixel polygon a little (machined plates have small corner radii)"""
    P_ = np.asarray(poly, float); out = []
    for i in range(len(P_)):
        a, b, c = P_[i - 1], P_[i], P_[(i + 1) % len(P_)]
        u, v = nrm(a - b), nrm(c - b)
        la, lc = np.linalg.norm(a - b), np.linalg.norm(c - b)
        t = min(r_px, 0.4 * la, 0.4 * lc)
        p0, p1 = b + u * t, b + v * t
        for k in range(n + 1):
            s_ = k / n
            out.append((1 - s_) ** 2 * p0 + 2 * (1 - s_) * s_ * b + s_ * s_ * p1)
    return np.array(out)


def seg_param(poly):
    """which side of the (unfilleted) polygon each filleted point belongs to"""
    return None


def miter_offset(Q, d):
    """a closed counter-clockwise 2D loop, each point moved inwards by its own distance d[i] (mitred, clamped)"""
    Q = np.asarray(Q, float); n = len(Q)
    e1 = np.roll(Q, -1, 0) - Q; e0 = Q - np.roll(Q, 1, 0)
    n1 = nrm(np.stack([-e1[:, 1], e1[:, 0]], 1)); n0 = nrm(np.stack([-e0[:, 1], e0[:, 0]], 1))
    bis = n0 + n1; L_ = np.linalg.norm(bis, axis=1, keepdims=True)
    bis = np.where(L_ > 1e-6, bis / np.maximum(L_, 1e-6), n1)
    cosh = np.maximum((bis * n1).sum(1, keepdims=True), 0.45)
    return Q + bis * (np.asarray(d, float)[:, None] / cosh)


def offset_loop(Q, d):
    """a closed counter-clockwise 2D loop moved inwards by d (per point): each side moved by its own distance and the
    corners where the moved sides meet; where the inset is bigger than a corner's rounding, the moved corner would loop
    back on itself (a swallowtail: the folded slivers at the plates' corners): those points close up to one sharp
    corner. Keeps one point per input point"""
    Q = np.asarray(Q, float); n = len(Q)
    d = np.broadcast_to(np.asarray(d, float), (n,)).astype(float)
    E = np.roll(Q, -1, 0) - Q; T = E / np.maximum(np.linalg.norm(E, axis=1, keepdims=True), 1e-9)
    N = np.stack([-T[:, 1], T[:, 0]], 1)
    ds = 0.5 * (d + np.roll(d, -1))
    A = Q + N * ds[:, None]
    cr2 = lambda a, b: a[0] * b[1] - a[1] * b[0]

    def meet(a, b):
        c = cr2(T[a], T[b])
        if abs(c) < 0.03: return None
        return A[a] + T[a] * (cr2(A[b] - A[a], T[b]) / c)
    P = np.empty_like(Q)
    for i in range(n):
        j = (i - 1) % n
        x = meet(j, i)
        avg = Q[i] + 0.5 * (N[j] * ds[j] + N[i] * ds[i])
        P[i] = avg if x is None or np.linalg.norm(x - Q[i]) > 4.0 * max(ds[j], ds[i], 1e-6) else x
    for _ in range(n):
        F = np.roll(P, -1, 0) - P
        rev = (F * T).sum(1) < -1e-9
        if not rev.any() or rev.all(): break
        z = np.linalg.norm(F, axis=1) < 1e-9
        bad = rev | z
        i0 = int(np.nonzero(rev)[0][0])
        while bad[(i0 - 1) % n] and (i0 - 1) % n != int(np.nonzero(rev)[0][0]): i0 = (i0 - 1) % n
        i1 = i0
        while bad[(i1 + 1) % n] and (i1 + 1) % n != i0: i1 = (i1 + 1) % n
        a_, b_ = (i0 - 1) % n, (i1 + 1) % n
        x = meet(a_, b_)
        if x is None: x = 0.5 * (P[i0] + P[(i1 + 1) % n])
        k = i0
        while True:
            P[k] = x
            if k == (i1 + 1) % n: break
            k = (k + 1) % n
    return P


miter_offset = offset_loop


UNDER = 1.8                       # mm: the dark substructure under the plates, below her skin


LIP_BEV = 1.8                     # mm: the chamfer along a metal plate's edge at the opening


class Plate:
    """a plate on her head: its outline in photo pixels, laid on the fitted head (the rays through each pixel), flattened
    toward its best plane by `flat`, `stand` mm proud of her skin, with a rounded bevel `bev` mm wide round its top and a
    wall down into the substructure (deeper along the opening). Edges: per side of the outline, 'gap' (to a neighbour or her
    skin: the plate stops half a gap short), 'open' (the opening: no gap, a deep wall), 'hair' (runs on under her hair)"""

    def __init__(self, name, poly, kinds, kind='metal', flat=0.6, stand=0.6, bev=1.3, gap=0.4, thick=None):
        self.name, self.kind = name, kind
        poly = np.asarray(poly, float)
        # each corner rounded a little (a fillet of about 1 mm), each side cut into short pieces; every point keeps the kind
        # of the side it lies on
        # a corner that turns less than 50 degrees is a traced curve, not a corner (except on the opening, which keeps its
        # corners): it is rounded over most of its two sides
        # (the same way in both plates that share the seam), so the plan's polylines come out as the target's smooth curves
        n0 = len(poly); R_ = 24.0
        tcut = []
        for i in range(n0):
            a, b, c = poly[i - 1], poly[i], poly[(i + 1) % n0]
            turn = math.degrees(math.acos(np.clip(nrm(b - a) @ nrm(c - b), -1, 1)))
            f_, r_ = (0.47, 400.0) if turn < 50 and 'open' not in (kinds[i - 1], kinds[i]) else (0.3, R_)   # one corner radius
            tcut.append(min(r_, f_ * np.linalg.norm(a - b), f_ * np.linalg.norm(c - b)))
        pts, kk = [], []
        for i in range(n0):
            a, b, c = poly[i - 1], poly[i], poly[(i + 1) % n0]
            u_, v_ = nrm(a - b), nrm(c - b)
            p0, p1 = b + u_ * tcut[i], b + v_ * tcut[i]
            ns_ = max(4, int(2 * tcut[i] / 14.0))
            for k in range(ns_ + 1):
                s_ = k / ns_
                pts.append((1 - s_) ** 2 * p0 + 2 * (1 - s_) * s_ * b + s_ * s_ * p1)
                kk.append(kinds[i - 1] if s_ < 0.5 else kinds[i])
            q0 = p1; q1 = c - nrm(c - b) * tcut[(i + 1) % n0]
            m = max(int(np.ceil(np.linalg.norm(q1 - q0) / 14.0)), 1)
            for j in range(1, m):
                pts.append(q0 + (q1 - q0) * j / m); kk.append(kinds[i])
        pts = np.array(pts)
        self.px = pts
        self.raw, self.raw_kinds = poly, list(kinds)
        # rays onto the head
        hits = [surf(u, v) for u, v in pts]
        ok = [h is not None for h in hits]
        if not all(ok):
            miss = pts[~np.array(ok)]
            print('plate %s: %d of %d outline rays miss the head, e.g. %s' % (name, ok.count(False), len(ok),
                                                                          np.round(miss[::max(len(miss) // 6, 1)]).tolist()))
        X = np.array([h[0] for h in hits if h is not None])
        self.c = X.mean(0)
        _, _, vt = np.linalg.svd(X - self.c); n = vt[2]
        n = n if n @ (-self.c) > 0 else -n                       # toward the camera
        self.n = n
        e1 = nrm(np.array([1.0, 0, 0]) - n[0] * n); e2 = np.cross(n, e1)
        self.E = np.stack([e1, e2])
        # outline in the plate's plane: where each pixel's ray crosses the plane through c (so the outline, seen from the
        # camera, is the plan's)
        Q = []
        for u, v in pts:
            d = nrm(L.ray(u, v)); t = (self.c @ n) / (d @ n); Q.append(((t * d - self.c) @ e1, (t * d - self.c) @ e2))
        Q = np.array(Q)
        if area2(Q) < 0:
            Q = Q[::-1]; kk = kk[::-1]
            kk = kk[1:] + kk[:1]            # each point's side is the one that starts there
        self.kinds = kk
        # the plate's own pieces: bottom edge (half a gap in), the bevel's rings, the top's boundary
        k_arr = np.array(kk)
        # per point: the kinds of the two sides meeting there
        prev = np.roll(k_arr, 1)
        both = lambda *ks: np.isin(k_arr, ks) | np.isin(prev, ks)
        # each point's edge: 'open' (the socket: no gap, a deep wall; a thick hood on the forehead, a rolled lip on metal),
        # 'gap' or 'hair' (to a metal plate or under her hair: half a gap in, rounded), 'seam' (to her skin or another skin
        # plate: flush, comp6.py cuts the groove) and 'wrap' (round the far side of her nose: flush, nothing shows)
        op_ = both('open'); gp_ = both('gap', 'hair') & ~op_
        g = np.where(both('gap', 'hair'), gap / 2, np.where(both('seam'), 0.1, 0.0))
        self.g = g
        self.lip = op_ & (kind == 'metal')
        self.bev = np.where(op_, bev * (2.2 if thick == 'hood' else 1.0), np.where(gp_, bev, 0.12))
        self.bev = np.where(self.lip, LIP_BEV, self.bev)
        self.bev_open = LIP_BEV if kind == 'metal' else bev * (2.2 if thick == 'hood' else 1.0)
        self.bev_gap = bev
        self.wall = np.where(op_, 3.2, np.where(gp_, 2.2, 0.6))
        self.op, self.gp = op_, gp_
        Q0 = miter_offset(Q, g)
        self.Q0 = Q0
        self.flat, self.stand = flat, stand
        self.lin = None

    def rays(self, Qs):
        """plane points -> the camera rays through them, and how far along each her head is (nan where it misses)"""
        Pq = self.c + np.atleast_2d(Qs) @ self.E
        D_ = Pq / np.linalg.norm(Pq, axis=1, keepdims=True)
        th, nl = [], []
        for d in D_:
            loc, nor, idx, dist = BVH.ray_cast(Vector((0, 0, 0)), Vector(d), 5000.0)
            if loc is None:
                th.append(np.nan); nl.append(self.n); continue
            t = HF[idx]; a, b, c = (Vector(HV[i]) for i in t)
            w = np.array(bary(Vector(loc), a, b, c))
            th.append(dist); nl.append(nrm((HN[t] * w[:, None]).sum(0)))
        return D_, np.array(th), np.array(nl)

    @staticmethod
    def quad(Q_):
        return np.stack([np.ones(len(Q_)), Q_[:, 0], Q_[:, 1], Q_[:, 0] ** 2, Q_[:, 0] * Q_[:, 1], Q_[:, 1] ** 2], 1)

    def rbf(self, Qs):
        d2 = ((np.atleast_2d(Qs)[:, None, :] - self.ctr[None, :, :]) ** 2).sum(2)
        return np.exp(-0.5 * d2 / self.h ** 2)

    def field(self, Qs):
        """her head under the plate, as the along-ray distance at plane points Qs: the quadric through her face there plus
        her own shape on it as a smooth sum of bumps (every h mm; sheet metal follows her more loosely than her own skin),
        easing back to the quadric where the rays miss her or run past her temple to the far side of her head"""
        Qs = np.atleast_2d(Qs)
        tf = self.quad(Qs) @ self.lin
        return tf, tf + self.rbf(Qs) @ self.coef

    def heights(self, Qs):
        """along each ray: where the plate's (flattened) surface is, where her head is, and the ray's cosine to her"""
        Qs = np.atleast_2d(Qs)
        Pq = self.c + Qs @ self.E
        D_ = Pq / np.linalg.norm(Pq, axis=1, keepdims=True)
        if self.lin is None:
            _, th, nl0 = self.rays(Qs)
            # hits where her head turns almost edge-on to the camera are left out too: right at her outline at the temple
            # the near side falls away steeply, and a plate there would fold
            ok = ~np.isnan(th) & (np.abs((D_ * nl0).sum(1)) >= 0.3); keep = ok.copy()
            for _ in range(6):             # the quadric through her near side (hits 10 mm and more behind it are her far side)
                self.lin = np.linalg.lstsq(self.quad(Qs[keep]), th[keep], rcond=None)[0]
                r = th - self.quad(Qs) @ self.lin
                keep = ok & (np.abs(np.nan_to_num(r, nan=1e9)) < 10.0)
            far = ok & ~keep
            print('plate %s: %d of %d rays kept (%d off her near side here: past her temple, or her nose in front)' % (
                self.name, keep.sum(), len(th), far.sum()))
            # where the rays miss her or run past her temple: her shape carried on from the nearest part of her near side
            from mathutils import kdtree
            kd = kdtree.KDTree(int(keep.sum()))
            for j, q in enumerate(Qs[keep]): kd.insert((q[0], q[1], 0.0), j)
            kd.balance()
            rk = r[keep]; rr = r.copy()
            for j in np.nonzero(~keep)[0]:
                near = kd.find_n((Qs[j, 0], Qs[j, 1], 0.0), 8)
                w = np.array([1.0 / (d_ + 0.5) ** 2 for _, _, d_ in near])
                rr[j] = float((rk[[i_ for _, i_, _ in near]] * w).sum() / w.sum())
            self.h = 2.5 if self.kind == 'skin' else 4.0
            lo = self.Q0.min(0) - 2 * self.h; hi = self.Q0.max(0) + 2 * self.h
            gx, gy = np.meshgrid(np.arange(lo[0], hi[0] + self.h, self.h), np.arange(lo[1], hi[1] + self.h, self.h))
            self.ctr = np.stack([gx.ravel(), gy.ravel()], 1)
            A = self.rbf(Qs)
            lam = 0.05
            self.coef = np.linalg.solve(A.T @ A + lam * np.eye(A.shape[1]), A.T @ rr)
            fit = (A @ self.coef - rr)[keep]
            print('plate %s: her shape on the quadric, %d bumps, fit to %.2f mm (95%%)' % (
                self.name, len(self.ctr), float(np.percentile(np.abs(fit), 95))))
        tf, th = self.field(Qs)
        # her normal there, from that same smoothed surface
        e = 0.4

        def pt(Qd):
            Dd = self.c + Qd @ self.E; Dd = Dd / np.linalg.norm(Dd, axis=1, keepdims=True)
            return Dd * self.field(Qd)[1][:, None]
        P0 = D_ * th[:, None]
        ns = nrm(np.cross(pt(Qs + np.array([e, 0.0])) - P0, pt(Qs + np.array([0.0, e])) - P0))
        ns = np.where(((ns * -D_).sum(1) < 0)[:, None], -ns, ns)
        tb = (1 - self.flat) * th + self.flat * tf
        # offsets square to her face there: along the ray they are longer by 1 / the ray's cosine to her normal
        cs = np.maximum(np.abs((D_ * ns).sum(1)), 0.25)
        self._nl = ns
        return D_, tb, th, cs

    def build(self, mat, step=1.2, edge_mat=None):
        """the plate's mesh; with edge_mat, the outer roll of the bevel and the wall get it (a skin plate's metal core shows
        at its edges)"""
        Q0 = self.Q0; n_ = len(Q0)
        b = self.bev
        # (inset as a share of the bevel, drop share) per ring: a plain rounded edge, or along a metal plate's open edge a
        # rolled lip, raised a little above the plate, then rolling down into the wall
        plain = [(1.0, 0.0), (0.85, 0.03), (0.7, 0.07), (0.45, 0.22), (0.3, 0.36), (0.15, 0.6), (0.0, 1.0)]
        # along a metal plate's open edge: a plain 45 degree chamfer, its top and bottom edges just softened
        lipr = [(1.0, 0.0), (0.93, 0.03), (0.86, 0.11), (0.6, 0.38), (0.3, 0.69), (0.1, 0.9), (0.0, 1.0)]
        rings = [(np.where(self.lip, lp[0], pl[0]), np.where(self.lip, lp[1], pl[1])) for pl, lp in zip(plain, lipr)]
        Q1 = miter_offset(Q0, b)
        pts, tris, bid = tri_fill(Q1, step)
        D_, tb, th, cs = self.heights(pts)
        # the plate's top stands `stand` mm proud of her skin (more where flattening would cut into her)
        lift = max(self.stand, float(np.max((tb - th) * cs)) + 0.25)
        self.lift = lift
        print('plate %s: lift %.2f mm, flattening moves it %.2f mm at most, ray cosines %.2f to %.2f' % (
            self.name, lift, float(np.max(np.abs(tb - th) * cs)), float(cs.min()), float(cs.max())))
        V = list(D_ * (tb - lift / cs)[:, None])
        F = [tuple(t) for t in tris]
        drop = 0.85 * b
        prev = list(bid)
        FM = [0] * len(F)
        # a skin plate's metal core shows only along the opening and its gaps; along a seam or a wrap it is her skin to the
        # edge (comp6.py cuts the groove there)
        em = self.op | self.gp
        for ri, (f_in, f_dr) in enumerate(rings[1:]):
            Qr = miter_offset(Q0, b * f_in)
            Dr, tbr, thr, csr = self.heights(Qr)
            nlr = self._nl
            ids = []
            for i in range(n_):
                ids.append(len(V)); V.append(Dr[i] * (tbr[i] - (lift - f_dr[i] * drop[i]) / csr[i]))
            for i in range(n_):
                i2 = (i + 1) % n_
                F.append((prev[i], ids[i], ids[i2], prev[i2])); FM.append(1 if ri >= len(rings) - 3 and em[i] and em[i2] else 0)
            prev = ids
        # the wall, straight down into the substructure (square to her face there); along a gap it stops just short of
        # the dark substructure (UNDER below her skin), along the opening it goes on down to the socket's ledge
        hn = head_normals(Dr)
        wd = np.where(np.isnan(hn[:, :1]), nlr, hn)            # her head's normal there (the plate's own where it misses)
        # along a gap the wall stops 0.35 mm short of the dark substructure: the top's own height over her skin there
        htop = np.array([(np.array(V[prev[i]]) - Dr[i] * thr[i]) @ wd[i] if np.isfinite(thr[i]) else lift - drop[i]
                         for i in range(n_)])
        wall = np.where(self.gp, np.clip(htop + UNDER - 0.35, 0.3, 2.2), self.wall)
        # the opening's walls go straight down into her (along her normal: their depth shows); a gap's or a seam's walls
        # go straight away from the camera (two plates' walls side by side can then never meet, and none of it shows)
        cs_r = np.clip(np.abs((Dr * wd).sum(1)), 0.2, 1.0)
        # the opening's deep wall goes down along her normal (its depth shows), but near the ends of the opening's run it
        # turns to go straight away from the camera like the others, and it eases into the shallow wall over 1.6 mm along
        # the gap or seam that meets the opening there; so two plates meeting at the opening keep their walls apart
        sl = np.linalg.norm(np.roll(Q0, -1, 0) - Q0, axis=1); arc = np.concatenate([[0], np.cumsum(sl)[:-1]]); L_ = sl.sum()
        def arc_dist(mask):
            if not mask.any(): return np.full(n_, 1e9)
            dd = np.abs(arc[:, None] - arc[mask][None, :]); return np.minimum(dd, L_ - dd).min(1)
        sm = lambda x: (lambda u_: u_ * u_ * (3 - 2 * u_))(np.clip(x, 0, 1))
        bl = sm(arc_dist(self.op) / 1.6)                     # 0 on the opening, 1 from 1.6 mm along the gap on
        bo = sm(arc_dist(~self.op) / 1.6)                    # 1 inside the opening's run, 0 at its ends
        cs_d = np.clip(cs_r, 0.5, 1.0)
        ids = []
        for i in range(n_):
            top_ = np.array(V[prev[i]])
            deep_r = top_ + Dr[i] * (3.2 / cs_d[i])
            if self.op[i]:
                bot = bo[i] * (top_ - wd[i] * 3.2) + (1 - bo[i]) * deep_r
            else:
                shal_b = top_ + Dr[i] * (wall[i] / cs_r[i] if self.gp[i] else wall[i])
                bot = (1 - bl[i]) * deep_r + bl[i] * shal_b
            ids.append(len(V)); V.append(bot)
        self.wb = np.array([V[i] for i in ids]); self.wn = np.array(wd)
        for i in range(n_):
            i2 = (i + 1) % n_
            F.append((prev[i], ids[i], ids[i2], prev[i2])); FM.append(1 if em[i] and em[i2] else 0)
        if edge_mat is not None:
            ob = mk('plate-' + self.name, V, F, mat, sharp=55.0, mats=[mat, edge_mat], fmat=FM)
        else:
            ob = mk('plate-' + self.name, V, F, mat, sharp=55.0)
        P5.clean(ob, sharp=55.0)
        self.ob = ob
        return ob

    def to_q(self, u, v):
        d = nrm(L.ray(u, v)); t = (self.c @ self.n) / (d @ self.n)
        return (t * d - self.c) @ self.E.T

    def at_q(self, q, up=0.0):
        """the plate's top over plane point q, and its normal"""
        q = np.asarray(q, float); p = self.top(q); eps = 0.5
        px_ = self.top(q + np.array([eps, 0])); py_ = self.top(q + np.array([0, eps]))
        nn = nrm(np.cross(px_ - p, py_ - p))
        if nn @ self.n < 0: nn = -nn
        return p + nn * up, nn

    def screw_spot(self, u, v, inset=2.1, d=1.6):
        """where a screw near pixel (u, v) goes: a fixed distance in from the plate's edge (further in from a rolled lip),
        in the corner if a corner is near, otherwise straight in from the nearest edge (plane mm)"""
        q = self.to_q(u, v)
        R = np.array([self.to_q(*p_) for p_ in self.raw]); kinds = list(self.raw_kinds)
        if area2(R) < 0: R = R[::-1]; kinds = kinds[::-1]; kinds = kinds[1:] + kinds[:1]
        n_ = len(R)
        bev_k = {'open': self.bev_open, 'gap': self.bev_gap, 'hair': self.bev_gap, 'seam': 0.12, 'wrap': 0.12}
        ins = np.array([max(inset, bev_k[k] + d / 2 + 1.2) for k in kinds])   # per side: 1.2 mm clear of the bevel
        def inward(i):
            e = R[(i + 1) % n_] - R[i]; return nrm(np.array([-e[1], e[0]]))
        cands = []
        for i in range(n_):                                    # corners (turning 50 degrees or more)
            a_, b_, c_ = R[i - 1], R[i], R[(i + 1) % n_]
            if math.degrees(math.acos(np.clip(nrm(b_ - a_) @ nrm(c_ - b_), -1, 1))) < 50: continue
            n0, n1 = inward(i - 1), inward(i)
            A = np.array([n0, n1]); x = np.linalg.solve(A, np.array([ins[i - 1], ins[i]]))
            cands.append(b_ + x)
        best, bd = None, 1e9
        for cq in cands:
            d_ = np.linalg.norm(cq - q)
            if d_ < bd: best, bd = cq, d_
        if best is not None and bd < 3.0 * inset: return best
        best, bd = q, 1e9                                      # straight in from the nearest side
        for i in range(n_):
            a_, b_ = R[i], R[(i + 1) % n_]; t = np.clip((q - a_) @ (b_ - a_) / max((b_ - a_) @ (b_ - a_), 1e-9), 0, 1)
            f = a_ + t * (b_ - a_); d_ = np.linalg.norm(q - f)
            if d_ < bd: best, bd = f + inward(i) * ins[i], d_
        return best

    def top(self, q):
        D_, tb, th, cs = self.heights(np.atleast_2d(q))
        return D_[0] * (tb[0] - self.lift / cs[0])

    def point(self, u, v, up=0.0):
        """the plate's top over photo pixel (u, v), and its normal"""
        d = nrm(L.ray(u, v)); t = (self.c @ self.n) / (d @ self.n)
        q = (t * d - self.c) @ self.E.T
        p = self.top(q); eps = 0.5
        px_ = self.top(q + np.array([eps, 0])); py_ = self.top(q + np.array([0, eps]))
        nn = nrm(np.cross(px_ - p, py_ - p))
        if nn @ self.n < 0: nn = -nn
        return p + nn * up, nn


# ── the materials: sheet metal (satin, scuffed, pitted, brighter where worn), the skin plates (her skin's plain white, as
#    s0 has it, so comp6.py keeps the photo's pixels on them), the dark substructure and the cavity ──
def sheet_metal(name, base=0.34, rough=0.46, cls='part'):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; l = nt.links
    b = n['Principled BSDF']
    b.inputs['Metallic'].default_value = 0.75; b.inputs['Specular IOR Level'].default_value = 0.35
    tc = n.new('ShaderNodeTexCoord')
    # mottled polish
    mo = n.new('ShaderNodeTexNoise'); mo.inputs['Scale'].default_value = 0.18; mo.inputs['Detail'].default_value = 5
    l.new(tc.outputs['Object'], mo.inputs['Vector'])
    # scuffs: fine scratches, mostly one way per plate (object space)
    mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0, 9.0, 1.0)
    mp.inputs['Rotation'].default_value = (0.0, 0.0, RNG.uniform(0, 3.1))
    l.new(tc.outputs['Object'], mp.inputs['Vector'])
    sn = n.new('ShaderNodeTexNoise'); sn.inputs['Scale'].default_value = 0.55; sn.inputs['Detail'].default_value = 8
    sn.inputs['Roughness'].default_value = 0.7
    l.new(mp.outputs[0], sn.inputs['Vector'])
    sr = n.new('ShaderNodeMapRange'); sr.inputs['From Min'].default_value = 0.56; sr.inputs['From Max'].default_value = 0.63
    l.new(sn.outputs['Fac'], sr.inputs['Value'])
    # pits: small dark dots, in about a third of the cells (big enough to read at the page's size: about 0.15 mm)
    vo = n.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 0.7
    l.new(tc.outputs['Object'], vo.inputs['Vector'])
    pr0 = n.new('ShaderNodeMapRange'); pr0.inputs['From Min'].default_value = 0.13; pr0.inputs['From Max'].default_value = 0.08
    l.new(vo.outputs['Distance'], pr0.inputs['Value'])
    sep = n.new('ShaderNodeSeparateColor'); l.new(vo.outputs['Color'], sep.inputs[0])
    keep_ = n.new('ShaderNodeMath'); keep_.operation = 'GREATER_THAN'; keep_.inputs[1].default_value = 0.65
    l.new(sep.outputs[0], keep_.inputs[0])
    pr = n.new('ShaderNodeMath'); pr.operation = 'MULTIPLY'
    l.new(pr0.outputs['Result'], pr.inputs[0]); l.new(keep_.outputs[0], pr.inputs[1])
    # worn edges: brighter where the mesh is convex
    ge = n.new('ShaderNodeNewGeometry')
    wr = n.new('ShaderNodeMapRange'); wr.inputs['From Min'].default_value = 0.53; wr.inputs['From Max'].default_value = 0.62
    l.new(ge.outputs['Pointiness'], wr.inputs['Value'])
    # base: mottle x (1 + scuffs + wear) x (1 - pits)
    mr = n.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = base * 0.8; mr.inputs['To Max'].default_value = base * 1.16
    l.new(mo.outputs['Fac'], mr.inputs['Value'])
    a1 = n.new('ShaderNodeMath'); a1.operation = 'MULTIPLY_ADD'; a1.inputs[1].default_value = 0.45
    l.new(sr.outputs['Result'], a1.inputs[0]); a1.inputs[2].default_value = 1.0
    a2 = n.new('ShaderNodeMath'); a2.operation = 'MULTIPLY_ADD'; a2.inputs[1].default_value = 0.35
    l.new(wr.outputs['Result'], a2.inputs[0]); l.new(a1.outputs[0], a2.inputs[2])
    a3 = n.new('ShaderNodeMath'); a3.operation = 'MULTIPLY_ADD'; a3.inputs[1].default_value = -0.6
    l.new(pr.outputs[0], a3.inputs[0]); a3.inputs[2].default_value = 1.0
    m1 = n.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'; l.new(mr.outputs['Result'], m1.inputs[0]); l.new(a2.outputs[0], m1.inputs[1])
    m2 = n.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; l.new(m1.outputs[0], m2.inputs[0]); l.new(a3.outputs[0], m2.inputs[1])
    cc = n.new('ShaderNodeCombineColor')
    for i in range(3): l.new(m2.outputs[0], cc.inputs[i])
    l.new(cc.outputs[0], b.inputs['Base Color'])
    # roughness: mottled, lower in the scuffs
    rr = n.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = rough - 0.06; rr.inputs['To Max'].default_value = rough + 0.08
    l.new(mo.outputs['Fac'], rr.inputs['Value'])
    r2 = n.new('ShaderNodeMath'); r2.operation = 'MULTIPLY_ADD'; r2.inputs[1].default_value = -0.12
    l.new(sr.outputs['Result'], r2.inputs[0]); l.new(rr.outputs['Result'], r2.inputs[2])
    l.new(r2.outputs[0], b.inputs['Roughness'])
    # the scuffs and pits in the normal too, then soft edges
    hb = n.new('ShaderNodeMath'); hb.operation = 'SUBTRACT'; l.new(sr.outputs['Result'], hb.inputs[0]); l.new(pr.outputs[0], hb.inputs[1])
    bm = n.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = 0.35; bm.inputs['Distance'].default_value = 0.03
    l.new(hb.outputs[0], bm.inputs['Height'])
    bv = n.new('ShaderNodeBevel'); bv.samples = 8; bv.inputs['Radius'].default_value = 0.3
    l.new(bm.outputs['Normal'], bv.inputs['Normal']); l.new(bv.outputs['Normal'], b.inputs['Normal'])
    m['cls'] = cls
    return m


def skin_plate_material(name):
    """the skin plates: the same plain white as s0's skin (comp6.py keeps the photo there and takes the change in light),
    soft edges"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    n = m.node_tree.nodes; l = m.node_tree.links
    for x in list(n): n.remove(x)
    out = n.new('ShaderNodeOutputMaterial'); df = n.new('ShaderNodeBsdfPrincipled')
    df.inputs['Base Color'].default_value = (0.5, 0.5, 0.5, 1); df.inputs['Roughness'].default_value = 0.45
    df.inputs['Specular IOR Level'].default_value = 0.35       # a little sheen: it catches the window along the bevels
    bv = n.new('ShaderNodeBevel'); bv.samples = 8; bv.inputs['Radius'].default_value = 0.25
    l.new(bv.outputs['Normal'], df.inputs['Normal'])
    l.new(df.outputs[0], out.inputs['Surface'])
    m['cls'] = 'skinplate'
    return m


M = P5.build_materials()
P6.materials6(M)
P7.materials7(M)
M['metal'] = sheet_metal('metal', 0.34, 0.46)
M['metal2'] = sheet_metal('metal2', 0.30, 0.42)
M['baffle'] = sheet_metal('baffle', 0.05, 0.5)
M['grate'] = sheet_metal('grate', 0.40, 0.38)
M['sk'] = skin_plate_material('skinplate')
M['under'] = principled('under', 0.025, 0.0, 0.8, spec=0.2)
M['cavity'] = principled('cavity', 0.04, 0.0, 0.85, spec=0.15)


# ── the layout (plan6b.json), extended under her hair and past the band ──
pl = PLAN['plates']; tr = PLAN['traced']; nw = PLAN['new']
X_UNDER = HAIR_X + 100.0
seam_ext = np.array(nw['brow_tail_seam'][-2:], float); dv = nrm(seam_ext[1] - seam_ext[0])
BT = tuple(seam_ext[1] + dv * (X_UNDER - seam_ext[1][0]) / dv[0])          # the brow-tail seam carried on under the hair
tc_ = np.array(nw['temple_cheek_seam'], float); dv2 = nrm(tc_[1] - tc_[0])
TCx = tuple(tc_[1] + dv2 * (X_UNDER - tc_[1][0]) / dv2[0])
lp = np.array(tr['lower_plate_left'], float); dl = nrm(lp[1] - lp[0]); LPL = tuple(lp[1] + dl * (BY1 + 80 - lp[1][1]) / dl[1])
lr = np.array(nw['lower_plate_right'], float); dr = nrm(lr[1] - lr[0]); LPR = tuple(lr[1] + dr * (BY1 + 80 - lr[1][1]) / dr[1])
O = [tuple(p_) for p_ in pl['opening']]


def chaikin_open(P, n=3):
    """a traced polyline as a smooth curve, its ends kept"""
    P = np.asarray(P, float)
    for _ in range(n):
        a_, b_ = P[:-1], P[1:]; R = np.empty((2 * len(a_), 2)); R[0::2] = 0.75 * a_ + 0.25 * b_; R[1::2] = 0.25 * a_ + 0.75 * b_
        P = np.vstack([P[:1], R, P[-1:]])
    return P


def resample(C, step):
    s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
    t = np.linspace(0, s_[-1], max(int(s_[-1] / step), 2) + 1)
    return np.stack([np.interp(t, s_, C[:, 0]), np.interp(t, s_, C[:, 1])], 1)


def smooth_arc(C, sigma, step=3.0):
    """a curve smoothed along its length (gaussian, sigma px); near its ends the window shrinks, so the ends stay put"""
    R = resample(np.asarray(C, float), step); n_ = len(R); kk_ = sigma / step; idx = np.arange(n_)
    out = np.empty_like(R)
    for i in range(n_):
        m_ = min(i, n_ - 1 - i)
        w = np.exp(-0.5 * ((idx - i) / kk_) ** 2)
        if m_ < 3 * kk_: w[np.abs(idx - i) > m_] = 0
        out[i] = (R * w[:, None]).sum(0) / w.sum()
    return out


def split_at(C, p):
    """a curve cut where it passes closest to p: (start .. q, q .. end), q on the curve"""
    p = np.asarray(p, float); best = (1e18, 0, None)
    for i in range(len(C) - 1):
        a_, b_ = C[i], C[i + 1]; t = np.clip((p - a_) @ (b_ - a_) / max((b_ - a_) @ (b_ - a_), 1e-9), 0, 1)
        q = a_ + t * (b_ - a_); d = np.linalg.norm(p - q)
        if d < best[0]: best = (d, i, q)
    _, i, q = best
    A_, B_ = C[:i + 1], C[i + 1:]
    A_ = A_[np.linalg.norm(A_ - q, axis=1) > 30.0]; B_ = B_[np.linalg.norm(B_ - q, axis=1) > 30.0]   # no stub edges at q
    return np.vstack([A_, q]), np.vstack([q, B_])


# the seams between her skin and the skin plates, and between skin plates: one smooth curve each, shared by the plates on
# both sides (comp6.py cuts the same curves as grooves)
fsr = np.array(tr['forehead_seam'], float); d0_ = nrm(fsr[0] - fsr[1])
# one smooth line: the trace's bend above the nose root eased out (it lies in the nose's shadow line from there down)
FSEAM = resample(smooth_arc(chaikin_open(np.vstack([fsr[0] + d0_ * (fsr[0][1] + 20) / -d0_[1], fsr]), 3), 50.0), 10.0)   # from above the band
FSa, FSb = split_at(FSEAM, tr['forehead_bridge_seam'][0]); J1 = tuple(FSa[-1])      # the forehead-bridge seam tees off here
# her nose's outline in the photo from where it starts to hide her far cheek (the inner corner of her eye) down; above
# that point the nose root has no edge and the forehead seam lies in its shadow line
NOSE_EDGE = [(1557.0, 844.0), (1480.0, 912.0), (1408.6, 982.6), (1350.0, 1040.0), (1300.0, 1095.0), (1262.0, 1160.0),
             (1245.0, 1220.0), (1246.3, 1259.1), (1243.0, 1320.0), (1238.0, 1420.0), (1232.0, BY1 + 80.0)]

# the seam over her nose: across the bridge it is the reference's arch (level over the ridge), and on the left it turns
# down round the side of her nose to meet her nose's outline in the photo tangentially (a line on a surface, seen running
# round it, touches the outline where it goes out of sight). The left part: one smooth curve (a cubic) from the ridge,
# setting off level, to a point on her outline, arriving along it; it must stay on the near side of the outline. On the
# right the reference's line on down to the socket's lower corner
def _outline_side(P_):
    """signed distance of points from her nose's outline (+ on the near side, to its right)"""
    E_ = np.array(NOSE_EDGE[:8]); best = np.full(len(P_), 1e9); sgn = np.ones(len(P_))
    for a_, b_ in zip(E_[:-1], E_[1:]):
        e_ = b_ - a_; t_ = np.clip(((P_ - a_) @ e_) / (e_ @ e_), 0, 1); f_ = a_ + t_[:, None] * e_
        dd = np.linalg.norm(P_ - f_, axis=1); u_ = dd < best; best[u_] = dd[u_]
        sgn[u_] = np.sign(e_[0] * (P_ - a_)[u_, 1] - e_[1] * (P_ - a_)[u_, 0]) * -1
    return best * sgn


NOSE_PEAK = np.array([1590.0, 975.0])                # over the ridge, where the reference's seam is highest
NOSE_MEET = np.array([1350.0, 1040.0])               # on her outline, a third of the way down her nose
t_out = nrm(NOSE_MEET - np.array([1408.6, 982.6]))   # her outline's direction there (down to the left, 45 degrees)
ch_ = np.linalg.norm(NOSE_MEET - NOSE_PEAK)
C1_ = NOSE_PEAK + np.array([-1.0, 0.0]) * 0.5 * ch_; C2_ = NOSE_MEET - t_out * 0.4 * ch_
s_ = np.linspace(0, 1, 400)[:, None]
bez = (1 - s_) ** 3 * NOSE_PEAK + 3 * (1 - s_) ** 2 * s_ * C1_ + 3 * (1 - s_) * s_ ** 2 * C2_ + s_ ** 3 * NOSE_MEET
arch = bez[::-1]                                     # left (her outline) to the ridge
NOSE_RIGHT = np.array([(1650.0, 979.0), (1700.0, 990.0), (1750.0, 1012.0)])   # the reference's line past the ridge
ncr = np.array(tr['nose_cheek_seam'], float); ncr = ncr[ncr[:, 0] > 1800.0]
NC = resample(chaikin_open(np.vstack([resample(arch, 25.0), NOSE_RIGHT, ncr]), 3), 8.0)
print('nose seam: meets her nose outline at (%.0f %.0f), level over the ridge; nearest the outline on the way %.1f px' % (
    *NC[0], float(_outline_side(NC[3:60]).min())))
NCa, NCb = split_at(NC, tr['spur'][0]); J2 = tuple(NCa[-1])                          # the spur tees off here
UE = chaikin_open(tr['undereye_seam'], 3)
UE0 = tuple(UE[0] + nrm(UE[0] - UE[1]) * 90.0)                                       # on under her hair
# the nose's outline in the photo below the under-eye seam (the cheek plate runs on behind it)
NOSE_LOW = [(1243.0, 1320.0), (1238.0, 1420.0), (1232.0, BY1 + 80.0)]
# the bridge plate's edge round the far side of her nose: along her nose's outline from where the nose seam meets it up
# to where the forehead seam does
_ne = np.array(NOSE_EDGE[:6])
WRAP = [tuple(p_) for p_ in _ne[(_ne[:, 1] > 844.5) & (_ne[:, 1] < NC[0][1] - 20)][::-1]]


def run_on(C, d=40.0, at_start=False, at_end=True):
    """a seam carried on past its ends along its own direction (behind her nose, under her hair), so a cut, not a round
    end, is what shows"""
    C = np.asarray(C, float)
    out = [C]
    if at_start: out.insert(0, [C[0] + nrm(C[0] - C[1]) * d])
    if at_end: out.append([C[-1] + nrm(C[-1] - C[-2]) * d])
    return np.vstack(out)


# where the forehead seam reaches the start of her nose's outline it slips round the far side of her nose and carries on
# behind the outline
FS_E = FSEAM[-1]; FS_BEHIND = [FS_E + np.array([-0.866, 0.5]) * d_ for d_ in (20.0, 45.0)]


def seam_widths(C):
    """a seam's curve (photo px, resampled every 4 px) and, per point, how far a groove of one real width cut into her
    head reaches on each side of the line in the picture, per mm of that width: the head seen in perspective, so it is
    narrower where her face turns away (to nothing at an outline it runs round) and a little narrower further away"""
    C = resample(np.asarray(C, float), 4.0); n_ = len(C)
    X = np.full((n_, 3), np.nan); Nn = np.full((n_, 3), np.nan)
    for i, (u_, v_) in enumerate(C):
        h_ = surf(u_, v_)
        if h_ is not None: X[i], Nn[i] = h_
    ok = ~np.isnan(X[:, 0])
    idx = np.arange(n_)
    for k in range(3):
        X[:, k] = np.interp(idx, idx[ok], X[ok, k]); Nn[:, k] = np.interp(idx, idx[ok], Nn[ok, k])
    Nn = nrm(Nn)
    T3 = np.gradient(X, axis=0); Tc = np.gradient(C, axis=0)
    Ac = nrm(np.cross(Nn, T3))                                   # across the seam, on her skin
    ni = nrm(np.stack([-Tc[:, 1], Tc[:, 0]], 1))                 # across the line, in the picture
    e_ = 0.5
    sp = ((project(X + Ac * e_) - C) * ni).sum(1) / e_           # px per mm on each side
    sm = ((project(X - Ac * e_) - C) * ni).sum(1) / e_
    return C, np.maximum(np.maximum(sp, sm), 0.0), np.maximum(-np.minimum(sp, sm), 0.0), ok


SEAMS_NEAR = [np.vstack([FSEAM, FS_BEHIND]), np.array([J1, O[0]]), run_on(NC, at_start=True, at_end=False),
              np.array([J2, O[11]])]
SEAMS_FAR = [run_on(np.vstack([[UE0], UE]), at_start=True)]
SW = [seam_widths(C_) for C_ in SEAMS_NEAR + SEAMS_FAR]
pxmm = np.concatenate([np.maximum(a_, b_)[ok_] for _, a_, b_, ok_ in SW])
W_MM = 25.0 / np.percentile(pxmm, 97)                           # one real width: 25 px where she faces the camera most
print('seams: one real width %.2f mm (25 px where her skin faces the camera; %.0f px at the median)' % (
    W_MM, W_MM * np.median(pxmm)))
seam_json = lambda k0, k1: [{'c': np.round(C_, 2).tolist(), 'hp': np.round(a_ * W_MM / 2, 2).tolist(),
                              'hm': np.round(b_ * W_MM / 2, 2).tolist()} for C_, a_, b_, _ in SW[k0:k1]]
json.dump({'near': seam_json(0, len(SEAMS_NEAR)), 'far': seam_json(len(SEAMS_NEAR), len(SW)),
           'nose': NOSE_EDGE, 'wrap': [[list(NC[0])] + [list(p_) for p_ in WRAP] + [list(FSb[-1])],
                                       [list(p_) for p_ in NOSE_LOW]],
           'light': [-0.17, 0.42, 0.89]},
          open(os.path.join(OUT, 'seams7.json'), 'w'))

PLATES = {}
# forehead: her own skin; its lower edge along the opening is the brow's hood (thick bevel)
fh = [tuple(p_) for p_ in FSa] + [O[0], O[1], O[2], O[3]] + [tuple(p_) for p_ in nw['brow_tail_seam'][1:3]] + [BT, (X_UNDER, -20.0)]
fk = ['seam'] * (len(FSa) - 1) + ['seam'] + ['open'] * 3 + ['gap'] * 3 + ['hair'] * 2
PLATES['forehead'] = Plate('forehead', fh, fk, 'skin', flat=0.0, stand=0.35, bev=0.7, thick='hood')
# nose bridge: her own skin, wrapping over the bridge; its far edge is round the far side of her nose
br = [J1, O[0], O[11], J2] + [tuple(p_) for p_ in NCa[::-1][1:]] + WRAP + [tuple(p_) for p_ in FSb[::-1][:-1]]
bk = ['seam', 'open', 'seam'] + ['seam'] * (len(NCa) - 1) + ['wrap'] * (len(WRAP) + 1) + ['seam'] * (len(FSb) - 1)
PLATES['bridge'] = Plate('bridge', br, bk, 'skin', flat=0.0, stand=0.35, bev=0.7)
# the rim strip down the socket's lower left: her own skin
rs = [J2, O[11], O[10], O[9], O[8], tuple(NC[-1])] + [tuple(p_) for p_ in NCb[::-1][1:-1]]
rk = ['seam', 'open', 'open', 'open', 'gap'] + ['seam'] * (len(NCb) - 1)
PLATES['rim'] = Plate('rim', rs, rk, 'skin', flat=0.0, stand=0.35, bev=0.7)
# the cheek plate under her real eye: her own skin, its top the under-eye seam, running on behind her nose and her hair
cp = [UE0] + [tuple(p_) for p_ in UE] + NOSE_LOW + [(480.0, BY1 + 80.0), (480.0, UE0[1] + 20.0)]
ckk = ['seam'] * len(UE) + ['wrap'] * 3 + ['hair'] * 3
PLATES['cheek'] = Plate('cheek', cp, ckk, 'skin', flat=0.0, stand=0.35, bev=0.7)
tp = [O[3]] + [tuple(p_) for p_ in nw['brow_tail_seam'][1:3]] + [BT, TCx, O[5], O[4]]
tk = ['gap', 'gap', 'gap', 'hair', 'gap', 'open', 'open']
PLATES['temple'] = Plate('temple', tp, tk, 'metal', flat=0.25, stand=0.7, bev=1.0, gap=0.3)
cb = [O[5], TCx, (X_UNDER, BY1 + 80), LPR, O[7], O[6]]
ck = ['gap', 'hair', 'gap', 'gap', 'open', 'open']
PLATES['cheekbone'] = Plate('cheekbone', cb, ck, 'metal', flat=0.5, stand=0.6, bev=1.0, gap=0.3)
lw = [O[8], O[7], LPR, LPL, tuple(tr['lower_plate_left'][0])]
lk = ['open', 'gap', 'gap', 'gap', 'gap']
PLATES['lower'] = Plate('lower', lw, lk, 'metal', flat=0.6, stand=0.6, bev=1.0, gap=0.3)
print('plates laid out')


def poly_into(m, poly, val=1):
    """fill a pixel polygon into the band mask m (only over its own box)"""
    P = np.asarray(poly, float) - np.array([BX0, BY0])
    x0, y0 = max(int(P[:, 0].min()) - 1, 0), max(int(P[:, 1].min()) - 1, 0)
    x1, y1 = min(int(P[:, 0].max()) + 2, m.shape[1]), min(int(P[:, 1].max()) + 2, m.shape[0])
    if x1 <= x0 or y1 <= y0: return
    m[y0:y1, x0:x1] |= polygon_mask(P - np.array([x0, y0]), x1 - x0, y1 - y0).astype(np.uint8) * val


def grow(m, k):
    h, w = m.shape; mm = m.copy()
    for dy in range(-k, k + 1):
        for dx in range(-k, k + 1):
            if dx * dx + dy * dy > k * k: continue
            mm[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] |= m[max(-dy, 0):h + min(-dy, 0), max(-dx, 0):w + min(-dx, 0)]
    return mm


def hole_mask():
    """her skin cut away (seen from the camera) in the opening, under the metal plates and half a gap round them, and
    under the skin plates; not under the cheek plate, which runs on behind her nose (her nose stays in front of it)"""
    h, w = BY1 - BY0, BX1 - BX0
    mm = np.zeros((h, w), np.uint8)
    for name, p_ in PLATES.items():
        if p_.kind == 'metal': poly_into(mm, p_.px)
    mm = grow(mm, 3)
    poly_into(mm, pl['opening'])
    for name, p_ in PLATES.items():
        if p_.kind == 'skin' and name != 'cheek': poly_into(mm, p_.px)
    return mm


def opening_mask(shrink=14):
    h, w = BY1 - BY0, BX1 - BX0
    Pp = np.asarray(pl['opening'], float) - np.array([BX0, BY0])
    m = polygon_mask(Pp, w, h).astype(np.uint8)
    k = shrink; mm = m.copy()
    for dy in range(-k, k + 1, 2):
        for dx in range(-k, k + 1, 2):
            if dx * dx + dy * dy > k * k: continue
            mm[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] &= m[max(-dy, 0):h + min(-dy, 0), max(-dx, 0):w + min(-dx, 0)]
    return mm


def masked_material(name, base_mat_fn, mask_img):
    """a material made transparent where mask_img (through UV 'proj') is 1"""
    m = base_mat_fn(name)
    n = m.node_tree.nodes; l = m.node_tree.links
    out = n['Material Output']; surf_in = out.inputs['Surface']
    src = surf_in.links[0].from_socket
    uv = n.new('ShaderNodeUVMap'); uv.uv_map = 'proj'
    tx = n.new('ShaderNodeTexImage'); tx.image = mask_img; tx.interpolation = 'Closest'; tx.extension = 'CLIP'
    tx.image.colorspace_settings.name = 'Non-Color'
    l.new(uv.outputs[0], tx.inputs[0])
    trn = n.new('ShaderNodeBsdfTransparent'); mx = n.new('ShaderNodeMixShader')
    l.new(tx.outputs['Color'], mx.inputs[0]); l.new(src, mx.inputs[1]); l.new(trn.outputs[0], mx.inputs[2])
    l.new(mx.outputs[0], surf_in)
    return m


def under_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0.025, 0.025, 0.025, 1)
    b.inputs['Roughness'].default_value = 0.8; b.inputs['Specular IOR Level'].default_value = 0.2
    m['cls'] = 'part'
    return m


# ── build ──
HOLE = image_from('hole', hole_mask().astype(np.float32))
OPEN_IMG = image_from('openhole', opening_mask().astype(np.float32))
skin_m = skin_material('skin', HOLE)
head = head_object(skin_m)
eyes = eye_objects(skin_m, 'R')           # her real eye; the left one is gone


def seg_dist(P, Q):
    """distance from points P to the closed polyline Q"""
    P = np.asarray(P, float); Q = np.asarray(Q, float); d = np.full(len(P), 1e18)
    for i in range(len(Q)):
        a_, b_ = Q[i], Q[(i + 1) % len(Q)]; e = b_ - a_
        t = np.clip(((P - a_) @ e) / max(e @ e, 1e-9), 0, 1)
        d = np.minimum(d, np.linalg.norm(P - (a_ + t[:, None] * e), axis=1))
    return d


# the dark substructure under the plates: cut well back from the opening (3 mm and more under the plates round it), so
# the plates' open-edge walls go down past it to the socket's ledge without meeting it
HOLE_ARR = hole_mask()
fcen = HV[HF].mean(1); fc = project(fcen)
cut = inside_poly(fc, pl['opening']) | (seg_dist(fc, pl['opening']) < 80.0)
def in_hole_px(P):
    x_ = np.clip((P[:, 0] - BX0).astype(int), 0, HOLE_ARR.shape[1] - 1); y_ = np.clip((P[:, 1] - BY0).astype(int), 0, HOLE_ARR.shape[0] - 1)
    ok = (P[:, 0] >= BX0) & (P[:, 0] < BX1) & (P[:, 1] >= BY0) & (P[:, 1] < BY1)
    return ok & (HOLE_ARR[y_, x_] > 0)
near = in_hole_px(fc)
for k_ in range(3): near |= in_hole_px(project(HV[HF[:, k_]]))
keep = near & ~cut
for fi in np.nonzero(keep)[0]:                      # her skin's first surface only (not the folds behind it)
    c_ = fcen[fi]; dn = np.linalg.norm(c_)
    loc, nor, idx, dist = BVH.ray_cast(Vector((0, 0, 0)), Vector(tuple(c_ / dn)), 5000.0)
    if loc is None or dist < dn - 0.6: keep[fi] = False
und = mk('under', HV - HN * UNDER, HF[keep], under_mat('under'), sharp=None)
print('under: %d of %d faces kept (under the cut-away skin, not near the opening, her first surface)' % (int(keep.sum()), len(HF)))
PL_OBS = {}
for name, p in PLATES.items():
    mat = M['sk'] if p.kind == 'skin' else (M['metal'] if name != 'temple' else M['metal2'])
    PL_OBS[name] = p.build(mat, edge_mat=M['metal'] if p.kind == 'skin' else None)
print('plates built')


# ── the opening's rim, under the plates' open edges (the housing behind it is built round the module, further down) ──
op = densify(np.asarray(pl['opening'], float), 30.0)
oc = op.mean(0)
ring0 = []
for u, v in op:
    h_ = surf(u, v)
    ring0.append(h_[0] - h_[1] * UNDER if h_ is not None else None)
R0 = np.array([r for r in ring0 if r is not None])
mid = R0.mean(0); axis_in = nrm(mid)                     # deeper: away from the camera


# ── screws: only on the plates, each a fixed distance in from the plate's edge where it holds the plate down (in a
#    corner, or straight in from an edge); the plan's points say which corner or edge ──
def holder(u, v):
    best, bd = None, 1e18
    for name, p_ in PLATES.items():
        P_ = np.asarray(p_.px, float)
        if inside_poly(np.array([[u, v]]), P_)[0]: return p_
        d_ = np.min(np.linalg.norm(P_ - np.array([u, v]), axis=1))
        if d_ < bd: best, bd = p_, d_
    return best


SCREW_PTS = []
for u, v in tr['screws'] + nw['screws']:
    p_ = holder(u, v)
    q = p_.screw_spot(u, v)
    if any(pp is p_ and np.linalg.norm(qq - q) < 1.5 for pp, qq in SCREW_PTS): continue
    SCREW_PTS.append((p_, q))
    pt, nn = p_.at_q(q)
    P6.screw_cs('plate-screw', pt - nn * 0.01, nn, M, 1.6)
print('screws:', ', '.join('%s %d' % (n_, sum(1 for pp, _ in SCREW_PTS if pp is PLATES[n_])) for n_ in PLATES))

# ── the barcode: etched in the lower plate just under the socket's lip, along it: plain bars, no digits ──
LOWER = PLATES['lower']
bq = np.array([LOWER.to_q(*p_) for p_ in nw['barcode']])
bx = nrm(bq[1] - bq[0]); by_ = np.array([-bx[1], bx[0]])
if by_ @ (bq[3] - bq[0]) < 0: by_ = -by_
blen, bht = np.linalg.norm(bq[1] - bq[0]), abs((bq[3] - bq[0]) @ by_)
lip_d = 3.4                                         # its top edge clear of the rolled lip (plane mm in from the edge)
e0 = LOWER.to_q(*O[8]); e1 = LOWER.to_q(*O[7]); en = nrm(np.array([-(e1 - e0)[1], (e1 - e0)[0]]))
if en @ (bq.mean(0) - e0) < 0: en = -en
shift = max(0.0, lip_d - min((c_ - e0) @ en for c_ in bq))
b0 = bq[0] + en * shift
brng = np.random.default_rng(23)
x_ = 0.0; units = blen / 64.0
bar_mat = principled('etch', 0.035, 0.6, 0.55, spec=0.3)
while x_ < blen - 2 * units:
    wbar = units * brng.choice([1, 1, 2, 2, 3, 4])
    if x_ + wbar > blen: break
    for j in range(3):                               # each bar as three short pieces, so it follows the plate's curve
        qc = b0 + bx * (x_ + wbar / 2) + by_ * (bht * (j + 0.5) / 3)
        pt, nn = LOWER.at_q(qc)
        t_ = nrm(LOWER.at_q(qc + bx)[0] - pt); t_ = nrm(t_ - nn * (t_ @ nn)); s_ = np.cross(nn, t_)
        P5.prism('barcode', [(-wbar / 2, -bht / 6), (wbar / 2, -bht / 6), (wbar / 2, bht / 6), (-wbar / 2, bht / 6)],
                 -0.02, 0.012, bar_mat, P5.frame(pt, t_, s_, nn))
    x_ += wbar + units * brng.choice([1, 1, 2, 3])
print('barcode: %.1f x %.1f mm, %.1f mm below where the plan put it' % (blen, bht, shift))

# ── the grille: the vent over the temple electronics (the loom from the board on the socket's roof runs to them): a
#    perforated rectangle of sheet, bent to the temple plate's curve and screwed on top of it at its four corners;
#    under it the plate is cut through, so its holes show dark ──
T_ = PLATES['temple']


def plate_surface(pl_, Qs, up=0.0):
    """points on a plate's top over plane points Qs (and the normals there), lifted `up` mm along the normal"""
    Qs = np.atleast_2d(Qs)
    def top_(Q_):
        D_, tb, th, cs = pl_.heights(Q_); return D_ * (tb - pl_.lift / cs)[:, None]
    P0 = top_(Qs); e_ = 0.3
    Px = top_(Qs + np.array([e_, 0.0])); Py = top_(Qs + np.array([0.0, e_]))
    Nn = nrm(np.cross(Px - P0, Py - P0))
    Nn = np.where(((Nn * pl_.n).sum(1) < 0)[:, None], -Nn, Nn)
    return P0 + Nn * up, Nn


gq = np.array([T_.to_q(u, v) for u, v in nw['grate']])
g_c = gq.mean(0)
g_ax = nrm((gq[3] - gq[0]) + (gq[2] - gq[1]))                  # along its length (the plan's long sides)
g_ay = np.array([-g_ax[1], g_ax[0]])
G_LEN = 0.85 * 0.5 * (np.linalg.norm(gq[3] - gq[0]) + np.linalg.norm(gq[2] - gq[1]))
G_WID = 0.85 * 0.5 * (np.linalg.norm(gq[1] - gq[0]) + np.linalg.norm(gq[2] - gq[3]))
G_T, G_R, G_HOLE, G_PITCH = 0.45, 0.7, 0.42, 1.35              # mm: thickness, corner radius, hole radius, pitch
# its outline: a rounded rectangle; its holes: an even grid between the end screws
outer = []
for cx_, cy_, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
    for a in np.linspace(a0, a0 + 90, 5):
        outer.append((cx_ * (G_LEN / 2 - G_R) + G_R * math.cos(math.radians(a)),
                      cy_ * (G_WID / 2 - G_R) + G_R * math.sin(math.radians(a))))
outer = np.array(outer)
outer = np.vstack([densify(outer, 0.8)])
n_l = int((G_LEN - 4.4) / G_PITCH) + 1; n_w = int((G_WID - 1.6) / G_PITCH) + 1
hl = (np.arange(n_l) - (n_l - 1) / 2) * G_PITCH; hwv = (np.arange(n_w) - (n_w - 1) / 2) * G_PITCH
holes = [(x_, y_) for x_ in hl for y_ in hwv]
ring_h = [(G_HOLE * math.cos(a), G_HOLE * math.sin(a)) for a in np.linspace(0, 2 * np.pi, 12, endpoint=False)]
loops = [outer] + [np.array(ring_h) + np.array(h_) for h_ in holes]
# where it goes on the plate: every point well inside the plate's top (clear of its bevel)
inner_T = offset_loop(T_.Q0, T_.bev + 0.8)
corners = [g_c + g_ax * x_ + g_ay * y_ for x_, y_ in outer[::4]]
print('grille: %.1f x %.1f mm, %d x %d holes; inside the flat top of the temple plate: %s' % (
    G_LEN, G_WID, n_l, n_w, bool(inside_poly(np.array(corners), inner_T).all())))
allv = np.vstack(loops)
Vin = [Vector((float(x_), float(y_))) for x_, y_ in allv]
starts = np.cumsum([0] + [len(l_) for l_ in loops])
cons = [list(range(starts[k], starts[k + 1])) for k in range(len(loops))]
vo, eo, fo, ov, oe, of = delaunay_2d_cdt(Vin, [], cons, 0, 1e-7)
pts2 = np.array([(v.x, v.y) for v in vo])
tris = []
for f_ in fo:
    c_ = pts2[list(f_)].mean(0)
    if not inside_poly(c_[None], outer)[0]: continue
    if any(np.hypot(*(c_ - np.array(h_))) < G_HOLE for h_ in holes): continue
    tris.append(tuple(f_))
Qg = g_c + pts2[:, :1] * g_ax + pts2[:, 1:] * g_ay
Pb, Ng = plate_surface(T_, Qg, 0.08)                            # resting on the plate's top (clear of its mesh's facets)
Pt = Pb + Ng * G_T
nv = len(pts2)
GV = list(Pt) + list(Pb)
GF = [t_ for t_ in tris] + [(t_[2] + nv, t_[1] + nv, t_[0] + nv) for t_ in tris]
idmap = {}
for j_, orig in enumerate(ov):
    for o_ in orig: idmap[o_] = j_
for k in range(len(loops)):
    ids = [idmap[q_] for q_ in range(starts[k], starts[k + 1])]
    for a_, b_ in zip(ids, ids[1:] + ids[:1]):
        GF.append((a_, b_, b_ + nv, a_ + nv))
g_ob = mk('grille', GV, GF, M['grate'], sharp=40.0); P5.clean(g_ob, sharp=40.0)
# the cut in the plate under it: dark, just above the plate's top, over the holes' field and a little round it
vent = np.array([(x_, y_) for x_, y_ in [(-1, -1), (1, -1), (1, 1), (-1, 1)]], float) * np.array(
    [hl.max() + G_HOLE + 0.35, hwv.max() + G_HOLE + 0.35])
vent = densify(vent, 0.5)
vp, vt, _ = tri_fill(vent, 0.5)
Pv, _ = plate_surface(T_, g_c + vp[:, :1] * g_ax + vp[:, 1:] * g_ay, 0.04)
mk('grille-vent', list(Pv), vt, M['void'], smooth=False)
for x_, y_ in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
    q_ = g_c + g_ax * x_ * (G_LEN / 2 - 1.1) + g_ay * y_ * (G_WID / 2 - 1.0)
    Ps_, Ns_ = plate_surface(T_, q_[None], 0.08 + G_T)
    P6.screw6('grille-screw', tuple(Ps_[0] - Ns_[0] * 0.01), tuple(Ns_[0]), M, 1.1)
exec(open(os.path.join(HERE, 'marks7.py'), encoding='utf-8').read())
print('details built')

# ── the camera module, in the opening ──
cam_q = np.asarray(PLAN['camera']['box'], float)
cc_px = cam_q.mean(0)
dir_c = nrm(L.ray(*cc_px))
# the opening's mean depth along that ray, then the faceplate 12 mm behind it
t_face = float(np.median(-R0[:, 2])) / -dir_c[2]
FRONT = dir_c * (t_face + UNDER + 10.0)
width_px = 0.5 * (np.linalg.norm(cam_q[1] - cam_q[0]) + np.linalg.norm(cam_q[2] - cam_q[3]))
depth_mm = -FRONT[2]
SCALE6 = width_px / (2 * P6.FW * L.F_PX / depth_mm)
roll = math.atan2(cam_q[1][1] - cam_q[0][1], cam_q[1][0] - cam_q[0][0])     # the box's top edge, down to the right
zc = -dir_c
upi = np.array([math.sin(roll), math.cos(roll), 0.0])
yc = nrm(upi - zc * (upi @ zc)); xc = np.cross(yc, zc)
ORIGIN = FRONT - zc * P6.FZ * SCALE6 - yc * P6.YC * SCALE6
eb, ep, eh, _ = P7.module7(M)
eb.matrix_world = P5.frame(ORIGIN, xc, yc, zc) @ Matrix.Scale(SCALE6, 4)
bpy.context.view_layer.update()

# ── the socket: the ledge the plates stand on, the pocket round the module, the board on its roof, the cables ──
MW = np.array(eb.matrix_world.inverted())                # world -> module frame (module units)
KMU = 1.0 / SCALE6                                       # module units per mm
S7.materials(M, P5.principled, P5.textured)
M['ffc6'] = P5.principled('ffc6', 0.05, 0.0, 0.35, spec=0.45)    # the flex, its black coverlay
Wl, Nl = [], []
for name, p_ in PLATES.items():
    if p_.op.any(): Wl.append(p_.wb[p_.op]); Nl.append(p_.wn[p_.op])
Wm = np.vstack(Wl) @ MW[:3, :3].T + MW[:3, 3]
Nm = nrm(np.vstack(Nl) @ MW[:3, :3].T)
RW, RN, RI = S6.rim_ring(Wm, Nm)
# the ledge lies just under the deepest wall foot near it (where two plates meet at the opening, their walls end unevenly)
Wall_all = np.vstack([p_.wb for p_ in PLATES.values()]) @ MW[:3, :3].T + MW[:3, 3]
for i in range(len(RW)):
    d3 = np.linalg.norm(Wall_all - RW[i], axis=1); near_ = Wall_all[d3 < 2.5 * KMU]
    if len(near_):
        dep = float(np.max((RW[i] - near_) @ RN[i]))          # how far the deepest foot nearby is below this ring point
        if dep > 0: RW[i] = RW[i] - RN[i] * dep
sock, (SV, SF) = S6.housing(RW, RN, RI, KMU, M)
STREE = S6.cast_bvh(SV, SF)
print('socket: the seal on the ledge, %d faces' % S7.gasket(sock[0], RW, KMU, M))
sock += S7.ribs(M, S7.RIBS)
brd_obs, BRD = S7.board7(STREE, M, cx=3.5, cz=-8.0, k=KMU)
lid_top = P6.YC + P6.FH + 3.85 + 0.35
TERMS = [np.array([P7.PLUNGER[0] + 0.775, P7.SOL_Y[1] + 0.7, P7.PLUNGER[1] + s_ * 0.55]) for s_ in (-1, 1)]
cab = S7.cables7(dict(M, ffc=M['ffc6']), BRD, KMU, STREE, lid_top, TERMS)
SOCKET_OBS = sock + brd_obs + cab
MWf = np.array(eb.matrix_world)
def to_px(Pm): return project(Pm @ MWf[:3, :3].T + MWf[:3, 3])
json.dump({'plates': {n_: {'top': project(np.array([p_.ob.matrix_world @ v.co for v in p_.ob.data.vertices])[:0]).tolist() if False else
                            project(p_.wb).tolist(), 'op': p_.op.tolist(), 'outline': project(p_.c + p_.Q0 @ p_.E).tolist(),
                            'raw': np.asarray(p_.raw, float).tolist()} for n_, p_ in PLATES.items()},
           'ring': to_px(RW).tolist(), 'f0': to_px(RW - RI * 2.8 * KMU).tolist(), 'f4': to_px(RW + RI * 1.42 * KMU - RN * 0.6 * KMU).tolist()},
          open(os.path.join(OUT, 'socket7-debug.json'), 'w'))
P5.parent_all(SOCKET_OBS, eb)
bpy.context.view_layer.update()
print('socket: ring %d points, ledge z %.1f..%.1f, board under the roof at y %.1f, flex connector at (%.1f %.1f %.1f)' % (
    len(RW), RW[:, 2].min(), RW[:, 2].max(), BRD['roof'][1], *BRD['fpc']))
print('module: scale %.3f, faceplate %.1f mm deep, roll %.1f degrees' % (SCALE6, depth_mm, math.degrees(roll)))
json.dump({'scale': SCALE6, 'front': FRONT.tolist(), 'x': xc.tolist(), 'y': yc.tolist(), 'z': zc.tolist()},
          open(os.path.join(OUT, 'module7.json'), 'w'))


def module_objects():
    out = []
    for o in sc.objects:
        q = o
        while q is not None and q is not eb: q = q.parent
        if q is eb and o.type == 'MESH': out.append(o)
    return out


def world_verts(o):
    mw = np.array(o.matrix_world)
    v = np.array([vv.co[:] for vv in o.data.vertices])
    return v @ mw[:3, :3].T + mw[:3, 3]


if MODE == 'vis':
    # the back wall, point by point: does the camera see it (the first thing a ray from the camera meets)?
    dg = bpy.context.evaluated_depsgraph_get()
    MWb = np.array(eb.matrix_world)
    rows = []
    for y_ in np.arange(S6.ROOF_Y, S6.FLOOR_Y - 0.1, -1.0):
        row = ''
        for x_ in np.arange(S6.BOX_X[0], S6.BOX_X[1] + 0.1, 1.0):
            p_ = MWb[:3, :3] @ np.array([x_, y_, S6.BACK_Z + 0.05]) + MWb[:3, 3]
            d_ = p_ / np.linalg.norm(p_)
            o_ = Vector((0, 0, 0))
            for _k in range(8):              # (her head and eye and the dark under them are cut away round the opening)
                hit_, loc_, nor_, idx_, ob_, _ = sc.ray_cast(dg, o_, Vector(tuple(d_)))
                if hit_ and (ob_.name.startswith('head') or ob_.name.startswith('eye') or ob_.name.startswith('under')):
                    o_ = loc_ + Vector(tuple(d_)) * 0.05; continue
                break
            if not hit_: row += ' '; continue
            lm_ = MW[:3, :3] @ np.array(loc_) + MW[:3, 3]
            if ob_.name.startswith('socket') and abs(lm_[2] - S6.BACK_Z) < 0.6: row += '#'
            elif ob_.name.startswith('socket'): row += '-'
            else: row += '.'
        rows.append('%6.1f %s' % (y_, row))
    print('back wall seen through the opening (# the wall, - the housing elsewhere, . something in front), x from %.1f by 1' % S6.BOX_X[0])
    for r_ in rows: print(r_)
    raise SystemExit


# ── the clash test: every pair of nearby parts, triangle against triangle ──
if MODE in ('dims', 'clash', 's1'):
    dg = bpy.context.evaluated_depsgraph_get()
    sock_set = set(o.name for o in SOCKET_OBS)
    G = {'plates': [p_.ob for p_ in PLATES.values()],
         'socket': [o for o in SOCKET_OBS if o.name.startswith('socket')],
         'board': [o for o in SOCKET_OBS if o.name.startswith('board')],
         'cables': [o for o in SOCKET_OBS if o.name.split('.')[0] in ('flex', 'loom', 'tilt-wire', 'pan-wire', 'lock-wire')],
         'module': [o for o in module_objects() if o.name not in sock_set],
         'fixings': [o for o in sc.objects if o.type == 'MESH' and o.name.split('.')[0] in (
             'plate-screw', 'plate-screw-hex', 'barcode', 'grille-screw', 'grille-screw-hex') or (o.type == 'MESH' and (
                 o.name.startswith('plate-screw') or o.name.startswith('grille-screw')))],
         'grille': [o for o in bpy.data.objects if o.name in ('grille', 'grille-vent')],
         'under': [und]}
    G['fixings'] = list({o.name: o for o in G['fixings']}.values())
    pairs = [('plates', 'plates'), ('plates', 'socket'), ('plates', 'module'), ('plates', 'cables'), ('plates', 'board'),
             ('socket', 'module'), ('socket', 'cables'), ('socket', 'board'), ('board', 'module'), ('board', 'cables'),
             ('cables', 'module'), ('cables', 'cables'), ('under', 'socket'), ('under', 'module'), ('under', 'plates'),
             ('under', 'cables'), ('fixings', 'socket'), ('fixings', 'module'), ('fixings', 'cables'),
             ('grille', 'plates'), ('grille', 'socket'), ('grille', 'module'), ('grille', 'under'), ('fixings', 'fixings')]
    res = S6.clash_test(G, dg, pairs)
    print('clash test: %d objects in %d groups, %d pairs of groups' % (sum(len(v) for v in G.values()), len(G), len(pairs)))

    def designed(a_, b_):
        """the joints that are meant to touch: a screw and the hex socket cut into its own head, the bars of the one etched
        barcode, a cable's end in its connector, a motor's wires in the cap they leave through"""
        base = lambda s_: s_.split('.')[0]
        sfx = lambda s_: s_[len(base(s_)):]
        if base(b_) == base(a_) + '-hex' and sfx(a_) == sfx(b_): return 'a screw and its hex socket'
        if base(a_) == base(b_) + '-hex' and sfx(a_) == sfx(b_): return 'a screw and its hex socket'
        if base(a_) == 'barcode' and base(b_) == 'barcode': return 'bars of the one etched barcode'
        plug = {('board-fpc', 'flex'), ('board-jst', 'loom'), ('tilt-wire', 'tilt-cap'), ('pan-wire', 'pan-tab'),
                ('board-jst2', 'lock-wire'), ('lock-wire', 'sol-term')}
        if {base(a_), base(b_)} == {'socket-rib', 'socket-housing'}: return 'a rib cast with the back wall'
        if {base(a_), base(b_)} == {'pan-damper', 'socket-housing'}: return 'a rubber mount on the back wall'
        if (base(a_), base(b_)) in plug or (base(b_), base(a_)) in plug: return 'a cable in its connector'
        return None
    dj = {}
    for a_, b_, n_, loc in res:
        k_ = designed(a_, b_)
        if k_: dj[k_] = dj.get(k_, 0) + 1
    res = [r_ for r_ in res if not designed(r_[0], r_[1])]
    print('  designed joints (touching by design): %s' % ', '.join('%d x %s' % (v_, k_) for k_, v_ in sorted(dj.items())))
    for a_, b_, n_, loc in res:
        lm = MW[:3, :3] @ loc + MW[:3, 3]; lp = project(loc)
        print('  CLASH %-26s x %-26s %5d triangle pairs, at module (%.1f %.1f %.1f), photo (%.0f %.0f)' % (
            a_, b_, n_, lm[0], lm[1], lm[2], lp[0], lp[1]))
    if not res: print('  no clashes')
    if os.environ.get('CLASH_DETAIL'):
        for a_, b_, ca, cb, TA, TB in S6.SAMPLES:
            if a_ == 'plate-lower' and b_ == 'socket-housing':
                for q_ in range(len(TA)):
                    print('      tri a', ' '.join('(%.0f %.0f %.2f)' % (*project(v_), -v_[2]) for v_ in TA[q_]), ' b', ' '.join('(%.0f %.0f %.2f)' % (*project(v_), -v_[2]) for v_ in TB[q_]))
            if a_.startswith('plate') or b_.startswith('plate'):
                pa = project(ca); pb = project(cb)
                print('   detail %s x %s' % (a_, b_))
                for q_ in range(0, len(ca), max(1, len(ca) // 8)):
                    print('      a px (%.0f %.0f) depth %.2f   b px (%.0f %.0f) depth %.2f' % (pa[q_][0], pa[q_][1], -ca[q_][2],
                                                                                         pb[q_][0], pb[q_][1], -cb[q_][2]))
    # her head: only where it is not cut away (seen from the camera) counts
    HOLE_ARR = hole_mask()
    htree = BVHTree.FromPolygons([tuple(v) for v in HV], [tuple(t) for t in HF])
    hc = project(HV[HF].mean(1))
    def in_hole(fi):
        u_, v_ = hc[fi]; x_, y_ = int(u_ - BX0), int(v_ - BY0)
        return 0 <= y_ < HOLE_ARR.shape[0] and 0 <= x_ < HOLE_ARR.shape[1] and HOLE_ARR[y_, x_] > 0
    nh = 0
    for gname in ('socket', 'board', 'cables', 'module'):
        for o in G[gname]:
            V_, T_ = S6.world_tris(o, dg)
            if not len(T_): continue
            ov = htree.overlap(BVHTree.FromPolygons([tuple(v) for v in V_], T_))
            if not ov: continue
            vis = sum(1 for fi, _ in ov if not in_hole(fi))
            print('  head x %-26s %5d triangle pairs, %d where her skin is not cut away' % (o.name, len(ov), vis))
            nh += vis
    print('  head: %d visible clashes' % nh)
    # inside the module: the gimbal's own joints (shafts in bores, screws in their parts), listed for the record
    if True:
        res2 = S6.clash_test({'module': G['module']}, dg, [('module', 'module')])
        print('  module joints: %d touching pairs: %s' % (len(res2), ', '.join('%s/%s' % (a_, b_) for a_, b_, _, _ in res2)))
    if MODE == 'clash': raise SystemExit

if MODE == 'dims':
    print('rim R0: camera depth %.1f to %.1f mm' % (-R0[:, 2].max(), -R0[:, 2].min()))
    Rm = R0 @ MW[:3, :3].T + MW[:3, 3]
    for k_ in range(0, len(Rm), 3): print('   rim %3d px (%6.0f %6.0f)  m (%6.1f %6.1f %6.1f)' % (k_, op[k_][0], op[k_][1], *Rm[k_]))
    print('rim in module units: x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f' % (Rm[:, 0].min(), Rm[:, 0].max(), Rm[:, 1].min(),
                                                                     Rm[:, 1].max(), Rm[:, 2].min(), Rm[:, 2].max()))
    allv = []
    for o in module_objects():
        v = world_verts(o) @ MW[:3, :3].T + MW[:3, 3]; allv.append(v)
        print('  %-22s x %6.1f..%6.1f  y %6.1f..%6.1f  z %6.1f..%6.1f' % (o.name[:22], v[:, 0].min(), v[:, 0].max(), v[:, 1].min(),
                                                                       v[:, 1].max(), v[:, 2].min(), v[:, 2].max()))
    v = np.vstack(allv)
    print('module all: x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f (module units; x %.3f mm each)' % (
        v[:, 0].min(), v[:, 0].max(), v[:, 1].min(), v[:, 1].max(), v[:, 2].min(), v[:, 2].max(), SCALE6))
    # the plates' open-edge walls, in module units
    for name, p_ in PLATES.items():
        v = world_verts(p_.ob) @ MW[:3, :3].T + MW[:3, 3]
        print('  plate %-10s z %6.1f..%6.1f' % (name, v[:, 2].min(), v[:, 2].max()))
    raise SystemExit


# ═══════════════════════════════ renders ═══════════════════════════════
VIEW = (1700, 145, 3600, 1748)


def view(pct, box=VIEW):
    X0, Y0, X1, Y1 = box
    sc.render.border_min_x, sc.render.border_max_x = X0 / L.W, X1 / L.W
    sc.render.border_min_y, sc.render.border_max_y = 1 - Y1 / L.H, 1 - Y0 / L.H
    sc.render.resolution_percentage = pct


if MODE == 'wb':
    sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'MATERIAL'
    sc.display.shading.show_cavity = True
    for m in bpy.data.materials:
        b = m.node_tree.nodes.get('Principled BSDF') if m.use_nodes else None
        if b is not None: m.diffuse_color = b.inputs['Base Color'].default_value[:]
    M['sk'].diffuse_color = (0.6, 0.5, 0.45, 1); skin_m.diffuse_color = (0.7, 0.6, 0.55, 1)
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_depth = '8'
    sc.render.film_transparent = False
    view(40)
    render(os.path.join(OUT, 'wb7.png'))
    raise SystemExit

if MODE == 'preview':
    view(40)
    render(os.path.join(OUT, 'preview7.exr'))
    raise SystemExit

if MODE == 'zoom':                       # a box of the photo at full size: argv[5] = "x0,y0,x1,y1"
    view(100, tuple(int(v) for v in argv[5].split(',')))
    if len(argv) > 6:                    # argv[6]: names to hide, comma separated (prefixes)
        for o in sc.objects:
            if any(o.name.startswith(h) for h in argv[6].split(',')): o.hide_render = True
    render(os.path.join(OUT, 'zoom7.exr'))
    raise SystemExit

render(os.path.join(OUT, 's1.exr'))

# the mask: red her skin, blue the skin plates, green everything else (no light: emission)
def emit(name, col):
    m = bpy.data.materials.new(name); m.use_nodes = True
    n = m.node_tree.nodes; l = m.node_tree.links
    for x in list(n): n.remove(x)
    out = n.new('ShaderNodeOutputMaterial'); em = n.new('ShaderNodeEmission'); em.inputs['Color'].default_value = col
    l.new(em.outputs[0], out.inputs['Surface'])
    return m


sc.world = None
for o in sc.objects:
    if o.type == 'LIGHT': o.hide_render = True
sc.cycles.samples = 16; sc.cycles.use_denoising = False; sc.render.filter_size = 1.0
red = masked_material('mred', lambda nm: emit(nm, (1, 0, 0, 1)), HOLE)
blue = emit('mblue', (0, 0, 1, 1)); green = emit('mgreen', (0, 1, 0, 1))
green_u = masked_material('mgreenu', lambda nm: emit(nm, (0, 1, 0, 1)), OPEN_IMG)
for o in sc.objects:
    if o.type != 'MESH': continue
    if o == head or o in eyes:
        o.data.materials[0] = red
    elif o.name.startswith('under'):
        o.data.materials[0] = green
    else:
        for i in range(len(o.data.materials)):
            mi = o.data.materials[i]
            o.data.materials[i] = blue if mi is not None and mi.get('cls') == 'skinplate' else green
render(os.path.join(OUT, 'mask.exr'))
