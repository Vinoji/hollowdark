"""Blender script: THE SILENT SANDS sky and horizon pieces (chapter 3) - original faceted low-poly, light baked into
per-face vertex colours like Tools/blender_desert.py (drawn by M_LPFacet).

  SM_DS_CloudWideA/B/C  wide, irregular flat clouds (40-60 m long, 6-11 m tall, 3 m thick): bumpy uneven tops, a flat
                        underside, long thin tails - faceted fronts (interior points pushed in and out) so they catch
                        the moon in planes. Stand in XZ, face +Y (the camera)
  SM_DS_Mountains       a distant mountain range: 300 m long, 40 m deep, up to 45 m high, jagged peaks and saddles

Metres, +X along the level, +Y toward the game camera, z = 0 at the base. Exports FBX to Saved/Desert/.
Run: blender -b -P Tools/blender_desert_sky.py"""
import math
import os
import random

import bmesh
import bpy
from mathutils import Vector as V

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Saved", "Desert")
os.makedirs(OUT, exist_ok=True)
LIGHT = V((0.55, 0.25, 0.8)).normalized()   # v5: the moon from the UPPER RIGHT and behind. Blender +Y imports as Unreal -Y (tested with Saved/blender_lightprobe.py), so +0.25 here is light from behind the scene, not from the camera
DONE = []


def export(name, bm, slots, seed=1):
    rng = random.Random(seed)
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    bm.normal_update()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for s in slots:
        me.materials.append(bpy.data.materials.new(s))
    ca = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
    for p in me.polygons:
        p.use_smooth = False
        n = p.normal
        col = (n.dot(LIGHT) * 0.5 + 0.5, n.z * 0.5 + 0.5, rng.random(), 1.0)
        for li in p.loop_indices:
            ca.data[li].color = col
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, name + ".fbx"), use_selection=True,
                             apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False,
                             colors_type="LINEAR", bake_space_transform=True, axis_forward="-Y", axis_up="Z")
    DONE.append(name)
    print("EXPORTED", name, len(me.polygons), "faces", [round(v, 2) for v in ob.dimensions])


def cloud(name, seed, length, height, bumps):
    """an outline in XZ (uneven bumpy top, flat slightly wavy bottom, thin tapering tails), triangulated, the inside
    points pushed forward / back so the front is faceted, then given a back face (3 m thick)"""
    rng = random.Random(seed)
    tops = []
    for _ in range(bumps):
        tops.append((rng.uniform(-0.38, 0.38), rng.uniform(0.35, 1.0), rng.uniform(0.07, 0.16)))
    tops.append((0.0, 1.0, 0.15))

    def top_z(u):                                         # u -0.5 .. 0.5
        h = max(b * math.exp(-((u - c) / w) ** 2) for c, b, w in tops)
        tail = max(0.0, 1.0 - (abs(u) / 0.5) ** 3)        # long thin tails at both ends
        return height * (0.12 + 0.88 * h) * tail

    n_top = 44
    pts = []
    for i in range(n_top + 1):
        u = -0.5 + i / n_top
        pts.append((u * length, top_z(u) + rng.uniform(-0.15, 0.15) * height * 0.05))
    for i in range(1, 12):                                # the underside, right to left, flat with a slight wave
        u = 0.5 - i / 12
        pts.append((u * length * 0.97, -0.05 * height * math.sin(u * 9.0 + seed) - 0.02 * height))
    bm = bmesh.new()
    front = [bm.verts.new((x, 1.5, z)) for x, z in pts]
    edges = [bm.edges.new((front[i], front[(i + 1) % len(front)])) for i in range(len(front))]
    res = bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=edges)
    ff = [f for f in res["geom"] if isinstance(f, bmesh.types.BMFace)]
    # more inner points, so the facets are smaller than the whole cloud
    poked = bmesh.ops.poke(bm, faces=ff)["verts"]
    for v in poked:
        if True:
            v.co.y = 1.5 + rng.uniform(0.2, 1.4)          # bulge toward the camera, unevenly
            v.co.z += rng.uniform(-0.25, 0.25)
    for f in bm.faces:
        if f.normal.y < 0:
            f.normal_flip()
    bm.normal_update()
    # the back: a flat copy pushed back, joined round the outline
    back = [bm.verts.new((v.co.x, -1.5, v.co.z)) for v in front]
    for i in range(len(front)):
        j = (i + 1) % len(front)
        bm.faces.new((front[j], front[i], back[i], back[j]))
    bm.faces.new(list(reversed(back)))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    export(name, bm, ("Cloud",), seed)


cloud("SM_DS_CloudWideA", 201, 58.0, 9.0, 6)
cloud("SM_DS_CloudWideB", 202, 44.0, 7.0, 5)
cloud("SM_DS_CloudWideC", 203, 36.0, 11.0, 4)


# ---------------------------------------------------------------- the distant mountain range
def mountains():
    rng = random.Random(301)
    sx, sy, nx, ny = 300.0, 40.0, 40, 6
    peaks = [(rng.uniform(0.04, 0.96), rng.uniform(0.35, 1.0), rng.uniform(0.025, 0.07)) for _ in range(11)]
    bm = bmesh.new()
    vs = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            u, v = i / nx, j / ny
            x = (u - 0.5) * sx + (rng.uniform(-0.3, 0.3) * sx / nx if 0 < i < nx else 0.0)
            y = (v - 0.5) * sy
            ridge = max(b * max(0.0, 1.0 - abs(u - c) / w) ** 1.1 for c, b, w in peaks)   # sharp, triangular peaks
            base = 0.18 + 0.1 * math.sin(u * 23.0)
            prof = math.sin(math.pi * v) ** 0.8
            z = 45.0 * max(base, ridge) * prof + rng.uniform(-0.8, 0.8)
            if j in (0, ny) or i in (0, nx):
                z = -2.0
            row.append(bm.verts.new((x, y, z)))
        vs.append(row)
    for j in range(ny):
        for i in range(nx):
            a, b, c, d = vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]
            if (i + j) % 2:
                bm.faces.new((a, b, c)); bm.faces.new((a, c, d))
            else:
                bm.faces.new((a, b, d)); bm.faces.new((b, c, d))
    export("SM_DS_Mountains", bm, ("Mountain",), 301)


mountains()
print("DESERT SKY", DONE)
