"""Blender script: chapter 3 DAY background kit (user's art notes 2026-11-28, Docs/LookRef/ch3_ref_day.webp) - original
low-poly pieces, light baked into per-face vertex colours like Tools/blender_desert_ruins.py (drawn by M_LPFacet).

  SM_DS_Walker   a giant abandoned walker machine: faceted sphere body on six jointed legs, cyan glow joints (~17 m)
  SM_DS_Ring     a vast broken megastructure arc (half ring, 60 m across) for the far sky layer
  SM_DS_Mesa     a flat-topped desert butte with stepped sides (~40 x 14 m)
  SM_DS_Dust     a low cluster of faceted dust puffs (~12 x 4 m)
  SM_DS_Drone    a floating cage machine: open lattice sphere, glowing core, two claw arms (~10 m)
  SM_DS_WreckLeg a fallen walker leg lying in the sand (~14 m)
  SM_DS_WreckShell a broken piece of a walker's shell, a faceted bowl (~6 m)
  SM_DS_WreckPanel a few torn armour plates leaning together (~4 m)

Slots: Robot, Glow, Ring, Mesa, Dust. Metres, z = 0 at the base. Exports FBX to Saved/Desert/.
Run: blender -b -P Tools/blender_desert_machines.py"""
import math
import os
import random

import bmesh
import bpy
from mathutils import Vector as V, Matrix

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Saved", "Desert")
os.makedirs(OUT, exist_ok=True)
LIGHT = V((0.55, 0.25, 0.8)).normalized()   # same baked light as the rest of the chapter 3 kit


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
    print("EXPORTED", name, len(me.polygons), "faces", [round(v, 2) for v in ob.dimensions])


def tag_new(bm, before, mat):
    for f in bm.faces:
        if f not in before:
            f.material_index = mat


def beam(bm, a, b, w, d, mat=0):
    """a box strut from point a to point b, cross-section w x d"""
    a, b = V(a), V(b)
    before = set(bm.faces)
    r = bmesh.ops.create_cube(bm, size=1.0)
    ln = (b - a).length
    rot = (b - a).to_track_quat('Z', 'Y').to_matrix()
    for v in r["verts"]:
        p = V((v.co.x * w, v.co.y * d, v.co.z * ln))
        v.co = rot @ p + (a + b) / 2
    tag_new(bm, before, mat)


def box(bm, c, s, mat=0, rot=0.0):
    before = set(bm.faces)
    r = bmesh.ops.create_cube(bm, size=1.0)
    m = Matrix.Rotation(rot, 3, 'Z')
    for v in r["verts"]:
        v.co = m @ V((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2])) + V(c)
    tag_new(bm, before, mat)


def ball(bm, c, r, sub, rng, jit=0.0, squash=1.0, mat=0):
    before = set(bm.faces)
    res = bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    for v in res["verts"]:
        p = v.co * (1 + rng.uniform(-jit, jit))
        v.co = V((p.x, p.y, p.z * squash)) + V(c)
    tag_new(bm, before, mat)


def walker():
    rng = random.Random(7)
    bm = bmesh.new()
    body = V((0, 0, 11.5))
    ball(bm, body, 5.0, 2, rng, jit=0.04)                       # the faceted shell (80 faces)
    for i in range(10):                                         # loose armour plates standing off the shell
        th, ph = rng.uniform(0, 2 * math.pi), rng.uniform(0.3, 1.4)
        n = V((math.cos(th) * math.sin(ph), math.sin(th) * math.sin(ph), math.cos(ph)))
        box(bm, body + n * 5.05, (1.6, 1.6, 0.25), 0, th)
    ball(bm, body + V((0, 4.6, -1.2)), 1.1, 1, rng, mat=1)      # the eye, toward the camera side
    for k in range(6):                                          # six legs: hip -> knee (up and out) -> foot
        a = 2 * math.pi * (k + 0.5) / 6
        d = V((math.cos(a), math.sin(a), 0))
        hip = body + d * 4.2 + V((0, 0, -1.5))
        knee = body + d * 9.5 + V((0, 0, 2.5))
        foot = V((d.x * 12.5, d.y * 12.5, 0))
        beam(bm, hip, knee, 0.9, 1.1)
        beam(bm, knee, foot, 0.7, 0.9)
        ball(bm, knee, 0.75, 1, rng, mat=1)                     # glowing knee joint
        box(bm, foot + V((0, 0, 0.3)), (1.6, 1.6, 0.6), 0, a)  # a foot pad
    export("SM_DS_Walker", bm, ("Robot", "Glow"), 11)


