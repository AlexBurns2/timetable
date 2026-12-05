"""Dystopia, Home: the cheek panel, rendered offline in Blender (Cycles) to sit in the photo, and its X-ray.

The photo's camera and a rough proxy of the face are rebuilt from layout.py (a 100 mm lens 36 cm from the eye; the skin a
depth for every pixel), so everything modelled here lands on the photo pixel for pixel and follows the face's curve. The
proxy is a shadow catcher: the panel's shadows and occlusion on the skin come out as their own pass, and the skin is seen in
the metal. The light copies the photo's: a big window up and to the viewer's left (its four panes are the catchlight in the
eye), a little fill from the right, a dark room.

  clay      the proxy alone, painted one skin tone and lit: compare it with the photo to check the camera, proxy and light
  hw        the panel: two angular plates (layout.machine_h, a height for every pixel, so their creases, chamfers and the
            split between them are exact), the cavity under the split with an actuator and two cables in it, five bolts
  xray      the same, as an X-ray sees it: closed solids that absorb (Volume Absorption), lit from behind by a white field,
            so the film's density is the metal's thickness. Adds what the photo hides under the skin: the bolts' long screws
            into the cheekbone, a row of small screws along the nose seam, the cables running on back into the skull
  xray-eye  only the hidden eye for the X-ray: a lens assembly in the orbit (rings, glass, nine aperture blades, a ceramic
            shell) and its wiring running back through the skull. The light poster keeps her real eye
  xray-hand only the finger bones, for the X-ray's hand (they are not in the photo, so they are built here as plain shapes)

usage (a separate Blender, without the owner's settings; their own running Blender is never touched):
  "C:/Program Files/Blender Foundation/Blender 4.2/blender.exe" -b --factory-startup -P tools/dystopia/face.py -- \\
      <mode> <out folder> <detail.png from details.py> [samples, default 256] [size %, default 100]
writes <out>/<mode>_rgba.exr (RGBA, linear), and for hw <mode>_shadow.exr (the shadow catcher pass: multiply the photo by
it); for the region layout.REGION of the photo (2600 x 2100 at 100 %). The X-ray modes write the light that got through
(1 where nothing is): the film's density is -log of it."""
import bpy, bmesh, math, sys, os
import numpy as np
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import layout as L

argv = sys.argv[sys.argv.index('--') + 1:]
MODE, OUT, DETAIL = argv[0], os.path.abspath(argv[1]), os.path.abspath(argv[2])
SAMPLES = int(argv[3]) if len(argv) > 3 else 256
PCT = int(argv[4]) if len(argv) > 4 else 100
os.makedirs(OUT, exist_ok=True)
XRAY = MODE.startswith('xray')

# ── a clean scene, Cycles on the graphics card ──
bpy.ops.wm.read_factory_settings(use_empty=True)
prefs = bpy.context.preferences
prefs.use_preferences_save = False
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
try:
    cp = prefs.addons['cycles'].preferences
    for kind in ('OPTIX', 'CUDA'):
        cp.compute_device_type = kind
        cp.get_devices()
        devs = [d for d in cp.devices if d.type == kind]
        if devs:
            for d in cp.devices: d.use = d.type == kind
            sc.cycles.device = 'GPU'
            print('device', kind, [d.name for d in devs])
            break
except Exception as e:
    print('cpu only', e)
sc.cycles.samples = SAMPLES
sc.cycles.use_adaptive_sampling = True
sc.cycles.use_denoising = not XRAY
sc.cycles.max_bounces = 12; sc.cycles.glossy_bounces = 8; sc.cycles.transmission_bounces = 12
sc.cycles.transparent_max_bounces = 128; sc.cycles.volume_bounces = 0
sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
sc.render.film_transparent = not XRAY
sc.render.resolution_x, sc.render.resolution_y = L.W, L.H
sc.render.resolution_percentage = PCT
x0, y0, x1, y1 = L.REGION
sc.render.use_border = True; sc.render.use_crop_to_border = True
sc.render.border_min_x, sc.render.border_max_x = x0 / L.W, x1 / L.W
sc.render.border_min_y, sc.render.border_max_y = 1 - y1 / L.H, 1 - y0 / L.H
sc.view_settings.view_transform = 'Standard'
sc.render.filter_size = 1.0

