"""Blender script: the Hollowlight boy's skinned outfit on the UE mannequin skeleton (same bones as SK_Mannequin, so
every existing animation keeps working). Hooded jacket, sleeves with cuffs, oversized mitten hands, trousers with
rolled cuffs and a cargo pocket, chunky boots, neck, and a small worn crossbody satchel. Low-poly, flat-shaded.

Input : Saved/KidOutfit/SKM_Quinn_Simple.fbx (exported from UE; gives the armature and bind pose)
Output: Saved/KidOutfit/SKM_Kid_Outfit.fbx and Kid_Outfit_v1.blend (the original FBX is never overwritten)
Material slots: Jacket, Trim, Pants, Skin, Boot, Sole, Accent, Bag
Run: blender -b -P Tools/blender_kid_outfit.py
Blender world here: metres, front = -Y, the character's left = +X (adult mannequin size; UE shrinks it to a child)."""
import math
import os

import bmesh
import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, "Saved", "KidOutfit")
SRC = os.path.join(DIR, "SKM_Quinn_Simple.fbx")
SLOTS = ("Jacket", "Trim", "Pants", "Skin", "Boot", "Sole", "Accent", "Bag")
J, TRIM, PANTS, SKIN, BOOT, SOLE, ACCENT, BAG = range(8)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=SRC)
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
for o in [o for o in bpy.data.objects if o.type == "MESH"]:
    bpy.data.objects.remove(o)
# Unreal must see exactly the mannequin hierarchy: no wrapper node above "root". The import made the FBX wrapper an
# empty (scale 0.01) and turned the "root" bone into the armature object; undo both: bake the scale into the bones,
# add a real "root" bone, and call the object "Armature" (Unreal's importer does not make that one a bone).
bpy.ops.object.select_all(action="DESELECT")
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
for o in [o for o in bpy.data.objects if o.type == "EMPTY"]:
    bpy.data.objects.remove(o)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
bpy.ops.object.mode_set(mode="EDIT")
eb = arm.data.edit_bones
tops = [b for b in eb if b.parent is None]
r = eb.new("root")
ref = eb["ik_foot_root"]
r.head, r.tail, r.roll = ref.head.copy(), ref.tail.copy(), ref.roll
for b in tops:
    b.parent = r
bpy.ops.object.mode_set(mode="OBJECT")
arm.name = "Armature"
arm.data.name = "Armature"
MW = arm.matrix_world


def P(bone, tail=False):
    b = arm.data.bones[bone]
    return MW @ (b.tail_local if tail else b.head_local)


def lerp(a, b, t):
    return a + (b - a) * t


bm = bmesh.new()
dl = bm.verts.layers.deform.verify()
GROUPS = []


def gid(name):
    if name not in GROUPS:
        GROUPS.append(name)
    return GROUPS.index(name)


def weigh(v, w):
    tot = sum(w.values())
    for k, x in w.items():
        v[dl][gid(k)] = x / tot


SPINE = [(0.95, "pelvis"), (1.04, "spine_01"), (1.10, "spine_02"), (1.18, "spine_03"), (1.30, "spine_04"),
         (1.42, "spine_05"), (1.50, "neck_01")]


def wz(z):
    """bone weights for something on the torso at height z"""
    if z <= SPINE[0][0]:
        return {SPINE[0][1]: 1.0}
    for (z0, a), (z1, b) in zip(SPINE, SPINE[1:]):
        if z <= z1:
            t = (z - z0) / (z1 - z0)
            return {a: 1 - t + 1e-4, b: t + 1e-4}
    return {SPINE[-1][1]: 1.0}


