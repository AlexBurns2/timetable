"""Dystopia, Home round 4: every solid part, rendered in a separate, headless Blender (never the owner's own).

  socket  the open socket where her left eye was: a bright machined rim round a bore that drops into black, and inside it
          rows of laced cable runs (bundles tied with lacing cord in regular knots, pinned in rows, with banded sleeves),
          seen only where the light reaches in
  brow    the top edge of the socket housing along her left brow line: a sharp bevel catching the light, bare steel under it
  tag     the inspection tag at the temple: a punched date grid (no words), riveted on
  film    the protective film on the newest panels, and its one corner peeling up by its pull tab
  screw   one screw head, set into the surface

Each part is drawn in the photo's own pixels (layout4.py) with an orthographic camera looking straight at it, 1 Blender
unit = 100 px, rendered at twice the photo's size for comp4.py to take down. One soft source above the camera and a little
to the left, as the catchlights show, and a dim room. The socket also writes a depth map (socket-depth.png): comp4.py
darkens its insides with depth from it, so the cable runs show only near the opening.

usage: "C:/Program Files/Blender Foundation/Blender 4.2/blender.exe" -b --factory-startup -P tools/dystopia/parts4.py -- <mode> <out.png> [samples]
writes a 16-bit RGBA PNG (sRGB, Standard view) of the box comp4.box(mode)."""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector
import layout4 as L

argv = sys.argv[sys.argv.index('--') + 1:]
MODE, OUT = argv[0], os.path.abspath(argv[1])
SAMPLES = int(argv[2]) if len(argv) > 2 else 128
random.seed(7)


def box(mode):
    """the part's box in photo pixels (x0, y0, x1, y1); comp4.py uses the same"""
    if mode == 'socket':
        cx, cy = L.SOCKET; rx, ry = L.RIM_OUT
        return (cx - rx - 40, cy - ry - 40, cx + rx + 40, cy + ry + 40)
    if mode == 'brow':
        xs = [p[0] for p in L.BROW_TOP]; ys = [p[1] for p in L.BROW_TOP]
        return (min(xs) - 30, min(ys) - 30, max(xs) + 30, max(ys) + L.BROW_STEEL + 40)
    if mode == 'tag':
        cx, cy = L.TAG_C
        return (cx - 150, cy - 140, cx + 150, cy + 140)
    if mode == 'film':
        pts = [p for k, (poly, _, film) in L.PANELS.items() if film for p in poly]
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        return (min(xs) - 20, min(ys) - 20, max(xs) + 20, max(ys) + 20)
    if mode == 'screw':
        return (0, 0, 48, 48)
    raise SystemExit('mode: socket, brow, tag, film or screw')


X0, Y0, X1, Y1 = box(MODE)
CX, CY = (X0 + X1) / 2, (Y0 + Y1) / 2


def P(x, y, z=0.0):
    """photo pixel -> Blender point (the box's centre at the origin, y up, z towards the camera)"""
    return Vector(((x - CX) / 100.0, -(y - CY) / 100.0, z))


bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True
try:
    sc.cycles.device = 'GPU'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
    for d in prefs.devices: d.use = True
except Exception:
    sc.cycles.device = 'CPU'
sc.view_settings.view_transform = 'Standard'
sc.view_settings.exposure = -2.0          # headroom for the metal's highlights: comp4.py multiplies by 4 and rolls them off
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_depth = '16'
sc.render.image_settings.color_mode = 'RGBA'
sc.render.film_transparent = True
try:
    sc.cycles.film_transparent_glass = True
except Exception:
    pass
sc.render.resolution_x = int(round((X1 - X0) * 2)); sc.render.resolution_y = int(round((Y1 - Y0) * 2))
sc.render.resolution_percentage = 100

cam = bpy.data.cameras.new('cam'); cam.type = 'ORTHO'; cam.ortho_scale = max(X1 - X0, Y1 - Y0) / 100.0
cam.clip_end = 100
co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co); sc.camera = co
co.location = (0, 0, 30)

