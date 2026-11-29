"""Blender script: THE LOST FOREST environment library (the "Environment Asset Library / Pack" sheets) - modular
terrain, rocks and caves, dead trees, industrial structures, buildings, props, machinery, pipes, fences, water pieces,
lamps, set dressing and modular room pieces. Low-poly and faceted like the rest of the set; same helpers as
blender_lost_forest.py. Exports FBX (metres) to Saved/LostForestEnv/ as SM_LF_*.
Slots: "Dark" body, "Glow" red lights, "Leaf" hazard orange (stripes, cones), "Glow2" lamp / window / water light.
Conventions: +X along the level (screen right), +Y toward the game camera, z = 0 is the ground (walkable pieces have
their top at z = 0 so they snap to the floor height).
Run: blender -b -P Tools/blender_lost_forest_env.py"""
import math
import os
import random

_here = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(_here, "blender_lost_forest.py"), encoding="utf-8").read()
exec(_src[:_src.index("# ================================================================ export everything")])

OUT = os.path.join(os.path.dirname(_here), "Saved", "LostForestEnv")   # noqa: F811 (Kit.export reads this global)
os.makedirs(OUT, exist_ok=True)
STRIPE = LEAF  # noqa: F821


# ================================================================ extra helpers
def prism(k, pts, y0, y1, slot=DARK):  # noqa: F821
    """Extrude a 2D profile given in the XZ plane from y0 to y1 (concave profiles are fine)."""
    tmp = bmesh.new()  # noqa: F821
    a = [tmp.verts.new((x, y0, z)) for x, z in pts]
    b = [tmp.verts.new((x, y1, z)) for x, z in pts]
    n = len(pts)
    caps = [tmp.faces.new(a), tmp.faces.new(list(reversed(b)))]
    for i in range(n):
        tmp.faces.new((a[i], b[i], b[(i + 1) % n], a[(i + 1) % n]))
    bmesh.ops.triangulate(tmp, faces=caps, ngon_method="EAR_CLIP")  # noqa: F821
    k.merge(tmp, slot)


def posts(k, x0, x1, n, h, w=0.08, y=0.0):
    for i in range(n):
        x = x0 + (x1 - x0) * i / max(1, n - 1)
        k.box((x, y, h / 2), (w, w, h))


def rail(k, x0, x1, z, w=0.05, y=0.0):
    bar(k, (x0, y, z), (x1, y, z), w)  # noqa: F821


def stripes(k, x0, x1, z, h, y, n, depth=0.02):
    """Hazard stripes: alternating slanted orange blocks on a face at y."""
    step = (x1 - x0) / n
    for i in range(0, n, 2):
        k.box((x0 + step * (i + 0.5), y, z), (step * 0.9, depth, h), rot=(0, R(-30), 0), slot=STRIPE)  # noqa: F821


def truss(k, a, b, w=0.5, n=4):
    """Square lattice beam from a to b (4 chords + zig-zag)."""
    a, b = V(a), V(b)  # noqa: F821
    d = (b - a)
    side = V((0, 0, 1)) if abs(d.normalized().z) < 0.9 else V((1, 0, 0))  # noqa: F821
    u = d.cross(side).normalized() * w / 2
    v = d.cross(u).normalized() * w / 2
    corners = [u + v, u - v, -u - v, -u + v]
    for c in corners:
        bar(k, a + c, b + c, 0.06)  # noqa: F821
    for i in range(n):
        p0, p1 = a + d * (i / n), a + d * ((i + 1) / n)
        for j in range(4):
            c0, c1 = corners[j], corners[(j + 1) % 4]
            bar(k, p0 + c0, p1 + c1, 0.035)  # noqa: F821


def window(k, x, z, w, h, y, slot=LIGHT):  # noqa: F821
    k.box((x, y, z), (w, 0.06, h), slot=slot)
    k.box((x, y + 0.02, z), (0.05, 0.06, h))
    k.box((x, y + 0.02, z), (w, 0.06, 0.05))


# ================================================================ TERRAIN (top at z = 0)
def platform(k, w=4.0, d=2.0, h=0.5):
    k.box((0, 0, -h / 2), (w, d, h))
    k.box((0, 0, -0.04), (w + 0.12, d + 0.12, 0.08))
    for i, x in enumerate((-w * 0.35, 0.05, w * 0.3)):
        k.blob((x, 0, -h - 0.15), (0.6, d * 0.4, 0.3), subdiv=1, jitter=0.25, seed=10 + i)


def ramp(k):
    prism(k, [(-2, -0.5), (2, -0.5), (2, 1.5), (1.9, 1.5), (-2, 0)], -1, 1)


def step_block(k):
    k.box((0, 0, -0.25), (4, 2, 0.5))
    k.box((1, 0, 0.3), (2, 2, 0.6))
    k.box((1.6, 0, 0.9), (0.8, 2, 0.6))


def cliff(k):
    rng = random.Random(4)
    for i in range(6):
        x = -2.5 + i
        h = rng.uniform(4.5, 7.0)
        k.blob((x, rng.uniform(-0.3, 0.3), h / 2 - 0.3), (0.75, 1.1, h / 2), subdiv=1, jitter=0.12, seed=20 + i,
               flat_top=0.85)
    prism(k, [(-3.2, 0), (3.2, 0), (3.2, 4.6), (2.2, 5.3), (1.0, 4.8), (-0.3, 5.8), (-1.8, 5.0), (-3.2, 5.4)], -1.6, -0.6)


def ledge(k):
    k.box((0, 0, -0.2), (3, 1.6, 0.4))
    prism(k, [(-1.5, -0.4), (1.5, -0.4), (1.2, -1.4), (-0.8, -1.6)], -0.6, 0.6)
    rng = random.Random(7)
    for i in range(7):
        x = rng.uniform(-1.3, 1.3)
        k.limb([V((x, 0.7, -0.4)), V((x + 0.1, 0.75, -1.0)), V((x - 0.05, 0.8, -1.6 - rng.random()))],  # noqa: F821
               [0.035, 0.025, 0.01], sides=3)


def broken_edge(k):
    k.box((-0.6, 0, -0.25), (2.8, 2, 0.5))
    rng = random.Random(9)
    for i in range(6):
        y = -0.85 + i * 0.34
        L = rng.uniform(0.3, 0.9)
        k.box((0.8 + L / 2, y, -0.25 - L * 0.15), (L, 0.32, 0.45), rot=(0, R(rng.uniform(10, 30)), 0))  # noqa: F821
    for i in range(5):
        x = rng.uniform(-1.5, 1.0)
        spike(k, (x, 0.9, -0.5), (x + 0.1, 0.95, -1.2 - rng.random()), 0.05)  # noqa: F821


# ================================================================ ROCKS & CAVES
def boulder(k, s=1.0, seed=1):
    k.blob((0, 0, 0.45 * s), (0.7 * s, 0.6 * s, 0.55 * s), subdiv=1, jitter=0.2, seed=seed, flat_top=0.8)


def rock_pillar(k):
    for i, (z, r) in enumerate(((0.8, 0.9), (2.2, 0.7), (3.4, 0.55), (4.3, 0.4))):
        k.blob((0.08 * i, 0, z), (r, r * 0.9, 0.8), subdiv=1, jitter=0.15, seed=30 + i)


