"""Dystopia, Home round 5: the socket side built in 3D on her fitted head and rendered through the photo's own camera.

  "C:/Program Files/Blender Foundation/Blender 4.2/blender.exe" -b --factory-startup -P tools/dystopia/scene5.py -- \\
      <mode> <face5.npz> <out dir> [samples] [albedo.png]

modes
  aux    the bare head's camera-space position and normal over the band (aux-pos.exr, aux-nor.exr), for comp5.py
  s0     the bare head, plain white, lit as the photo is (s0.exr)
  s1     the same head with everything on it (s1.exr): the socket's rim, port ring and struts, the gimbal and its drives,
         the camera module, the cables, the opened hatches (their skin from albedo.png, which comp5.py makes from s0),
         the brow steel, the tag and the film
  mask   which pixels of s1 are her skin (red: comp5.py keeps the photo there, times s1/s0) and which are parts (green)

Units are mm. The camera sits at the origin looking down -z (x right, y up) with the photo's focal length (fit5.py); the
renders cover the band only (rows 145 to 1748, full width), as linear half-float EXR. Light: a soft window where the
catchlights put it (a 700 x 500 mm panel 1.4 m out), and a dim room, brighter overhead."""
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
ALBEDO = argv[4] if len(argv) > 4 else None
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
sc.cycles.diffuse_bounces = 3; sc.cycles.transparent_max_bounces = 16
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




# ═══════════════════════════════ seams, s1 and its passes: everything on her face ═══════════════════════════════
import parts5 as P
from mathutils.geometry import delaunay_2d_cdt


def chaikin(poly, n=2, closed=True):
    Q = np.asarray(poly, float)
    for _ in range(n):
        R_ = np.roll(Q, -1, 0) if closed else Q[1:]
        A = Q if closed else Q[:-1]
        S = np.empty((2 * len(A), 2)); S[0::2] = 0.75 * A + 0.25 * R_; S[1::2] = 0.25 * A + 0.75 * R_
        Q = S if closed else np.vstack([Q[:1], S, Q[-1:]])
    return Q


def resample(poly, step, closed=True):
    Q = np.asarray(poly, float)
    if closed: Q = np.vstack([Q, Q[:1]])
    seg = np.linalg.norm(np.diff(Q, axis=0), axis=1); s = np.concatenate([[0], np.cumsum(seg)])
    n = max(int(s[-1] / step), 4)
    t = np.linspace(0, s[-1], n, endpoint=not closed)
    return np.stack([np.interp(t, s, Q[:, k]) for k in range(Q.shape[1])], 1)


def densify(loop, step):
    """a closed loop with every side cut into pieces no longer than step, its corners kept"""
    out = []
    for i in range(len(loop)):
        a, b = loop[i], loop[(i + 1) % len(loop)]
        k = max(int(np.ceil(np.linalg.norm(b - a) / step)), 1)
        for j in range(k): out.append(a + (b - a) * j / k)
    return np.array(out)


def smooth_loop(A, k=2, closed=True):
    A = np.asarray(A, float).copy()
    for _ in range(k):
        if closed: A = (np.roll(A, 1, 0) + 2 * A + np.roll(A, -1, 0)) / 4
        else: A[1:-1] = (A[:-2] + 2 * A[1:-1] + A[2:]) / 4
    return A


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


# ── the closed panels' seams: each side a section of her face (the plane through its two ends and their mean normal), so
#    the seams bend with her face; written as photo pixels for comp5.py ──
if MODE == 'seams':
    import json

    def section(A, B, n=40):
        A, B = np.asarray(A, float), np.asarray(B, float)
        straight = [tuple(A + (B - A) * t) for t in np.linspace(0, 1, n)]
        ha, hb = surf(*A), surf(*B)
        if ha is None or hb is None: return straight
        (PA, nA), (PB, nB) = ha, hb
        nav = nrm(nA + nB); out = []
        for k, t in enumerate(np.linspace(0, 1, n)):
            Q = PA + t * (PB - PA)                       # on the chord: her face is the nearest hit along the normal
            hits = [BVH.ray_cast(Vector(Q), Vector(sg * nav), 15.0) for sg in (1, -1)]
            hits = [h_ for h_ in hits if h_[0] is not None]
            if not hits: out.append(straight[k]); continue
            out.append(tuple(project(np.array(min(hits, key=lambda h_: h_[3])[0]))))
        out[0], out[-1] = tuple(A), tuple(B)
        # where the section runs past the nose's wing it can jump between surfaces: keep its bend, not its jumps
        off = np.array(out) - np.array(straight)
        lim = 0.06 * np.linalg.norm(B - A)
        for _ in range(3):
            med = np.array([np.median(off[max(i - 3, 0):i + 4], axis=0) for i in range(n)])
            off = np.clip(med, -lim, lim)
        tt = np.linspace(0, 1, n); Bm = np.stack([tt * (1 - tt), tt * tt * (1 - tt)], 1)
        co = np.linalg.lstsq(Bm, off, rcond=None)[0]
        return [tuple(p) for p in np.array(straight) + Bm @ co]
    res = {}
    for name, (poly, filmed) in L.PANELS.items():
        res[name] = {'filmed': filmed,
                     'edges': [[list(map(float, p)) for p in section(poly[i], poly[(i + 1) % len(poly)])] for i in range(len(poly))],
                     'corners': [list(map(float, p)) for p in poly]}
    json.dump(res, open(os.path.join(OUT, 'seams5.json'), 'w'))
    print('written', os.path.join(OUT, 'seams5.json'))
    raise SystemExit


