"""Blender script: LOW-POLY haunted swamp-forest kit for Hollowlight (faceted, flat-shaded; the lighting and fog do the
mood). Exports FBX (metres) to Saved/ForestProps/; Unreal imports at x100 with the FBX normals kept (hard facets).
Material slots by name: "Dark" (trunks, rocks), "Glow" (eyes, lantern glass, mushroom caps), "Leaf" (orange leaves).
  SM_LP_Tree_A/B/C/D   tall straight-ish trunks (6 sides) with angular bare branches; A/B 16-18 m, C leaning, D thin
  SM_LP_Snag           small bare twig bush / dead sapling
  SM_LP_Rock_A/B/C/D   faceted boulders (0.6 - 2.5 m)
  SM_LP_Bank           8 x 4 m faceted rock bank, flat-ish walkable top at z=0.4, 2 m deep
  SM_LP_Spikes         spiky grass clump (thin 3-sided spikes)
  SM_LP_Leaf           single fallen leaf (floats on the water)
  SM_LP_Ruin           broken wall and a stub of a tower, far-background silhouette
  SM_LP_Watcher        hunched shape with two glowing eyes, half lost in the fog
  SM_LP_LanternPost    post + crossbeam + lantern (glass = Glow)
  SM_LP_Mushrooms      cluster of 6-sided cone-cap mushrooms (caps = Glow)
Run: blender -b -P Tools/blender_forest_props.py
"""
import math
import os
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Saved", "ForestProps")
os.makedirs(OUT, exist_ok=True)
SLOTS = ("Dark", "Glow", "Leaf")


class Kit:
    """Collects faceted geometry into one bmesh with per-face material index."""

    def __init__(self):
        self.bm = bmesh.new()

    def ring(self, c, d, r, sides, twist):
        d = d.normalized()
        a = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
        u = d.cross(a).normalized()
        v = d.cross(u).normalized()
        return [self.bm.verts.new(c + (u * math.cos(twist + k / sides * 6.283) + v * math.sin(twist + k / sides * 6.283)) * r)
                for k in range(sides)]

    def limb(self, pts, radii, sides=6, slot=0, cap=True, twist=0.0):
        rings = []
        for i, (p, r) in enumerate(zip(pts, radii)):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])
            rings.append(self.ring(p, d, max(r, 0.004), sides, twist))
        for a, b in zip(rings, rings[1:]):
            for k in range(sides):
                f = self.bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
                f.material_index = slot
        if cap:
            tip = self.bm.verts.new(pts[-1] + (pts[-1] - pts[-2]).normalized() * radii[-1])
            for k in range(sides):
                self.bm.faces.new((rings[-1][k], rings[-1][(k + 1) % sides], tip)).material_index = slot
            f = self.bm.faces.new(list(reversed(rings[0])))
            f.material_index = slot

    def blob(self, loc, size, subdiv=1, jitter=0.18, seed=0, slot=0, flat_top=None):
        rng = random.Random(seed)
        tmp = bmesh.new()
        bmesh.ops.create_icosphere(tmp, subdivisions=subdiv, radius=1.0)
        for v in tmp.verts:
            v.co *= 1 + rng.uniform(-jitter, jitter)
            v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
            if flat_top is not None and v.co.z > flat_top * size[2]:
                v.co.z = flat_top * size[2] + rng.uniform(-0.02, 0.02) * size[2]
            v.co += Vector(loc)
        self.merge(tmp, slot)

    def box(self, loc, size, rot=(0, 0, 0), slot=0):
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0)
        m = Matrix.Translation(Vector(loc)) @ (Matrix.Rotation(rot[2], 4, "Z") @ Matrix.Rotation(rot[1], 4, "Y")
                                               @ Matrix.Rotation(rot[0], 4, "X")) @ Matrix.Diagonal((*size, 1))
        bmesh.ops.transform(tmp, matrix=m, verts=tmp.verts)
        self.merge(tmp, slot)

    def merge(self, tmp, slot):
        me = bpy.data.meshes.new("tmp")
        tmp.to_mesh(me)
        tmp.free()
        for p in me.polygons:
            p.material_index = slot
        self.bm.from_mesh(me)
        bpy.data.meshes.remove(me)

    def export(self, name):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        me = bpy.data.meshes.new(name)
        self.bm.normal_update()
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces[:])
        self.bm.to_mesh(me)
        for s in SLOTS:
            me.materials.append(bpy.data.materials.get(s) or bpy.data.materials.new(s))
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        # drop unused slots so Unreal only sees the ones this mesh uses
        used = sorted({p.material_index for p in me.polygons})
        for i in reversed(range(len(SLOTS))):
            if i not in used:
                ob.active_material_index = i
                bpy.ops.object.material_slot_remove()
        for p in me.polygons:
            p.use_smooth = False
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
        bpy.ops.object.mode_set(mode="OBJECT")
        bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, name + ".fbx"), use_selection=True,
                                 apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False,
                                 bake_space_transform=True, axis_forward="-Y", axis_up="Z")
        print("EXPORTED", name, len(me.polygons), "faces", [round(v, 1) for v in ob.dimensions])