# the light: a soft window above the camera, a little to the left, with no hard edge (a hard-edged sun cuts notches into
# the rim's highlights); and a dim room, brighter overhead. All of it is the world, so Cycles samples it as one.
#   strength = room(y) + PEAK * exp(-SHARP * (1 - cos(angle from the light)))
# which lights a surface facing it with about 2 pi PEAK / SHARP = 2.4, the level the skin's brightness gives.
SHARP, PEAK = 11.5, 4.4
world = bpy.data.worlds.new('room'); sc.world = world; world.use_nodes = True
wn = world.node_tree.nodes; wl = world.node_tree.links
bg = wn['Background']
tc = wn.new('ShaderNodeTexCoord'); sep = wn.new('ShaderNodeSeparateXYZ')
wl.new(tc.outputs['Generated'], sep.inputs[0])
mr = wn.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -0.2; mr.inputs['From Max'].default_value = 1.0
mr.inputs['To Min'].default_value = 0.01; mr.inputs['To Max'].default_value = 0.30
wl.new(sep.outputs['Y'], mr.inputs['Value'])
dt = wn.new('ShaderNodeVectorMath'); dt.operation = 'DOT_PRODUCT'; dt.inputs[1].default_value = Vector(L.LIGHT3).normalized()
wl.new(tc.outputs['Generated'], dt.inputs[0])
m1 = wn.new('ShaderNodeMath'); m1.operation = 'MULTIPLY_ADD'; m1.inputs[1].default_value = SHARP; m1.inputs[2].default_value = -SHARP
wl.new(dt.outputs['Value'], m1.inputs[0])
e1 = wn.new('ShaderNodeMath'); e1.operation = 'EXPONENT'; wl.new(m1.outputs[0], e1.inputs[0])
m2 = wn.new('ShaderNodeMath'); m2.operation = 'MULTIPLY_ADD'; m2.inputs[1].default_value = PEAK
wl.new(e1.outputs[0], m2.inputs[0]); wl.new(mr.outputs['Result'], m2.inputs[2])
wl.new(m2.outputs[0], bg.inputs['Strength'])
bg.inputs['Color'].default_value = (1, 1, 1, 1)
try:
    world.cycles.sampling_method = 'MANUAL'; world.cycles.sample_map_resolution = 1024
except Exception:
    pass


def mat(name, base, metal, rough, bump=0.0, bscale=200.0, stretch=None, rough_var=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; l = nt.links
    b = n['Principled BSDF']
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    col = (base, base, base, 1)
    b.inputs['Base Color'].default_value = col
    tco = n.new('ShaderNodeTexCoord')
    vec = tco.outputs['Object']
    if stretch:
        mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch
        l.new(vec, mp.inputs['Vector']); vec = mp.outputs['Vector']
    if bump:
        tx = n.new('ShaderNodeTexNoise'); tx.inputs['Scale'].default_value = bscale; tx.inputs['Detail'].default_value = 10
        l.new(vec, tx.inputs['Vector'])
        bm = n.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = bump
        l.new(tx.outputs['Fac'], bm.inputs['Height']); l.new(bm.outputs['Normal'], b.inputs['Normal'])
    if rough_var:
        tr = n.new('ShaderNodeTexNoise'); tr.inputs['Scale'].default_value = 6; tr.inputs['Detail'].default_value = 6
        l.new(tco.outputs['Object'], tr.inputs['Vector'])
        rm = n.new('ShaderNodeMapRange'); rm.inputs['To Min'].default_value = max(rough - rough_var, 0.02)
        rm.inputs['To Max'].default_value = rough + rough_var
        l.new(tr.outputs['Fac'], rm.inputs['Value']); l.new(rm.outputs['Result'], b.inputs['Roughness'])
    return m


def mesh_obj(name, verts, faces, m, smooth=True, sharp=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    ob.data.materials.append(m)
    if smooth:
        for p in me.polygons: p.use_smooth = True
        if sharp:
            try:
                me.set_sharp_from_angle(angle=math.radians(sharp))
            except Exception:
                pass
    return ob


def cyl(name, a, b, r, m, n=16, caps=True):
    a = Vector(a); b = Vector(b); d = b - a
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d.length, vertices=n, end_fill_type='NGON' if caps else 'NOTHING',
                                        location=(a + b) / 2)
    ob = bpy.context.object; ob.name = name
    ob.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    ob.data.materials.append(m)
    bpy.ops.object.shade_smooth()
    return ob


def torus(name, centre, axis, R, r, m, seg=24):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=seg, minor_segments=8,
                                     location=centre)
    ob = bpy.context.object; ob.name = name
    ob.rotation_euler = Vector(axis).to_track_quat('Z', 'Y').to_euler()
    ob.data.materials.append(m); bpy.ops.object.shade_smooth()
    return ob


