"""Blender script, boy v3 (= v2 + critique pass: 12-sided smooth-shaded limbs with rounder shoulders, no hard
elbow / knee bulge, 1.3x bigger hands, no small patch / pocket / zip pieces - a shadow, not a robot).
v2 notes follow. Boy v2: child proportions + refined skinned outfit on the UE mannequin skeleton.
Same bones, names and bone orientations as SK_Mannequin (all animations still play), but the bind pose is a child:
legs 16 % shorter (pelvis lowered so the feet stay on the ground), shoulders narrower, arms 8 % shorter.
Unreal takes bone lengths from this mesh because the character switches the skeleton's translation retargeting
to "Skeleton" (ASideScrollingCharacter::UseKidRetargeting).
Outfit: rounder hooded jacket with a sloped shoulder line and a visible hood, sleeves with soft elbows, natural
mitten hands with a thumb, trousers with soft knees and rolled cuffs, boots with a thick sole + heel and rounded toe,
a bigger satchel fixed on the left hip and its strap.
Input : Saved/KidOutfit/SKM_Quinn_Simple.fbx      Output: Saved/KidOutfit/SKM_Kid_Outfit.fbx + Kid_Outfit_v3.blend
Run: blender -b -P Tools/blender_kid_outfit_v2.py   (v1 is Tools/blender_kid_outfit.py, kept as it was)
Blender world: metres, front = -Y, the character's left = +X (adult scale; UE shrinks it by KidScale)."""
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
LEG = 0.84          # leg length factor
ARM = 0.92          # arm length factor
SHOULDER_IN = 0.024 # each shoulder moves this far toward the middle (m, adult scale)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=SRC)
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
for o in [o for o in bpy.data.objects if o.type == "MESH"]:
    bpy.data.objects.remove(o)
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


# ---------------------------------------------------------------- child proportions (translations only: every bone
# keeps its orientation, so the animations' rotations still fit)
def shift(name, delta, skip=()):
    for b in [eb[name]] + list(eb[name].children_recursive):
        if b.name in skip:
            continue
        b.head += delta
        b.tail += delta


def shorten(parent, child, k, twists):
    """move child (and everything under it) toward parent so the parent bone is k times as long; twist bones on the
    parent slide proportionally"""
    p0 = eb[parent].head.copy()
    d = eb[child].head - p0
    shift(child, -d * (1 - k))
    for t in twists:
        if t in eb:
            old = eb[t].head - p0
            delta = old * k - old
            eb[t].head += delta
            eb[t].tail += delta


foot_z0 = eb["foot_l"].head.z
for s in ("l", "r"):
    shorten("thigh_" + s, "calf_" + s, LEG, ("thigh_twist_01_" + s, "thigh_twist_02_" + s))
    shorten("calf_" + s, "foot_" + s, LEG, ("calf_twist_01_" + s, "calf_twist_02_" + s))
    sx = 1 if s == "l" else -1
    shift("upperarm_" + s, Vector((-sx * SHOULDER_IN, 0, 0)))
    eb["clavicle_" + s].tail += Vector((-sx * SHOULDER_IN, 0, 0)) * 0.5
    shorten("upperarm_" + s, "lowerarm_" + s, ARM, ("upperarm_twist_01_" + s, "upperarm_twist_02_" + s))
    shorten("lowerarm_" + s, "hand_" + s, ARM, ("lowerarm_twist_01_" + s, "lowerarm_twist_02_" + s))
DROP = eb["foot_l"].head.z - foot_z0          # how far the feet rose; lower the whole body by that
shift("pelvis", Vector((0, 0, -DROP)))
bpy.ops.object.mode_set(mode="OBJECT")
arm.name = "Armature"
arm.data.name = "Armature"
MW = arm.matrix_world
DZ = -DROP
print("CHILD legs", LEG, "drop", round(DROP, 3), "pelvis", tuple(round(x, 3) for x in (MW @ arm.data.bones["pelvis"].head_local)))


def P(bone, tail=False):
    b = arm.data.bones[bone]
    return MW @ (b.tail_local if tail else b.head_local)


def Zs(z):
    """a height measured on the adult body above the hips -> the child body"""
    return z + DZ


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