def bent(rng, start, d, length, segs, wobble):
    pts = [start.copy()]
    d = d.normalized()
    for i in range(segs):
        d = (d + Vector((rng.uniform(-wobble, wobble), rng.uniform(-wobble, wobble) * 0.4, rng.uniform(-wobble, wobble) * 0.5))).normalized()
        pts.append(pts[-1] + d * (length / segs))
    return pts


def branch(kit, rng, start, d, length, radius, depth):
    pts = bent(rng, start, d, length, 2 if depth else 1, 0.35)
    kit.limb(pts, [radius * (1 - 0.8 * i / (len(pts) - 1)) for i in range(len(pts))], sides=4 if radius < 0.12 else 5,
             twist=rng.uniform(0, 1))
    if depth > 0:
        for _ in range(rng.randint(1, 2)):
            p = pts[1]
            nd = d + Vector((rng.uniform(-1, 1), rng.uniform(-.3, .3), rng.uniform(0.2, 0.9)))
            branch(kit, rng, p, nd, length * rng.uniform(0.4, 0.6), radius * 0.55, depth - 1)


def tree(name, seed, height, radius, lean=0.0, limbs=(3, 5), low=0.45):
    rng = random.Random(seed)
    kit = Kit()
    segs = 5
    pts = bent(rng, Vector((0, 0, -0.8)), Vector((lean, 0, 1)), height, segs, 0.07)
    radii = [radius * (1.0 - 0.6 * i / segs) for i in range(segs + 1)]
    radii[0] *= 1.35
    kit.limb(pts, radii, sides=6, twist=rng.uniform(0, 1))
    for k in range(4):  # root flares
        a = k * 1.571 + rng.uniform(-.3, .3)
        out = Vector((math.cos(a), math.sin(a) * 0.8, 0))
        kit.limb([Vector((0, 0, 0.9)) + out * radius * 0.3, out * radius * 1.6 + Vector((0, 0, 0.1)),
                  out * radius * 2.8 + Vector((0, 0, -0.5))], [radius * 0.45, radius * 0.3, radius * 0.08], sides=4)
    for k in range(rng.randint(*limbs)):
        t = rng.uniform(low, 0.92)
        i = min(segs - 1, int(t * segs))
        p = pts[i].lerp(pts[i + 1], t * segs - i)
        side = 1 if k % 2 == 0 else -1
        d = Vector((side * rng.uniform(0.6, 1.2), rng.uniform(-.5, .5), rng.uniform(0.35, 1.0)))
        branch(kit, rng, p, d, height * rng.uniform(0.18, 0.3), radius * (1 - 0.6 * t) * 0.55, 2)
    kit.export(name)


def snag():
    rng = random.Random(4)
    kit = Kit()
    for k in range(3):
        branch(kit, rng, Vector((rng.uniform(-.2, .2), 0, 0)), Vector((rng.uniform(-.5, .5), 0, 1)), rng.uniform(1.0, 1.8), 0.05, 2)
    kit.export("SM_LP_Snag")


