"""Dystopia, Home round 5: the socket's machine parts, built in their own frames so they don't depend on the head.

Imported by module5.py (and later scene5.py) inside a background Blender. Units are mm.

Every part has a job:
  camera head   a body (holds the sensor), a faceplate (the sub-frame every optic is screwed to), the main lens (flange,
                barrel, knurled focus ring, a diamond-cut front edge, a retaining ring with spanner notches, a coated
                front element, light baffles, a seven-blade iris, a second element), a second small camera, a depth
                sensor's flat window (its die visible under it), and one small lamp; the trunnion shafts it tilts on
  yoke          the U that carries the head: two arms with bearing bosses (the tilt axis), the tilt gearmotor coaxial on
                one arm, an e-clip on the other shaft end, the yoke's floor sitting on the pan gear
  base          the fixed part: the bearing housing (the pan axis, hollow for the cables), its flange with the mounting
                screws, a tab holding the pan gearmotor whose pinion meshes the pan gear, standoffs, the interface board
                under the hollow axis and the laced cable bundle from it to a grommet
  port ring     the ring set in the face round the module: a lip at the skin, a ledge with a gasket groove (cord in it)
                where the hatches' inner edges seat, and threaded inserts for their captive screws
  hatch         a skin shell over a ribbed, bossed moulding, a tongue on its underside that presses into the gasket, a
                hinge (two leaves, three knuckles, a pin) at the rim, a captive screw at the free edge

Frames: the head's z is the lens axis and its x the tilt axis, origin on the tilt axis; the yoke turns with the pan about
z; the base is fixed, origin at the pivot, z along the socket's normal. The port ring sits PORT_Z above the pivot."""
import math
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix

PORT_Z = 8.0                     # the face's surface above the gimbal's pivot (the tilt motor clears the port ring)
LENS_XY = (-3.2, 0.0)            # the main lens's axis on the faceplate
OPTIC_A = (5.6, 4.0)             # the second camera
OPTIC_B = (6.2, -3.6)            # the depth sensor's window
LAMP_XY = (8.6, 0.4)
FACE_Z = 6.9                     # the faceplate's front, in the head frame
FACE_R = 10.0                    # the faceplate's radius
PORT_BORE, PORT_OD = 11.6, 14.6  # the port ring's bore and outer radius


def nrm(v):
    v = np.asarray(v, float); return v / np.linalg.norm(v, axis=-1, keepdims=True)


def frame(o, x, y, z):
    m = Matrix.Identity(4)
    for i in range(3):
        m[i][0], m[i][1], m[i][2], m[i][3] = x[i], y[i], z[i], o[i]
    return m


def axis_frame(o, ax):
    ax = nrm(ax); ref = np.array([1.0, 0, 0]) if abs(ax[0]) < 0.9 else np.array([0, 1.0, 0])
    x = nrm(np.cross(ref, ax)); y = np.cross(ax, x)
    return frame(o, x, y, ax)


# ── meshes ──
def mk(name, V, F, m, smooth=True, sharp=35.0, mw=None, coll=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, p)) for p in V], [], [tuple(map(int, f)) for f in F]); me.update()
    ob = bpy.data.objects.new(name, me); (coll or bpy.context.scene.collection).objects.link(ob)
    if m is not None: ob.data.materials.append(m)
    if smooth:
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
        if sharp:
            try: me.set_sharp_from_angle(angle=math.radians(sharp))
            except Exception: pass
    if mw is not None: ob.matrix_world = mw
    me.update()
    return ob


def clean(ob, dist=1e-4, sharp=35.0):
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=dist)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data); bm.free(); ob.data.update()
    if sharp:
        try: ob.data.set_sharp_from_angle(angle=math.radians(sharp))
        except Exception: pass
    return ob


def place(name, V, F, m, mw=None, smooth=True, sharp=35.0):
    ob = mk(name, V, F, m, smooth=smooth, sharp=sharp, mw=mw)
    return clean(ob, sharp=sharp if smooth else None)


def lathe(prof, n=64, knurl=None, closed=False, fn=None):
    """a profile [(r, z)] turned round z; closed joins its last point to its first; knurl = (z0, z1, ridges, depth) cuts
    straight ridges; fn(angle, r, z) -> (r, z) reshapes points (notches)"""
    prof = list(map(tuple, prof))
    if closed: prof = prof + [prof[0]]
    prof = np.asarray(prof, float); m = len(prof)
    ang = np.linspace(0, 2 * np.pi, n, endpoint=False)
    V = []
    for a in ang:
        for r, z in prof:
            rr, zz = r, z
            if knurl and knurl[0] - 1e-6 <= z <= knurl[1] + 1e-6 and r > 0:
                ph = (a * knurl[2] / (2 * np.pi)) % 1.0
                rr = r - knurl[3] * abs(2 * ph - 1)
            if fn: rr, zz = fn(a, rr, zz)
            V.append((rr * np.cos(a), rr * np.sin(a), zz))
    F = []
    for i in range(n):
        i2 = (i + 1) % n
        for j in range(m - 1):
            F.append((i * m + j, i * m + j + 1, i2 * m + j + 1, i2 * m + j))
    return np.array(V), F


def turn(name, prof, m, mw, n=64, sharp=35.0, **kw):
    V, F = lathe(prof, n, **kw); return place(name, V, F, m, mw, sharp=sharp)


def prism(name, poly, z0, z1, m, mw=None, bevel=0.0):
    """a flat outline (counter-clockwise) between z0 and z1, its edges optionally bevelled"""
    poly = np.asarray(poly, float); n = len(poly)
    if bevel:
        # shrink the outline at the faces by the bevel (miter offset), keep it full in the middle
        e1 = np.roll(poly, -1, 0) - poly; e0 = poly - np.roll(poly, 1, 0)
        n1 = nrm(np.stack([e1[:, 1], -e1[:, 0]], 1)); n0 = nrm(np.stack([e0[:, 1], -e0[:, 0]], 1))
        bis = n0 + n1; bis = bis / np.maximum((bis * n1).sum(1, keepdims=True), 0.3)
        inner = poly - bis * bevel
        rings = [(inner, z0), (poly, z0 + bevel), (poly, z1 - bevel), (inner, z1)]
    else:
        rings = [(poly, z0), (poly, z1)]
    V = [(p[0], p[1], z) for ring, z in rings for p in ring]
    F = [tuple(range(n))[::-1], tuple(range((len(rings) - 1) * n, len(rings) * n))]
    for k in range(len(rings) - 1):
        for i in range(n):
            i2 = (i + 1) % n
            F.append((k * n + i, k * n + i2, (k + 1) * n + i2, (k + 1) * n + i))
    return place(name, V, F, m, mw, sharp=30.0)


def ring_prism(name, outer, inner, z0, z1, m, mw=None):
    """a flat ring between two loops with the same number of points (counter-clockwise), between z0 and z1"""
    outer = np.asarray(outer, float); inner = np.asarray(inner, float); n = len(outer)
    V = [(p[0], p[1], z) for z in (z0, z1) for p in outer] + [(p[0], p[1], z) for z in (z0, z1) for p in inner]
    oB, oT, iB, iT = 0, n, 2 * n, 3 * n
    F = []
    for i in range(n):
        i2 = (i + 1) % n
        F += [(oT + i, oT + i2, iT + i2, iT + i), (oB + i2, oB + i, iB + i, iB + i2),
              (oB + i, oB + i2, oT + i2, oT + i), (iB + i2, iB + i, iT + i, iT + i2)]
    return place(name, V, F, m, mw, sharp=30.0)


def sweep(path, side, up, prof, closed_path=False, closed_prof=True):
    """a profile [(across, up)] carried along a path: point = path + across * side + up * up"""
    path, side, up = (np.asarray(a, float) for a in (path, side, up)); prof = np.asarray(prof, float)
    n, m = len(path), len(prof)
    V = (path[:, None, :] + prof[None, :, 0, None] * side[:, None, :] + prof[None, :, 1, None] * up[:, None, :]).reshape(-1, 3)
    F = []
    for i in range(n if closed_path else n - 1):
        i2 = (i + 1) % n
        for j in range(m if closed_prof else m - 1):
            j2 = (j + 1) % m
            F.append((i * m + j, i2 * m + j, i2 * m + j2, i * m + j2))
    if not closed_path and closed_prof:              # cap the two ends
        F.append(tuple(range(m))[::-1]); F.append(tuple(range((n - 1) * m, n * m)))
    return V, F