# ── the smooth cover over the socket (a quadratic fit to her face there, the eye's hollow left out), and the socket's
#    frame: SO where the camera's axis meets it, SN its normal, SU and SV across it (towards the temple, and up) ──
def cover_fit():
    poly = chaikin(L.OPENING, 2)
    xs, ys = np.meshgrid(np.arange(poly[:, 0].min(), poly[:, 0].max(), 28), np.arange(poly[:, 1].min(), poly[:, 1].max(), 28))
    pts = np.stack([xs.ravel(), ys.ravel()], 1); pts = pts[inside_poly(pts, poly)]
    Q = np.array([h[0] for h in (surf(u, v) for u, v in np.vstack([pts, resample(poly, 30)])) if h is not None])
    c = Q.mean(0); _, _, vt = np.linalg.svd(Q - c); n0 = vt[2]; n0 = n0 if n0 @ (-c) > 0 else -n0
    eu = nrm(np.array([1.0, 0, 0]) - n0[0] * n0); ev = np.cross(n0, eu)
    keep = np.ones(len(Q), bool)
    for _ in range(4):
        a, b = (Q - c) @ eu, (Q - c) @ ev; hgt = (Q - c) @ n0
        X = np.stack([np.ones_like(a), a, b, a * a, a * b, b * b], 1)
        co = np.linalg.lstsq(X[keep], hgt[keep], rcond=None)[0]
        keep = (hgt - X @ co) > -2.0
    print('cover: %d points, %d kept' % (len(Q), keep.sum()))
    return c, eu, ev, n0, co


CV = cover_fit()


def cover_g(Q):
    c, eu, ev, n0, co = CV
    a, b = (Q - c) @ eu, (Q - c) @ ev
    h = co[0] + co[1] * a + co[2] * b + co[3] * a * a + co[4] * a * b + co[5] * b * b
    return (Q - c) @ n0 - h, co[1] + 2 * co[3] * a + co[4] * b, co[2] + co[4] * a + 2 * co[5] * b


def cover_normal(Q):
    c, eu, ev, n0, _ = CV
    _, ha, hb = cover_g(np.atleast_2d(Q))
    return nrm(n0[None] - ha[:, None] * eu[None] - hb[:, None] * ev[None])


def ray_cover(u, v):
    d = nrm(L.ray(u, v)); t = CV[0] @ CV[3] / (d @ CV[3])
    for _ in range(12):
        g = cover_g(np.atleast_2d(t * d))[0][0]; g2 = cover_g(np.atleast_2d((t + 0.01) * d))[0][0]
        t -= g / ((g2 - g) / 0.01)
    return t * d


SO = ray_cover(*L.MODULE_C); SN = cover_normal(SO)[0]
SU = nrm(np.array([1.0, 0, 0]) - SN[0] * SN); SV = np.cross(SN, SU)
print('socket: centre %s mm, normal %s (%.0f degrees from the view)' % (np.round(SO, 1), np.round(SN, 3),
                                                                          math.degrees(math.acos(-nrm(SO) @ SN))))


def lift(st):
    """socket-plane (s, t) mm -> the point on the cover over it"""
    st = np.atleast_2d(np.asarray(st, float))
    Q = SO[None] + st[:, 0:1] * SU[None] + st[:, 1:2] * SV[None]
    lam = np.zeros(len(Q))
    for _ in range(8):
        g = cover_g(Q + lam[:, None] * SN[None])[0]; g2 = cover_g(Q + (lam[:, None] + 0.01) * SN[None])[0]
        lam -= g / ((g2 - g) / 0.01)
    return Q + lam[:, None] * SN[None]


def to_st(X):
    X = np.atleast_2d(X) - SO[None]
    return np.stack([X @ SU, X @ SV, X @ SN], 1)


def to3(st, h):
    st = np.atleast_2d(st); h = np.broadcast_to(np.asarray(h, float), (len(st),))
    return SO[None] + st[:, 0:1] * SU[None] + st[:, 1:2] * SV[None] + h[:, None] * SN[None]


def face_point(u, v):
    """photo pixel -> point and normal on her face; the cover's where the mesh is open (the eye) or sinks well under it"""
    h = surf(u, v)
    if h is not None and cover_g(np.atleast_2d(h[0]))[0][0] > -2.5: return h
    X = ray_cover(u, v); return X, cover_normal(X)[0]


def heights(st):
    """socket-plane (s, t) mm -> the height (along SN) of her face there; under the open eye, the cover's less 1 mm"""
    st = np.atleast_2d(st); hc = (lift(st) - SO) @ SN; out = np.empty(len(st))
    for i, (s, t) in enumerate(st):
        loc, nor, idx, dist = BVH.ray_cast(Vector(SO + s * SU + t * SV + 40.0 * SN), Vector(-SN), 120.0)
        out[i] = max(40.0 - dist if loc is not None else -1e9, hc[i] - 1.0)
    return out


def rot_about(A, u, ang):
    return Matrix.Translation(Vector(A)) @ Matrix.Rotation(math.radians(ang), 4, Vector(u)) @ Matrix.Translation(-Vector(A))


def ray_poly(o, d, Q):
    """the first crossing (t > 0) of the ray o + t d with a closed polygon: (t, side index, fraction along it)"""
    best = (1e9, -1, 0.0)
    for i in range(len(Q)):
        a, b = Q[i], Q[(i + 1) % len(Q)]; e = b - a; r = a - o
        den = -d[0] * e[1] + e[0] * d[1]
        if abs(den) < 1e-12: continue
        t = (-r[0] * e[1] + e[0] * r[1]) / den; u = (d[0] * r[1] - d[1] * r[0]) / den
        if 0 <= u < 1 and 1e-9 < t < best[0]: best = (t, i, u)
    return best