def loft(rings, slot, ref=Vector((0, -1, 0)), sides=8, phase=0.0, caps=(True, True)):
    """rings = [(centre, rv, ru, weights)]; ru = radius along ref (projected), rv = radius across."""
    vs = []
    n = len(rings)
    for i, (c, rv, ru, w) in enumerate(rings):
        a = rings[max(i - 1, 0)][0]
        b = rings[min(i + 1, n - 1)][0]
        d = (b - a).normalized()
        u = (ref - d * ref.dot(d)).normalized()
        v = d.cross(u).normalized()
        ring = []
        for k in range(sides):
            t = k / sides * 2 * math.pi + phase
            vert = bm.verts.new(c + v * math.cos(t) * rv + u * math.sin(t) * ru)
            weigh(vert, w)
            ring.append(vert)
        vs.append(ring)
    for r0, r1 in zip(vs, vs[1:]):
        for k in range(sides):
            bm.faces.new((r0[k], r0[(k + 1) % sides], r1[(k + 1) % sides], r1[k])).material_index = slot
    if caps[0]:
        bm.faces.new(list(reversed(vs[0]))).material_index = slot
    if caps[1]:
        bm.faces.new(vs[-1]).material_index = slot


def box(c, x, y, z, size, slot, w):
    """box at c with axes x, y, z (unit vectors) and half sizes"""
    corners = []
    for sx, sy, sz in ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)):
        vert = bm.verts.new(c + x * sx * size[0] + y * sy * size[1] + z * sz * size[2])
        weigh(vert, w)
        corners.append(vert)
    for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        bm.faces.new([corners[i] for i in f]).material_index = slot


def blob(c, size, slot, w, subdiv=1):
    t = bmesh.new()
    bmesh.ops.create_icosphere(t, subdivisions=subdiv, radius=1.0)
    me = bpy.data.meshes.new("t")
    t.to_mesh(me)
    t.free()
    m = {}
    for v in me.vertices:
        nv = bm.verts.new(c + Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2])))
        weigh(nv, w)
        m[v.index] = nv
    for p in me.polygons:
        bm.faces.new([m[i] for i in p.vertices]).material_index = slot
    bpy.data.meshes.remove(me)


X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))

# ------------------------------------------------------------------ hooded jacket
TORSO = [(0.775, 0.0, 0.215, 0.16), (0.88, -0.005, 0.2, 0.148), (1.00, -0.015, 0.176, 0.126),
         (1.10, -0.02, 0.176, 0.126), (1.22, -0.02, 0.186, 0.136), (1.34, -0.015, 0.178, 0.13),
         (1.42, -0.005, 0.148, 0.115), (1.48, 0.0, 0.088, 0.078)]
loft([(Vector((0, y, z)), rx, ry, wz(z)) for z, y, rx, ry in TORSO], J, sides=10, phase=math.pi / 10)


def front(z, side=-1):
    """y of the jacket surface (front side=-1, back=+1) at height z"""
    for (z0, y0, _, r0), (z1, y1, _, r1) in zip(TORSO, TORSO[1:]):
        if z <= z1:
            t = (z - z0) / (z1 - z0)
            return lerp(y0, y1, t) + side * lerp(r0, r1, t)
    return TORSO[-1][1] + side * TORSO[-1][3]


# hem band and the zip
loft([(Vector((0, 0.0, 0.765)), 0.224, 0.168, wz(0.85)), (Vector((0, -0.002, 0.815)), 0.218, 0.164, wz(0.88))],
     TRIM, sides=10, phase=math.pi / 10)
loft([(Vector((0, front(z) - 0.004, z)), 0.007, 0.006, wz(z)) for z in (0.78, 1.0, 1.15, 1.3, 1.42)], TRIM, sides=4)
# front pocket (kangaroo) and the hood bunched behind the neck
box(Vector((0, front(0.98) - 0.008, 0.98)), X, Y, Z, (0.1, 0.012, 0.055), TRIM, wz(0.98))
neck = P("neck_01")
blob(Vector((0, neck.y + 0.085, 1.455)), (0.135, 0.075, 0.075), J, {"spine_05": 0.6, "neck_01": 0.4})
blob(Vector((0, neck.y + 0.06, 1.49)), (0.1, 0.05, 0.045), TRIM, {"spine_05": 0.4, "neck_01": 0.6})
# neck (under the scarf)
loft([(P("neck_01") - Vector((0, 0, 0.04)), 0.052, 0.05, {"spine_05": 0.5, "neck_01": 0.5}),
      (P("neck_02"), 0.048, 0.046, {"neck_01": 0.4, "neck_02": 0.6}),
      (P("head") + Vector((0, 0, 0.03)), 0.046, 0.045, {"head": 1.0})], SKIN, sides=6)

