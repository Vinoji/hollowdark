"""Blender script: the boy's scarf with bones (SK_Kid_ScarfRig.fbx in Saved/KidProps).
Same look as SM_Kid_Scarf (Tools/blender_kid.py scarf()), skinned to a small rig:
  scarf_root            the wrap and the knot (fixed to the neck)
  tail_a_0 .. tail_a_5  long tail: 5 bones + an end marker (the C++ cloth sim moves them)
  tail_b_0 .. tail_b_5  short tail
Sizes in final world metres (x100 baked to cm on export), facing +X, tails trailing back (-X), origin = neck centre.
Vertex colour R = 0 at the neck -> 1 at the tips (the material adds a small ripple by it).
Run: blender -b -P Tools/blender_kid_scarf_rig.py"""
import math
import os

import bmesh
import bpy
from mathutils import Vector

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Saved", "KidProps")
NB = 5   # bones per tail
TAILS = (("a", 0.52, -0.02, 0.03, 0.13, 0.0), ("b", 0.34, -0.065, -0.025, 0.088, 1.9))   # v8: shorter (was knee length)

bpy.ops.wm.read_factory_settings(use_empty=True)


def centre(length, dz, dy, ph, t):
    return Vector((-0.1 - length * t * 0.93, dy + 0.035 * math.sin(t * 3.2 + ph),
                   dz - 0.17 * length * t - 0.09 * t * t + 0.02 * math.sin(t * 5.0 + ph)))


bm = bmesh.new()
dl = bm.verts.layers.deform.verify()
GROUPS = ["scarf_root"] + ["tail_%s_%d" % (n, i) for n, *_ in TAILS for i in range(NB)]


def weigh(v, w):
    for k, x in w.items():
        v[dl][GROUPS.index(k)] = x


for R, z0, h, tilt in ((0.070, 0.0, 0.046, 0.0), (0.080, -0.036, 0.032, 0.14)):
    n, m = 12, 6
    rings = []
    for k in range(n):
        a = k / n * 6.283
        c = Vector((math.cos(a) * R, math.sin(a) * R, z0 + math.cos(a) * tilt * R))
        out = Vector((math.cos(a), math.sin(a), 0))
        ring = []
        for j in range(m):
            v = bm.verts.new(c + out * (0.006 + 0.016 * math.cos(j / m * 6.283)) + Vector((0, 0, h * math.sin(j / m * 6.283))))
            weigh(v, {"scarf_root": 1.0})
            ring.append(v)
        rings.append(ring)
    for k in range(n):
        a, b = rings[k], rings[(k + 1) % n]
        for j in range(m):
            bm.faces.new((a[j], a[(j + 1) % m], b[(j + 1) % m], b[j]))
kn = bmesh.new()
bmesh.ops.create_icosphere(kn, subdivisions=1, radius=1.0)
km = {}
for v in kn.verts:
    nv = bm.verts.new(Vector((v.co.x * 0.05, v.co.y * 0.058, v.co.z * 0.05)) + Vector((-0.09, 0.014, -0.024)))
    weigh(nv, {"scarf_root": 1.0})
    km[v.index] = nv
for f in kn.faces:
    bm.faces.new([km[v.index] for v in f.verts])
kn.free()

