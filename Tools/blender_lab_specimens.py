"""Blender script: the lab's specimen tubes and what floats in them (an original, thin, big-skulled creature).
Exports FBX (metres) to Saved/LabSpecimens/:
  SM_LabTube      plinth + cap (Metal), red light bars (Red), glass wall (Glass), liquid column (Liquid),
                  cables from the cap up to the ceiling (8 m), two feed wires hanging into the liquid
  SM_Specimen_A   hunched, long arms down to the floor of the tube      (all: Flesh body, Eye dark sockets)
  SM_Specimen_B   standing, arms a little out, head tilted
  SM_Specimen_C   curled up, floating
  SM_LabMonitor   pedestal + monitor frame (Metal)
  SM_LabScreen    1 x 1 quad facing +X with 0..1 UVs (the body-scan screen)
Bodies are built from a joint tree with Blender's Skin modifier + subdivision (smooth); ribs are thin rings.
+X = forward, +Z = up, everything stands on z = 0 at the origin.
Run: blender -b -P Tools/blender_lab_specimens.py"""
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Saved", "LabSpecimens")
os.makedirs(OUT, exist_ok=True)
SLOTS = ("Metal", "Red", "Glass", "Liquid", "Flesh", "Eye", "Screen")
METAL, RED, GLASS, LIQUID, FLESH, EYE, SCREEN = range(7)
SMOOTH = {GLASS, LIQUID, FLESH, EYE}
V = Vector


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


class Kit:
    def __init__(self):
        self.bm = bmesh.new()

    def merge_mesh(self, me, slot=None):
        if slot is not None:
            for p in me.polygons:
                p.material_index = slot
        self.bm.from_mesh(me)

    def merge(self, tmp, slot):
        me = bpy.data.meshes.new("tmp")
        tmp.to_mesh(me)
        tmp.free()
        self.merge_mesh(me, slot)
        bpy.data.meshes.remove(me)

    def cyl(self, z0, z1, r, sides=24, slot=METAL, caps=True, r1=None):
        tmp = bmesh.new()
        r1 = r if r1 is None else r1
        lo = [tmp.verts.new((math.cos(i / sides * 6.2832) * r, math.sin(i / sides * 6.2832) * r, z0)) for i in range(sides)]
        hi = [tmp.verts.new((math.cos(i / sides * 6.2832) * r1, math.sin(i / sides * 6.2832) * r1, z1)) for i in range(sides)]
        for i in range(sides):
            j = (i + 1) % sides
            tmp.faces.new((lo[i], lo[j], hi[j], hi[i]))
        if caps:
            tmp.faces.new(list(reversed(lo)))
            tmp.faces.new(hi)
        self.merge(tmp, slot)

    def box(self, loc, size, yaw=0.0, slot=METAL):
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0)
        m = Matrix.Translation(V(loc)) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Diagonal((*size, 1))
        bmesh.ops.transform(tmp, matrix=m, verts=tmp.verts)
        self.merge(tmp, slot)

    def tube(self, pts, r, sides=6, slot=METAL):
        """thin tube along points (cables, wires, ribs)"""
        tmp = bmesh.new()
        rings = []
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            a = V((0, 0, 1)) if abs(d.z) < 0.9 else V((1, 0, 0))
            u = d.cross(a).normalized()
            w = d.cross(u).normalized()
            rings.append([tmp.verts.new(p + (u * math.cos(k / sides * 6.2832) + w * math.sin(k / sides * 6.2832)) * r)
                          for k in range(sides)])
        for a, b in zip(rings, rings[1:]):
            for k in range(sides):
                tmp.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
        tmp.faces.new(list(reversed(rings[0])))
        tmp.faces.new(rings[-1])
        self.merge(tmp, slot)

    def ellipsoid(self, loc, size, slot):
        tmp = bmesh.new()
        bmesh.ops.create_uvsphere(tmp, u_segments=12, v_segments=8, radius=1.0)
        bmesh.ops.transform(tmp, matrix=Matrix.Translation(V(loc)) @ Matrix.Diagonal((*size, 1)), verts=tmp.verts)
        self.merge(tmp, slot)

    def export(self, name, smart_uv=True):
        me = bpy.data.meshes.new(name)
        self.bm.normal_update()
        self.bm.to_mesh(me)
        self.bm.free()
        for s in SLOTS:
            me.materials.append(bpy.data.materials.get(s) or bpy.data.materials.new(s))
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        for o in bpy.context.scene.objects:
            o.select_set(o == ob)
        bpy.context.view_layer.objects.active = ob
        used = sorted({p.material_index for p in me.polygons})
        for i in reversed(range(len(SLOTS))):
            if i not in used:
                ob.active_material_index = i
                bpy.ops.object.material_slot_remove()
        keep = [SLOTS.index(m.name.split(".")[0]) for m in me.materials]
        for p in me.polygons:
            p.use_smooth = keep[p.material_index] in SMOOTH
        if smart_uv:
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
            bpy.ops.object.mode_set(mode="OBJECT")
        bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, name + ".fbx"), use_selection=True,
                                 apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False,
                                 bake_space_transform=True, axis_forward="-Y", axis_up="Z")
        print("EXPORTED", name, len(me.polygons), "faces", [round(v, 2) for v in ob.dimensions])