SPINE = [(P("pelvis").z - 0.03, "pelvis"), (P("spine_01").z + 0.03, "spine_01"), (P("spine_02").z + 0.04, "spine_02"),
         (P("spine_03").z + 0.04, "spine_03"), (P("spine_04").z + 0.07, "spine_04"), (P("spine_05").z + 0.03, "spine_05"),
         (P("neck_01").z - 0.01, "neck_01")]


def wz(z):
    """bone weights for something on the torso at (child) height z"""
    if z <= SPINE[0][0]:
        return {SPINE[0][1]: 1.0}
    for (z0, a), (z1, b) in zip(SPINE, SPINE[1:]):
        if z <= z1:
            t = (z - z0) / (z1 - z0)
            return {a: 1 - t + 1e-4, b: t + 1e-4}
    return {SPINE[-1][1]: 1.0}


def loft(rings, slot, ref=Vector((0, -1, 0)), sides=12, phase=0.0, caps=(True, True)):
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

# ------------------------------------------------------------------ hooded jacket: rounder, sloped shoulders
# (adult height, y centre, half width, half depth)
TORSO = [(0.775, 0.0, 0.2, 0.155), (0.88, -0.005, 0.186, 0.144), (1.00, -0.015, 0.157, 0.124),   # v8: waist taper
         (1.10, -0.02, 0.151, 0.122), (1.22, -0.02, 0.162, 0.132), (1.31, -0.017, 0.158, 0.128),
         (1.375, -0.01, 0.142, 0.118), (1.43, -0.004, 0.112, 0.097), (1.48, 0.0, 0.08, 0.072)]       # softer shoulders
TORSO = [(Zs(z), y, rx, ry) for z, y, rx, ry in TORSO]
loft([(Vector((0, y, z)), rx, ry, wz(z)) for z, y, rx, ry in TORSO], J, sides=12, phase=math.pi / 12)


def front(z, side=-1):
    """y of the jacket surface (front side=-1, back=+1) at (child) height z"""
    for (z0, y0, _, r0), (z1, y1, _, r1) in zip(TORSO, TORSO[1:]):
        if z <= z1:
            t = (z - z0) / (z1 - z0)
            return lerp(y0, y1, t) + side * lerp(r0, r1, t)
    return TORSO[-1][1] + side * TORSO[-1][3]


loft([(Vector((0, 0.0, Zs(0.765))), 0.21, 0.163, wz(Zs(0.85))), (Vector((0, -0.002, Zs(0.815))), 0.203, 0.158, wz(Zs(0.88)))],
     TRIM, sides=12, phase=math.pi / 12)
# v3: no zip strip (small grey pieces made him look like a robot)
box(Vector((0, front(Zs(0.98)) - 0.008, Zs(0.98))), X, Y, Z, (0.095, 0.012, 0.055), TRIM, wz(Zs(0.98)))
# hood: a soft fold of cloth behind the neck that shows above the shoulders, with a lighter rim
neck = P("neck_01")
hw = {"spine_05": 0.65, "neck_01": 0.35}
blob(Vector((0, neck.y + 0.095, Zs(1.45))), (0.12, 0.085, 0.095), J, hw)
blob(Vector((0, neck.y + 0.125, Zs(1.505))), (0.09, 0.055, 0.06), J, hw)
# (the pointed hood down the back was removed: from the side it read as a ponytail of hair)
rim = []
for k in range(13):
    a = k / 12 * 2 * math.pi
    rim.append((Vector((math.sin(a) * 0.088, neck.y + 0.02 + math.cos(a) * 0.085, Zs(1.47) + 0.02 * math.cos(a))),
                0.02, 0.016, {"spine_05": 0.5, "neck_01": 0.5}))
loft(rim, TRIM, ref=Z, sides=5)
loft([(P("neck_01") - Vector((0, 0, 0.04)), 0.05, 0.048, {"spine_05": 0.5, "neck_01": 0.5}),
      (P("neck_02"), 0.046, 0.044, {"neck_01": 0.4, "neck_02": 0.6}),
      (P("head") + Vector((0, 0, 0.03)), 0.044, 0.043, {"head": 1.0})], SKIN, sides=8)