# ── the camera: at the origin, looking down -Z ──
cam = bpy.data.cameras.new('cam'); cam.lens = L.FOCAL; cam.sensor_fit = 'VERTICAL'; cam.sensor_height = L.SENSOR
cam.clip_start = 1.0; cam.clip_end = 1000
co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co); sc.camera = co

# ── light: the window, the fill, the room (for the X-ray: a plain white field behind everything) ──
world = bpy.data.worlds.new('room'); sc.world = world; world.use_nodes = True
bgn = world.node_tree.nodes['Background']
if XRAY:
    bgn.inputs['Color'].default_value = (1, 1, 1, 1); bgn.inputs['Strength'].default_value = 1.0
else:
    bgn.inputs['Color'].default_value = (0.05, 0.05, 0.052, 1); bgn.inputs['Strength'].default_value = 1.0
FACE = Vector(L.point(L.IRIS[0], L.IRIS[1] + 300, 0.0).tolist())


def area(name, direction, dist, size, energy, color=(1, 1, 1)):
    d = Vector(direction).normalized()
    Ld = bpy.data.lights.new(name, 'AREA'); Ld.shape = 'RECTANGLE'; Ld.size, Ld.size_y = size; Ld.energy = energy
    Ld.color = color
    o = bpy.data.objects.new(name, Ld); sc.collection.objects.link(o)
    o.location = FACE + d * dist
    o.rotation_euler = (FACE - o.location).to_track_quat('-Z', 'Y').to_euler()
    o.visible_camera = False
    return o


KEY = Vector((-0.583, 0.423, 0.694))          # from the catchlight: 40 degrees to the viewer's left, 25 up
KEY_E = float(os.environ.get('DY_KEY', 650000.0))
if not XRAY:
    right = KEY.cross(Vector((0, 1, 0))).normalized(); up = right.cross(KEY).normalized()
    for i, (a, b) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):      # four panes, a mullion between them
        p = FACE + KEY * 200 + right * a * 34 + up * b * 38
        area('pane%d' % i, p - FACE, (p - FACE).length, (60, 68), KEY_E / 4, (1.0, 0.97, 0.93))
    area('fill', (0.75, 0.1, 0.65), 220, (160, 160), KEY_E * 0.045, (0.9, 0.93, 1.0))
    area('bounce', (-0.1, -0.8, 0.6), 160, (120, 60), KEY_E * 0.025, (1.0, 0.85, 0.75))

DETAIL_IMG = bpy.data.images.load(DETAIL); DETAIL_IMG.colorspace_settings.name = 'Non-Color'
FLUSH = 0.75                                  # the detail map's level for the metal's own surface