def ring():
    bm = bmesh.new()
    R, seg, sides, th = 30.0, 16, 4, 1.4
    rings = []
    for i in range(seg + 1):                                    # a half ring standing in XZ, one end broken short
        a = math.pi * i / seg * 0.92
        c = V((math.cos(a) * R, 0, math.sin(a) * R))
        out = V((math.cos(a), 0, math.sin(a)))
        rings.append([bm.verts.new(c + out * math.cos(2 * math.pi * j / sides + 0.785) * th +
                                   V((0, 1, 0)) * math.sin(2 * math.pi * j / sides + 0.785) * th) for j in range(sides)])
    for i in range(seg):
        for j in range(sides):
            bm.faces.new((rings[i][j], rings[i][(j + 1) % sides], rings[i + 1][(j + 1) % sides], rings[i + 1][j]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    export("SM_DS_Ring", bm, ("Ring",), 21)


def mesa():
    rng = random.Random(31)
    bm = bmesh.new()
    for tier, (w, h, z0) in enumerate(((40, 6, 0), (30, 5, 6), (22, 3.5, 11))):   # stepped butte
        n = 9
        lo, hi = [], []
        for i in range(n):
            a = 2 * math.pi * i / n
            rx, ry = w / 2 * rng.uniform(0.8, 1.05), w / 5 * rng.uniform(0.7, 1.1)
            x, y = math.cos(a) * rx, math.sin(a) * ry
            lo.append(bm.verts.new((x, y, z0)))
            hi.append(bm.verts.new((x * 0.88 + rng.uniform(-0.5, 0.5), y * 0.88, z0 + h * rng.uniform(0.9, 1.1))))
        for i in range(n):
            bm.faces.new((lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]))
        bm.faces.new(hi)
    export("SM_DS_Mesa", bm, ("Mesa",), 41)


def dust():
    rng = random.Random(51)
    bm = bmesh.new()
    for i in range(7):                                          # low puffs, biggest in the middle
        x = rng.uniform(-5, 5)
        r = 2.4 - abs(x) * 0.25 + rng.uniform(-0.3, 0.3)
        ball(bm, (x, rng.uniform(-1, 1), r * 0.55), r, 1, rng, jit=0.12, squash=0.7)
    export("SM_DS_Dust", bm, ("Dust",), 61)


def drone():
    rng = random.Random(71)
    bm = bmesh.new()
    cage = bmesh.new()
    bmesh.ops.create_icosphere(cage, subdivisions=1, radius=3.0)
    for e in cage.edges:                                       # the open lattice: every edge a thin strut
        beam(bm, e.verts[0].co, e.verts[1].co, 0.16, 0.16)
    cage.free()
    ball(bm, (0, 0, 0), 1.1, 1, rng, mat=1)                    # glowing core
    for side in (-1, 1):                                       # claw arms hanging down from the sides
        sh = V((side * 2.6, 0, 0.8))
        el = V((side * 5.0, 0, -1.0))
        wr = V((side * 4.6, 0, -4.0))
        beam(bm, sh, el, 0.7, 0.7)
        beam(bm, el, wr, 0.55, 0.55)
        ball(bm, el, 0.45, 1, rng, mat=1)
        for f in (-1, 0, 1):                                   # three fingers
            tip = wr + V((side * 0.6 * (f == 0) + f * 0.7, f * 0.6, -1.6))
            beam(bm, wr, tip, 0.22, 0.22)
    export("SM_DS_Drone", bm, ("Robot", "Glow"), 72)


def wreck_leg():
    rng = random.Random(81)
    bm = bmesh.new()
    a, k, f = V((-7, 0, 0.9)), V((0, 0.5, 1.6)), V((6.5, -0.4, 0.4))
    beam(bm, a, k, 1.0, 1.2)
    beam(bm, k, f, 0.8, 1.0)
    ball(bm, k, 0.9, 1, rng, mat=1)
    box(bm, (7.2, -0.4, 0.3), (1.8, 1.8, 0.6), 0, 0.3)
    for i in range(4):                                          # snapped cables / plates at the torn hip
        beam(bm, a, a + V((-rng.uniform(0.5, 1.5), rng.uniform(-1, 1), rng.uniform(-0.3, 0.8))), 0.15, 0.15)
    export("SM_DS_WreckLeg", bm, ("Robot", "Glow"), 82)


def wreck_shell():
    rng = random.Random(91)
    bm = bmesh.new()
    res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=3.0)
    kill = [f for f in bm.faces if f.calc_center_median().z > 0.6 or f.calc_center_median().x > 2.0]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    for v in bm.verts:
        v.co *= 1 + rng.uniform(-0.05, 0.05)
    # give the thin shell some thickness: a copy pushed inward
    geom = bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.25)
    m = Matrix.Rotation(2.3, 3, 'Y')                         # tipped over, open side up
    for v in bm.verts:
        v.co = m @ v.co + V((0, 0, 1.4))
    export("SM_DS_WreckShell", bm, ("Robot",), 92)