# ── the opening: her face along the outline (rounded a little at its corners, as a cutter would leave it) ──
OPEN_PX = resample(chaikin(L.OPENING, 2), 9.0)
_fp = [face_point(u, v) for u, v in OPEN_PX]
OPEN_X = np.array([p[0] for p in _fp]); OPEN_N = nrm(smooth_loop(np.array([p[1] for p in _fp]), 8))
OPEN_ST = to_st(OPEN_X)[:, :2]
if area2(OPEN_ST) < 0:                              # counter-clockwise seen from the front
    OPEN_PX, OPEN_X, OPEN_N, OPEN_ST = OPEN_PX[::-1].copy(), OPEN_X[::-1].copy(), OPEN_N[::-1].copy(), OPEN_ST[::-1].copy()
HATCH_IN = 0.65                                     # mm: the hatches' outer edges inside the opening's edge
SKIN_T, MOULD_T = 1.1, 0.9                          # the hatches' skin shell and the moulding under it
CUT_W = 0.55                                        # half the cut between two hatches


def offset_loop(Q, d):
    """a counter-clockwise loop moved d inwards"""
    t = np.roll(Q, -1, 0) - np.roll(Q, 1, 0); t = t / np.linalg.norm(t, axis=1, keepdims=True)
    return Q + d * np.stack([-t[:, 1], t[:, 0]], 1)


def inset_loop(loop, d, step=0.3):
    """a counter-clockwise outline moved d inwards, the points that fold over at its sharp corners dropped"""
    D = densify(np.asarray(loop, float), step)
    Q = offset_loop(D, d)
    dist = np.min(np.linalg.norm(Q[:, None, :] - D[None, :, :], axis=2), axis=1)
    return Q[dist > 0.9 * d]


INSET = offset_loop(OPEN_ST, HATCH_IN)
SN_, ST_, TT_, TB_ = L.APERTURE                   # the camera's window: nose side, temple side, top, bottom


def clip_half(loop, flags, n, c):
    """Sutherland-Hodgman against the half-plane p . n >= c, keeping which points are the loop's own (not new crossings)"""
    out, of = [], []
    for k in range(len(loop)):
        a, b = loop[k - 1], loop[k]; fa, fb = flags[k - 1], flags[k]
        ia, ib = a @ n >= c, b @ n >= c
        if ib:
            if not ia: out.append(a + (b - a) * (c - a @ n) / ((b - a) @ n)); of.append(False)
            out.append(b); of.append(fb)
        elif ia:
            out.append(a + (b - a) * (c - a @ n) / ((b - a) @ n)); of.append(False)
    return out, of


HALF = {  # each hatch: the half-planes (n, c) it keeps, p . n >= c
    'lid': [((0, 1), TT_ + CUT_W)],
    'cheek': [((0, -1), TB_ + CUT_W)],
    'nose': [((-1, 0), SN_), ((0, -1), -(TT_ - CUT_W)), ((0, 1), -(TB_ - CUT_W))],
    'temple': [((1, 0), ST_), ((0, -1), -(TT_ - CUT_W)), ((0, 1), -(TB_ - CUT_W))],
}


def hatch_outline(name):
    """the hatch, counter-clockwise, and the indices of its outer edge (the run along the opening's inset edge)"""
    loop, flags = list(INSET), [True] * len(INSET)
    for n_, c in HALF[name]:
        loop, flags = clip_half(loop, flags, np.array(n_, float), c)
    m = len(loop); best, start = 0, 0
    for k in range(m):                                    # the longest cyclic run of the loop's own points
        if flags[k] and not flags[k - 1]:
            j = k
            while flags[j % m] and j - k < m: j += 1
            if j - k > best: best, start = j - k, k
    outer = [(start - 1) % m] + [(start + i) % m for i in range(best)] + [(start + best) % m]
    return np.array(loop), outer


def tri_patch(loop, step=0.5):
    """a counter-clockwise outline filled with near-even triangles: (points, triangles, the outline's indices in order)"""
    B = densify(loop, step * 0.9)
    lo, hi = B.min(0), B.max(0)
    gx, gy = np.meshgrid(np.arange(lo[0], hi[0], step), np.arange(lo[1], hi[1], step * 0.866))
    gx = gx + (np.arange(gx.shape[0])[:, None] % 2) * step / 2
    G = np.stack([gx.ravel(), gy.ravel()], 1); G = G[inside_poly(G, B)]
    if len(G):
        dmin = np.min(np.linalg.norm(G[:, None, :] - B[None, :, :], axis=2), axis=1); G = G[dmin > step * 0.45]
    V = [Vector((float(x), float(y))) for x, y in np.vstack([B, G])]
    vo, eo, fo, ov, oe, of = delaunay_2d_cdt(V, [], [list(range(len(B)))], 1, 1e-6)
    pts = np.array([(v.x, v.y) for v in vo])
    inv = {}
    for j, orig in enumerate(ov):
        for o in orig: inv[o] = j
    return pts, [tuple(f) for f in fo], [inv[i] for i in range(len(B))], B


def smooth_heights(h, faces, n, it=2):
    nb = [set() for _ in range(n)]
    for f in faces:
        for a in f:
            nb[a].update(f)
    for _ in range(it):
        h = np.array([0.5 * h[i] + 0.5 * np.mean([h[j] for j in nb[i]]) for i in range(n)])
    return h


def path_frames(X):
    T = nrm(np.gradient(X, axis=0)); side = nrm(np.cross(SN[None], T)); return side, np.tile(SN, (len(X), 1))