# ---------------------------------------------------------------- the tube

def lab_tube():
    reset()
    k = Kit()
    k.cyl(0.0, 0.32, 0.86, sides=16)                                  # plinth
    k.cyl(0.32, 0.42, 0.78, sides=16)
    k.cyl(0.42, 2.62, 0.70, sides=32, slot=GLASS, caps=False)         # glass wall
    k.cyl(0.43, 2.42, 0.665, sides=32, slot=LIQUID)                   # liquid column (top = the surface)
    k.cyl(2.62, 2.74, 0.78, sides=16)                                 # cap
    k.cyl(2.74, 3.02, 0.86, sides=16)
    k.cyl(3.02, 3.12, 0.55, sides=16)
    for i in range(4):                                                # red light bars around plinth and cap
        a = i / 4 * 6.2832 + 0.785
        for z in (0.17, 2.88):
            c = V((math.cos(a) * 0.87, math.sin(a) * 0.87, z))
            k.box(c, (0.03, 0.30, 0.05), yaw=a, slot=RED)
    for i in range(3):                                                # thin struts outside the glass
        a = i / 3 * 6.2832 + 0.3
        k.box((math.cos(a) * 0.74, math.sin(a) * 0.74, 1.52), (0.05, 0.05, 2.2), yaw=a)
    for i in range(5):                                                # cables up to the ceiling, sagging out first
        a = i / 5 * 6.2832 + 0.5
        ox, oy = math.cos(a), math.sin(a)
        pts = []
        for s in range(13):
            t = s / 12
            out = 0.35 + 0.55 * math.sin(t * math.pi * 0.9) * (1 - t * 0.5)
            pts.append(V((ox * out, oy * out, 3.05 + t * 5.1 - 0.5 * math.sin(t * math.pi) ** 2)))
        k.tube(pts, 0.035 + 0.01 * (i % 2), sides=6)
        k.box((ox * 0.45, oy * 0.45, 3.12), (0.12, 0.12, 0.1), yaw=a)   # cable plugs on the cap
    for i in range(2):                                                # feed wires hanging into the liquid
        a = 1.2 + i * 2.5
        top = V((math.cos(a) * 0.3, math.sin(a) * 0.3, 2.62))
        k.tube([top, top + V((0.05, 0.02, -0.4)), top + V((0.1, -0.04, -0.75)), top + V((0.12, 0.0, -0.95))], 0.012, sides=5)
    k.export("SM_LabTube")


# ---------------------------------------------------------------- the creature

BASE_RADII = {
    "pelvis": 0.085, "spine": 0.055, "chest": 0.10, "neck": 0.03, "jaw": 0.05, "skull": 0.12, "crown": 0.135,
    "sh": 0.05, "el": 0.028, "wr": 0.022, "hip": 0.06, "kn": 0.038, "an": 0.026, "toe": 0.018,
}