def frames_along(path, up0):
    """side and up vectors along a path, the up kept as close to up0 as it can"""
    path = np.asarray(path, float)
    t = np.gradient(path, axis=0); t = nrm(t)
    up = np.asarray(up0, float)
    ups, sides = [], []
    for k in range(len(path)):
        u = up - t[k] * (up @ t[k]); u = u / np.linalg.norm(u)
        s = np.cross(t[k], u); ups.append(u); sides.append(s); up = u
    return np.array(sides), np.array(ups)


def circle(r, n=12):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); return np.stack([r * np.cos(a), r * np.sin(a)], 1)


def tube(name, pts, r, m, up0=(0, 0, 1), n=12, mw=None):
    """a round cable along pts (a smooth path), capped"""
    pts = np.asarray(pts, float)
    s, u = frames_along(pts, up0)
    V, F = sweep(pts, s, u, circle(r, n))
    return place(name, V, F, m, mw, sharp=None)


def ribbon(name, pts, width, thick, m, up0, mw=None):
    pts = np.asarray(pts, float)
    s, u = frames_along(pts, up0)
    w, t = width / 2, thick / 2
    V, F = sweep(pts, s, u, [(-w, -t), (w, -t), (w, t), (-w, t)])
    return place(name, V, F, m, mw, sharp=60.0)


def bezier(p0, p1, p2, p3, n=24):
    t = np.linspace(0, 1, n)[:, None]
    p0, p1, p2, p3 = (np.asarray(p, float) for p in (p0, p1, p2, p3))
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t * t * p2 + t ** 3 * p3


def chain(*segs):
    out = [segs[0]]
    for s in segs[1:]: out.append(s[1:])
    return np.vstack(out)


SCREW = {}


def screw(name, pos, axis, m, d=1.0, countersunk=False, coll=None):
    """a socket cap screw standing on pos (or a countersunk one, flush at pos), facing along axis"""
    key = (round(d, 3), countersunk, m.name)
    if key not in SCREW:
        r = d / 2
        if countersunk:
            prof = [(0, -0.12 * d), (r * 0.36, -0.12 * d), (r * 0.36, -0.02), (r * 0.96, 0.0), (r, -0.05 * d),
                    (r * 0.5, -0.42 * d), (0, -0.42 * d)]
        else:
            prof = [(0, 0.34 * d), (r * 0.42, 0.34 * d), (r * 0.42, 0.62 * d), (r * 0.88, 0.62 * d), (r, 0.54 * d),
                    (r, 0.06 * d), (r * 0.94, 0.0), (0, 0.0)]
        V, F = lathe(prof, 24)
        if not countersunk:
            # the hex socket: six points round the top's hole
            pass
        ob = place('screw-mesh', V, F, m, sharp=40.0)
        SCREW[key] = ob.data; bpy.data.objects.remove(ob)
    ob = bpy.data.objects.new(name, SCREW[key]); (coll or bpy.context.scene.collection).objects.link(ob)
    ax = nrm(axis); ref = np.array([1.0, 0, 0]) if abs(ax[0]) < 0.9 else np.array([0, 1.0, 0])
    x = nrm(np.cross(ref, ax)); y = np.cross(ax, x)
    ob.matrix_world = frame(np.asarray(pos, float), x, y, ax)
    return ob


def torus(R, r, n=48, k=10):
    a = np.linspace(0, 2 * np.pi, k, endpoint=False)
    return lathe(np.stack([R + r * np.cos(a), r * np.sin(a)], 1), n, closed=True)


def convex_hull(pts):
    """counter-clockwise convex hull (monotone chain)"""
    pts = sorted(map(tuple, np.asarray(pts, float)))
    cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], p) <= 0: hi.pop()
        hi.append(p)
    return np.array(lo[:-1] + hi[:-1])


def inside_poly(pts, poly):
    pts = np.asarray(pts, float); Pp = np.asarray(poly, float)
    x, y = pts[:, 0], pts[:, 1]; ins = np.zeros(len(pts), bool)
    for i in range(len(Pp)):
        (x1, y1), (x2, y2) = Pp[i], Pp[(i + 1) % len(Pp)]
        if y1 == y2: continue
        c = ((y1 <= y) & (y < y2)) | ((y2 <= y) & (y < y1))
        ins ^= c & (x < x1 + (y - y1) * (x2 - x1) / (y2 - y1))
    return ins


def gear_loop(teeth, r_pitch, module, n_per=6):
    """a spur gear's outline: trapezoid teeth on a pitch circle"""
    ra, rf = r_pitch + module, r_pitch - 1.25 * module
    pts = []
    for i in range(teeth):
        a0 = 2 * np.pi * i / teeth; da = 2 * np.pi / teeth
        for f, r in ((0.0, rf), (0.18, rf), (0.32, ra), (0.5, ra), (0.68, rf), (0.82, rf)):
            pts.append((r * np.cos(a0 + f * da), r * np.sin(a0 + f * da)))
    return np.array(pts)


# ── materials ──
def principled(name, base, metal=0.0, rough=0.5, spec=0.5, aniso=0.0, cls='part'):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (base, base, base, 1) if not isinstance(base, tuple) else base
    b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = spec
    if aniso: b.inputs['Anisotropic'].default_value = aniso
    m['cls'] = cls
    return m


def turned(name, base, rough, metal=1.0, aniso=0.45):
    """machined on a lathe: the highlights run round the part's axis (its local z)"""
    m = principled(name, base, metal, rough, aniso=aniso)
    n = m.node_tree.nodes; l = m.node_tree.links; b = n['Principled BSDF']
    tg = n.new('ShaderNodeTangent'); tg.direction_type = 'RADIAL'; tg.axis = 'Z'
    l.new(tg.outputs['Tangent'], b.inputs['Tangent'])
    return m


def textured(m, scale=2.0, bump=0.15, rough_var=0.0, grime=0.0):
    """fine surface texture (bead blast, moulding) and old dirt in the hollows"""
    n = m.node_tree.nodes; l = m.node_tree.links; b = n['Principled BSDF']
    tc = n.new('ShaderNodeTexCoord')
    if bump:
        tx = n.new('ShaderNodeTexNoise'); tx.inputs['Scale'].default_value = scale; tx.inputs['Detail'].default_value = 12
        l.new(tc.outputs['Object'], tx.inputs['Vector'])
        bm = n.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = bump; bm.inputs['Distance'].default_value = 0.02
        l.new(tx.outputs['Fac'], bm.inputs['Height']); l.new(bm.outputs['Normal'], b.inputs['Normal'])
    if rough_var:
        r0 = b.inputs['Roughness'].default_value
        tr = n.new('ShaderNodeTexNoise'); tr.inputs['Scale'].default_value = 0.35; tr.inputs['Detail'].default_value = 6
        l.new(tc.outputs['Object'], tr.inputs['Vector'])
        rm = n.new('ShaderNodeMapRange'); rm.inputs['To Min'].default_value = max(r0 - rough_var, 0.03)
        rm.inputs['To Max'].default_value = r0 + rough_var
        l.new(tr.outputs['Fac'], rm.inputs['Value']); l.new(rm.outputs['Result'], b.inputs['Roughness'])
    if grime:
        base = b.inputs['Base Color'].default_value[:]
        ao = n.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 1.2
        gz = n.new('ShaderNodeTexNoise'); gz.inputs['Scale'].default_value = 0.6; gz.inputs['Detail'].default_value = 8
        l.new(tc.outputs['Object'], gz.inputs['Vector'])
        mx = n.new('ShaderNodeMath'); mx.operation = 'MULTIPLY'; l.new(ao.outputs['AO'], mx.inputs[0]); l.new(gz.outputs['Fac'], mx.inputs[1])
        mr = n.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.15; mr.inputs['From Max'].default_value = 0.6
        mr.inputs['To Min'].default_value = 1 - grime; mr.inputs['To Max'].default_value = 1.0
        l.new(mx.outputs[0], mr.inputs['Value'])
        mc = n.new('ShaderNodeMix'); mc.data_type = 'RGBA'; mc.blend_type = 'MULTIPLY'; mc.inputs['Factor'].default_value = 1.0
        mc.inputs[6].default_value = base
        cc = n.new('ShaderNodeCombineColor')
        for i in range(3): l.new(mr.outputs['Result'], cc.inputs[i])
        l.new(cc.outputs[0], mc.inputs[7]); l.new(mc.outputs[2], b.inputs['Base Color'])
    return m