# ── materials ──
def principled(name, base, metal=0.0, rough=0.4, coat=0.0, coat_rough=0.05, film=0.0, trans=0.0, ior=1.5, bump=True,
               cavity=False, rough_var=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*base, 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    b.inputs['IOR'].default_value = ior
    if coat:
        b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = coat_rough
    if film:
        b.inputs['Thin Film Thickness'].default_value = film; b.inputs['Thin Film IOR'].default_value = 1.38
    if trans:
        b.inputs['Transmission Weight'].default_value = trans
    if bump:                                  # sockets, scratches, wear: drawn in the photo's pixels (details.py)
        tc = nt.nodes.new('ShaderNodeTexCoord')
        tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = DETAIL_IMG; tx.interpolation = 'Cubic'; tx.extension = 'EXTEND'
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = 0.006
        nt.links.new(tc.outputs['Window'], tx.inputs['Vector'])
        # plus a fine bead-blasted tooth over the whole surface
        fn = nt.nodes.new('ShaderNodeTexNoise'); fn.inputs['Scale'].default_value = 900.0; fn.inputs['Detail'].default_value = 2.0
        nt.links.new(tc.outputs['Object'], fn.inputs['Vector'])
        fm = nt.nodes.new('ShaderNodeMath'); fm.operation = 'MULTIPLY_ADD'
        fm.inputs[1].default_value = 0.05; fm.inputs[2].default_value = -0.025
        nt.links.new(fn.outputs['Fac'], fm.inputs[0])
        ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'ADD'
        nt.links.new(tx.outputs['Color'], ad.inputs[0]); nt.links.new(fm.outputs[0], ad.inputs[1])
        nt.links.new(ad.outputs[0], bp.inputs['Height'])
        nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
        if cavity:                            # what is cut into the metal holds grime and reads darker
            mr = nt.nodes.new('ShaderNodeMapRange')
            mr.inputs['From Min'].default_value = 0.25; mr.inputs['From Max'].default_value = FLUSH
            mr.inputs['To Min'].default_value = 0.3; mr.inputs['To Max'].default_value = 1.0
            nt.links.new(tx.outputs['Color'], mr.inputs['Value'])
            mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
            mx.inputs['Factor'].default_value = 1.0
            mx.inputs[6].default_value = (*base, 1)
            nt.links.new(mr.outputs['Result'], mx.inputs[7])
            # grime: darker in creases and corners, where the metal is hemmed in
            ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.only_local = True; ao.inputs['Distance'].default_value = 0.12
            mr3 = nt.nodes.new('ShaderNodeMapRange')
            mr3.inputs['To Min'].default_value = 0.35; mr3.inputs['To Max'].default_value = 1.0
            nt.links.new(ao.outputs['AO'], mr3.inputs['Value'])
            mx2 = nt.nodes.new('ShaderNodeMix'); mx2.data_type = 'RGBA'; mx2.blend_type = 'MULTIPLY'
            mx2.inputs['Factor'].default_value = 1.0
            nt.links.new(mx.outputs[2], mx2.inputs[6]); nt.links.new(mr3.outputs['Result'], mx2.inputs[7])
            nt.links.new(mx2.outputs[2], b.inputs['Base Color'])
        if rough_var:                         # worn: rougher in patches
            nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0
            nz.inputs['Detail'].default_value = 8.0
            nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
            mr2 = nt.nodes.new('ShaderNodeMapRange')
            mr2.inputs['To Min'].default_value = rough - rough_var; mr2.inputs['To Max'].default_value = rough + rough_var
            nt.links.new(nz.outputs['Fac'], mr2.inputs['Value'])
            nt.links.new(mr2.outputs['Result'], b.inputs['Roughness'])
    return m


def absorb(name, mu):
    """an X-ray solid: transparent at its surface, absorbing mu per cm inside"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs['Color'].default_value = (1, 1, 1, 1)
    va = nt.nodes.new('ShaderNodeVolumeAbsorption'); va.inputs['Color'].default_value = (0, 0, 0, 1)
    va.inputs['Density'].default_value = mu * float(os.environ.get('DY_MU', 1.0))   # DY_MU: thinner, to keep detail
    nt.links.new(tr.outputs[0], out.inputs['Surface']); nt.links.new(va.outputs[0], out.inputs['Volume'])
    return m


if XRAY:
    M = {k: absorb(k, mu) for k, mu in dict(plate=5.0, floor=2.5, steel=9.0, rod=9.0, body=5.0, cable=3.5, alu=4.0,
                                            glass=2.2, ceramic=2.8, blade=7.0, wire=4.5, bone=1.6).items()}
else:
    M = dict(
        plate=principled('plate', (0.64, 0.63, 0.62), metal=1.0, rough=0.30, cavity=True, rough_var=0.10),
        floor=principled('floor', (0.03, 0.03, 0.03), metal=1.0, rough=0.6),
        steel=principled('steel', (0.70, 0.70, 0.71), metal=1.0, rough=0.22, cavity=True),
        rod=principled('rod', (0.95, 0.95, 0.96), metal=1.0, rough=0.06, bump=False),
        body=principled('body', (0.05, 0.05, 0.055), metal=1.0, rough=0.34, bump=False),
        cable=principled('cable', (0.02, 0.02, 0.02), rough=0.5, bump=False),
        alu=principled('alu', (0.90, 0.91, 0.92), metal=1.0, rough=0.13, bump=False),
    )


def mesh_obj(name, verts, faces, mat, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(map(int, f)) for f in faces]); me.update()
    if smooth:
        me.shade_smooth()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    for m in (mat if isinstance(mat, list) else [mat]):
        o.data.materials.append(m)
    return o


def grid_faces(nu, nv, wrap_u=False):
    f = []
    for j in range(nv - 1):
        for i in range(nu if wrap_u else nu - 1):
            a = j * nu + i; b = j * nu + (i + 1) % nu
            f.append((a, b, b + nu, a + nu))
    return f


def lifted(u, v, h_mm):
    S, N = L.surface(u, v)
    return S + N * (np.asarray(h_mm, float)[..., None] / 10.0)


# ── the face proxy: a shadow catcher in the photo's place, with the panel's place cut out ──
def build_proxy():
    st = 8
    us = np.arange(x0 - 160, x1 + 161, st, dtype=float); vs = np.arange(y0 - 160, y1 + 161, st, dtype=float)
    U, V = np.meshgrid(us, vs)
    P = L.point(U, V, L.depth_mm(U, V)).reshape(-1, 3)
    nu, nv = len(us), len(vs)
    cu = (U[:-1, :-1] + st / 2).ravel(); cv = (V[:-1, :-1] + st / 2).ravel()
    hole = L.inside(L._dilate(L.PANEL, 22), cu, cv) & (MODE == 'hw')
    faces = []
    k = 0
    for j in range(nv - 1):
        for i in range(nu - 1):
            if not hole[k]:
                a = j * nu + i
                faces.append((a, a + nu, a + nu + 1, a + 1))
            k += 1
    skin = bpy.data.materials.new('skin'); skin.use_nodes = True
    bs = skin.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (0.42, 0.24, 0.18, 1); bs.inputs['Roughness'].default_value = 0.55
    o = mesh_obj('skin', P, faces, skin)
    if MODE == 'hw':
        o.is_shadow_catcher = True
    return o


# ── the panel: a height for every pixel (layout.machine_h), lifted off the skin along its normal ──
def panel(step=3.0):
    bx = [p[0] for p in L.PANEL_UNDER]; by = [p[1] for p in L.PANEL_UNDER]
    us = np.arange(max(min(bx), x0 - 40), min(max(bx), x1 + 40) + step, step)
    vs = np.arange(max(min(by), y0 - 40), min(max(by), y1 + 40) + step, step)
    U, V = np.meshgrid(us, vs); nu, nv = len(us), len(vs)
    h, part = L.machine_h(U, V)
    inn = L.inside(L.PANEL_UNDER, U, V)
    P = lifted(U.ravel(), V.ravel(), h.ravel())
    # faces: cells with all four corners in; material by the part at the cell
    a = np.arange(nu * nv).reshape(nv, nu)
    ok = inn[:-1, :-1] & inn[1:, :-1] & inn[:-1, 1:] & inn[1:, 1:]
    quads = np.stack([a[:-1, :-1], a[1:, :-1], a[1:, 1:], a[:-1, 1:]], -1)[ok]
    pc = np.maximum(np.maximum(part[:-1, :-1], part[1:, 1:]), np.maximum(part[1:, :-1], part[:-1, 1:]))[ok]
    floor_ = (pc == 9) | (pc == 0)
    used = np.unique(quads)
    remap = -np.ones(nu * nv, int); remap[used] = np.arange(len(used))
    quads = remap[quads]
    verts = P[used]
    if XRAY:
        # a closed solid: a bottom under every top, walls round the outside
        hb = np.minimum(h.ravel()[used] - 0.6, L.SUB - 1.2)
        Ub = U.ravel()[used]; Vb = V.ravel()[used]
        bot = lifted(Ub, Vb, hb)
        n = len(verts)
        faces = list(quads[:, ::-1]) + list(quads + n)
        e = np.concatenate([quads[:, [0, 1]], quads[:, [1, 2]], quads[:, [2, 3]], quads[:, [3, 0]]])
        key = np.sort(e, 1); _, idx, cnt = np.unique(key, axis=0, return_index=True, return_counts=True)
        for i, c in zip(idx, cnt):
            if c == 1:
                p, q = e[i]
                faces.append((p, q, q + n, p + n))
        o = mesh_obj('panel', np.vstack([verts, bot]), faces, M['plate'], smooth=False)
        return o
    o = mesh_obj('panel', verts, quads[:, ::-1], [M['plate'], M['floor']])
    o.data.polygons.foreach_set('material_index', floor_.astype(int))
    try:
        o.data.set_sharp_from_angle(angle=math.radians(38))
    except Exception as ex:
        print('sharp edges:', ex)
    o.data.update()
    return o


def panel_point(u, v):
    """a point on the panel's surface (cm) and its normal there"""
    e = 2.0
    U = np.array([u, u + e, u - e, u, u]); V = np.array([v, v, v, v + e, v - e])
    h, _ = L.machine_h(U, V)
    P = lifted(U, V, h)
    n = np.cross(P[3] - P[4], P[1] - P[2]); n /= np.linalg.norm(n); n *= np.sign(n[2])
    return Vector(P[0].tolist()), Vector(n.tolist())


def closed_lathe(loop, segs=64):
    """revolve a closed loop [(r, z)] about Z: a closed solid (rings, discs)"""
    verts = [(r * math.cos(2 * math.pi * i / segs), r * math.sin(2 * math.pi * i / segs), z) for r, z in loop for i in range(segs)]
    n = len(loop); faces = []
    for j in range(n):
        for i in range(segs):
            a = j * segs + i; b = j * segs + (i + 1) % segs
            c = ((j + 1) % n) * segs + (i + 1) % segs; d = ((j + 1) % n) * segs + i
            faces.append((a, b, c, d))
    return verts, faces


def bolt(u, v):
    S, N = panel_point(u, v)
    r = 30.0 / L.PX_MM / 10                               # across the flats: 2 mm
    parts = []
    # washer, hex head with a chamfered top
    wv, wf = closed_lathe([(0, -0.004), (r * 1.32, -0.004), (r * 1.32, 0.018), (r * 1.2, 0.024), (0, 0.024)], 64)
    parts.append(mesh_obj('washer', wv, wf, M['steel']))
    bm = bmesh.new()
    hexv = [(r * math.cos(math.radians(30 + 60 * k)), r * math.sin(math.radians(30 + 60 * k))) for k in range(6)]
    bot = [bm.verts.new((x, y, 0.02)) for x, y in hexv]
    mid = [bm.verts.new((x, y, 0.06)) for x, y in hexv]
    top = [bm.verts.new((x * 0.86, y * 0.86, 0.075)) for x, y in hexv]
    for ring_a, ring_b in ((bot, mid), (mid, top)):
        for k in range(6):
            bm.faces.new((ring_a[k], ring_a[(k + 1) % 6], ring_b[(k + 1) % 6], ring_b[k]))
    bm.faces.new(top); bm.faces.new(bot[::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('head'); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('head', me); sc.collection.objects.link(o); o.data.materials.append(M['steel'])
    parts.append(o)
    if XRAY:                                             # the screw itself, 13 mm into the cheekbone, threaded
        prof = []
        for i in range(61):
            z = -1.3 * i / 60
            prof.append((0.042 + (0.008 if i % 2 else 0.0) * (i > 3), z))
        loop = [(0, 0.02)] + [(0.05, 0.02)] + prof + [(0.0, -1.33)]
        sv, sf = closed_lathe(loop, 24)
        parts.append(mesh_obj('screw', sv, sf, M['steel'], smooth=False))
    rot = (math.radians(17 * (u + v) % 60))
    Mw = Matrix.Translation(S) @ N.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(rot, 4, 'Z')
    for o in parts:
        o.matrix_world = Mw
    return parts


def catmull(pts, n=120):
    P = np.asarray(pts, float)
    P = np.vstack([P[0] * 2 - P[1], P, P[-1] * 2 - P[-2]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for t in np.linspace(0, 1, n // (len(P) - 3), endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2])
    return np.array(out)


def tube(path3d, radius, mat, ring=24, rib=0.0, rib_len=0.06, name='tube'):
    """a closed tube along 3D points (cm); rib: corrugation depth as a fraction of the radius"""
    P = np.asarray(path3d, float)
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    up = np.array([0, 0, 1.0]) if abs(T[0, 2]) < .9 else np.array([1.0, 0, 0])
    N = [up - T[0] * up.dot(T[0])]; N[0] /= np.linalg.norm(N[0])
    for i in range(1, len(P)):
        v = N[-1] - T[i] * N[-1].dot(T[i]); N.append(v / np.linalg.norm(v))
    N = np.array(N); B = np.cross(T, N)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    verts = []
    for i in range(len(P)):
        r = radius * (1 + rib * (0.5 + 0.5 * math.cos(2 * math.pi * s[i] / rib_len)) if rib else 1)
        for k in range(ring):
            a = 2 * math.pi * k / ring
            verts.append(P[i] + (N[i] * math.cos(a) + B[i] * math.sin(a)) * r)
    faces = grid_faces(ring, len(P), wrap_u=True)
    faces = [f[::-1] for f in faces]
    c0 = len(verts); verts.append(P[0]); c1 = len(verts); verts.append(P[-1])
    for k in range(ring):
        faces.append((c0, (k + 1) % ring, k))
        n0 = (len(P) - 1) * ring
        faces.append((c1, n0 + k, n0 + (k + 1) % ring))
    return mesh_obj(name, verts, faces, mat)


def path3d(pts, n=160):
    """(x, y, mm off the skin) control points -> a smooth 3D path (cm)"""
    C = catmull(pts, n)
    return lifted(C[:, 0], C[:, 1], C[:, 2])


def mechanism():
    (ax, ay, ah), (bx, by, bh) = L.ACT_BODY
    k = np.linspace(0, 1, 90)
    body = lifted(ax + (bx - ax) * k, ay + (by - ay) * k, ah + (bh - ah) * k)
    tube(body, 0.125, M['body'], ring=40, rib=0.06, rib_len=0.055, name='act-body')
    (ax, ay, ah), (bx, by, bh) = L.ACT_ROD
    rod = lifted(ax + (bx - ax) * k, ay + (by - ay) * k, ah + (bh - ah) * k)
    tube(rod, 0.055, M['rod'], ring=32, name='act-rod')
    g = 0.94                                               # the gland where the rod leaves the body
    gx, gy, gh = (L.ACT_BODY[0][0] + (L.ACT_BODY[1][0] - L.ACT_BODY[0][0]) * g,
                  L.ACT_BODY[0][1] + (L.ACT_BODY[1][1] - L.ACT_BODY[0][1]) * g, L.ACT_BODY[1][2])
    kk = np.linspace(-0.5, 0.5, 8)
    d = np.array([L.ACT_BODY[1][0] - L.ACT_BODY[0][0], L.ACT_BODY[1][1] - L.ACT_BODY[0][1]], float); d /= np.linalg.norm(d)
    gl = lifted(gx + d[0] * kk * 30, gy + d[1] * kk * 30, gh + 0 * kk)
    tube(gl, 0.145, M['alu'], ring=40, name='gland')
    for i, c in enumerate(L.CABLES):
        pts = list(c)
        if XRAY:                                           # on the film they run on, back into the skull
            pts = pts + [(3000, pts[-1][1] - 60, pts[-1][2] - 6), (3200, pts[-1][1] - 260, pts[-1][2] - 18)]
        tube(path3d(pts, 200), 0.055 if i == 0 else 0.05, M['cable'], ring=20, rib=0.12 if i == 0 else 0.0,
             rib_len=0.04, name='cable%d' % i)


def nose_screws():
    """X-ray only: the panel's edge is held to the bone along the side of the nose by a row of small screws"""
    seam = np.asarray(L.NOSE_SEAM, float)
    pts = L.resample(seam[::-1], 110, closed=False)[1:-1]
    for (u, v) in pts:
        S, N = panel_point(u + 32, v)
        loop = [(0, 0.0), (0.05, 0.0), (0.05, -0.02)] + [(0.025 + 0.006 * (i % 2), -0.02 - 0.7 * i / 30) for i in range(31)] + [(0, -0.74)]
        sv, sf = closed_lathe(loop, 20)
        o = mesh_obj('nscrew', sv, sf, M['steel'], smooth=False)
        o.matrix_world = Matrix.Translation(S) @ N.to_track_quat('Z', 'Y').to_matrix().to_4x4()


# ── the hidden eye (X-ray only): a lens assembly in the orbit, its wiring running back through the skull ──
def lens_eye():
    R = L.RE / 10 * 0.8
    parts = []
    def ring(r0, r1, z0, z1, mat, segs=96):
        v, f = closed_lathe([(r0, z0), (r1, z0), (r1, z1), (r0, z1)], segs); return mesh_obj('ring', v, f, mat)
    def disc(r, z0, z1, mat, segs=96):
        v, f = closed_lathe([(0, z0), (r, z0), (r, z1), (0, z1)], segs); return mesh_obj('disc', v, f, mat)
    # the ceramic shell: a hollow ball (the inner surface turned inside out, so the ray leaves the solid there)
    for rr, flip in ((R, False), (R - 0.07, True)):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=48, radius=rr)
        if flip: bmesh.ops.reverse_faces(bm, faces=bm.faces)
        me = bpy.data.meshes.new('shell'); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new('shell', me); sc.collection.objects.link(o); o.data.materials.append(M['ceramic'])
        parts.append(o)
    zf = math.sqrt(R * R - 0.6 ** 2)
    parts += [ring(0.50, 0.62, zf - 0.35, zf + 0.06, M['alu']),       # the barrel and bezel
              ring(0.44, 0.50, zf - 0.9, zf - 0.3, M['alu']),
              ring(0.30, 0.44, zf - 1.05, zf - 0.9, M['alu']),
              disc(0.47, zf - 0.05, zf + 0.03, M['glass']), disc(0.40, zf - 0.6, zf - 0.5, M['glass']),
              disc(0.28, zf - 1.0, zf - 0.93, M['glass'])]
    # nine aperture blades: thin slabs overlapping round a small opening
    for k in range(9):
        a0 = 2 * math.pi * k / 9
        loop2d = []
        for t in np.linspace(0, 1, 12):
            a = a0 + t * 2 * math.pi / 9 * 1.8
            loop2d.append((0.16 + 0.01 * t, a))
        for t in np.linspace(1, 0, 12):
            a = a0 + t * 2 * math.pi / 9 * 1.8 + 0.35
            loop2d.append((0.47, a))
        bm = bmesh.new()
        topv = [bm.verts.new((r * math.cos(a), r * math.sin(a), zf - 0.25 + 0.006 * k)) for r, a in loop2d]
        botv = [bm.verts.new((r * math.cos(a), r * math.sin(a), zf - 0.27 + 0.006 * k)) for r, a in loop2d]
        bm.faces.new(topv); bm.faces.new(botv[::-1])
        n = len(topv)
        for i in range(n):
            bm.faces.new((topv[i], botv[i], botv[(i + 1) % n], topv[(i + 1) % n]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new('blade'); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new('blade', me); sc.collection.objects.link(o); o.data.materials.append(M['blade'])
        parts.append(o)
    C = Vector(L.eye_centre().tolist())
    ax = (-C).normalized()
    Mw = Matrix.Translation(C) @ ax.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    for o in parts:
        o.matrix_world = Mw @ o.matrix_world
    # wiring: from the back of the ball, a bundle back and up through the orbit's roof, one strand out to the temple
    back = C - ax * R
    side = ax.cross(Vector((0, 1, 0))).normalized()
    for j, (dx, dy, dz, rad) in enumerate(((-0.9, 1.6, -3.2, 0.06), (-0.6, 1.9, -3.6, 0.05), (-1.2, 1.3, -3.0, 0.045),
                                          (2.2, 1.2, -2.6, 0.04))):
        pts = []
        for t in np.linspace(0, 1, 80):
            off = side * (dx * t * t) + Vector((0, 1, 0)) * (dy * t ** 1.5) - ax * (abs(dz) * t)
            pts.append(back + off + side * (0.06 * (j - 1)))
        tube([tuple(p) for p in pts], rad, M['wire'], ring=16, rib=0.15, rib_len=0.05, name='wire')


# ── the hand's bones (X-ray only): plain shapes along each finger in the photo ──
def finger_bones():
    mat = M['bone']
    # (base, head of each bone in photo px, radii in mm): index and middle fingers, tip bone and middle bone
    bones = [((1490, 2985), (1492, 2680), 0.55, 0.85, 0.75),     # index, distal phalanx (its tuft at the top)
             ((1500, 3400), (1492, 3020), 0.75, 1.05, 0.95),     # index, middle phalanx
             ((2190, 2770), (2125, 2160), 0.6, 0.9, 0.8),        # middle finger, distal
             ((2250, 3300), (2195, 2800), 0.8, 1.1, 1.0),        # middle finger, middle phalanx
             ((2480, 2600), (2420, 2010), 0.55, 0.85, 0.75)]     # ring finger, distal
    for base, head, rs, rb, rh in bones:
        b = np.asarray(base, float); hd = np.asarray(head, float)
        k = np.linspace(0, 1, 70)
        rad = rs + (rb - rs) * (1 - L.smooth(0, 0.28, k)) ** 1.5 + (rh - rs) * L.smooth(0.75, 1.0, k) ** 1.2
        rad = rad * (1 - 0.35 * L.smooth(0.93, 1.0, k))                  # the tuft rounds off
        U = b[0] + (hd[0] - b[0]) * k; V = b[1] + (hd[1] - b[1]) * k
        S, N = L.surface(U, V)
        P = S + N * 0.9                                                  # the fingers rest in front of the face
        Tn = np.gradient(P, axis=0); Tn /= np.linalg.norm(Tn, axis=1, keepdims=True)
        ring = 24; verts = []
        Nn = N - Tn * np.sum(N * Tn, 1, keepdims=True); Nn /= np.linalg.norm(Nn, axis=1, keepdims=True)
        Bn = np.cross(Tn, Nn)
        for i in range(len(P)):
            rx = rad[i] / 10; rz = rad[i] / 10 * 0.75
            for j in range(ring):
                a = 2 * math.pi * j / ring
                verts.append(P[i] + Bn[i] * math.cos(a) * rx + Nn[i] * math.sin(a) * rz)
        faces = [f[::-1] for f in grid_faces(ring, len(P), wrap_u=True)]
        c0 = len(verts); verts.append(P[0]); c1 = len(verts); verts.append(P[-1])
        for j in range(ring):
            faces.append((c0, (j + 1) % ring, j)); n0 = (len(P) - 1) * ring
            faces.append((c1, n0 + j, n0 + (j + 1) % ring))
        mesh_obj('bone', verts, faces, mat)
        # cortex: a bone is denser at its walls; a thinner solid inside, turned inside out, takes the marrow away
        cen = np.repeat(P, ring, axis=0)
        iv = list(cen + (np.asarray(verts[:-2]) - cen) * 0.62) + [P[0], P[-1]]
        mesh_obj('marrow', iv, [f[::-1] for f in faces], mat)


if MODE in ('clay', 'hw'):
    build_proxy()
if MODE in ('hw', 'xray'):
    if not (MODE == 'xray' and os.environ.get('DY_NOPANEL')):
        panel()  # for the film, xray.py works the plates' density out from layout.machine_h (DY_NOPANEL=1)
    for (u, v) in L.BOLTS:
        bolt(u, v)
    mechanism()
if MODE == 'xray':
    nose_screws()
if MODE == 'xray-eye':
    lens_eye()
if MODE == 'xray-hand':
    finger_bones()

# ── passes out through the compositor, as linear EXR ──
vl = sc.view_layers[0]
if MODE == 'hw':
    vl.cycles.use_pass_shadow_catcher = True
sc.use_nodes = True
tree = sc.node_tree; tree.nodes.clear()
rl = tree.nodes.new('CompositorNodeRLayers')
fo = tree.nodes.new('CompositorNodeOutputFile'); fo.base_path = OUT
fo.format.file_format = 'OPEN_EXR'; fo.format.color_depth = '32'; fo.format.color_mode = 'RGBA'
fo.file_slots.clear()
fo.file_slots.new(MODE + '_rgba'); tree.links.new(rl.outputs['Image'], fo.inputs[MODE + '_rgba'])
if MODE == 'hw':
    fo.file_slots.new(MODE + '_shadow'); tree.links.new(rl.outputs['Shadow Catcher'], fo.inputs[MODE + '_shadow'])
comp = tree.nodes.new('CompositorNodeComposite'); tree.links.new(rl.outputs['Image'], comp.inputs['Image'])
sc.frame_set(1)
bpy.ops.render.render(write_still=False)
for fn in os.listdir(OUT):                                 # the file output node adds the frame number: drop it
    if fn.startswith(MODE + '_') and fn.endswith('0001.exr'):
        dst = os.path.join(OUT, fn.replace('0001.exr', '.exr'))
        if os.path.exists(dst): os.remove(dst)
        os.rename(os.path.join(OUT, fn), dst)
print('done', MODE, OUT)