def rocks():
    for name, seed, size, top in (("SM_LP_Rock_A", 1, (1.2, 0.9, 0.6), 0.55), ("SM_LP_Rock_B", 2, (0.6, 0.5, 0.35), None),
                                  ("SM_LP_Rock_C", 3, (2.4, 1.6, 1.1), 0.6), ("SM_LP_Rock_D", 4, (1.6, 1.2, 1.4), 0.7)):
        kit = Kit()
        kit.blob((0, 0, size[2] * 0.25), size, subdiv=2, jitter=0.16, seed=seed, flat_top=top)
        kit.export(name)


def bank():
    """Walkable rock shelf: low-poly heightfield top with a broken rim, sides going 2 m down."""
    rng = random.Random(11)
    kit = Kit()
    bm = kit.bm
    nx, ny = 9, 4
    top = {}
    for i in range(nx):
        for j in range(ny):
            x = i * 1.0
            y = -2 + j * (4 / (ny - 1))
            z = 0.4 + rng.uniform(-0.05, 0.05)
            if j in (0, ny - 1):
                y += math.copysign(rng.uniform(0.0, 0.35), y)
                z -= rng.uniform(0.1, 0.3)
            if i in (0, nx - 1):
                z -= 0.15
            top[i, j] = bm.verts.new((x, y, z))
    for i in range(nx - 1):
        for j in range(ny - 1):
            bm.faces.new((top[i, j], top[i + 1, j], top[i + 1, j + 1], top[i, j + 1]))
    edge = [top[i, 0] for i in range(nx)] + [top[nx - 1, j] for j in range(1, ny)] + \
           [top[i, ny - 1] for i in reversed(range(nx - 1))] + [top[0, j] for j in reversed(range(1, ny - 1))]
    low = [bm.verts.new((v.co.x * 1.0 + (0.3 if v.co.x > 4 else -0.3) * (v.co.x in (0, 8)),
                         v.co.y * 1.12, -1.6)) for v in edge]
    for k in range(len(edge)):
        bm.faces.new((edge[k], low[k], low[(k + 1) % len(edge)], edge[(k + 1) % len(edge)]))
    bm.faces.new(low)
    kit.export("SM_LP_Bank")


def spikes():
    rng = random.Random(6)
    kit = Kit()
    for k in range(7):
        b = Vector((rng.uniform(-.25, .25), rng.uniform(-.1, .1), -0.05))
        d = Vector((rng.uniform(-.5, .5), rng.uniform(-.2, .2), 1)).normalized()
        L = rng.uniform(0.35, 0.9)
        kit.limb([b, b + d * L * 0.6 + Vector((d.x * .15, 0, 0)), b + d * L + Vector((d.x * .35, 0, -.05))],
                 [0.035, 0.02, 0.002], sides=3, cap=False)
    kit.export("SM_LP_Spikes")


def leaf():
    kit = Kit()
    bm = kit.bm
    vs = [bm.verts.new(p) for p in ((0, 0, 0), (0.06, 0.035, 0.005), (0.13, 0.0, 0.01), (0.06, -0.04, 0.004))]
    bm.faces.new(vs).material_index = 2
    kit.export("SM_LP_Leaf")


def ruin():
    rng = random.Random(8)
    kit = Kit()
    x = 0.0
    while x < 9:
        w = rng.uniform(0.8, 1.6)
        h = rng.uniform(1.2, 3.2) if not (3.5 < x < 5) else rng.uniform(0.3, 0.8)
        kit.box((x + w / 2, 0, h / 2), (w, 0.7, h), rot=(0, rng.uniform(-.03, .03), 0))
        x += w
    kit.box((6.6, 0.2, 2.6), (2.2, 1.8, 5.2))           # tower stub
    kit.box((6.6, 0.2, 5.35), (2.5, 2.1, 0.3))
    kit.box((1.2, -0.4, 4.0), (0.5, 0.5, 1.4), rot=(0, 0.2, 0))  # small statue / pillar
    kit.export("SM_LP_Ruin")


def watcher():
    kit = Kit()
    kit.blob((0, 0, 2.2), (2.4, 1.8, 2.6), subdiv=1, jitter=0.15, seed=5)
    kit.blob((0.3, 0, 4.9), (1.3, 1.1, 1.0), subdiv=1, jitter=0.12, seed=6)
    for x in (-0.25, 0.85):
        kit.blob((x, 0, 5.0), (0.16, 1.25, 0.16), subdiv=1, jitter=0.0, seed=7, slot=1)
    kit.export("SM_LP_Watcher")