def rib_path(st0, st1, region, step=0.35):
    """the longest run of the segment st0 -> st1 inside region"""
    k = max(int(np.linalg.norm(np.subtract(st1, st0)) / step), 2)
    S = np.array([np.asarray(st0) + (np.asarray(st1) - np.asarray(st0)) * t for t in np.linspace(0, 1, k)])
    ins = inside_poly(S, region); best, cur = (0, 0), None
    for i, f in enumerate(list(ins) + [False]):
        if f and cur is None: cur = i
        if not f and cur is not None:
            if i - cur > best[1] - best[0]: best = (cur, i)
            cur = None
    return S[best[0]:best[1]]


# ═══════════════════ materials ═══════════════════
M = P.build_materials()


def own(name, base, metal, rough, spec=0.5, cls='part', bump=0.0, scale=4.0, rough_var=0.0, grime=0.0):
    m = P.principled(name, base, metal, rough, spec=spec, cls=cls)
    if bump or rough_var or grime: P.textured(m, scale=scale, bump=bump, rough_var=rough_var, grime=grime)
    return m


M['lip'] = own('lip', 0.07, 1.0, 0.34, bump=0.06, scale=5.0, rough_var=0.06, grime=0.3)     # dark, anodised
M['cavity'] = own('cavity', 0.018, 0.0, 0.66, spec=0.3, bump=0.15, scale=1.2, grime=0.4)   # moulded, black
M['mould'] = own('mould', 0.16, 0.0, 0.52, spec=0.45, bump=0.05, scale=7.0, rough_var=0.05, grime=0.25)
M['hedge'] = own('hedge', (0.52, 0.42, 0.38, 1), 0.0, 0.6, spec=0.3)                       # the skin shell's cut edge
M['hinge'] = P.turned('hinge', 0.30, 0.55, aniso=0.3)                                     # the hinges: dull steel


def hatch_skin():
    """her own skin on the hatches: comp5.py's albedo (the photo, the eye filled, over s0), through the closed position's
    projection; diffuse only, as s0's white skin is"""
    m = bpy.data.materials.new('hskin'); m.use_nodes = True
    n = m.node_tree.nodes; l = m.node_tree.links
    for x in list(n): n.remove(x)
    out = n.new('ShaderNodeOutputMaterial'); df = n.new('ShaderNodeBsdfDiffuse'); df.inputs['Roughness'].default_value = 0.0
    df.inputs['Color'].default_value = (0.45, 0.45, 0.45, 1)
    if ALBEDO and os.path.exists(ALBEDO):
        uv = n.new('ShaderNodeUVMap'); uv.uv_map = 'proj'
        tx = n.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(ALBEDO); tx.extension = 'EXTEND'
        tx.image.colorspace_settings.name = 'Non-Color'
        l.new(uv.outputs[0], tx.inputs[0]); l.new(tx.outputs['Color'], df.inputs['Color'])
    l.new(df.outputs[0], out.inputs['Surface'])
    m['cls'] = 'hatch'
    return m


M['hskin'] = hatch_skin()


def brow_material():
    """worn steel: brushed along the brow (UV 'along'), its polish uneven, fine scratches, dirt in the hollows"""
    m = P.principled('brow', 0.62, 1.0, 0.45, aniso=0.8)
    n = m.node_tree.nodes; l = m.node_tree.links; b = n['Principled BSDF']
    b.inputs['Anisotropic Rotation'].default_value = 0.25     # the window's reflection drawn out along the brow, not in blocks
    uv = n.new('ShaderNodeUVMap'); uv.uv_map = 'along'
    tg = n.new('ShaderNodeTangent'); tg.direction_type = 'UV_MAP'; tg.uv_map = 'along'
    l.new(tg.outputs['Tangent'], b.inputs['Tangent'])
    sep = n.new('ShaderNodeSeparateXYZ'); l.new(uv.outputs['UV'], sep.inputs[0])

    def vec(ku, kv):
        mu = n.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = ku; l.new(sep.outputs['X'], mu.inputs[0])
        mv = n.new('ShaderNodeMath'); mv.operation = 'MULTIPLY'; mv.inputs[1].default_value = kv; l.new(sep.outputs['Y'], mv.inputs[0])
        cv = n.new('ShaderNodeCombineXYZ'); l.new(mu.outputs[0], cv.inputs[0]); l.new(mv.outputs[0], cv.inputs[1])
        return cv.outputs[0]
    # uneven polish: patches along the brow
    pn = n.new('ShaderNodeTexNoise'); pn.inputs['Scale'].default_value = 1.0; pn.inputs['Detail'].default_value = 4
    l.new(vec(9.0, 1.6), pn.inputs['Vector'])
    rr = n.new('ShaderNodeMapRange'); rr.inputs['From Min'].default_value = 0.35; rr.inputs['From Max'].default_value = 0.65
    rr.inputs['To Min'].default_value = 0.38; rr.inputs['To Max'].default_value = 0.62
    l.new(pn.outputs['Fac'], rr.inputs['Value']); l.new(rr.outputs['Result'], b.inputs['Roughness'])
    # scratches: streaks along it
    sn = n.new('ShaderNodeTexNoise'); sn.inputs['Scale'].default_value = 1.0; sn.inputs['Detail'].default_value = 14
    l.new(vec(30.0, 420.0), sn.inputs['Vector'])
    bm = n.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = 0.22; bm.inputs['Distance'].default_value = 0.01
    l.new(sn.outputs['Fac'], bm.inputs['Height']); l.new(bm.outputs['Normal'], b.inputs['Normal'])
    # tone: a little darker where it is dirty (the hollows, and patches)
    ao = n.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 1.5
    dn = n.new('ShaderNodeTexNoise'); dn.inputs['Scale'].default_value = 1.0; dn.inputs['Detail'].default_value = 6
    l.new(vec(5.0, 2.5), dn.inputs['Vector'])
    mx = n.new('ShaderNodeMath'); mx.operation = 'MULTIPLY'; l.new(ao.outputs['AO'], mx.inputs[0]); l.new(dn.outputs['Fac'], mx.inputs[1])
    cr = n.new('ShaderNodeMapRange'); cr.inputs['From Min'].default_value = 0.2; cr.inputs['From Max'].default_value = 0.6
    cr.inputs['To Min'].default_value = 0.30; cr.inputs['To Max'].default_value = 0.66
    l.new(mx.outputs[0], cr.inputs['Value'])
    cc = n.new('ShaderNodeCombineColor')
    for i in range(3): l.new(cr.outputs['Result'], cc.inputs[i])
    l.new(cc.outputs[0], b.inputs['Base Color'])
    return m


