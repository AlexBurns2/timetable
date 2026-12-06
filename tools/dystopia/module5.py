"""Dystopia, Home round 5: the camera module, its gimbal and an open hatch on their own, before they go onto her face.

  "C:/Program Files/Blender Foundation/Blender 4.2/blender.exe" -b --factory-startup --disable-autoexec \\
      -P tools/dystopia/module5.py -- <mode> <out.png> [samples] [face5.npz]

modes
  beauty    a three-quarter view on a plain grey ground: the module on its base, and beside it the socket's frame (the
            port ring, the three struts, a round rim) with its three hatches, two swung open
  camera    the photo's own camera (fit5.py's), the module posed in the socket as it will be on her face: the port ring
            and housing square to her face there, the lens turned to the viewer; lit by the window the catchlights show;
            transparent behind (modulecheck5.py puts it on grey and on the photo). Needs face5.npz.
  beauty-wb / camera-wb   the same as quick solid renders, for checking the parts
All parts come from parts5.py."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import parts5 as P
import layout5 as L

argv = sys.argv[sys.argv.index('--') + 1:]
MODE, OUTP = argv[0], os.path.abspath(argv[1])
SAMPLES = int(argv[2]) if len(argv) > 2 else 256
FACE = argv[3] if len(argv) > 3 else None
WB = MODE.endswith('-wb'); KIND = MODE.replace('-wb', '')

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system = 'NONE'
if WB:
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'MATERIAL'
    sc.display.shading.show_cavity = True; sc.display.shading.cavity_type = 'BOTH'
    sc.display.shading.show_shadows = True
else:
    sc.render.engine = 'CYCLES'
    try:
        sc.cycles.device = 'GPU'
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
        for d in prefs.devices: d.use = True
    except Exception:
        sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 12; sc.cycles.glossy_bounces = 8; sc.cycles.transmission_bounces = 12
    sc.cycles.diffuse_bounces = 4; sc.cycles.transparent_max_bounces = 16
    sc.cycles.sample_clamp_indirect = 6.0; sc.cycles.blur_glossy = 0.4
    sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception: pass
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
sc.render.film_transparent = False

M = P.build_materials()
if WB:
    # solid colours for the check renders
    for m in M.values():
        b = m.node_tree.nodes.get('Principled BSDF')
        if b is not None: m.diffuse_color = b.inputs['Base Color'].default_value[:]
        m.roughness = 0.4


def look_at(cam_ob, eye, target, up=(0, 0, 1)):
    eye, target, up = (np.asarray(a, float) for a in (eye, target, up))
    dv = P.nrm(eye - target); x = P.nrm(np.cross(up, dv)); y = np.cross(dv, x)
    cam_ob.matrix_world = P.frame(eye, x, y, dv)


def area(name, loc, target, size, energy, sy=None):
    ld = bpy.data.lights.new(name, 'AREA'); ld.shape = 'RECTANGLE'; ld.size = size; ld.size_y = sy or size
    ld.energy = energy
    lo = bpy.data.objects.new(name, ld); sc.collection.objects.link(lo)
    d = P.nrm(np.asarray(target, float) - np.asarray(loc, float))
    lo.location = Vector(loc); lo.rotation_euler = Vector(tuple(d)).to_track_quat('-Z', 'Y').to_euler()
    return lo


def aim(eb, v_world):
    """pan and tilt that turn the lens axis to v_world (unit), given the base's pose; the pan kept within +-90 degrees"""
    R = np.array(eb.matrix_world.to_3x3())
    a, b, c = R.T @ v_world
    st = math.hypot(a, b)
    phi = math.atan2(a, -b)
    if abs(phi) > math.pi / 2:
        st = -st; phi = math.atan2(-a, b)
    th = math.atan2(st, c)
    return phi, th