for s, sd in ((1, "l"), (-1, "r")):
    # ---------------------------------------------------------- sleeves, cuffs, red patch (left arm)
    sh = P("upperarm_" + sd) + Vector((0, 0, 0.015))
    el, wr = P("lowerarm_" + sd), P("hand_" + sd)
    d0 = (el - sh).normalized()
    loft([(sh - d0 * 0.04, 0.08, 0.08, {"clavicle_" + sd: 0.6, "upperarm_" + sd: 0.4}),
          (sh, 0.08, 0.078, {"clavicle_" + sd: 0.2, "upperarm_" + sd: 0.8}),
          (lerp(sh, el, 0.5), 0.07, 0.068, {"upperarm_" + sd: 1.0}),
          (el, 0.064, 0.066, {"upperarm_" + sd: 0.5, "lowerarm_" + sd: 0.5}),
          (lerp(el, wr, 0.5), 0.052, 0.054, {"lowerarm_" + sd: 1.0}),
          (lerp(el, wr, 0.86), 0.054, 0.056, {"lowerarm_" + sd: 0.8, "lowerarm_twist_01_" + sd: 0.2})], J)
    loft([(lerp(el, wr, 0.84), 0.061, 0.062, {"lowerarm_" + sd: 0.8, "lowerarm_twist_01_" + sd: 0.2}),
          (wr + (wr - el).normalized() * 0.005, 0.058, 0.06, {"lowerarm_" + sd: 0.6, "hand_" + sd: 0.4})], TRIM)
    if s == 1:
        c = lerp(sh, el, 0.3)
        u = (Vector((0, -1, 0)) - d0 * (-d0.y)).normalized()
        out = d0.cross(u).normalized()
        if out.x < 0:
            out = -out
        box(c + out * 0.066, d0, u, out, (0.026, 0.02, 0.006), ACCENT, {"upperarm_" + sd: 1.0})
    # ---------------------------------------------------------- mitten hands (a little oversized)
    m1, m2, m3 = P("middle_01_" + sd), P("middle_02_" + sd), P("middle_03_" + sd)
    tip = m3 + (m3 - m2).normalized() * 0.02
    width = (P("index_01_" + sd) - P("pinky_01_" + sd)).normalized()
    loft([(wr, 0.03, 0.04, {"hand_" + sd: 1.0}),
          (lerp(wr, m1, 0.55), 0.03, 0.052, {"hand_" + sd: 1.0}),
          (m1, 0.028, 0.05, {"hand_" + sd: 0.4, "middle_01_" + sd: 0.6}),
          (m2, 0.025, 0.045, {"middle_01_" + sd: 0.3, "middle_02_" + sd: 0.7}),
          (tip, 0.018, 0.03, {"middle_03_" + sd: 1.0})], SKIN, ref=width, sides=6)
    t1, t2, t3 = P("thumb_01_" + sd), P("thumb_02_" + sd), P("thumb_03_" + sd)
    loft([(t1, 0.02, 0.02, {"thumb_01_" + sd: 1.0}), (t2, 0.018, 0.018, {"thumb_02_" + sd: 1.0}),
          (t3 + (t3 - t2).normalized() * 0.018, 0.012, 0.012, {"thumb_03_" + sd: 1.0})], SKIN, ref=Z, sides=5)
    # ---------------------------------------------------------- trousers, rolled cuff, cargo pocket
    hip, kn, an = P("thigh_" + sd), P("calf_" + sd), P("foot_" + sd)
    loft([(hip + Vector((-s * 0.01, 0, 0.07)), 0.112, 0.112, {"pelvis": 1.0}),
          (hip, 0.118, 0.112, {"pelvis": 0.3, "thigh_" + sd: 0.7}),
          (lerp(hip, kn, 0.5), 0.104, 0.1, {"thigh_" + sd: 1.0}),
          (kn, 0.086, 0.088, {"thigh_" + sd: 0.5, "calf_" + sd: 0.5}),
          (lerp(kn, an, 0.45), 0.08, 0.082, {"calf_" + sd: 1.0}),
          (lerp(kn, an, 0.6), 0.082, 0.084, {"calf_" + sd: 1.0})], PANTS)
    loft([(lerp(kn, an, 0.56), 0.092, 0.094, {"calf_" + sd: 1.0}),
          (lerp(kn, an, 0.74), 0.094, 0.096, {"calf_" + sd: 0.8, "foot_" + sd: 0.2})], TRIM)
    pk = lerp(hip, kn, 0.42)
    dl_ = (kn - hip).normalized()
    box(pk + Vector((s * 0.1, 0, 0)), Vector((0, -1, 0)), Vector((s, 0, 0)), dl_ * -1,
        (0.042, 0.014, 0.05), PANTS, {"thigh_" + sd: 1.0})
    box(pk + Vector((s * 0.105, 0, 0.045)), Vector((0, -1, 0)), Vector((s, 0, 0)), dl_ * -1,
        (0.046, 0.012, 0.014), TRIM, {"thigh_" + sd: 1.0})
    # ---------------------------------------------------------- chunky boots
    ball = P("ball_" + sd)
    fx = an.x + s * 0.004
    loft([(Vector((an.x, an.y + 0.005, 0.215)), 0.08, 0.08, {"calf_" + sd: 0.3, "foot_" + sd: 0.7}),
          (Vector((an.x, an.y + 0.01, 0.12)), 0.082, 0.084, {"foot_" + sd: 1.0})], BOOT, ref=-Y, sides=8)
    loft([(Vector((an.x, an.y + 0.005, 0.19)), 0.09, 0.09, {"calf_" + sd: 0.3, "foot_" + sd: 0.7}),
          (Vector((an.x, an.y + 0.005, 0.225)), 0.088, 0.088, {"calf_" + sd: 0.4, "foot_" + sd: 0.6})], BAG,
         ref=-Y, sides=8)
    foot_rings = [(Vector((fx, an.y + 0.085, 0.065)), 0.07, 0.062, {"foot_" + sd: 1.0}),
                  (Vector((fx, an.y - 0.02, 0.072)), 0.08, 0.07, {"foot_" + sd: 1.0}),
                  (Vector((fx, ball.y + 0.01, 0.052)), 0.083, 0.05, {"foot_" + sd: 0.5, "ball_" + sd: 0.5}),
                  (Vector((fx, ball.y - 0.065, 0.045)), 0.074, 0.042, {"ball_" + sd: 1.0}),
                  (Vector((fx, ball.y - 0.1, 0.038)), 0.048, 0.03, {"ball_" + sd: 1.0})]
    loft(foot_rings, BOOT, ref=Z, sides=8, phase=math.pi / 8)
    loft([(Vector((c.x, c.y + (0.012 if i == 0 else 0), 0.013)), rv + 0.01, 0.014, w)
          for i, (c, rv, ru, w) in enumerate(foot_rings[:4])] +
         [(Vector((fx, ball.y - 0.112, 0.013)), 0.05, 0.013, {"ball_" + sd: 1.0})], SOLE, ref=Z, sides=4,
         phase=math.pi / 4)