def lantern_post():
    kit = Kit()
    kit.box((0, 0, 1.45), (0.18, 0.18, 2.9))
    kit.box((0.5, 0, 2.75), (1.3, 0.14, 0.14))
    kit.box((0.22, 0, 2.45), (0.6, 0.1, 0.1), rot=(0, math.radians(-40), 0))
    lx, cy = 1.0, 2.05
    kit.limb([Vector((lx, 0, 2.68)), Vector((lx, 0, cy + 0.3))], [0.012, 0.012], sides=3, cap=False)
    kit.limb([Vector((lx, 0, cy + 0.2)), Vector((lx, 0, cy + 0.34))], [0.2, 0.04], sides=4, twist=0.785)
    kit.box((lx, 0, cy - 0.2), (0.28, 0.28, 0.05))
    for dx in (-0.12, 0.12):
        for dy in (-0.12, 0.12):
            kit.box((lx + dx, dy, cy), (0.03, 0.03, 0.4))
    kit.box((lx, 0, cy), (0.21, 0.21, 0.34), slot=1)
    kit.export("SM_LP_LanternPost")


def mushrooms():
    rng = random.Random(3)
    kit = Kit()
    for k in range(5):
        b = Vector((rng.uniform(-.3, .3), rng.uniform(-.15, .15), 0))
        h = rng.uniform(0.12, 0.42)
        kit.limb([b, b + Vector((rng.uniform(-.04, .04), 0, h))], [0.04, 0.03], sides=5, cap=False)
        r = rng.uniform(0.09, 0.18) * (0.6 + h)
        kit.limb([b + Vector((0, 0, h - 0.02)), b + Vector((0, 0, h + r * 0.6))], [r, 0.01], sides=6, slot=1)
    kit.export("SM_LP_Mushrooms")


def reeds():
    rng = random.Random(19)
    kit = Kit()
    for k in range(16):
        b = Vector((rng.uniform(-.35, .35), rng.uniform(-.2, .2), -0.1))
        d = Vector((rng.uniform(-.25, .25), rng.uniform(-.1, .1), 1)).normalized()
        L = rng.uniform(0.7, 1.7)
        tip = b + d * L + Vector((d.x * 0.3, 0, -0.08)) * L
        kit.limb([b, b + d * L * 0.6, tip], [0.018, 0.012, 0.002], sides=3, cap=False)
        if rng.random() < 0.3:  # cattail head
            h = b + d * L * 0.75
            kit.limb([h, h + d * 0.16], [0.03, 0.025], sides=4)
    kit.export("SM_LP_Reeds")


def fallen_log():
    rng = random.Random(23)
    kit = Kit()
    pts = [Vector((0, 0, 0.25)), Vector((1.6, 0.1, 0.3)), Vector((3.2, -0.05, 0.22)), Vector((4.6, 0.05, 0.3))]
    kit.limb(pts, [0.42, 0.38, 0.34, 0.3], sides=7, twist=0.3)
    # jagged broken end
    for k in range(5):
        a = k / 5 * 6.283
        b = Vector((4.6, math.cos(a) * 0.22, 0.3 + math.sin(a) * 0.22))
        kit.limb([b, b + Vector((rng.uniform(0.2, 0.45), math.cos(a) * 0.05, math.sin(a) * 0.05))], [0.1, 0.01], sides=3)
    for k in range(4):  # broken branch stubs
        x = rng.uniform(0.5, 4.0)
        d = Vector((rng.uniform(-.3, .6), rng.uniform(-.6, .6), 1)).normalized()
        b = Vector((x, 0, 0.6))
        kit.limb([b, b + d * rng.uniform(0.5, 1.4)], [0.1, 0.03], sides=4)
    for k in range(3):  # root fan at the thick end
        a = rng.uniform(1.6, 4.6)
        kit.limb([Vector((0, 0, 0.25)), Vector((-0.5, math.sin(a) * 0.6, 0.2 + math.cos(a) * 0.4)),
                  Vector((-1.0, math.sin(a) * 1.1, 0.0 + math.cos(a) * 0.6))], [0.2, 0.12, 0.02], sides=4)
    kit.export("SM_LP_FallenLog")