# ═══════════════════ beauty ═══════════════════
if KIND == 'beauty':
    eb, ey, eh, cables, info = P.module(M, with_ring=False)
    zg = info['zs']                                    # the standoffs' feet
    tgt = np.array([29.0, -7.0, zg + 13.0])
    azi, ele, dist = math.radians(-35), math.radians(30), 300.0
    eye = tgt + dist * np.array([math.sin(azi) * math.cos(ele), -math.cos(azi) * math.cos(ele), math.sin(ele)])
    right = np.array([math.cos(azi), math.sin(azi), 0.0])
    # the lens turned toward the viewer, a little to the left of the camera
    bpy.context.view_layer.update()
    pan, tilt = aim(eb, P.nrm(eye - right * 170.0 - np.array([0, 0, 0])))
    ey.rotation_euler.z = pan; eh.rotation_euler.x = tilt
    cab = cables(pan, tilt); P.parent_all(cab, eb)
    # beside it, the socket's frame lying on the ground: the port ring, the struts, a round rim, and the three hatches,
    # two of them swung open
    fr = P.socket_frame(M, 21.5, {'upper': 105.0, 'outer': 118.0})
    fr.location = tuple(right * 49.0 + P.nrm(np.array([right[1] * -1, right[0], 0])) * -2.0 + np.array([0, 0, zg + 4.0]))
    fr.rotation_euler.z = math.radians(30)
    # the ground: a grey sweep, flat under the parts and rising far behind them
    prof = [(y, 0.0) for y in np.linspace(-1500, 150, 24)] +         [(150 + 400 * math.sin(t), 400 * (1 - math.cos(t))) for t in np.linspace(0.1, math.pi / 2, 14)] + [(550, 1600)]
    V = [(x, y, z) for x in (-1500, 1500) for y, z in prof]
    n = len(prof); F = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]
    gm = P.principled('ground', 0.22, 0.0, 0.62, spec=0.3)
    gr = P.mk('ground', V, F, gm, sharp=None)
    gr.location = (tgt[0], tgt[1], zg); gr.rotation_euler.z = azi      # rising behind, seen from the camera
    # camera: three-quarter, from above and to the front left
    cam = bpy.data.cameras.new('cam'); cam.lens = 88; cam.sensor_width = 36; cam.clip_start = 5; cam.clip_end = 5000
    co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co); sc.camera = co
    look_at(co, eye, tgt)
    cam.dof.use_dof = not WB; cam.dof.focus_distance = float(np.linalg.norm(eye - tgt)); cam.dof.aperture_fstop = 11.0
    # light: a big soft key up front left, a fill from the right, a rim from behind
    area('key', tgt + np.array([-260, -200, 300]), tgt, 260, 1.3e6)
    area('fill', tgt + np.array([300, -160, 80]), tgt, 300, 0.3e6)
    area('rim', tgt + np.array([120, 320, 220]), tgt, 160, 0.9e6)
    world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.05, 0.05, 0.05, 1)
    sc.render.resolution_x, sc.render.resolution_y = 2000, 1200
    sc.render.filepath = OUTP
    bpy.ops.render.render(write_still=True)
    print('written', OUTP)
    raise SystemExit