def glass(name, ior=1.52, tint=0.96, film=0.0, rough=0.0, shadow=0.85):
    """glass; shadow rays pass it (as light would through the lens, which caustics-free paths can't do), dimmed a little
    by its tint"""
    m = principled(name, tint if not isinstance(tint, tuple) else tint, 0.0, rough)
    nt = m.node_tree; n = nt.nodes; l = nt.links
    b = n['Principled BSDF']
    b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['IOR'].default_value = ior
    if film:
        try:
            b.inputs['Thin Film Thickness'].default_value = film; b.inputs['Thin Film IOR'].default_value = 1.38
        except KeyError:
            pass
    out = n['Material Output']
    lp = n.new('ShaderNodeLightPath'); tr = n.new('ShaderNodeBsdfTransparent')
    tc = tint if isinstance(tint, tuple) else (tint, tint, tint, 1)
    tr.inputs['Color'].default_value = tuple(min(1.0, c * shadow / max(tc[:3])) for c in tc[:3]) + (1,)
    mx = n.new('ShaderNodeMixShader')
    l.new(lp.outputs['Is Shadow Ray'], mx.inputs[0]); l.new(b.outputs[0], mx.inputs[1]); l.new(tr.outputs[0], mx.inputs[2])
    l.new(mx.outputs[0], out.inputs['Surface'])
    return m


def emitter(name, strength, col=(1.0, 0.97, 0.92, 1)):
    m = bpy.data.materials.new(name); m.use_nodes = True
    n = m.node_tree.nodes; l = m.node_tree.links
    for x in list(n): n.remove(x)
    out = n.new('ShaderNodeOutputMaterial'); em = n.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = col
    em.inputs['Strength'].default_value = strength; l.new(em.outputs[0], out.inputs['Surface'])
    m['cls'] = 'part'
    return m


def skin_shell(name, albedo=None):
    """the hatches' outer shell: her own skin (albedo: comp5.py's photo / s0, through UV 'proj') or, on its own, a plain
    skin tone"""
    m = principled(name, (0.60, 0.43, 0.36, 1), 0.0, 0.48, spec=0.35)
    n = m.node_tree.nodes; l = m.node_tree.links; b = n['Principled BSDF']
    try:
        b.inputs['Subsurface Weight'].default_value = 0.25
        b.inputs['Subsurface Radius'].default_value = (1.0, 0.35, 0.2); b.inputs['Subsurface Scale'].default_value = 0.6
    except KeyError:
        pass
    if albedo:
        uv = n.new('ShaderNodeUVMap'); uv.uv_map = 'proj'
        tx = n.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(albedo); tx.extension = 'EXTEND'
        tx.image.colorspace_settings.name = 'Non-Color'
        l.new(uv.outputs[0], tx.inputs[0]); l.new(tx.outputs['Color'], b.inputs['Base Color'])
    return m


def build_materials(albedo=None):
    M = {}
    M['rim'] = textured(principled('rim', 0.40, 1.0, 0.36), scale=3.0, bump=0.12, rough_var=0.06, grime=0.35)
    M['anod'] = textured(turned('anod', 0.075, 0.30), bump=0.0, grime=0.2)          # black anodised, turned
    M['anod_m'] = textured(principled('anod_m', 0.06, 1.0, 0.45), scale=8.0, bump=0.05)   # black, bead blasted
    M['knurl'] = turned('knurl', 0.16, 0.28)                                          # the focus ring, dark grey
    M['bright'] = turned('bright', 0.85, 0.08, aniso=0.7)                             # diamond-cut edges
    M['inner'] = principled('inner', 0.012, 0.0, 0.75, spec=0.2)                      # flocked black inside the barrel
    M['coat'] = glass('coat', 1.55, 0.97, film=150.0, shadow=0.6)                     # coated front element
    M['glass'] = glass('glass', 1.52, 0.96, film=300.0)
    M['tint'] = glass('tint', 1.5, (0.10, 0.09, 0.12, 1), film=0.0)                   # the depth sensor's dark window
    M['blade'] = textured(principled('blade', (0.05, 0.05, 0.055, 1), 0.5, 0.42), scale=20.0, bump=0.04)   # black-coated steel
    M['die'] = principled('die', (0.20, 0.22, 0.24, 1), 0.6, 0.25)
    M['pads'] = principled('pads', (0.80, 0.62, 0.32, 1), 1.0, 0.25)
    M['void'] = principled('void', 0.006, 0.0, 0.9, spec=0.1)
    M['alu'] = textured(principled('alu', 0.42, 1.0, 0.56), scale=12.0, bump=0.06, rough_var=0.05, grime=0.3)   # bead blasted
    M['strut'] = textured(principled('strut', 0.10, 1.0, 0.34), scale=3.0, bump=0.08, grime=0.3)
    M['plastic'] = textured(principled('plastic', 0.07, 0.0, 0.55, spec=0.45), scale=6.0, bump=0.06, rough_var=0.05)
    M['rubber'] = principled('rubber', 0.025, 0.0, 0.72)
    M['cable'] = principled('cable', 0.03, 0.0, 0.42)
    M['cable2'] = principled('cable2', 0.10, 0.0, 0.45)
    M['ffc'] = principled('ffc', (0.42, 0.24, 0.07, 1), 0.0, 0.3)                      # polyimide flex
    M['cord'] = textured(principled('cord', 0.20, 0.0, 0.85), scale=25.0, bump=0.4)
    M['steel'] = turned('steel', 0.62, 0.22, aniso=0.3)
    M['brass'] = principled('brass', (0.62, 0.47, 0.25, 1), 1.0, 0.30)
    M['motor'] = turned('motor', 0.38, 0.24, aniso=0.5)
    M['cap'] = principled('cap', 0.035, 0.0, 0.38)
    M['gear'] = textured(principled('gear', 0.45, 1.0, 0.42), bump=0.0, grime=0.35)
    M['pcb'] = principled('pcb', (0.03, 0.06, 0.05, 1), 0.0, 0.32)
    M['lamp'] = emitter('lamp', 0.5)
    M['white'] = principled('white', 0.75, 0.0, 0.5)
    M['skin'] = skin_shell('skin', albedo)
    return M


# ── the camera head ──
def notch_fn(top, depth, angles, half):
    def fn(a, r, z):
        if abs(z - top) < 1e-6:
            for c in angles:
                if abs((a - c + np.pi) % (2 * np.pi) - np.pi) < half: return r, z - depth
        return r, z
    return fn


def clip_convex(poly, inside, cut):
    """Sutherland-Hodgman: a polygon clipped by one convex boundary (inside(p) -> bool, cut(a, b) -> the crossing)"""
    out = []
    for k in range(len(poly)):
        a, b = poly[k - 1], poly[k]
        ia, ib = inside(a), inside(b)
        if ib:
            if not ia: out.append(cut(a, b))
            out.append(b)
        elif ia:
            out.append(cut(a, b))
    return out


def iris(M, c, z, r_open, r_out, blades=7):
    """the aperture: overlapping blades, each a thin plate; the edge of each is one side of the opening's polygon"""
    obs = []
    ang = 2 * np.pi / blades
    disk = [r_out * np.array([math.cos(t), math.sin(t)]) for t in np.linspace(0, 2 * np.pi, 120, endpoint=False)]
    for i in range(blades):
        th = i * ang + 0.3
        n_ = np.array([math.cos(th), math.sin(th)]); t_ = np.array([-n_[1], n_[0]])
        # beyond this side of the opening
        poly = clip_convex(disk, lambda p: p @ n_ >= r_open,
                           lambda a, b: a + (b - a) * (r_open - a @ n_) / ((b - a) @ n_))
        # within a wedge round it, so each blade tucks under the next
        for edge_a, sgn in ((th - 0.62 * ang, 1), (th + 1.62 * ang, -1)):
            e_n = np.array([-math.sin(edge_a), math.cos(edge_a)]) * sgn
            poly = clip_convex(poly, lambda p, e_n=e_n: p @ e_n >= 0,
                               lambda a, b, e_n=e_n: a + (b - a) * (-(a @ e_n)) / ((b - a) @ e_n))
        poly = np.array(poly)
        area = 0.5 * np.sum(poly[:, 0] * np.roll(poly[:, 1], -1) - np.roll(poly[:, 0], -1) * poly[:, 1])
        if area < 0: poly = poly[::-1]
        mw = Matrix.Translation(Vector((c[0], c[1], z + 0.035 * i))) @             Matrix.Rotation(math.radians(2.0), 4, Vector((t_[0], t_[1], 0)))
        obs.append(prism('blade%d' % i, poly, 0.0, 0.05, M['blade'], mw))
    return obs