# ------------------------------------------------------------------ small worn satchel on the left hip + strap
bag = Vector((0.232, 0.015, 0.92))
bw = {"pelvis": 1.0}
box(bag, X, Y, Z, (0.032, 0.088, 0.07), BAG, bw)
box(bag + Vector((0.006, 0, 0.035)), X, Y, Vector((0.25, 0, 1)).normalized(), (0.034, 0.093, 0.04), BAG, bw)
box(bag + Vector((0.041, 0, 0.0)), X, Y, Z, (0.004, 0.014, 0.012), TRIM, bw)          # buckle
box(bag + Vector((0.038, 0, 0.022)), X, Y, Z, (0.003, 0.006, 0.03), BAG, bw)          # buckle strap
STRAP = [Vector((-0.125, -0.02, 1.47)), Vector((-0.09, front(1.37) - 0.012, 1.37)),
         Vector((0.03, front(1.19) - 0.012, 1.19)), Vector((0.14, front(1.04) - 0.01, 1.04)),
         Vector((0.215, -0.06, 0.98))]
BACK = [Vector((-0.125, -0.02, 1.47)), Vector((-0.07, front(1.37, 1) + 0.012, 1.37)),
        Vector((0.07, front(1.17, 1) + 0.012, 1.17)), Vector((0.215, 0.09, 0.98))]