def cave_entrance(k):
    for i in range(9):
        a = R(i * 180 / 8)  # noqa: F821
        k.blob((math.cos(a) * 2.2, 0, math.sin(a) * 2.4 + 0.3), (0.9, 1.2, 0.9), subdiv=1, jitter=0.2, seed=40 + i)
    k.blob((0, -1.6, 1.6), (3.4, 0.8, 2.3), subdiv=1, jitter=0.15, seed=49)
    k.blob((0, -0.6, 3.6), (2.8, 1.2, 0.9), subdiv=1, jitter=0.2, seed=50)
    k.box((0, -0.75, 1.1), (2.4, 0.1, 2.2), slot=LIGHT)   # faint lamp glow deep inside the mouth  # noqa: F821


def stalactites(k):
    rng = random.Random(5)
    k.blob((0, 0, 0.15), (1.6, 0.8, 0.3), subdiv=1, jitter=0.2, seed=55)
    for i in range(6):
        x = -1.2 + i * 0.48
        spike(k, (x, rng.uniform(-0.3, 0.3), 0.0), (x + 0.05, 0, -rng.uniform(0.8, 2.4)), rng.uniform(0.12, 0.22), sides=5)  # noqa: F821


def stalagmites(k):
    rng = random.Random(6)
    for i in range(5):
        x = -1.0 + i * 0.5
        spike(k, (x, rng.uniform(-0.3, 0.3), 0.0), (x - 0.05, 0, rng.uniform(0.8, 2.2)), rng.uniform(0.15, 0.28), sides=5)  # noqa: F821


def rock_arch(k):
    for x in (-2.0, 2.0):
        for j, z in enumerate((0.8, 2.2, 3.4)):
            k.blob((x * (1 - 0.06 * j), 0, z), (0.8, 0.9, 0.8), subdiv=1, jitter=0.18, seed=60 + j + int(x))
    for j in range(5):
        x = -1.6 + j * 0.8
        k.blob((x, 0, 4.2 + 0.3 * math.sin(j / 4 * math.pi)), (0.6, 0.85, 0.55), subdiv=1, jitter=0.2, seed=70 + j)


# ================================================================ TREES & VEGETATION (silhouette style)
def dead_branch(k, rng, p, d, length, r, depth):
    d = d.normalized()
    q = p + d * length
    mid = p + d * (length * 0.5) + V((rng.uniform(-0.2, 0.2), 0, rng.uniform(-0.1, 0.2))) * length  # noqa: F821
    k.limb([p, mid, q], [r, r * 0.6, r * 0.2], sides=4 if r < 0.1 else 5)
    if depth:
        for _ in range(rng.randint(1, 3)):
            nd = d + V((rng.uniform(-0.9, 0.9), rng.uniform(-0.25, 0.25), rng.uniform(0.0, 0.8)))  # noqa: F821
            dead_branch(k, rng, mid if rng.random() < 0.5 else q, nd, length * rng.uniform(0.45, 0.65), r * 0.55, depth - 1)


def dead_tree(k, seed=1, h=7.0, lean=0.0):
    rng = random.Random(seed)
    pts = [V((lean * h * t * t, 0, h * t)) + V((rng.uniform(-0.15, 0.15), 0, 0)) for t in (0, 0.3, 0.6, 1.0)]  # noqa: F821
    k.limb(pts, [0.32, 0.24, 0.15, 0.04], sides=6)
    for a in range(5):                                                       # roots
        ang = a / 5 * 6.283 + rng.random()
        k.limb([V((0, 0, 0.5)), V((math.cos(ang) * 0.6, math.sin(ang) * 0.5, 0.05))], [0.16, 0.05], sides=4)  # noqa: F821
    for i in range(rng.randint(4, 6)):
        t = rng.uniform(0.4, 0.9)
        p = pts[0].lerp(pts[-1], t)
        d = V((rng.choice((-1, 1)) * rng.uniform(0.6, 1.0), rng.uniform(-0.3, 0.3), rng.uniform(0.2, 0.9)))  # noqa: F821
        dead_branch(k, rng, p, d, h * rng.uniform(0.2, 0.32), 0.12 * (1.2 - t), 2)


def tree_broken(k):
    rng = random.Random(11)
    k.limb([V((0, 0, 0)), V((0.1, 0, 1.8)), V((0.05, 0, 3.4))], [0.4, 0.33, 0.28], sides=6, cap=False)  # noqa: F821
    for i in range(7):
        a = i / 7 * 6.283
        spike(k, (math.cos(a) * 0.25, math.sin(a) * 0.25, 3.3), (math.cos(a) * 0.3, math.sin(a) * 0.3,
                                                                3.5 + rng.uniform(0.2, 0.9)), 0.1)  # noqa: F821
    k.limb([V((0.3, 0, 3.0)), V((1.8, 0.3, 1.6)), V((3.4, 0.4, 0.2))], [0.26, 0.22, 0.15], sides=6)  # noqa: F821
    dead_branch(k, rng, V((0.0, 0, 2.2)), V((-1, 0, 0.6)), 1.6, 0.1, 1)  # noqa: F821
    for a in range(4):
        ang = a / 4 * 6.283
        k.limb([V((0, 0, 0.5)), V((math.cos(ang) * 0.8, math.sin(ang) * 0.6, 0.0))], [0.2, 0.06], sides=4)  # noqa: F821


def stump(k):
    rng = random.Random(12)
    k.limb([V((0, 0, 0)), V((0, 0, 0.7))], [0.45, 0.38], sides=7, cap=False)  # noqa: F821
    for i in range(9):
        a = i / 9 * 6.283
        spike(k, (math.cos(a) * 0.3, math.sin(a) * 0.3, 0.65), (math.cos(a) * 0.32, math.sin(a) * 0.32,
                                                               0.75 + rng.uniform(0.05, 0.4)), 0.1)  # noqa: F821
    for a in range(5):
        ang = a / 5 * 6.283 + 0.3
        k.limb([V((0, 0, 0.35)), V((math.cos(ang) * 0.9, math.sin(ang) * 0.7, 0.0))], [0.2, 0.05], sides=4)  # noqa: F821


def ground_branch(k):
    rng = random.Random(13)
    k.limb([V((-1.4, 0, 0.08)), V((0, 0.1, 0.12)), V((1.5, 0, 0.06))], [0.09, 0.07, 0.03], sides=5)  # noqa: F821
    for i in range(5):
        x = -1.0 + i * 0.55
        dead_branch(k, rng, V((x, 0.05, 0.1)), V((rng.uniform(-0.4, 0.8), rng.uniform(-0.5, 0.5), 0.6)), 0.6, 0.035, 1)  # noqa: F821


def bush(k, seed=14, n=26, h=1.2):
    rng = random.Random(seed)
    for _ in range(n):
        a = rng.uniform(0, 6.283)
        lean = rng.uniform(0.2, 0.9)
        L = h * rng.uniform(0.6, 1.0)
        tip = (math.cos(a) * L * lean, math.sin(a) * L * lean * 0.6, L)
        spike(k, (math.cos(a) * 0.1, math.sin(a) * 0.1, 0), tip, rng.uniform(0.03, 0.06))  # noqa: F821


def grass(k):
    bush(k, seed=15, n=34, h=0.6)