for s, sd in ((1, "l"), (-1, "r")):
    ua, la, ha = "upperarm_" + sd, "lowerarm_" + sd, "hand_" + sd
    # ---------------------------------------------------------- sleeves: soft shoulder blend, padded elbow
    sh = P(ua) + Vector((0, 0, 0.012))
    el, wr = P(la), P(ha)
    d0 = (el - sh).normalized()
    loft([(sh - d0 * 0.085 + Vector((0, 0, -0.018)), 0.07, 0.07, {"spine_05": 0.5, "clavicle_" + sd: 0.5}),
          (sh - d0 * 0.05 + Vector((0, 0, -0.006)), 0.088, 0.088, {"spine_05": 0.3, "clavicle_" + sd: 0.7}),
          (sh - d0 * 0.012, 0.084, 0.082, {"clavicle_" + sd: 0.4, ua: 0.6}),
          (lerp(sh, el, 0.3), 0.071, 0.07, {ua: 1.0}),
          (lerp(sh, el, 0.8), 0.064, 0.064, {ua: 0.9, la: 0.1}),          # v8: more rings = a smooth elbow bend
          (lerp(sh, el, 0.91), 0.063, 0.063, {ua: 0.72, la: 0.28}),
          (el, 0.062, 0.063, {ua: 0.5, la: 0.5}),
          (lerp(el, wr, 0.08), 0.061, 0.062, {ua: 0.3, la: 0.7}),
          (lerp(el, wr, 0.18), 0.06, 0.061, {ua: 0.1, la: 0.9}),
          (lerp(el, wr, 0.55), 0.054, 0.055, {la: 1.0}),
          (lerp(el, wr, 0.86), 0.055, 0.057, {la: 0.75, "lowerarm_twist_01_" + sd: 0.25})], J, sides=12)
    loft([(lerp(el, wr, 0.83), 0.062, 0.063, {la: 0.75, "lowerarm_twist_01_" + sd: 0.25}),
          (wr + (wr - el).normalized() * 0.004, 0.058, 0.06, {la: 0.6, ha: 0.4})], TRIM, sides=12)
    if s == 1:
        c = lerp(sh, el, 0.32)
        u = (Vector((0, -1, 0)) - d0 * (-d0.y)).normalized()
        out = d0.cross(u).normalized()
        if out.x < 0:
            out = -out
        pass                                        # v3: no sleeve patch
    # ---------------------------------------------------------- hands: rounder mitten, knuckles, separate thumb
    # v3: hands 1.3x (mittens read clearly in the animations)
    m1, m2, m3 = P("middle_01_" + sd), P("middle_02_" + sd), P("middle_03_" + sd)
    tip = m3 + (m3 - m2).normalized() * 0.03
    width = (P("index_01_" + sd) - P("pinky_01_" + sd)).normalized()
    loft([(wr - (m1 - wr).normalized() * 0.012, 0.0351, 0.0442, {ha: 1.0}),
          (lerp(wr, m1, 0.5), 0.0390, 0.0611, {ha: 1.0}),
          (m1, 0.0377, 0.0650, {ha: 0.45, "middle_01_" + sd: 0.55}),
          (lerp(m1, m2, 0.6), 0.0325, 0.0611, {"middle_01_" + sd: 0.6, "middle_02_" + sd: 0.4}),
          (m3, 0.0273, 0.0520, {"middle_02_" + sd: 0.4, "middle_03_" + sd: 0.6}),
          (tip, 0.0182, 0.0338, {"middle_03_" + sd: 1.0})], SKIN, ref=width, sides=12, phase=math.pi / 8)
    t1, t2, t3 = P("thumb_01_" + sd), P("thumb_02_" + sd), P("thumb_03_" + sd)
    loft([(t1, 0.0273, 0.0247, {"thumb_01_" + sd: 0.6, ha: 0.4}), (t2, 0.0247, 0.0221, {"thumb_02_" + sd: 1.0}),
          (t3, 0.0208, 0.0195, {"thumb_03_" + sd: 1.0}),
          (t3 + (t3 - t2).normalized() * 0.016, 0.0130, 0.0130, {"thumb_03_" + sd: 1.0})], SKIN, ref=Z, sides=8)
    # ---------------------------------------------------------- trousers: soft knee, rolled cuff, cargo pocket
    th, ca = "thigh_" + sd, "calf_" + sd
    hip, kn, an = P(th), P(ca), P("foot_" + sd)
    loft([(hip + Vector((-s * 0.012, 0, 0.07)), 0.11, 0.11, {"pelvis": 1.0}),
          (hip, 0.116, 0.11, {"pelvis": 0.35, th: 0.65}),
          (lerp(hip, kn, 0.5), 0.103, 0.099, {th: 1.0}),
          (lerp(hip, kn, 0.78), 0.092, 0.091, {th: 0.94, ca: 0.06}),      # v8: more rings = a smooth knee bend
          (lerp(hip, kn, 0.9), 0.088, 0.089, {th: 0.76, ca: 0.24}),
          (kn, 0.086, 0.088, {th: 0.5, ca: 0.5}),
          (lerp(kn, an, 0.08), 0.085, 0.086, {th: 0.27, ca: 0.73}),
          (lerp(kn, an, 0.18), 0.083, 0.085, {th: 0.08, ca: 0.92}),
          (lerp(kn, an, 0.45), 0.08, 0.082, {ca: 1.0}),
          (lerp(kn, an, 0.6), 0.082, 0.084, {ca: 1.0})], PANTS, sides=12)
    loft([(lerp(kn, an, 0.56), 0.092, 0.094, {ca: 1.0}),
          (lerp(kn, an, 0.72), 0.094, 0.096, {ca: 0.8, "foot_" + sd: 0.2})], TRIM, sides=12)
    # v3: no cargo pocket boxes
    # ---------------------------------------------------------- boots: shaft, rounded toe, thick sole + heel
    ball = P("ball_" + sd)
    fo, ba = "foot_" + sd, "ball_" + sd
    fx = an.x + s * 0.004
    top = min(lerp(kn, an, 0.78).z, 0.235)
    loft([(Vector((an.x, an.y + 0.005, top)), 0.08, 0.08, {ca: 0.6, fo: 0.4}),              # v8: softer ankle
          (Vector((an.x, an.y + 0.01, 0.12)), 0.082, 0.084, {fo: 1.0})], BOOT, ref=-Y, sides=12)
    loft([(Vector((an.x, an.y + 0.005, top - 0.03)), 0.09, 0.09, {ca: 0.3, fo: 0.7}),
          (Vector((an.x, an.y + 0.005, top + 0.005)), 0.088, 0.088, {ca: 0.4, fo: 0.6})], BAG, ref=-Y, sides=12)
    foot_rings = [(Vector((fx, an.y + 0.082, 0.07)), 0.066, 0.05, {fo: 1.0}),
                  (Vector((fx, an.y - 0.02, 0.078)), 0.078, 0.064, {fo: 1.0}),
                  (Vector((fx, ball.y + 0.012, 0.062)), 0.083, 0.05, {fo: 0.5, ba: 0.5}),
                  (Vector((fx, ball.y - 0.045, 0.058)), 0.08, 0.044, {ba: 1.0}),
                  (Vector((fx, ball.y - 0.08, 0.055)), 0.068, 0.038, {ba: 1.0}),
                  (Vector((fx, ball.y - 0.102, 0.052)), 0.045, 0.027, {ba: 1.0}),
                  (Vector((fx, ball.y - 0.11, 0.05)), 0.02, 0.013, {ba: 1.0})]
    loft(foot_rings, BOOT, ref=Z, sides=12, phase=math.pi / 8)
    loft([(Vector((fx, an.y + 0.095, 0.022)), 0.074, 0.022, {fo: 1.0}),
          (Vector((fx, an.y - 0.02, 0.022)), 0.088, 0.022, {fo: 1.0}),
          (Vector((fx, ball.y + 0.012, 0.02)), 0.094, 0.02, {fo: 0.5, ba: 0.5}),
          (Vector((fx, ball.y - 0.06, 0.02)), 0.088, 0.02, {ba: 1.0}),
          (Vector((fx, ball.y - 0.112, 0.022)), 0.055, 0.02, {ba: 1.0}),
          (Vector((fx, ball.y - 0.125, 0.026)), 0.02, 0.014, {ba: 1.0})], SOLE, ref=Z, sides=6, phase=math.pi / 6)
    box(Vector((fx, an.y + 0.06, 0.012)), X, Y, Z, (0.07, 0.04, 0.012), SOLE, {fo: 1.0})   # heel block

