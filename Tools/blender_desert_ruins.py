"""Blender script: THE SILENT SANDS ruins kit (chapter 3, after Docs/LookRef/ch3_ref_desert.webp) - original faceted
low-poly pieces, light baked into per-face vertex colours like Tools/blender_desert.py (drawn by M_LPFacet).

  SM_DS_ArchRow   an aqueduct stretch: 3 arches, 15 m long, 1.6 m thick, 8 m high, the top broken
  SM_DS_ArchBig   one tall arch gate: 7 m wide, 11 m high, one pier broken lower
  SM_DS_Pillar    a broken column of offset drums, 6 m, jagged top
  SM_DS_Banner    a leaning pole (slot Wood) with a tattered streaming cloth (slot Cloth)
  SM_DS_Cloud     a flat faceted cloud, 20 x 6 m (stands in XZ, faces +Y = the camera)
  SM_DS_Grass     a spiky desert grass tuft, 0.9 m
  SM_DS_Stake     a weathered leaning post, 3 m

Metres, +X along the level, +Y toward the game camera, z = 0 at the base. Exports FBX to Saved/Desert/.
Run: blender -b -P Tools/blender_desert_ruins.py"""
import math
import os
import random

import bmesh
import bpy
from mathutils import Vector as V, Matrix

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Saved", "Desert")
os.makedirs(OUT, exist_ok=True)
LIGHT = V((0.55, 0.25, 0.8)).normalized()   # v5: the moon from the UPPER RIGHT and behind. Blender +Y imports as Unreal -Y (tested with Saved/blender_lightprobe.py), so +0.25 here is light from behind the scene, not from the camera
DONE = []


def export(name, bm, slots=("Stone",), seed=1):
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


def block(bm, c, s, rng, jit=0.06, rot=0.0, mat=0):
    """a rough stone block: centre c, size s, corners jittered (hand-cut), optional yaw"""
    r = bmesh.ops.create_cube(bm, size=1.0)
    vs = r["verts"]
    m = Matrix.Rotation(rot, 3, 'Z')
    for v in vs:
        p = V((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2]))
        p += V((rng.uniform(-jit, jit), rng.uniform(-jit, jit), rng.uniform(-jit, jit)))
        v.co = m @ p + V(c)
    # v5: a small bevel on every stone so its edges catch the moonlight (one segment: few extra faces)
    edges = list({e for v in vs for e in v.link_edges})
    bev = bmesh.ops.bevel(bm, geom=edges + list(vs), offset=min(0.06, 0.12 * min(s)), segments=1, affect='EDGES', profile=0.5)
    faces = {f for v in vs if v.is_valid for f in v.link_faces} | set(bev.get('faces', []))
    for e in bev.get('edges', []):
        faces |= set(e.link_faces)
    for f in faces:
        f.material_index = mat


def arch_ring(bm, cx, spring, r_in, r_out, depth, rng, n=7, skip=()):
    """voussoir stones around a half circle (centre cx, springing height `spring`)"""
    for i in range(n):
        if i in skip:
            continue
        a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
        ring = []
        for a, r in ((a0, r_in), (a1, r_in), (a1, r_out), (a0, r_out)):
            ring.append((cx + math.cos(a) * r, spring + math.sin(a) * r))
        vs = []
        for y in (-depth / 2, depth / 2):
            for (x, z) in ring:
                vs.append(bm.verts.new((x + rng.uniform(-0.04, 0.04), y, z + rng.uniform(-0.04, 0.04))))
        b, t = vs[:4], vs[4:]
        bm.faces.new(list(reversed(b)))
        bm.faces.new(t)
        for k in range(4):
            bm.faces.new((b[k], b[(k + 1) % 4], t[(k + 1) % 4], t[k]))


