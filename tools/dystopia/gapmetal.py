"""Dystopia, Home round 3: the little metal that shows, rendered in a separate, headless Blender.

  strip  what lies at the bottom of the seams where they open a few pixels: a steel bed with cross ribs, a sheathed cable
         and a fine wire, seen from straight above. 2800 x 64 px, which is twice the size it is used at (1 Blender unit is
         10 px of the photo), so seams.py can take it down to size.
  rivet  one small domed rivet on its washer, transparent round it: 64 x 64 px, the head 16 px across at the photo's size.
Both are lit by one large soft area light up and to the left, like the photo's window, in an otherwise dark room.

usage: "C:/Program Files/Blender Foundation/Blender 4.2/blender.exe" -b --factory-startup -P tools/dystopia/gapmetal.py -- <strip|rivet> <out.png> [samples]
Writes a 16-bit PNG (sRGB, the Standard view transform). The owner's own running Blender is never used."""
import sys, math
import bpy

argv = sys.argv[sys.argv.index('--') + 1:]
MODE, OUT = argv[0], argv[1]
SAMPLES = int(argv[2]) if len(argv) > 2 else 96

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'Standard'
sc.view_settings.look = 'None'
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_depth = '16'
sc.render.image_settings.color_mode = 'RGBA'
sc.render.film_transparent = (MODE == 'rivet')

world = bpy.data.worlds.new('dark'); sc.world = world
world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.006, 0.006, 0.007, 1)


def metal(name, col, rough, bump=0.0, scale=60.0, aniso=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Metallic'].default_value = 1.0 if aniso >= 0 else 0.0
    b.inputs['Roughness'].default_value = rough
    if 'Anisotropic' in b.inputs:
        b.inputs['Anisotropic'].default_value = max(aniso, 0)
    if bump:
        tex = nt.nodes.new('ShaderNodeTexNoise'); tex.inputs['Scale'].default_value = scale
        tex.inputs['Detail'].default_value = 8
        bm = nt.nodes.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = bump
        nt.links.new(tex.outputs['Fac'], bm.inputs['Height']); nt.links.new(bm.outputs['Normal'], b.inputs['Normal'])
    return m


def rubber(name, col, rough):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Metallic'].default_value = 0.0
    b.inputs['Roughness'].default_value = rough
    return m


def put(obj, mat):
    obj.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return obj


# the light: one large soft source up and to the left, angled down at the work
ld = bpy.data.lights.new('key', 'AREA'); ld.shape = 'RECTANGLE'; ld.size = 40; ld.size_y = 30; ld.energy = 4.5e4
lo = bpy.data.objects.new('key', ld); sc.collection.objects.link(lo)
lo.location = (-55, 40, 45)
lo.rotation_euler = lo.location.to_track_quat('Z', 'Y').to_euler()   # its -Z looks back at the work

cam = bpy.data.cameras.new('cam'); cam.type = 'ORTHO'
co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co); sc.camera = co
co.location = (0, 0, 20); co.rotation_euler = (0, 0, 0)

steel = metal('steel', (0.50, 0.51, 0.53), 0.38, bump=0.15, scale=90)
bright = metal('bright', (0.62, 0.62, 0.63), 0.22)
dark = rubber('sheath', (0.025, 0.026, 0.028), 0.55)

if MODE == 'strip':
    L = 140.0
    sc.render.resolution_x, sc.render.resolution_y = 2800, 64
    cam.ortho_scale = L
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, -1.2)); bed = bpy.context.object
    bed.scale = (L + 4, 6, 1); put(bed, steel)
    x = -L / 2
    k = 0
    while x < L / 2:                                       # cross ribs, not quite even
        w = 0.5 + 0.25 * ((k * 7) % 3)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 0, -1.05)); r = bpy.context.object
        r.scale = (w, 6, 0.35); put(r, steel)
        bev = r.modifiers.new('b', 'BEVEL'); bev.width = 0.08; bev.segments = 3
        x += 2.6 + 0.9 * math.sin(k * 1.7) ** 2; k += 1
    bpy.ops.mesh.primitive_cylinder_add(radius=0.42, depth=L + 4, location=(0, 0.55, -0.55), rotation=(0, math.pi / 2, 0))
    put(bpy.context.object, dark)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.13, depth=L + 4, location=(0, -0.75, -0.75), rotation=(0, math.pi / 2, 0))
    put(bpy.context.object, bright)
elif MODE == 'rivet':
    sc.render.resolution_x, sc.render.resolution_y = 64, 64
    cam.ortho_scale = 3.2
    bpy.ops.mesh.primitive_cylinder_add(radius=1.0, depth=0.12, location=(0, 0, 0.0), vertices=64)
    put(bpy.context.object, metal('washer', (0.40, 0.40, 0.42), 0.55, bump=0.1, scale=40))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.78, location=(0, 0, 0.06), segments=64, ring_count=32)
    h = bpy.context.object; h.scale = (1, 1, 0.30); put(h, metal('head', (0.50, 0.50, 0.51), 0.46, bump=0.12, scale=50))
else:
    raise SystemExit('mode: strip or rivet')

sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print('done', MODE, OUT)