for pts in (STRAP, BACK):
    loft([(p, 0.02, 0.006, wz(p.z)) for p in pts], BAG, ref=Vector((0, -1 if pts is STRAP else 1, 0.2)), sides=4,
         phase=math.pi / 4)
loft([(Vector((-0.125, -0.06, 1.462)), 0.02, 0.006, wz(1.46)), (Vector((-0.13, 0.03, 1.47)), 0.02, 0.006, wz(1.46))],
     BAG, ref=Z, sides=4, phase=math.pi / 4)

# ------------------------------------------------------------------ build the object, skin it, export
me = bpy.data.meshes.new("SKM_Kid_Outfit")
bm.normal_update()
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
bm.to_mesh(me)
bm.free()
for s in SLOTS:
    mat = bpy.data.materials.get(s) or bpy.data.materials.new(s)
    me.materials.append(mat)
for p in me.polygons:
    p.use_smooth = False
ob = bpy.data.objects.new("SKM_Kid_Outfit", me)
bpy.context.scene.collection.objects.link(ob)
for g in GROUPS:
    ob.vertex_groups.new(name=g)
ob.parent = arm
ob.matrix_parent_inverse = arm.matrix_world.inverted()
mod = ob.modifiers.new("Armature", "ARMATURE")
mod.object = arm
bpy.context.view_layer.objects.active = ob
bpy.ops.object.select_all(action="DESELECT")
ob.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
bpy.ops.object.mode_set(mode="OBJECT")
tris = sum(len(p.vertices) - 2 for p in me.polygons)
print("OUTFIT", len(me.vertices), "verts", tris, "tris", "groups", len(GROUPS))

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(DIR, "Kid_Outfit_v1.blend"))
# Unreal reads raw node values as centimetres: bake x100 into armature + mesh data and declare cm units
bpy.ops.object.select_all(action="DESELECT")
for o in bpy.data.objects:
    o.select_set(True)
arm.scale = (100.0, 100.0, 100.0)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
bpy.context.scene.unit_settings.scale_length = 0.01
print("CHECK pelvis", tuple(round(x, 2) for x in (arm.matrix_world @ arm.data.bones["pelvis"].head_local)),
      "mesh dims", tuple(round(x, 1) for x in ob.dimensions), "scales", tuple(arm.scale), tuple(ob.scale))
bpy.ops.export_scene.fbx(filepath=os.path.join(DIR, "SKM_Kid_Outfit.fbx"), use_selection=True,
                         object_types={"EMPTY", "ARMATURE", "MESH"}, mesh_smooth_type="FACE", add_leaf_bones=False,
                         bake_anim=False, use_armature_deform_only=False, primary_bone_axis="Y",
                         secondary_bone_axis="X")
print("OUTFIT_DONE")