# ---------------------------------------------------------------- the aqueduct stretch
def arch_row():
    rng = random.Random(71)
    bm = bmesh.new()
    D = 1.6
    span, pier = 3.4, 1.5
    x = -7.5
    piers = []
    for k in range(4):
        piers.append(x + pier / 2)
        x += pier + span
    tops = (8.0, 7.6, 6.2, 4.4)                      # broken toward the right end
    for k, px in enumerate(piers):
        h = 4.2 if k == 3 else 4.6
        z = 0.0
        while z < h - 0.05:                           # coursed blocks
            bh = min(rng.uniform(0.8, 1.2), h - z)
            block(bm, (px + rng.uniform(-0.05, 0.05), 0, z + bh / 2), (pier, D, bh), rng)
            z += bh
        block(bm, (px, 0, z + 0.15), (pier + 0.3, D + 0.2, 0.3), rng)   # impost
    for k in range(3):
        cx = piers[k] + pier / 2 + span / 2
        skip = (5, 6) if k == 2 else ()
        arch_ring(bm, cx, 4.9, span / 2, span / 2 + 0.7, D, rng, 7, skip)
        # spandrel + upper wall up to the broken top
        top = tops[k + 1] if k == 2 else tops[k]
        for (sx, w) in ((cx - span / 2 - 0.35, 1.1), (cx + span / 2 + 0.35, 1.1)):
            if k == 2 and sx > cx:
                continue
            block(bm, (sx, 0, 5.0 + (top - 5.0) / 2), (w, D, top - 5.0), rng)
        if k < 2 or True:
            zt = 4.9 + span / 2 + 0.7
            if top > zt + 0.2:
                block(bm, (cx - (0.6 if k == 2 else 0), 0, zt + (top - zt) / 2), (span * (0.6 if k == 2 else 1.0), D, top - zt), rng)
        if k < 2:
            block(bm, (cx, 0, top + 0.2), (span + 2.2, D + 0.3, 0.4), rng)   # cornice
    # fallen stones at the foot
    for i in range(5):
        block(bm, (rng.uniform(3, 9), rng.uniform(-1.5, 1.5), 0.3), (rng.uniform(0.6, 1.1), rng.uniform(0.5, 0.9), 0.6), rng,
              0.08, rng.uniform(0, 3))
    export("SM_DS_ArchRow", bm, ("Stone",), 71)


def arch_big():
    rng = random.Random(81)
    bm = bmesh.new()
    D, pier, span = 2.0, 1.8, 3.6
    for k, (px, h) in enumerate(((-span / 2 - pier / 2, 7.0), (span / 2 + pier / 2, 7.0))):
        z = 0.0
        while z < h - 0.05:
            bh = min(rng.uniform(0.9, 1.4), h - z)
            block(bm, (px + rng.uniform(-0.06, 0.06), 0, z + bh / 2), (pier, D, bh), rng)
            z += bh
    arch_ring(bm, 0.0, 7.0, span / 2, span / 2 + 0.9, D, rng, 7)
    # the attic above, the right side broken off
    block(bm, (-1.4, 0, 10.0), (4.6, D, 1.2), rng)
    block(bm, (1.6, 0, 9.7), (1.6, D, 0.7), rng)
    block(bm, (-0.8, 0, 10.9), (6.4, D + 0.3, 0.5), rng, rot=0.02)
    block(bm, (-span / 2 - pier / 2, 0, 11.4), (1.7, D * 0.8, 0.6), rng)
    export("SM_DS_ArchBig", bm, ("Stone",), 81)


def pillar():
    rng = random.Random(91)
    bm = bmesh.new()
    block(bm, (0, 0, 0.3), (2.0, 2.0, 0.6), rng)
    z = 0.6
    for i in range(5):
        h = rng.uniform(0.9, 1.2)
        block(bm, (rng.uniform(-0.08, 0.08), rng.uniform(-0.08, 0.08), z + h / 2), (1.4, 1.4, h), rng, 0.07, rng.uniform(-0.1, 0.1))
        z += h
    # jagged broken top: two shards
    block(bm, (-0.3, 0, z + 0.4), (0.8, 1.3, 0.8), rng, 0.15, 0.2)
    block(bm, (0.35, 0.1, z + 0.2), (0.6, 1.0, 0.4), rng, 0.12)
    export("SM_DS_Pillar", bm, ("Stone",), 91)