def grime(m, amount, scale=14.0):
    """old, handled metal: the base darkened in blotches, more of it in the low spots (ambient occlusion)"""
    n = m.node_tree.nodes; l = m.node_tree.links; b = n['Principled BSDF']
    base = b.inputs['Base Color'].default_value[:]
    tc = n.new('ShaderNodeTexCoord'); nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale
    nz.inputs['Detail'].default_value = 8; l.new(tc.outputs['Object'], nz.inputs['Vector'])
    ao = n.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.08
    mx = n.new('ShaderNodeMath'); mx.operation = 'MULTIPLY'; l.new(nz.outputs['Fac'], mx.inputs[0]); l.new(ao.outputs['AO'], mx.inputs[1])
    mr = n.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.2; mr.inputs['From Max'].default_value = 0.75
    mr.inputs['To Min'].default_value = 1 - amount; mr.inputs['To Max'].default_value = 1.0
    l.new(mx.outputs[0], mr.inputs['Value'])
    mc = n.new('ShaderNodeMix'); mc.data_type = 'RGBA'; mc.blend_type = 'MULTIPLY'; mc.inputs['Factor'].default_value = 1.0
    mc.inputs[6].default_value = base
    cc = n.new('ShaderNodeCombineColor')
    for i in range(3): l.new(mr.outputs['Result'], cc.inputs[i])
    l.new(cc.outputs[0], mc.inputs[7]); l.new(mc.outputs[2], b.inputs['Base Color'])


# ── the socket ──
def turned(name, base, rough):
    """machined metal, turned on a lathe: fine rings round the socket's axis, so its highlights stretch across them"""
    m = mat(name, base, 1.0, rough, bump=0.004, bscale=900)
    n = m.node_tree.nodes; l = m.node_tree.links; b = n['Principled BSDF']
    tg = n.new('ShaderNodeTangent'); tg.direction_type = 'RADIAL'; tg.axis = 'Z'
    l.new(tg.outputs['Tangent'], b.inputs['Tangent'])
    b.inputs['Anisotropic'].default_value = 0.15
    # the lathe's fine rings, and old dirt in the low places
    tc = n.new('ShaderNodeTexCoord'); wv = n.new('ShaderNodeTexWave'); wv.wave_type = 'RINGS'; wv.rings_direction = 'Z'
    wv.inputs['Scale'].default_value = 55; wv.inputs['Distortion'].default_value = 1.5; wv.inputs['Detail'].default_value = 3
    l.new(tc.outputs['Object'], wv.inputs['Vector'])
    bmp = n.new('ShaderNodeBump'); bmp.inputs['Strength'].default_value = 0.06; bmp.inputs['Distance'].default_value = 0.002
    l.new(wv.outputs['Fac'], bmp.inputs['Height']); l.new(bmp.outputs['Normal'], b.inputs['Normal'])
    rr = n.new('ShaderNodeTexNoise'); rr.inputs['Scale'].default_value = 3.5; rr.inputs['Detail'].default_value = 6
    l.new(tc.outputs['Object'], rr.inputs['Vector'])
    rm = n.new('ShaderNodeMapRange'); rm.inputs['From Min'].default_value = 0.35; rm.inputs['From Max'].default_value = 0.65
    rm.inputs['To Min'].default_value = rough * 0.8; rm.inputs['To Max'].default_value = rough * 2.2
    l.new(rr.outputs['Fac'], rm.inputs['Value']); l.new(rm.outputs['Result'], b.inputs['Roughness'])
    grime(m, 0.35, 9.0)
    return m


def wire(name, pts, r, m):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 3
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, q in enumerate(pts):
        sp.points[i].co = (q.x, q.y, q.z, 1)
    ob = bpy.data.objects.new(name, cu); sc.collection.objects.link(ob); ob.data.materials.append(m)
    return ob