# ═══════════════════ camera: through the photo's own camera ═══════════════════
if KIND == 'camera':
    D = np.load(FACE)
    HV, HF = D['head_v'], D['head_f']
    BVH = BVHTree.FromPolygons([tuple(p) for p in HV], [tuple(t) for t in HF])

    def hit(u, v):
        d = Vector(L.ray(u, v)).normalized()
        loc, nor, idx, dist = BVH.ray_cast(Vector((0, 0, 0)), d, 5000.0)
        return None if loc is None else np.array(loc)

    # the socket's frame: where her iris was, and the plane her face makes over the whole opening (a quadratic fit,
    # the eye's hollow left out)
    poly = np.array(L.OPENING, float)
    xs, ys = np.meshgrid(np.arange(poly[:, 0].min(), poly[:, 0].max(), 30), np.arange(poly[:, 1].min(), poly[:, 1].max(), 30))
    pts = np.stack([xs.ravel(), ys.ravel()], 1)
    pts = pts[P.inside_poly(pts, poly)]
    Q = np.array([h for h in (hit(u, v) for u, v in np.vstack([pts, poly])) if h is not None])
    c = Q.mean(0); _, _, vt = np.linalg.svd(Q - c); n0 = vt[2]; n0 = n0 if n0 @ (-c) > 0 else -n0
    eu = P.nrm(np.array([1.0, 0, 0]) - n0[0] * n0); ev = np.cross(n0, eu)
    keep = np.ones(len(Q), bool)
    for _ in range(4):
        a, b = (Q - c) @ eu, (Q - c) @ ev; hgt = (Q - c) @ n0
        X = np.stack([np.ones_like(a), a, b, a * a, a * b, b * b], 1)
        co_ = np.linalg.lstsq(X[keep], hgt[keep], rcond=None)[0]
        keep = (hgt - X @ co_) > -2.0
    # where the ray through her iris meets that smooth cover (the mesh itself is open at the eye)
    quad = lambda a, b: co_[0] + co_[1] * a + co_[2] * b + co_[3] * a * a + co_[4] * a * b + co_[5] * b * b
    g = lambda X: (X - c) @ n0 - quad((X - c) @ eu, (X - c) @ ev)
    d = P.nrm(L.ray(*L.MODULE_C)); t = (c @ n0) / (d @ n0)
    for _ in range(20):
        t -= g(t * d) / ((g((t + 0.01) * d) - g(t * d)) / 0.01)
    O = t * d
    a, b = (O - c) @ eu, (O - c) @ ev
    N = P.nrm(n0 - (co_[1] + 2 * co_[3] * a + co_[4] * b) * eu - (co_[2] + co_[4] * a + 2 * co_[5] * b) * ev)
    su = P.nrm(np.array([1.0, 0, 0]) - N[0] * N); sv = np.cross(N, su)
    pivot = O - N * P.PORT_Z
    print('socket: centre %s mm, normal %s (%.0f degrees from the view)' % (
        np.round(O, 1), np.round(N, 3), math.degrees(math.acos(-P.nrm(O) @ N))))
    eb, ey, eh, cables, info = P.module(M, with_ring=True)
    eb.matrix_world = P.frame(pivot, su, sv, N)
    bpy.context.view_layer.update()
    pan, tilt = aim(eb, P.nrm(-(pivot + N * 12.0)))
    print('pan %.1f, tilt %.1f degrees' % (math.degrees(pan), math.degrees(tilt)))
    ey.rotation_euler.z = pan; eh.rotation_euler.x = tilt
    P.parent_all(cables(pan, tilt, harness=False), eb)
    # the photo's camera, over the socket only
    cam = bpy.data.cameras.new('cam'); cam.sensor_fit = 'VERTICAL'; cam.sensor_height = 36.0
    cam.sensor_width = 36.0 * L.W / L.H; cam.lens = L.FOCAL_MM; cam.clip_start = 5.0; cam.clip_end = 20000.0
    co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co); sc.camera = co
    sc.render.resolution_x, sc.render.resolution_y = L.W, L.H; sc.render.resolution_percentage = 100
    X0, Y0, X1, Y1 = L.MODULE_VIEW
    sc.render.use_border = True; sc.render.use_crop_to_border = True
    sc.render.border_min_x, sc.render.border_max_x = X0 / L.W, X1 / L.W
    sc.render.border_min_y, sc.render.border_max_y = 1 - Y1 / L.H, 1 - Y0 / L.H
    # the window the catchlights show, and the room
    FACE_C = np.array(HV[np.argmax(HV[:, 2])])
    LIGHT = P.nrm(L.LIGHT3)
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
    # transparent behind the parts: modulecheck5.py lays it on grey and on the photo
    sc.render.film_transparent = True; sc.render.image_settings.color_mode = 'RGBA'
    if WB:
        sc.render.resolution_percentage = 50
    sc.render.filepath = OUTP
    bpy.ops.render.render(write_still=True)
    print('written', OUTP)
    raise SystemExit
raise SystemExit('unknown mode %s' % MODE)