# ================================================================ INDUSTRIAL STRUCTURES
def walkway(k, L=4.0):
    k.box((0, 0, 0), (L, 1.2, 0.1))
    for y in (-0.55, 0.55):
        posts(k, -L / 2 + 0.05, L / 2 - 0.05, 5, 1.0, w=0.05, y=y)
        for z in (0.55, 1.0):
            rail(k, -L / 2, L / 2, z, y=y)
    for x in (-L / 2 + 0.2, 0, L / 2 - 0.2):
        k.box((x, 0, -0.12), (0.12, 1.2, 0.14))


def truss_support(k):
    for x in (-0.5, 0.5):
        for y in (-0.5, 0.5):
            k.box((x, y, 2.0), (0.1, 0.1, 4.0))
    for z in (0.0, 1.0, 2.0, 3.0):
        for y in (-0.5, 0.5):
            bar(k, (-0.5, y, z), (0.5, y, z + 1.0), 0.05)  # noqa: F821
            bar(k, (0.5, y, z), (-0.5, y, z + 1.0), 0.05)  # noqa: F821
        k.box((0, 0, z + 1.0), (1.1, 1.1, 0.08))


def gantry(k):
    for x in (-3.0, 3.0):
        truss(k, (x, 0, 0), (x, 0, 4.5), w=0.6, n=5)
    truss(k, (-3.3, 0, 4.7), (3.3, 0, 4.7), w=0.6, n=8)
    k.box((0.6, 0, 4.25), (0.6, 0.5, 0.3))                 # trolley
    bar(k, (0.6, 0, 4.1), (0.6, 0, 2.6), 0.03)  # noqa: F821