def camera_head(M):
    """the camera head, in its own frame (z the lens axis, x the tilt axis, origin on the tilt axis)"""
    obs = []
    I = Matrix.Identity(4)
    # the body: holds the sensor board; matte black
    obs.append(turn('body', [(0, -3.4), (9.0, -3.4), (9.0, 3.9), (8.6, 4.5), (0, 4.5)], M['anod_m'], I, 96))
    # its rear cap (the sensor board's cover), screwed on
    obs.append(turn('rear-cap', [(0, -4.5), (7.4, -4.5), (8.4, -3.9), (8.4, -3.4), (0, -3.4)], M['anod_m'], I, 96))
    for a in (45, 135, 225, 315):
        p = (6.6 * math.cos(math.radians(a)), 6.6 * math.sin(math.radians(a)), -4.5)
        obs.append(screw('cap-screw', p, (0, 0, -1), M['steel'], 0.8))
    # trunnion bosses on the body's sides and the shafts the head tilts on
    for sgn in (1, -1):
        rot = axis_frame((sgn * 8.2, 0, 0), (sgn, 0, 0))
        obs.append(turn('trunnion-boss', [(0, 0), (2.6, 0), (2.6, 1.3), (2.3, 1.6), (0, 1.6)], M['anod_m'], rot, 48))
        obs.append(turn('shaft', [(0, 1.6), (1.5, 1.6), (1.5, 6.4), (1.35, 6.55), (0, 6.55)], M['steel'], rot, 32))
    # the connector on its back, where the flex leaves
    obs.append(prism('cam-connector', [(-3.2, -1.0), (3.2, -1.0), (3.2, 1.0), (-3.2, 1.0)], -5.9, -4.5, M['cap'],
                     Matrix.Translation((0, -3.0, 0)), bevel=0.15))
    # the faceplate: the sub-frame every optic is screwed to
    R_ = FACE_R
    obs.append(turn('faceplate', [(0, 4.5), (R_ - 0.3, 4.5), (R_, 4.8), (R_, FACE_Z - 0.3)], M['anod'], I, 128))
    obs.append(turn('faceplate-edge', [(R_, FACE_Z - 0.3), (R_ - 0.3, FACE_Z)], M['bright'], I, 128))
    obs.append(turn('faceplate-top', [(R_ - 0.3, FACE_Z), (0, FACE_Z)], M['anod'], I, 128))
    for a in (70, 110, 250, 290):
        p = ((R_ - 0.9) * math.cos(math.radians(a)), (R_ - 0.9) * math.sin(math.radians(a)), FACE_Z)
        obs.append(screw('fp-screw', p, (0, 0, 1), M['steel'], 1.0, countersunk=True))
    # ── the main lens ──
    lx, ly = LENS_XY
    T = Matrix.Translation((lx, ly, 0))
    z0 = FACE_Z
    obs.append(turn('lens-body', [(0, z0), (6.6, z0), (6.6, z0 + 0.45), (6.5, z0 + 0.6), (5.6, z0 + 0.6),
                                  (5.6, z0 + 4.6), (5.9, z0 + 4.6), (5.9, z0 + 5.95)], M['anod'], T, 128))
    obs.append(turn('lens-edge', [(5.9, z0 + 5.95), (5.62, z0 + 6.2)], M['bright'], T, 128))   # diamond-cut front edge
    # inside the front barrel: the bore the retaining ring threads into, then flocked baffles down to the iris
    inner = [(5.62, z0 + 6.2), (4.95, z0 + 6.2), (4.95, z0 + 5.5), (4.45, z0 + 5.5)]
    zz = z0 + 5.5
    while zz > z0 + 1.6:
        inner += [(4.45, zz - 0.18), (4.15, zz - 0.42)]; zz -= 0.5
    inner += [(4.45, z0 + 1.4), (4.45, z0 + 1.1), (0, z0 + 1.1)]
    obs.append(turn('lens-inner', inner, M['inner'], T, 96))
    # the knurled focus ring
    obs.append(turn('focus-ring', [(5.6, z0 + 1.6), (6.1, z0 + 1.6), (6.3, z0 + 1.8), (6.3, z0 + 4.4), (6.1, z0 + 4.6),
                                   (5.6, z0 + 4.6)], M['knurl'], T, 512, knurl=(z0 + 1.8, z0 + 4.4, 128, 0.12)))
    obs.append(prism('focus-index', [(-0.09, 0), (0.09, 0), (0.09, 0.8), (-0.09, 0.8)], 0, 0.02, M['white'],
                     Matrix.Translation((lx, ly, 0)) @ Matrix.Rotation(math.radians(90), 4, 'Z') @
                     Matrix.Translation((5.905, 0, z0 + 4.95)) @ Matrix.Rotation(math.radians(90), 4, 'Y') @
                     Matrix.Rotation(math.radians(-90), 4, 'Z')))
    # the flange screws (the lens to the faceplate)
    for a in (90, 210, 330):
        p = (lx + 6.08 * math.cos(math.radians(a)), ly + 6.08 * math.sin(math.radians(a)), z0 + 0.45)
        obs.append(screw('lens-screw', p, (0, 0, 1), M['steel'], 0.8))
    # the retaining ring with its two spanner notches
    rt = z0 + 6.05
    obs.append(turn('retainer', [(4.95, z0 + 5.6), (4.95, rt), (4.0, rt), (4.0, z0 + 5.6)], M['anod'], T, 256,
                    closed=True, fn=notch_fn(rt, 0.32, (0.4, 0.4 + np.pi), 0.09)))
    # the coated front element, sitting under the retaining ring's lip
    obs.append(turn('front-element', [(0, z0 + 5.95), (2.0, z0 + 5.9), (3.3, z0 + 5.8), (4.0, z0 + 5.66), (4.0, z0 + 5.3),
                                      (0, z0 + 5.3)], M['coat'], T, 96, sharp=None))
    # the iris and the second element behind it
    obs += iris(M, (lx, ly), z0 + 4.45, 1.35, 4.3)
    obs.append(turn('second-element', [(0, z0 + 2.6), (3.0, z0 + 2.45), (3.0, z0 + 2.1), (0, z0 + 2.25)], M['glass'], T, 64,
                    sharp=None))
    # ── the second camera ──
    T = Matrix.Translation((OPTIC_A[0], OPTIC_A[1], 0))
    obs.append(turn('a-bezel', [(0, z0), (2.7, z0), (2.7, z0 + 0.35), (2.25, z0 + 0.35), (2.25, z0 + 1.75), (2.1, z0 + 1.9),
                                (1.7, z0 + 1.9), (1.7, z0 + 1.55), (1.45, z0 + 1.55), (1.45, z0 + 0.7), (0, z0 + 0.7)],
                    M['anod'], T, 96))
    obs.append(turn('a-edge', [(2.1, z0 + 1.9), (1.9, z0 + 1.95), (1.7, z0 + 1.92)], M['bright'], T, 96))
    obs.append(turn('a-element', [(0, z0 + 1.8), (1.0, z0 + 1.75), (1.68, z0 + 1.62), (1.68, z0 + 1.4), (0, z0 + 1.4)],
                    M['coat'], T, 64, sharp=None))
    for a in (130, 310):
        p = (OPTIC_A[0] + 2.48 * math.cos(math.radians(a)), OPTIC_A[1] + 2.48 * math.sin(math.radians(a)), z0 + 0.35)
        obs.append(screw('a-screw', p, (0, 0, 1), M['steel'], 0.4))
    # ── the depth sensor: a flat dark window, its die under it ──
    T = Matrix.Translation((OPTIC_B[0], OPTIC_B[1], 0))
    obs.append(turn('b-bezel', [(0, z0), (2.4, z0), (2.4, z0 + 0.32), (2.05, z0 + 0.32), (2.05, z0 + 1.0), (1.92, z0 + 1.1),
                                (1.55, z0 + 1.1), (1.55, z0 + 0.3), (0, z0 + 0.3)], M['anod'], T, 96))
    obs.append(turn('b-window', [(0, z0 + 0.95), (1.55, z0 + 0.95), (1.55, z0 + 0.8), (0, z0 + 0.8)], M['tint'], T, 64,
                    sharp=None))
    obs.append(prism('b-die', [(-0.55, -0.45), (0.55, -0.45), (0.55, 0.45), (-0.55, 0.45)], z0 + 0.3, z0 + 0.42, M['die'],
                     Matrix.Translation((OPTIC_B[0], OPTIC_B[1], 0)) @ Matrix.Rotation(math.radians(15), 4, 'Z')))
    for a in (40, 220):
        p = (OPTIC_B[0] + 2.22 * math.cos(math.radians(a)), OPTIC_B[1] + 2.22 * math.sin(math.radians(a)), z0 + 0.32)
        obs.append(screw('b-screw', p, (0, 0, 1), M['steel'], 0.32))
    # ── the lamp: a small window over one emitter ──
    T = Matrix.Translation((LAMP_XY[0], LAMP_XY[1], 0))
    obs.append(turn('lamp-bezel', [(0, z0), (1.1, z0), (1.1, z0 + 0.42), (0.95, z0 + 0.52), (0.6, z0 + 0.52),
                                   (0.6, z0 + 0.2), (0, z0 + 0.2)], M['anod'], T, 64))
    obs.append(turn('lamp-led', [(0, z0 + 0.3), (0.38, z0 + 0.3), (0.38, z0 + 0.2), (0, z0 + 0.2)], M['lamp'], T, 32))
    obs.append(turn('lamp-window', [(0, z0 + 0.56), (0.4, z0 + 0.53), (0.6, z0 + 0.44), (0.6, z0 + 0.34), (0, z0 + 0.34)],
                    M['glass'], T, 48, sharp=None))
    return obs