for name, length, dz, dy, w, ph in TAILS:
    segs, m = 20, 8
    prev = None
    for i in range(segs + 1):
        t = i / segs
        c = centre(length, dz, dy, ph, t)
        ww = w * (1 - 0.45 * t) / 2
        th = 0.006 * (1 - 0.35 * t)
        slant = -0.06 * max(0.0, (t - 0.93) / 0.07)
        # weights along the chain: bone k covers t in [k/NB, (k+1)/NB]; blend into the next bone near the joint
        f = t * NB
        k = min(int(f), NB - 1)
        frac = f - k
        wts = {"tail_%s_%d" % (name, k): 1.0}
        if frac > 0.6 and k + 1 < NB:
            b = (frac - 0.6) / 0.4 * 0.5
            wts = {"tail_%s_%d" % (name, k): 1 - b, "tail_%s_%d" % (name, k + 1): b}
        elif frac < 0.4 and k > 0:
            b = (0.4 - frac) / 0.4 * 0.5
            wts = {"tail_%s_%d" % (name, k): 1 - b, "tail_%s_%d" % (name, k - 1): b}
        if t < 0.04:
            wts = {"scarf_root": 0.5, "tail_%s_0" % name: 0.5}
        ring = []
        for j in range(m):
            a = j / m * 6.283
            zz = math.cos(a) * ww
            q = zz / max(ww, 1e-4)
            cup = 0.012 * (q * q - 0.4) * (1 - 0.5 * t)                     # v6: cloth curves across its width
            cup += 0.007 * math.sin(t * 17.0 + q * 1.4 + ph) * (0.4 + 0.6 * t)  # v8: soft folds running down the tail
            v = bm.verts.new(c + Vector((slant * (q + 1) / 2, math.sin(a) * th + cup, zz)))
            weigh(v, wts)
            ring.append(v)
        if prev:
            for j in range(m):
                bm.faces.new((prev[j], prev[(j + 1) % m], ring[(j + 1) % m], ring[j]))
        else:
            bm.faces.new(list(reversed(ring)))
        prev = ring
    bm.faces.new(prev)

me = bpy.data.meshes.new("SK_Kid_ScarfRig")
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
bm.to_mesh(me)
bm.free()
me.materials.append(bpy.data.materials.new("Scarf"))
for p in me.polygons:
    p.use_smooth = True                                   # v6: soft cloth, no hard facets
col = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
for loop in me.loops:
    co = me.vertices[loop.vertex_index].co
    col.data[loop.index].color = (max(0.0, min(1.0, (-co.x - 0.08) / 0.55)), 0.0, 0.0, 1.0)

# armature
ad = bpy.data.armatures.new("Armature")
arm = bpy.data.objects.new("Armature", ad)
bpy.context.scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
root = ad.edit_bones.new("scarf_root")
root.head, root.tail = Vector((0, 0, 0)), Vector((-0.05, 0, 0))
for name, length, dz, dy, w, ph in TAILS:
    parent = root
    pts = [centre(length, dz, dy, ph, i / NB) for i in range(NB + 1)]
    pts.append(pts[-1] + (pts[-1] - pts[-2]) * 0.5)
    for i in range(NB + 1):
        b = ad.edit_bones.new("tail_%s_%d" % (name, i))
        b.head, b.tail = pts[i], pts[i + 1]
        b.parent = parent
        b.use_connect = False
        parent = b
bpy.ops.object.mode_set(mode="OBJECT")

ob = bpy.data.objects.new("SK_Kid_ScarfRig", me)
bpy.context.scene.collection.objects.link(ob)
for g in GROUPS:
    ob.vertex_groups.new(name=g)
ob.parent = arm
ob.modifiers.new("Armature", "ARMATURE").object = arm
bpy.context.view_layer.objects.active = ob
ob.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
bpy.ops.object.mode_set(mode="OBJECT")
# x100 -> cm (Unreal reads raw values as cm), as for the outfit
bpy.ops.object.select_all(action="DESELECT")
arm.select_set(True)
ob.select_set(True)
arm.scale = (100.0, 100.0, 100.0)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
bpy.context.scene.unit_settings.scale_length = 0.01
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, "SK_Kid_ScarfRig.fbx"), use_selection=True,
                         object_types={"ARMATURE", "MESH"}, mesh_smooth_type="FACE", add_leaf_bones=False,
                         bake_anim=False, primary_bone_axis="Y", secondary_bone_axis="X", colors_type="LINEAR")
print("SCARF_RIG", len(me.polygons), "faces", len(ad.bones), "bones", [round(x, 1) for x in ob.dimensions])