def stairs(k, n=10, rise=0.25, run=0.3):
    for i in range(n):
        k.box((i * run, 0, (i + 0.5) * rise - 0.04), (run + 0.02, 1.0, 0.06))
    for y in (-0.52, 0.52):
        bar(k, (-0.2, y, 0.0), (n * run, y, n * rise), 0.06, 0.2)  # noqa: F821
        bar(k, (-0.1, y, 1.0), (n * run, y, n * rise + 1.0), 0.04)  # noqa: F821
        for i in (0, n // 2, n - 1):
            k.box((i * run, y, (i + 1) * rise + 0.5), (0.04, 0.04, 1.0))
    k.box((n * run + 0.5, 0, n * rise - 0.04), (1.0, 1.0, 0.08))
    for x in (n * run, n * run + 0.95):
        k.box((x, 0, n * rise / 2), (0.1, 0.1, n * rise))


def bridge(k, L=8.0):
    walkway(k, L)
    for x in (-L / 2 + 0.6, L / 2 - 0.6):
        for y in (-0.5, 0.5):
            k.box((x, y, -1.6), (0.14, 0.14, 3.1))
        bar(k, (x, -0.5, -3.0), (x, 0.5, -0.3), 0.06)  # noqa: F821
        bar(k, (x, 0.5, -3.0), (x, -0.5, -0.3), 0.06)  # noqa: F821
    bar(k, (-L / 2, 0, -0.35), (L / 2, 0, -0.35), 0.1, 0.25)  # noqa: F821


def scaffold(k):
    for x in (-1.0, 1.0):
        for y in (-0.5, 0.5):
            k.box((x, y, 2.0), (0.06, 0.06, 4.0))
    for z in (0.1, 2.0, 3.9):
        k.box((0, 0, z), (2.2, 1.1, 0.06))
    for z0 in (0.1, 2.0):
        bar(k, (-1.0, 0.5, z0), (1.0, 0.5, z0 + 1.9), 0.04)  # noqa: F821


def watchtower(k):
    for sx in (-1, 1):
        for sy in (-1, 1):
            bar(k, (sx * 1.3, sy * 1.3, 0), (sx * 0.9, sy * 0.9, 5.0), 0.14)  # noqa: F821
    for z in (1.2, 2.6, 4.0):
        f = 1.3 - 0.4 * z / 5
        for sy in (-1, 1):
            bar(k, (-f, sy * f, z), (f, sy * f, z + 1.0), 0.05)  # noqa: F821
    k.box((0, 0, 5.05), (2.4, 2.4, 0.15))
    k.box((0, 0, 6.0), (2.0, 2.0, 1.8))
    for y in (1.0,):
        window(k, -0.45, 6.2, 0.6, 0.55, y + 0.01)
        window(k, 0.45, 6.2, 0.6, 0.55, y + 0.01)
    prism(k, [(-1.4, 6.9), (1.4, 6.9), (0, 7.8)], -1.4, 1.4)
    for sy in (-1.2, 1.2):
        rail(k, -1.2, 1.2, 5.6, y=sy)
    k.box((0, 0, 7.95), (0.12, 0.12, 0.3))
    k.box((0, 0, 8.15), (0.14, 0.14, 0.12), slot=RED)  # noqa: F821
    bar(k, (0, 0, 5.05), (2.0, 0, 0.0), 0.06)  # noqa: F821  ladder line


# ================================================================ BUILDINGS & FACILITIES
def gable(k, w, d, h, roof, x=0.0):
    k.box((x, 0, h / 2), (w, d, h))
    prism(k, [(x - w / 2 - 0.15, h), (x + w / 2 + 0.15, h), (x, h + roof)], -d / 2 - 0.15, d / 2 + 0.15)


def shed(k):
    gable(k, 4.0, 3.0, 2.4, 1.0)
    k.box((-0.8, 1.52, 1.0), (0.9, 0.06, 2.0))
    window(k, 0.9, 1.5, 0.7, 0.6, 1.52)
    k.box((-0.8, 1.6, 2.3), (1.2, 0.3, 0.06))


def factory(k):
    k.box((0, 0, 3.0), (12, 7, 6))
    for i in range(4):
        x = -4.5 + i * 3
        prism(k, [(x - 1.5, 6), (x + 1.5, 6), (x + 1.5, 7.2), (x + 1.1, 7.2)], -3.4, 3.4)
    for x in (3.8, 5.2):
        cyl(k, (x, -1.5, 6), (x, -1.5, 12 + (x - 3.8)), 0.45, sides=8)  # noqa: F821
        ring(k, (x, -1.5, 10.5), 0.48, 0.06, n=10)  # noqa: F821
    for i in range(6):
        window(k, -5 + i * 1.6, 3.8, 0.9, 0.9, 3.52, slot=LIGHT if i % 3 else DARK)  # noqa: F821
    k.box((-7.5, 0, 2.0), (3, 5, 4))
    k.box((-7.5, 2.52, 1.2), (1.6, 0.06, 2.4))
    cyl(k, (-9, 2.2, 3.5), (6, 2.2, 3.5), 0.18, sides=6)  # noqa: F821


def warehouse(k):
    k.box((0, 0, 2.5), (10, 8, 5))
    pts = [(-5.1 + 10.2 * i / 10, 5 + 1.6 * math.sin(math.pi * i / 10)) for i in range(11)]
    prism(k, [(-5.1, 5)] + pts + [(5.1, 5)], -4.1, 4.1)
    k.box((-1.5, 4.03, 1.75), (3.4, 0.08, 3.5))
    for i in range(7):
        k.box((-1.5, 4.08, 0.25 + i * 0.5), (3.3, 0.04, 0.05))
    window(k, 3.2, 3.0, 0.8, 0.6, 4.03)
    k.box((3.2, 4.1, 3.6), (0.5, 0.25, 0.12))
    k.box((3.2, 4.1, 3.5), (0.4, 0.2, 0.04), slot=LIGHT)  # noqa: F821


def control_room(k):
    for x in (-1.4, 1.4):
        for y in (-1.2, 1.2):
            k.box((x, y, 0.6), (0.2, 0.2, 1.2))
    k.box((0, 0, 2.4), (3.4, 3.0, 2.4))
    k.box((0, 1.51, 2.7), (2.8, 0.06, 0.8), slot=LIGHT)  # noqa: F821
    for x in (-0.7, 0.0, 0.7):
        k.box((x, 1.55, 2.7), (0.05, 0.05, 0.8))
    k.box((0, 0, 3.7), (3.7, 3.3, 0.2))
    bar(k, (1.2, -1.0, 3.8), (1.2, -1.0, 5.2), 0.04)  # noqa: F821
    k.box((1.2, -1.0, 5.25), (0.08, 0.08, 0.08), slot=RED)  # noqa: F821


def guard_post(k):
    for x in (-0.8, 0.8):
        for y in (-0.8, 0.8):
            k.box((x, y, 1.5), (0.15, 0.15, 3.0))
    bar(k, (-0.8, 0.8, 0.2), (0.8, 0.8, 2.8), 0.05)  # noqa: F821
    k.box((0, 0, 4.0), (2.0, 2.0, 2.0))
    for x in (-0.45, 0.45):
        window(k, x, 4.3, 0.6, 0.6, 1.01)
    k.box((0, 0, 5.1), (2.4, 2.4, 0.2))
    k.box((0, 0, 5.4), (0.4, 0.4, 0.3))
    cyl(k, (0, 1.2, 5.35), (0, 1.5, 5.2), 0.12, sides=8)  # noqa: F821
    cyl(k, (0, 1.5, 5.2), (0, 1.53, 5.19), 0.1, sides=8, slot=LIGHT)  # noqa: F821


# ================================================================ PROPS & CONTAINERS
def wood_crate(k, s=1.0):
    k.box((0, 0, 0.5 * s), (0.94 * s, 0.94 * s, 0.94 * s))
    for y in (-0.5 * s, 0.5 * s):
        for z in (0.04 * s, 0.96 * s):
            k.box((0, y, z), (s, 0.06 * s, 0.08 * s))
        for x in (-0.46 * s, 0.46 * s):
            k.box((x, y, 0.5 * s), (0.08 * s, 0.06 * s, s))
        bar(k, (-0.42 * s, y, 0.08 * s), (0.42 * s, y, 0.92 * s), 0.07 * s, 0.05 * s)  # noqa: F821


def metal_crate(k):
    k.box((0, 0, 0.55), (1.2, 1.0, 1.1))
    for x in (-0.4, 0.0, 0.4):
        k.box((x, 0.51, 0.55), (0.08, 0.04, 1.0))
    for y in (-0.51, 0.51):
        bar(k, (-0.55, y, 0.05), (0.55, y, 1.05), 0.05, 0.03)  # noqa: F821
    k.box((0, 0, 1.12), (1.25, 1.05, 0.05))


def pallet(k):
    for y in (-0.45, 0, 0.45):
        k.box((0, y, 0.06), (1.2, 0.1, 0.12))
    for i in range(7):
        k.box((-0.54 + i * 0.18, 0, 0.14), (0.12, 1.0, 0.03))


def drum(k):
    cyl(k, (0, 0, 0), (0, 0, 0.85), 0.29, sides=10)  # noqa: F821
    for z in (0.28, 0.57):
        ring(k, (0, 0, z), 0.3, 0.025, n=12)  # noqa: F821
    cyl(k, (0, 0, 0.85), (0, 0, 0.88), 0.27, sides=10)  # noqa: F821
    cyl(k, (0.15, 0, 0.88), (0.15, 0, 0.92), 0.04, sides=6)  # noqa: F821


def ibc_tank(k):
    pallet(k)
    k.box((0, 0, 0.7), (1.05, 0.9, 1.0))
    for x in (-0.55, -0.18, 0.18, 0.55):
        k.box((x, 0.47, 0.7), (0.04, 0.04, 1.1))
        k.box((x, -0.47, 0.7), (0.04, 0.04, 1.1))
    for z in (0.3, 0.7, 1.1):
        for y in (-0.47, 0.47):
            rail(k, -0.58, 0.58, z, w=0.035, y=y)
    cyl(k, (0, 0, 1.2), (0, 0, 1.3), 0.12, sides=8)  # noqa: F821
    cyl(k, (0.4, 0.45, 0.3), (0.4, 0.6, 0.3), 0.06, sides=6)  # noqa: F821


def cable_spool(k):
    for y in (-0.42, 0.42):
        cyl(k, (0, y - 0.04, 0.6), (0, y + 0.04, 0.6), 0.6, sides=12)  # noqa: F821
    cyl(k, (0, -0.4, 0.6), (0, 0.4, 0.6), 0.38, sides=10)  # noqa: F821
    for i in range(4):
        ring(k, (0, -0.3 + i * 0.2, 0.6), 0.42, 0.06, n=12, axis="Y")  # noqa: F821


def sandbags(k):
    rng = random.Random(16)
    for row, (n, z) in enumerate(((4, 0.13), (3, 0.36), (2, 0.58))):
        for i in range(n):
            x = (i - (n - 1) / 2) * 0.62
            k.blob((x + rng.uniform(-0.04, 0.04), 0, z), (0.32, 0.22, 0.13), subdiv=1, jitter=0.08, seed=80 + row * 5 + i)


# ================================================================ MACHINERY & INTERACTIVE
def generator(k):
    k.box((0, 0, 0.1), (1.8, 1.0, 0.2))
    k.box((0, 0, 0.75), (1.6, 0.9, 1.1))
    for i in range(6):
        k.box((-0.55 + i * 0.08, 0.46, 0.8), (0.03, 0.03, 0.7))
    k.box((0.45, 0.46, 0.85), (0.5, 0.04, 0.45))
    k.box((0.45, 0.49, 0.95), (0.18, 0.02, 0.12), slot=LIGHT)  # noqa: F821
    k.box((0.65, 0.49, 0.7), (0.06, 0.02, 0.06), slot=RED)  # noqa: F821
    cyl(k, (-0.6, -0.3, 1.3), (-0.6, -0.3, 1.8), 0.07, sides=6)  # noqa: F821
    for x in (-0.75, 0.75):
        bar(k, (x, -0.45, 1.3), (x, 0.45, 1.3), 0.05)  # noqa: F821


def control_panel(k):
    k.box((0, 0, 0.55), (1.0, 0.6, 1.1))
    prism(k, [(-0.5, 1.1), (0.5, 1.1), (0.5, 1.45), (-0.5, 1.25)], -0.3, 0.3)
    k.box((0, 0.31, 1.25), (0.6, 0.02, 0.18), rot=(R(-35), 0, 0), slot=RED)  # noqa: F821
    for i, x in enumerate((-0.3, -0.1, 0.1, 0.3)):
        k.box((x, 0.31, 0.85), (0.08, 0.03, 0.08), slot=LIGHT if i % 2 else RED)  # noqa: F821
    k.box((0, 0.31, 0.45), (0.7, 0.02, 0.4))


def lever(k):
    k.box((0, 0, 0.12), (0.5, 0.35, 0.24))
    k.box((0, 0, 0.27), (0.12, 0.25, 0.06))
    bar(k, (0, 0, 0.27), (0.3, 0, 0.85), 0.05)  # noqa: F821
    k.blob((0.32, 0, 0.9), (0.06, 0.06, 0.09), subdiv=1, jitter=0.05, seed=3, slot=RED)  # noqa: F821


def valve(k):
    cyl(k, (0, 0, 0), (0, 0, 0.9), 0.1, sides=8)  # noqa: F821
    cyl(k, (0, 0, 0.75), (0, 0.22, 0.75), 0.06, sides=6)  # noqa: F821
    ring(k, (0, 0.24, 0.75), 0.32, 0.05, n=14, axis="Y", slot=RED)  # noqa: F821
    for a in (0, 60, 120):
        ca, sa = math.cos(R(a)), math.sin(R(a))  # noqa: F821
        bar(k, (-ca * 0.3, 0.24, 0.75 - sa * 0.3), (ca * 0.3, 0.24, 0.75 + sa * 0.3), 0.03, slot=RED)  # noqa: F821


def pump(k):
    k.box((0, 0, 0.1), (1.6, 0.7, 0.2))
    cyl(k, (-0.7, 0, 0.55), (0.1, 0, 0.55), 0.3, sides=10)  # noqa: F821
    for i in range(5):
        ring(k, (-0.6 + i * 0.15, 0, 0.55), 0.32, 0.03, n=10, axis="X")  # noqa: F821
    k.blob((0.45, 0, 0.55), (0.35, 0.32, 0.35), subdiv=1, jitter=0.05, seed=4)
    cyl(k, (0.45, 0, 0.85), (0.45, 0, 1.4), 0.12, sides=8)  # noqa: F821
    cyl(k, (0.75, 0, 0.5), (1.1, 0, 0.5), 0.12, sides=8)  # noqa: F821


def conveyor(k, L=5.0):
    k.box((0, 0, 0.9), (L, 0.9, 0.12))
    for i in range(int(L / 0.35)):
        cyl(k, (-L / 2 + 0.2 + i * 0.35, -0.45, 0.82), (-L / 2 + 0.2 + i * 0.35, 0.45, 0.82), 0.06, sides=6)  # noqa: F821
    for y in (-0.48, 0.48):
        k.box((0, y, 0.92), (L + 0.1, 0.05, 0.25))
    for x in (-L / 2 + 0.3, 0, L / 2 - 0.3):
        for y in (-0.4, 0.4):
            k.box((x, y, 0.42), (0.08, 0.08, 0.84))
    k.box((L / 2 - 0.3, -0.6, 0.6), (0.5, 0.3, 0.5))
    for i, x in enumerate((-1.0, 0.5, 1.6)):
        k.box((x, 0, 1.15), (0.6, 0.6, 0.4) if i != 1 else (0.5, 0.5, 0.5))


# ================================================================ PIPES & UTILITIES
def pipe_junction(k):
    cyl(k, (-1.5, 0, 0.4), (1.5, 0, 0.4), 0.22, sides=10)  # noqa: F821
    cyl(k, (0, 0, 0.4), (0, 0, 1.8), 0.2, sides=10)  # noqa: F821
    for c, ax in (((-1.2, 0, 0.4), "X"), ((1.2, 0, 0.4), "X"), ((0, 0, 1.4), "Z")):
        ring(k, c, 0.26, 0.07, n=10, axis=ax)  # noqa: F821
    for x in (-1.0, 1.0):
        k.box((x, 0, 0.1), (0.15, 0.5, 0.2))


def valve_pipe(k):
    cyl(k, (-1.5, 0, 0.4), (1.5, 0, 0.4), 0.2, sides=10)  # noqa: F821
    k.box((0, 0, 0.4), (0.5, 0.5, 0.5))
    cyl(k, (0, 0, 0.65), (0, 0, 1.0), 0.05, sides=6)  # noqa: F821
    ring(k, (0, 0, 1.0), 0.28, 0.045, n=12, slot=RED)  # noqa: F821
    for x in (-1.0, 1.0):
        ring(k, (x, 0, 0.4), 0.24, 0.06, n=10, axis="X")  # noqa: F821


def wall_vent(k):
    k.box((0, 0, 0.6), (1.2, 0.2, 1.2))
    for i in range(7):
        k.box((0, 0.12, 0.15 + i * 0.15), (1.0, 0.05, 0.05), rot=(R(30), 0, 0))  # noqa: F821


def fan(k):
    k.box((0, 0, 0.75), (1.5, 0.3, 1.5))
    ring(k, (0, 0.16, 0.75), 0.6, 0.06, n=16, axis="Y")  # noqa: F821
    cyl(k, (0, 0.05, 0.75), (0, 0.22, 0.75), 0.12, sides=8)  # noqa: F821
    for a in range(5):
        ang = R(a * 72)  # noqa: F821
        k.box((math.cos(ang) * 0.3, 0.18, 0.75 + math.sin(ang) * 0.3), (0.5, 0.03, 0.16), rot=(R(15), -ang, 0))  # noqa: F821
    for i in range(5):
        k.box((-0.6 + i * 0.3, 0.2, 0.75), (0.02, 0.02, 1.3))


def duct(k):
    k.box((-0.5, 0, 0.5), (3.0, 0.8, 0.8))
    k.box((1.0, 0, 1.6), (0.8, 0.8, 2.2))
    for x in (-1.6, -0.6, 0.4):
        k.box((x, 0, 0.5), (0.06, 0.86, 0.86))
    k.box((1.0, 0, 2.75), (1.0, 1.0, 0.1))


def steam_stack(k):
    cyl(k, (0, 0, 0), (0, 0, 6.0), 0.4, sides=10, r2=0.32)  # noqa: F821
    for z in (1.5, 3.0, 4.5):
        ring(k, (0, 0, z), 0.4, 0.06, n=12)  # noqa: F821
    cyl(k, (0, 0, 6.0), (0, 0, 6.3), 0.42, sides=10)  # noqa: F821
    for i in range(6):
        bar(k, (0.35, 0.25, 0.3 + i * 0.9), (0.35, 0.25, 0.6 + i * 0.9), 0.03)  # noqa: F821


# ================================================================ FENCES & SECURITY
def chain_fence(k, L=3.0, h=2.2, barbed=False):
    posts(k, -L / 2, L / 2, 3, h + 0.1, w=0.08)
    for z in (0.08, h):
        rail(k, -L / 2, L / 2, z, w=0.045)
    n = 14
    for i in range(n):
        x = -L / 2 + L * i / n
        bar(k, (x, 0, 0.1), (x + L / n * 2, 0, h - 0.05), 0.015)  # noqa: F821
        bar(k, (x + L / n * 2, 0, 0.1), (x, 0, h - 0.05), 0.015)  # noqa: F821
    if barbed:
        for x in (-L / 2, 0, L / 2):
            bar(k, (x, 0, h), (x, 0.35, h + 0.4), 0.04)  # noqa: F821
        for i in range(10):
            x = -L / 2 + L * i / 9
            ring(k, (x, 0.2, h + 0.3), 0.16, 0.012, n=8, axis="X")  # noqa: F821


def concrete_barrier(k):
    prism(k, [(-0.3, 0), (0.3, 0), (0.26, 0.25), (0.1, 0.4), (0.1, 0.8), (-0.1, 0.8), (-0.1, 0.4), (-0.26, 0.25)],
          -1.0, 1.0)
    # authored across Y: rotate so it runs along X
    for v in k.bm.verts:
        v.co.x, v.co.y = v.co.y, -v.co.x


def railing(k, L=3.0):
    posts(k, -L / 2, L / 2, 4, 1.05, w=0.05)
    for z in (0.5, 1.05):
        rail(k, -L / 2, L / 2, z, w=0.05)


def sliding_gate(k):
    for x in (-2.2, 2.2):
        k.box((x, 0, 1.35), (0.2, 0.2, 2.7))
        k.box((x, 0, 2.75), (0.16, 0.16, 0.12), slot=RED)  # noqa: F821
    k.box((0, 0, 0.1), (4.2, 0.08, 0.06))
    k.box((0, 0, 2.3), (4.2, 0.08, 0.08))
    for x in (-2.0, 0, 2.0):
        k.box((x, 0, 1.2), (0.07, 0.07, 2.2))
    bar(k, (-2.0, 0, 0.12), (0, 0, 2.28), 0.06)  # noqa: F821
    bar(k, (0, 0, 0.12), (2.0, 0, 2.28), 0.06)  # noqa: F821
    for i in range(16):
        x = -2.0 + i * 0.25
        k.box((x, 0, 1.2), (0.015, 0.02, 2.1))
    k.box((1.0, 0.05, 1.0), (0.8, 0.03, 0.4))
    stripes(k, 0.65, 1.35, 1.0, 0.36, 0.08, 6)


def turnstile(k):
    k.box((0, 0, 1.25), (1.4, 1.2, 0.1))
    for x in (-0.65, 0.65):
        for y in (-0.55, 0.55):
            k.box((x, y, 0.62), (0.06, 0.06, 1.25))
    cyl(k, (0, 0, 0), (0, 0, 1.2), 0.06, sides=6)  # noqa: F821
    for a in range(3):
        for z in (0.3, 0.6, 0.9):
            ang = R(a * 120)  # noqa: F821
            bar(k, (0, 0, z), (math.cos(ang) * 0.5, math.sin(ang) * 0.5, z), 0.03)  # noqa: F821
    k.box((0.6, 0.6, 1.35), (0.1, 0.06, 0.1), slot=RED)  # noqa: F821


def cctv(k):
    k.box((0, -0.05, 0.0), (0.2, 0.1, 0.3))
    bar(k, (0, 0, 0.0), (0, 0.35, 0.1), 0.05)  # noqa: F821
    k.box((0, 0.5, 0.05), (0.18, 0.4, 0.18), rot=(R(-15), 0, 0))  # noqa: F821
    k.box((0, 0.5, 0.17), (0.22, 0.44, 0.03), rot=(R(-15), 0, 0))  # noqa: F821
    k.box((0, 0.71, 0.0), (0.1, 0.02, 0.1), rot=(R(-15), 0, 0), slot=RED)  # noqa: F821


# ================================================================ WATER & FLUIDS (meshes; their light comes from Glow2)
def waterfall(k):
    rng = random.Random(17)
    for i in range(7):
        x = -1.5 + i * 0.5
        top = 5.0 + rng.uniform(-0.2, 0.2)
        k.limb([V((x, 0, top)), V((x + 0.02, 0.35, top - 0.6)), V((x, 0.5, 2.5)), V((x, 0.55, 0.0))],  # noqa: F821
               [0.28, 0.3, 0.32, 0.36], sides=4, slot=LIGHT, cap=False, twist=0.785)  # noqa: F821
    for i in range(6):
        k.blob((-1.4 + i * 0.55, 0.6, 0.15), (0.45, 0.4, 0.3), subdiv=1, jitter=0.3, seed=90 + i, slot=LIGHT)  # noqa: F821
    k.box((0, -0.3, 5.1), (3.6, 0.8, 0.3))


def leak_pipe(k):
    k.box((0, -0.15, 1.5), (0.6, 0.3, 0.6))
    cyl(k, (0, 0, 1.5), (0, 0.4, 1.5), 0.08, sides=8)  # noqa: F821
    cyl(k, (0, 0.38, 1.5), (0, 0.42, 1.0), 0.04, sides=5, slot=LIGHT, r2=0.02)  # noqa: F821
    cyl(k, (0, 0.42, 1.0), (0, 0.44, 0.02), 0.02, sides=4, slot=LIGHT)  # noqa: F821
    cyl(k, (0, 0.44, 0), (0, 0.44, 0.01), 0.4, sides=10, slot=LIGHT)  # noqa: F821


def puddle(k):
    k.blob((0, 0, 0.0), (1.4, 0.9, 0.02), subdiv=1, jitter=0.25, seed=93, slot=LIGHT)  # noqa: F821


# ================================================================ LIGHTING PROPS (light geometry = Glow2 / Glow)
def street_lamp(k):
    cyl(k, (0, 0, 0), (0, 0, 4.2), 0.07, sides=6, r2=0.05)  # noqa: F821
    cyl(k, (0, 0, 0), (0, 0, 0.3), 0.15, sides=6)  # noqa: F821
    bar(k, (0, 0, 4.1), (0.7, 0, 4.3), 0.05)  # noqa: F821
    prism(k, [(0.45, 4.35), (1.0, 4.35), (0.9, 4.15), (0.55, 4.15)], -0.15, 0.15)
    k.box((0.72, 0, 4.13), (0.32, 0.22, 0.03), slot=LIGHT)  # noqa: F821


def hanging_lamp(k):
    bar(k, (0, 0, 0), (0, 0, -0.9), 0.02)  # noqa: F821
    cyl(k, (0, 0, -0.9), (0, 0, -1.2), 0.06, sides=8, r2=0.35)  # noqa: F821
    k.blob((0, 0, -1.2), (0.1, 0.1, 0.08), subdiv=1, jitter=0.0, slot=LIGHT)  # noqa: F821


def cage_lamp(k):
    k.box((0, 0, 0.0), (0.24, 0.24, 0.05))
    k.box((0, 0, 0.52), (0.26, 0.26, 0.06))
    cyl(k, (0, 0, 0.05), (0, 0, 0.48), 0.09, sides=8, slot=LIGHT)  # noqa: F821
    for a in range(6):
        ang = a / 6 * 6.283
        bar(k, (math.cos(ang) * 0.13, math.sin(ang) * 0.13, 0.03), (math.cos(ang) * 0.13, math.sin(ang) * 0.13, 0.5), 0.015)  # noqa: F821
    ring(k, (0, 0, 0.62), 0.06, 0.015, n=8, axis="Y")  # noqa: F821


def spotlight(k):
    for a in (0, 120, 240):
        ang = R(a)  # noqa: F821
        bar(k, (0, 0, 1.3), (math.cos(ang) * 0.6, math.sin(ang) * 0.6, 0.0), 0.035)  # noqa: F821
    cyl(k, (0, 0, 1.3), (0, 0, 1.5), 0.04, sides=6)  # noqa: F821
    cyl(k, (-0.25, 0, 1.6), (0.2, 0, 1.68), 0.2, sides=10, r2=0.24)  # noqa: F821
    cyl(k, (0.2, 0, 1.68), (0.22, 0, 1.685), 0.21, sides=10, slot=LIGHT)  # noqa: F821
    ring(k, (0, 0, 1.6), 0.26, 0.02, n=8, axis="Y")  # noqa: F821


def wall_light(k):
    k.box((0, -0.05, 0), (0.18, 0.1, 0.3))
    bar(k, (0, 0, 0.05), (0, 0.3, 0.1), 0.04)  # noqa: F821
    cyl(k, (0, 0.35, 0.15), (0, 0.35, -0.02), 0.06, sides=8, r2=0.18)  # noqa: F821
    cyl(k, (0, 0.35, -0.02), (0, 0.35, -0.03), 0.16, sides=8, slot=LIGHT)  # noqa: F821


def alarm_light(k):
    cyl(k, (0, 0, 0), (0, 0, 1.6), 0.05, sides=6)  # noqa: F821
    k.box((0, 0, 0.05), (0.3, 0.3, 0.1))
    cyl(k, (0, 0, 1.6), (0, 0, 1.68), 0.12, sides=8)  # noqa: F821
    cyl(k, (0, 0, 1.68), (0, 0, 1.92), 0.1, sides=8, slot=RED)  # noqa: F821
    cyl(k, (0, 0, 1.92), (0, 0, 1.97), 0.11, sides=8)  # noqa: F821


def floodlight(k):
    k.box((0, 0, 0.1), (0.6, 0.6, 0.2))
    cyl(k, (0, 0, 0.2), (0, 0, 5.0), 0.08, sides=6)  # noqa: F821
    bar(k, (-0.6, 0, 5.0), (0.6, 0, 5.0), 0.06)  # noqa: F821
    for x in (-0.45, 0.45):
        k.box((x, 0.08, 5.25), (0.4, 0.2, 0.32), rot=(R(-20), 0, 0))  # noqa: F821
        k.box((x, 0.19, 5.22), (0.34, 0.02, 0.26), rot=(R(-20), 0, 0), slot=LIGHT)  # noqa: F821


# ================================================================ SET DRESSING
def rebar(k):
    k.blob((0, 0, 0.25), (0.9, 0.6, 0.3), subdiv=1, jitter=0.25, seed=95, flat_top=0.6)
    rng = random.Random(18)
    for i in range(6):
        x = rng.uniform(-0.6, 0.6)
        p0 = V((x, rng.uniform(-0.3, 0.3), 0.35))  # noqa: F821
        p1 = p0 + V((rng.uniform(-0.3, 0.3), 0, rng.uniform(0.5, 1.0)))  # noqa: F821
        p2 = p1 + V((rng.uniform(-0.5, 0.5), rng.uniform(-0.2, 0.2), rng.uniform(-0.3, 0.2)))  # noqa: F821
        k.limb([p0, p1, p2], [0.02, 0.02, 0.015], sides=4, cap=False)


def sign_board(k):
    for x in (-0.55, 0.55):
        k.box((x, 0, 0.8), (0.07, 0.07, 1.6))
    k.box((0, 0, 1.35), (1.4, 0.05, 0.6))
    stripes(k, -0.65, 0.65, 1.35, 0.5, 0.04, 8)


def barricade(k):
    k.box((0, 0, 0.85), (1.6, 0.06, 0.28))
    stripes(k, -0.75, 0.75, 0.85, 0.24, 0.04, 8)
    k.box((0, 0, 0.42), (1.6, 0.06, 0.12))
    for x in (-0.65, 0.65):
        for s in (-1, 1):
            bar(k, (x, 0, 1.0), (x, s * 0.35, 0.0), 0.06)  # noqa: F821


def traffic_cone(k):
    k.box((0, 0, 0.02), (0.4, 0.4, 0.04))
    cyl(k, (0, 0, 0.04), (0, 0, 0.7), 0.15, sides=8, r2=0.025, slot=STRIPE)  # noqa: F821
    cyl(k, (0, 0, 0.32), (0, 0, 0.44), 0.105, sides=8, r2=0.085)  # noqa: F821


def tarp_cover(k):
    k.box((-0.3, 0, 0.5), (1.2, 1.0, 1.0))
    k.box((0.6, 0, 0.35), (0.8, 0.9, 0.7))
    k.blob((0.1, 0, 0.55), (1.35, 0.75, 0.6), subdiv=2, jitter=0.08, seed=97, flat_top=0.85)
    for x in (-1.1, 1.2):
        k.box((x, 0, 0.06), (0.3, 1.2, 0.12))


def tire(k):
    for i in range(12):
        a0, a1 = i / 12 * 6.283, (i + 1) / 12 * 6.283
        k.limb([V((math.cos(a0) * 0.33, math.sin(a0) * 0.33, 0.12)),  # noqa: F821
                V((math.cos(a1) * 0.33, math.sin(a1) * 0.33, 0.12))], [0.12, 0.12], sides=5, cap=False)  # noqa: F821


def broken_wall(k):
    rng = random.Random(19)
    for i in range(8):
        x = -1.75 + i * 0.5
        h = rng.uniform(0.8, 3.0) if 1 < i < 6 else rng.uniform(2.2, 3.0)
        k.box((x, 0, h / 2), (0.5, 0.35, h))
    k.box((-0.2, 0, 1.6), (0.6, 0.38, 0.8))
    for i in range(6):
        k.blob((rng.uniform(-1.5, 1.5), 0.5, 0.12), (0.25, 0.2, 0.15), subdiv=1, jitter=0.3, seed=100 + i)
    rebar_pts = [(-0.4, 2.0), (0.6, 1.4), (1.1, 2.2)]
    for x, z in rebar_pts:
        k.limb([V((x, 0, z)), V((x + 0.1, 0.05, z + 0.5))], [0.015, 0.012], sides=4, cap=False)  # noqa: F821


def concrete_slab(k):
    k.box((0, 0, 0.5), (2.6, 1.6, 0.2), rot=(0, R(-20), 0))  # noqa: F821
    for i in range(4):
        x = 0.8 + i * 0.12
        k.limb([V((x * math.cos(R(20)), -0.6 + i * 0.4, 0.5 + x * math.sin(R(20)))),  # noqa: F821
                V((x + 0.5, -0.6 + i * 0.4, 1.3))], [0.015, 0.012], sides=4, cap=False)  # noqa: F821


# ================================================================ MODULAR ROOM PIECES (4 m grid, 4 m tall)
def floor_tile(k):
    k.box((0, 0, -0.1), (4, 4, 0.2))
    for x in (-1, 0, 1):
        k.box((x * 1.33, 0, 0.005), (0.03, 4, 0.01))
    k.box((0, 0, 0.005), (4, 0.03, 0.01))


def wall_panel(k):
    k.box((0, 0, 2), (4, 0.3, 4))
    for x in (-1.9, 1.9):
        k.box((x, 0.18, 2), (0.2, 0.08, 4))
    k.box((0, 0.17, 3.9), (4, 0.06, 0.2))
    k.box((0, 0.17, 0.1), (4, 0.06, 0.2))


def wall_frame(k, hole_x0, hole_x1, hole_z0, hole_z1):
    if hole_x0 > -2:
        k.box(((-2 + hole_x0) / 2, 0, 2), (hole_x0 + 2, 0.3, 4))
    if hole_x1 < 2:
        k.box(((2 + hole_x1) / 2, 0, 2), (2 - hole_x1, 0.3, 4))
    w = hole_x1 - hole_x0
    if hole_z0 > 0:
        k.box(((hole_x0 + hole_x1) / 2, 0, hole_z0 / 2), (w, 0.3, hole_z0))
    k.box(((hole_x0 + hole_x1) / 2, 0, (4 + hole_z1) / 2), (w, 0.3, 4 - hole_z1))
    for x in (hole_x0, hole_x1):
        k.box((x, 0.17, (hole_z0 + hole_z1) / 2), (0.08, 0.08, hole_z1 - hole_z0 + 0.08))
    for z in (hole_z0, hole_z1):
        k.box(((hole_x0 + hole_x1) / 2, 0.17, z), (w + 0.08, 0.08, 0.08))


def wall_window(k):
    wall_frame(k, -1.0, 1.0, 1.4, 3.0)
    k.box((0, 0.17, 2.2), (0.05, 0.05, 1.6))
    k.box((0, 0.17, 2.2), (2.0, 0.05, 0.05))


def wall_door(k):
    wall_frame(k, -0.6, 0.6, 0.0, 2.4)
    k.box((0, 0.2, 2.65), (0.18, 0.1, 0.1), slot=RED)  # noqa: F821


def room_vent(k):
    wall_panel(k)
    k.box((0, 0.2, 2.6), (1.0, 0.06, 0.7))
    for i in range(5):
        k.box((0, 0.24, 2.35 + i * 0.13), (0.9, 0.04, 0.04))


def roller_door(k):
    wall_frame(k, -1.6, 1.6, 0.0, 3.2)
    for i in range(16):
        k.box((0, 0.02, 0.1 + i * 0.2), (3.2, 0.06, 0.17))
    stripes(k, -1.6, 1.6, 0.25, 0.3, 0.07, 12)
    for x in (-1.9, 1.9):
        k.box((x, 0.2, 3.5), (0.15, 0.1, 0.12), slot=RED)  # noqa: F821
    k.box((0, 0.1, 3.45), (3.4, 0.3, 0.3))


def security_door(k):
    wall_frame(k, -0.6, 0.6, 0.0, 2.4)
    k.box((0, 0.0, 1.2), (1.18, 0.1, 2.38))
    k.box((0, 0.06, 1.75), (0.35, 0.04, 0.35), slot=LIGHT)  # noqa: F821
    k.box((0.45, 0.07, 1.1), (0.06, 0.06, 0.3))
    k.box((0, 0.2, 2.65), (0.6, 0.1, 0.15), slot=LIGHT)  # noqa: F821


def cell_gate(k):
    k.box((0, 0, 0.05), (2.0, 0.2, 0.1))
    k.box((0, 0, 2.55), (2.0, 0.2, 0.1))
    for x in (-1.0, 1.0):
        k.box((x, 0, 1.3), (0.15, 0.2, 2.6))
    for i in range(9):
        k.box((-0.8 + i * 0.2, 0, 1.3), (0.04, 0.04, 2.5))
    k.box((0, 0, 1.2), (2.0, 0.06, 0.08))


# ================================================================ export
ASSETS = []


def asset(name, fn, *args, **kw):
    ASSETS.append((name, fn, args, kw))


T = [("Platform", platform), ("Platform_Long", lambda k: platform(k, w=8.0)), ("Ramp", ramp), ("Step", step_block),
     ("Cliff", cliff), ("Ledge", ledge), ("BrokenEdge", broken_edge),
     ("Boulder_S", lambda k: boulder(k, 0.6, 1)), ("Boulder_M", lambda k: boulder(k, 1.2, 2)),
     ("Boulder_L", lambda k: boulder(k, 2.2, 3)), ("RockPillar", rock_pillar), ("CaveEntrance", cave_entrance),
     ("Stalactites", stalactites), ("Stalagmites", stalagmites), ("RockArch", rock_arch),
     ("DeadTree_A", lambda k: dead_tree(k, 1, 7.0)), ("DeadTree_B", lambda k: dead_tree(k, 2, 9.0, 0.08)),
     ("DeadTree_C", lambda k: dead_tree(k, 3, 5.5, -0.15)), ("TreeBroken", tree_broken), ("Stump", stump),
     ("Branch", ground_branch), ("Bush", bush), ("Grass", grass),
     ("Walkway", walkway), ("TrussSupport", truss_support), ("Gantry", gantry), ("Stairs", stairs),
     ("Bridge", bridge), ("Scaffold", scaffold), ("Watchtower", watchtower),
     ("Shed", shed), ("Factory", factory), ("Warehouse", warehouse), ("ControlRoom", control_room),
     ("GuardPost", guard_post),
     ("WoodCrate", wood_crate), ("WoodCrate_S", lambda k: wood_crate(k, 0.6)), ("MetalCrate", metal_crate),
     ("Pallet", pallet), ("Drum", drum), ("IBCTank", ibc_tank), ("CableSpool", cable_spool), ("Sandbags", sandbags),
     ("Generator", generator), ("ControlPanel", control_panel), ("Lever", lever), ("Valve", valve), ("Pump", pump),
     ("Conveyor", conveyor),
     ("PipeJunction", pipe_junction), ("ValvePipe", valve_pipe), ("WallVent", wall_vent), ("Fan", fan),
     ("Duct", duct), ("SteamStack", steam_stack),
     ("ChainFence", chain_fence), ("BarbedFence", lambda k: chain_fence(k, barbed=True)),
     ("ConcreteBarrier", concrete_barrier), ("Railing", railing), ("SlidingGate", sliding_gate),
     ("Turnstile", turnstile), ("CCTV", cctv),
     ("Waterfall", waterfall), ("LeakPipe", leak_pipe), ("Puddle", puddle),
     ("StreetLamp", street_lamp), ("HangingLamp", hanging_lamp), ("CageLamp", cage_lamp), ("Spotlight", spotlight),
     ("WallLight", wall_light), ("AlarmLight", alarm_light), ("Floodlight", floodlight),
     ("Rebar", rebar), ("SignBoard", sign_board), ("Barricade", barricade), ("Cone", traffic_cone),
     ("TarpCover", tarp_cover), ("Tire", tire), ("BrokenWall", broken_wall), ("ConcreteSlab", concrete_slab),
     ("FloorTile", floor_tile), ("WallPanel", wall_panel), ("WallWindow", wall_window), ("WallDoor", wall_door),
     ("RoomVent", room_vent), ("RollerDoor", roller_door), ("SecurityDoor", security_door), ("CellGate", cell_gate)]
for nm, fn in T:
    asset("SM_LF_" + nm, fn)

failed = []
for name, fn, args, kw in ASSETS:
    try:
        k = Kit()  # noqa: F821
        fn(k, *args, **kw)
        for v in k.bm.verts:          # Unreal's FBX import flips Y: mirror so the +Y "front" faces the game camera
            v.co.y = -v.co.y
        export(k, name)  # noqa: F821
    except Exception as e:
        import traceback
        traceback.print_exc()
        failed.append((name, repr(e)))
print("LF_ENV_DONE", COUNT[0], "exported;", len(failed), "failed", failed)  # noqa: F821