# ── the gimbal ──
YOKE_IN, YOKE_OUT, YOKE_W = 10.2, 12.6, 3.6      # the arms' inner and outer faces (x), half their width (y)
YOKE_FLOOR = (-13.0, -11.0)                      # the yoke's floor (z): clear of the head's back as it tilts


def gearmotor(M, name, L_gear=3.0, L_can=4.4, r=3.0):
    """a small planetary gearmotor along +z from its front face at z = 0: mounting flange, gearbox, can, end cap"""
    obs = []
    I = Matrix.Identity(4)
    obs.append(turn(name + '-gearbox', [(0, 0), (r + 0.1, 0), (r + 0.1, L_gear - 0.2), (r - 0.1, L_gear), (0, L_gear)],
                    M['anod_m'], I, 64))
    obs.append(turn(name + '-ring', [(r + 0.1, 0.9), (r + 0.22, 1.0), (r + 0.22, 1.5), (r + 0.1, 1.6)], M['anod_m'], I, 64))
    obs.append(turn(name + '-can', [(0, L_gear), (r, L_gear), (r, L_gear + L_can - 0.25), (r - 0.25, L_gear + L_can),
                                    (0, L_gear + L_can)], M['motor'], I, 96))
    zc = L_gear + L_can
    obs.append(turn(name + '-cap', [(0, zc), (r - 0.35, zc), (r - 0.35, zc + 0.6), (r - 0.55, zc + 0.8), (0, zc + 0.8)],
                    M['cap'], I, 64))
    for s in (1, -1):        # the two solder tabs
        obs.append(prism(name + '-tab', [(-0.3, -0.06), (0.3, -0.06), (0.3, 0.06), (-0.3, 0.06)], 0, 0.9, M['brass'],
                         Matrix.Translation((s * 1.3, 0, zc + 0.8))))
    return obs, zc + 0.8


def yoke(M):
    """the yoke, in its frame (z the pan axis, x the tilt axis, origin at the pivot)"""
    obs = []
    zb, zt = YOKE_FLOOR
    # the U, seen along y, extruded across the arms' width; filleted inside and out
    U = [(-YOKE_OUT, 0.0), (-YOKE_OUT, zb + 1.2), (-YOKE_OUT + 0.5, zb + 0.35), (-YOKE_OUT + 1.3, zb),
         (YOKE_OUT - 1.3, zb), (YOKE_OUT - 0.5, zb + 0.35), (YOKE_OUT, zb + 1.2), (YOKE_OUT, 0.0),
         (YOKE_IN, 0.0), (YOKE_IN, zt - 0.8), (YOKE_IN - 0.8, zt), (-YOKE_IN + 0.8, zt), (-YOKE_IN, zt - 0.8),
         (-YOKE_IN, 0.0)]
    U = [(x, z) for x, z in U][::-1]
    Rx = Matrix.Rotation(math.radians(90), 4, 'X')            # outline (x, z) -> prism along y
    obs.append(prism('yoke', U, -YOKE_W, YOKE_W, M['alu'], Rx, bevel=0.2))
    # bearing bosses round the tilt axis, one each arm, with the bearings' outer rings showing
    for sgn in (1, -1):
        rot = axis_frame((sgn * YOKE_IN, 0, 0), (sgn, 0, 0))
        obs.append(turn('boss', [(1.6, -0.01), (YOKE_W, -0.01), (YOKE_W, YOKE_OUT - YOKE_IN + 0.6),
                                 (YOKE_W - 0.3, YOKE_OUT - YOKE_IN + 0.9), (2.7, YOKE_OUT - YOKE_IN + 0.9)],
                        M['alu'], rot, 64))
        obs.append(turn('bearing', [(2.7, YOKE_OUT - YOKE_IN + 0.9), (2.7, YOKE_OUT - YOKE_IN + 0.75),
                                    (1.55, YOKE_OUT - YOKE_IN + 0.75), (1.55, YOKE_OUT - YOKE_IN + 0.95)], M['steel'], rot, 64))
    # the e-clip on the shaft's free end (the -x side)
    V, F = lathe([(1.25, 0), (2.2, 0), (2.2, 0.25), (1.25, 0.25)], 48, closed=True,
                 fn=lambda a, r, z: (r, z) if abs(((a + np.pi) % (2 * np.pi)) - np.pi) > 0.5 else (r * 0.6 + 0.6, z))
    obs.append(place('e-clip', V, F, M['steel'], axis_frame((-(YOKE_OUT + 1.2), 0, 0), (-1, 0, 0))))
    # the tilt gearmotor, coaxial on the +x arm: its flange screwed to the boss
    xm = YOKE_OUT + 0.9
    fl = axis_frame((xm, 0, 0), (1, 0, 0))
    obs.append(turn('tilt-flange', [(0, 0), (3.6, 0), (3.6, 0.55), (3.4, 0.7), (0, 0.7)], M['alu'], fl, 64))
    for a in (45, 225):
        q = fl @ Vector((3.05 * math.cos(math.radians(a)), 3.05 * math.sin(math.radians(a)), 0.7))
        obs.append(screw('tilt-screw', tuple(q), (1, 0, 0), M['steel'], 0.6))
    mobs, mlen = gearmotor(M, 'tilt', 2.0, 3.0, 2.6)
    mw = axis_frame((xm + 0.7, 0, 0), (1, 0, 0))
    for o in mobs: o.matrix_world = mw @ o.matrix_world
    obs += mobs
    # the pan gear under the yoke's floor, and the floor's cable hole
    G = gear_loop(64, 9.6, 0.3)
    obs.append(ring_prism('pan-gear', G, circle(4.0, len(G)), zb - 1.6, zb, M['gear']))
    for a in range(0, 360, 120):
        p = (6.8 * math.cos(math.radians(a + 30)), 6.8 * math.sin(math.radians(a + 30)), zt)
        obs.append(screw('floor-screw', p, (0, 0, 1), M['steel'], 0.8))
    obs.append(turn('floor-hole', [(0, zt + 0.005), (1.9, zt + 0.005), (2.2, zt - 0.3), (0, zt - 0.3)], M['void'],
                    Matrix.Identity(4), 48))
    return obs, (xm + 0.7, mlen)


