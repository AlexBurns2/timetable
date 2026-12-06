"""Dystopia, Home round 5: take the realistic head out of Blender Studio's "Human Base Meshes" bundle (CC0) as plain arrays.

  "C:/Program Files/Blender Foundation/Blender 4.2/blender.exe" -b --factory-startup --disable-autoexec -P tools/dystopia/head5.py -- <bundle.blend> <out.npz>

The bundle is opened only as a library: the head (GEO-head_animation_realistic) and its two eyeballs (the sclera objects)
are appended by name, their modifiers applied, and their vertices and triangles written out in head coordinates: mm,
x towards the head's left, y up, z out of the face (Blender's -y). Nothing else in the file is used; its scripts never run."""
import sys
import bpy
import numpy as np

argv = sys.argv[sys.argv.index('--') + 1:]
LIB, OUT = argv[0], argv[1]
NAMES = ['GEO-head_animation_realistic', 'GEO-head_animation_realistic.sclera.L', 'GEO-head_animation_realistic.sclera.R']

bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(LIB, link=False) as (src, dst):
    dst.objects = [n for n in NAMES if n in src.objects]
dg = bpy.context.evaluated_depsgraph_get()
out = {}
for ob in dst.objects:
    bpy.context.scene.collection.objects.link(ob)
dg.update()
for ob in dst.objects:
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    v = np.array([ev.matrix_world @ p.co for p in me.vertices], np.float64)
    tri = np.array([t.vertices[:] for t in me.loop_triangles], np.int32)
    v = np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1) * 1000.0           # Blender metres -> head mm
    key = {'GEO-head_animation_realistic': 'head'}.get(ob.name, 'eye_' + ob.name[-1])
    out[key + '_v'] = v; out[key + '_f'] = tri
    print(key, ob.name, len(v), 'verts', len(tri), 'tris', 'bbox', np.round(v.min(0), 1), np.round(v.max(0), 1))
    ev.to_mesh_clear()
np.savez(OUT, **out)
print('written', OUT)
