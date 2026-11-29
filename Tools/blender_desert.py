"""Blender script: THE SILENT SANDS kit (chapter 3) - original faceted low-poly desert pieces in the chapter 1 style:
flat-shaded triangles whose light is baked into per-face vertex colours (R = face normal . light, G = up, B = random),
drawn in Unreal by M_LPFacet (ColorDark / ColorMid / ColorLight).

  SM_DS_WalkSand   the sand strip under the walkway: 10 m long (x), 7 m deep (y), top at z 0, a few cm of ripple
  SM_DS_DuneA      a long ridge dune: 24 x 10 m, 3.5 m high, the crest leaning (wind side gentle, slip face steep)
  SM_DS_DuneB      a crescent dune: 16 x 12 m, 4 m high
  SM_DS_DuneLow    a low swell: 18 x 9 m, 1.2 m high (foreground, in front of the path)
  SM_DS_DuneFar    a far range: 80 x 20 m, 14 m high (the horizon layers)
  SM_DS_Spire      a wind-carved rock spire, 7 m high

Metres, +X along the level, +Y toward the game camera, z = 0 at the base. Exports FBX to Saved/Desert/.
Run: blender -b -P Tools/blender_desert.py"""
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


def export(name, bm, slots=("Sand",), seed=1):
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


def grid(sx, sy, nx, ny, height, jitter=0.25, seed=1, skirt=0.6):
    """A height-field sheet sx by sy metres (centred on x, from y -sy/2 to +sy/2) with nx by ny cells, its vertices
    jittered so the triangles read as hand-cut facets; the edge row drops by `skirt` so it sinks into what's behind."""
    rng = random.Random(seed)
    bm = bmesh.new()
    vs = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            u, v = i / nx, j / ny
            x = (u - 0.5) * sx
            y = (v - 0.5) * sy
            edge = i in (0, nx) or j in (0, ny)
            if not edge:
                x += rng.uniform(-jitter, jitter) * sx / nx
                y += rng.uniform(-jitter, jitter) * sy / ny
            z = height(u, v, rng) - (skirt if edge else 0.0)
            row.append(bm.verts.new((x, y, z)))
        vs.append(row)
    for j in range(ny):
        for i in range(nx):
            a, b, c, d = vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]
            if (i + j) % 2:
                bm.faces.new((a, b, c)); bm.faces.new((a, c, d))
            else:
                bm.faces.new((a, b, d)); bm.faces.new((b, c, d))
    return bm


def bump(u, c, w):
    return math.exp(-((u - c) / w) ** 2)


# ---------------------------------------------------------------- the walkway sand: almost flat, soft ripples
def walk_h(u, v, rng):
    # v3 (the user's second picture): big calm planes, not a mosaic of small triangles
    return 0.12 * math.sin(u * 5.5 + v * 1.5) - 0.05 * max(0.0, v - 0.85) / 0.15


export("SM_DS_WalkSand", grid(10.0, 7.0, 4, 3, walk_h, 0.2, 11, skirt=0.5), seed=11)


# ---------------------------------------------------------------- a ridge dune: gentle windward side, steep slip face
def ridge_h(u, v, rng):
    crest = 0.55 + 0.08 * math.sin(u * 5.0)              # the crest line wanders a little
    if v < crest:
        t = v / crest
        prof = t ** 1.6
    else:
        t = (v - crest) / (1.0 - crest)
        prof = max(0.0, 1.0 - t * 1.6) ** 1.2
    ends = math.sin(math.pi * u) ** 0.6
    return 3.5 * prof * ends + rng.uniform(-0.02, 0.02)


export("SM_DS_DuneA", grid(24.0, 10.0, 8, 6, ridge_h, 0.15, 21), seed=21)


# ---------------------------------------------------------------- a crescent dune
def cres_h(u, v, rng):
    x, y = (u - 0.5) * 2.0, (v - 0.5) * 2.0
    horn = 0.35 * x * x                                    # the horns reach back toward +y
    r = math.sqrt(x * x * 0.8 + (y + horn - 0.1) ** 2)
    h = max(0.0, 1.0 - r) ** 1.3
    if y + horn > 0.15:                                    # the slip face in the hollow
        h *= max(0.0, 1.0 - (y + horn - 0.15) * 2.2)
    return 4.0 * h + rng.uniform(-0.02, 0.02)


export("SM_DS_DuneB", grid(16.0, 12.0, 7, 6, cres_h, 0.15, 31), seed=31)


# ---------------------------------------------------------------- a low swell for the foreground
def low_h(u, v, rng):
    return 1.2 * (math.sin(math.pi * u) ** 1.2) * (math.sin(math.pi * v) ** 0.9) * (0.75 + 0.25 * math.sin(u * 7.0)) \
        + rng.uniform(-0.015, 0.015)


export("SM_DS_DuneLow", grid(18.0, 9.0, 7, 4, low_h, 0.2, 41), seed=41)


# ---------------------------------------------------------------- a far range of dunes for the horizon
def far_h(u, v, rng):
    peaks = 0.55 * bump(u, 0.22, 0.12) + 1.0 * bump(u, 0.5, 0.14) + 0.7 * bump(u, 0.78, 0.1) + 0.25
    return 14.0 * peaks * (math.sin(math.pi * v) ** 0.7) + rng.uniform(-0.3, 0.3)


export("SM_DS_DuneFar", grid(80.0, 20.0, 22, 7, far_h, 0.25, 51, skirt=2.0), seed=51)


# ---------------------------------------------------------------- a wind-carved spire (a stack of tilted rough discs)
def spire(name, seed, h=7.0):
    rng = random.Random(seed)
    bm = bmesh.new()
    rings = []
    n = 7
    levels = 6
    for k in range(levels + 1):
        t = k / levels
        r = (1.3 - 0.75 * t) * (0.65 if 0.3 < t < 0.55 else 1.0)       # the wind waist
        cx = 0.25 * math.sin(t * 2.5)
        ring = []
        for i in range(n):
            a = 2 * math.pi * i / n + rng.uniform(-0.2, 0.2)
            rr = r * rng.uniform(0.85, 1.1)
            ring.append(bm.verts.new((cx + math.cos(a) * rr, math.sin(a) * rr * 0.85, t * h + rng.uniform(-0.15, 0.15))))
        rings.append(ring)
    for k in range(levels):
        for i in range(n):
            a, b = rings[k][i], rings[k][(i + 1) % n]
            c, d = rings[k + 1][(i + 1) % n], rings[k + 1][i]
            bm.faces.new((a, b, c, d))
    bm.faces.new(list(reversed(rings[0])))
    top = bm.verts.new((0.25 * math.sin(2.5), 0.0, h + 0.4))
    for i in range(n):
        bm.faces.new((rings[-1][i], rings[-1][(i + 1) % n], top))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    export(name, bm, ("Rock",), seed)


spire("SM_DS_Spire", 61)
print("DESERT KIT", DONE)