def base(M):
    """the fixed base, in its frame (z the pan axis, origin at the pivot)"""
    obs = []
    zg = YOKE_FLOOR[0] - 1.6                              # the pan gear's underside
    # the bearing housing: the pan axis, hollow for the cables; the bearing's ring shows under the gear
    obs.append(turn('housing', [(2.4, zg - 0.25), (7.2, zg - 0.25), (7.5, zg - 0.55), (7.5, zg - 3.3), (2.4, zg - 3.3)],
                    M['alu'], Matrix.Identity(4), 96, closed=True))
    obs.append(turn('pan-bearing', [(4.2, zg), (6.9, zg), (6.9, zg - 0.25), (4.2, zg - 0.25)], M['steel'],
                    Matrix.Identity(4), 64, closed=True))
    # the flange, with a tab that holds the pan gearmotor
    zf0, zf1 = zg - 4.3, zg - 3.3
    mot = np.array([0.0, -11.5])                          # the pan motor's axis: its pinion meshes the gear
    ang = np.linspace(0, 2 * np.pi, 160, endpoint=False)
    pts = np.stack([12.5 * np.cos(ang), 12.5 * np.sin(ang)], 1)
    lob = mot + 4.4 * np.stack([np.cos(ang), np.sin(ang)], 1)
    poly = convex_hull(np.vstack([pts, lob]))
    obs.append(prism('flange', poly, zf0, zf1, M['alu'], bevel=0.15))
    for a in (20, 160, 225, 315):
        p = (11.2 * math.cos(math.radians(a)), 11.2 * math.sin(math.radians(a)), zf1)
        obs.append(screw('mount-screw', p, (0, 0, 1), M['steel'], 1.0))
    # the pan gearmotor hangs under the tab, its pinion up through it on the gear's level
    mobs, mlen = gearmotor(M, 'pan', 2.6, 4.0, 2.9)
    mw = Matrix.Translation((mot[0], mot[1], zf0)) @ Matrix.Rotation(math.pi, 4, 'X')
    for o in mobs: o.matrix_world = mw @ o.matrix_world
    obs += mobs
    for s in (1, -1):
        obs.append(screw('pan-screw', (mot[0] + s * 2.4, mot[1] - 0.6, zf1), (0, 0, 1), M['steel'], 0.6))
    P = gear_loop(14, 1.9, 0.3)
    obs.append(prism('pinion', P[::-1] if False else P, zg, zg + 1.6, M['gear'], Matrix.Translation((mot[0], mot[1] + 0.2, 0))))
    obs.append(turn('pinion-shaft', [(0, zf1), (0.5, zf1), (0.5, zg), (0, zg)], M['steel'],
                    Matrix.Translation((mot[0], mot[1] + 0.2, 0)), 24))
    # standoffs: where the base is screwed to the socket's back plate
    zs = zf0 - 10.0
    for a in (20, 160, 270 + 0):
        if a == 270: continue
        c = (11.2 * math.cos(math.radians(a)), 11.2 * math.sin(math.radians(a)))
        obs.append(prism('standoff', circle(1.3, 6), zs, zf0, M['steel'], Matrix.Translation((c[0], c[1], 0))))
    for a in (225, 315):
        c = (11.2 * math.cos(math.radians(a)), 11.2 * math.sin(math.radians(a)))
        obs.append(prism('standoff', circle(1.3, 6), zs, zf0, M['steel'], Matrix.Translation((c[0], c[1], 0))))
    # the interface board under the hollow axis: the flex and the motors' wires end here
    zb_ = zf0 - 2.2
    obs.append(prism('board', [(-5.5, -5.5), (5.5, -5.5), (5.5, 5.5), (-5.5, 5.5)], zb_ - 0.8, zb_, M['pcb'], bevel=0.05))
    obs.append(prism('board-conn', [(-2.6, -0.9), (2.6, -0.9), (2.6, 0.9), (-2.6, 0.9)], zb_ - 2.2, zb_ - 0.8, M['cap'],
                     Matrix.Translation((0, 3.6, 0)), bevel=0.12))
    for s in (-1, 1):
        for t in (-1, 1):
            obs.append(screw('board-screw', (s * 4.6, t * 4.6, zb_ - 0.8), (0, 0, -1), M['steel'], 0.7))
    return obs, dict(zg=zg, zf0=zf0, zf1=zf1, zs=zs, zboard=zb_, mot=mot, mlen=mlen)


def port_ring(M, inserts=(92.0, 206.0, 316.0)):
    """the port ring, in the base frame lifted by PORT_Z (z = 0 at the face's surface): a lip at the skin round the bore,
    a ledge where the hatches' inner edges seat, a gasket in a groove on it, a threaded insert a bay for the hatch's
    captive screw"""
    obs = []
    T = Matrix.Translation((0, 0, PORT_Z))
    b, o = PORT_BORE, PORT_OD
    prof = [(b, -4.0), (b, 0.0), (b + 0.25, 0.32), (b + 0.55, 0.42), (b + 0.8, 0.2), (b + 0.8, -1.5), (13.25 - 0.4, -1.5),
            (13.25 - 0.4, -2.05), (13.25, -2.05), (13.25, -1.5), (o, -1.5), (o, -4.0)]
    obs.append(turn('port-ring', prof, M['rim'], T, 192, closed=True))
    V, F = torus(13.05, 0.24, 192, 10)
    obs.append(place('port-gasket', V, F, M['rubber'], T @ Matrix.Translation((0, 0, -1.76)), sharp=None))
    for a in inserts:
        c = (13.95 * math.cos(math.radians(a)), 13.95 * math.sin(math.radians(a)))
        obs.append(turn('insert', [(0.22, -1.49), (0.42, -1.49), (0.42, -1.6), (0.22, -1.6)], M['brass'],
                        T @ Matrix.Translation((c[0], c[1], 0)), 24, closed=True))
        obs.append(turn('insert-hole', [(0, -1.488), (0.22, -1.488), (0.22, -1.7), (0, -1.7)], M['void'],
                        T @ Matrix.Translation((c[0], c[1], 0)), 16))
    return obs


# ── cables ──
def lacing(M, path, r, every=3.2, name='lace'):
    """lacing cord: a hitch round the bundle every few mm"""
    obs = []
    path = np.asarray(path, float)
    seg = np.linalg.norm(np.diff(path, axis=0), axis=1); s = np.concatenate([[0], np.cumsum(seg)])
    V0, F0 = torus(r + 0.09, 0.09, 24, 6)
    me = None
    for d in np.arange(every * 0.6, s[-1] - every * 0.4, every):
        i = min(np.searchsorted(s, d), len(path) - 1)
        t = nrm(path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)])
        p = np.array([np.interp(d, s, path[:, k]) for k in range(3)])
        ob = place(name, V0, F0, M['cord'], axis_frame(p, t), sharp=None) if me is None else None
        if me is None: me = ob.data
        else:
            ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); ob.matrix_world = axis_frame(p, t)
        obs.append(ob)
        # the hitch's knot, a small lump on one side
        side = nrm(np.cross(t, [0, 0, 1.0]) if abs(t[2]) < 0.9 else np.cross(t, [1.0, 0, 0]))
        obs.append(tube('knot', [p + side * (r + 0.12) - t * 0.18, p + side * (r + 0.16), p + side * (r + 0.12) + t * 0.18],
                        0.1, M['cord'], n=8))
    return obs


def bundle(M, path, radii, mats, up0=(0, 0, 1)):
    """two or three cables laid side by side along a path, laced"""
    path = np.asarray(path, float); s, u = frames_along(path, up0)
    offs = {1: [(0, 0)], 2: [(-0.5, 0), (0.5, 0)], 3: [(-0.55, -0.3), (0.55, -0.3), (0, 0.5)]}[len(radii)]
    obs = []
    for (a, b), r, m in zip(offs, radii, mats):
        obs.append(tube('cable', path + a * s * max(radii) * 2 + b * u * max(radii) * 2, r, m, up0))
    R = max(np.hypot(a, b) for a, b in offs) * max(radii) * 2 + max(radii)
    obs += lacing(M, path, R)
    return obs, R


