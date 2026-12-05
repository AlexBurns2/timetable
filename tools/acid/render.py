"""Acid graphics (skins/acid.css): the chrome objects, rendered offline in Blender (Cycles) from shapes made here in code.
Nothing here runs on the site; the pictures it makes are packed for the web by tools/acid/pack.py.

  heart   a puffy heart in dark chrome (metaballs, so the lobes and the dip between them are one smooth surface), a thin
          barbed wire wound round it, its two cut ends tucked behind (Home)
  chain   a heavy chain of polished links hanging in a deep sag, both ends out of the frame (Games, Mahjong, TAS)
  star    a four-point star, its arms ridged and its sides drawn in, standing on one point (Calendar, Free, Themes)
  thorns  a thorny vine in a loop, thick in the middle and drawn to needles at both ends, rose thorns hooked along it
          (Revision, Notes, Resources, Finder)

Lit by a real studio (Poly Haven's Studio Small 03, CC0) and by two long soft boxes tinted the theme's lilac and acid
green, so the reflections carry its colours; the background is left clear (the page puts the object on its own field).

usage (from anywhere; the owner's own Blender is never touched: this starts a separate one, without their settings):
  "C:/Program Files/Blender Foundation/Blender 4.2/blender.exe" -b --factory-startup -P tools/acid/render.py -- \
      <scene> <out folder> <studio_small_03_2k.hdr> [size px, default 1400] [samples, default 384]
  (the pictures on the site: 1600 px, 400 samples; about 10 s each on an RTX 4060 Ti with OptiX)
writes <out folder>/<scene>.png (RGBA, 16 bit).

The same objects, moving (fx/acid.js plays them; tools/acid/anim.py packs them). Each is the still's own scene, built the same
way, so its first frame is the still (anim.py writes the still from it):

  heart-beat     the heart swelling: the cushion pushed out along its normals everywhere but under the wire, which stays where
                 it is and so bites in deeper as it swells (a shape key; frames at even steps of the swell, 0 being the still).
                 The page plays them in the order of a beat, lub-dub and a rest
  chain-swing    the chain turned about the line through the two points it hangs from (both out of the frame), so its sag
                 swings a little toward us and away, and to the side (frames at even steps of the angle, the middle one the still)
  star-spin      the star turning about its own long axis, half a turn: it looks the same from behind, so half a turn loops
  thorns-twirl   the vine turning in the plane of the picture. The vine never moves here: the studio (the HDRI and every light)
                 is turned the other way about the line from the camera through the middle of the loop, a whole turn in even
                 steps, and the page turns each picture back by its own angle, so the vine turns smoothly and its reflections
                 stay where the lights are
  usage: as above with the scene's name, then optionally the number of frames:
      ... -P tools/acid/render.py -- star-spin <out folder> <hdr> 1600 400 [frames]
  writes <out folder>/<scene>/<nnn>.png and <out folder>/<scene>/meta.json (the frames' settings, and where the camera's axis
  meets the picture, for the twirl), and <out folder>/<object>.png, the still (frame 0)."""
import bpy, bmesh, math, sys, os, random, json
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index('--') + 1:]
SCENE, OUT, HDRI = argv[0], os.path.abspath(argv[1]), argv[2]      # (absolute: Blender reads a relative path as from the drive's root)
SIZE = int(argv[3]) if len(argv) > 3 else 1400
SAMPLES = int(argv[4]) if len(argv) > 4 else 384
NFRAMES = int(argv[5]) if len(argv) > 5 else 0            # (the moving scenes: how many frames; 0, each one's own default)
OBJ, ANIM = (SCENE.split('-') + [''])[:2]                  # 'star-spin' → the star, spinning; 'star' → the still alone
os.makedirs(OUT, exist_ok=True)

# ── a clean scene, and Cycles on the graphics card if there is one ──
bpy.ops.wm.read_factory_settings(use_empty=True)
prefs = bpy.context.preferences
prefs.use_preferences_save = False                        # (nothing of this run is kept in Blender's settings)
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
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 16; sc.cycles.glossy_bounces = 12; sc.cycles.transparent_max_bounces = 8
sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
sc.render.film_transparent = True
sc.render.resolution_x = sc.render.resolution_y = SIZE
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'
sc.render.image_settings.color_depth = '16'
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.filter_size = 1.2

