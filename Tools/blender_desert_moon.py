"""Blender script: SM_DS_MoonCraters (chapter 3) - the low-poly crater patches of the user's picture: irregular faceted
blue-grey shapes laid on the moon's face. A flat set of polygons in XZ inside a 1 m radius disc, facing +Y (the
camera); the level scales it to the moon (Tools/ch3_desert.py). One slot "Crater". Original art.
Run: blender -b -P Tools/blender_desert_moon.py"""
import math
import os
import random

import bmesh
import bpy

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Saved", "Desert")
os.makedirs(OUT, exist_ok=True)
rng = random.Random(404)

# (centre x, centre z, radius, corners) - a big mare upper left, a band across the middle, smaller craters
PATCHES = [(-0.35, 0.28, 0.34, 7), (0.18, 0.42, 0.2, 6), (0.32, 0.05, 0.26, 7), (-0.1, -0.05, 0.2, 6),
           (-0.45, -0.3, 0.17, 5), (0.05, -0.45, 0.22, 6), (0.5, -0.38, 0.12, 5), (-0.62, 0.0, 0.1, 5),
           (0.62, 0.32, 0.09, 5), (-0.15, 0.62, 0.1, 5), (0.25, -0.18, 0.08, 5),
           # the picture's dense cluster across the upper left and the middle: many small facets
           (-0.55, 0.45, 0.13, 5), (-0.2, 0.35, 0.15, 6), (0.0, 0.2, 0.14, 5), (-0.3, 0.05, 0.16, 6), (0.45, 0.25, 0.14, 5),
           (-0.6, 0.2, 0.12, 5), (0.15, 0.0, 0.12, 5), (-0.25, -0.25, 0.13, 5), (0.4, 0.5, 0.1, 5), (-0.05, 0.45, 0.1, 5)]
PATCHES = [(cx, cz, r * 1.2, n) for cx, cz, r, n in PATCHES]

bm = bmesh.new()
for pi, (cx, cz, r, n) in enumerate(PATCHES):
    ring = []
    yy = 0.002 * (pi % 3)                              # shades layered a little in front of each other
    a0 = rng.uniform(0, math.pi)
    for i in range(n):
        a = a0 + 2 * math.pi * i / n + rng.uniform(-0.25, 0.25)
        rr = r * rng.uniform(0.7, 1.15)
        x, z = cx + math.cos(a) * rr, cz + math.sin(a) * rr
        d = math.hypot(x, z)
        if d > 0.93:                                     # keep inside the moon's disc
            x, z = x * 0.93 / d, z * 0.93 / d
        ring.append(bm.verts.new((x, yy, z)))
    f = bm.faces.new(ring)
    f.material_index = pi % 2
    # a back copy (own vertices, 1 mm behind), so the patch shows from either side whatever the axis conversion
    fb = bm.faces.new([bm.verts.new((v.co.x, yy - 0.001, v.co.z)) for v in reversed(ring)])
    fb.material_index = pi % 2
bmesh.ops.triangulate(bm, faces=list(bm.faces))
bm.normal_update()
bpy.ops.wm.read_factory_settings(use_empty=True)
me = bpy.data.meshes.new("SM_DS_MoonCraters")
bm.to_mesh(me)
bm.free()
me.materials.append(bpy.data.materials.new("Crater"))
me.materials.append(bpy.data.materials.new("Crater2"))
ob = bpy.data.objects.new("SM_DS_MoonCraters", me)
bpy.context.scene.collection.objects.link(ob)
bpy.context.view_layer.objects.active = ob
ob.select_set(True)
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, "SM_DS_MoonCraters.fbx"), use_selection=True,
                         apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False,
                         bake_space_transform=True, axis_forward="-Y", axis_up="Z")
print("EXPORTED SM_DS_MoonCraters", len(me.polygons), "faces", [round(v, 2) for v in ob.dimensions])