M['brow'] = brow_material()
M['film'] = P.principled('film', 0.0, 0.0, 0.07, spec=0.9, cls='film')
M['film'].node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value = 1.6
M['tab'] = own('tab', 0.24, 0.0, 0.45, spec=0.4, bump=0.04, scale=12.0)
M['eyeskin'] = skin_material('eyeskin')


# ═══════════════════ her head, the opening cut out of it ═══════════════════
hole = polygon_mask(chaikin(L.OPENING, 2), BX1 - BX0, BY1 - BY0, BX0, BY0).astype(np.float32)
HOLE = image_from('hole', hole)
head = head_object(skin_material('skin', HOLE))
eyes = eye_objects(M['eyeskin'], 'R')                      # her real eye; the left one is gone


# ═══════════════════ the lip round the opening, its gasket, and the cavity behind ═══════════════════
T_ = nrm(np.roll(OPEN_X, -1, 0) - np.roll(OPEN_X, 1, 0))
SIDE = nrm(np.cross(OPEN_N, T_))                      # inwards (the loop runs counter-clockwise seen from the front)
SIDE = SIDE * np.sign(np.sum((SO[None] - OPEN_X) * SIDE, 1))[:, None]
LIP = [(-0.8, -0.7), (-0.8, -0.15), (-0.4, -0.02), (-0.12, 0.1), (0.12, 0.17), (0.36, 0.13), (0.5, -0.02), (0.56, -0.3),
       (0.6, -2.0), (1.05, -2.0), (1.05, -2.45), (1.75, -2.45), (1.75, -2.0), (2.3, -2.0), (2.35, -2.12), (2.35, -3.6),
       (-0.8, -3.6)]
V, F = P.sweep(OPEN_X, SIDE, OPEN_N, LIP, closed_path=True)
lip = P.place('lip', V, F, M['lip'], sharp=40.0)
V, F = P.sweep(OPEN_X + 1.4 * SIDE - 2.2 * OPEN_N, SIDE, OPEN_N, P.circle(0.24, 10), closed_path=True)
P.place('lip-gasket', V, F, M['rubber'], sharp=None)
# the cavity: from the lip's inner wall down and in to a back plate 37 mm under the face, where the camera's base stands
S0 = OPEN_X + 2.35 * SIDE - 3.6 * OPEN_N
st0 = to_st(S0)
H_BACK = -P.PORT_Z - 28.9                                  # the pivot is PORT_Z under the face; the base's feet 28.9 under that
rings = []
for tau in np.linspace(0, 1, 9):
    e = tau ** 0.8
    rings.append(to3(st0[:, :2] * (1 - 0.2 * e), st0[:, 2] * (1 - tau) + H_BACK * tau))
nr, nl = len(rings), len(S0)
V = np.vstack(rings + [to3(np.zeros((1, 2)), [H_BACK])])
F = [(r * nl + i, r * nl + (i + 1) % nl, (r + 1) * nl + (i + 1) % nl, (r + 1) * nl + i) for r in range(nr - 1) for i in range(nl)]
F += [((nr - 1) * nl + i, nr * nl, (nr - 1) * nl + (i + 1) % nl) for i in range(nl)]
P.place('cavity', V, F, M['cavity'], sharp=50.0)


# ═══════════════════ the struts under the cuts ═══════════════════
STRUT = [(-0.25, -0.3), (0.25, -0.3), (0.25, -2.05), (1.3, -2.05), (1.3, -2.55), (0.45, -2.55), (0.45, -4.4),
         (-0.45, -4.4), (-0.45, -2.55), (-1.3, -2.55), (-1.3, -2.05), (-0.25, -2.05)]
for sgn_t, tt in ((1, TT_), (-1, -TB_)):
    for sgn_s, ss in ((-1, -SN_), (1, ST_)):
        d = np.array([sgn_s, 0.0])
        r1 = ray_poly(np.array([0.0, tt]), d, OPEN_ST)[0] + 0.6
        st = np.stack([np.linspace(ss - sgn_s * 0.4, sgn_s * r1, 40), np.full(40, tt)], 1)
        X = to3(st, heights(st)); side, up = path_frames(X)
        V, F = P.sweep(X, side, up, STRUT)
        P.place('strut', V, F, M['anod_m'], sharp=40.0)


# ═══════════════════ the hatches ═══════════════════
KR, KL, KG = 0.75, 2.4, 0.15                    # knuckle radius, length, the gap between knuckles


