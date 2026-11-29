"""Blender script: the sister's parts for the opening comic (she is the boy's outfit body made taller):
  SM_Sister_Hair  smooth hair cap, long hair down the back, a ponytail tied high and a side-swept fringe.
                  Same space as SM_Kid_Head (metres, +X forward, skull centre at z 0.15), so it attaches with the
                  head's own offset. Slot "Dark".
  SM_Sister_Coat  a long belted coat-dress from the chest to the knees, flared, open slit at the back.
                  Unit-ish: waist ring at z 0, radius 0.13; hem at z -0.42. Slot "Coat", belt slot "Dark".
Exports to Saved/KidProps (imported by Tools/intro_assets_import.py). Run: blender -b -P Tools/blender_sister.py"""
import math
import os
import bmesh
import bpy
from mathutils import Vector

_here = os.path.dirname(os.path.abspath(__file__))
_code = open(os.path.join(_here, "blender_kid.py"), encoding="utf-8").read()
exec(_code[:_code.index("def head():")])
# the boy's head without his hair (skull, face, glowing eyes): the sister wears SM_Sister_Hair on it
_h = _code[_code.index("def head():"):_code.index("def scarf():")]
_h = _h.replace("def head():", "def head_bald():")
_h = _h[:_h.index("    cap = bmesh.new()")] + _h[_h.index("    # eyes:"):]
_h = _h.replace('finish("SM_Kid_Head"', 'finish("SM_Kid_HeadBald"')
exec(_h)


def ell(bm, c, r, slot=0, sub=2):
    t = bmesh.new()
    bmesh.ops.create_icosphere(t, subdivisions=sub, radius=1.0)
    for v in t.verts:
        v.co = Vector((c[0] + v.co.x * r[0], c[1] + v.co.y * r[1], c[2] + v.co.z * r[2]))
    add_bm(bm, t, slot)


def strand(bm, pts, rads, sides=7, slot=0, flat=1.0):
    """A tapered tube through pts (hair tail)."""
    rings = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = Vector((0, 1, 0))
        u = d.cross(a).normalized()
        v = d.cross(u).normalized()
        rings.append([bm.verts.new(p + (u * math.cos(k / sides * 6.283) * flat + v * math.sin(k / sides * 6.283)) * rads[i]) for k in range(sides)])
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(sides):
            bm.faces.new((r0[k], r0[(k + 1) % sides], r1[(k + 1) % sides], r1[k])).material_index = slot
    tip = bm.verts.new(pts[-1] + (pts[-1] - pts[-2]).normalized() * rads[-1])
    for k in range(sides):
        bm.faces.new((rings[-1][k], rings[-1][(k + 1) % sides], tip)).material_index = slot
    c0 = bm.verts.new(pts[0])
    for k in range(sides):
        bm.faces.new((rings[0][(k + 1) % sides], rings[0][k], c0)).material_index = slot


def bez(p0, p1, p2, n):
    return [p0 * (1 - t) ** 2 + p1 * 2 * t * (1 - t) + p2 * t * t for t in (i / (n - 1) for i in range(n))]


def hair():
    new_scene()
    bm = bmesh.new()
    # cap: a little bigger than the skull, low at the back, clear of the face
    cap = bmesh.new()
    bmesh.ops.create_icosphere(cap, subdivisions=3, radius=1.0)
    kill = []
    for v in cap.verts:
        v.co = Vector((v.co.x * 0.168, v.co.y * 0.16, v.co.z * 0.172))
        v.co.z += 0.155
        if v.co.x > 0.07 and v.co.z < 0.2:
            kill.append(v)
    bmesh.ops.delete(cap, geom=kill, context="VERTS")
    add_bm(bm, cap, 0)
    # long hair down the back to the shoulders
    for y in (-0.105, -0.06, -0.02, 0.02, 0.06, 0.105):
        pts = bez(Vector((-0.06, y, 0.25)), Vector((-0.2, y * 1.2, 0.1)), Vector((-0.14, y * 1.3, -0.1)), 7)
        strand(bm, pts, [0.07, 0.085, 0.08, 0.07, 0.058, 0.04, 0.015], flat=0.55)
    # the ponytail: tied high at the back, falling and curling out
    tie = Vector((-0.15, 0.0, 0.27))
    ell(bm, tie, (0.03, 0.035, 0.03), 0, 1)
    pts = bez(tie, Vector((-0.34, 0.0, 0.3)), Vector((-0.3, 0.0, -0.04)), 9)
    strand(bm, pts, [0.045, 0.06, 0.065, 0.06, 0.052, 0.042, 0.03, 0.018, 0.006], flat=0.85)
    # side-swept fringe across the forehead
    for i, (y0, y1) in enumerate(((0.11, -0.02), (0.06, -0.08), (0.0, -0.12))):
        pts = bez(Vector((0.08, y0, 0.31)), Vector((0.17, (y0 + y1) / 2, 0.27)), Vector((0.155, y1, 0.215 - i * 0.012)), 6)
        strand(bm, pts, [0.03, 0.034, 0.03, 0.024, 0.016, 0.006], sides=6, flat=0.45)
    # locks in front of the ears
    for y in (-1, 1):
        pts = bez(Vector((0.03, y * 0.14, 0.24)), Vector((0.06, y * 0.165, 0.12)), Vector((0.05, y * 0.145, 0.02)), 6)
        strand(bm, pts, [0.03, 0.035, 0.032, 0.026, 0.016, 0.006], sides=6, flat=0.5)
    finish("SM_Sister_Hair", bm, ["Dark"])


def coat():
    new_scene()
    bm = bmesh.new()
    sides, rows = 14, 7
    # (z, radius x, radius y): chest -> waist -> hem, flaring
    prof = [(0.2, 0.11, 0.15), (0.1, 0.1, 0.135), (0.0, 0.1, 0.13), (-0.1, 0.13, 0.16), (-0.22, 0.17, 0.2), (-0.33, 0.2, 0.235), (-0.42, 0.22, 0.255)]
    rings = []
    for z, rx, ry in prof:
        ring = []
        for k in range(sides):
            a = k / sides * 6.283
            ring.append(bm.verts.new((math.cos(a) * rx, math.sin(a) * ry, z)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for k in range(sides):
            if i >= 4 and k == sides // 2:          # a slit at the back of the skirt
                continue
            bm.faces.new((rings[i][k], rings[i][(k + 1) % sides], rings[i + 1][(k + 1) % sides], rings[i + 1][k])).material_index = 0
    # belt
    belt = bmesh.new()
    bmesh.ops.create_cone(belt, cap_ends=False, segments=sides, radius1=0.106, radius2=0.106, depth=0.035)
    for v in belt.verts:
        v.co.x *= 1.04
        v.co.y *= 1.32
    add_bm(bm, belt, 1)
    finish("SM_Sister_Coat", bm, ["Coat", "Dark"])


head_bald()
hair()
coat()
print("SISTER_DONE")