# ── the hatches ──
def hatch(M, a0, a1, r_in, r_out, strut_half=0.75, gap=0.18, thick_skin=0.8, thick_plastic=0.7):
    """a hatch filling the bay a0..a1 (degrees round the port) from r_in to r_out, clear of the struts, its top at z = 0
    (the skin); hinged on its outer edge's middle. Returns the parts that swing, the hinge's fixed parts, and the hinge
    axis (a point and a direction): turning the swinging parts by +angle about it opens the hatch out of the face."""
    obs, fixed = [], []
    A0, A1 = math.radians(a0), math.radians(a1); am = (A0 + A1) / 2
    pt = lambda a, r: np.array([r * math.cos(a), r * math.sin(a)])
    dlt = lambda r, extra=0.0: math.asin(min((strut_half + gap + extra) / r, 0.99))
    na, nr = 56, 10
    Rr = np.linspace(r_in + gap, r_out - gap, nr)
    mid_r = (r_in + r_out) / 2
    dome = lambda p: -0.0025 * (np.hypot(p[..., 0], p[..., 1]) - mid_r) ** 2
    G = np.array([[pt(A0 + dlt(r) + (A1 - A0 - 2 * dlt(r)) * i / (na - 1), r) for r in Rr] for i in range(na)])
    zt = dome(G)

    def slab(z_top, z_bot, m, name):
        V = np.vstack([np.concatenate([G.reshape(-1, 2), z_top.reshape(-1, 1)], 1),
                       np.concatenate([G.reshape(-1, 2), z_bot.reshape(-1, 1)], 1)])
        n = na * nr; idx = lambda i, j: i * nr + j; F = []
        for i in range(na - 1):
            for j in range(nr - 1):
                q = (idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1))
                F.append(q); F.append(tuple(n + k for k in q[::-1]))
        loop = [idx(i, 0) for i in range(na)] + [idx(na - 1, j) for j in range(1, nr)] + \
               [idx(i, nr - 1) for i in range(na - 2, -1, -1)] + [idx(0, j) for j in range(nr - 2, 0, -1)]
        for k in range(len(loop)):
            a_, b_ = loop[k], loop[(k + 1) % len(loop)]
            F.append((b_, a_, n + a_, n + b_))
        return place(name, V, F, m, sharp=40.0)
    obs.append(slab(zt, zt - thick_skin, M['skin'], 'hatch-skin'))
    obs.append(slab(zt - thick_skin, zt - thick_skin - thick_plastic, M['plastic'], 'hatch-moulding'))
    zb = lambda p: float(dome(np.asarray(p, float))) - thick_skin - thick_plastic
    # radial ribs and one round rib under the moulding (stiffness)
    nrib = max(2, int((a1 - a0) / 30))
    for a in np.linspace(A0, A1, nrib + 2)[1:-1]:
        p0, p1 = pt(a, r_in + 2.1), pt(a, r_out - 1.6)
        d = nrm(p1 - p0); s_ = np.array([-d[1], d[0]])
        poly = [p0 - s_ * 0.28, p1 - s_ * 0.28, p1 + s_ * 0.28, p0 + s_ * 0.28]
        obs.append(prism('rib', poly, -0.9, 0.02, M['plastic'], Matrix.Translation((0, 0, zb(p0))), bevel=0.06))
    rm = (r_in + 2.1 + r_out - 1.6) / 2
    if r_out - r_in > 6.5:
        arc = np.linspace(A0 + dlt(rm, 0.5), A1 - dlt(rm, 0.5), 48)
        path = np.array([(rm * math.cos(a), rm * math.sin(a), zb(pt(a, rm)) - 0.42) for a in arc])
        s_, u_ = frames_along(path, (0, 0, 1))
        V, F = sweep(path, s_, u_, [(-0.28, -0.45), (0.28, -0.45), (0.28, 0.45), (-0.28, 0.45)])
        obs.append(place('rib-round', V, F, M['plastic'], sharp=40.0))
    # the tongue: a bead just inside the edge on the underside, pressed into the gaskets when the hatch is shut
    ti, to = r_in + 0.55, r_out - 1.0
    loop = [pt(a, ti) for a in np.linspace(A0 + dlt(ti, 0.55), A1 - dlt(ti, 0.55), 40)]
    loop += [pt(A1 - dlt(r, 0.55), r) for r in np.linspace(ti, to, 8)[1:-1]]
    loop += [pt(a, to) for a in np.linspace(A1 - dlt(to, 0.55), A0 + dlt(to, 0.55), 40)]
    loop += [pt(A0 + dlt(r, 0.55), r) for r in np.linspace(to, ti, 8)[1:-1]]
    path = np.array([(p[0], p[1], zb(p) - 0.18) for p in loop])
    s_, u_ = frames_along(np.vstack([path[-1:], path, path[:1]]), (0, 0, 1))
    V, F = sweep(path, s_[1:-1], u_[1:-1], [(-0.2, -0.22), (0.2, -0.22), (0.2, 0.2), (-0.2, 0.2)], closed_path=True)
    obs.append(place('tongue', V, F, M['plastic'], sharp=40.0))
    # the captive screw at the free edge's middle: its head flush in a counterbore, its tip below, a clip keeping it
    pc = pt(am, r_in + 1.45); z_ = float(dome(pc)); zbot = zb(pc)
    T = Matrix.Translation((pc[0], pc[1], 0))
    obs.append(turn('cs-counterbore', [(0, z_ - 0.5), (0.82, z_ - 0.5), (0.82, z_ + 0.004), (0, z_ + 0.004)], M['void'], T, 32))
    obs.append(turn('cs-head', [(0, z_ - 0.2), (0.3, z_ - 0.2), (0.3, z_ - 0.12), (0.7, z_ - 0.12), (0.74, z_ - 0.2),
                                (0.74, z_ - 0.5), (0, z_ - 0.5)], M['steel'], T, 32))
    obs.append(turn('cs-socket', [(0, z_ - 0.199), (0.26, z_ - 0.199), (0.26, z_ - 0.4), (0, z_ - 0.4)], M['void'], T, 6))
    obs.append(turn('cs-boss', [(0.42, zbot + 0.02), (1.1, zbot + 0.02), (1.1, zbot - 0.6), (0.98, zbot - 0.72),
                                (0.42, zbot - 0.72)], M['plastic'], T, 32))
    obs.append(turn('cs-shank', [(0, zbot - 0.7), (0.34, zbot - 0.7), (0.34, zbot - 2.0), (0.24, zbot - 2.2), (0, zbot - 2.2)],
                    M['steel'], T, 24))
    V, F = lathe([(0.34, 0), (0.7, 0), (0.7, 0.14), (0.34, 0.14)], 32, closed=True,
                 fn=lambda a, r, z: (r, z) if abs(((a + np.pi) % (2 * np.pi)) - np.pi) > 0.6 else (r * 0.5 + 0.33, z))
    obs.append(place('cs-clip', V, F, M['steel'], Matrix.Translation((pc[0], pc[1], zbot - 0.95))))
    # the hinge at the outer edge's middle: axis along the edge's tangent, just outside it, near the top
    ho = pt(am, r_out + 0.5); tang = np.array([-math.sin(am), math.cos(am), 0.0]); radial = np.array([math.cos(am), math.sin(am), 0.0])
    H = np.array([ho[0], ho[1], -0.55]); up = np.array([0, 0, 1.0])
    kn_r, kn_l = 0.7, 1.8
    hframe = Matrix.Translation(Vector(H)) @ axis_frame((0, 0, 0), tang)
    for k, off in enumerate((-kn_l - 0.08, 0.0, kn_l + 0.08)):
        ob = turn('knuckle', [(0.3, off - kn_l / 2), (kn_r, off - kn_l / 2 + 0.08), (kn_r, off + kn_l / 2 - 0.08),
                              (0.3, off + kn_l / 2)], M['steel'], hframe, 32, closed=True)
        (fixed if k == 1 else obs).append(ob)
    e = 1.5 * kn_l + 0.25
    fixed.append(turn('pin', [(0, -e), (0.42, -e), (0.46, -e + 0.1), (0.3, -e + 0.1), (0.3, e - 0.1), (0.46, e - 0.1),
                              (0.42, e), (0, e)], M['steel'], hframe, 24))
    # the swinging leaves: from the outer knuckles, under the moulding, each screwed into the moulding
    for sgn in (-1, 1):
        c = H + tang * sgn * (kn_l + 0.08) - radial * 2.2
        z_leaf = zb(c[:2])
        mw = frame((c[0], c[1], z_leaf - 0.24), tang, radial, up)
        obs.append(prism('leaf', [(-0.8, -1.0), (0.8, -1.0), (0.8, 1.8), (-0.8, 1.8)], 0.0, 0.24, M['steel'], mw, bevel=0.03))
        obs.append(screw('leaf-screw', (c[0], c[1], z_leaf - 0.24), (0, 0, -1), M['steel'], 0.55, countersunk=True))
    # the fixed leaf: on the rim's lip, two screws
    c = H + radial * 1.8
    mw = frame((c[0], c[1], 0.15), tang, radial, up)
    fixed.append(prism('rim-leaf', [(-2.6, -1.1), (2.6, -1.1), (2.6, 0.9), (-2.6, 0.9)], 0.0, 0.22, M['steel'], mw, bevel=0.04))
    for sgn in (-1, 1):
        q = c + tang * sgn * 1.7
        fixed.append(screw('rim-leaf-screw', (q[0], q[1], 0.37), (0, 0, 1), M['steel'], 0.55, countersunk=True))
    return obs, fixed, (H, tang)


RIM_PROF = [(-1.9, -3.5), (3.6, -3.5), (3.6, -0.3), (3.2, 0.15), (0.75, 0.15), (0.5, -0.1), (0.4, -1.5),
            (-0.5, -1.5), (-0.5, -2.05), (-0.95, -2.05), (-0.95, -1.5), (-1.9, -1.5)]


def rim_ring(M, r, n=192):
    """the socket's rim (here a circle): a ledge with a gasket groove where the hatches' outer edges seat, a wall, and a
    lip at the skin"""
    A = np.linspace(0, 2 * np.pi, n, endpoint=False)
    path = np.stack([r * np.cos(A), r * np.sin(A), 0 * A], 1)
    side = np.stack([np.cos(A), np.sin(A), 0 * A], 1); up = np.tile([0, 0, 1.0], (n, 1))
    V, F = sweep(path, side, up, RIM_PROF, closed_path=True)
    rim = place('rim', V, F, M['rim'], sharp=40.0)
    V, F = torus(r - 0.72, 0.24, n, 10)
    gas = place('rim-gasket', V, F, M['rubber'], Matrix.Translation((0, 0, -1.76)), sharp=None)
    return rim, gas