# ── the studio: the HDRI (seen only in reflections) and two tinted soft boxes ──
world = bpy.data.worlds.new('studio'); sc.world = world; world.use_nodes = True
nt = world.node_tree; nt.nodes.clear()
tex = nt.nodes.new('ShaderNodeTexEnvironment'); tex.image = bpy.data.images.load(HDRI)
mp = nt.nodes.new('ShaderNodeMapping'); co = nt.nodes.new('ShaderNodeTexCoord')
bg = nt.nodes.new('ShaderNodeBackground'); outn = nt.nodes.new('ShaderNodeOutputWorld')
nt.links.new(co.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], tex.inputs['Vector'])
nt.links.new(tex.outputs['Color'], bg.inputs['Color']); nt.links.new(bg.outputs['Background'], outn.inputs['Surface'])
bg.inputs['Strength'].default_value = 1.0

def light(name, loc, size, color, energy, target=(0, 0, 0), shape='RECTANGLE'):
    """an area light aimed at the target: it lights the object and shows in the chrome as a long soft box"""
    L = bpy.data.lights.new(name, 'AREA'); L.shape = shape; L.size = size[0]; L.size_y = size[1]
    L.color = color; L.energy = energy
    o = bpy.data.objects.new(name, L); sc.collection.objects.link(o)
    o.location = Vector(loc)
    o.rotation_euler = (Vector(target) - o.location).to_track_quat('-Z', 'Y').to_euler()
    o.visible_camera = False
    return o

def chrome(name, base=(0.93, 0.93, 0.95), rough=0.045, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*base, 1)
    b.inputs['Metallic'].default_value = 1.0
    b.inputs['Roughness'].default_value = rough
    if coat:
        b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.02
    return m

def camera(dist=9.0, lens=85, look=(0, 0, 0), height=0.0):
    cam = bpy.data.cameras.new('cam'); cam.lens = lens; cam.clip_start = 0.1; cam.clip_end = 100
    o = bpy.data.objects.new('cam', cam); sc.collection.objects.link(o); sc.camera = o
    o.location = Vector((0, -dist, height))
    o.rotation_euler = (Vector(look) - o.location).to_track_quat('-Z', 'Y').to_euler()
    return o