def hinge_parts(H, ax, inward, missing=False):
    """three knuckles on ax through H: the middle one on a lug in the lip (fixed), the outer two on straps over the
    hatch's skin; the pin through them. Returns (moving, fixed)"""
    mov, fix = [], []
    up = nrm(SN - ax * (SN @ ax))
    inward = nrm(inward - ax * (inward @ ax) - up * (inward @ up))
    kprof = [(0.33, -KL / 2), (KR - 0.1, -KL / 2), (KR, -KL / 2 + 0.1), (KR, KL / 2 - 0.1), (KR - 0.1, KL / 2), (0.33, KL / 2)]
    for k, off in enumerate((-(KL + KG), 0.0, KL + KG)):
        if missing and k != 1: continue
        c = H + ax * off
        kn = P.turn('knuckle', kprof, M['hinge'], P.axis_frame(c, ax), 40, closed=True)
        if k == 1:
            fix.append(kn)
            fix.append(P.prism('lug', [(-KL / 2 + 0.05, -0.1), (KL / 2 - 0.05, -0.1), (KL / 2 - 0.05, 1.1), (-KL / 2 + 0.05, 1.1)],
                               -2.0, -0.35, M['lip'], P.frame(c, ax, -inward, up), bevel=0.06))
        else:
            st_ = P.prism('strap', [(-KL / 2, 0.0), (KL / 2, 0.0), (KL / 2, 3.4), (-KL / 2, 3.4)], -0.16, 0.12, M['hinge'],
                          P.frame(c, ax, inward, up), bevel=0.04)
            mov += [kn, st_]
    e = (KL / 2 + 0.15) if missing else (1.5 * KL + KG + 0.12)
    fix.append(P.turn('pin', [(0, -e - 0.12), (0.42, -e - 0.12), (0.42, -e), (0.3, -e), (0.3, e), (0.42, e), (0.42, e + 0.12),
                              (0, e + 0.12)], M['hinge'], P.axis_frame(H, ax), 24))
    return mov, fix


def build_hatch(name, opened):
    loop, outer = hatch_outline(name)
    pts, tris, bidx, B = tri_patch(loop, 0.5)
    h = smooth_heights(heights(pts), tris, len(pts), 2)
    n = len(pts)
    T = to3(pts, h); Mi = to3(pts, h - SKIN_T); Bo = to3(pts, h - SKIN_T - MOULD_T)
    V = np.vstack([T, Mi, Bo]); F, fm = [], []
    for f in tris: F.append(f); fm.append(0)
    for f in tris: F.append(tuple(2 * n + k for k in f[::-1])); fm.append(2)
    for k in range(len(bidx)):
        a, b = bidx[k], bidx[(k + 1) % len(bidx)]
        F.append((a, n + a, n + b, b)); fm.append(1)
        F.append((n + a, 2 * n + a, 2 * n + b, n + b)); fm.append(2)
    ob = mk('hatch-' + name, V, F, None, sharp=40.0, mats=[M['hskin'], M['hedge'], M['mould']], fmat=fm)
    proj_uv(ob)
    obs = [ob]
    hb = lambda st: heights(st) - SKIN_T - MOULD_T
    # under the moulding: a tongue round its edge (it presses into the lip's gasket), and ribs, across and along
    tl = inset_loop(loop, 0.75)
    X = to3(tl, hb(tl)); side, up = path_frames(np.vstack([X[-1:], X, X[:1]]))
    V, F = P.sweep(X, side[1:-1], up[1:-1], [(-0.22, 0.05), (0.22, 0.05), (0.22, -0.45), (-0.22, -0.45)], closed_path=True)
    obs.append(P.place('tongue', V, F, M['mould'], sharp=40.0))
    region = inset_loop(loop, 1.15)
    # ribs: one from the hinge to the free edge, two across
    O_ = np.array([loop[i] for i in outer]); om = O_[len(O_) // 2]
    cen = loop.mean(0); dm = nrm(cen - om); cm = np.array([-dm[1], dm[0]])
    depth = max((loop - om) @ dm)
    ribs = [(om - dm * 2, om + dm * (depth + 2))]
    for f in (0.36, 0.68):
        ribs.append((om + dm * depth * f - cm * 40, om + dm * depth * f + cm * 40))
    for s0_, s1_ in ribs:
        S = rib_path(s0_, s1_, region)
        if len(S) < 4: continue
        X = to3(S, hb(S)); side, up = path_frames(X)
        V, F = P.sweep(X, side, up, [(-0.26, 0.05), (0.26, 0.05), (0.26, -0.85), (0.14, -0.98), (-0.14, -0.98), (-0.26, -0.85)])
        obs.append(P.place('rib', V, F, M['mould'], sharp=40.0))
    # the hinge: on the middle of the outer edge, its axis along that edge
    O = np.array([loop[i] for i in outer])
    sl = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(O, axis=0), axis=1))])
    at = lambda s: np.array([np.interp(s, sl, O[:, k]) for k in range(2)])
    mid, pa, pb = at(sl[-1] / 2), at(sl[-1] / 2 - 2.5), at(sl[-1] / 2 + 2.5)
    tang2 = nrm(pb - pa); inward2 = np.array([-tang2[1], tang2[0]])           # left of a counter-clockwise run
    Hst = mid - inward2 * 0.35
    Hh = heights(Hst[None])[0] + 0.15
    H = to3(Hst[None], [Hh])[0]
    inward = nrm(to3((Hst + inward2)[None], [Hh])[0] - H)
    ax = nrm(np.cross(inward, SN))
    mov, fix = hinge_parts(H, ax, inward, missing=opened is None)
    obs += mov
    if opened is None:
        for o in obs: bpy.data.objects.remove(o, do_unlink=True)
        return fix
    R = rot_about(H, ax, opened)
    for o in obs: o.matrix_world = R @ o.matrix_world
    return obs + fix


for name, opened in L.HATCHES.items():
    build_hatch(name, opened)
    print('hatch', name, 'built')


# ═══════════════════ the camera on its gimbal ═══════════════════
def aim(eb, v_world):
    R = np.array(eb.matrix_world.to_3x3())
    a, b, c = R.T @ v_world
    st = math.hypot(a, b); phi = math.atan2(a, -b)
    if abs(phi) > math.pi / 2:
        st = -st; phi = math.atan2(-a, b)
    return phi, math.atan2(st, c)