def strut(M, a, r0, r1):
    """a strut between the port ring and the rim, between two bays; its ledges carry the hatches' side edges; screwed
    at both ends"""
    obs = []
    d = np.array([math.cos(math.radians(a)), math.sin(math.radians(a)), 0]); s = np.array([-d[1], d[0], 0])
    path = np.array([d * r for r in np.linspace(r0, r1, 12)])
    prof = [(-1.9, -3.6), (1.9, -3.6), (1.9, -1.5), (0.75, -1.5), (0.75, -0.05), (0.55, 0.18), (-0.55, 0.18),
            (-0.75, -0.05), (-0.75, -1.5), (-1.9, -1.5)]
    V, F = sweep(path, np.tile(s, (12, 1)), np.tile([0, 0, 1.0], (12, 1)), prof)
    obs.append(place('strut', V, F, M['strut'], sharp=40.0))
    for r in (r0 + 1.1, r1 - 1.3):
        obs.append(screw('strut-screw', d * r + np.array([0, 0, 0.18]), (0, 0, 1), M['steel'], 0.7, countersunk=True))
    return obs


BAYS = {'upper': (22.0, 162.0), 'nose': (162.0, 250.0), 'outer': (250.0, 382.0)}


def socket_frame(M, r_rim, opened):
    """the port ring, the three struts, a round rim and the three hatches; opened: bay -> degrees open. Everything in a
    frame with z = 0 at the skin. Returns the root empty."""
    root = empty('socket-frame')
    ring = port_ring(M, inserts=[(a + b) / 2 for a, b in BAYS.values()])
    for o in ring: o.matrix_world = Matrix.Translation((0, 0, -PORT_Z)) @ o.matrix_world
    parent_all(ring, root)
    rim, gas = rim_ring(M, r_rim)
    parent_all([gas], root)
    for a in {a for ab in BAYS.values() for a in ab}:
        parent_all(strut(M, a % 360, PORT_OD - 0.4, r_rim + 0.7), root)
    pockets = []
    for name, (a0, a1) in BAYS.items():
        sw, fx, (H, tang) = hatch(M, a0, a1, PORT_BORE + 0.9, r_rim + 0.28)
        parent_all(fx, root)
        e = empty('hatch-' + name, root); parent_all(sw, e)
        ang = math.radians(opened.get(name, 0.0))
        e.matrix_basis = Matrix.Translation(Vector(H)) @ Matrix.Rotation(ang, 4, Vector(tang)) @ Matrix.Translation(-Vector(H))
        # the hinge sits in a pocket cut in the rim
        pk = prism('pocket', [(-3.0, -0.95), (3.0, -0.95), (3.0, 1.4), (-3.0, 1.4)], -1.4, 0.8, M['void'],
                   frame(H, tang, np.cross([0, 0, 1.0], tang), np.array([0, 0, 1.0])))
        pk.hide_render = True; pk.hide_viewport = True
        md = rim.modifiers.new('pocket-' + name, 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = pk; md.solver = 'EXACT'
        pockets.append(pk)
    parent_all([rim] + pockets, root)
    return root


# ── the assembly ──
def empty(name, parent=None):
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e)
    if parent: e.parent = parent
    return e


def parent_all(obs, e):
    for o in obs:
        o.parent = e


def module(M, with_ring=True):
    """the camera head on its gimbal and base (and the port ring); returns the empties to pose:
    base (place it at the pivot, z along the socket's normal), yoke (its rotation_euler.z is the pan), head (its
    rotation_euler.x is the tilt), plus a function that lays the cables for a given pose"""
    eb = empty('base'); ey = empty('yoke', eb); eh = empty('head', ey)
    parent_all(camera_head(M), eh)
    yobs, (xm, mlen) = yoke(M); parent_all(yobs, ey)
    bobs, info = base(M); parent_all(bobs, eb)
    if with_ring: parent_all(port_ring(M), eb)

    def cables(pan, tilt, harness=True):
        """laid once the pose is known, in the base frame"""
        out = []
        Rz = np.array(Matrix.Rotation(pan, 3, 'Z')); Rx = np.array(Matrix.Rotation(tilt, 3, 'X'))
        head = lambda p: Rz @ (Rx @ np.asarray(p, float))
        yk = lambda p: Rz @ np.asarray(p, float)
        # the camera's flex: from its connector, a loose loop down to the hole in the yoke's floor
        c0 = head((0, -3.0, -5.9)); c1 = head((0, -3.0, -7.5))
        h0 = yk((0, -0.6, YOKE_FLOOR[1] + 0.1)); h1 = yk((0, -0.6, YOKE_FLOOR[1] + 2.5))
        p = bezier(c0, c1 + head((0, 0, -1.5)) * 0, h1 + yk((0, -5.0, 1.0)), h0, 32)
        up = head((0, 1.0, 0))
        out.append(ribbon('flex', p, 3.6, 0.12, M['ffc'], up0=tuple(up)))
        # the tilt motor's pair: from its end cap down the arm, clipped to the arm, into the floor's hole
        e0 = yk((xm + mlen + 0.2, 0.6, 0)); e1 = yk((xm + mlen + 2.2, 0.6, -1.5))
        a0 = yk((YOKE_OUT + 0.7, 0.8, -6.0)); a1 = yk((YOKE_OUT + 0.4, 0.8, -10.5))
        f0 = yk((1.2, 0.6, YOKE_FLOOR[1] + 0.3))
        pth = chain(bezier(e0, e1, yk((YOKE_OUT + 2.5, 0.8, -3.0)), a0, 16), bezier(a0, a0 + yk((0, 0, -1.5)), a1, a1, 6),
                    bezier(a1, a1 + yk((0, 0, -1.5)), yk((4.0, 0.6, YOKE_FLOOR[1] + 0.6)), f0, 14))
        for k, m in enumerate((M['cable'], M['cable2'])):
            tw = np.array([0.0, 0.25 * math.cos(k * math.pi), 0.0])
            out.append(tube('tilt-wire', pth + np.outer(np.sin(np.linspace(0, 18, len(pth)) + k * np.pi), yk((0, 0.22, 0))),
                            0.2, m, n=8))
        # the clip that holds the pair to the arm
        cc = yk((YOKE_OUT + 0.55, 0.8, -8.0))
        out.append(place('arm-clip', *torus(0.55, 0.14, 24, 6), M['steel'], axis_frame(cc, yk((0, 0, 1.0))), sharp=None))
        out.append(screw('arm-clip-screw', yk((YOKE_OUT, 0.8, -9.0)), yk((1.0, 0, 0)), M['steel'], 0.55))
        # under the board: the pan motor's pair to the board, and the laced bundle from the board to the grommet
        mot = info['mot']; zb_ = info['zboard']
        m0 = np.array([mot[0] + 0.5, mot[1], info['zf0'] - mlen - 0.9]); m1 = np.array([mot[0] + 0.5, mot[1] + 2.0, info['zf0'] - mlen - 2.0])
        b0 = np.array([1.5, -5.4, zb_ - 0.4])
        pth = bezier(m0, m1, np.array([2.5, -8.0, zb_ - 1.0]), b0, 20)
        for k, m in enumerate((M['cable'], M['cable2'])):
            out.append(tube('pan-wire', pth + np.array([0.42 * k, 0, 0]), 0.2, m, n=8))
        dd = nrm(np.array([-1.0, -0.55, 0.0]))
        if not harness: return out
        g0 = np.array([0.0, 3.6, zb_ - 2.6]); g1 = g0 + np.array([0.0, 3.0, -0.8])
        g3 = np.array([0.0, 3.0, zb_ - 3.4]) + dd * 26.0; g2 = g3 - dd * 9.0
        bpath = bezier(g0, g1, g2, g3, 30)
        bobs_, R = bundle(M, bpath, (0.55, 0.45, 0.45), (M['cable'], M['cable2'], M['cable']), up0=(0, 0, 1))
        out += bobs_
        # the harness plug: a strain-relief boot, the plug's body, its knurled coupling nut
        T = axis_frame(g3, dd)
        out.append(turn('boot', [(R + 0.1, -3.0), (R + 0.25, -3.0), (R + 0.6, -1.0), (2.0, 0.0), (0, 0.0)], M['rubber'], T, 48))
        out.append(turn('plug', [(0, 0.0), (2.2, 0.0), (2.2, 2.2), (2.0, 2.4), (0, 2.4)], M['anod_m'], T, 64))
        out.append(turn('plug-nut', [(2.0, 2.4), (2.6, 2.4), (2.75, 2.6), (2.75, 5.2), (2.6, 5.4), (1.9, 5.4), (1.9, 5.0),
                                     (0, 5.0)], M['steel'], T, 192, knurl=(2.6, 5.2, 48, 0.12)))
        return out
    return eb, ey, eh, cables, info