def mesh_obj(name, verts, faces, mat, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    o.data.materials.append(mat)
    return o

def tube(path, radius, closed=False, ring=20, taper=None):
    """a tube swept along a list of points (parallel-transported frame, so it never twists); radius may taper (a function
    of the fraction along). Returns verts, faces (open ends capped with a point)."""
    P = [Vector(p) for p in path]; n = len(P)
    T = []
    for i in range(n):
        a = P[(i - 1) % n] if (closed or i > 0) else P[i]; b = P[(i + 1) % n] if (closed or i < n - 1) else P[i]
        T.append((b - a).normalized())
    up = Vector((0, 0, 1)) if abs(T[0].z) < .9 else Vector((1, 0, 0))
    N = [(up - T[0] * up.dot(T[0])).normalized()]
    for i in range(1, n):
        v = N[-1] - T[i] * N[-1].dot(T[i]); N.append(v.normalized() if v.length > 1e-9 else N[-1])
    if closed:        # spread the frame's mismatch at the seam round the whole loop
        last = N[-1] - T[0] * N[-1].dot(T[0]); last.normalize()
        ang = math.atan2(T[0].dot(last.cross(N[0])), last.dot(N[0]))
        for i in range(n):
            N[i] = Matrix.Rotation(ang * i / n, 3, T[i]) @ N[i]
    verts, faces = [], []
    for i in range(n):
        B = T[i].cross(N[i]); r = radius * (taper(i / (n - 1)) if taper else 1.0)
        for k in range(ring):
            t = 2 * math.pi * k / ring
            verts.append(P[i] + (N[i] * math.cos(t) + B * math.sin(t)) * r)
    segs = n if closed else n - 1
    for i in range(segs):
        j = (i + 1) % n
        for k in range(ring):
            k2 = (k + 1) % ring
            faces.append((i * ring + k, i * ring + k2, j * ring + k2, j * ring + k))
    if not closed:
        for end, step in ((0, 1), (n - 1, -1)):
            c = len(verts); verts.append(P[end] - T[end] * radius * .2 * step if not taper else P[end])
            for k in range(ring):
                a, b = end * ring + k, end * ring + (k + 1) % ring
                faces.append((a, b, c) if step < 0 else (b, a, c))
    return verts, faces

def thorn(base, direction, bend, length, r0, ring=10, seg=14):
    """one thorn: a cone whose axis curves (bend: a sideways vector, the tip pulled that way), tapering to a needle point"""
    d = direction.normalized(); pts = []
    for i in range(seg + 1):
        u = i / seg
        pts.append(base + d * (length * u) + bend * (length * u * u))
    return tube(pts, r0, ring=ring, taper=lambda u: max(0.0, (1 - u)) ** 1.25)

def join(parts, base_off=0):
    V, F = [], []
    for v, f in parts:
        o = len(V); V.extend(v); F.extend([tuple(i + o for i in q) for q in f])
    return V, F

def frame_camera(objs, margin=1.06, poses=(None,)):
    """point the camera at the objects' bounds and size the shot to them (square frame; pack.py crops to the alpha). A moving
    object is framed once, on its bounds in every pose (each pose a function that puts it there), so the camera never moves."""
    cam = sc.camera
    inv = cam.matrix_world.inverted()
    xs, ys, zs = [], [], []
    for pose in poses:
        if pose: pose()
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        for o in objs:
            oe = o.evaluated_get(dg)
            try: me = bpy.data.meshes.new_from_object(oe)
            except Exception as e: print('no bounds for', o.name, e); continue
            for v in me.vertices:
                p = inv @ (oe.matrix_world @ v.co); xs.append(p.x / -p.z); ys.append(p.y / -p.z)
            bpy.data.meshes.remove(me)
    # the frame is square; widen the lens' view to fit the bigger side, centred on the bounds
    half = max(max(xs) - min(xs), max(ys) - min(ys)) / 2 * margin
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    cam.data.sensor_fit = 'HORIZONTAL'
    cam.data.lens = cam.data.sensor_width / 2 / half
    cam.data.shift_x = cx / (2 * half); cam.data.shift_y = cy / (2 * half)

def shoot(path):
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print('wrote', sc.render.filepath)

def frame_and_render(objs, margin=1.06, name=None):
    frame_camera(objs, margin)
    shoot(os.path.join(OUT, (name or SCENE) + '.png'))

def run_frames(poses, meta):
    """a moving scene: each pose rendered in turn into <out>/<scene>/<nnn>.png, the first one also as the still, <out>/<object>.png;
    with meta.json beside them. A frame already there is kept (a run cut short carries on where it stopped)."""
    d = os.path.join(OUT, SCENE); os.makedirs(d, exist_ok=True)
    meta = dict(meta, scene=SCENE, frames=len(poses), size=SIZE, samples=SAMPLES)
    with open(os.path.join(d, 'meta.json'), 'w') as f: json.dump(meta, f, indent=1)
    for k, pose in enumerate(poses):
        p = os.path.join(d, '%03d.png' % k)
        if os.path.exists(p): continue
        pose(); bpy.context.view_layer.update()
        shoot(p)
    import shutil; shutil.copyfile(os.path.join(d, '000.png'), os.path.join(OUT, OBJ + '.png'))

rng = random.Random(7)

# ═════════════════════ the heart ═════════════════════
def heart():
    mp.inputs['Rotation'].default_value = (0, 0, math.radians(200))
    camera(dist=10, lens=90)
    # the soft boxes: a big white one above left (the key), lilac along the left, acid green low on the right, a thin
    # white rim from behind
    light('key', (-3.5, -4.5, 5.0), (4.0, 1.6), (1, 1, 1), 1800)
    light('lilac', (-6.0, -1.0, 0.5), (0.9, 6.0), (0.72, 0.6, 1.0), 1400)
    light('green', (5.5, -2.5, -2.5), (0.7, 5.0), (0.72, 1.0, 0.2), 1000)
    light('rim', (2.5, 4.0, 3.0), (3.0, 0.5), (1, 1, 1), 900)

    # metaballs down two arms of a V, wide at the lobes and narrowing to the point: one smooth puffy surface
    mb = bpy.data.metaballs.new('heart'); mb.resolution = 0.012; mb.render_resolution = 0.006; mb.threshold = 0.6
    ho = bpy.data.objects.new('heart', mb); sc.collection.objects.link(ho)
    for side in (-1, 1):
        A = Vector((side * 0.52, 0, 0.36)); B = Vector((0, 0, -1.0)); n = 16
        for i in range(n - 1):                   # (the point itself is one ball, below: two there made a drip)
            u = i / (n - 1)
            e = mb.elements.new(); e.co = A.lerp(B, u ** 0.92)
            e.radius = 0.84 * (1 - u) ** 1.1 + 0.2; e.stiffness = 2.0
    e = mb.elements.new(); e.co = Vector((0, 0, -0.99)); e.radius = 0.17; e.stiffness = 2.0
    # down the middle, so the two arms are one cushion with no crease where they meet
    for i in range(7):
        u = i / 6
        e = mb.elements.new(); e.co = Vector((0, 0, 0.12 - 0.95 * u)); e.radius = 0.62 * (1 - u) + 0.22; e.stiffness = 1.6
    ho.scale = (1, 0.6, 1)
    ho.data.materials.append(chrome('blackchrome', base=(0.16, 0.155, 0.17), rough=0.07, coat=1.0))

    # its surface as a mesh, for winding the wire on (ray casts from inside)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ho.evaluated_get(dg))
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(ho.matrix_world); bvh = BVHTree.FromBMesh(bm)
    zs = [v.co.z for v in bm.verts]; xs = [v.co.x for v in bm.verts]
    print('heart bounds x', min(xs), max(xs), 'z', min(zs), max(zs))
    C = Vector((0, 0, -0.05))

    # the wire: round the heart through planes that turn as it goes, so it winds on a slant, crossing the front twice
    wire_r = 0.019; pts, nrm = [], []
    turns0, turns1 = 1.12 * math.pi, 4.88 * math.pi; steps = 1400
    for i in range(steps + 1):
        th = turns0 + (turns1 - turns0) * i / steps
        phi = math.radians(18 + 62 * i / steps)                 # the plane's slant, turning
        nvec = Vector((math.cos(phi), 0, math.sin(phi)))         # (the plane holds the depth axis and v)
        v = nvec.cross(Vector((0, 1, 0))).normalized()
        d = (Vector((0, -1, 0)) * math.cos(th) + v * math.sin(th)).normalized()
        hit = bvh.ray_cast(C, d)
        if hit[0] is None: continue
        p, nn = hit[0], hit[1]
        pts.append(p + nn * (wire_r * 1.05)); nrm.append(nn)
    # smooth the path a little (the surface's own small steps)
    for _ in range(6):
        pts = [pts[0]] + [(pts[i - 1] + pts[i] * 2 + pts[i + 1]) / 4 for i in range(1, len(pts) - 1)] + [pts[-1]]
    wv, wf = tube(pts, wire_r, ring=16)
    # barbs: every so often a pair of short sharp points crossing the wire, as barbed wire has
    parts = []
    L = 0.0; nxt = 0.06
    for i in range(1, len(pts) - 1):
        L += (pts[i] - pts[i - 1]).length
        if L < nxt: continue
        nxt = L + rng.uniform(0.13, 0.19)
        t = (pts[i + 1] - pts[i - 1]).normalized(); nn = nrm[i]
        side = t.cross(nn).normalized()
        for s in (1, -1):
            out = (side * s * 0.75 + nn * 0.65 + t * rng.uniform(-.25, .25)).normalized()
            parts.append(thorn(pts[i] + t * s * wire_r * 0.6, out, nn * 0.15 + t * rng.uniform(-.1, .1),
                               rng.uniform(0.08, 0.115), wire_r * 0.75, ring=10, seg=8))
    tv, tf = join([(wv, wf)] + parts)
    wo = mesh_obj('wire', tv, tf, chrome('silver', rough=0.05))
    if ANIM == 'beat':
        ho = swelling(ho, mb, pts, wire_r)
    # the pose: turned a little toward the right, leaning, tipped back
    rig = bpy.data.objects.new('rig', None); sc.collection.objects.link(rig)
    for o in (ho, wo): o.parent = rig
    rig.rotation_euler = (math.radians(-8), math.radians(-14), math.radians(-24))
    bpy.context.view_layer.update()
    if ANIM == 'beat': return beat(ho, wo)
    frame_and_render([wo, ho])

# the beat: how far the cushion swells at the top of the lub (in the heart's own units; it is about 2.7 wide), how wide a
# strip along the wire stays put, and how quickly the swell rises away from it
SWELL, SWELL_HOLD, SWELL_RISE = 0.028, 0.03, 0.16

def swelling(ho, mb, path, wire_r):
    """the heart as a mesh (the metaballs at the fineness they render at) with a shape key 'swell': every point pushed out
    along its normal by SWELL, except near the wire: within SWELL_HOLD of its middle not at all, rising to the full swell over
    about SWELL_RISE. So the wire stays where it is and the cushion bulges up between its turns, the wire biting in deeper."""
    from mathutils.kdtree import KDTree
    mb.resolution = mb.render_resolution
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ho.evaluated_get(dg)); me.name = 'heartmesh'
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new('heartmesh', me); sc.collection.objects.link(o)
    o.matrix_world = ho.matrix_world.copy()
    mat = ho.data.materials[0]; me.materials.clear(); me.materials.append(mat)
    bpy.data.objects.remove(ho)
    # the wire's middle line, densely, to measure from
    kd = KDTree(len(path) * 4)
    n = 0
    for i in range(len(path) - 1):
        for k in range(4):
            kd.insert(path[i].lerp(path[i + 1], k / 4), n); n += 1
    kd.balance()
    import numpy as np
    M = o.matrix_world.to_3x3(); Mi = M.inverted(); MiT = Mi.transposed()
    nv = len(me.vertices)
    co = np.empty(nv * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    Mn, Min, MiTn = np.array(M), np.array(Mi), np.array(MiT)
    # which way is out: the metaballs' own field, worked out exactly (Blender's falloff: stiffness * (1 - r²/R²)³ for each
    # ball), not the mesh's normals. Those wobble a little from point to point, and pushed out by even a few hundredths the
    # wobble shows in the chrome as ripples and sparkles; the field's gradient is smooth, so the swollen surface is too.
    grad = np.zeros_like(co)
    for e in mb.elements:
        R2 = e.radius ** 2; dv = co - np.array(e.co); r2 = (dv * dv).sum(1) / R2
        w = np.where(r2 < 1, 1 - r2, 0.0)
        grad += (e.stiffness * 3 * w * w * (-2 / R2) * (1 if not e.use_negative else -1))[:, None] * dv
    Nw = -grad @ MiTn.T; Nw /= np.maximum(np.linalg.norm(Nw, axis=1, keepdims=True), 1e-12)
    P = co @ Mn.T
    d = np.array([kd.find(Vector(p))[2] for p in P])
    g = 1 - np.exp(-(np.maximum(0.0, d - SWELL_HOLD) / SWELL_RISE) ** 2)
    D = Nw * g[:, None]
    o.shape_key_add(name='basis'); key = o.shape_key_add(name='swell'); key.slider_max = 1.0
    sw = co + (D * SWELL) @ Min.T
    key.data.foreach_set('co', sw.ravel())
    print('heart mesh', nv, 'verts; swell reaches', round(float(np.linalg.norm(D, axis=1).max()) * SWELL, 4))
    return o

def beat(ho, wo):
    n = NFRAMES or 8
    key = ho.data.shape_keys.key_blocks['swell']
    def at(s): return lambda: setattr(key, 'value', s)
    frame_camera([wo, ho], poses=(at(0.0), at(1.0)))
    levels = [k / (n - 1) for k in range(n)]
    run_frames([at(s) for s in levels], {'levels': levels, 'swell': SWELL})

# ═════════════════════ the chain ═════════════════════
def link_mesh(r=0.085, a=0.2, L=0.34, ring=22, seg=72):
    """one link: a round bar bent into a stadium (two half circles of radius a joined by straight sides L long),
    lying in the xz plane, long along z"""
    path = []
    per = 2 * math.pi * a + 2 * L
    for i in range(seg):
        s = per * i / seg
        if s < L: path.append((a, 0, -L / 2 + s))
        elif s < L + math.pi * a:
            t = (s - L) / a; path.append((a * math.cos(t), 0, L / 2 + a * math.sin(t)))
        elif s < 2 * L + math.pi * a:
            path.append((-a, 0, L / 2 - (s - L - math.pi * a)))
        else:
            t = (s - 2 * L - math.pi * a) / a; path.append((-a * math.cos(t), 0, -L / 2 - a * math.sin(t)))
    return tube(path, r, closed=True, ring=ring)

def chain():
    mp.inputs['Rotation'].default_value = (0, 0, math.radians(120))
    camera(dist=14, lens=80)
    light('key', (-4, -6, 6), (5, 2), (1, 1, 1), 2600)
    light('lilac', (-7, -2, -1), (1.2, 8), (0.72, 0.6, 1.0), 1800)
    light('green', (7, -3, 2), (1.0, 7), (0.72, 1.0, 0.2), 1300)
    light('rim', (0, 5, 4), (6, 0.6), (1, 1, 1), 1200)
    r, a, L = 0.085, 0.2, 0.34
    pitch = L + 2 * (a - r) - 0.012                       # each link holds the next inside its end
    lv, lf = link_mesh(r, a, L)
    # a catenary from up out of the frame on the left to down and off on the right, sagging toward us a little
    A, B = Vector((-1.5, 0.8, 3.2)), Vector((1.9, -0.6, 2.2)); sag = 3.4
    def cat(u):
        p = A.lerp(B, u); p.z -= sag * (math.cosh((u - .5) * 3.0) - math.cosh(1.5)) / (1 - math.cosh(1.5))
        p.y -= 0.6 * math.sin(math.pi * u)
        return p
    dense = [cat(i / 4000) for i in range(4001)]
    acc = [0.0]
    for i in range(1, len(dense)): acc.append(acc[-1] + (dense[i] - dense[i - 1]).length)
    total = acc[-1]; parts = []; k = 0; s = 0.0; j = 0
    while s < total:
        while j < len(acc) - 1 and acc[j + 1] < s: j += 1
        p = dense[j]; t = (dense[min(j + 1, len(dense) - 1)] - dense[max(j - 1, 0)]).normalized()
        # the link's long axis along the chain; every other one turned a quarter about it, each with a little twist
        q = t.to_track_quat('Z', 'Y')
        roll = (math.pi / 2 if k % 2 else 0) + rng.uniform(-.12, .12) + 0.35
        M = q.to_matrix() @ Matrix.Rotation(roll, 3, 'Z')
        parts.append(([p + M @ Vector(v) for v in lv], lf))
        s += pitch; k += 1
    V, F = join(parts)
    o = mesh_obj('chain', V, F, chrome('chain', base=(0.9, 0.9, 0.93), rough=0.06))
    mod = o.modifiers.new('sub', 'SUBSURF'); mod.levels = mod.render_levels = 1
    bpy.context.view_layer.update()
    if ANIM == 'swing': return swing(o, A, B)
    frame_and_render([o], margin=1.02)

# the swing: how far the chain turns each way about the line it hangs from (degrees)
SWING = 7.0

def swing(o, A, B):
    """the chain turned about the line through the two points it hangs from, by even steps from -SWING to +SWING (an odd
    number of frames, so the middle one is the still). The page plays them as a slow pendulum."""
    n = NFRAMES or 15
    if n % 2 == 0: n += 1
    axis = (B - A).normalized()
    def at(deg):
        return lambda: setattr(o, 'matrix_world', Matrix.Translation(A) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-A))
    angles = [-SWING + 2 * SWING * k / (n - 1) for k in range(n)]
    order = [n // 2] + [k for k in range(n) if k != n // 2]          # the still first (frame 0), then the rest in order
    frame_camera([o], margin=1.02, poses=(at(-SWING), at(0.0), at(SWING)))
    run_frames([at(angles[k]) for k in order], {'angles': [angles[k] for k in order], 'axis': list(axis), 'swing': SWING})

# ═════════════════════ the star ═════════════════════
def star():
    mp.inputs['Rotation'].default_value = (0, 0, math.radians(30))
    camera(dist=10, lens=90)
    light('key', (-3, -5, 4.5), (4, 1.5), (1, 1, 1), 1900)
    light('lilac', (-6, -1, -0.5), (0.9, 6), (0.72, 0.6, 1.0), 1500)
    light('green', (5, -3, -2), (0.7, 5), (0.72, 1.0, 0.2), 1100)
    light('rim', (2, 4, 3), (3, 0.5), (1, 1, 1), 800)
    NT, NS, p = 1200, 160, 2.9
    def outline(t):
        c, s = math.cos(t), math.sin(t)
        return Vector((0.74 * math.copysign(abs(c) ** p, c), 0, 1.0 * math.copysign(abs(s) ** p, s)))
    H = 0.30
    verts, faces = [], []
    for side in (1, -1):                       # the front (toward us, -y) and the back
        base = len(verts)
        verts.append(Vector((0, -side * H, 0)))
        for i in range(NT):
            t = 2 * math.pi * i / NT
            ridge = abs(math.cos(2 * t)) ** 0.35
            o = outline(t)
            for j in range(1, NS + 1):
                s = j / NS
                h = H * (1 - s) ** 1.55 * (0.42 + 0.58 * ridge)
                v = o * s; v.y = -side * h
                verts.append(v)
        for i in range(NT):
            i2 = (i + 1) % NT
            a = lambda ii, jj: base + 1 + ii * NS + (jj - 1)
            f = (base, a(i, 1), a(i2, 1)); faces.append(f if side < 0 else f[::-1])
            for j in range(1, NS):
                q = (a(i, j), a(i, j + 1), a(i2, j + 1), a(i2, j)); faces.append(q if side < 0 else q[::-1])
    o = mesh_obj('star', verts, faces, chrome('star', rough=0.04))
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bm.to_mesh(o.data); bm.free()
    o.rotation_euler = (math.radians(10), math.radians(-7), math.radians(-14))
    bpy.context.view_layer.update()
    if ANIM == 'spin': return spin(o)
    frame_and_render([o])

def spin(o):
    """the star turning about its own long axis (through its two long points), half a turn in even steps: from behind it is
    the same star, so the half turn loops. The pose (tipped, turned, leaning) is kept as a parent, the turn is the star's own."""
    n = NFRAMES or 90                                   # (2 degrees apart: the page blends neighbours, and 90 keep the pack near 1.5 MB)
    pose = bpy.data.objects.new('pose', None); sc.collection.objects.link(pose)
    pose.rotation_euler = o.rotation_euler.copy(); o.rotation_euler = (0, 0, 0); o.parent = pose
    def at(deg): return lambda: setattr(o, 'rotation_euler', (0, 0, math.radians(deg)))
    angles = [180.0 * k / n for k in range(n)]
    frame_camera([o], poses=[at(a) for a in range(0, 180, 10)])
    run_frames([at(a) for a in angles], {'angles': angles, 'turn': 180})

# ═════════════════════ the thorny vine ═════════════════════
def thorns():
    mp.inputs['Rotation'].default_value = (0, 0, math.radians(260))
    camera(dist=10, lens=90)
    light('key', (-3, -5, 5), (4, 1.6), (1, 1, 1), 1900)
    light('lilac', (-6, -1, 0), (0.9, 6), (0.72, 0.6, 1.0), 1500)
    light('green', (5.5, -2.5, -2), (0.7, 5), (0.72, 1.0, 0.2), 1100)
    light('rim', (2, 4, 3), (3, 0.5), (1, 1, 1), 900)
    # one stem, thick in the middle and drawn to a needle at both ends, rising from low left, round in a loop that crosses
    # itself, and off to a point on the right; it rises and falls in depth so it passes over itself
    n = 900; pts = []
    for i in range(n):
        u = i / (n - 1); t = -0.35 + 1.9 * math.pi * u * 1.08
        x = 1.15 * math.sin(t) + 1.25 * (u - .5) * 1.6
        z = 0.95 * math.cos(t) * (0.75 + 0.25 * u) - 0.35 + 0.5 * u
        y = 0.28 * math.sin(2 * t + 0.6)
        pts.append(Vector((x, y, z)))
    r0 = 0.055
    rad = lambda u: max(0.0, math.sin(math.pi * u)) ** 0.55
    parts = [tube(pts, r0, ring=18, taper=rad)]
    # rose thorns: a wide base on the stem, hooked back along it, alternately to either side and now and then toward us
    k = 0
    for i in range(40, n - 40, 34):
        u = i / (n - 1); rr = r0 * rad(u)
        if rr < 0.022: continue
        t = (pts[i + 1] - pts[i - 1]).normalized()
        side = t.cross(Vector((0, 1, 0))).normalized()
        if side.length < .5: side = Vector((1, 0, 0))
        up = t.cross(side).normalized()
        s = 1 if k % 2 else -1
        out = (side * s * (0.9 if k % 3 else 0.35) + up * (0.0 if k % 3 else 0.85 * s) - t * 0.35).normalized()
        ln = rr * rng.uniform(3.2, 5.2)
        parts.append(thorn(pts[i] - t * rr * 0.2, out, -t * rng.uniform(.35, .6), ln, rr * 0.95, ring=14, seg=16))
        k += 1
    V, F = join(parts)
    o = mesh_obj('thorns', V, F, chrome('thorns', rough=0.05))
    o.rotation_euler = (math.radians(4), math.radians(-6), math.radians(-8))
    bpy.context.view_layer.update()
    if ANIM == 'twirl': return twirl(o, pts)
    frame_and_render([o])

def twirl(o, path):
    """the vine turning in the picture's plane, about the middle of its loop, its reflections staying with the lights.
    Turning the vine by an angle under a still studio looks exactly like turning the studio the other way about the camera's
    axis and then turning the whole picture: so the camera is aimed at the middle of the loop, the vine stays put, and the studio
    (the HDRI and the four lights) is turned about that axis in even steps through a whole turn. The page turns frame k back by
    its own angle about the point where the axis meets the picture (meta.json: centre), and blends the two nearest frames, so
    the vine turns smoothly and only the reflections step (by a few degrees, each blended into the next)."""
    from bpy_extras.object_utils import world_to_camera_view
    n = NFRAMES or 36                                   # (10 degrees apart: blended, the step from one to the next doesn't show)
    mw = o.matrix_world
    P = [mw @ p for p in path]
    # the loop: the stretch of the vine between where it crosses itself (seen from the camera, it lies in x and z)
    best = (9e9, 0, 0)
    for i in range(0, len(P), 3):
        for j in range(i + 120, len(P), 3):
            d = (P[i].x - P[j].x) ** 2 + (P[i].z - P[j].z) ** 2
            if d < best[0]: best = (d, i, j)
    _, i0, j0 = best
    centre = sum(P[i0:j0], Vector()) / (j0 - i0)
    cam = sc.camera
    cam.rotation_euler = (centre - cam.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.view_layer.update()
    frame_camera([o])
    # every light on one rig about the camera, turned about the camera's own axis (its local z, toward us)
    rig = bpy.data.objects.new('studio', None); sc.collection.objects.link(rig)
    rig.matrix_world = cam.matrix_world.copy()
    bpy.context.view_layer.update()
    for L in [x for x in sc.objects if x.type == 'LIGHT']:
        w = L.matrix_world.copy(); L.parent = rig; L.matrix_parent_inverse = rig.matrix_world.inverted(); L.matrix_world = w
    axis = (cam.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
    R0 = Euler(tuple(mp.inputs['Rotation'].default_value), 'XYZ').to_matrix()
    base = rig.matrix_world.copy()
    def at(deg):
        def f():
            Q = Matrix.Rotation(math.radians(deg), 3, axis)
            rig.matrix_world = base @ Matrix.Rotation(math.radians(deg), 4, 'Z')
            mp.inputs['Rotation'].default_value = (R0 @ Q.inverted()).to_euler('XYZ')
        return f
    c = world_to_camera_view(sc, cam, centre)
    angles = [360.0 * k / n for k in range(n)]
    run_frames([at(a) for a in angles], {'angles': angles, 'turn': 360, 'centre': [c.x * SIZE, (1 - c.y) * SIZE],
                                          'sense': 'studio turned anticlockwise (as seen) by angle; show the frame turned clockwise by it'})

if ANIM and ANIM != {'heart': 'beat', 'chain': 'swing', 'star': 'spin', 'thorns': 'twirl'}.get(OBJ): sys.exit('no such scene: ' + SCENE)
{'heart': heart, 'chain': chain, 'star': star, 'thorns': thorns}[OBJ]()