eb, ey, eh, cables, info = P.module(M, with_ring=False)
for o in eb.children:                       # the base's housing and flange black anodised, as the faceplate is
    if o.name.split('.')[0] in ('housing', 'flange'): o.data.materials[0] = M['anod_m']
pivot = SO - SN * P.PORT_Z
eb.matrix_world = P.frame(pivot, SU, SV, SN)
bpy.context.view_layer.update()
pan, tilt = aim(eb, nrm(-(pivot + SN * 12.0)))
print('pan %.1f, tilt %.1f degrees' % (math.degrees(pan), math.degrees(tilt)))
ey.rotation_euler.z = pan; eh.rotation_euler.x = tilt
P.parent_all(cables(pan, tilt, harness=False), eb)
bpy.context.view_layer.update()
# the harness: from the board's connector straight back through the back plate, into the dark
EBW = np.array(eb.matrix_world)
w = lambda p: (EBW @ np.append(np.asarray(p, float), 1.0))[:3]
zb_, zs = info['zboard'], info['zs']
hp = P.bezier(w((0, 3.6, zb_ - 2.6)), w((0, 4.6, zb_ - 5.0)), w((0, 6.5, zs - 1.0)), w((0, 7.0, zs - 9.0)), 30)
P.bundle(M, hp, (0.55, 0.45, 0.45), (M['cable'], M['cable2'], M['cable']), up0=tuple(SN))