def body(name, j, ribs_axis=True):
    """j: joint name -> position (L/R pairs end in _l/_r; fingers 'f{n}_l' are tips, mid points made here)."""
    reset()
    verts, edges, radii = [], [], []

    def add(p, r):
        verts.append(V(p))
        radii.append(r)
        return len(verts) - 1

    idx = {}
    for n in ("pelvis", "spine", "chest", "neck", "jaw", "skull", "crown"):
        idx[n] = add(j[n], BASE_RADII[n])
    for a, b in (("pelvis", "spine"), ("spine", "chest"), ("chest", "neck"), ("neck", "jaw"), ("jaw", "skull"), ("skull", "crown")):
        edges.append((idx[a], idx[b]))
    for s in ("_l", "_r"):
        for n in ("sh", "el", "wr", "hip", "kn", "an", "toe"):
            idx[n + s] = add(j[n + s], BASE_RADII[n])
        for a, b in (("chest", "sh" + s), ("sh" + s, "el" + s), ("el" + s, "wr" + s),
                     ("pelvis", "hip" + s), ("hip" + s, "kn" + s), ("kn" + s, "an" + s), ("an" + s, "toe" + s)):
            edges.append((idx[a if a in idx else a], idx[b]))
        wr = V(j["wr" + s])
        for f in range(3):                                            # three long clawed fingers
            tip = V(j["f%d%s" % (f, s)])
            mid = wr + (tip - wr) * 0.5 + (tip - wr).cross(V((0, 0, 1))).normalized() * 0.0
            m = add(mid, 0.012)
            t = add(tip, 0.004)
            edges.append((idx["wr" + s], m))
            edges.append((m, t))

    me = bpy.data.meshes.new(name + "_skel")
    me.from_pydata([tuple(v) for v in verts], edges, [])
    ob = bpy.data.objects.new(name + "_skel", me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    mod = ob.modifiers.new("Skin", "SKIN")
    mod.use_smooth_shade = True
    for i, sv in enumerate(me.skin_vertices[0].data):
        sv.radius = (radii[i], radii[i])
    me.skin_vertices[0].data[idx["pelvis"]].use_root = True
    sub = ob.modifiers.new("Sub", "SUBSURF")
    sub.levels = 2
    bpy.ops.object.modifier_apply(modifier="Skin")
    bpy.ops.object.modifier_apply(modifier="Sub")

    k = Kit()
    k.merge_mesh(ob.data, FLESH)
    bpy.data.objects.remove(ob)

    # ribs: rings around the chest, across the torso axis, a little proud of the skin
    spine, chest = V(j["spine"]), V(j["chest"])
    ax = (chest - spine).normalized()
    side = V((0, 1, 0))
    fwd = side.cross(ax).normalized()
    for i in range(4):
        c = spine + (chest - spine) * (0.35 + i * 0.22)
        t = 0.35 + i * 0.22
        rx = ry = 0.055 + 0.045 * min(t, 1.0) + 0.006
        for sgn in (-1, 1):
            pts = []
            for s in range(9):
                th = math.radians(-160 + s * 17.5)                    # from the back round the side to the front
                pts.append(c + fwd * (math.cos(th) * rx) + side * (sgn * abs(math.sin(th)) * ry) - ax * (0.02 * s / 8))
            k.tube(pts, 0.009, sides=5, slot=FLESH)

    # big dark almond eye sockets on the front of the skull
    skull, crown, jaw = V(j["skull"]), V(j["crown"]), V(j["jaw"])
    face_fwd = (skull - crown)
    face_fwd.z = 0
    face_fwd = face_fwd.normalized() if face_fwd.length > 0.01 else V((1, 0, 0))
    for sgn in (-1, 1):
        e = skull + face_fwd * 0.075 + V((0, sgn * 0.05, -0.01))
        k.ellipsoid(e, (0.026, 0.03, 0.042), EYE)
    k.export(name)


def mirror(d):
    """Fill _r joints from _l by flipping Y (for symmetric poses)."""
    out = dict(d)
    for n, p in d.items():
        if n.endswith("_l") and n[:-2] + "_r" not in d:
            out[n[:-2] + "_r"] = (p[0], -p[1], p[2])
    return out


POSE_A = mirror({   # hunched, long arms to the floor of the tube
    "pelvis": (-0.06, 0, 0.62), "spine": (0.04, 0, 0.78), "chest": (0.17, 0, 0.92), "neck": (0.29, 0, 1.0),
    "jaw": (0.36, 0, 1.0), "skull": (0.43, 0, 1.06), "crown": (0.36, 0, 1.22),
    "sh_l": (0.19, 0.16, 0.95), "el_l": (0.30, 0.27, 0.62), "wr_l": (0.40, 0.25, 0.26),
    "f0_l": (0.52, 0.21, 0.03), "f1_l": (0.49, 0.30, 0.02), "f2_l": (0.55, 0.26, 0.07),
    "hip_l": (-0.06, 0.10, 0.60), "kn_l": (0.22, 0.18, 0.46), "an_l": (-0.10, 0.16, 0.12), "toe_l": (0.10, 0.17, 0.02),
})
POSE_B = mirror({   # standing, arms a little out, head tilted
    "pelvis": (0, 0, 0.95), "spine": (0, 0, 1.15), "chest": (0.01, 0, 1.36), "neck": (0.03, 0, 1.53),
    "jaw": (0.06, 0.02, 1.6), "skull": (0.06, 0.04, 1.74), "crown": (-0.08, 0.05, 1.86),
    "sh_l": (0.0, 0.17, 1.43), "el_l": (0.03, 0.33, 1.14), "wr_l": (0.08, 0.40, 0.84),
    "f0_l": (0.13, 0.44, 0.60), "f1_l": (0.08, 0.48, 0.61), "f2_l": (0.15, 0.40, 0.63),
    "hip_l": (0, 0.10, 0.92), "kn_l": (0.08, 0.13, 0.52), "an_l": (-0.06, 0.13, 0.13), "toe_l": (0.12, 0.13, 0.02),
})
POSE_C = mirror({   # curled up, floating
    "pelvis": (0, 0, 1.25), "spine": (0.07, 0, 1.42), "chest": (0.13, 0, 1.58), "neck": (0.22, 0, 1.64),
    "jaw": (0.28, 0, 1.6), "skull": (0.33, 0, 1.53), "crown": (0.30, 0, 1.72),
    "sh_l": (0.13, 0.15, 1.63), "el_l": (0.32, 0.22, 1.48), "wr_l": (0.33, 0.08, 1.30),
    "f0_l": (0.25, 0.02, 1.20), "f1_l": (0.30, -0.01, 1.18), "f2_l": (0.22, 0.05, 1.22),
    "hip_l": (0.0, 0.10, 1.23), "kn_l": (0.34, 0.14, 1.40), "an_l": (0.16, 0.13, 1.06), "toe_l": (0.30, 0.12, 0.98),
})


# ---------------------------------------------------------------- monitor + screen

def monitor():
    reset()
    k = Kit()
    k.box((0, 0, 0.5), (0.45, 0.55, 1.0))                         # pedestal
    k.box((0.02, 0, 1.05), (0.1, 0.12, 0.2))                      # neck
    k.box((0.0, 0, 1.42), (0.08, 0.86, 0.6))                      # monitor frame (screen quad goes in front, +X)
    for i in range(4):
        k.box((0.23, -0.18 + i * 0.12, 0.92), (0.01, 0.06, 0.03), slot=RED if i % 2 else METAL)
    k.export("SM_LabMonitor")


def screen():
    reset()
    me = bpy.data.meshes.new("SM_LabScreen")
    me.from_pydata([(0, -0.5, -0.5), (0, 0.5, -0.5), (0, 0.5, 0.5), (0, -0.5, 0.5)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name="UV")
    # seen from +X, +Y is to the viewer's... left in Blender's right-handed frame; Unreal flips Y, so this reads right
    for li, (u, v) in zip(range(4), ((0, 1), (1, 1), (1, 0), (0, 0))):
        uv.data[li].uv = (u, v)
    k = Kit()
    k.merge_mesh(me, SCREEN)
    k.export("SM_LabScreen", smart_uv=False)


def bubbles():
    """~45 small bubbles at the bottom of the liquid; the material (M_LabBubbles) lifts each one by World Position
    Offset. Vertex colour R = phase, G = speed of each bubble. A zero-area triangle at 2.0 m keeps the bounds tall."""
    import random
    rng = random.Random(11)
    reset()
    bm = bmesh.new()
    col = bm.loops.layers.color.new("Col")
    for i in range(45):
        a, r = rng.uniform(0, 6.2832), 0.55 * math.sqrt(rng.random())
        size = rng.uniform(0.008, 0.026)
        tmp = bmesh.new()
        bmesh.ops.create_icosphere(tmp, subdivisions=1, radius=size)
        bmesh.ops.translate(tmp, vec=V((math.cos(a) * r, math.sin(a) * r, 0.04)), verts=tmp.verts)
        me = bpy.data.meshes.new("b")
        tmp.to_mesh(me)
        tmp.free()
        start = len(bm.faces)
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
        bm.faces.ensure_lookup_table()
        phase, speed = rng.random(), rng.random()
        for f in bm.faces[start:]:
            for lp in f.loops:
                lp[col] = (phase, speed, 0.0, 1.0)
    vs = [bm.verts.new((0, 0, 2.0)), bm.verts.new((0.001, 0, 2.0)), bm.verts.new((0, 0.001, 2.0))]
    bm.faces.new(vs)
    me = bpy.data.meshes.new("SM_LabBubbles")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials.new("Bubble"))
    ob = bpy.data.objects.new("SM_LabBubbles", me)
    bpy.context.scene.collection.objects.link(ob)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    for p in me.polygons:
        p.use_smooth = True
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, "SM_LabBubbles.fbx"), use_selection=True,
                             apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False,
                             bake_space_transform=True, axis_forward="-Y", axis_up="Z", colors_type="LINEAR")
    print("EXPORTED SM_LabBubbles", len(me.polygons))


bubbles()
lab_tube()
body("SM_Specimen_A", POSE_A)
body("SM_Specimen_B", POSE_B)
body("SM_Specimen_C", POSE_C)
monitor()
screen()
print("LAB_SPECIMENS_DONE")