def broken_branch():
    rng = random.Random(29)
    kit = Kit()
    branch(kit, rng, Vector((0, 0, 0.05)), Vector((1, 0, 0.15)), 2.4, 0.09, 2)
    kit.export("SM_LP_BrokenBranch")


def watchtower():
    kit = Kit()
    H = 9.0
    for sx in (-1, 1):
        for sy in (-1, 1):
            kit.limb([Vector((sx * 1.6, sy * 1.6, -1)), Vector((sx * 1.1, sy * 1.1, H))], [0.1, 0.08], sides=4, cap=False)
    for z0, z1 in ((0.0, 3.0), (3.0, 6.0), (6.0, H)):
        for (ax, ay), (bx, by) in ((((-1, -1), (1, -1))), (((1, -1), (1, 1))), (((1, 1), (-1, 1))), (((-1, 1), (-1, -1)))):
            w0 = 1.6 - 0.5 * z0 / H
            w1 = 1.6 - 0.5 * z1 / H
            kit.limb([Vector((ax * w0, ay * w0, z0)), Vector((bx * w1, by * w1, z1))], [0.04, 0.04], sides=3, cap=False)
            kit.limb([Vector((ax * w1, ay * w1, z1)), Vector((bx * w1, by * w1, z1))], [0.05, 0.05], sides=3, cap=False)
    kit.box((0, 0, H + 0.1), (3.0, 3.0, 0.2))                       # platform
    for sx in (-1, 1):                                              # railing
        kit.box((sx * 1.45, 0, H + 0.65), (0.06, 2.9, 0.06))
        kit.box((0, sx * 1.45, H + 0.65), (2.9, 0.06, 0.06))
    kit.box((0, 0, H + 0.2 + 1.1), (2.0, 2.0, 0.6))                 # cabin lower wall
    kit.box((0, 0, H + 0.2 + 2.05), (2.0, 2.0, 0.3))                 # cabin upper wall
    for sx in (-1, 1):
        for sy in (-1, 1):
            kit.box((sx * 0.95, sy * 0.95, H + 1.7), (0.1, 0.1, 1.0))
    kit.box((0, 0, H + 1.65), (1.85, 1.85, 0.75), slot=1)          # lit window band
    kit.limb([Vector((-1.5, -1.5, H + 2.3)), Vector((0, 0, H + 3.1)), Vector((1.5, 1.5, H + 2.3))], [0.04] * 3, sides=3)
    kit.limb([Vector((1.5, -1.5, H + 2.3)), Vector((0, 0, H + 3.1)), Vector((-1.5, 1.5, H + 2.3))], [0.04] * 3, sides=3)
    for a in range(4):                                               # roof
        pass
    kit.blob((0, 0, H + 2.75), (1.7, 1.7, 0.45), subdiv=1, jitter=0.0, seed=1, flat_top=None)
    kit.limb([Vector((0.3, 0.3, H + 3.1)), Vector((0.3, 0.3, H + 5.0))], [0.03, 0.02], sides=3)   # antenna
    kit.export("SM_LP_Watchtower")


def facility():
    rng = random.Random(31)
    kit = Kit()
    kit.box((0, 0, 2.5), (22.0, 9.0, 5.0))                           # long concrete block
    kit.box((-6.0, 0, 5.8), (6.0, 6.0, 1.6))                         # rooftop plant room
    kit.box((5.0, -1.0, 5.4), (3.0, 3.0, 0.8))
    for x in (-9.5, -3.0, 3.5, 9.5):                                 # rooftop vents / pipes
        kit.limb([Vector((x, 2.5, 5.0)), Vector((x, 2.5, 6.4)), Vector((x + 0.6, 2.5, 6.9))], [0.25, 0.25, 0.25], sides=6)
    kit.box((0, 4.6, 2.0), (3.5, 0.4, 4.0))                          # big door frame
    for x in (-8, -4, 4, 8):                                          # dark small windows (unlit)
        kit.box((x, 4.55, 3.4), (1.2, 0.2, 0.6))
    kit.limb([Vector((-11, 0, 5.0)), Vector((-11, 0, 8.5))], [0.08, 0.06], sides=4)   # lamp masts
    kit.limb([Vector((7.5, 3.5, 5.0)), Vector((7.5, 3.5, 8.0))], [0.08, 0.06], sides=4)
    kit.export("SM_LP_Facility")


