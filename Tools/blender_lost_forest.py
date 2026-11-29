"""Blender script: THE LOST FOREST asset set - enemies, threats, hazards and chapter environment pieces, low-poly and
faceted like the forest kit (same Kit). Exports FBX (metres) to Saved/LostForest/ as SM_LF_*.
Material slots: "Dark" (body), "Glow" (red lights / eyes), "Leaf" (unused here), "Glow2" (white / cyan / warm lights,
chosen per mesh on import).

Animated enemies come as PARTS with their pivot at the joint (so code can swing legs, spin rotors, turn heads) and as
a posed FULL mesh for props, previews and far-away use.
Conventions: +X = forward (the way the creature faces), +Z = up, full meshes stand on z = 0.
Run: blender -b -P Tools/blender_lost_forest.py"""
import math
import os
import random

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "blender_forest_props.py")
code = open(SRC, encoding="utf-8").read()
exec(code[:code.index("def bent(")])  # Kit, imports

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector, Euler  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Saved", "LostForest")
os.makedirs(OUT, exist_ok=True)
SLOTS = ("Dark", "Glow", "Leaf", "Glow2")
DARK, RED, LEAF, LIGHT = 0, 1, 2, 3
V = Vector
R = math.radians
COUNT = [0]


# ================================================================ helpers
def M(pos=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    """Transform: translate @ rotate (degrees, XYZ) @ scale."""
    if not isinstance(scale, (tuple, list)):
        scale = (scale, scale, scale)
    return Matrix.Translation(V(pos)) @ Euler((R(rot[0]), R(rot[1]), R(rot[2])), "XYZ").to_matrix().to_4x4() \
        @ Matrix.Diagonal((*scale, 1))


def sub(dst, fn, m, *args, **kw):
    """Build fn(kit) into a fresh kit, transform it by m and merge it into dst keeping material slots."""
    k = Kit()  # noqa: F821
    fn(k, *args, **kw)
    bmesh.ops.transform(k.bm, matrix=m, verts=k.bm.verts)
    me = bpy.data.meshes.new("tmp")
    k.bm.to_mesh(me)
    k.bm.free()
    dst.bm.from_mesh(me)
    bpy.data.meshes.remove(me)


def cyl(k, a, b, r, sides=8, slot=DARK, r2=None):
    """Closed cylinder / cone frustum from a to b (flat caps)."""
    a, b = V(a), V(b)
    d = b - a
    tmp = bmesh.new()
    bmesh.ops.create_cone(tmp, cap_ends=True, cap_tris=False, segments=sides, radius1=r,
                          radius2=r if r2 is None else r2, depth=d.length)
    rot = V((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
    bmesh.ops.transform(tmp, matrix=Matrix.Translation((a + b) / 2) @ rot, verts=tmp.verts)
    k.merge(tmp, slot)


def bar(k, a, b, w, h=None, slot=DARK):
    """Square beam from a to b (a 4-sided cylinder turned 45 degrees)."""
    a, b = V(a), V(b)
    d = b - a
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    rot = V((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
    bmesh.ops.transform(tmp, matrix=Matrix.Translation((a + b) / 2) @ rot @ Matrix.Diagonal((w, h or w, d.length, 1)),
                        verts=tmp.verts)
    k.merge(tmp, slot)


def ring(k, c, r, thick, n=14, axis="Z", slot=DARK):
    for i in range(n):
        a0, a1 = i / n * 6.2832, (i + 1.05) / n * 6.2832
        p0 = V((math.cos(a0) * r, math.sin(a0) * r, 0))
        p1 = V((math.cos(a1) * r, math.sin(a1) * r, 0))
        if axis == "X":
            p0, p1 = V((0, p0.x, p0.y)), V((0, p1.x, p1.y))
        elif axis == "Y":
            p0, p1 = V((p0.x, 0, p0.y)), V((p1.x, 0, p1.y))
        bar(k, V(c) + p0, V(c) + p1, thick, slot=slot)


def spike(k, base, tip, r, sides=3, slot=DARK):
    k.limb([V(base), V(tip)], [r, 0.002], sides=sides, slot=slot, cap=False)


def export(k, name):
    k.export(name)
    COUNT[0] += 1


# ================================================================ HOUND family (parts + full)
def hound_body(k, spikes=0, armor=False):
    # lean wolf-like build: high strong shoulders, deep chest, tucked waist, heavy haunches
    k.limb([V((-0.6, 0, 0.05)), V((-0.4, 0, 0.04)), V((-0.12, 0, 0.0)), V((0.18, 0, 0.06)), V((0.45, 0, 0.15)),
            V((0.62, 0, 0.17))], [0.15, 0.18, 0.13, 0.2, 0.23, 0.15], sides=7, twist=0.4)
    k.blob((0.3, 0, -0.1), (0.22, 0.16, 0.2), subdiv=1, jitter=0.14, seed=3)          # deep chest
    k.blob((-0.42, 0, 0.0), (0.2, 0.17, 0.17), subdiv=1, jitter=0.14, seed=5)        # haunches
    for s in (-1, 1):
        k.blob((0.42, s * 0.1, -0.03), (0.11, 0.07, 0.17), subdiv=1, jitter=0.12, seed=7 + s)    # shoulders
        k.blob((-0.42, s * 0.11, -0.07), (0.15, 0.07, 0.18), subdiv=1, jitter=0.12, seed=11 + s)  # thighs
    for i in range(9 + spikes * 6):                                                    # ragged fur ridge
        x = -0.5 + i * (1.05 / (9 + spikes * 6))
        h = 0.05 + 0.04 * (i % 2) + (0.16 if spikes and i % 3 == 0 else 0)
        z = 0.14 + 0.12 * max(0.0, x + 0.2) + (0.06 if x < -0.2 else 0.0)
        spike(k, (x, 0, z), (x - 0.1, 0, z + h), 0.045)
    if armor:
        for x in (-0.25, 0.1, 0.4):
            k.box((x, 0, 0.2), (0.28, 0.42, 0.06), rot=(0, R(-8), 0))
            k.box((x, 0.2, 0.05), (0.26, 0.04, 0.24))
            k.box((x, -0.2, 0.05), (0.26, 0.04, 0.24))


def hound_head(k, collar_lamp=False):
    k.limb([V((-0.06, 0, -0.03)), V((0.18, 0, 0.08))], [0.15, 0.12], sides=6, cap=False)  # thick neck
    k.blob((0.25, 0, 0.11), (0.16, 0.115, 0.12), subdiv=1, jitter=0.1, seed=8)            # skull
    k.limb([V((0.32, 0, 0.12)), V((0.62, 0, 0.05))], [0.09, 0.04], sides=4, twist=0.785)   # long muzzle
    k.limb([V((0.32, 0, 0.01)), V((0.55, 0, -0.05))], [0.055, 0.022], sides=4)            # open jaw
    for i in range(3):                                                                    # fangs
        x = 0.44 + i * 0.055
        for s in (-1, 1):
            spike(k, (x, s * 0.022, 0.07 - i * 0.012), (x + 0.01, s * 0.022, 0.02 - i * 0.012), 0.012, sides=3)
    for s in (-1, 1):
        k.limb([V((0.17, s * 0.07, 0.19)), V((0.1, s * 0.1, 0.38))], [0.06, 0.004], sides=3, cap=False)   # ears
        k.box((0.335, s * 0.078, 0.192), (0.13, 0.06, 0.035), rot=(0, R(-12), R(s * -10)))   # heavy brow
        k.box((0.335, s * 0.08, 0.15), (0.085, 0.05, 0.045), rot=(0, 0, R(s * -10)), slot=LIGHT)    # glowing eye
        k.box((0.33, s * 0.074, 0.11), (0.1, 0.06, 0.03), rot=(0, 0, R(s * -10)))            # cheek under the eye
    if collar_lamp:
        ring(k, (0.02, 0, 0.02), 0.13, 0.035, n=10, axis="X")
        cyl(k, (0.05, 0, -0.12), (0.17, 0, -0.14), 0.05, sides=8)
        cyl(k, (0.17, 0, -0.14), (0.19, 0, -0.145), 0.045, sides=8, slot=LIGHT)


def hound_leg_upper(k):
    k.limb([V((0, 0, 0.04)), V((0.05, 0, -0.16)), V((0, 0, -0.37))], [0.1, 0.07, 0.045], sides=6, cap=False)


def hound_leg_lower(k):
    k.limb([V((0, 0, 0)), V((-0.04, 0, -0.2)), V((0, 0, -0.36))], [0.045, 0.035, 0.03], sides=5, cap=False)
    k.box((0.045, 0, -0.38), (0.14, 0.085, 0.055))
    for s in (-1, 0, 1):
        spike(k, (0.1, s * 0.025, -0.38), (0.16, s * 0.03, -0.4), 0.012)


def hound_tail(k):
    k.limb([V((0, 0, 0)), V((-0.2, 0, -0.06)), V((-0.42, 0, -0.18))], [0.06, 0.05, 0.01], sides=4)


def hound_full(k, pose="run", spikes=0, armor=False, lamp=False):
    body_z = 0.8 if pose != "pounce" else 0.86
    sub(k, hound_body, M((0, 0, body_z), (0, -6 if pose == "pounce" else 0, 0)), spikes, armor)
    sub(k, hound_head, M((0.55, 0, body_z + 0.1), (0, 35 if pose == "sniff" else -12, 0)), lamp)
    sub(k, hound_tail, M((-0.55, 0, body_z + 0.05), (0, -15, 0)))
    swing = {"run": (35, -40, -25, 30), "stand": (0, 0, 0, 0), "pounce": (-50, -50, 60, 50), "sniff": (10, 0, -5, 0)}[pose]
    for i, (x, y) in enumerate(((0.42, 0.12), (0.42, -0.12), (-0.42, 0.12), (-0.42, -0.12))):
        a = swing[(i // 2) * 2 + (i % 2)]
        knee = M((x, y, body_z - 0.05), (0, a, 0)) @ M((0, 0, -0.36))
        sub(k, hound_leg_upper, M((x, y, body_z - 0.05), (0, a, 0)))
        sub(k, hound_leg_lower, knee @ M((0, 0, 0), (0, -a * 0.6 + (25 if x < 0 else -10), 0)))


# ================================================================ DRONES
def rotor(k):
    cyl(k, (0, 0, -0.02), (0, 0, 0.03), 0.025, sides=6)
    for a in (0, 180):
        k.box((math.cos(R(a)) * 0.16, math.sin(R(a)) * 0.16, 0.03), (0.3, 0.035, 0.008), rot=(R(8), 0, R(a)))


def drone_body(k, kind="scout"):
    s = {"scout": 1.0, "search": 1.35, "alarm": 1.15, "snare": 1.25, "heavy": 1.6}[kind]
    k.box((0, 0, 0), (0.32 * s, 0.24 * s, 0.14 * s))
    k.box((-0.05 * s, 0, 0.09 * s), (0.18 * s, 0.16 * s, 0.05 * s))
    for sx in (-1, 1):
        for sy in (-1, 1):
            bar(k, (0, 0, 0.02), (sx * 0.32 * s, sy * 0.32 * s, 0.05 * s), 0.03 * s)
            cyl(k, (sx * 0.32 * s, sy * 0.32 * s, 0.02 * s), (sx * 0.32 * s, sy * 0.32 * s, 0.07 * s), 0.035 * s)
            ring(k, (sx * 0.32 * s, sy * 0.32 * s, 0.07 * s), 0.19, 0.012, n=12)
    k.box((0.165 * s, 0, 0.0), (0.02, 0.06, 0.03), slot=RED)                                 # status eye
    if kind in ("search", "heavy"):
        cyl(k, (0.05 * s, 0, -0.08 * s), (0.17 * s, 0, -0.16 * s), 0.07 * s, sides=8)        # spotlight barrel
        cyl(k, (0.17 * s, 0, -0.16 * s), (0.18 * s, 0, -0.167 * s), 0.065 * s, sides=8, slot=LIGHT)
        bar(k, (0.0, 0, -0.05 * s), (0.06 * s, 0, -0.1 * s), 0.04 * s)
    if kind == "alarm":
        cyl(k, (0, 0, -0.07 * s), (0, 0, -0.16 * s), 0.07 * s, sides=8)
        cyl(k, (0, 0, -0.16 * s), (0, 0, -0.2 * s), 0.08 * s, sides=8, slot=RED)
        for a in range(0, 360, 45):
            spike(k, (0, 0, -0.18 * s), (math.cos(R(a)) * 0.2, math.sin(R(a)) * 0.2, -0.24 * s), 0.01, slot=RED)
    if kind == "snare":
        cyl(k, (0, 0, -0.07 * s), (0, 0, -0.22 * s), 0.11 * s, r2=0.16 * s, sides=8)        # net launcher
        for a in range(0, 360, 60):
            bar(k, (math.cos(R(a)) * 0.15 * s, math.sin(R(a)) * 0.15 * s, -0.22 * s),
                (math.cos(R(a)) * 0.2 * s, math.sin(R(a)) * 0.2 * s, -0.3 * s), 0.02)
    if kind == "heavy":
        for sy in (-1, 1):
            k.box((0, sy * 0.2 * s, -0.08 * s), (0.25 * s, 0.05 * s, 0.1 * s))


def drone_full(k, kind):
    s = {"scout": 1.0, "search": 1.35, "alarm": 1.15, "snare": 1.25, "heavy": 1.6}[kind]
    sub(k, drone_body, M(), kind)
    for sx in (-1, 1):
        for sy in (-1, 1):
            sub(k, rotor, M((sx * 0.32 * s, sy * 0.32 * s, 0.075 * s), (0, 0, 30 * sx * sy)))


# ================================================================ WALKER (patrol quad) + GUARDIAN MECH boss
def walker_body(k, boss=False):
    k.box((0, 0, 0), (1.4, 0.95, 0.5))
    k.box((-0.1, 0, 0.3), (1.15, 0.8, 0.14))
    k.box((0.78, 0, 0.02), (0.32, 0.72, 0.36))                                         # head block
    k.box((0.95, 0, 0.06), (0.03, 0.56, 0.07), slot=RED)                               # visor slit
    for sy in (-1, 1):
        k.box((0.1, sy * 0.5, -0.05), (0.9, 0.06, 0.3))
        for x in (-0.4, -0.25, -0.1):
            k.box((x, sy * 0.53, 0.0), (0.04, 0.02, 0.2))
    k.box((-0.72, 0, 0.05), (0.12, 0.6, 0.3))
    cyl(k, (-0.4, 0.25, 0.37), (-0.4, 0.25, 0.75), 0.015, sides=4)                      # antenna
    if boss:
        for x in (-0.4, 0.0, 0.4):
            k.box((x, 0, 0.42), (0.3, 0.9, 0.08), rot=(0, R(-10), 0))
        cyl(k, (0.6, 0, 0.45), (0.85, 0, 0.45), 0.08, sides=8)
        cyl(k, (0.85, 0, 0.45), (0.86, 0, 0.45), 0.07, sides=8, slot=RED)


KNEE = (0.42, 0.3, 0.42)


def walker_leg_upper(k):
    bar(k, (0, 0, 0), KNEE, 0.13, 0.1)
    cyl(k, (0, -0.07, 0), (0, 0.07, 0), 0.11, sides=8)
    cyl(k, (KNEE[0], KNEE[1] - 0.07, KNEE[2]), (KNEE[0], KNEE[1] + 0.07, KNEE[2]), 0.09, sides=8)
    bar(k, (0.06, 0.06, 0.08), (KNEE[0] * 0.8, KNEE[1] * 0.8, KNEE[2] * 0.75), 0.04)     # piston


def walker_leg_lower(k):
    bar(k, (0, 0, 0), (0.22, 0.12, -1.45), 0.1, 0.08)
    bar(k, (0.08, 0.06, -0.55), (0.18, 0.1, -1.15), 0.13, 0.1)
    k.box((0.25, 0.12, -1.5), (0.26, 0.2, 0.08))


def walker_full(k, boss=False, crouch=0.0):
    s = 2.2 if boss else 1.0
    z = 1.24 - crouch
    sub(k, walker_body, M((0, 0, z * s), scale=s), boss)
    for x in (0.5, -0.5):
        for sy in (1, -1):
            sx = 1 if x > 0 else -1
            hip = M((x * s, sy * 0.48 * s, (z - 0.12) * s), scale=(sx * s, sy * s, s))
            sub(k, walker_leg_upper, hip)
            sub(k, walker_leg_lower, hip @ M((KNEE[0], KNEE[1], KNEE[2] - crouch * 0.4)))


# ================================================================ CRAWLER
def crawler_body(k):
    k.box((0, 0, 0), (0.5, 0.38, 0.18))
    k.box((-0.04, 0, 0.11), (0.36, 0.3, 0.05))
    k.box((0.29, 0, 0.0), (0.1, 0.22, 0.12))
    k.box((0.345, 0.05, 0.02), (0.02, 0.05, 0.04), slot=RED)
    k.box((0.345, -0.05, 0.02), (0.02, 0.03, 0.03), slot=RED)


def crawler_leg(k):
    bar(k, (0, 0, 0), (0, 0.22, 0.14), 0.035)
    bar(k, (0, 0.22, 0.14), (0, 0.36, -0.2), 0.028)
    spike(k, (0, 0.36, -0.2), (0, 0.38, -0.26), 0.02, sides=4)


def crawler_full(k):
    sub(k, crawler_body, M((0, 0, 0.26)))
    for x in (-0.16, 0.0, 0.16):
        for sy in (1, -1):
            sub(k, crawler_leg, M((x, sy * 0.18, 0.24), (0, 0, x * 60 * sy), scale=(1, sy, 1)))


# ================================================================ HUMANOID BOTS (parts + variants)
def bot_pelvis(k, b=1.0):
    k.box((0, 0, 0), (0.22 * b, 0.34 * b, 0.14))
    k.box((0, 0, 0.1), (0.14, 0.18 * b, 0.12))                                         # spine joint


def bot_torso(k, b=1.0, light=RED, kind=None):
    k.box((0, 0, 0.32), (0.28 * b, 0.48 * b, 0.42))
    k.box((0.02, 0, 0.1), (0.2 * b, 0.32 * b, 0.16))
    k.box((-0.2 * b, 0, 0.34), (0.14, 0.36 * b, 0.36))                                 # back pack
    k.box((0.145 * b, 0, 0.36), (0.02, 0.09, 0.09), slot=light)                         # chest light
    for sy in (-1, 1):
        k.box((0, sy * 0.27 * b, 0.48), (0.24 * b, 0.12 * b, 0.12))                     # shoulder caps
    if kind == "security":                                                             # slim scout: shoulder camera
        k.box((0.02, 0.3 * b, 0.6), (0.12, 0.1, 0.1))
        cyl(k, (0.08, 0.3 * b, 0.6), (0.14, 0.3 * b, 0.6), 0.035, sides=6)
        cyl(k, (0.14, 0.3 * b, 0.6), (0.15, 0.3 * b, 0.6), 0.028, sides=6, slot=LIGHT)
        k.box((-0.26 * b, 0, 0.56), (0.06, 0.2 * b, 0.1))                               # radio box on the pack
    elif kind == "enforcer":                                                           # brute: pauldrons + exhaust stacks
        for sy in (-1, 1):
            k.box((0, sy * 0.36 * b, 0.55), (0.36, 0.3, 0.16), rot=(R(sy * -22), 0, 0))
            k.box((0, sy * 0.44 * b, 0.44), (0.3, 0.08, 0.22), rot=(R(sy * -22), 0, 0))
            cyl(k, (-0.22 * b, sy * 0.1 * b, 0.45), (-0.3 * b, sy * 0.13 * b, 0.9), 0.045, sides=6)
            cyl(k, (-0.3 * b, sy * 0.13 * b, 0.9), (-0.31 * b, sy * 0.13 * b, 0.94), 0.06, sides=6)
        k.box((0.1 * b, 0, 0.5), (0.16, 0.5 * b, 0.1), rot=(0, R(-20), 0))                # hunched neck armour
    elif kind == "riot":                                                               # armoured: chest plate + collar
        k.box((0.16 * b, 0, 0.3), (0.05, 0.42 * b, 0.36))
        k.box((0.19 * b, 0, 0.3), (0.02, 0.08, 0.3))
        k.box((0.02, 0, 0.57), (0.3, 0.34 * b, 0.09))
        for sy in (-1, 1):
            k.box((0, sy * 0.33 * b, 0.5), (0.26, 0.12, 0.2), rot=(R(sy * -12), 0, 0))


def bot_head(k, kind=None):
    """Dark helmet with eye holes: the glow sits recessed between a heavy brow and the cheek plate, so from the side
    (the game camera) and from the front the light shines out of two slits."""
    cyl(k, (0, 0, 0), (0, 0, 0.08), 0.055, sides=6)
    k.box((-0.015, 0, 0.2), (0.23, 0.2, 0.24))                                         # skull
    k.box((-0.03, 0, 0.33), (0.19, 0.17, 0.03))                                        # crown
    k.box((0.03, 0, 0.262), (0.22, 0.225, 0.05), rot=(0, R(4), 0))                     # brow band, overhangs
    k.box((0.035, 0, 0.13), (0.2, 0.222, 0.075))                                       # cheek / jaw plate
    k.box((0.13, 0, 0.2), (0.03, 0.045, 0.06))                                         # nose bridge
    for sy in (-1, 1):
        k.box((0.075, sy * 0.06, 0.2), (0.11, 0.1, 0.055), slot=LIGHT)                  # eye slit (front + side)
        k.box((-0.06, sy * 0.106, 0.203), (0.09, 0.02, 0.05))                           # side frame behind the eye
        k.box((-0.07, sy * 0.115, 0.23), (0.05, 0.02, 0.1))                             # ear module
    if kind == "security":                                                             # whip antenna + ear dish
        k.limb([V((-0.07, 0.11, 0.3)), V((-0.1, 0.115, 0.55)), V((-0.16, 0.12, 0.78))], [0.014, 0.01, 0.005], sides=3)
        cyl(k, (-0.02, -0.115, 0.22), (-0.02, -0.14, 0.22), 0.05, sides=7)
    elif kind == "enforcer":                                                           # jaw guard + two short horns
        k.box((0.06, 0, 0.08), (0.2, 0.25, 0.07))
        for sy in (-1, 1):
            spike(k, (-0.04, sy * 0.09, 0.33), (0.02, sy * 0.14, 0.46), 0.04, sides=4)
    elif kind == "riot":                                                               # helmet crest + neck flap
        k.box((-0.03, 0, 0.385), (0.26, 0.035, 0.11), rot=(0, R(8), 0))
        k.box((-0.13, 0, 0.12), (0.03, 0.2, 0.16), rot=(0, R(-15), 0))


def bot_upper_arm(k, b=1.0):
    bar(k, (0, 0, 0), (0, 0, -0.32), 0.09 * b)
    cyl(k, (0, -0.05, -0.33), (0, 0.05, -0.33), 0.05 * b, sides=6)


def bot_lower_arm(k, b=1.0):
    bar(k, (0, 0, 0), (0, 0, -0.28), 0.075 * b)
    k.box((0, 0, -0.34), (0.08 * b, 0.05 * b, 0.11))
    spike(k, (0.03, 0, -0.38), (0.05, 0, -0.43), 0.02, sides=4)


def bot_thigh(k, b=1.0):
    bar(k, (0, 0, 0), (0, 0, -0.44), 0.12 * b, 0.11 * b)
    cyl(k, (0, -0.06, -0.45), (0, 0.06, -0.45), 0.06 * b, sides=6)


def bot_shin(k, b=1.0):
    bar(k, (0, 0, 0), (0, 0, -0.42), 0.1 * b, 0.09 * b)
    k.box((0.055 * b, 0, 0.0), (0.06, 0.12 * b, 0.13))                                  # knee pad
    k.box((0.05, 0, -0.46), (0.24, 0.11 * b, 0.06))


def humanoid(k, b=1.0, arms=((6, 8), (-6, 8)), elbows=(-12, -12), legs=(0, 0), knees=(0, 0), lean=0.0,
             light=RED, carry=False, shield=False, baton=False):
    hip_z = 0.92
    root = M((0, 0, hip_z))
    sub(k, bot_pelvis, root, b)
    chest = root @ M((0, 0, 0.12), (0, lean, 0))
    sub(k, bot_torso, chest, b, light)
    sub(k, bot_head, chest @ M((0, 0, 0.56), (0, -lean * 0.5, 0)))
    for i, sy in enumerate((1, -1)):
        sh = chest @ M((0, sy * 0.3 * b, 0.5), (arms[i][1] * sy, -arms[i][0], 0))
        sub(k, bot_upper_arm, sh, b)
        sub(k, bot_lower_arm, sh @ M((0, 0, -0.33), (0, elbows[i], 0)), b)
        hip = root @ M((0, sy * 0.1 * b, -0.04), (0, -legs[i], 0))
        sub(k, bot_thigh, hip, b)
        sub(k, bot_shin, hip @ M((0, 0, -0.45), (0, knees[i], 0)), b)
    if carry:
        k.box((0.42, 0, 1.25), (0.4, 0.45, 0.34))
    if shield:
        sub(k, riot_shield, chest @ M((0.38, -0.22 * b, 0.12), (0, 0, 8)))
    if baton:
        sub(k, baton_part, chest @ M((0.1, 0.36 * b, -0.18), (0, -70, 0)))


def riot_shield(k):
    k.box((0, 0, 0), (0.06, 0.6, 1.1))
    k.box((0.035, 0, 0.3), (0.01, 0.45, 0.05), slot=RED)
    for z in (-0.4, 0.0):
        k.box((0.035, 0, z), (0.015, 0.5, 0.04))


def baton_part(k):
    cyl(k, (0, 0, 0), (0, 0, 0.55), 0.025, sides=6)
    cyl(k, (0, 0, 0.55), (0, 0, 0.62), 0.03, sides=6, slot=RED)


# ================================================================ other mechanical enemies
def turret_base(k):
    cyl(k, (0, 0, 0.9), (0, 0, 1.05), 0.12, sides=8)
    for a in (0, 120, 240):
        bar(k, (0, 0, 0.95), (math.cos(R(a)) * 0.55, math.sin(R(a)) * 0.55, 0.0), 0.05)


def turret_head(k):
    k.box((0, 0, 0.15), (0.5, 0.32, 0.26))
    cyl(k, (0.25, 0, 0.15), (0.75, 0, 0.15), 0.07, sides=8)
    cyl(k, (0.75, 0, 0.15), (0.77, 0, 0.15), 0.06, sides=8, slot=RED)
    k.box((-0.2, 0, 0.32), (0.2, 0.2, 0.1))
    cyl(k, (0, 0, 0), (0, 0, 0.04), 0.1, sides=8)


def climb_bot(k):
    k.box((0, 0, 1.3), (0.45, 0.4, 0.3))
    k.box((0.25, 0, 1.3), (0.06, 0.25, 0.1), slot=RED)
    for sy in (1, -1):
        bar(k, (0, sy * 0.2, 1.25), (0.1, sy * 0.35, 0.7), 0.06)
        bar(k, (0.1, sy * 0.35, 0.7), (0.05, sy * 0.3, 0.0), 0.05)
        bar(k, (0.1, sy * 0.2, 1.4), (0.3, sy * 0.3, 1.9), 0.05)
        for d in (-1, 1):
            spike(k, (0.3, sy * 0.3, 1.9), (0.42, sy * 0.3 + d * 0.06, 2.0), 0.025, sides=4)


def drill_bot(k):
    sub(k, walker_full, M(scale=0.55))
    cyl(k, (0.55, 0, 0.68), (0.8, 0, 0.68), 0.14, sides=8)
    k.limb([V((0.8, 0, 0.68)), V((1.25, 0, 0.68))], [0.13, 0.01], sides=6, cap=False)
    for i in range(4):
        x = 0.85 + i * 0.1
        ring(k, (x, 0, 0.68), 0.13 - i * 0.03, 0.02, n=8, axis="X")


def stun_bot(k):
    k.box((0, 0, 0.32), (0.5, 0.36, 0.24))
    for x in (-0.18, 0.18):
        for sy in (1, -1):
            cyl(k, (x, sy * 0.15, 0.12), (x, sy * 0.24, 0.12), 0.12, sides=8)
    cyl(k, (0.0, 0, 0.44), (0.0, 0, 0.6), 0.03, sides=6)
    cyl(k, (0.0, 0, 0.6), (0.2, 0, 0.62), 0.06, sides=8)
    cyl(k, (0.2, 0, 0.62), (0.22, 0, 0.62), 0.055, sides=8, slot=LIGHT)
    k.box((0.255, 0.08, 0.36), (0.02, 0.06, 0.05), slot=RED)
    k.box((0.255, -0.08, 0.36), (0.02, 0.06, 0.05), slot=RED)


def transport_bot(k):
    k.box((0, 0, 0.95), (2.0, 1.1, 1.2))
    k.box((1.25, 0, 0.75), (0.5, 1.0, 0.8))
    k.box((1.51, 0, 0.9), (0.02, 0.7, 0.12), slot=RED)
    for sy in (1, -1):
        k.box((0.2, sy * 0.6, 0.25), (2.4, 0.2, 0.4))
        for x in (-0.9, -0.3, 0.3, 0.9):
            cyl(k, (x, sy * 0.5, 0.25), (x, sy * 0.71, 0.25), 0.18, sides=8)
    for x in (-0.6, 0.0, 0.6):
        k.box((x, 0, 1.56), (0.08, 1.12, 0.04))
        bar(k, (x, -0.56, 1.56), (x, -0.56, 0.4), 0.05)
        bar(k, (x, 0.56, 1.56), (x, 0.56, 0.4), 0.05)


def harvester(k):
    k.box((0, 0, 1.6), (1.0, 0.8, 0.6))
    k.box((0.55, 0, 1.55), (0.12, 0.6, 0.18))
    k.box((0.62, 0, 1.58), (0.02, 0.45, 0.05), slot=RED)
    for x in (0.35, -0.35):
        for sy in (1, -1):
            bar(k, (x, sy * 0.4, 1.5), (x * 1.6, sy * 1.0, 2.0), 0.08)
            bar(k, (x * 1.6, sy * 1.0, 2.0), (x * 1.9, sy * 1.2, 0.0), 0.07)
    bar(k, (0.4, 0, 1.35), (1.1, 0, 0.9), 0.08)                                        # claw arm
    for d in (-1, 1):
        bar(k, (1.1, 0, 0.9), (1.3, d * 0.2, 0.6), 0.05)
        spike(k, (1.3, d * 0.2, 0.6), (1.25, d * 0.08, 0.42), 0.03, sides=4)
    k.box((-0.5, 0, 1.25), (0.5, 0.6, 0.45))                                            # cage hopper
    for y in (-0.25, 0.0, 0.25):
        bar(k, (-0.75, y, 1.05), (-0.75, y, 1.45), 0.02)


def gas_bot(k):
    cyl(k, (0, 0, 0.25), (0, 0, 0.85), 0.32, sides=10)
    k.blob((0, 0, 0.88), (0.32, 0.32, 0.14), subdiv=1, jitter=0.0, seed=1)
    for x in (-0.22, 0.22):
        for sy in (1, -1):
            cyl(k, (x, sy * 0.28, 0.13), (x, sy * 0.36, 0.13), 0.13, sides=8)
    cyl(k, (0.2, 0, 0.6), (0.5, 0, 0.72), 0.05, sides=6)
    cyl(k, (0.5, 0, 0.72), (0.58, 0, 0.75), 0.08, r2=0.1, sides=6)
    k.box((0.31, 0, 0.45), (0.04, 0.14, 0.1), slot=RED)
    for a in (0, 90, 180, 270):
        k.box((math.cos(R(a)) * 0.33, math.sin(R(a)) * 0.33, 0.55), (0.04, 0.04, 0.4), rot=(0, 0, R(a)))


def tracking_probe(k):
    k.blob((0, 0, 0.4), (0.4, 0.4, 0.4), subdiv=2, jitter=0.0, seed=1)
    ring(k, (0.3, 0, 0.4), 0.18, 0.035, n=14, axis="X", slot=RED)
    k.blob((0.36, 0, 0.4), (0.06, 0.07, 0.07), subdiv=1, jitter=0.0, seed=2, slot=RED)
    ring(k, (0, 0, 0.4), 0.405, 0.03, n=18, axis="Z")


def cage_hunter(k):
    k.box((0, 0, 1.6), (0.18, 0.18, 3.2))
    k.box((0.55, 0, 3.15), (1.3, 0.16, 0.16))
    bar(k, (0.0, 0, 2.6), (0.5, 0, 3.1), 0.1)
    cyl(k, (1.05, 0, 3.07), (1.05, 0, 2.4), 0.012, sides=4)
    for i in range(10):
        a = i / 10 * 6.283
        bar(k, (1.05 + math.cos(a) * 0.32, math.sin(a) * 0.32, 1.25), (1.05 + math.cos(a) * 0.3, math.sin(a) * 0.3, 2.35), 0.025)
    cyl(k, (1.05, 0, 1.2), (1.05, 0, 1.28), 0.36, sides=10)
    k.limb([V((1.05, 0, 2.32)), V((1.05, 0, 2.55))], [0.36, 0.05], sides=10, cap=False)
    k.blob((1.05, 0, 1.55), (0.14, 0.12, 0.12), subdiv=1, jitter=0.1, seed=4, slot=RED)


def hanging_watcher(k):
    cyl(k, (0, 0, 2.5), (0, 0, 2.6), 0.3, sides=8)
    bar(k, (0, 0, 2.5), (0.0, 0, 1.6), 0.06)
    bar(k, (0, 0, 1.6), (0.4, 0, 1.2), 0.05)
    k.box((0.48, 0, 1.12), (0.3, 0.24, 0.2))
    cyl(k, (0.6, 0, 1.12), (0.68, 0, 1.12), 0.07, sides=8)
    cyl(k, (0.68, 0, 1.12), (0.69, 0, 1.12), 0.06, sides=8, slot=RED)
    for a in (0, 120, 240):
        spike(k, (0.4, 0, 1.0), (0.4 + math.cos(R(a)) * 0.15, math.sin(R(a)) * 0.15, 0.75), 0.02, sides=4)


def mimic_crate(k):
    S = 1.0
    k.box((0, 0, 0.3), (S, S, 0.6))
    k.box((-0.05, 0, 0.78), (S, S, 0.32), rot=(0, R(-12), 0))                          # lid slightly open
    for x in (-0.3, -0.1, 0.1, 0.3):
        spike(k, (0.5, x, 0.6), (0.52, x, 0.7), 0.04)
        spike(k, (0.44, x + 0.08, 0.75), (0.48, x + 0.08, 0.63), 0.035)
    for sy in (-1, 1):
        k.box((0.51, sy * 0.2, 0.67), (0.02, 0.07, 0.04), slot=RED)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box((sx * 0.47, sy * 0.47, 0.3), (0.08, 0.08, 0.6))


def sentry_turret(k):
    sub(k, turret_base, M())
    sub(k, turret_head, M((0, 0, 1.05)))


# ================================================================ living / organic threats
def leech(k):
    k.limb([V((-0.12, 0, 0.03)), V((-0.04, 0, 0.05)), V((0.06, 0, 0.045)), V((0.13, 0, 0.03))],
           [0.02, 0.04, 0.035, 0.015], sides=5)
    k.box((0.13, 0, 0.035), (0.01, 0.02, 0.012), slot=RED)
    for s in (-1, 1):
        k.box((-0.0, s * 0.05, 0.05), (0.08, 0.06, 0.004), rot=(R(s * 25), 0, R(s * 15)))


def parasite_vine(k):
    rng = random.Random(9)
    for i in range(7):
        a = rng.uniform(0, 6.28)
        base = V((math.cos(a) * 0.25, math.sin(a) * 0.25, 0))
        pts = [base]
        d = V((rng.uniform(-.3, .3), rng.uniform(-.3, .3), 1)).normalized()
        L = rng.uniform(1.2, 2.4)
        for j in range(5):
            d = (d + V((rng.uniform(-.6, .6), rng.uniform(-.4, .4), 0.15))).normalized()
            pts.append(pts[-1] + d * L / 5)
        k.limb(pts, [0.09 * (1 - j / 6) + 0.01 for j in range(6)], sides=5)
        for j in (1, 3):
            k.blob(tuple(pts[j]), (0.06, 0.06, 0.06), subdiv=1, jitter=0.2, seed=i * 7 + j, slot=RED)
    k.blob((0, 0, 0.05), (0.45, 0.45, 0.18), subdiv=1, jitter=0.25, seed=2)


def spore_puff(k):
    rng = random.Random(12)
    for i in range(5):
        x, y = rng.uniform(-0.4, 0.4), rng.uniform(-0.3, 0.3)
        h = rng.uniform(0.25, 0.6)
        cyl(k, (x, y, 0), (x, y, h), 0.05, sides=5)
        k.blob((x, y, h + 0.12), (0.18, 0.18, 0.15), subdiv=1, jitter=0.25, seed=i)
        for j in range(3):
            a = j * 2.1
            k.blob((x + math.cos(a) * 0.12, y + math.sin(a) * 0.12, h + 0.15), (0.03, 0.03, 0.03),
                   subdiv=1, jitter=0.0, seed=j, slot=RED)


def shadow_stalker(k):
    """Lanky, crawling humanoid shape on all fours, long arms, glowing eyes."""
    k.limb([V((-0.35, 0, 0.55)), V((0.0, 0, 0.62)), V((0.32, 0, 0.7))], [0.12, 0.15, 0.13], sides=6)
    k.blob((0.5, 0, 0.72), (0.13, 0.11, 0.13), subdiv=1, jitter=0.15, seed=4)
    for s in (-1, 1):
        k.box((0.62, s * 0.045, 0.75), (0.02, 0.035, 0.02), slot=LIGHT)
        k.limb([V((0.3, s * 0.12, 0.66)), V((0.55, s * 0.2, 0.35)), V((0.75, s * 0.16, 0.0))], [0.045, 0.035, 0.02], sides=4)
        k.limb([V((-0.32, s * 0.1, 0.5)), V((-0.15, s * 0.2, 0.3)), V((-0.42, s * 0.16, 0.0))], [0.06, 0.045, 0.025], sides=4)
        for d in (-1, 0, 1):
            spike(k, (0.75, s * 0.16, 0.0), (0.86, s * 0.16 + d * 0.04, -0.01), 0.012)
    for i in range(5):
        spike(k, (-0.25 + i * 0.13, 0, 0.66), (-0.3 + i * 0.13, 0, 0.78), 0.03)


def root_monster(k):
    rng = random.Random(31)
    k.limb([V((0, 0, 0.6)), V((0.05, 0, 1.6)), V((0.15, 0, 2.4))], [0.35, 0.3, 0.22], sides=6, twist=0.3)
    k.blob((0.25, 0, 2.6), (0.3, 0.26, 0.28), subdiv=1, jitter=0.25, seed=5)
    for s in (-1, 1):
        k.box((0.5, s * 0.09, 2.62), (0.03, 0.06, 0.035), slot=RED)
        k.limb([V((0.1, s * 0.25, 2.2)), V((0.5, s * 0.6, 1.8)), V((0.9, s * 0.5, 1.0)), V((1.1, s * 0.45, 0.6))],
               [0.12, 0.09, 0.06, 0.02], sides=5)
        for d in (-1, 0, 1):
            spike(k, (1.1, s * 0.45, 0.6), (1.25, s * 0.45 + d * 0.1, 0.45), 0.02)
    for i in range(7):
        a = i / 7 * 6.283
        pts = [V((0, 0, 0.6)), V((math.cos(a) * 0.5, math.sin(a) * 0.5, 0.25)),
               V((math.cos(a) * rng.uniform(0.9, 1.3), math.sin(a) * rng.uniform(0.9, 1.3), 0.0))]
        k.limb(pts, [0.18, 0.1, 0.02], sides=4)
    for i in range(6):
        p = V((rng.uniform(-0.1, 0.3), rng.uniform(-0.15, 0.15), rng.uniform(2.6, 2.9)))
        branch_ = [p, p + V((rng.uniform(-0.5, 0.5), rng.uniform(-0.3, 0.3), rng.uniform(0.4, 0.9)))]
        k.limb(branch_, [0.05, 0.005], sides=4, cap=False)


def camo_stalker(k):
    k.blob((0, 0, 1.15), (0.7, 0.45, 0.5), subdiv=1, jitter=0.3, seed=21)
    k.blob((0.65, 0, 1.15), (0.28, 0.24, 0.24), subdiv=1, jitter=0.2, seed=22)
    for s in (-1, 1):
        k.box((0.88, s * 0.08, 1.2), (0.02, 0.05, 0.03), slot=LIGHT)
        k.limb([V((0.4, s * 0.35, 1.2)), V((0.8, s * 0.45, 0.6)), V((0.9, s * 0.35, 0.0))], [0.13, 0.09, 0.05], sides=5)
        k.limb([V((-0.45, s * 0.3, 1.0)), V((-0.3, s * 0.4, 0.5)), V((-0.6, s * 0.3, 0.0))], [0.15, 0.1, 0.05], sides=5)
    rng = random.Random(23)
    for i in range(14):                                                                   # mossy, twig-covered back
        p = V((rng.uniform(-0.6, 0.5), rng.uniform(-0.3, 0.3), rng.uniform(1.4, 1.6)))
        spike(k, p, p + V((rng.uniform(-0.2, 0.1), rng.uniform(-0.1, 0.1), rng.uniform(0.15, 0.4))), 0.03)


def forest_guardian(k):
    """Boss: a huge hunched ape-like mech, one shoulder lamp."""
    k.blob((0, 0, 3.0), (1.3, 1.1, 1.0), subdiv=1, jitter=0.12, seed=41)                 # chest
    k.blob((-0.6, 0, 2.3), (0.9, 0.8, 0.7), subdiv=1, jitter=0.12, seed=42)              # belly / hips
    k.box((0.9, 0, 3.2), (0.6, 0.6, 0.5))                                                  # head
    for s in (-1, 1):
        k.box((1.21, s * 0.13, 3.25), (0.02, 0.1, 0.06), slot=LIGHT)
        k.limb([V((0.4, s * 1.0, 3.3)), V((0.9, s * 1.3, 2.1)), V((1.2, s * 1.1, 0.6))], [0.35, 0.3, 0.25], sides=6)
        k.box((1.3, s * 1.1, 0.25), (0.6, 0.5, 0.5))                                          # knuckle fists
        k.limb([V((-0.8, s * 0.6, 2.0)), V((-0.6, s * 0.7, 1.0)), V((-0.9, s * 0.6, 0.0))], [0.3, 0.25, 0.22], sides=6)
        k.box((-0.8, s * 0.6, 0.1), (0.6, 0.4, 0.2))
    for x in (-0.6, -0.1, 0.4):
        k.box((x, 0, 3.95), (0.5, 1.4, 0.25), rot=(0, R(-12), 0))
    cyl(k, (0.6, -0.9, 3.9), (0.95, -0.9, 3.85), 0.16, sides=8)
    cyl(k, (0.95, -0.9, 3.85), (0.97, -0.9, 3.85), 0.14, sides=8, slot=LIGHT)


def assimilation_core(k):
    k.blob((0, 0, 2.2), (1.6, 1.6, 1.6), subdiv=2, jitter=0.0, seed=1)
    for i in range(8):
        a = i / 8 * 6.283
        ring(k, (math.cos(a) * 0.05, math.sin(a) * 0.05, 2.2), 1.62, 0.08, n=20, axis="X" if i % 2 else "Y")
        break
    cyl(k, (1.35, 0, 2.2), (1.62, 0, 2.2), 0.75, sides=12)
    ring(k, (1.64, 0, 2.2), 0.6, 0.08, n=16, axis="X", slot=RED)
    ring(k, (1.66, 0, 2.2), 0.35, 0.06, n=12, axis="X", slot=RED)
    k.blob((1.65, 0, 2.2), (0.1, 0.2, 0.2), subdiv=1, jitter=0.0, seed=3, slot=RED)
    rng = random.Random(7)
    for i in range(12):
        a = rng.uniform(0, 6.283)
        b = rng.uniform(-0.9, 0.3)
        start = V((math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b))) * 1.5 + V((0, 0, 2.2))
        end = V((math.cos(a) * rng.uniform(2.5, 4.0), math.sin(a) * rng.uniform(2.5, 4.0), 0.0))
        mid = (start + end) / 2 + V((0, 0, rng.uniform(0.3, 1.2)))
        k.limb([start, mid, end], [0.2, 0.12, 0.03], sides=5)
        k.blob(tuple(mid), (0.09, 0.09, 0.09), subdiv=1, jitter=0.0, seed=i, slot=RED)


# ================================================================ traps & hazards
def press_frame(k):
    for sy in (-1, 1):
        k.box((0, sy * 0.95, 1.8), (0.3, 0.2, 3.6))
    k.box((0, 0, 3.7), (0.4, 2.3, 0.3))
    cyl(k, (0, 0, 3.55), (0, 0, 2.6), 0.12, sides=8)


def press_head(k):
    k.box((0, 0, -0.35), (0.9, 1.6, 0.7))
    for i in range(6):
        k.box((0.46, -0.65 + i * 0.26, -0.35), (0.02, 0.13, 0.7), rot=(R(30), 0, 0), slot=RED if i % 2 else DARK)
    k.box((0, 0, 0.05), (0.3, 0.3, 0.12))


def saw_blade(k):
    cyl(k, (0, -0.02, 0), (0, 0.02, 0), 0.6, sides=24)
    for i in range(24):
        a = i / 24 * 6.283
        spike(k, (math.cos(a) * 0.58, 0, math.sin(a) * 0.58),
              (math.cos(a + 0.12) * 0.72, 0, math.sin(a + 0.12) * 0.72), 0.04)
    cyl(k, (0, -0.05, 0), (0, 0.05, 0), 0.1, sides=8)


def saw_mount(k):
    k.box((0, 0, 0.1), (1.8, 0.4, 0.2))
    k.box((0, 0, 0.35), (0.4, 0.3, 0.3))
    cyl(k, (0, -0.15, 0.6), (0, 0.15, 0.6), 0.08, sides=8)


def rotating_saw(k):
    sub(k, saw_mount, M())
    sub(k, saw_blade, M((0, 0, 0.6), (0, 20, 0)))


def crusher(k):
    k.box((0, 0, 0.5), (1.6, 1.6, 1.0))
    for x in (-0.55, -0.2, 0.15, 0.5):
        for y in (-0.55, -0.2, 0.15, 0.5):
            k.limb([V((x, y, 0.0)), V((x, y, -0.4))], [0.1, 0.004], sides=4, cap=False)
    cyl(k, (0, 0, 1.0), (0, 0, 2.5), 0.15, sides=8)


def spike_pit(k):
    k.box((0, -0.0, -0.05), (3.0, 1.4, 0.1))
    rng = random.Random(3)
    for i in range(22):
        x, y = rng.uniform(-1.4, 1.4), rng.uniform(-0.6, 0.6)
        spike(k, (x, y, 0), (x + rng.uniform(-0.05, 0.05), y, rng.uniform(0.4, 0.75)), 0.06, sides=4)


def electric_fence(k):
    for x in (-2.0, 0.0, 2.0):
        k.box((x, 0, 1.25), (0.12, 0.12, 2.5))
        for z in (0.5, 1.0, 1.5, 2.0):
            k.box((x + 0.08, 0, z), (0.05, 0.08, 0.08), slot=RED)
    for z in (0.5, 1.0, 1.5, 2.0):
        for x0 in (-2.0, 0.0):
            bar(k, (x0 + 0.1, 0, z), (x0 + 1.9, 0, z - 0.06), 0.015, slot=LIGHT)
    for x in (-2.0, 0.0, 2.0):
        ring(k, (x, 0, 2.62), 0.12, 0.02, n=8, axis="Y")


def laser_emitter(k):
    k.box((0, 0, 0.7), (0.14, 0.14, 1.4))
    for z in (0.35, 0.75, 1.15):
        cyl(k, (0.05, 0, z), (0.12, 0, z), 0.04, sides=6)
        cyl(k, (0.12, 0, z), (0.13, 0, z), 0.03, sides=6, slot=RED)
    k.box((0, 0, 1.43), (0.18, 0.18, 0.06))
    k.box((0, 0, 0.02), (0.3, 0.3, 0.04))


def steam_vent(k):
    k.box((0, 0, 0.05), (1.0, 1.0, 0.1))
    for i in range(5):
        k.box((-0.4 + i * 0.2, 0, 0.11), (0.05, 0.85, 0.03))
    cyl(k, (0.0, 0.7, 0.1), (0.0, 0.7, 1.4), 0.12, sides=8)
    cyl(k, (0.0, 0.7, 1.4), (0.0, 0.3, 1.6), 0.12, sides=8)
    k.box((0.0, 0.25, 1.62), (0.2, 0.12, 0.2))
    k.box((0.11, 0.7, 0.8), (0.02, 0.1, 0.1), slot=RED)


def debris(k, seed=1):
    rng = random.Random(seed)
    k.box((0, 0, 0.3), (1.0, 0.8, 0.6), rot=(R(rng.uniform(-15, 15)), R(rng.uniform(-15, 15)), 0))
    for i in range(4):
        p = (rng.uniform(-0.5, 0.5), rng.uniform(-0.4, 0.4), rng.uniform(0.1, 0.6))
        k.blob(p, (rng.uniform(0.15, 0.35),) * 3, subdiv=1, jitter=0.3, seed=seed * 10 + i)
    for i in range(3):
        bar(k, (rng.uniform(-0.4, 0.4), rng.uniform(-0.3, 0.3), 0.5),
            (rng.uniform(-0.8, 0.8), rng.uniform(-0.5, 0.5), rng.uniform(0.9, 1.3)), 0.02)


def moving_platform(k):
    k.box((0, 0, -0.1), (2.0, 1.2, 0.2))
    for sx in (-1, 1):
        k.box((sx * 0.95, 0, -0.25), (0.1, 1.2, 0.12))
        k.box((sx * 0.9, 0, -0.03), (0.06, 0.06, 0.06), slot=RED)
    for x in (-0.6, 0.0, 0.6):
        k.box((x, 0, 0.005), (0.04, 1.15, 0.01))
    cyl(k, (0, 0, -0.2), (0, 0, -0.45), 0.08, sides=6)


def floodgate(k):
    for sy in (-1, 1):
        k.box((0, sy * 2.2, 2.5), (0.8, 0.6, 5.0))
    k.box((0, 0, 1.8), (0.25, 3.8, 3.6))
    for z in (0.6, 1.4, 2.2, 3.0):
        k.box((0.14, 0, z), (0.05, 3.8, 0.12))
    k.box((0, 0, 5.2), (1.0, 5.0, 0.4))
    cyl(k, (0, 0, 5.4), (0, 0, 6.0), 0.3, sides=10)
    for sy in (-1, 1):
        k.box((0.42, sy * 2.2, 4.5), (0.02, 0.15, 0.15), slot=RED)


# ================================================================ environment set
def pipe_straight(k):
    cyl(k, (-2, 0, 0), (2, 0, 0), 0.3, sides=10)
    for x in (-1.9, 1.9):
        cyl(k, (x - 0.06, 0, 0), (x + 0.06, 0, 0), 0.38, sides=10)


def pipe_elbow(k):
    pts = [V((0, 0, 0)), V((0.9, 0, 0)), V((1.35, 0, 0.25)), V((1.55, 0, 0.75)), V((1.55, 0, 1.8))]
    k.limb(pts, [0.3] * 5, sides=10, cap=False)
    cyl(k, (-0.06, 0, 0), (0.06, 0, 0), 0.38, sides=10)
    cyl(k, (1.55, 0, 1.74), (1.55, 0, 1.86), 0.38, sides=10)


def tank(k):
    cyl(k, (0, 0, 0.3), (0, 0, 4.2), 1.5, sides=14)
    k.blob((0, 0, 4.2), (1.5, 1.5, 0.45), subdiv=2, jitter=0.0, seed=1)
    for z in (1.2, 2.4, 3.6):
        ring(k, (0, 0, z), 1.52, 0.06, n=20)
    for a in (0, 90, 180, 270):
        k.box((math.cos(R(a)) * 1.3, math.sin(R(a)) * 1.3, 0.15), (0.3, 0.3, 0.3))
    for i in range(10):                                                                   # ladder
        k.box((1.56, 0, 0.6 + i * 0.36), (0.04, 0.4, 0.04))
    for sy in (-1, 1):
        k.box((1.56, sy * 0.2, 2.2), (0.04, 0.04, 3.4))


def catwalk(k):
    k.box((0, 0, 0), (4.0, 1.2, 0.08))
    for x in (-1.5, -0.5, 0.5, 1.5):
        k.box((x, 0, -0.12), (0.08, 1.2, 0.16))
    for sy in (-1, 1):
        k.box((0, sy * 0.58, 1.0), (4.0, 0.05, 0.05))
        k.box((0, sy * 0.58, 0.5), (4.0, 0.04, 0.04))
        for x in (-1.95, -1.0, 0.0, 1.0, 1.95):
            k.box((x, sy * 0.58, 0.5), (0.05, 0.05, 1.0))
    for x in (-1.9, 1.9):
        k.box((x, 0, -1.6), (0.18, 0.18, 3.2))


def chimney(k):
    cyl(k, (0, 0, 0), (0, 0, 14), 0.9, r2=0.7, sides=10)
    for z in (4, 8, 12):
        ring(k, (0, 0, z), 0.88 - z * 0.014, 0.08, n=18)
    k.box((0.75, 0, 13.5), (0.05, 0.12, 0.12), slot=RED)


def factory_ruin(k):
    rng = random.Random(14)
    k.box((0, 0, 3.5), (10, 4, 7))
    k.box((0, 0, 7.4), (10.4, 4.4, 0.6))
    for x in (-3.5, -1.0, 1.5, 4.0):
        for z in (2.0, 5.0):
            lit = rng.random() < 0.25
            k.box((x, -2.02, z), (1.2, 0.06, 1.4), slot=LIGHT if lit else DARK)
            if not lit:
                k.box((x, -2.05, z), (1.0, 0.04, 1.2))
    for x in (2.5, 4.5):
        cyl(k, (x, 1.0, 7.7), (x, 1.0, 13), 0.5, sides=8)
    k.box((-6.5, 0, 2.0), (3, 3.6, 4))
    for i in range(5):                                                                    # broken roof teeth
        k.box((-4.5 + i * 0.8, 0, 7.8 + rng.uniform(0, 0.8)), (0.5, 4.2, 0.5), rot=(0, R(rng.uniform(-20, 20)), 0))


def building_ruin(k):
    rng = random.Random(17)
    for f in range(4):
        w = 6 - f * rng.uniform(0.3, 1.2)
        k.box((rng.uniform(-0.5, 0.5), 0, 1.6 + f * 3.2), (w, 3.5, 0.25))
        for x in (-w / 2 + 0.2, w / 2 - 0.2):
            k.box((x, 0, 0.1 + f * 3.2 + 1.6), (0.3, 3.4, 3.2))
    for i in range(6):
        k.box((rng.uniform(-3, 3), -1.8, rng.uniform(1, 11)), (0.15, 0.1, rng.uniform(0.6, 1.8)),
              rot=(0, R(rng.uniform(-40, 40)), 0))
    k.box((0, 0, -0.05), (7, 4, 0.1))


def mine_support(k):
    for sy in (-1, 1):
        k.box((0, sy * 1.3, 1.5), (0.3, 0.3, 3.0), rot=(R(sy * 4), 0, 0))
    k.box((0, 0, 3.1), (0.35, 3.2, 0.35))
    for sy in (-1, 1):
        bar(k, (0, sy * 1.25, 2.4), (0, sy * 0.6, 3.0), 0.15)


def mine_rail(k):
    for x in (-1.5, -0.9, -0.3, 0.3, 0.9, 1.5):
        k.box((x, 0, 0.05), (0.2, 1.4, 0.1))
    for sy in (-1, 1):
        k.box((0, sy * 0.5, 0.15), (3.2, 0.06, 0.1))


def mine_cart(k):
    k.limb([V((0, 0, 0.35)), V((0, 0, 1.0))], [0.55, 0.75], sides=4, cap=False, twist=0.785)
    k.box((0, 0, 0.32), (1.0, 0.9, 0.08))
    for x in (-0.35, 0.35):
        for sy in (-1, 1):
            cyl(k, (x, sy * 0.46, 0.2), (x, sy * 0.54, 0.2), 0.18, sides=8)
    for sy in (-1, 1):
        k.box((0, sy * 0.5, 0.75), (1.35, 0.04, 0.06))


def mine_lamp(k):
    cyl(k, (0, 0, 0.35), (0, 0, 0.42), 0.02, sides=4)
    k.limb([V((0, 0, 0.32)), V((0, 0, 0.38))], [0.12, 0.03], sides=6, cap=False)
    k.box((0, 0, 0.2), (0.15, 0.15, 0.2), slot=LIGHT)
    k.box((0, 0, 0.09), (0.18, 0.18, 0.03))
    for dx in (-0.075, 0.075):
        for dy in (-0.075, 0.075):
            k.box((dx, dy, 0.2), (0.02, 0.02, 0.22))


def dam_wall(k):
    k.box((0, 0, 4.0), (3.0, 10, 8.0))
    k.box((1.6, 0, 7.5), (0.4, 10, 1.0))
    for y in (-3.0, 0.0, 3.0):
        k.box((-1.55, y, 3.0), (0.3, 1.6, 6.0))
    for y in (-4, -2, 0, 2, 4):
        k.box((1.75, y, 8.4), (0.08, 0.08, 0.8))
    k.box((1.75, 0, 8.75), (0.06, 10, 0.06))
    for y in (-4.5, 4.5):
        k.box((1.85, y, 8.6), (0.08, 0.08, 0.08), slot=RED)


def lab_tank(k):
    cyl(k, (0, 0, 0), (0, 0, 0.45), 0.85, sides=12)
    cyl(k, (0, 0, 0.45), (0, 0, 2.6), 0.72, sides=12, slot=LIGHT)
    cyl(k, (0, 0, 2.6), (0, 0, 3.05), 0.85, sides=12)
    for i in range(4):
        a = i / 4 * 6.283 + 0.4
        k.box((math.cos(a) * 0.75, math.sin(a) * 0.75, 1.5), (0.06, 0.06, 2.2))
    cyl(k, (0, 0, 3.05), (0, 0, 4.0), 0.12, sides=6)
    k.blob((0, 0, 1.55), (0.17, 0.13, 0.55), subdiv=1, jitter=0.1, seed=2)                 # silhouette inside
    k.blob((0, 0, 2.2), (0.11, 0.1, 0.12), subdiv=1, jitter=0.1, seed=3)


def lab_console(k):
    k.box((0, 0, 0.45), (0.7, 1.2, 0.9))
    k.box((0.12, 0, 1.0), (0.5, 1.2, 0.12), rot=(0, R(25), 0))
    k.box((0.2, 0, 1.06), (0.02, 0.9, 0.3), rot=(0, R(25), 0), slot=LIGHT)
    for i in range(5):
        k.box((0.36, -0.4 + i * 0.2, 0.8), (0.02, 0.06, 0.04), slot=RED if i % 2 else LIGHT)
    k.box((-0.2, 0, 1.6), (0.12, 1.0, 0.8))


def arch(k):
    for sy in (-1, 1):
        k.box((0, sy * 1.8, 2.2), (1.0, 0.9, 4.4))
        k.box((0, sy * 1.8, 0.15), (1.3, 1.2, 0.3))
    for i in range(9):
        a = math.pi * i / 8
        k.box((0, math.cos(a) * 1.8, 4.4 + math.sin(a) * 1.4), (1.0, 0.75, 0.6), rot=(R(-math.degrees(a) + 90), 0, 0))
    k.box((0, 0, 6.05), (1.1, 1.0, 0.5))


def pillar(k, broken=False):
    k.box((0, 0, 0.2), (1.1, 1.1, 0.4))
    h = 3.2 if broken else 5.0
    cyl(k, (0, 0, 0.4), (0, 0, h), 0.4, sides=8)
    if broken:
        k.blob((0.05, 0, h), (0.4, 0.4, 0.25), subdiv=1, jitter=0.35, seed=5)
    else:
        k.box((0, 0, h + 0.15), (1.0, 1.0, 0.3))


def pine(k, seed=1):
    rng = random.Random(seed)
    cyl(k, (0, 0, -0.5), (0, 0, 9.0), 0.25, r2=0.06, sides=6)
    for i in range(6):
        z = 2.0 + i * 1.2
        r = 2.2 - i * 0.33
        k.limb([V((0, 0, z)), V((0, 0, z + 1.6))], [r, 0.05], sides=7, cap=False, twist=rng.uniform(0, 1))


def ladder(k):
    for sy in (-1, 1):
        k.box((0, sy * 0.25, 2.0), (0.06, 0.06, 4.0))
    for i in range(12):
        k.box((0, 0, 0.3 + i * 0.32), (0.04, 0.5, 0.04))


def vent_grate(k):
    k.box((0, 0, 0.45), (0.1, 1.1, 0.9))
    k.box((0.06, 0, 0.45), (0.02, 0.95, 0.75), slot=LIGHT)
    for i in range(7):
        k.box((0.08, -0.42 + i * 0.14, 0.45), (0.03, 0.04, 0.78))


def crawl_tunnel(k):
    k.box((0, 0, 0.05), (3.0, 1.2, 0.1))
    k.box((0, 0, 0.75), (3.0, 1.2, 0.1))
    for sy in (-1, 1):
        k.box((0, sy * 0.6, 0.4), (3.0, 0.08, 0.8))
    for x in (-1.45, 1.45):
        k.box((x, 0, 0.4), (0.12, 1.3, 0.95))
    k.box((0, 0, 1.6), (3.4, 1.6, 1.5))


def crane_hook(k):
    for i in range(10):
        z = 4.0 - i * 0.2
        ring(k, (0, 0, z), 0.07, 0.02, n=6, axis="X" if i % 2 else "Y")
    k.box((0, 0, 1.85), (0.25, 0.15, 0.3))
    k.limb([V((0, 0, 1.7)), V((0, 0, 1.3)), V((0.18, 0, 1.15)), V((0.3, 0, 1.35))], [0.05, 0.05, 0.045, 0.02], sides=6)
    k.box((0, 0, 0.5), (1.2, 1.2, 1.0))
    for d in (-1, 1):
        bar(k, (0, 0, 1.25), (d * 0.55, d * 0.55, 1.0), 0.02)
        bar(k, (0, 0, 1.25), (d * 0.55, -d * 0.55, 1.0), 0.02)


def satellite_dish(k):
    cyl(k, (0, 0, 0), (0, 0, 2.5), 0.15, sides=6)
    k.limb([V((0.5, 0, 3.4)), V((0.1, 0, 3.0))], [0.05, 1.5], sides=12, cap=False)
    for a in (0, 120, 240):
        bar(k, (0.1, math.cos(R(a)) * 1.2, 3.0 + math.sin(R(a)) * 1.2), (1.1, 0, 3.6), 0.03)
    k.box((1.15, 0, 3.62), (0.1, 0.1, 0.1), slot=RED)
    bar(k, (0, 0, 2.5), (0.1, 0, 3.0), 0.2)


def barrel(k):
    cyl(k, (0, 0, 0), (0, 0, 0.9), 0.3, sides=10)
    for z in (0.15, 0.75):
        ring(k, (0, 0, z), 0.31, 0.03, n=14)


def hazard_sign(k):
    k.box((0, 0, 0.9), (0.08, 0.08, 1.8))
    for i in range(4):
        a = R(45 + 90 * i)
        k.box((0.05, math.cos(a) * 0.23, 1.6 + math.sin(a) * 0.23), (0.03, 0.33, 0.05), rot=(-a + R(90), 0, 0))
    k.box((0.07, 0, 1.6), (0.02, 0.2, 0.2), slot=RED)


def snow_rock(k):
    k.blob((0, 0, 0.6), (2.4, 1.6, 1.3), subdiv=2, jitter=0.18, seed=61, flat_top=0.55)


# ================================================================ export everything
ASSETS = []


def asset(name, fn, *args, **kw):
    ASSETS.append((name, fn, args, kw))


# hounds
asset("SM_LF_Hound_Body", hound_body)
asset("SM_LF_Hound_Head", hound_head)
asset("SM_LF_Hound_LegUpper", hound_leg_upper)
asset("SM_LF_Hound_LegLower", hound_leg_lower)
asset("SM_LF_Hound_Tail", hound_tail)
asset("SM_LF_AlphaHound_Body", hound_body, spikes=1)
asset("SM_LF_SentryDog_Body", hound_body, armor=True)
asset("SM_LF_SentryDog_Head", hound_head, collar_lamp=True)
asset("SM_LF_Hound", hound_full, pose="run")
asset("SM_LF_Hound_Stand", hound_full, pose="stand")
asset("SM_LF_Hound_Pounce", hound_full, pose="pounce")
asset("SM_LF_Hound_Sniff", hound_full, pose="sniff")
asset("SM_LF_AlphaHound", lambda k: sub(k, hound_full, M(scale=1.7), pose="stand", spikes=1))
asset("SM_LF_SentryDog", hound_full, pose="stand", armor=True, lamp=True)
# drones
asset("SM_LF_Drone_Rotor", rotor)
for kind, nm in (("scout", "ScoutDrone"), ("search", "SearchDrone"), ("alarm", "AlarmDrone"), ("snare", "SnareDrone"),
                 ("heavy", "HeavyDrone")):
    asset("SM_LF_%s_Body" % nm, drone_body, kind)
    asset("SM_LF_%s" % nm, drone_full, kind)
# walker / boss mech / crawler
asset("SM_LF_Walker_Body", walker_body)
asset("SM_LF_Walker_LegUpper", walker_leg_upper)
asset("SM_LF_Walker_LegLower", walker_leg_lower)
asset("SM_LF_Walker", walker_full)
asset("SM_LF_Walker_Scan", walker_full, crouch=0.25)
asset("SM_LF_GuardianMech_Body", walker_body, boss=True)
asset("SM_LF_GuardianMech", walker_full, boss=True)
asset("SM_LF_Crawler_Body", crawler_body)
asset("SM_LF_Crawler_Leg", crawler_leg)
asset("SM_LF_Crawler", crawler_full)
# humanoid bots: parts and variants
for nm, fn in (("Pelvis", bot_pelvis), ("Torso", bot_torso), ("Head", bot_head), ("UpperArm", bot_upper_arm),
               ("LowerArm", bot_lower_arm), ("Thigh", bot_thigh), ("Shin", bot_shin)):
    asset("SM_LF_Bot_" + nm, fn)
asset("SM_LF_RiotShield", riot_shield)
asset("SM_LF_Baton", baton_part)
asset("SM_LF_SecurityBot", humanoid, light=LIGHT)
asset("SM_LF_WorkerBot", humanoid, arms=((70, 0), (70, 0)), elbows=(-40, -40), lean=12, carry=True, light=LIGHT)
asset("SM_LF_WorkerBot_Operate", humanoid, arms=((55, 0), (35, 0)), elbows=(-50, -30), lean=25, knees=(10, 10))
asset("SM_LF_SecurityBot_Alert", humanoid, arms=((35, 5), (-10, 0)), elbows=(-70, -20), legs=(10, -10), lean=-5)
asset("SM_LF_Enforcer", humanoid, b=1.45, arms=((15, 10), (5, 10)), elbows=(-30, -30), legs=(5, -5), baton=True)
asset("SM_LF_RiotUnit", humanoid, b=1.25, arms=((60, 0), (10, 0)), elbows=(-70, -20), shield=True, baton=True)
# other mechanical
asset("SM_LF_Turret_Base", turret_base)
asset("SM_LF_Turret_Head", turret_head)
asset("SM_LF_Turret", sentry_turret)
asset("SM_LF_ClimbBot", climb_bot)
asset("SM_LF_DrillBot", drill_bot)
asset("SM_LF_StunBot", stun_bot)
asset("SM_LF_TransportBot", transport_bot)
asset("SM_LF_Harvester", harvester)
asset("SM_LF_GasBot", gas_bot)
asset("SM_LF_TrackingProbe", tracking_probe)
asset("SM_LF_CageHunter", cage_hunter)
asset("SM_LF_HangingWatcher", hanging_watcher)
asset("SM_LF_MimicCrate", mimic_crate)
# living / bosses
asset("SM_LF_Leech", leech)
asset("SM_LF_ParasiteVine", parasite_vine)
asset("SM_LF_SporePuff", spore_puff)
asset("SM_LF_ShadowStalker", shadow_stalker)
asset("SM_LF_RootMonster", root_monster)
asset("SM_LF_CamoStalker", camo_stalker)
asset("SM_LF_ForestGuardian", forest_guardian)
asset("SM_LF_AssimilationCore", assimilation_core)
# hazards
asset("SM_LF_Press_Frame", press_frame)
asset("SM_LF_Press_Head", press_head)
asset("SM_LF_Press", lambda k: (sub(k, press_frame, M()), sub(k, press_head, M((0, 0, 2.6)))))
asset("SM_LF_Saw_Blade", saw_blade)
asset("SM_LF_Saw_Mount", saw_mount)
asset("SM_LF_Saw", rotating_saw)
asset("SM_LF_Crusher", crusher)
asset("SM_LF_SpikePit", spike_pit)
asset("SM_LF_ElectricFence", electric_fence)
asset("SM_LF_LaserEmitter", laser_emitter)
asset("SM_LF_SteamVent", steam_vent)
asset("SM_LF_Debris_A", debris, 1)
asset("SM_LF_Debris_B", debris, 2)
asset("SM_LF_MovingPlatform", moving_platform)
asset("SM_LF_Floodgate", floodgate)
# environment
asset("SM_LF_Pipe", pipe_straight)
asset("SM_LF_PipeElbow", pipe_elbow)
asset("SM_LF_Tank", tank)
asset("SM_LF_Catwalk", catwalk)
asset("SM_LF_Chimney", chimney)
asset("SM_LF_FactoryRuin", factory_ruin)
asset("SM_LF_BuildingRuin", building_ruin)
asset("SM_LF_MineSupport", mine_support)
asset("SM_LF_MineRail", mine_rail)
asset("SM_LF_MineCart", mine_cart)
asset("SM_LF_MineLamp", mine_lamp)
asset("SM_LF_DamWall", dam_wall)
asset("SM_LF_LabTank", lab_tank)
asset("SM_LF_LabConsole", lab_console)
asset("SM_LF_Arch", arch)
asset("SM_LF_Pillar", pillar)
asset("SM_LF_PillarBroken", pillar, broken=True)
asset("SM_LF_Pine_A", pine, 1)
asset("SM_LF_Pine_B", pine, 2)
asset("SM_LF_Ladder", ladder)
asset("SM_LF_VentGrate", vent_grate)
asset("SM_LF_CrawlTunnel", crawl_tunnel)
asset("SM_LF_CraneHook", crane_hook)
asset("SM_LF_SatelliteDish", satellite_dish)
asset("SM_LF_Barrel", barrel)
asset("SM_LF_HazardSign", hazard_sign)
asset("SM_LF_SnowRock", snow_rock)

failed = []
for name, fn, args, kw in ASSETS:
    try:
        k = Kit()  # noqa: F821
        fn(k, *args, **kw)
        export(k, name)
    except Exception as e:                                       # keep going; report at the end
        failed.append((name, repr(e)))
print("LOST_FOREST_DONE", COUNT[0], "exported;", len(failed), "failed", failed)