def socket():
    cx, cy = L.SOCKET
    o = P(cx, cy)
    rim = turned('rim', 0.78, 0.2)
    wall = mat('bore', 0.22, 1.0, 0.5, bump=0.05, bscale=150)
    ri = (L.RIM_IN[0] / 100.0, L.RIM_IN[1] / 100.0)
    # the rim's profile, from its outer foot to its inner lip: (0 inner .. 1 outer, height)
    prof = [(1.00, -0.02), (0.975, 0.06), (0.93, 0.115), (0.86, 0.14), (0.72, 0.158), (0.58, 0.155), (0.50, 0.145),
            (0.45, 0.13), (0.20, -0.01), (0.05, -0.08), (0.00, -0.22)]
    N = 256
    verts = []; faces = []
    # every ring is the inner ellipse pushed out (or in) by a constant distance, so the profile keeps the same slopes all
    # the way round (scaling the ellipse instead makes its edges turn sharp in some places and soft in others)
    W = L.RIM_W / 100.0
    rings = [(u * W, z) for u, z in prof]
    for z in [-0.5, -1.0, -1.8, -2.8, -4.0, -5.5, -7.0, -L.BORE_DEPTH]:       # the bore, narrowing a little going in
        rings.append((-0.02 - 0.075 * (-z), z))
    for (off, z) in rings:
        for i in range(N):
            t = 2 * math.pi * i / N
            nx, ny = ri[1] * math.cos(t), ri[0] * math.sin(t); nl = math.hypot(nx, ny)
            verts.append(o + Vector((ri[0] * math.cos(t) + off * nx / nl, ri[1] * math.sin(t) + off * ny / nl, z)))
    nr = len(rings)
    for j in range(nr - 1):
        for i in range(N):
            a0 = j * N + i; a1 = j * N + (i + 1) % N
            faces.append((a0, a1, a1 + N, a0 + N))
    c = len(verts); verts.append(o + Vector((0, 0, -L.BORE_DEPTH)))
    for i in range(N):
        faces.append(((nr - 1) * N + (i + 1) % N, (nr - 1) * N + i, c))
    ob = mesh_obj('rim', verts, faces, rim, sharp=30)
    ob.data.materials.append(wall)
    nrim = len(prof) - 1
    for p in ob.data.polygons:
        p.material_index = 0 if p.index < nrim * N else 1
    # the cable forms: laced bundles in rows across the bore, stepping down and back; single wires break out of each
    # to a row of terminal pins on the plate behind it, and some carry banded sleeves (bands, not numbers)
    ins = [mat('ins_a', 0.10, 0.0, 0.45, bump=0.05, bscale=400), mat('ins_b', 0.32, 0.0, 0.42, bump=0.05, bscale=400),
           mat('ins_c', 0.55, 0.0, 0.4, bump=0.05, bscale=400)]
    cord = mat('cord', 0.42, 0.0, 0.75, bump=0.25, bscale=1500)
    sleeve = mat('sleeve', 0.72, 0.0, 0.35)
    band = mat('band', 0.04, 0.0, 0.5)
    term = mat('terminal', 0.62, 1.0, 0.32, bump=0.02, bscale=300)
    plate = mat('plate', 0.10, 1.0, 0.6, bump=0.06, bscale=60)
    R = 0.042                                   # one wire
    pack = [(0.0, 0.0)] + [(2 * R * math.cos(i * math.pi / 3), 2 * R * math.sin(i * math.pi / 3)) for i in range(6)] + \
           [(4 * R * math.cos(i * math.pi / 6), 4 * R * math.sin(i * math.pi / 6)) * 1 for i in range(12)]
    pack = [(dy * (0.93 if k >= 7 else 1), dz * (0.93 if k >= 7 else 1)) for k, (dy, dz) in enumerate(pack)]
    BR = 5 * R                                  # the bundle's radius
    rows = []
    for k in range(5):
        z = -0.5 - 1.1 * k
        y = 1.3 - 0.92 * k
        ax, ay = ri[0] - 0.02 - 0.075 * (-z), ri[1] - 0.02 - 0.075 * (-z)
        if abs(y) >= ay * 0.9:
            continue
        half = ax * math.sqrt(1 - (y / ay) ** 2)
        rows.append((k, y, z, half))
    for k, y, z, half in rows:
        # the plate behind the row, with its terminal pins along the lower edge
        bpy.ops.mesh.primitive_cube_add(size=1, location=o + Vector((0, y - 0.18, z - BR - 0.16)))
        pl = bpy.context.object; pl.scale = (2 * half + 0.8, 0.86, 0.1); pl.data.materials.append(plate)
        tx = -half + 0.25; terms = []
        while tx < half - 0.2:
            bpy.ops.mesh.primitive_cube_add(size=1, location=o + Vector((tx, y - 0.48, z - BR - 0.02)))
            tm = bpy.context.object; tm.scale = (0.028, 0.06, 0.2); tm.data.materials.append(term)
            terms.append(tx); tx += 0.105
        # the bundle
        for i, (dy, dz) in enumerate(pack):
            cyl('w', o + Vector((-half - 0.4, y + dy, z + dz)), o + Vector((half + 0.4, y + dy, z + dz)), R * 0.98,
                ins[(i * 7 + k * 3) % 3], n=10)
        # lacing: a lockstitch every so often, each turn of cord a little slanted, its knot on the near side
        x = -half + 0.1 + 0.05 * (k % 2)
        while x < half - 0.05:
            torus('lace', o + Vector((x, y, z)), (1, 0.16, 0), BR + 0.008, 0.009, cord, seg=28)
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.026, segments=10, ring_count=6,
                                                 location=o + Vector((x + 0.012, y - 0.06, z + BR + 0.012)))
            kn = bpy.context.object; kn.scale = (1.4, 1, 0.8); kn.data.materials.append(cord); bpy.ops.object.shade_smooth()
            x += 0.34
        # breakouts: a wire leaves the underside of the bundle and drops to its pin
        for j, txj in enumerate(terms):
            if (j + k) % 3:
                continue
            a = o + Vector((txj - 0.12, y - BR * 0.8, z + 0.02))
            b = o + Vector((txj, y - 0.43, z - BR + 0.1))
            ctrl = o + Vector((txj - 0.02, y - 0.38, z + 0.04))
            pts = [(1 - t) ** 2 * a + 2 * (1 - t) * t * ctrl + t * t * b for t in [i / 7 for i in range(8)]]
            wire('brk', pts, R * 0.9, ins[(j + k) % 3])
            if j % 2 == 0:                       # a banded sleeve near the pin
                s0 = pts[4]; s1 = pts[6]
                cyl('slv', s0, s1, R * 1.25, sleeve, n=12)
                for bb in range(1 + (j // 2 + k) % 3):
                    t0 = 0.15 + 0.26 * bb
                    cyl('bnd', s0.lerp(s1, t0), s0.lerp(s1, t0 + 0.12), R * 1.3, band, n=12)
        # a clip where the form meets the bore wall at each end
        for sx in (-1, 1):
            torus('clip', o + Vector((sx * (half - 0.05), y, z)), (1, 0, 0), BR + 0.03, 0.03, term, seg=28)


def depth_map(path, scale=1.0):
    """after the beauty pass: a second render where every surface glows exp(z / scale), linear; comp4.py uses it to
    darken the inside of the bore with depth (scale in Blender units)"""
    em = bpy.data.materials.new('depth'); em.use_nodes = True
    n = em.node_tree.nodes; l = em.node_tree.links
    for x in list(n): n.remove(x)
    out = n.new('ShaderNodeOutputMaterial'); es = n.new('ShaderNodeEmission')
    geo = n.new('ShaderNodeNewGeometry'); sz = n.new('ShaderNodeSeparateXYZ'); l.new(geo.outputs['Position'], sz.inputs[0])
    mm = n.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = 1.0 / scale
    l.new(sz.outputs['Z'], mm.inputs[0])
    ex = n.new('ShaderNodeMath'); ex.operation = 'EXPONENT'; l.new(mm.outputs[0], ex.inputs[0])
    cl = n.new('ShaderNodeClamp'); l.new(ex.outputs[0], cl.inputs['Value'])
    cc = n.new('ShaderNodeCombineColor')
    for i in range(3): l.new(cl.outputs[0], cc.inputs[i])
    l.new(cc.outputs[0], es.inputs['Color']); es.inputs['Strength'].default_value = 1.0
    l.new(es.outputs[0], out.inputs['Surface'])
    for ob in sc.objects:
        if ob.type in ('MESH', 'CURVE'):
            ob.data.materials.clear() if ob.type == 'CURVE' else None
            if ob.type == 'CURVE':
                ob.data.materials.append(em)
    bpy.context.view_layer.material_override = em
    sc.view_settings.view_transform = 'Raw'; sc.view_settings.exposure = 0
    sc.cycles.samples = 16; sc.cycles.use_denoising = False
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


# ── the brow: bevel and bare steel, swept along the brow line ──
def sweep(poly, prof, m_list, name):
    pts = [P(x, y) for x, y in poly]
    n = len(pts)
    dirs = []
    for i in range(n):
        a = pts[max(i - 1, 0)]; b = pts[min(i + 1, n - 1)]
        t = (b - a).normalized(); dirs.append(t)
    verts = []; faces = []
    for i, p in enumerate(pts):
        t = dirs[i]; nrm = Vector((t.y, -t.x, 0))                   # pointing down the picture
        if nrm.y > 0: nrm = -nrm
        if 0 < i < n - 1:                                           # mitre the angled corners
            t0 = (pts[i] - pts[i - 1]).normalized(); n0 = Vector((t0.y, -t0.x, 0)); n0 = -n0 if n0.y > 0 else n0
            k = 1.0 / max(nrm.dot(n0), 0.5)
        else:
            k = 1.0
        for v, z in prof:
            verts.append(p + nrm * (v / 100.0) * k + Vector((0, 0, z)))
    np_ = len(prof)
    for i in range(n - 1):
        for j in range(np_ - 1):
            a = i * np_ + j
            faces.append((a, a + 1, a + np_ + 1, a + np_))
    # end caps
    faces.append(tuple(range(np_ - 1, -1, -1))); faces.append(tuple((n - 1) * np_ + j for j in range(np_)))
    ob = mesh_obj(name, verts, faces, m_list[0], sharp=20)
    for m in m_list[1:]:
        ob.data.materials.append(m)
    return ob, np_


def brow():
    bevel = mat('bevel', 0.66, 1.0, 0.17, bump=0.006, bscale=900, rough_var=0.07)
    steel = mat('bare', 0.24, 1.0, 0.42, bump=0.015, bscale=60, stretch=(0.05, 1.0, 1.0), rough_var=0.08)
    B, S = L.BROW_BEVEL, L.BROW_STEEL
    # the bevel tilts about 18 degrees up the face, so it mirrors the window above the camera: a bright line
    F_ = S - B                                                # the bare steel face: crowned like a brow ridge
    prof = [(-3, -0.10), (0, -0.005), (1.5, 0.02), (B * 0.4, 0.062), (B * 0.75, 0.084), (B, 0.093), (B + 1.5, 0.10),
            (B + 0.3 * F_, 0.135), (B + 0.6 * F_, 0.13), (S - 6, 0.095), (S - 3, 0.075), (S, 0.03), (S + 3, -0.08)]
    ob, np_ = sweep(L.BROW_TOP, prof, [bevel, steel], 'brow')
    for p in ob.data.polygons:
        j = p.vertices[0] % np_
        p.material_index = 0 if j in (1, 2, 3, 4) else 1


# ── the inspection tag ──
def tag():
    cx, cy = L.TAG_C; w, h = L.TAG_SIZE
    o = P(cx, cy, 0.06)
    alu = mat('alu', 0.5, 1.0, 0.5, bump=0.025, bscale=90, rough_var=0.15)
    grime(alu, 0.25, 30.0)
    rivet = mat('rivet', 0.45, 1.0, 0.5, bump=0.03, bscale=300)
    dark = mat('hole', 0.02, 0.0, 0.9)
    bpy.ops.mesh.primitive_cube_add(size=1, location=o)
    pl = bpy.context.object; pl.scale = (w / 100.0, h / 100.0, 0.04)
    bv = pl.modifiers.new('round', 'BEVEL'); bv.width = 0.12; bv.segments = 6; bv.affect = 'EDGES'
    bpy.ops.object.transform_apply(scale=True)
    for e in pl.data.edges:
        e.select = False
    # round only the four corners: bevel the vertical edges
    bm = bmesh.new(); bm.from_mesh(pl.data)
    for e in bm.edges:
        v0, v1 = e.verts
        e.select = abs(v0.co.x - v1.co.x) < 1e-6 and abs(v0.co.y - v1.co.y) < 1e-6
    bw = bm.edges.layers.float.get('bevel_weight_edge') or bm.edges.layers.float.new('bevel_weight_edge')
    for e in bm.edges:
        e[bw] = 1.0 if e.select else 0.0
    bm.to_mesh(pl.data); bm.free()
    bv.limit_method = 'WEIGHT'
    pl.data.materials.append(alu)
    # the date grid, printed in dark ink: 4 rows by 6 columns, a heavier border; a header of bars where words would be
    ink = mat('ink', 0.035, 0.0, 0.55, bump=0.02, bscale=400)
    zt = 0.02 + 0.0025                                       # on the plate's top face
    gw, gh = w / 100.0 * 0.78, h / 100.0 * 0.62
    gx0, gy0 = -gw / 2, -gh / 2 - 0.12
    def bar(x, y, sx, sy):
        bpy.ops.mesh.primitive_cube_add(size=1, location=o + Vector((x, y, zt)))
        r = bpy.context.object; r.scale = (sx, sy, 0.004); r.data.materials.append(ink)
    for i in range(7):
        bar(gx0 + gw * i / 6, gy0 + gh / 2, 0.034 if i in (0, 6) else 0.018, gh + 0.03)
    for j in range(5):
        bar(gx0 + gw / 2, gy0 + gh * j / 4, gw + 0.03, 0.034 if j in (0, 4) else 0.018)
    for i in range(6):
        bar(gx0 + gw * (i + 0.5) / 6, gy0 + gh + 0.17, gw / 6 * (0.75 if i % 2 else 0.45), 0.075)
    # punched cells: holes right through
    cut = []
    for (ci, cj) in [(1, 0), (4, 1), (2, 3)]:
        x = gx0 + gw * (ci + 0.5) / 6; y = gy0 + gh * (cj + 0.5) / 4
        bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=0.5, vertices=24, location=o + Vector((x, y, 0)))
        cut.append(bpy.context.object)
    for c in cut:
        bo = pl.modifiers.new('punch', 'BOOLEAN'); bo.operation = 'DIFFERENCE'; bo.object = c
        c.hide_render = True
    # rivets, two at each end
    for sx in (-1, 1):
        for sy in (-1, 1):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.085, segments=24, ring_count=12,
                                                 location=o + Vector((sx * (w / 200.0 - 0.17), sy * (h / 200.0 - 0.2), 0.02)))
            rv = bpy.context.object; rv.scale = (1, 1, 0.22); rv.data.materials.append(rivet); bpy.ops.object.shade_smooth()
    # the whole tag turned a little
    for ob in list(sc.objects):
        if ob.type == 'MESH':
            ob.select_set(True)
    bpy.ops.object.select_all(action='DESELECT')
    pivot = bpy.data.objects.new('pivot', None); sc.collection.objects.link(pivot); pivot.location = o
    for ob in list(sc.objects):
        if ob.type == 'MESH':
            ob.parent = pivot; ob.matrix_parent_inverse = pivot.matrix_world.inverted()
    pivot.rotation_euler = (0, 0, math.radians(-L.TAG_ROT))