# ------------------------------------------------------------------ satchel, a bit bigger, fixed on the left hip
# v3 backpack: a clear, boxy-but-soft leather pack high on his back (sticks out of his outline from either side of the
# camera), a darker flap over the top, a front pocket, a light buckle, and two shoulder straps over the shoulders
pz = Zs(1.24)
pk = Vector((0, front(pz, 1) + 0.085, pz))
pw = {"spine_03": 0.5, "spine_04": 0.5}
box(pk, X, Y, Z, (0.135, 0.07, 0.16), BAG, pw)                                             # the pack (box core)
blob(pk, (0.15, 0.085, 0.175), BAG, pw, subdiv=2)                                          # rounded leather body
blob(pk + Vector((0, 0.01, 0.15)), (0.155, 0.09, 0.05), BOOT, pw, subdiv=2)                # flap over the top
box(pk + Vector((0, 0.083, 0.09)), X, Y, Z, (0.12, 0.012, 0.06), BOOT, pw)                 # flap down the back
box(pk + Vector((0, 0.08, -0.07)), X, Y, Z, (0.1, 0.025, 0.065), BOOT, pw)                 # front pocket
box(pk + Vector((0, 0.1, 0.035)), X, Y, Z, (0.028, 0.008, 0.024), TRIM, pw)                # buckle
for sx in (-1, 1):
    top = Vector((sx * 0.075, front(Zs(1.44), 1) + 0.01, Zs(1.44)))
    strap = [pk + Vector((sx * 0.08, -0.06, 0.14)), top,
             Vector((sx * 0.09, 0.0, Zs(1.5))),                                             # over the shoulder
             Vector((sx * 0.095, front(Zs(1.38)) - 0.014, Zs(1.38))),                       # down the chest
             Vector((sx * 0.12, front(Zs(1.24)) - 0.01, Zs(1.24))),
             Vector((sx * 0.155, 0.0, Zs(1.17))),                                           # under the arm
             pk + Vector((sx * 0.12, -0.05, -0.12))]                                        # back to the pack bottom
    loft([(p, 0.024, 0.007, wz(p.z)) for p in strap], BAG, ref=Vector((0, -1, 0.3)), sides=4, phase=math.pi / 4)