def pipe_bridge():
    kit = Kit()
    L = 30.0
    kit.limb([Vector((0, 0, 4.2)), Vector((L, 0, 4.2))], [0.55, 0.55], sides=8, cap=True)
    kit.limb([Vector((0, 1.1, 4.0)), Vector((L, 1.1, 4.0))], [0.3, 0.3], sides=6, cap=True)
    kit.box((L / 2, 0.5, 3.5), (L, 2.4, 0.25))                        # walkway deck under the pipes
    for x in range(0, int(L) + 1, 6):
        kit.box((x, 0.5, 1.6), (0.7, 0.7, 4.2))                       # pillars
        kit.box((x, 0.5, 3.2), (0.9, 2.6, 0.4))
    for x in range(0, int(L), 2):                                    # railing posts
        kit.box((x + 0.5, -0.65, 4.0), (0.05, 0.05, 0.9))
    kit.box((L / 2, -0.65, 4.45), (L, 0.05, 0.05))
    kit.export("SM_LP_PipeBridge")


def fence():
    kit = Kit()
    L = 12.0
    for i in range(5):
        x = i * 3.0
        lean = 0.0 if i != 3 else 0.12
        kit.limb([Vector((x, 0, -0.5)), Vector((x + lean, 0, 3.0)), Vector((x + lean + 0.25, 0, 3.35))], [0.05, 0.045, 0.04],
                 sides=4, cap=False)
    for z in (0.15, 2.9):
        kit.limb([Vector((0, 0, z)), Vector((L, 0, z))], [0.03, 0.03], sides=3, cap=False)
    for i in range(4):  # a few diagonal wires suggest the chain-link mesh in the fog
        x = i * 3.0
        for k in range(6):
            t = k / 6 * 3.0
            kit.limb([Vector((x + t, 0, 0.15)), Vector((x + min(3.0, t + 2.6), 0, 2.9))], [0.006, 0.006], sides=3, cap=False)
            kit.limb([Vector((x + 3.0 - t, 0, 0.15)), Vector((x + max(0.0, 0.4 - t), 0, 2.9))], [0.006, 0.006], sides=3, cap=False)
    for i in range(18):  # barbed wire on top
        kit.limb([Vector((i * 0.66, 0, 3.2)), Vector((i * 0.66 + 0.33, 0.12, 3.35)), Vector((i * 0.66 + 0.66, 0, 3.2))],
                 [0.012] * 3, sides=3, cap=False)
    kit.box((7.5, 0.05, 1.9), (1.3, 0.05, 1.0))                       # sign plate
    kit.export("SM_LP_Fence")


def warning_lamp():
    kit = Kit()
    kit.blob((0, 0, 0), (0.12, 0.12, 0.12), subdiv=1, jitter=0.0, seed=1, slot=1)
    kit.export("SM_LP_RedLamp")


def searchlight():
    kit = Kit()
    kit.limb([Vector((0, 0, 0)), Vector((0.5, 0, 0))], [0.25, 0.32], sides=8, cap=True)
    kit.box((0.52, 0, 0), (0.05, 0.5, 0.5), slot=1)
    kit.box((-0.05, 0, -0.3), (0.2, 0.2, 0.4))
    kit.export("SM_LP_Searchlight")


reeds()
fallen_log()
broken_branch()
watchtower()
facility()
pipe_bridge()
fence()
warning_lamp()
searchlight()
tree("SM_LP_Tree_A", 11, 17, 0.75)
tree("SM_LP_Tree_B", 23, 18, 0.6, lean=-0.03, limbs=(2, 4), low=0.55)
tree("SM_LP_Tree_C", 37, 11, 0.55, lean=0.25)
tree("SM_LP_Tree_D", 41, 15, 0.35, limbs=(2, 3), low=0.6)
snag()
rocks()
bank()
spikes()
leaf()
ruin()
watcher()
lantern_post()
mushrooms()
print("FOREST_DONE")
