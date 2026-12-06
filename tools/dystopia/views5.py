"""Dystopia, Home round 5: clay views of a head, for picking and checking landmarks and for judging a fit.

  "C:/Program Files/Blender Foundation/Blender 4.2/blender.exe" -b --factory-startup -P tools/dystopia/views5.py -- \\
      <mesh.npz> <vertex key> <face key> <out prefix> [views] [markers.npz]

The mesh is taken as it is in head coordinates (mm, x her left, y up, z out of the face). Each view is orthographic,
5 px per mm, 1200 x 1400, centred on the head's middle (writes <out prefix>-<view>.png and <out prefix>-views.json with
the centre, so pixels map back to mm). Views: front, threeq (45 degrees to her left side), side (her left side), below
(from 35 degrees under the chin). With markers.npz (an array 'p' of points), each point gets a small red ball."""
import sys, os, json, math
import bpy
import numpy as np
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:]
MESH, VK, FK, OUTP = argv[:4]
VIEWS = argv[4].split(',') if len(argv) > 4 else ['front', 'threeq', 'side']
MARK = argv[5] if len(argv) > 5 else None
PX_MM = 5.0
RES = (1200, 1400)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'SINGLE'
sc.display.shading.single_color = (0.75, 0.72, 0.68)
sc.display.shading.show_cavity = True; sc.display.shading.cavity_type = 'WORLD'
sc.render.resolution_x, sc.render.resolution_y = RES
sc.render.film_transparent = False
sc.view_settings.view_transform = 'Standard'
d = np.load(MESH)
V, F = d[VK], d[FK]
me = bpy.data.meshes.new('head'); me.from_pydata([tuple(map(float, p)) for p in V], [], [tuple(map(int, f)) for f in F])
me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.update()
ob = bpy.data.objects.new('head', me); sc.collection.objects.link(ob)
lo, hi = V.min(0), V.max(0)
C = (lo + hi) / 2
if MARK:
    mat = bpy.data.materials.new('red'); mat.diffuse_color = (1, 0, 0, 1)
    sc.display.shading.color_type = 'MATERIAL'
    hm = bpy.data.materials.new('clay'); hm.diffuse_color = (0.75, 0.72, 0.68, 1); ob.data.materials.append(hm)
    for i, p in enumerate(np.load(MARK)['p']):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1.1, location=tuple(map(float, p)), segments=12, ring_count=8)
        bpy.context.object.data.materials.append(mat)
cam = bpy.data.cameras.new('cam'); cam.type = 'ORTHO'; cam.ortho_scale = RES[1] / PX_MM; cam.clip_end = 5000
co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co); sc.camera = co
DIRS = {'front': (0, 0, 1), 'threeq': (math.sin(math.radians(45)), 0, math.cos(math.radians(45))), 'side': (1, 0, 0),
        'below': (0, -math.sin(math.radians(35)), math.cos(math.radians(35)))}
SHIFT = {'threeq': (0, 0, 40), 'side': (0, 0, 75)}
info = {'centre': C.tolist(), 'px_mm': PX_MM, 'res': RES, 'shift': SHIFT}
for v in VIEWS:
    dv = Vector(DIRS[v]).normalized()
    co.location = Vector(C) + dv * 1000 + Vector(SHIFT.get(v, (0, 0, 0)))     # side views: the face nearer the middle
    up = Vector((0, 1, 0)); up = (up - dv * up.dot(dv)).normalized(); xr = up.cross(dv)     # head y stays up
    co.rotation_euler = Matrix((xr, up, dv)).transposed().to_euler()
    sc.render.filepath = os.path.abspath('%s-%s.png' % (OUTP, v))
    bpy.ops.render.render(write_still=True)
with open(OUTP + '-views.json', 'w') as fh: json.dump(info, fh)
print('views written', OUTP)