# ── the film ──
def inset(poly, d):
    """the polygon pushed d px inwards"""
    n = len(poly); area = 0.5 * sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n))
    sgn = 1 if area > 0 else -1
    lines = []
    for i in range(n):
        a, b = Vector(poly[i]), Vector(poly[(i + 1) % n]); t = (b - a).normalized()
        nr = Vector((-t.y, t.x)) * sgn
        lines.append((a + nr * d, t))
    out = []
    for i in range(n):
        (p1, t1), (p2, t2) = lines[i - 1], lines[i]
        det = t1.x * (-t2.y) - (-t2.x) * t1.y
        if abs(det) < 1e-9:
            out.append(tuple(p2)); continue
        dp = p2 - p1
        k = (dp.x * (-t2.y) - (-t2.x) * dp.y) / det
        out.append(tuple(p1 + t1 * k))
    return out


def film():
    """the protective film on the newest panels. A clear sheet only shows by what it does to the panel under it, so this
    renders three passes over a stand-in panel (a flat plane): white under the film (-w), black under it (-b), and white
    with no film (-bare). comp4.py takes the film's own reflection from -b and what it lets through from
    (-w minus -b) / -bare, and lays both on the photo's panel: the shadow of the lifted corner comes with them."""
    fm = mat('film', 0.92, 0.0, 0.06)
    nt = fm.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Transmission Weight'].default_value = 0.84; b.inputs['IOR'].default_value = 1.45   # a little milky
    # the sheet isn't quite flat: broad, shallow waves, so parts of it catch the window
    tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 0.9; nz.inputs['Detail'].default_value = 2
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    bm_ = nt.nodes.new('ShaderNodeBump'); bm_.inputs['Strength'].default_value = 0.08; bm_.inputs['Distance'].default_value = 0.5
    nt.links.new(nz.outputs['Fac'], bm_.inputs['Height']); nt.links.new(bm_.outputs['Normal'], b.inputs['Normal'])
    tabm = mat('tab', 0.55, 0.0, 0.45)
    th = 0.012
    films = []

    def slab(name, q_top, q_bot):
        bm = bmesh.new()
        top = [bm.verts.new(P(x, y, th)) for x, y in q_top]
        bot = [bm.verts.new(P(x, y, 0.0015)) for x, y in q_bot]
        bm.faces.new(top); bm.faces.new(list(reversed(bot)))
        n = len(q_top)
        for i in range(n):
            bm.faces.new((top[i], bot[i], bot[(i + 1) % n], top[(i + 1) % n]))
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); ob.data.materials.append(fm)
        films.append(ob)

    INS = L.GAP / 2 + 7                        # the film stops a little short of the panel's edge
    q = inset(L.PANELS['undereye_out'][0], INS)
    c = Vector(q[0]); e1 = (Vector(q[1]) - c).normalized(); e2 = (Vector(q[-1]) - c).normalized()
    fa, fb = c + e1 * 165, c + e2 * 140         # the fold, across the corner that peels
    for k, (poly, _, filmed) in L.PANELS.items():
        if not filmed:
            continue
        poly = [(x, y + 120 if y >= L.BAND[3] else y) for x, y in poly]   # no film edge along the band's bottom
        qt = inset(poly, INS); qb = inset(poly, INS - 1.5)    # the cut edge slopes, so it catches a thin line of light
        if k == 'undereye_out':                                # the peeled corner is gone from the flat sheet
            qt = [tuple(fa)] + qt[1:] + [tuple(fb)]
            qb = [tuple(fa)] + qb[1:] + [tuple(fb)]
        slab('film_' + k, qt, qb)
    # the flap: the corner triangle, turned up about the fold and curling as it goes, 48 degrees at its tip
    axis = (fb - fa).normalized(); nrm = Vector((-axis.y, axis.x))
    if (c - fa).dot(nrm) < 0: nrm = -nrm
    span = (c - fa).dot(nrm); TURN = math.radians(48)
    def lift(pf):
        s_ = (pf - fa).dot(nrm); w_ = (pf - fa).dot(axis)
        # integrate the curl: angle grows evenly from 0 at the fold to TURN at the tip
        n_ = 12; u = z = 0.0
        for i in range(n_):
            a_ = TURN * (i + 0.5) / n_ * s_ / span
            u += math.cos(a_) * s_ / n_; z += math.sin(a_) * s_ / n_
        p2 = fa + axis * w_ + nrm * u
        return P(p2.x, p2.y, th + z / 100.0)
    S_, T_ = 24, 24
    verts = []; faces = []
    for i in range(S_ + 1):
        be = i / S_
        for j in range(T_ + 1):
            pf = (fa.lerp(fb, j / T_)) * (1 - be) + c * be
            verts.append(lift(pf))
    for i in range(S_):
        for j in range(T_):
            a0 = i * (T_ + 1) + j
            faces.append((a0, a0 + 1, a0 + T_ + 2, a0 + T_ + 1))
    fl = mesh_obj('flap', verts, faces, fm)
    fl.modifiers.new('thick', 'SOLIDIFY').thickness = th
    films.append(fl)
    # the pull tab: a short tongue carrying on from the tip
    tipd = Vector((math.cos(TURN) * nrm.x, math.cos(TURN) * nrm.y))
    tip = lift(c)
    side = Vector((axis.x, -axis.y, 0)) * 0.13
    fwd = Vector((tipd.x, -tipd.y, math.sin(TURN))).normalized() * 0.5
    tv = [tip - side, tip + side, tip + side + fwd, tip - side + fwd]
    tb = mesh_obj('tab', tv, [(0, 1, 2, 3)], tabm)
    tb.modifiers.new('thick', 'SOLIDIFY').thickness = 0.02
    films.append(tb)
    return films