# ------------------------------------------------------------------ build, skin, save v2, export
me = bpy.data.meshes.new("SKM_Kid_Outfit")
bm.normal_update()
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
bm.to_mesh(me)
bm.free()
for s in SLOTS:
    me.materials.append(bpy.data.materials.get(s) or bpy.data.materials.new(s))
for p in me.polygons:
    p.use_smooth = True                                   # v3: soft shading, no grey facet on every face
ob = bpy.data.objects.new("SKM_Kid_Outfit", me)
bpy.context.scene.collection.objects.link(ob)
for g in GROUPS:
    ob.vertex_groups.new(name=g)
ob.parent = arm
ob.matrix_parent_inverse = arm.matrix_world.inverted()
ob.modifiers.new("Armature", "ARMATURE").object = arm
bpy.context.view_layer.objects.active = ob
bpy.ops.object.select_all(action="DESELECT")
ob.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
bpy.ops.object.mode_set(mode="OBJECT")
print("OUTFIT", len(me.vertices), "verts", sum(len(p.vertices) - 2 for p in me.polygons), "tris", "groups", len(GROUPS))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(DIR, "Kid_Outfit_v3.blend"))
bpy.ops.object.select_all(action="DESELECT")
for o in bpy.data.objects:
    o.select_set(True)
arm.scale = (100.0, 100.0, 100.0)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
bpy.context.scene.unit_settings.scale_length = 0.01
print("CHECK pelvis", tuple(round(x, 2) for x in (arm.matrix_world @ arm.data.bones["pelvis"].head_local)),
      "mesh dims", tuple(round(x, 1) for x in ob.dimensions))
bpy.ops.export_scene.fbx(filepath=os.path.join(DIR, "SKM_Kid_Outfit.fbx"), use_selection=True,
                         object_types={"ARMATURE", "MESH"}, mesh_smooth_type="FACE", add_leaf_bones=False,
                         bake_anim=False, use_armature_deform_only=False, primary_bone_axis="Y",
                         secondary_bone_axis="X")
print("OUTFIT_DONE")