def wreck_panel():
    rng = random.Random(101)
    bm = bmesh.new()
    for i in range(4):
        box(bm, (rng.uniform(-1.2, 1.2), rng.uniform(-0.4, 0.4), 1.0), (rng.uniform(1.6, 2.6), 0.15, rng.uniform(1.6, 2.4)), 0,
            rng.uniform(-0.6, 0.6))
    for v in bm.verts:                                           # lean them
        v.co.x += v.co.z * 0.25
    export("SM_DS_WreckPanel", bm, ("Robot",), 102)


def walker_parts():
    """the walker split for AHollowWalker (C++): SM_DS_WalkerBody (shell, plates, eye; origin on the ground) and
    SM_DS_WalkerLeg (one leg, hip at the origin, pointing +X, foot 10 m below the hip)"""
    rng = random.Random(7)
    bm = bmesh.new()
    body = V((0, 0, 11.5))
    ball(bm, body, 5.0, 2, rng, jit=0.04)
    for i in range(10):
        th, ph = rng.uniform(0, 2 * math.pi), rng.uniform(0.3, 1.4)
        n = V((math.cos(th) * math.sin(ph), math.sin(th) * math.sin(ph), math.cos(ph)))
        box(bm, body + n * 5.05, (1.6, 1.6, 0.25), 0, th)
    ball(bm, body + V((0, 4.6, -1.2)), 1.1, 1, rng, mat=1)
    for k in range(6):                                          # hip sockets
        a = 2 * math.pi * (k + 0.5) / 6
        ball(bm, body + V((math.cos(a) * 4.2, math.sin(a) * 4.2, -1.5)), 0.9, 1, rng)
    export("SM_DS_WalkerBody", bm, ("Robot", "Glow"), 12)
    bm = bmesh.new()
    knee, foot = V((5.3, 0, 4.0)), V((8.3, 0, -10.0))
    beam(bm, (0, 0, 0), knee, 0.9, 1.1)
    beam(bm, knee, foot, 0.7, 0.9)
    ball(bm, knee, 0.75, 1, rng, mat=1)
    box(bm, foot + V((0, 0, 0.3)), (1.6, 1.6, 0.6), 0, 0)
    export("SM_DS_WalkerLeg", bm, ("Robot", "Glow"), 13)


walker()
ring()
mesa()
dust()
drone()
wreck_leg()
wreck_shell()
wreck_panel()
walker_parts()