def film_passes(films):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0))
    pl = bpy.context.object; pl.scale = ((X1 - X0) / 100.0 + 1, (Y1 - Y0) / 100.0 + 1, 1)
    under = bpy.data.materials.new('under'); under.use_nodes = True
    ub = under.node_tree.nodes['Principled BSDF']; ub.inputs['Roughness'].default_value = 1.0
    ub.inputs['Specular IOR Level'].default_value = 0.0
    pl.data.materials.append(under)
    sc.render.film_transparent = False
    for tag_, alb, show in (('-w', 0.8, True), ('-b', 0.0, True), ('-bare', 0.8, False)):
        ub.inputs['Base Color'].default_value = (alb, alb, alb, 1)
        for f in films: f.hide_render = not show
        sc.render.filepath = OUT.replace('.png', tag_ + '.png')
        bpy.ops.render.render(write_still=True)


# ── a screw, set in ──
def screw():
    o = P(24, 24)
    head = mat('screwhead', 0.55, 1.0, 0.35, bump=0.05, bscale=200)
    dark = mat('socket', 0.03, 0.0, 0.8)
    r = L.SCREW_R / 100.0
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=0.04, vertices=48, location=o + Vector((0, 0, -0.012)))
    hd = bpy.context.object; hd.data.materials.append(head)
    bv = hd.modifiers.new('b', 'BEVEL'); bv.width = 0.012; bv.segments = 3
    bpy.ops.mesh.primitive_cylinder_add(radius=r * 0.36, depth=0.2, vertices=6, location=o + Vector((0, 0, 0.0)))
    hx = bpy.context.object; hx.hide_render = True
    bo = hd.modifiers.new('hex', 'BOOLEAN'); bo.operation = 'DIFFERENCE'; bo.object = hx
    bpy.ops.mesh.primitive_cylinder_add(radius=r * 0.34, depth=0.01, vertices=6, location=o + Vector((0, 0, -0.045)))
    bpy.context.object.data.materials.append(dark)


made = {'socket': socket, 'brow': brow, 'tag': tag, 'film': film, 'screw': screw}[MODE]()
if MODE == 'film':
    film_passes(made)
    print('done', MODE, OUT, (X0, Y0, X1, Y1)); raise SystemExit
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
if MODE == 'socket':
    depth_map(OUT.replace('.png', '-depth.png'))
print('done', MODE, OUT, (X0, Y0, X1, Y1))