def banner():
    rng = random.Random(101)
    bm = bmesh.new()
    block(bm, (0, 0, 2.6), (0.12, 0.12, 5.2), rng, 0.01, mat=0)
    block(bm, (0.45, 0, 5.05), (0.9, 0.08, 0.08), rng, 0.01, mat=0)
    # the cloth: strips from the pole streaming in +X, ragged ends, a little wave
    strips = 4
    top, bot = 5.0, 3.6
    for s in range(strips):
        z0 = top - (top - bot) * s / strips
        z1 = top - (top - bot) * (s + 1) / strips
        ln = rng.uniform(2.2, 3.2) - s * 0.25
        pts = 5
        prev = None
        for i in range(pts + 1):
            u = i / pts
            x = 0.08 + u * ln
            dz = -0.55 * u * u + 0.12 * math.sin(u * 7 + s)
            y = 0.18 * math.sin(u * 5 + s * 1.3)
            w = (1.0 - 0.75 * u)
            zc = (z0 + z1) / 2 + dz
            hh = (z0 - z1) / 2 * w
            a = bm.verts.new((x, y, zc + hh))
            b = bm.verts.new((x + (0.25 if i == pts else 0), y, zc - hh))
            a2 = bm.verts.new((x, y - 0.01, zc + hh))          # the back side has its own verts
            b2 = bm.verts.new((x + (0.25 if i == pts else 0), y - 0.01, zc - hh))
            if prev:
                f = bm.faces.new((prev[0], prev[1], b, a))
                f.material_index = 1
                f2 = bm.faces.new((a2, b2, prev[3], prev[2]))
                f2.material_index = 1
            prev = (a, b, a2, b2)
    export("SM_DS_Banner", bm, ("Wood", "Cloth"), 101)


def cloud():
    rng = random.Random(111)
    bm = bmesh.new()
    for i in range(6):
        cx = -8 + i * 3.2 + rng.uniform(-0.6, 0.6)
        r = 2.0 + 1.6 * math.sin(math.pi * (i + 0.5) / 6) + rng.uniform(-0.3, 0.3)
        res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
        for v in res["verts"]:
            p = v.co.copy()
            z = max(p.z, -0.15)                        # flat bottom
            v.co = V((cx + p.x * r * 1.3, p.y * r * 0.35, r * 0.9 + z * r * 0.75)) + V((rng.uniform(-0.15, 0.15),) * 3)
    export("SM_DS_Cloud", bm, ("Cloud",), 111)


def grass():
    rng = random.Random(121)
    bm = bmesh.new()
    for i in range(9):
        a = rng.uniform(0, 2 * math.pi)
        lean = rng.uniform(0.15, 0.5)
        h = rng.uniform(0.5, 0.95)
        w = rng.uniform(0.035, 0.06)
        base = V((math.cos(a) * 0.05, math.sin(a) * 0.05, 0))
        tip = base + V((math.cos(a) * lean, math.sin(a) * lean, h))
        side = V((-math.sin(a), math.cos(a), 0)) * w
        v1, v2, v3 = bm.verts.new(base - side), bm.verts.new(base + side), bm.verts.new(tip)
        bm.faces.new((v1, v2, v3))
        u1, u2, u3 = bm.verts.new(base - side), bm.verts.new(base + side), bm.verts.new(tip)
        bm.faces.new((u3, u2, u1))
    export("SM_DS_Grass", bm, ("Grass",), 121)


def stake():
    rng = random.Random(131)
    bm = bmesh.new()
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=0.14, radius2=0.08, depth=3.0)
    for v in res["verts"]:
        v.co.z += 1.5
        v.co.x += v.co.z * 0.12 + rng.uniform(-0.02, 0.02)
    export("SM_DS_Stake", bm, ("Wood",), 131)


arch_row()
arch_big()
pillar()
banner()
cloud()
grass()
stake()
print("DESERT RUINS", DONE)