# ═══════════════════ the brow steel: along the top of her real left brow ═══════════════════
def brow_steel():
    top = resample(chaikin(L.BROW_TOP, 3, closed=False), 1.0, closed=False)
    bot = resample(chaikin(L.BROW_BOT, 3, closed=False), 1.0, closed=False)
    nA = 150
    top = top[np.linspace(0, len(top) - 1, nA).round().astype(int)]; bot = bot[np.linspace(0, len(bot) - 1, nA).round().astype(int)]
    prof = [(0.0, -1.2), (0.0, -0.25), (0.06, 0.45), (0.13, 0.62), (0.95, 0.62), (0.985, 0.5), (1.0, 0.2), (1.0, -1.2)]
    V, UV = [], []
    for i in range(nA):
        for b, off in prof:
            u, v = top[i] + (bot[i] - top[i]) * b
            hp_ = surf(u, v) or face_point(u, v)
            V.append(hp_[0] + off * hp_[1]); UV.append((i / (nA - 1), b))
    m = len(prof); F = []
    for i in range(nA - 1):
        for j in range(m):
            F.append((i * m + j, (i + 1) * m + j, (i + 1) * m + (j + 1) % m, i * m + (j + 1) % m))
    F.append(tuple(range(m))[::-1]); F.append(tuple(range((nA - 1) * m, nA * m)))
    ob = P.mk('brow-steel', V, F, M['brow'], sharp=30.0)
    me = ob.data; lay = me.uv_layers.new(name='along')
    li = np.zeros(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', li)
    lay.data.foreach_set('uv', np.array(UV, np.float32)[li].ravel())
    P.clean(ob, sharp=30.0)
    return ob


brow_steel()


# ═══════════════════ the film on the newest panels, one corner peeling by its pull tab ═══════════════════
def film_sheet(name, poly, peel=None):
    P2 = np.array(poly, float)
    c = P2.mean(0)
    P2 = c + (P2 - c) * 0.985                                   # just inside the panel's edges
    if area2(P2) < 0: P2 = P2[::-1]
    step = 9.0 if peel is not None else 16.0
    pts, tris, bidx, B = tri_patch(P2, step)
    X, Nn = [], []
    for u, v in pts:
        hp_ = surf(u, v)
        if hp_ is None: hp_ = (ray_cover(u, v), SN)
        X.append(hp_[0] + 0.06 * hp_[1]); Nn.append(hp_[1])
    X = np.array(X)
    tab = None
    if peel is not None:
        pc = np.asarray(poly[peel], float); Pc, nc = surf(*pc)
        Pm = surf(*np.array(poly, float).mean(0))[0]
        e1 = nrm((Pc - Pm) - nc * ((Pc - Pm) @ nc))
        Fp = Pc - e1 * 4.0                                     # the fold, 4 mm in from the corner
        rc, phmax = 2.0, math.radians(15)                      # a gentle lift: the tab lies almost flat, facing the camera

        def peel_map(Y):
            s = (Y - Fp) @ e1
            if s <= 0: return Y
            base = Y - s * e1
            ph = min(s / rc, phmax)
            Z = base + rc * math.sin(ph) * e1 + rc * (1 - math.cos(ph)) * nc
            if s > rc * phmax: Z = Z + (s - rc * phmax) * (math.cos(phmax) * e1 + math.sin(phmax) * nc)
            return Z
        X = np.array([peel_map(Y) for Y in X])
        # the pull tab: a strip beyond the corner, carried round the curl with the film
        a2 = nrm(np.cross(nc, e1))
        tv, tf = [], []
        nu, nw = 24, 4
        for i in range(nu):
            s = -0.6 + 7.1 * i / (nu - 1)
            for j in range(nw):
                wv = -2.5 + 5.0 * j / (nw - 1)
                tv.append(peel_map(Pc + s * e1 + wv * a2 + 0.07 * nc))
        for i in range(nu - 1):
            for j in range(nw - 1):
                tf.append((i * nw + j, i * nw + j + 1, (i + 1) * nw + j + 1, (i + 1) * nw + j))
        tv = np.array(tv)
        V = np.vstack([tv, tv - 0.12 * nc]); n2 = len(tv)
        F = tf + [tuple(n2 + k for k in f[::-1]) for f in tf]
        loopi = [j for j in range(nw)] + [i * nw + nw - 1 for i in range(1, nu)] + \
                [(nu - 1) * nw + j for j in range(nw - 2, -1, -1)] + [i * nw for i in range(nu - 2, 0, -1)]
        for k in range(len(loopi)):
            a, b = loopi[k], loopi[(k + 1) % len(loopi)]
            F.append((b, a, n2 + a, n2 + b))
        tab = P.place('pull-tab', V, F, M['tab'], sharp=40.0)
    ob = mk(name, X, tris, M['film'], sharp=None)
    return ob, tab


FILMS = []
for name, (poly, filmed) in L.PANELS.items():
    if not filmed: continue
    ob, tab = film_sheet('film-' + name, poly, L.FILM_PEEL[1] if name == L.FILM_PEEL[0] else None)
    FILMS.append(ob)
print('film built')


# ═══════════════════ the renders: s1, the film's reflection, the mask, the depth under the socket's face ═══════════════════
def all_obs():
    return [o for o in sc.objects if o.type in ('MESH', 'CURVE')]


def socket_view(pct=50):
    X0, Y0, X1, Y1 = L.MODULE_VIEW
    sc.render.border_min_x, sc.render.border_max_x = X0 / L.W, X1 / L.W
    sc.render.border_min_y, sc.render.border_max_y = 1 - Y1 / L.H, 1 - Y0 / L.H
    sc.render.resolution_percentage = pct


if MODE == 'wb':
    sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'MATERIAL'
    sc.display.shading.show_cavity = True
    for m in bpy.data.materials:
        b = m.node_tree.nodes.get('Principled BSDF') if m.use_nodes else None
        if b is not None: m.diffuse_color = b.inputs['Base Color'].default_value[:]
    for f in FILMS: f.hide_render = True
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_depth = '8'
    sc.render.film_transparent = False
    socket_view(50)
    render(os.path.join(OUT, 'wb.png'))
    raise SystemExit

for f in FILMS: f.hide_render = True
if MODE == 'preview':                                  # the socket only, for checking
    socket_view(50)
    render(os.path.join(OUT, 'preview.exr'))
    raise SystemExit
render(os.path.join(OUT, 's1.exr'))

# the film's reflection alone: everything else held out
for o in all_obs(): o.is_holdout = True
for f in FILMS: f.hide_render = False; f.is_holdout = False
sc.cycles.samples = max(SAMPLES // 2, 32)
render(os.path.join(OUT, 'film.exr'))
for o in all_obs(): o.is_holdout = False
for f in FILMS: f.hide_render = True


def emit_mat(name, col=None, value_of=None, hole=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    n = m.node_tree.nodes; l = m.node_tree.links
    for x in list(n): n.remove(x)
    out = n.new('ShaderNodeOutputMaterial'); em = n.new('ShaderNodeEmission')
    if value_of == 'depth':
        g = n.new('ShaderNodeNewGeometry'); vm = n.new('ShaderNodeVectorMath'); vm.operation = 'SUBTRACT'
        vm.inputs[1].default_value = tuple(SO)
        l.new(g.outputs['Position'], vm.inputs[0])
        dt = n.new('ShaderNodeVectorMath'); dt.operation = 'DOT_PRODUCT'; dt.inputs[1].default_value = tuple(SN)
        l.new(vm.outputs[0], dt.inputs[0])
        ad = n.new('ShaderNodeMath'); ad.operation = 'ADD'; ad.inputs[1].default_value = 100.0
        l.new(dt.outputs['Value'], ad.inputs[0]); l.new(ad.outputs[0], em.inputs['Color'])
    else:
        em.inputs['Color'].default_value = col
    if hole is None:
        l.new(em.outputs[0], out.inputs['Surface'])
    else:
        uv = n.new('ShaderNodeUVMap'); uv.uv_map = 'proj'
        tx = n.new('ShaderNodeTexImage'); tx.image = hole; tx.interpolation = 'Closest'; tx.extension = 'CLIP'
        l.new(uv.outputs[0], tx.inputs[0])
        tr = n.new('ShaderNodeBsdfTransparent'); mx = n.new('ShaderNodeMixShader')
        l.new(tx.outputs['Color'], mx.inputs[0]); l.new(em.outputs[0], mx.inputs[1]); l.new(tr.outputs[0], mx.inputs[2])
        l.new(mx.outputs[0], out.inputs['Surface'])
    return m


def swap(fn):
    for o in all_obs():
        for slot in o.material_slots:
            if slot.material is not None:
                slot.material = fn(o, slot.material)


sc.world = None; sc.cycles.use_denoising = False; sc.cycles.samples = 16
MS = {'skin': emit_mat('m-skin', (1, 0, 0, 1)), 'hatch': emit_mat('m-hatch', (0, 0, 1, 1)), 'part': emit_mat('m-part', (0, 1, 0, 1))}
MH = emit_mat('m-head', (1, 0, 0, 1), hole=HOLE)
swap(lambda o, m: MH if o.name == 'head' else MS.get(m.get('cls', 'part'), MS['part']))
render(os.path.join(OUT, 'mask.exr'))
MD = emit_mat('m-depth', value_of='depth'); MDH = emit_mat('m-depth-head', value_of='depth', hole=HOLE)
swap(lambda o, m: MDH if o.name == 'head' else MD)
sc.cycles.samples = 4; sc.render.filter_size = 0.6
render(os.path.join(OUT, 'depth.exr'))
import json
json.dump({'SO': SO.tolist(), 'SN': SN.tolist(), 'SU': SU.tolist(), 'SV': SV.tolist(), 'pan': math.degrees(pan),
           'tilt': math.degrees(tilt)}, open(os.path.join(OUT, 'socket5.json'), 'w'))
print('written', os.path.join(OUT, 'socket5.json'))
