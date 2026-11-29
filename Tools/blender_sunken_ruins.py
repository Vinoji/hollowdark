"""Blender script: THE SUNKEN RUINS kit (chapter 2) - original low-poly faceted pieces after the chapter 2 asset sheet:
mossy stone-block arches, walls, pillars, banners, lantern posts, torches, braziers, hanging lamps, barrels, pottery,
rubble, wood debris, mossy blocks, chains, a cart wheel, the floodgate frame + grate + wooden wheel, rope-bridge
planks / posts, ruined houses and towers with lit windows, a vista aqueduct, and the Guardian (a giant round sunken
machine with one eye).
Slots: "Stone", "Moss", "Wood", "Metal", "Glow" (warm lamp light / windows), "Red" (banner cloth, the Guardian's eye).
Conventions: metres, +X along the level, +Y toward the game camera, z = 0 ground (the wheel and eye: pivot at centre).
Exports FBX to Saved/SunkenRuins/ as SM_RU_*.  Run: blender -b -P Tools/blender_sunken_ruins.py"""
import math
import os
import random

_here = os.path.dirname(os.path.abspath(__file__))
_code = open(os.path.join(_here, "blender_forest_props.py"), encoding="utf-8").read()
exec(_code[:_code.index("def bent(")])  # Kit, bmesh, bpy, Matrix, Vector

OUT = os.path.join(os.path.dirname(_here), "Saved", "SunkenRuins")  # noqa: F811  (Kit.export reads these globals)
os.makedirs(OUT, exist_ok=True)
SLOTS = ("Stone", "Moss", "Wood", "Metal", "Glow", "Red", "Leaf", "Pale")  # noqa: F811
STONE, MOSS, WOOD, METAL, GLOW, RED, LEAF, PALE = range(8)
V = Vector  # noqa: F821
R = math.radians
DONE = []


# ================================================================ helpers
def cyl(k, a, b, r, sides=8, slot=STONE, r2=None):
    a, b = V(a), V(b)
    d = b - a
    tmp = bmesh.new()  # noqa: F821
    bmesh.ops.create_cone(tmp, cap_ends=True, cap_tris=False, segments=sides, radius1=r,  # noqa: F821
                          radius2=r if r2 is None else r2, depth=d.length)
    rot = V((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
    bmesh.ops.transform(tmp, matrix=Matrix.Translation((a + b) / 2) @ rot, verts=tmp.verts)  # noqa: F821
    k.merge(tmp, slot)


def bar(k, a, b, w, h=None, slot=WOOD):
    a, b = V(a), V(b)
    d = b - a
    tmp = bmesh.new()  # noqa: F821
    bmesh.ops.create_cube(tmp, size=1.0)  # noqa: F821
    rot = V((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
    bmesh.ops.transform(tmp, matrix=Matrix.Translation((a + b) / 2) @ rot @ Matrix.Diagonal((w, h or w, d.length, 1)),  # noqa: F821
                        verts=tmp.verts)
    k.merge(tmp, slot)


def blocks(k, x0, x1, z0, z1, y0, y1, rng, bh=0.42, bw=(0.55, 0.95), jag=0.0, slot=STONE, gap=0.025, skip=None):
    """A wall of stone blocks between x0..x1, z0..z1 (courses of height bh, staggered), y0..y1 deep.
    jag > 0 knocks blocks off the top (ruined)."""
    z = z0
    row = 0
    placed = []
    while z < z1 - 0.05:
        h = min(bh * rng.uniform(0.85, 1.1), z1 - z)
        x = x0 - (rng.uniform(0.1, 0.4) if row % 2 else 0.0)
        while x < x1 - 0.05:
            w = rng.uniform(*bw)
            a, b = max(x, x0), min(x + w, x1)
            if b - a > 0.08 and not (jag and z > z1 - jag * rng.uniform(0.3, 1.6)) and not (skip and skip((a + b) / 2, z, a, b, z + h)):
                out = rng.uniform(-0.03, 0.03)
                k.box(((a + b) / 2, (y0 + y1) / 2 + out, z + h / 2),
                      (b - a - gap, (y1 - y0) * rng.uniform(0.94, 1.0), h - gap),
                      rot=(0, rng.uniform(-0.015, 0.015), rng.uniform(-0.01, 0.01)), slot=slot)
                placed.append((a, b, z + h, y0, y1))
            x += w
        z += h
        row += 1
    LAST[0] = placed
    return placed


LAST = [[]]
LEFT_PIER = [[]]


def tops(placed):
    """the blocks nothing sits on (the real top of a ruined wall)"""
    out = []
    for a, b, zt, y0, y1 in placed:
        if not any(a2 < b - 0.05 and b2 > a + 0.05 and abs(zt2 - zt) > 0.05 and zt2 > zt for a2, b2, zt2, _, _ in placed):
            out.append((a, b, zt, y0, y1))
    return out


def moss_on(k, placed, rng, n=3, thick=0.1):
    """moss lying ON top blocks (never floating over a gap)"""
    t = tops(placed)
    for i in range(min(n, len(t))):
        a, b, zt, y0, y1 = rng.choice(t)
        k.blob(((a + b) / 2 + rng.uniform(-0.1, 0.1), rng.uniform(y0, y1) * 0.6, zt + thick * 0.25),
               (min(0.4, (b - a) * 0.6), (y1 - y0) * 0.45, thick), subdiv=1, jitter=0.25,
               seed=rng.randint(0, 9999), slot=MOSS, flat_top=0.2)


def moss_top(k, x0, x1, z, y0, y1, rng, n=None, thick=0.12):
    n = n or max(1, int((x1 - x0) / 0.7))
    for i in range(n):
        x = rng.uniform(x0, x1)
        k.blob((x, rng.uniform(y0, y1), z), (rng.uniform(0.3, 0.6), (y1 - y0) * 0.45, thick), subdiv=1, jitter=0.3,
               seed=rng.randint(0, 9999), slot=MOSS, flat_top=0.3)


def vine(k, x, y, z, length, rng):
    pts = [V((x, y, z))]
    for i in range(5):
        pts.append(pts[-1] + V((rng.uniform(-0.12, 0.12), rng.uniform(-0.02, 0.02), -length / 5)))
    k.limb(pts, [0.04, 0.035, 0.03, 0.025, 0.02, 0.012], sides=4, slot=MOSS)
    for p in pts[1:-1]:
        if rng.random() < 0.7:
            k.blob((p.x + rng.uniform(-0.08, 0.08), p.y + 0.03, p.z), (0.09, 0.04, 0.07), subdiv=0, jitter=0.3,
                   seed=rng.randint(0, 9999), slot=MOSS)


ONLY = [n for n in os.environ.get("RU_ONLY", "").split(",") if n]   # e.g. RU_ONLY=SM_RU_Cart exports just those


def asset(name, fn, *args, **kw):
    if ONLY and name not in ONLY:
        return
    try:
        k = Kit()  # noqa: F821
        fn(k, *args, **kw)
        k.export(name)
        DONE.append(name)
    except Exception as e:
        print("FAILED", name, repr(e))


# ================================================================ architecture
def spandrel_skip(cx, zb, a, b, zt, spring, r_in, r_out):
    """skip a wall block that would cut into the arch: its middle must sit on / above the ring's outside, and its
    bottom must stay above the opening (it may overlap the ring stones, which hides the joint)"""
    near = 0.0 if a < 0 < b else min(abs(a), abs(b))
    if near >= r_out:
        return False
    ext = spring + math.sqrt(max(0.0, r_out ** 2 - min(abs(cx), r_out) ** 2))
    hole = spring + math.sqrt(max(0.0, r_in ** 2 - min(near, r_in) ** 2)) if near < r_in else -1e9
    return (zb + zt) / 2 < ext - 0.2 or zb < hole + 0.05


def arch(k, span=4.4, h=4.6, depth=1.2, broken=False, seed=1):
    rng = random.Random(seed)
    pier = 1.1
    y0, y1 = -depth / 2, depth / 2
    r_in = span / 2
    spring = h - r_in - 0.5
    # left pier, right pier (broken: short and jagged)
    LEFT_PIER[0] = blocks(k, -r_in - pier, -r_in, 0, spring, y0, y1, rng)
    blocks(k, r_in, r_in + pier, 0, spring * (0.45 if broken else 1.0), y0, y1, rng, jag=0.8 if broken else 0.0)
    for x in (-r_in - pier / 2, r_in + pier / 2):
        k.box((x, 0, 0.12), (pier + 0.2, depth + 0.2, 0.24))       # plinths
    # voussoirs
    n = 13
    stop = n // 2 + 1 if broken else n
    for i in range(stop):
        a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
        am = (a0 + a1) / 2
        r0, r1 = r_in, r_in + 0.6
        c = V((-math.cos(am) * (r0 + r1) / 2, 0, spring + math.sin(am) * (r0 + r1) / 2))
        w = (a1 - a0) * (r0 + r1) / 2 - 0.03
        k.box(c, (w, depth, 0.6), rot=(0, -(math.pi / 2 - am), 0))
    k.box((0, 0, spring + r_in + 0.62), (0.34, depth * 1.02, 0.5)) if not broken else None   # keystone
    if not broken:
        r_out = r_in + 0.6
        # spandrels and the top courses: every block outside the arch ring (no gaps over the haunches)
        ring = lambda cx, zb, a, b, zt: spandrel_skip(cx, zb, a, b, zt, spring, r_in, r_out)
        top = blocks(k, -r_in - pier, r_in + pier, spring, h + 0.4, y0, y1, rng, jag=0.4, skip=ring)
        moss_on(k, top, rng, 6)
        for x in (-1.6, -0.5, 0.8, 1.7):
            vine(k, x, y1 + 0.03, spring + r_in + 0.4, rng.uniform(0.8, 1.8), rng)
    else:
        r_out = r_in + 0.6
        ring = lambda cx, zb, a, b, zt: spandrel_skip(cx, zb, a, b, zt, spring, r_in, r_out)
        side = blocks(k, -r_in - pier, -0.3, spring, h, y0, y1, rng, jag=1.4, skip=ring)
        moss_on(k, side or LEFT_PIER[0], rng, 2)
        for i in range(5):                                          # fallen stones at the broken side
            k.box((r_in + rng.uniform(-0.6, 1.8), rng.uniform(-0.4, 0.6), 0.2), (rng.uniform(0.4, 0.7), 0.5, 0.35),
                  rot=(0, 0, rng.uniform(-0.5, 0.5)))
        vine(k, -r_in - 0.3, y1 + 0.03, spring, 1.4, rng)


def wall(k, length=4.0, h=3.0, depth=0.8, ruined=False, banner=False, seed=3):
    rng = random.Random(seed)
    pl = blocks(k, -length / 2, length / 2, 0, h, -depth / 2, depth / 2, rng, jag=1.6 if ruined else 0.0)
    if not ruined:
        k.box((0, 0, h + 0.08), (length + 0.1, depth + 0.12, 0.16))   # cap stones
        moss_top(k, -length / 2, length / 2, h + 0.18, -depth / 2, depth / 2, rng)
    else:
        moss_on(k, pl, rng, 3)
        for i in range(6):
            k.box((rng.uniform(-length / 2, length / 2), depth / 2 + rng.uniform(0.1, 0.6), 0.15),
                  (rng.uniform(0.3, 0.6), 0.4, 0.3), rot=(0, rng.uniform(-0.3, 0.3), rng.uniform(-0.6, 0.6)))
    for i in range(3):
        vine(k, rng.uniform(-length / 2, length / 2), depth / 2 + 0.03, h * (0.5 if ruined else 0.98), rng.uniform(0.6, 1.6), rng)
    if banner:
        banner_cloth(k, 0, depth / 2 + 0.05, h - 0.3, 0.8, 1.8)


def banner_cloth(k, x, y, top, w, h):
    bar(k, (x - w / 2 - 0.1, y, top), (x + w / 2 + 0.1, y, top), 0.06, slot=WOOD)
    # cloth in 3 strips with a notched end
    for i in range(3):
        xa = x - w / 2 + w * i / 3
        k.box((xa + w / 6, y, top - h / 2), (w / 3 - 0.01, 0.02, h), rot=(0, 0, 0), slot=RED)
    for s in (-1, 1):
        k.box((x + s * w / 4, y, top - h - 0.15), (w / 2 - 0.02, 0.02, 0.3), rot=(0, s * 0.5, 0), slot=RED)
    # pale sigil: an eye shape
    k.box((x, y + 0.02, top - h * 0.45), (0.32, 0.01, 0.12), slot=STONE)
    k.box((x, y + 0.03, top - h * 0.45), (0.1, 0.01, 0.1), slot=RED)


def pillar(k, h=4.6, broken=False, seed=5):
    rng = random.Random(seed)
    k.box((0, 0, 0.15), (1.0, 1.0, 0.3))
    k.box((0, 0, 0.38), (0.86, 0.86, 0.16))
    top = h * (0.45 if broken else 1.0)
    drums = 6 if not broken else 3
    z = 0.46
    for i in range(drums):
        dz = (top - 0.46 - (0 if broken else 0.4)) / drums
        cyl(k, (0, 0, z + 0.01), (0, 0, z + dz - 0.02), 0.36 * rng.uniform(0.97, 1.0), sides=10)
        z += dz
    if broken:
        for i in range(3):                                          # jagged snapped top
            k.box((rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), top + 0.1), (0.3, 0.3, 0.3),
                  rot=(rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4), rng.uniform(0, 1)))
        cyl(k, (0.9, 0.3, 0.36), (2.0, 0.6, 0.36), 0.36, sides=10)  # a fallen drum
        moss_top(k, -0.3, 0.3, top + 0.15, -0.3, 0.3, rng, 1, 0.1)
    else:
        k.box((0, 0, top - 0.25), (0.9, 0.9, 0.22))
        k.box((0, 0, top - 0.06), (1.1, 1.1, 0.16))
        moss_top(k, -0.5, 0.5, top + 0.05, -0.5, 0.5, rng, 2)
        vine(k, 0.2, 0.5, top - 0.1, 1.6, rng)


def ledge(k, length=2.0, seed=7):
    """cornice stones for the front edge of a roof / platform (top at z = 0)"""
    rng = random.Random(seed)
    x = -length / 2
    while x < length / 2 - 0.05:
        w = min(rng.uniform(0.45, 0.75), length / 2 - x)
        k.box((x + w / 2, 0, -0.14), (w - 0.03, 0.42, 0.28), rot=(0, 0, rng.uniform(-0.02, 0.02)))
        x += w
    k.box((0, -0.05, -0.36), (length, 0.3, 0.16))
    for i in range(int(length / 0.8)):
        if rng.random() < 0.6:
            k.blob((rng.uniform(-length / 2, length / 2), 0.1, 0.0), (0.3, 0.2, 0.06), subdiv=1, jitter=0.3,
                   seed=rng.randint(0, 9999), slot=MOSS, flat_top=0.3)
    vine(k, rng.uniform(-length / 3, length / 3), 0.22, -0.2, rng.uniform(0.5, 1.0), rng)


def house(k, w=5.0, h=5.5, d=3.5, seed=11, tower=False):
    """ruined stone house (tower: tall, pointed windows); windows glow warm, broken roof beams"""
    rng = random.Random(seed)
    blocks(k, -w / 2, w / 2, 0, h, -d / 2, d / 2, rng, bh=0.6, bw=(0.8, 1.3), jag=0.0 if not tower else 1.0)
    rows = (1.2, 2.9, 4.6, 6.3, 8.0) if tower else (1.4, 3.4)
    for z in rows:
        if z + 1.0 > h - 0.6:
            continue
        for x in ((-w / 4, w / 4) if not tower else (0.0,)):
            lit = rng.random() < 0.55
            k.box((x, d / 2 + 0.01, z + 0.5), (0.7, 0.04, 1.0), slot=GLOW if lit else METAL)
            k.box((x, d / 2 + 0.05, z + 1.08), (0.9, 0.12, 0.16))           # lintel
            k.box((x, d / 2 + 0.05, z - 0.04), (0.9, 0.14, 0.1))            # sill
            if tower:
                k.box((x, d / 2 + 0.04, z + 1.2), (0.5, 0.1, 0.4), rot=(0, R(45), 0))   # pointed top
    if not tower:
        # pitched roof: two sloping slabs meeting at a ridge beam, one side broken open (rafters show)
        rise = w * 0.38
        ang = math.atan2(rise, w / 2)
        L = math.hypot(w / 2, rise) + 0.25
        for side in (-1, 1):
            c = V((side * w / 4, 0, h - 0.6 + rise / 2))
            if side == 1:
                k.box(c, (L, d + 0.4, 0.16), rot=(0, side * ang, 0), slot=WOOD)        # whole slope
            else:
                k.box(c + V((0, -d / 4 - 0.1, 0)), (L, d / 2, 0.16), rot=(0, side * ang, 0), slot=WOOD)   # half: broken
                for yy in (0.25, 0.75, 1.25):
                    if yy < d / 2 + 0.2:
                        bar(k, (-w / 2 - 0.1, yy, h - 0.65), (0, yy, h - 0.6 + rise), 0.12, slot=WOOD)
        bar(k, (0, -d / 2 - 0.2, h - 0.6 + rise + 0.05), (0, d / 2 + 0.2, h - 0.6 + rise + 0.05), 0.16, slot=WOOD)
        # gable: blocks stepping up under the roof
        for i in range(3):
            zz = h + i * 0.45
            ww = w * (1 - (i + 1) * 0.28)
            if ww > 0.4:
                blocks(k, -ww / 2, ww / 2, zz - 0.6, zz - 0.15, d / 2 - 0.5, d / 2, rng, bh=0.45)
        moss_on(k, LAST[0], rng, 1)
    else:
        pl = blocks(k, -w / 2 - 0.2, w / 2 + 0.2, h, h + 0.5, -d / 2 - 0.2, d / 2 + 0.2, rng, bh=0.5, jag=0.6)
        moss_on(k, pl, rng, 3)
    for i in range(3):
        vine(k, rng.uniform(-w / 2, w / 2), d / 2 + 0.03, h - 0.3, rng.uniform(1.0, 2.4), rng)


def aqueduct(k, n=6, span=4.0, h=9.0, seed=13):
    """vista silhouette: a row of tall arches (far background)"""
    rng = random.Random(seed)
    for i in range(n):
        x = (i - n / 2) * (span + 1.2)
        if rng.random() < 0.2 and i not in (0, n - 1):
            continue                                                       # a collapsed bay
        sub = Kit()  # noqa: F821
        arch(sub, span, h * rng.uniform(0.9, 1.0), 1.6, broken=rng.random() < 0.25, seed=rng.randint(0, 999))
        bmesh.ops.translate(sub.bm, vec=V((x, 0, 0)), verts=sub.bm.verts)  # noqa: F821
        me = bpy.data.meshes.new("t")  # noqa: F821
        sub.bm.to_mesh(me)
        sub.bm.free()
        k.bm.from_mesh(me)
        bpy.data.meshes.remove(me)  # noqa: F821


# ================================================================ props
def lantern(k, c, s=1.0):
    x, y, z = c
    k.box((x, y, z + 0.18 * s), (0.26 * s, 0.26 * s, 0.04 * s), slot=METAL)
    k.box((x, y, z - 0.18 * s), (0.24 * s, 0.24 * s, 0.04 * s), slot=METAL)
    k.box((x, y, z), (0.18 * s, 0.18 * s, 0.32 * s), slot=GLOW)
    for dx in (-1, 1):
        for dy in (-1, 1):
            k.box((x + dx * 0.11 * s, y + dy * 0.11 * s, z), (0.025 * s, 0.025 * s, 0.36 * s), slot=METAL)
    cyl(k, (x, y, z + 0.2 * s), (x, y, z + 0.3 * s), 0.05 * s, sides=6, slot=METAL, r2=0.01)


def lantern_post(k):
    bar(k, (0, 0, 0), (0, 0, 2.6), 0.14, slot=WOOD)
    bar(k, (0, 0, 2.4), (0.7, 0, 2.4), 0.1, slot=WOOD)
    bar(k, (0, 0, 2.0), (0.4, 0, 2.4), 0.07, slot=WOOD)
    k.box((0, 0, 0.1), (0.4, 0.4, 0.2))
    bar(k, (0.62, 0, 2.35), (0.62, 0, 2.15), 0.02, slot=METAL)
    lantern(k, (0.62, 0, 1.95), 1.0)


def torch(k):
    """wall torch: bracket + stick + flame (z = 0 at the bracket)"""
    bar(k, (0, -0.1, 0), (0, 0.15, 0), 0.06, slot=METAL)
    bar(k, (0, 0.15, -0.25), (0, 0.22, 0.25), 0.06, slot=WOOD)
    cyl(k, (0, 0.22, 0.22), (0, 0.22, 0.34), 0.07, sides=6, slot=METAL)
    k.limb([V((0, 0.22, 0.32)), V((0.02, 0.22, 0.5)), V((-0.01, 0.22, 0.68))], [0.08, 0.06, 0.01], sides=5, slot=GLOW)


def brazier(k):
    for a in range(3):
        t = a * 2.094
        bar(k, (math.cos(t) * 0.35, math.sin(t) * 0.35, 0), (math.cos(t) * 0.18, math.sin(t) * 0.18, 0.75), 0.05, slot=METAL)
    cyl(k, (0, 0, 0.7), (0, 0, 0.95), 0.25, sides=8, slot=METAL, r2=0.42)
    k.blob((0, 0, 0.95), (0.33, 0.33, 0.12), subdiv=1, jitter=0.3, seed=3, slot=GLOW)
    for i in range(4):
        t = i * 1.57 + 0.4
        k.limb([V((math.cos(t) * 0.15, math.sin(t) * 0.15, 0.98)), V((math.cos(t) * 0.1, math.sin(t) * 0.1, 1.25 + 0.08 * i))],
               [0.09, 0.01], sides=4, slot=GLOW)


def hanging_lamp(k):
    for i in range(6):
        z = -0.12 * i
        k.box((0, 0, z - 0.06), (0.03, 0.06 if i % 2 else 0.01, 0.1), slot=METAL)
    lantern(k, (0, 0, -0.95), 1.1)


def chain(k, length=2.5):
    n = int(length / 0.12)
    for i in range(n):
        if i % 2:
            k.box((0, 0, -0.12 * i), (0.02, 0.08, 0.13), slot=METAL)
        else:
            k.box((0, 0, -0.12 * i), (0.08, 0.02, 0.13), slot=METAL)


def barrel(k):
    cyl(k, (0, 0, 0), (0, 0, 0.45), 0.3, sides=10, slot=WOOD, r2=0.34)
    cyl(k, (0, 0, 0.45), (0, 0, 0.9), 0.34, sides=10, slot=WOOD, r2=0.3)
    for z in (0.12, 0.45, 0.78):
        cyl(k, (0, 0, z - 0.03), (0, 0, z + 0.03), 0.35 if z == 0.45 else 0.33, sides=10, slot=METAL)


def pots(k):
    rng = random.Random(17)
    for x, y, s in ((0, 0, 1.0), (0.45, 0.15, 0.75), (-0.4, 0.2, 0.6)):
        k.limb([V((x, y, 0)), V((x, y, 0.2 * s)), V((x, y, 0.45 * s)), V((x, y, 0.62 * s)), V((x, y, 0.7 * s))],
               [0.12 * s, 0.24 * s, 0.22 * s, 0.09 * s, 0.11 * s], sides=8, slot=STONE, cap=False)
        k.box((x, y, 0.02), (0.2 * s, 0.2 * s, 0.04))
    k.limb([V((0.1, -0.4, 0.15)), V((0.45, -0.45, 0.2))], [0.15, 0.1], sides=7, slot=STONE)   # one on its side
    for i in range(4):
        k.box((rng.uniform(-0.5, 0.6), rng.uniform(-0.6, 0.0), 0.02), (0.12, 0.08, 0.03), rot=(0, 0, rng.uniform(0, 3)))


def rubble(k, seed=19, n=7, spread=1.2):
    rng = random.Random(seed)
    for i in range(n):
        s = rng.uniform(0.2, 0.5)
        k.box((rng.uniform(-spread, spread), rng.uniform(-0.5, 0.5), s * 0.35), (s * 1.3, s, s * 0.7),
              rot=(rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), rng.uniform(0, 3)))
    k.blob((0, 0, 0), (spread * 0.8, 0.5, 0.2), subdiv=1, jitter=0.35, seed=seed, slot=STONE, flat_top=0.4)


def wood_debris(k):
    rng = random.Random(23)
    for i in range(5):
        a = rng.uniform(0, 3.14)
        L = rng.uniform(1.0, 2.0)
        z = 0.08 + 0.1 * i
        bar(k, (-math.cos(a) * L / 2, -math.sin(a) * L / 2 * 0.4, z), (math.cos(a) * L / 2, math.sin(a) * L / 2 * 0.4, z + rng.uniform(-0.05, 0.3)),
            rng.uniform(0.12, 0.2), 0.06, slot=WOOD)


def mossy_block(k):
    rng = random.Random(29)
    k.box((0, 0, 0.45), (0.95, 0.95, 0.9), rot=(0, 0, 0.05))
    moss_top(k, -0.45, 0.45, 0.92, -0.45, 0.45, rng, 3, 0.15)
    vine(k, 0.1, 0.5, 0.9, 0.6, rng)


def cart_wheel(k, r=0.55):
    """wooden wheel in the XZ plane (faces the camera), pivot at the hub"""
    n = 14
    for i in range(n):
        a0, a1 = i / n * 6.283, (i + 1.05) / n * 6.283
        bar(k, (math.cos(a0) * r, 0, math.sin(a0) * r), (math.cos(a1) * r, 0, math.sin(a1) * r), 0.1, 0.14, slot=WOOD)
    for i in range(8):
        a = i / 8 * 6.283
        bar(k, (0, 0, 0), (math.cos(a) * r * 0.95, 0, math.sin(a) * r * 0.95), 0.06, slot=WOOD)
    cyl(k, (0, -0.12, 0), (0, 0.12, 0), 0.1, sides=8, slot=METAL)


def gate_wheel(k):
    """the floodgate's wheel: big iron-bound wooden wheel with handles, XZ plane, pivot at the hub"""
    r = 0.7
    n = 16
    for i in range(n):
        a0, a1 = i / n * 6.283, (i + 1.05) / n * 6.283
        bar(k, (math.cos(a0) * r, 0, math.sin(a0) * r), (math.cos(a1) * r, 0, math.sin(a1) * r), 0.12, 0.16, slot=WOOD)
        bar(k, (math.cos(a0) * (r + 0.07), 0.0, math.sin(a0) * (r + 0.07)), (math.cos(a1) * (r + 0.07), 0, math.sin(a1) * (r + 0.07)), 0.04, 0.17, slot=METAL)
    for i in range(6):
        a = i / 6 * 6.283
        bar(k, (0, 0, 0), (math.cos(a) * r, 0, math.sin(a) * r), 0.08, slot=WOOD)
        bar(k, (math.cos(a) * (r + 0.05), 0, math.sin(a) * (r + 0.05)), (math.cos(a) * (r + 0.3), 0, math.sin(a) * (r + 0.3)), 0.06, slot=WOOD)
    cyl(k, (0, -0.25, 0), (0, 0.18, 0), 0.14, sides=8, slot=METAL)


def wheel_stand(k):
    """the gearbox the wheel turns on: a stone base and an iron housing (the wheel hub sits at z 1.1, y +0.4)"""
    rng = random.Random(31)
    blocks(k, -0.6, 0.6, 0, 0.7, -0.5, 0.3, rng, bh=0.35, bw=(0.4, 0.6))
    k.box((0, -0.1, 0.95), (0.8, 0.6, 0.5), slot=METAL)
    cyl(k, (0, -0.1, 1.1), (0, 0.4, 1.1), 0.12, sides=8, slot=METAL)
    for x in (-0.3, 0.3):
        k.box((x, 0.21, 0.95), (0.08, 0.02, 0.4), slot=METAL)
    cyl(k, (0.5, -0.1, 0.7), (0.5, -0.1, 3.0), 0.06, sides=6, slot=METAL)        # the rod up to the sluice
    moss_top(k, -0.6, 0.6, 0.72, -0.5, 0.3, rng, 2, 0.08)


def gate_frame(k, w=3.2, h=3.8, depth=1.4):
    """stone frame round the sluice opening (opening 2.4 x 2.8), face toward +Y"""
    rng = random.Random(37)
    ow, oh = 2.4, 2.8
    blocks(k, -w / 2 - 0.8, -ow / 2, 0, h, -depth / 2, depth / 2, rng)
    blocks(k, ow / 2, w / 2 + 0.8, 0, h, -depth / 2, depth / 2, rng)
    blocks(k, -ow / 2, ow / 2, oh, h, -depth / 2, depth / 2, rng)
    k.box((0, 0, oh + 0.15), (ow + 0.4, depth + 0.1, 0.3))                       # lintel
    for x in (-ow / 2 - 0.1, ow / 2 + 0.1):                                          # grooves the grate slides in
        k.box((x, depth / 2 - 0.15, oh / 2), (0.12, 0.12, oh + 0.6), slot=METAL)
    k.box((0, 0, h + 0.15), (w + 1.8, depth + 0.2, 0.3))
    moss_top(k, -w / 2 - 0.8, w / 2 + 0.8, h + 0.3, -depth / 2, depth / 2, rng, 5)
    for x in (-1.9, -0.6, 1.0, 2.0):
        vine(k, x, depth / 2 + 0.04, h + 0.1, rng.uniform(0.6, 1.6), rng)
    for x in (-2.2, 2.2):
        k.box((x, depth / 2 + 0.04, h - 0.6), (0.12, 0.06, 0.2), slot=METAL)


def grate(k, w=2.4, h=2.8):
    """the iron portcullis that lifts: bars + cross bars, bottom at z = 0"""
    for i in range(9):
        x = -w / 2 + 0.1 + i * (w - 0.2) / 8
        k.box((x, 0, h / 2), (0.07, 0.07, h), slot=METAL)
        cyl(k, (x, 0, 0), (x, 0, -0.12), 0.045, sides=4, slot=METAL, r2=0.005)
    for z in (0.5, 1.4, 2.3, h - 0.05):
        k.box((0, 0.02, z), (w, 0.05, 0.1), slot=METAL)


def bridge_plank(k):
    """1 x 1 x 1 m nominal (the chase scales it to the plank size): three boards across the bridge"""
    for i in range(3):
        y = -0.33 + i * 0.33
        k.box((0, y, 0), (0.98, 0.3, 1.0), rot=(0.0, 0.0, (i - 1) * 0.01), slot=WOOD)


def bridge_post(k):
    """rope-bridge post with a lantern hook, rope ties at z 1.1"""
    bar(k, (0, 0, -1.2), (0, 0, 1.4), 0.2, slot=WOOD)
    k.box((0, 0, 1.45), (0.26, 0.26, 0.1), slot=WOOD)
    for z in (0.3, 1.05):
        cyl(k, (0, -0.13, z), (0, 0.13, z), 0.13, sides=6, slot=WOOD)
    bar(k, (0, 0, 1.3), (0.35, 0, 1.3), 0.06, slot=WOOD)
    lantern(k, (0.35, 0, 1.0), 0.8)


def rope(k, length=13.0, sag=0.8):
    pts = []
    for i in range(17):
        t = i / 16
        pts.append(V((t * length, 0, -sag * 4 * t * (1 - t))))
    k.limb(pts, [0.03] * len(pts), sides=4, slot=WOOD, cap=False)


# ================================================================ the Guardian
def guardian(k):
    """a giant round machine half sunk in the basin: a stone-and-iron disc in a broken ring, plates, pipes, moss.
    Faces +Y; the eye socket at the centre front (the eye itself is SM_RU_GuardianEye). About 20 m across."""
    rng = random.Random(41)
    R0 = 8.0
    # the disc: a faceted drum facing +Y
    cyl(k, (0, -2.5, 8.0), (0, 1.5, 8.0), R0, sides=20, slot=METAL)
    cyl(k, (0, 1.5, 8.0), (0, 2.3, 8.0), R0 * 0.82, sides=20, slot=STONE)
    # armour plates round the face
    for i in range(16):
        a = i / 16 * 6.283
        c = V((math.cos(a) * R0 * 0.62, 2.35, 8.0 + math.sin(a) * R0 * 0.62))
        k.box(c, (2.2, 0.4, 1.0), rot=(0, -a, 0), slot=STONE if i % 3 else METAL)
    # the socket: rings stepping in
    for r, y in ((3.0, 2.5), (2.3, 2.75), (1.7, 2.9)):
        for i in range(14):
            a0, a1 = i / 14 * 6.283, (i + 1.05) / 14 * 6.283
            bar(k, (math.cos(a0) * r, y, 8 + math.sin(a0) * r), (math.cos(a1) * r, y, 8 + math.sin(a1) * r), 0.45, 0.4, slot=METAL)
    cyl(k, (0, 2.3, 8.0), (0, 2.6, 8.0), 1.6, sides=14, slot=METAL)              # dark socket back
    # broken outer ring (an arc of stone blocks)
    for i in range(22):
        if 7 < i < 10:
            continue
        a0, a1 = i / 22 * 6.283, (i + 0.92) / 22 * 6.283
        am = (a0 + a1) / 2
        rr = R0 + 1.4
        c = V((math.cos(am) * rr, 0.0, 8 + math.sin(am) * rr))
        k.box(c, ((a1 - a0) * rr, 2.0, 1.4), rot=(0, -am + math.pi / 2, 0))
    # pipes and cables hanging down into the water
    for x in (-6.5, -3.0, 4.0, 6.0):
        k.limb([V((x, 1.0, 3.0)), V((x * 1.1, 1.5, 1.0)), V((x * 1.2, 2.0, -1.0))], [0.35, 0.32, 0.3], sides=6, slot=METAL)
    for x in (-5, -2, 2, 5.5):
        chain_pts = [V((x, 2.4, 8 + rng.uniform(2, 5)))]
        for j in range(4):
            chain_pts.append(chain_pts[-1] + V((rng.uniform(-0.2, 0.2), 0.05, -1.2)))
        k.limb(chain_pts, [0.06] * 5, sides=4, slot=METAL)
    # moss and vines over the top
    for i in range(14):
        a = rng.uniform(0.35, 2.8)
        k.blob((math.cos(a) * (R0 + 0.8), rng.uniform(-1, 1.5), 8 + math.sin(a) * (R0 + 1.1)), (1.4, 1.2, 0.5),
               subdiv=1, jitter=0.35, seed=rng.randint(0, 9999), slot=MOSS)
    for i in range(12):
        a = rng.uniform(0.4, 2.7)
        vine(k, math.cos(a) * R0 * 0.9, 2.5, 8 + math.sin(a) * R0 * 0.9, rng.uniform(2.0, 5.0), rng)
    # two small side lights (dead until the eye opens)
    for x in (-5.0, 5.0):
        k.box((x, 2.6, 8.0), (0.5, 0.1, 0.25), slot=METAL)


def guardian_eye(k):
    """the lens: faces +Y, pivot at the centre (scaled in Z to open)"""
    cyl(k, (0, 0, 0), (0, 0.25, 0), 1.5, sides=16, slot=RED)
    cyl(k, (0, 0.25, 0), (0, 0.35, 0), 0.55, sides=12, slot=GLOW)


# ================================================================ export
asset("SM_RU_ArchLarge", arch)
asset("SM_RU_ArchBroken", arch, broken=True, seed=2)
asset("SM_RU_Wall", wall)
asset("SM_RU_WallBanner", wall, banner=True, seed=4)
asset("SM_RU_WallRuined", wall, ruined=True, seed=6)
asset("SM_RU_Pillar", pillar)
asset("SM_RU_PillarBroken", pillar, broken=True, seed=8)
asset("SM_RU_Ledge", ledge)
asset("SM_RU_House", house)
asset("SM_RU_HouseB", house, 4.0, 4.2, 3.0, 12)
asset("SM_RU_Tower", house, 3.2, 10.0, 3.2, 14, True)
asset("SM_RU_Aqueduct", aqueduct)
asset("SM_RU_Banner", lambda k: (bar(k, (0, 0, 0), (0, 0, 3.6), 0.1, slot=WOOD), banner_cloth(k, 0.55, 0, 3.4, 0.9, 2.0)))
asset("SM_RU_LanternPost", lantern_post)
asset("SM_RU_Torch", torch)
asset("SM_RU_Brazier", brazier)
asset("SM_RU_HangingLamp", hanging_lamp)
asset("SM_RU_Chain", chain)
asset("SM_RU_Barrel", barrel)
asset("SM_RU_Pots", pots)
asset("SM_RU_Rubble", rubble)
asset("SM_RU_WoodDebris", wood_debris)
asset("SM_RU_MossyBlock", mossy_block)
asset("SM_RU_CartWheel", cart_wheel)
asset("SM_RU_GateWheel", gate_wheel)
asset("SM_RU_WheelStand", wheel_stand)
asset("SM_RU_GateFrame", gate_frame)
asset("SM_RU_Grate", grate)
asset("SM_RU_BridgePlank", bridge_plank)
asset("SM_RU_BridgePost", bridge_post)
asset("SM_RU_Rope", rope)
asset("SM_RU_Guardian", guardian)
asset("SM_RU_GuardianEye", guardian_eye)
print("SUNKEN_RUINS_DONE", len(DONE))


# ================================================================ v3: water, floors, vines, banners
def pour(k, w=2.2):
    """water pouring out of the sluice: a sheet curving out and down 3.2 m (the waterfall material flows in world
    space, so the UVs do not matter). Top lip at z = 0, it falls toward +Y."""
    prof = [(0.0, 0.0), (0.3, -0.06), (0.55, -0.35), (0.72, -0.9), (0.82, -1.7), (0.88, -2.5), (0.9, -3.2)]
    for i in range(len(prof) - 1):
        (y0, z0), (y1, z1) = prof[i], prof[i + 1]
        a, b = V((0, y0, z0)), V((0, y1, z1))
        d = b - a
        tmp = bmesh.new()  # noqa: F821
        bmesh.ops.create_cube(tmp, size=1.0)  # noqa: F821
        rot = V((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
        th = 0.12 + 0.05 * i
        bmesh.ops.transform(tmp, matrix=Matrix.Translation((a + b) / 2) @ rot @ Matrix.Diagonal((w * (1 + 0.04 * i), th, d.length + 0.04, 1)),  # noqa: F821
                            verts=tmp.verts)
        k.merge(tmp, GLOW)


def foam(k):
    """the churn where the pour hits the water (centred, z = 0 is the surface)"""
    rng = random.Random(43)
    for i in range(9):
        k.blob((rng.uniform(-1.2, 1.2), rng.uniform(-0.3, 0.5), 0.0), (rng.uniform(0.35, 0.6), rng.uniform(0.3, 0.5), rng.uniform(0.12, 0.25)),
               subdiv=1, jitter=0.35, seed=rng.randint(0, 9999), slot=GLOW)


def floor_tiles(k, seed=47):
    """flagstones for a 2 m x 7 m stretch of walkway (x -1..1, y -3.5..3.5), top at z = 0; a few moss tufts"""
    rng = random.Random(seed)
    y = -3.5
    while y < 3.49:
        d = min(rng.uniform(0.45, 0.65), 3.5 - y)
        x = -1.0 - rng.uniform(0.0, 0.3)
        while x < 0.99:
            w = rng.uniform(0.45, 0.8)
            a, b = max(x, -1.0), min(x + w, 1.0)
            if b - a > 0.06:
                top = rng.uniform(-0.012, 0.0)
                k.box(((a + b) / 2, y + d / 2, top - 0.04), (b - a - 0.035, d - 0.035, 0.08),
                      rot=(rng.uniform(-0.006, 0.006), rng.uniform(-0.006, 0.006), rng.uniform(-0.02, 0.02)))
                if rng.random() < 0.07:
                    k.blob((b, y + d * rng.uniform(0.2, 0.8), 0.0), (0.12, 0.1, 0.03), subdiv=0, jitter=0.3,
                           seed=rng.randint(0, 9999), slot=MOSS)
            x += w
        y += d


def vine_curtain(k, length=3.0, seed=53):
    """vines hanging down over an edge (top at z = 0, they hang toward -z just in front of y = 0)"""
    rng = random.Random(seed)
    k.blob((0, 0.02, 0.0), (length / 2, 0.15, 0.08), subdiv=1, jitter=0.3, seed=seed, slot=MOSS, flat_top=0.2)
    for i in range(int(length * 2.2)):
        vine(k, rng.uniform(-length / 2, length / 2), 0.08 + rng.uniform(0, 0.05), 0.0, rng.uniform(0.6, 2.6), rng)


def banner_hang(k, span=3.0):
    """two banners on a beam (hung across an arch or between houses); beam at z = 0"""
    bar(k, (-span / 2, 0, 0), (span / 2, 0, 0), 0.12, slot=WOOD)
    for x in (-span / 2, span / 2):
        k.box((x, 0, 0), (0.2, 0.2, 0.2), slot=METAL)
    banner_cloth(k, -span / 4, 0.08, -0.05, 0.75, 1.7)
    banner_cloth(k, span / 4, 0.08, -0.05, 0.75, 1.4)


asset("SM_RU_Pour", pour)
asset("SM_RU_Foam", foam)
asset("SM_RU_FloorTiles", floor_tiles)
asset("SM_RU_FloorTilesB", floor_tiles, 59)
asset("SM_RU_VineCurtain", vine_curtain)
asset("SM_RU_VineCurtainB", vine_curtain, 2.0, 61)
asset("SM_RU_BannerHang", banner_hang)


# ================================================================ v4: cracked ruins, story props, leaves
def _to_me(t):
    me = bpy.data.meshes.new("sub")  # noqa: F821
    t.bm.to_mesh(me)
    return me


def _place(k, fn, mat, *args):
    t = Kit()  # noqa: F821
    fn(t, *args)
    bmesh.ops.transform(t.bm, matrix=mat, verts=t.bm.verts)  # noqa: F821
    k.bm.from_mesh(_to_me(t))


def leafy_vine(k, x, y, z, length, rng, big=1.0):
    """a strand with big pointed leaves (yellow-green): reads from far away, unlike the moss vines"""
    pts = [V((x, y, z))]
    for i in range(6):
        pts.append(pts[-1] + V((rng.uniform(-0.15, 0.15), rng.uniform(-0.01, 0.03), -length / 6)))
    k.limb(pts, [0.035, 0.03, 0.026, 0.022, 0.018, 0.014, 0.01], sides=4, slot=MOSS)
    for i, p in enumerate(pts[:-1]):
        for side in (-1, 1):
            if rng.random() < 0.8:
                s = big * rng.uniform(0.16, 0.24) * (1.0 - 0.06 * i)
                k.box((p.x + side * s * 0.6, p.y + 0.04, p.z - s * 0.2), (s, 0.012, s * 0.55),
                      rot=(rng.uniform(-0.2, 0.2), R(45) + side * rng.uniform(0.3, 0.7), rng.uniform(-0.3, 0.3)), slot=LEAF)
    k.box((pts[-1].x, pts[-1].y + 0.04, pts[-1].z - 0.05), (0.14 * big, 0.012, 0.14 * big), rot=(0, R(45), 0), slot=LEAF)


def leaf_clump(k, w=1.4, seed=71):
    """a bush of leaves that sits on a wall top / ledge (z = 0) and spills over the front"""
    rng = random.Random(seed)
    for i in range(int(w * 14)):                                # leaves resting on the top, none out in the air
        s = rng.uniform(0.14, 0.24)
        k.box((rng.uniform(-w / 2, w / 2), rng.uniform(-0.2, 0.2), rng.uniform(0.04, 0.22)), (s, 0.012, s * 0.55),
              rot=(rng.uniform(-1.2, 1.2), R(45) + rng.uniform(-0.6, 0.6), rng.uniform(0, 3.1)), slot=LEAF)
    for i in range(int(w * 4)):                                 # low moss tufts under them (on the stone)
        k.blob((rng.uniform(-w / 2, w / 2), rng.uniform(-0.15, 0.15), 0.03), (0.18, 0.14, 0.06), subdiv=0, jitter=0.3,
               seed=rng.randint(0, 9999), slot=MOSS)
    for i in range(3):                                          # strands hang straight down the front face
        leafy_vine(k, rng.uniform(-w / 2, w / 2), 0.22, 0.02, rng.uniform(0.6, 1.4), rng, 0.9)


def sigil(k, x, y, z, s=1.0):
    """the old town's pale trident sign (original): three prongs on a short shaft"""
    k.box((x, y, z - 0.12 * s), (0.05 * s, 0.012, 0.42 * s), slot=PALE)
    k.box((x, y, z + 0.05 * s), (0.34 * s, 0.012, 0.05 * s), slot=PALE)
    for dx in (-0.15, 0.15):
        k.box((x + dx * s, y, z + 0.14 * s), (0.045 * s, 0.012, 0.2 * s), rot=(0, -dx * 1.2, 0), slot=PALE)
    k.box((x, y, z + 0.2 * s), (0.05 * s, 0.012, 0.26 * s), slot=PALE)
    k.box((x, y, z - 0.36 * s), (0.18 * s, 0.012, 0.04 * s), slot=PALE)


def torn_cloth(k, x, y, top, w, h, rng):
    """a banner in tatters: uneven strips, a ripped hole, the sigil"""
    n = 5
    for i in range(n):
        xa = x - w / 2 + w * (i + 0.5) / n
        hh = h * rng.uniform(0.7, 1.05)
        if abs(i - n // 2) == 1 and rng.random() < 0.5:
            k.box((xa, y, top - h * 0.18), (w / n - 0.008, 0.02, h * 0.36), slot=RED)       # a strip torn away
            k.box((xa, y, top - h * 0.75), (w / n - 0.008, 0.02, h * 0.3), rot=(0, rng.uniform(-0.15, 0.15), 0), slot=RED)
        else:
            k.box((xa, y, top - hh / 2), (w / n - 0.008, 0.02, hh), rot=(0, rng.uniform(-0.04, 0.04), 0), slot=RED)
        k.box((xa + rng.uniform(-0.03, 0.03), y, top - hh - 0.08), (w / n * 0.6, 0.02, 0.18),
              rot=(0, rng.choice((-1, 1)) * 0.6, 0), slot=RED)
    sigil(k, x, y + 0.02, top - h * 0.38, w * 0.9)


def banner_torn(k, seed=73):
    """a torn banner on a wall bracket (hangs from z = 0 at the bracket)"""
    rng = random.Random(seed)
    bar(k, (-0.65, 0, 0), (0.65, 0, 0), 0.07, slot=WOOD)
    bar(k, (0, -0.35, 0.05), (0, 0, 0.05), 0.08, slot=METAL)
    for x in (-0.6, 0.6):
        k.box((x, 0, 0), (0.1, 0.1, 0.1), slot=METAL)
    torn_cloth(k, 0, 0.03, -0.05, 1.05, 2.6, rng)


def tower_ruined(k, w=3.4, h=9.5, d=3.0, seed=79):
    """tall broken tower: a zig-zag crack, a collapsed corner, battlements, leafy vines, a torn banner, slit windows"""
    rng = random.Random(seed)
    crack = [(rng.uniform(-w / 4, 0), rng.uniform(1.5, h * 0.4))]
    for i in range(7):
        cx, cz = crack[-1]
        crack.append((cx + rng.uniform(-0.5, 0.5), cz + 0.5))
    side = rng.choice((-1, 1))

    def skip(cx, zb, a, b, zt):
        if side * cx > 0 and zb > h - (side * cx) * 2.2 - 0.6:          # the collapsed corner
            return True
        return any(abs(cx - x) < 0.35 and abs(zb - z) < 0.3 for x, z in crack) and rng.random() < 0.8
    pl = blocks(k, -w / 2, w / 2, 0, h, -d / 2, d / 2, rng, bh=0.55, bw=(0.6, 1.2), skip=skip)
    k.box((0, -0.1, h * 0.5 - 0.3), (w - 0.3, d - 0.4, h - 1.2), slot=METAL)    # the dark core behind the holes
    for i in range(4):                                                    # battlements on the standing side
        x = -w / 2 + 0.4 + i * (w - 0.8) / 3
        if side * x > 0.2:
            continue
        k.box((x, 0, h + 0.35), (0.6, d + 0.1, 0.7))
    k.box((-side * w / 4, 0, h + 0.03), (w / 2 + 0.2, d + 0.25, 0.12))
    for i in range(5):                                                    # the fallen corner on the ground
        k.box((side * (w / 2 + rng.uniform(0.2, 1.2)), rng.uniform(-0.6, 1.2), 0.2), (rng.uniform(0.5, 0.8), 0.5, 0.4),
              rot=(rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), rng.uniform(0, 2)))
    for z in (h * 0.35, h * 0.62):
        x = -side * w * 0.22
        k.box((x, d / 2 + 0.01, z), (0.32, 0.04, 0.9), slot=GLOW if rng.random() < 0.6 else METAL)
        k.box((x, d / 2 + 0.04, z + 0.55), (0.5, 0.1, 0.12))
    moss_on(k, pl, rng, 4, 0.12)
    for i in range(4):
        leafy_vine(k, rng.uniform(-w / 2, w / 2) * 0.9, d / 2 + 0.05, h * rng.uniform(0.6, 0.85), rng.uniform(1.2, 3.0), rng)
    k2 = random.Random(seed + 1)
    bx = side * w * 0.12
    bar(k, (bx - 0.6, d / 2 + 0.06, h * 0.5), (bx + 0.6, d / 2 + 0.06, h * 0.5), 0.07, slot=WOOD)
    torn_cloth(k, bx, d / 2 + 0.09, h * 0.5 - 0.05, 0.95, 2.4, k2)


def house_cracked(k, w=5.2, h=5.0, d=3.5, seed=83):
    """a house with one corner fallen in: stepped broken wall, bare rafters, a door, a crack down the front"""
    rng = random.Random(seed)

    def skip(cx, zb, a, b, zt):
        if cx > w * 0.05 and zb > h * 0.9 - (cx - w * 0.05) * 1.3:
            return True
        return abs(cx + w * 0.22 - (zb - 1.0) * 0.18) < 0.3 and 1.2 < zb < 3.6 and rng.random() < 0.7
    pl = blocks(k, -w / 2, w / 2, 0, h, -d / 2, d / 2, rng, bh=0.55, bw=(0.7, 1.2), skip=skip)
    k.box((0, -0.1, h * 0.42), (w - 0.3, d - 0.4, h * 0.84 - 0.3), slot=METAL)
    k.box((-w * 0.33, d / 2 + 0.01, 0.95), (0.9, 0.05, 1.9), slot=WOOD)              # the door
    k.box((-w * 0.33, d / 2 + 0.05, 1.98), (1.2, 0.15, 0.18))
    k.box((-w * 0.05, d / 2 + 0.01, 3.0), (0.7, 0.04, 0.9), slot=GLOW if rng.random() < 0.6 else METAL)
    k.box((-w * 0.05, d / 2 + 0.05, 3.5), (0.9, 0.12, 0.15))
    rise = w * 0.36
    for i in range(5):                                                               # rafters, some fallen
        x = -w / 2 + 0.3 + i * (w - 0.6) / 4
        if i < 3:
            bar(k, (x, -d / 2, h - 0.1), (x, 0, h - 0.1 + rise * 0.7), 0.12, slot=WOOD)
            bar(k, (x, 0, h - 0.1 + rise * 0.7), (x, d / 2, h - 0.1), 0.12, slot=WOOD)
        else:
            bar(k, (x, d / 2 + 0.3, 0.1), (x - 0.5, d / 2 - 0.4, 2.2), 0.12, slot=WOOD)
    k.box((-w * 0.25, -d / 4, h - 0.1 + rise * 0.35), (w * 0.5, d / 2 + 0.2, 0.14), rot=(R(-20), 0, 0), slot=WOOD)
    bar(k, (-w / 2 - 0.2, 0, h - 0.1 + rise * 0.7), (w * 0.15, 0, h - 0.1 + rise * 0.7), 0.15, slot=WOOD)
    for i in range(8):
        s = rng.uniform(0.25, 0.55)
        k.box((w * 0.35 + rng.uniform(-0.6, 1.4), d / 2 + rng.uniform(-0.3, 1.0), s * 0.3), (s * 1.3, s, s * 0.6),
              rot=(rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), rng.uniform(0, 3)))
    moss_on(k, pl, rng, 3)
    for i in range(3):
        leafy_vine(k, rng.uniform(-w / 2, 0), d / 2 + 0.05, h * rng.uniform(0.75, 0.9), rng.uniform(1.0, 2.4), rng)


def crate(k, s=0.8, seed=89):
    rng = random.Random(seed)
    k.box((0, 0, s / 2), (s, s, s), slot=WOOD)
    for dy in (-1, 1):                                           # frame + cross brace on the front and back
        y = dy * (s / 2 + 0.012)
        for z in (0.05, s - 0.05):
            k.box((0, y, z), (s + 0.02, 0.03, 0.1), slot=METAL if rng.random() < 0.3 else WOOD)
        for x in (-s / 2 + 0.05, s / 2 - 0.05):
            k.box((x, y, s / 2), (0.1, 0.03, s), slot=WOOD)
        k.box((0, y, s / 2), (s * 1.2, 0.03, 0.09), rot=(0, R(45) * dy, 0), slot=WOOD)
    k.box((0, 0, s + 0.01), (s - 0.1, s - 0.1, 0.03), slot=WOOD)


def crate_stack(k):
    for (x, y, z), s, yaw in (((0, 0, 0), 0.85, 0.0), ((0.9, 0.1, 0), 0.75, 0.15), ((0.3, 0.05, 0.85), 0.7, -0.1), ((-0.8, 0.3, 0), 0.6, 0.4)):
        _place(k, crate, Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, "Z"), s, int(s * 100))  # noqa: F821


def cart(k, seed=97):
    """an abandoned hand cart, one wheel off and lying beside it, the bed tipped onto the ground"""
    rng = random.Random(seed)
    tilt = 0.22
    for i in range(6):                                          # bed planks (tilted down toward -x)
        x = -0.9 + i * 0.36
        k.box((x, 0, 0.55 + x * tilt), (0.32, 1.1, 0.06), rot=(0, -tilt, rng.uniform(-0.02, 0.02)), slot=WOOD)
    for y in (-0.55, 0.55):
        k.box((0, y, 0.75), (2.2, 0.06, 0.4), rot=(0, -tilt, 0), slot=WOOD)
        bar(k, (1.1, y * 0.8, 0.85), (2.3, y * 0.6, 0.95), 0.07, slot=WOOD)       # handles
    k.box((0.2, 0, 0.32), (0.12, 1.3, 0.12), slot=WOOD)                         # axle
    _place(k, cart_wheel, Matrix.Translation((0.2, 0.62, 0.48)), 0.5)  # noqa: F821
    _place(k, cart_wheel, Matrix.Translation((-0.5, 0.95, 0.07)) @ Matrix.Rotation(R(-86), 4, "X"), 0.5)  # noqa: F821
    k.box((-0.95, 0, 0.12), (0.2, 1.1, 0.24), slot=WOOD)
    for i in range(3):
        k.box((rng.uniform(-0.6, 0.6), rng.uniform(-0.3, 0.3), 0.75), (0.3, 0.25, 0.25), rot=(0, 0, rng.uniform(0, 3)), slot=WOOD)


def stairs(k, n=7, seed=101):
    """old wooden stairs leaning on a wall (rising toward +x), a few treads missing"""
    rng = random.Random(seed)
    run, rise = 0.42, 0.36
    for y in (-0.55, 0.55):
        bar(k, (0, y, 0), (n * run, y, n * rise + 0.2), 0.12, 0.3, slot=WOOD)
    for i in range(n):
        if rng.random() < 0.2 and 0 < i < n - 1:
            continue
        k.box(((i + 0.5) * run, 0, (i + 1) * rise), (run * 0.9, 1.15, 0.06), rot=(0, 0, rng.uniform(-0.04, 0.04)), slot=WOOD)
    bar(k, (n * run * 0.5, 0.6, n * rise * 0.5 + 0.9), (n * run, 0.6, n * rise + 0.9), 0.06, slot=WOOD)
    bar(k, (n * run * 0.5, 0.6, n * rise * 0.5), (n * run * 0.5, 0.6, n * rise * 0.5 + 0.9), 0.06, slot=WOOD)


def bridge_broken(k, seed=103):
    """background stone footbridge, its middle fallen out: snapped deck ends, planks dangling on ropes; deck top z = 0.8"""
    rng = random.Random(seed)
    for sx in (-1, 1):
        x0, x1 = (-6.0, -1.0) if sx < 0 else (1.4, 6.0)
        blocks(k, x0, x1, 0, 0.8, -0.8, 0.8, rng, bh=0.4, jag=0.5)
        px = -3.5 if sx < 0 else 3.7
        blocks(k, x0, x1, -1.6, 0, -0.7, 0.7, rng, bh=0.4, skip=lambda cx, zb, a, b, zt, px=px: abs(cx - px) > 1.0 and zb < -0.8)
        for x in (x0 + 0.3, x1 - 0.3):
            k.box((x, 0.75, 1.2), (0.25, 0.2, 0.8))                              # parapet posts
        bar(k, (x0 + 0.3, 0.75, 1.55), (x1 - 0.3, 0.75, 1.55), 0.12, slot=STONE)
        blocks(k, px - 0.8, px + 0.8, -9.0, -1.6, -0.9, 0.9, rng, bh=0.55)         # the piers
    for i, (x, l) in enumerate(((-0.8, 1.6), (-0.4, 2.3), (1.2, 1.2))):
        bar(k, (x, 0.5, 0.75), (x + 0.1, 0.5, 0.75 - l), 0.03, slot=WOOD)
        k.box((x + 0.12, 0.5, 0.75 - l - 0.35), (0.25, 0.9, 0.06), rot=(R(80), 0.3 * (i - 1), 0), slot=WOOD)
    leafy_vine(k, -1.3, 0.85, 0.7, 1.8, rng)
    leafy_vine(k, 1.6, 0.85, 0.7, 1.2, rng)


def float_debris(k, seed=107):
    """planks, a crate and a barrel lid floating (waterline z = 0)"""
    rng = random.Random(seed)
    for i in range(5):
        k.box((rng.uniform(-1.4, 1.4), rng.uniform(-0.6, 0.6), 0.01), (rng.uniform(0.8, 1.6), rng.uniform(0.15, 0.25), 0.07),
              rot=(rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05), rng.uniform(0, 3.1)), slot=WOOD)
    _place(k, crate, Matrix.Translation((0.9, 0.2, -0.38)) @ Matrix.Rotation(0.35, 4, "Y"), 0.6, 5)  # noqa: F821
    cyl(k, (-1.0, 0.3, -0.03), (-1.0, 0.3, 0.04), 0.3, sides=10, slot=WOOD)
    for i in range(4):
        k.box((rng.uniform(-1.5, 1.5), rng.uniform(-0.6, 0.6), 0.0), (0.3, 0.2, 0.02), rot=(0, 0, rng.uniform(0, 3)), slot=LEAF)


def puddle(k, r=1.0, seed=109):
    """a shallow puddle on the flagstones: a flat irregular sheet 0.6 cm above z = 0"""
    rng = random.Random(seed)
    n = 14
    tmp = bmesh.new()  # noqa: F821
    vs = []
    for i in range(n):
        a = i / n * 6.283
        rr = r * rng.uniform(0.6, 1.0)
        vs.append(tmp.verts.new((math.cos(a) * rr * 1.6, math.sin(a) * rr * 0.7, 0.006)))
    tmp.faces.new(vs)
    k.merge(tmp, METAL)


def reed_patch(k, seed=113, w=1.6):
    """tall reeds with seed heads (water's edge, and the hiding places)"""
    rng = random.Random(seed)
    for i in range(int(w * 16)):
        x, y = rng.uniform(-w / 2, w / 2), rng.uniform(-0.35, 0.35)
        h = rng.uniform(0.9, 1.9)
        lx, ly = rng.uniform(-0.25, 0.25), rng.uniform(-0.1, 0.1)
        k.limb([V((x, y, -0.1)), V((x + lx * 0.4, y + ly * 0.4, h * 0.5)), V((x + lx, y + ly, h))], [0.018, 0.014, 0.006], sides=3, slot=MOSS)
        if rng.random() < 0.35:
            k.limb([V((x + lx * 0.9, y + ly, h * 0.86)), V((x + lx, y + ly, h * 0.98))], [0.035, 0.03], sides=5, slot=WOOD)
        if rng.random() < 0.4:
            k.box((x, y, h * 0.35), (0.04, 0.01, h * 0.55), rot=(rng.uniform(-0.3, 0.3), rng.uniform(-0.4, 0.4), rng.uniform(0, 3)), slot=LEAF)


asset("SM_RU_TowerRuined", tower_ruined)
asset("SM_RU_TowerRuinedB", tower_ruined, 3.0, 7.5, 2.8, 131)
asset("SM_RU_HouseCracked", house_cracked)
asset("SM_RU_BannerTorn", banner_torn)
asset("SM_RU_LeafVine", lambda k: leafy_vine(k, 0, 0, 0, 2.6, random.Random(5)))
asset("SM_RU_LeafClump", leaf_clump)
asset("SM_RU_Crate", crate)
asset("SM_RU_CrateStack", crate_stack)
asset("SM_RU_Cart", cart)
asset("SM_RU_Stairs", stairs)
asset("SM_RU_BridgeBroken", bridge_broken)
asset("SM_RU_FloatDebris", float_debris)
asset("SM_RU_Puddle", puddle)
asset("SM_RU_PuddleB", puddle, 0.7, 211)
asset("SM_RU_Reeds", reed_patch)
print("SUNKEN_RUINS_DONE", len(DONE))


# ================================================================ v5: Ghibli-style rocks (after Kristof Dedene's procedural rocks)
def ghibli_rock(k, size=(1.2, 1.0, 0.8), seed=131, cuts=11, sink=0.18, at=(0, 0, 0), yaw=0.0):
    """a soft boulder cut by a few big flat planes (the chiselled faces), edges eased by smoothing, the faces that
    look up get the Moss slot (the painted green top). z = 0 is the ground / waterline; the base sinks below it."""
    rng = random.Random(seed)
    tmp = bmesh.new()  # noqa: F821
    bmesh.ops.create_icosphere(tmp, subdivisions=4, radius=1.0)  # noqa: F821
    for v in tmp.verts:
        v.co *= 1 + 0.12 * math.sin(v.co.x * 3.1 + seed) * math.cos(v.co.y * 2.7 - seed)
    planes = []
    for i in range(cuts):
        n = V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.4, 1))).normalized()
        planes.append((n, rng.uniform(0.62, 0.86)))
    planes.append((V((0, 0, 1)), rng.uniform(0.7, 0.85)))          # a broad flat top
    for v in tmp.verts:
        for n, d in planes:
            e = v.co.dot(n) - d
            if e > 0:
                v.co -= n * e
    for it in range(2):                                            # ease the cut edges a little
        new = {}
        for v in tmp.verts:
            nb = [e.other_vert(v).co for e in v.link_edges]
            avg = sum(nb, V((0, 0, 0))) / len(nb)
            new[v] = v.co.lerp(avg, 0.35)
        for v, c in new.items():
            v.co = c
    rot = Matrix.Rotation(yaw, 4, "Z")  # noqa: F821
    for v in tmp.verts:
        c = V((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
        c.z = max(c.z, -size[2] * 0.9) + size[2] * (0.9 - sink)
        v.co = rot @ c + V(at)
    tmp.normal_update()
    me = bpy.data.meshes.new("rock")  # noqa: F821
    tmp.to_mesh(me)
    tmp.free()
    for p in me.polygons:
        p.material_index = MOSS if p.normal.z > 0.72 else STONE
    k.bm.from_mesh(me)
    bpy.data.meshes.remove(me)  # noqa: F821


def rock_cluster(k, seed=151):
    rng = random.Random(seed)
    ghibli_rock(k, (1.3, 1.0, 0.9), seed, at=(0, 0, 0))
    ghibli_rock(k, (0.7, 0.6, 0.5), seed + 1, at=(1.25, 0.3, 0), yaw=rng.uniform(0, 3))
    ghibli_rock(k, (0.45, 0.4, 0.3), seed + 2, at=(-1.05, 0.45, 0), yaw=rng.uniform(0, 3))
    ghibli_rock(k, (0.3, 0.28, 0.2), seed + 3, at=(0.6, 0.85, 0), yaw=rng.uniform(0, 3))


asset("SM_RU_RockA", ghibli_rock)
asset("SM_RU_RockB", ghibli_rock, (1.6, 1.1, 1.3), 137, 13)
asset("SM_RU_RockC", ghibli_rock, (0.9, 0.8, 0.45), 141, 9)
asset("SM_RU_RockTall", ghibli_rock, (0.8, 0.75, 1.9), 149, 12)
asset("SM_RU_RockCluster", rock_cluster)
print("SUNKEN_RUINS_V5_DONE", len(DONE))


# ================================================================ v6: tutorial waterfall sheet (smooth, UV down the curve)
def _catmull(pts, n):
    out = []
    P = [pts[0]] + pts + [pts[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = (V((0, a, b)) for a, b in P[i - 1:i + 3])
        for s in range(n):
            t = s / n
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(V((0, *pts[-1])))
    return out


def export_sheet(name, prof, w=2.2, across=10, per=6, lift=0.0):
    """one smooth sheet along the profile (y forward, z down), UV u = metres across, v = metres along the curve:
    the tutorial's UV-mapped edge, so the streaks follow the bend instead of folding into zig-zags"""
    if ONLY and name not in ONLY:
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)  # noqa: F821
    pts = _catmull(prof, per)
    arc = [0.0]
    for a, b in zip(pts, pts[1:]):
        arc.append(arc[-1] + (b - a).length)
    bm = bmesh.new()  # noqa: F821
    rows = []
    for j, p in enumerate(pts):
        if j == 0:
            nrm = V((0, 0, 1))
        else:
            d = (pts[j] - pts[j - 1]).normalized()
            nrm = V((0, -d.z, d.y)) if d.y >= 0 else V((0, d.z, -d.y))
        rows.append([bm.verts.new(V((-w / 2 + w * i / across, p.y, p.z)) + nrm * lift) for i in range(across + 1)])
    uv = bm.loops.layers.uv.new("UVMap")
    for j in range(len(rows) - 1):
        for i in range(across):
            f = bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
            for lp, (ii, jj) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                lp[uv].uv = (w * ii / across, arc[jj])
    me = bpy.data.meshes.new(name)  # noqa: F821
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials.new("Glow"))  # noqa: F821
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)  # noqa: F821
    bpy.context.scene.collection.objects.link(ob)  # noqa: F821
    bpy.context.view_layer.objects.active = ob  # noqa: F821
    ob.select_set(True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, name + ".fbx"), use_selection=True,  # noqa: F821
                             apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False,
                             bake_space_transform=True, axis_forward="-Y", axis_up="Z")
    DONE.append(name)
    print("EXPORTED", name, len(me.polygons), "faces, length", round(arc[-1], 2))


POUR_PROF = [(0.0, 0.0), (0.3, -0.06), (0.55, -0.35), (0.72, -0.9), (0.82, -1.7), (0.88, -2.5), (0.9, -3.2)]
export_sheet("SM_RU_PourUV", POUR_PROF)
export_sheet("SM_RU_PourLipUV", [(-0.05, 0.0), (0.3, -0.06), (0.55, -0.35), (0.72, -0.9)], w=2.26, lift=0.03)
print("SUNKEN_RUINS_V6_DONE", len(DONE))


# ================================================================ v7: Ghibli trees (after "How to Create Ghibli Trees in 3D", My Invoice Studio)
OWN = {}
PAINT, RIM = V((-0.35, 0.45, 0.82)).normalized(), V((0.6, -0.5, 0.6)).normalized()


def _leaf_mass(bm, NRM, c, rad, rng, big=10, small=60):
    """the tutorial's foliage: a lumpy blob filled with small spheres (two particle steps, volume emission), every
    vertex given the smooth blob's normal (its data-transfer custom normals) so the clump shades as one soft mass
    but keeps a leafy outline"""
    lumps = [(V((rng.uniform(-1, 1) * rad.x, rng.uniform(-1, 1) * rad.y, rng.uniform(-0.6, 1) * rad.z)) * 0.6, rng.uniform(0.35, 0.6)) for _ in range(5)]

    def inside(p):
        q = V((p.x / rad.x, p.y / rad.y, p.z / rad.z))
        if q.length < 1:
            return True
        return any(((p - o).length / (r * rad.length / 1.7)) < 1 for o, r in lumps)
    pts = []
    for n, (s0, s1) in ((big, (0.3, 0.45)), (small, (0.12, 0.24))):
        k = 0
        while k < n:
            p = V((rng.uniform(-1.4, 1.4) * rad.x, rng.uniform(-1.4, 1.4) * rad.y, rng.uniform(-1.2, 1.4) * rad.z))
            if inside(p):
                pts.append((p, rng.uniform(s0, s1) * rad.length / 1.7))
                k += 1
    for p, s in pts:
        tmp = bmesh.new()  # noqa: F821
        bmesh.ops.create_icosphere(tmp, subdivisions=1, radius=s)  # noqa: F821
        vmap = {}
        for v in tmp.verts:
            nv = bm.verts.new(v.co + p + c)
            q = v.co + p
            g = V((q.x / rad.x ** 2, q.y / rad.y ** 2, q.z / rad.z ** 2)).normalized()
            NRM[nv] = (g * 0.85 + v.co.normalized() * 0.15).normalized()
            OWN[nv] = v.co.normalized()
            vmap[v] = nv
        for f in tmp.faces:
            bm.faces.new([vmap[v] for v in f.verts]).material_index = 0
        tmp.free()


def _trunk(bm, NRM, pts, radii, sides=7):
    k = Kit()  # noqa: F821
    k.limb(pts, radii, sides=sides, slot=1)
    k.bm.normal_update()
    vmap = {}
    for v in k.bm.verts:
        nv = bm.verts.new(v.co)
        NRM[nv] = v.normal.copy()
        OWN[nv] = v.normal.copy()
        vmap[v] = nv
    for f in k.bm.faces:
        bm.faces.new([vmap[v] for v in f.verts]).material_index = 1
    k.bm.free()


def ghibli_tree(name, h=6.0, seed=161, masses=4, spread=1.6, flat=0.65, bush=False):
    if ONLY and name not in ONLY:
        return
    rng = random.Random(seed)
    bm = bmesh.new()  # noqa: F821
    NRM = {}
    tops = []
    if not bush:
        lean = rng.uniform(-0.4, 0.4)
        base = [V((0, 0, -0.2)), V((lean * 0.3, 0, h * 0.35)), V((lean, 0, h * 0.62))]
        _trunk(bm, NRM, base, [0.34 * h / 6, 0.24 * h / 6, 0.17 * h / 6])
        for i in range(masses):
            a = (i / masses) * 6.283 + rng.uniform(-0.4, 0.4)
            tip = V((lean + math.cos(a) * spread * rng.uniform(0.6, 1.0), math.sin(a) * spread * 0.45, h * rng.uniform(0.7, 0.92)))
            _trunk(bm, NRM, [base[2], (base[2] + tip) / 2 + V((0, 0, 0.3)), tip], [0.13 * h / 6, 0.09 * h / 6, 0.05], sides=5)
            tops.append(tip)
        tops.append(V((lean, 0, h * 1.02)))
    else:
        tops = [V((rng.uniform(-0.5, 0.5), 0, 0.5)) for _ in range(masses)]
    for t in tops:
        r = rng.uniform(1.0, 1.4) * (h / 6 if not bush else 0.55)
        _leaf_mass(bm, NRM, t, V((r * 1.25, r * flat, r * 0.9)), rng, *( (8, 40) if bush else (10, 60)))
    bpy.ops.wm.read_factory_settings(use_empty=True)  # noqa: F821
    order = list(bm.verts)
    me = bpy.data.meshes.new(name)  # noqa: F821
    bm.to_mesh(me)
    me.materials.append(bpy.data.materials.new("Leaf"))  # noqa: F821
    me.materials.append(bpy.data.materials.new("Wood"))  # noqa: F821
    for p in me.polygons:
        p.use_smooth = True
    me.normals_split_custom_set_from_vertices([tuple(NRM[v]) for v in order])
    ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'POINT')     # baked blob light: R paint light, G rim light, B how far a sphere turns from the blob
    for i, v in enumerate(order):
        nb, no = NRM[v], OWN[v]
        ca.data[i].color = (nb.dot(PAINT) * 0.5 + 0.5, nb.dot(RIM) * 0.5 + 0.5, max(0.0, no.dot(nb)), 1.0)
    bm.free()
    ob = bpy.data.objects.new(name, me)  # noqa: F821
    bpy.context.scene.collection.objects.link(ob)  # noqa: F821
    bpy.context.view_layer.objects.active = ob  # noqa: F821
    ob.select_set(True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, name + ".fbx"), use_selection=True,  # noqa: F821
                             apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="OFF", add_leaf_bones=False, colors_type="LINEAR",
                             bake_space_transform=True, axis_forward="-Y", axis_up="Z")
    DONE.append(name)
    print("EXPORTED", name, len(me.polygons), "faces", [round(v, 1) for v in ob.dimensions])


ghibli_tree("SM_RU_GTreeA", 6.0, 161, 4)
ghibli_tree("SM_RU_GTreeB", 8.0, 173, 5, 2.0)
ghibli_tree("SM_RU_GTreeC", 4.5, 181, 3, 1.3)
ghibli_tree("SM_RU_GBush", 1.0, 191, 4, bush=True)
print("SUNKEN_RUINS_V7_DONE", len(DONE))


# ================================================================ v8: Ghibli grass (after Kristof Dedene "Ghibli/BoTW Anime Stylized Grass")
def ghibli_grass(name, seed=401, clumps=6, per=14, h=0.45, spread=0.32, flowers=0):
    """the tutorial's hair strips: flat tapered blades in clumps, two segments each, leaning outward; vertex colour
    R = height up the blade (the painted root-to-tip ramp), G = a random per clump; small flowers on a few tips"""
    if ONLY and name not in ONLY:
        return
    rng = random.Random(seed)
    bm = bmesh.new()  # noqa: F821
    COL = {}
    for c in range(clumps):
        cx, cy = rng.uniform(-spread, spread), rng.uniform(-spread * 0.6, spread * 0.6)
        cg = rng.random()
        for b in range(per):
            a = rng.uniform(0, 6.283)
            r = rng.uniform(0, 0.06)
            x, y = cx + math.cos(a) * r, cy + math.sin(a) * r
            hh = h * rng.uniform(0.55, 1.2)
            lean = rng.uniform(0.15, 0.5) * hh
            la = a + rng.uniform(-0.5, 0.5)
            w = rng.uniform(0.018, 0.03)
            face = rng.uniform(-0.6, 0.6)                    # blades turned mostly toward the camera (+Y)
            side = V((math.cos(face), math.sin(face) * 0.3, 0)).normalized() * w
            pts = [V((x, y, -0.03)), V((x + math.cos(la) * lean * 0.35, y + math.sin(la) * lean * 0.35, hh * 0.55)),
                   V((x + math.cos(la) * lean, y + math.sin(la) * lean, hh))]
            row = []
            for i, p in enumerate(pts[:2]):
                k = 1.0 - 0.45 * i
                row.append((bm.verts.new(p - side * k), bm.verts.new(p + side * k), p.z / hh))
            tip = bm.verts.new(pts[2])
            for v0, v1, t in row:
                COL[v0] = COL[v1] = (max(0.0, t), cg)
            COL[tip] = (1.0, cg)
            bm.faces.new((row[0][0], row[0][1], row[1][1], row[1][0])).material_index = 0
            bm.faces.new((row[1][0], row[1][1], tip)).material_index = 0
    for i in range(flowers):
        fx, fy, fz = rng.uniform(-spread, spread), rng.uniform(-spread * 0.5, spread * 0.5), h * rng.uniform(0.6, 1.0)
        s = rng.uniform(0.035, 0.05)
        for ang in (0.0, 1.5708):
            d = V((math.cos(ang), math.sin(ang) * 0.4, 0)) * s
            q = [bm.verts.new(V((fx, fy, fz)) + d + V((0, 0, s))), bm.verts.new(V((fx, fy, fz)) - d + V((0, 0, s))),
                 bm.verts.new(V((fx, fy, fz)) - d - V((0, 0, s))), bm.verts.new(V((fx, fy, fz)) + d - V((0, 0, s)))]
            for v in q:
                COL[v] = (1.0, rng.random())
            bm.faces.new(q).material_index = 1
    bpy.ops.wm.read_factory_settings(use_empty=True)  # noqa: F821
    order = list(bm.verts)
    me = bpy.data.meshes.new(name)  # noqa: F821
    bm.to_mesh(me)
    me.materials.append(bpy.data.materials.new("Grass"))  # noqa: F821
    if flowers:
        me.materials.append(bpy.data.materials.new("Flower"))  # noqa: F821
    ca = me.color_attributes.new("Col", "BYTE_COLOR", "POINT")
    for i, v in enumerate(order):
        t, g = COL[v]
        ca.data[i].color = (t, g, 0.0, 1.0)
    bm.free()
    ob = bpy.data.objects.new(name, me)  # noqa: F821
    bpy.context.scene.collection.objects.link(ob)  # noqa: F821
    bpy.context.view_layer.objects.active = ob  # noqa: F821
    ob.select_set(True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, name + ".fbx"), use_selection=True,  # noqa: F821
                             apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False, colors_type="LINEAR",
                             bake_space_transform=True, axis_forward="-Y", axis_up="Z")
    DONE.append(name)
    print("EXPORTED", name, len(me.polygons), "faces", [round(v, 2) for v in ob.dimensions])


ghibli_grass("SM_RU_GGrassA", 401, 6, 14, 0.45, 0.32, 0)
ghibli_grass("SM_RU_GGrassB", 409, 5, 16, 0.6, 0.28, 3)
ghibli_grass("SM_RU_GGrassC", 419, 4, 12, 0.32, 0.22, 2)
print("SUNKEN_RUINS_V8_DONE", len(DONE))


# ================================================================ v9: flat-shaded LOW-POLY trees for chapter 1 (the player's
# moonlit low-poly reference pictures, Docs/LookRef). Faceted canopy blobs (jittered icospheres), thick trunks with flared
# roots. Per-FACE vertex colour: R = face normal . LP_LIGHT (moon from upper left/front), G = face normal . up,
# B = a per-face random - drawn by the unlit M_LPFacet (Tools/forest_lowpoly.py) as dark / mid / lit-lime bands.
LP_LIGHT = V((-0.35, -0.45, 0.82)).normalized()


def _lp_blob(bm, c, rad, rng, subdiv=1, jit=0.18, slot=0):
    tmp = bmesh.new()  # noqa: F821
    bmesh.ops.create_icosphere(tmp, subdivisions=subdiv, radius=1.0)  # noqa: F821
    vmap = {}
    for v in tmp.verts:
        d = v.co.normalized()
        s = 1.0 + rng.uniform(-jit, jit)
        p = V((d.x * rad.x * s, d.y * rad.y * s, d.z * rad.z * s))
        if p.z < -rad.z * 0.45:                                       # flatter underside like the reference crowns
            p.z = -rad.z * 0.45 + (p.z + rad.z * 0.45) * 0.3
        vmap[v] = bm.verts.new(p + c)
    for f in tmp.faces:
        bm.faces.new([vmap[v] for v in f.verts]).material_index = slot
    tmp.free()


def lowpoly_tree(name, h=7.0, seed=601, crowns=6, spread=1.9, trunk=0.42, roots=5, far=False):
    if ONLY and name not in ONLY:
        return
    rng = random.Random(seed)
    k = Kit()  # noqa: F821
    lean = rng.uniform(-0.25, 0.25)
    top = V((lean, 0, h * 0.62))
    k.limb([V((0, 0, -0.3)), V((0, 0, 0.35)), V((lean * 0.4, 0, h * 0.3)), top],
           [trunk * 1.5, trunk, trunk * 0.78, trunk * 0.55], sides=7, slot=1)
    for i in range(roots):                                            # flared buttress roots
        a = i / roots * 6.283 + rng.uniform(-0.3, 0.3)
        d = V((math.cos(a), math.sin(a) * 0.8, 0))
        k.limb([V((0, 0, h * 0.09)) + d * trunk * 0.4, d * trunk * 1.7 + V((0, 0, 0.12)), d * trunk * 2.8 + V((0, 0, -0.25))],
               [trunk * 0.38, trunk * 0.22, trunk * 0.08], sides=4, slot=1)
    tips = []
    for i in range(3):                                                # a few branches into the crown
        a = i / 3 * 6.283 + rng.uniform(-0.5, 0.5)
        tip = top + V((math.cos(a) * spread * 0.55, math.sin(a) * spread * 0.3, h * rng.uniform(0.12, 0.2)))
        k.limb([top - V((0, 0, h * 0.08)), tip], [trunk * 0.35, trunk * 0.14], sides=5, slot=1)
        tips.append(tip)
    k.bm.normal_update()
    bm = k.bm
    cz = h * 0.82
    for i in range(crowns):                                           # the crown: a cluster of faceted blobs
        a = i / crowns * 6.283 + rng.uniform(-0.4, 0.4)
        r = rng.uniform(0.55, 0.85) * spread
        c = V((lean + math.cos(a) * spread * rng.uniform(0.35, 0.75), math.sin(a) * spread * 0.35, cz + rng.uniform(-0.25, 0.45) * h * 0.12))
        _lp_blob(bm, c, V((r * 1.1, r * 0.9, r * 0.88)), rng, 2, 0.14)
    _lp_blob(bm, V((lean, 0, cz + h * 0.08)), V((spread * 0.95, spread * 0.75, spread * 0.8)), rng, 2, 0.12)
    bpy.ops.wm.read_factory_settings(use_empty=True)  # noqa: F821
    me = bpy.data.meshes.new(name)  # noqa: F821
    bm.to_mesh(me)
    k.bm.free()
    me.materials.append(bpy.data.materials.new("Leaf"))  # noqa: F821
    me.materials.append(bpy.data.materials.new("Wood"))  # noqa: F821
    for p in me.polygons:
        p.use_smooth = False
    ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
    for p in me.polygons:
        n = p.normal
        col = (n.dot(LP_LIGHT) * 0.5 + 0.5, n.z * 0.5 + 0.5, rng.random(), 1.0)
        for li in p.loop_indices:
            ca.data[li].color = col
    ob = bpy.data.objects.new(name, me)  # noqa: F821
    bpy.context.scene.collection.objects.link(ob)  # noqa: F821
    bpy.context.view_layer.objects.active = ob  # noqa: F821
    ob.select_set(True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, name + ".fbx"), use_selection=True,  # noqa: F821
                             apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False, colors_type="LINEAR",
                             bake_space_transform=True, axis_forward="-Y", axis_up="Z")
    DONE.append(name)
    print("EXPORTED", name, len(me.polygons), "faces", [round(v, 1) for v in ob.dimensions])


lowpoly_tree("SM_LP2_TreeA", 7.0, 601, 6, 1.9, 0.6)
lowpoly_tree("SM_LP2_TreeB", 9.0, 613, 7, 2.3, 0.72)
lowpoly_tree("SM_LP2_TreeC", 5.5, 627, 5, 1.5, 0.48, 4)
lowpoly_tree("SM_LP2_TreeD", 8.0, 641, 4, 1.7, 0.55, 3)          # taller, rounder (the umbrella trees in the back)
print("SUNKEN_RUINS_V9_DONE", len(DONE))


# ================================================================ v10: low-poly mossy stone ruins for chapter 1 (the falls
# reference picture): stacks of blue-grey stone blocks stepping up, broken tops, lime moss caps with hanging drips.
# Same per-face vertex colour scheme as v9 (R light, G up, B per-BLOCK random) for M_LPFacet. Slots Stone, Moss.
def _lp_box(bm, lo, hi, slot, rnd, faces_out):
    x0, y0, z0 = lo
    x1, y1, z1 = hi
    vs = [bm.verts.new(V(p)) for p in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                                       (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))]
    for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        f = bm.faces.new([vs[i] for i in q])
        f.material_index = slot
        faces_out.append((f, rnd))


def _drip(bm, x, y, z, w, length, side, rng, faces_out):
    """a hanging moss drip: a thin jagged tongue down the wall face (side = +1 / -1 in y)"""
    t = 0.07
    pts = [(x - w / 2, z), (x + w / 2, z)]
    steps = max(2, int(length / 0.25))
    for i in range(1, steps + 1):
        k = 1.0 - i / steps
        zz = z - length * i / steps
        pts.append((x + w / 2 * k + rng.uniform(-0.04, 0.04), zz))
    for i in range(steps, 0, -1):
        k = 1.0 - i / steps
        zz = z - length * i / steps + 0.08
        pts.append((x - w / 2 * k + rng.uniform(-0.04, 0.04), zz))
    rnd = rng.random()
    yy0, yy1 = y + side * 0.005, y + side * t
    front = [bm.verts.new(V((px, yy1, pz))) for px, pz in pts]
    back = [bm.verts.new(V((px, yy0, pz))) for px, pz in pts]
    f = bm.faces.new(front if side < 0 else list(reversed(front)))
    f.material_index = 1
    faces_out.append((f, rnd))
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        q = [front[i], front[j], back[j], back[i]] if side > 0 else [front[j], front[i], back[i], back[j]]
        f = bm.faces.new(q)
        f.material_index = 1
        faces_out.append((f, rnd))


def lowpoly_ruin(name, stacks, depth=1.8, seed=701, moss=1.0):
    """stacks: [(width, height), ...] side by side along x (centred); heights in metres"""
    if ONLY and name not in ONLY:
        return
    rng = random.Random(seed)
    bm = bmesh.new()  # noqa: F821
    faces = []
    total = sum(w for w, _ in stacks)
    x = -total / 2
    for w, h in stacks:
        z = 0.0
        row = 0
        tops = []
        while z < h - 0.05:
            rh = min(rng.uniform(0.48, 0.62), h - z)
            bx = x
            last = z + rh >= h - 0.05
            while bx < x + w - 0.05:
                bw = min(rng.uniform(0.75, 1.45), x + w - bx)
                if x + w - (bx + bw) < 0.3:
                    bw = x + w - bx
                if last and rng.random() < 0.3:            # broken top: some top blocks missing
                    bx += bw
                    continue
                g = 0.025
                jy = rng.uniform(-0.05, 0.05)
                _lp_box(bm, (bx + g, -depth / 2 + jy - rng.uniform(0, 0.04), z + g),
                        (bx + bw - g, depth / 2 + jy + rng.uniform(0, 0.04), z + rh - g), 0, rng.random(), faces)
                if last:
                    tops.append((bx, bw, z + rh, jy))
                bx += bw
            z += rh
            row += 1
        for bx, bw, tz, jy in tops:                         # moss: a cap on each top block, drips down both faces
            if rng.random() > 0.85 * moss + 0.1:
                continue
            _lp_box(bm, (bx - 0.04, -depth / 2 - 0.08 + jy, tz - 0.03), (bx + bw + 0.04, depth / 2 + 0.08 + jy, tz + rng.uniform(0.06, 0.12)), 1, rng.random(), faces)
            for side in (-1, 1):
                for _ in range(rng.randint(1, 3)):
                    if rng.random() < moss:
                        dx = bx + rng.uniform(0.1, bw - 0.1)
                        _drip(bm, dx, side * (depth / 2 + 0.08) + jy, tz, rng.uniform(0.18, 0.4), rng.uniform(0.35, 1.8) * moss, side, rng, faces)
        x += w
    bm.normal_update()
    bpy.ops.wm.read_factory_settings(use_empty=True)  # noqa: F821
    rnds = {}
    for f, r in faces:
        rnds[f.index if f.is_valid else None] = r
    bm.faces.index_update()
    order = [(f.index, r) for f, r in faces]
    me = bpy.data.meshes.new(name)  # noqa: F821
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials.new("Stone"))  # noqa: F821
    me.materials.append(bpy.data.materials.new("Moss"))  # noqa: F821
    rmap = dict(order)
    ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
    for p in me.polygons:
        p.use_smooth = False
        n = p.normal
        col = (n.dot(LP_LIGHT) * 0.5 + 0.5, n.z * 0.5 + 0.5, rmap.get(p.index, 0.5), 1.0)
        for li in p.loop_indices:
            ca.data[li].color = col
    ob = bpy.data.objects.new(name, me)  # noqa: F821
    bpy.context.scene.collection.objects.link(ob)  # noqa: F821
    bpy.context.view_layer.objects.active = ob  # noqa: F821
    ob.select_set(True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, name + ".fbx"), use_selection=True,  # noqa: F821
                             apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False, colors_type="LINEAR",
                             bake_space_transform=True, axis_forward="-Y", axis_up="Z")
    DONE.append(name)
    print("EXPORTED", name, len(me.polygons), "faces", [round(v, 1) for v in ob.dimensions])


lowpoly_ruin("SM_LP2_RuinStep", [(2.6, 3.0), (2.6, 5.2), (2.6, 7.6)], 1.8, 701)
lowpoly_ruin("SM_LP2_RuinPillar", [(2.2, 9.0)], 2.0, 709)
lowpoly_ruin("SM_LP2_RuinLow", [(2.0, 1.6), (2.4, 2.6)], 1.6, 719)
print("SUNKEN_RUINS_V10_DONE", len(DONE))


# ================================================================ v11: angular low-poly boulders for chapter 1 (the reference
# pictures' slate rocks: big flat facets, a flat-ish top, sunk bottom). Convex hull of a few random points in a squashed
# ellipsoid; same per-face vertex colour scheme as v9 (R light, G up, B random) for M_LPFacet. moss=True puts the
# upward faces in a Moss slot (lime caps).
def lowpoly_rock(name, seed=801, size=(1.0, 0.8, 0.6), pts=13, moss=False, top=0.75):
    if ONLY and name not in ONLY:
        return
    rng = random.Random(seed)
    bm = bmesh.new()  # noqa: F821
    for _ in range(pts):
        d = V((rng.gauss(0, 1), rng.gauss(0, 1), abs(rng.gauss(0, 1)) * 0.9 + 0.15)).normalized()
        r = rng.uniform(0.8, 1.05)
        p = V((d.x * size[0] * r, d.y * size[1] * r, d.z * size[2] * r))
        p.z = min(p.z, size[2] * top + rng.uniform(-0.04, 0.04) * size[2])        # flat-ish top
        bm.verts.new(p)
    for _ in range(6):                                                           # a ring at the ground so it sits wide
        a = rng.uniform(0, 6.283)
        bm.verts.new(V((math.cos(a) * size[0] * 1.05, math.sin(a) * size[1] * 1.05, -0.12 * size[2])))
    bmesh.ops.convex_hull(bm, input=list(bm.verts))  # noqa: F821
    for v in [v for v in bm.verts if not v.link_faces]:
        bm.verts.remove(v)
    bmesh.ops.dissolve_limit(bm, angle_limit=0.09, verts=list(bm.verts), edges=list(bm.edges))  # noqa: F821  (merge near-flat facets)
    bmesh.ops.triangulate(bm, faces=list(bm.faces))  # noqa: F821
    bm.normal_update()
    for f in bm.faces:
        f.material_index = 1 if moss and f.normal.z > 0.72 else 0
    bpy.ops.wm.read_factory_settings(use_empty=True)  # noqa: F821
    me = bpy.data.meshes.new(name)  # noqa: F821
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials.new("Stone"))  # noqa: F821
    me.materials.append(bpy.data.materials.new("Moss"))  # noqa: F821
    ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
    for p in me.polygons:
        p.use_smooth = False
        n = p.normal
        col = (n.dot(LP_LIGHT) * 0.5 + 0.5, n.z * 0.5 + 0.5, rng.random(), 1.0)
        for li in p.loop_indices:
            ca.data[li].color = col
    ob = bpy.data.objects.new(name, me)  # noqa: F821
    bpy.context.scene.collection.objects.link(ob)  # noqa: F821
    bpy.context.view_layer.objects.active = ob  # noqa: F821
    ob.select_set(True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, name + ".fbx"), use_selection=True,  # noqa: F821
                             apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False, colors_type="LINEAR",
                             bake_space_transform=True, axis_forward="-Y", axis_up="Z")
    DONE.append(name)
    print("EXPORTED", name, len(me.polygons), "faces", [round(v, 2) for v in ob.dimensions])


lowpoly_rock("SM_LP2_RockA", 801, (1.0, 0.8, 0.6), 13)
lowpoly_rock("SM_LP2_RockB", 809, (1.2, 0.7, 0.45), 11)             # long and low
lowpoly_rock("SM_LP2_RockC", 821, (0.8, 0.75, 0.75), 12, top=0.8)   # chunky
lowpoly_rock("SM_LP2_RockD", 833, (1.0, 0.85, 0.55), 14, moss=True)
lowpoly_rock("SM_LP2_RockE", 847, (0.7, 0.6, 0.5), 10, moss=True)
print("SUNKEN_RUINS_V11_DONE", len(DONE))


# ================================================================ v12: glowing white low-poly tulips for chapter 1 (the forest
# reference: little white cup flowers glowing along the path). A cluster of 3-5 tulips: a 6-sided cup with pointed petal
# tips (slot Bloom), a thin stem and two long leaves (slot Leaf). Per-face vertex colour like v9 for M_LPFacet.
def _tulip(bm, base, h, lean, rng, faces):
    top = base + V((lean[0], lean[1], h))
    mid = base + V((lean[0] * 0.4, lean[1] * 0.4, h * 0.5))
    k = 4
    rings = []
    for c, r in ((base, 0.008), (mid, 0.007), (top, 0.006)):
        rings.append([bm.verts.new(c + V((math.cos(i / k * 6.283) * r, math.sin(i / k * 6.283) * r, 0))) for i in range(k)])
    for a, b in zip(rings, rings[1:]):
        for i in range(k):
            j = (i + 1) % k
            f = bm.faces.new([a[i], a[j], b[j], b[i]]); f.material_index = 0; faces.append(f)
    for s in (-1, 1):                                                          # two long leaves
        ang = rng.uniform(0, 6.283)
        d = V((math.cos(ang), math.sin(ang), 0))
        w = V((-d.y, d.x, 0)) * 0.018
        p0 = base + w * s * 0.3
        p1 = base + d * 0.06 + V((0, 0, h * 0.35))
        p2 = base + d * 0.13 + V((0, 0, h * 0.55))
        vs = [bm.verts.new(p0 - w), bm.verts.new(p0 + w), bm.verts.new(p1 + w), bm.verts.new(p1 - w), bm.verts.new(p2)]
        bk = [bm.verts.new(v.co.copy()) for v in vs]                          # own verts for the back side
        for q in ((0, 1, 2, 3), (3, 2, 4)):
            f = bm.faces.new([vs[i] for i in q]); f.material_index = 0; faces.append(f)
            f = bm.faces.new([bk[i] for i in reversed(q)]); f.material_index = 0; faces.append(f)
    n = 6                                                                     # the cup: base point, belly ring, tips
    rb, rt = 0.032, 0.028
    c0 = bm.verts.new(top + V((0, 0, -0.005)))
    belly = [bm.verts.new(top + V((math.cos(i / n * 6.283) * rb, math.sin(i / n * 6.283) * rb, 0.035))) for i in range(n)]
    tips = []
    for i in range(n):
        a = (i + 0.5) / n * 6.283
        tips.append(bm.verts.new(top + V((math.cos(a) * rt, math.sin(a) * rt, 0.085 if i % 2 == 0 else 0.07))))
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new([c0, belly[j], belly[i]]); f.material_index = 1; faces.append(f)
        f = bm.faces.new([belly[i], belly[j], tips[i]]); f.material_index = 1; faces.append(f)
        inner = [bm.verts.new(v.co.copy()) for v in (belly[i], belly[j], tips[i])]
        f = bm.faces.new(inner[::-1]); f.material_index = 1; faces.append(f)          # inside of the petal


def lowpoly_tulips(name, seed=901, count=4, spread=0.16):
    if ONLY and name not in ONLY:
        return
    rng = random.Random(seed)
    bm = bmesh.new()  # noqa: F821
    faces = []
    for i in range(count):
        a = rng.uniform(0, 6.283)
        r = 0 if i == 0 else rng.uniform(0.05, spread)
        base = V((math.cos(a) * r, math.sin(a) * r, -0.02))
        _tulip(bm, base, rng.uniform(0.26, 0.42), (rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05)), rng, faces)
    bm.normal_update()
    bpy.ops.wm.read_factory_settings(use_empty=True)  # noqa: F821
    me = bpy.data.meshes.new(name)  # noqa: F821
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials.new("Leaf"))  # noqa: F821
    me.materials.append(bpy.data.materials.new("Bloom"))  # noqa: F821
    ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
    for p in me.polygons:
        p.use_smooth = False
        nn = p.normal
        col = (nn.dot(LP_LIGHT) * 0.5 + 0.5, nn.z * 0.5 + 0.5, rng.random(), 1.0)
        for li in p.loop_indices:
            ca.data[li].color = col
    ob = bpy.data.objects.new(name, me)  # noqa: F821
    bpy.context.scene.collection.objects.link(ob)  # noqa: F821
    bpy.context.view_layer.objects.active = ob  # noqa: F821
    ob.select_set(True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, name + ".fbx"), use_selection=True,  # noqa: F821
                             apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False, colors_type="LINEAR",
                             bake_space_transform=True, axis_forward="-Y", axis_up="Z")
    DONE.append(name)
    print("EXPORTED", name, len(me.polygons), "faces", [round(v, 2) for v in ob.dimensions])


lowpoly_tulips("SM_LP2_TulipsA", 901, 4)
lowpoly_tulips("SM_LP2_TulipsB", 913, 3, 0.12)
lowpoly_tulips("SM_LP2_TulipsC", 927, 5, 0.2)
print("SUNKEN_RUINS_V12_DONE", len(DONE))


# ================================================================ v13: low-poly fallen log for chapter 1 (the forest reference:
# a mossy fallen trunk by the path). A 7-sided tapered prism lying along X with jittered rings, jagged broken end caps and
# a couple of pyramid branch stubs; top faces partly moss (slot Moss), the rest bark (slot Wood). Per-face colour as v9.
def lowpoly_log(name, seed=951, length=2.2, rad=0.22, segs=5, sides=7, stubs=2, moss=0.7):
    if ONLY and name not in ONLY:
        return
    rng = random.Random(seed)
    bm = bmesh.new()  # noqa: F821
    rings, mids = [], []
    for i in range(segs + 1):
        x = -length / 2 + length * i / segs
        rr = rad * (1.0 - 0.18 * i / segs) * rng.uniform(0.93, 1.06)
        zc = rad * 0.82
        ring = []
        for k in range(sides):
            a = 6.2832 * k / sides + rng.uniform(-0.12, 0.12)
            r = rr * rng.uniform(0.9, 1.08)
            dx = rng.uniform(-0.14, 0.14) * rad * 2 if i in (0, segs) else rng.uniform(-0.03, 0.03)
            ring.append(bm.verts.new(V((x + dx, math.cos(a) * r, zc + math.sin(a) * r * 0.92))))
        rings.append(ring)
        mids.append(V((x, 0, zc)))
    for i in range(segs):
        for k in range(sides):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % sides], rings[i + 1][(k + 1) % sides], rings[i + 1][k]))
    for i, sgn in ((0, -1), (segs, 1)):                       # broken ends: a fan to a centre pushed in
        c = mids[i] + V((-sgn * rad * 0.35, rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03)))
        cv = bm.verts.new(c)
        for k in range(sides):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % sides], cv))
    for s in range(stubs):                                     # branch stubs: closed 5-sided pyramids
        x = rng.uniform(-0.3, 0.3) * length
        a = rng.uniform(0.6, 2.5)
        base = V((x, math.cos(a) * rad * 0.8, rad * 0.82 + math.sin(a) * rad * 0.75))
        d = V((rng.uniform(-0.4, 0.4), math.cos(a), math.sin(a) + 0.3)).normalized()
        u = d.cross(V((1, 0, 0))).normalized()
        w = d.cross(u).normalized()
        br = rad * rng.uniform(0.3, 0.42)
        ring = [bm.verts.new(base + (u * math.cos(6.2832 * k / 5) + w * math.sin(6.2832 * k / 5)) * br) for k in range(5)]
        tip = bm.verts.new(base + d * rad * rng.uniform(1.6, 2.4))
        for k in range(5):
            bm.faces.new((ring[k], ring[(k + 1) % 5], tip))
        bm.faces.new(ring)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))  # noqa: F821
    bmesh.ops.triangulate(bm, faces=list(bm.faces))  # noqa: F821
    bm.normal_update()
    for f in bm.faces:
        cx = f.calc_center_median().x
        patch = math.sin(cx * 4.1 + seed) > -0.35
        f.material_index = 1 if f.normal.z > 0.55 and patch and rng.random() < moss else 0
    bpy.ops.wm.read_factory_settings(use_empty=True)  # noqa: F821
    me = bpy.data.meshes.new(name)  # noqa: F821
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials.new("Wood"))  # noqa: F821
    me.materials.append(bpy.data.materials.new("Moss"))  # noqa: F821
    ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
    for p in me.polygons:
        p.use_smooth = False
        nn = p.normal
        col = (nn.dot(LP_LIGHT) * 0.5 + 0.5, nn.z * 0.5 + 0.5, rng.random(), 1.0)
        for li in p.loop_indices:
            ca.data[li].color = col
    ob = bpy.data.objects.new(name, me)  # noqa: F821
    bpy.context.scene.collection.objects.link(ob)  # noqa: F821
    bpy.context.view_layer.objects.active = ob  # noqa: F821
    ob.select_set(True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, name + ".fbx"), use_selection=True,  # noqa: F821
                             apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False, colors_type="LINEAR",
                             bake_space_transform=True, axis_forward="-Y", axis_up="Z")
    DONE.append(name)
    print("EXPORTED", name, len(me.polygons), "faces", [round(v, 2) for v in ob.dimensions])


lowpoly_log("SM_LP2_LogA", 951, 2.2, 0.22, 5, 7, 2, 0.7)
lowpoly_log("SM_LP2_LogB", 967, 1.7, 0.19, 4, 7, 1, 0.85)
print("SUNKEN_RUINS_V13_DONE", len(DONE))


# ================================================================ v14: low-poly grass clumps for chapter 1 (both forest
# pictures: a few broad sword blades fanning out, dark at the root, lime at the tip). Same vertex-colour contract as
# ghibli_grass (R = height up the blade, G = per clump random; slot Grass, optional Flower) so M_ToonGrass + wind work.
def lowpoly_grass(name, seed=1401, blades=11, h=0.5, spread=0.16, flowers=0):
    if ONLY and name not in ONLY:
        return
    rng = random.Random(seed)
    bm = bmesh.new()  # noqa: F821
    COL = {}
    cg = rng.random()
    for b in range(blades):
        a = 6.2832 * b / blades + rng.uniform(-0.3, 0.3)
        x, y = math.cos(a) * rng.uniform(0, spread * 0.4), math.sin(a) * rng.uniform(0, spread * 0.25)
        hh = h * rng.uniform(0.55, 1.15)
        lean = rng.uniform(0.25, 0.7) * hh * (0.4 + abs(math.cos(a)))      # fan out sideways (toward +-X) more than in depth
        la = a + rng.uniform(-0.25, 0.25)
        w = rng.uniform(0.035, 0.06)
        face = rng.uniform(-0.5, 0.5)
        side = V((math.cos(face), math.sin(face) * 0.3, 0)).normalized() * w
        dx, dy = math.cos(la) * lean, math.sin(la) * lean * 0.5
        pts = [V((x, y, -0.03)), V((x + dx * 0.3, y + dy * 0.3, hh * 0.5)), V((x + dx, y + dy, hh))]
        row = []
        for i, p in enumerate(pts[:2]):
            k = (0.7, 1.0)[i]                                            # widest in the middle: a sword / leaf blade
            row.append((bm.verts.new(p - side * k), bm.verts.new(p + side * k), max(0.0, p.z / hh)))
        tip = bm.verts.new(pts[2])
        for v0, v1, t in row:
            COL[v0] = COL[v1] = (t, cg)
        COL[tip] = (1.0, cg)
        bm.faces.new((row[0][0], row[0][1], row[1][1], row[1][0])).material_index = 0
        bm.faces.new((row[1][0], row[1][1], tip)).material_index = 0
    for i in range(flowers):
        fx, fy, fz = rng.uniform(-spread, spread), rng.uniform(-spread * 0.4, spread * 0.4), h * rng.uniform(0.7, 1.05)
        s = rng.uniform(0.03, 0.045)
        for ang in (0.0, 1.5708):
            d = V((math.cos(ang), math.sin(ang) * 0.4, 0)) * s
            q = [bm.verts.new(V((fx, fy, fz)) + d + V((0, 0, s))), bm.verts.new(V((fx, fy, fz)) - d + V((0, 0, s))),
                 bm.verts.new(V((fx, fy, fz)) - d - V((0, 0, s))), bm.verts.new(V((fx, fy, fz)) + d - V((0, 0, s)))]
            for v in q:
                COL[v] = (1.0, rng.random())
            bm.faces.new(q).material_index = 1
    bpy.ops.wm.read_factory_settings(use_empty=True)  # noqa: F821
    order = list(bm.verts)
    me = bpy.data.meshes.new(name)  # noqa: F821
    bm.to_mesh(me)
    me.materials.append(bpy.data.materials.new("Grass"))  # noqa: F821
    if flowers:
        me.materials.append(bpy.data.materials.new("Flower"))  # noqa: F821
    ca = me.color_attributes.new("Col", "BYTE_COLOR", "POINT")
    for i, v in enumerate(order):
        t, g = COL[v]
        ca.data[i].color = (t, g, 0.0, 1.0)
    bm.free()
    ob = bpy.data.objects.new(name, me)  # noqa: F821
    bpy.context.scene.collection.objects.link(ob)  # noqa: F821
    bpy.context.view_layer.objects.active = ob  # noqa: F821
    ob.select_set(True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, name + ".fbx"), use_selection=True,  # noqa: F821
                             apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False, colors_type="LINEAR",
                             bake_space_transform=True, axis_forward="-Y", axis_up="Z")
    DONE.append(name)
    print("EXPORTED", name, len(me.polygons), "faces", [round(v, 2) for v in ob.dimensions])


lowpoly_grass("SM_LP2_GrassA", 1401, 11, 0.5, 0.18, 0)
lowpoly_grass("SM_LP2_GrassB", 1409, 13, 0.62, 0.2, 2)
lowpoly_grass("SM_LP2_GrassC", 1419, 8, 0.36, 0.14, 1)
print("SUNKEN_RUINS_V14_DONE", len(DONE))


# ================================================================ v15: hanging lime moss vines for the chapter 1 ruins (pond
# picture: vines of small leaves dripping down the block walls). A wobbly strand down from z=0 with diamond leaves on
# alternate sides; every face has a back copy (two-sided look). Per-face vertex colour R = random band (lime / mid),
# G = 0.5, B = random, for M_LPFacet with UpMix 0.
def lowpoly_vine(name, seed=1501, length=1.8, leaves=11, width=0.13):
    if ONLY and name not in ONLY:
        return
    rng = random.Random(seed)
    bm = bmesh.new()  # noqa: F821
    COLS = []

    def quad(vs, r):
        f = bm.faces.new(vs)
        COLS.append((f, r))
        cp = [bm.verts.new(v.co) for v in vs[::-1]]
        f2 = bm.faces.new(cp)
        COLS.append((f2, r * 0.8))

    x = 0.0
    prev = None
    for i in range(leaves + 1):
        t = i / leaves
        z = -length * t
        x += rng.uniform(-0.05, 0.05)
        w = 0.012
        l = bm.verts.new(V((x - w, 0, z))); r_ = bm.verts.new(V((x + w, 0, z)))
        if prev:
            quad([prev[0], prev[1], r_, l], 0.3)
        prev = (l, r_)
        if i == 0:
            continue
        side = 1 if i % 2 else -1
        s = width * rng.uniform(0.6, 1.0) * (1.0 - 0.45 * t)
        base = V((x, 0.005, z))
        tip = base + V((side * s * 1.4, rng.uniform(0.0, 0.06), -s * 0.5))
        mid = (base + tip) * 0.5
        a = mid + V((0, rng.uniform(0.01, 0.04), s * 0.45))
        b = mid + V((0, rng.uniform(0.01, 0.04), -s * 0.45))
        vb, va, vt, vbb = bm.verts.new(base), bm.verts.new(a), bm.verts.new(tip), bm.verts.new(b)
        rv = rng.choice((0.35, 0.65, 0.95, 0.95))
        quad([vb, va, vt, vbb] if side > 0 else [vb, vbb, vt, va], rv)
    bm.normal_update()
    bpy.ops.wm.read_factory_settings(use_empty=True)  # noqa: F821
    me = bpy.data.meshes.new(name)  # noqa: F821
    bm.faces.index_update()
    idx = {f.index: r for f, r in COLS}
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials.new("Moss"))  # noqa: F821
    ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
    for p in me.polygons:
        p.use_smooth = False
        col = (idx.get(p.index, 0.5), 0.5, rng.random(), 1.0)
        for li in p.loop_indices:
            ca.data[li].color = col
    ob = bpy.data.objects.new(name, me)  # noqa: F821
    bpy.context.scene.collection.objects.link(ob)  # noqa: F821
    bpy.context.view_layer.objects.active = ob  # noqa: F821
    ob.select_set(True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, name + ".fbx"), use_selection=True,  # noqa: F821
                             apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False, colors_type="LINEAR",
                             bake_space_transform=True, axis_forward="-Y", axis_up="Z")
    DONE.append(name)
    print("EXPORTED", name, len(me.polygons), "faces", [round(v, 2) for v in ob.dimensions])


lowpoly_vine("SM_LP2_VineA", 1501, 1.8, 11, 0.13)
lowpoly_vine("SM_LP2_VineB", 1511, 1.1, 7, 0.12)
lowpoly_vine("SM_LP2_VineC", 1523, 2.6, 15, 0.14)
print("SUNKEN_RUINS_V15_DONE", len(DONE))


# ================================================================ v16: glowing water lily for chapter 1 (pond pictures: a few
# lily pads with a small white glowing flower). A faceted 9-sided pad with a notch (slot Leaf) and a cup flower of two
# rings of pointed petals (slot Bloom). Per-face colour like v9 for M_LPFacet.
def lowpoly_lily(name, seed=1601, pad=0.34, petals=6, extra_pads=1):
    if ONLY and name not in ONLY:
        return
    rng = random.Random(seed)
    bm = bmesh.new()  # noqa: F821
    mats = []

    def padf(cx, cy, r, z):
        ctr = bm.verts.new(V((cx, cy, z + 0.006)))
        n = 9
        a0 = rng.uniform(0, 6.28)
        ring = []
        for k in range(n + 1):                        # leave a notch between the first and last spokes
            a = a0 + 0.35 + (6.2832 - 0.7) * k / n
            rr = r * rng.uniform(0.9, 1.05)
            ring.append(bm.verts.new(V((cx + math.cos(a) * rr, cy + math.sin(a) * rr, z + rng.uniform(-0.004, 0.004)))))
        for k in range(n):
            f = bm.faces.new((ctr, ring[k], ring[k + 1]))
            mats.append((f, 0))

    padf(0, 0, pad, 0.0)
    for i in range(extra_pads):
        a = rng.uniform(0, 6.28)
        padf(math.cos(a) * pad * 1.6, math.sin(a) * pad * 1.6, pad * rng.uniform(0.6, 0.8), -0.004)
    base = V((rng.uniform(-0.04, 0.04), rng.uniform(-0.04, 0.04), 0.01))
    for ring_i, (cnt, rad, hgt, tilt) in enumerate(((petals, 0.075, 0.1, 0.55), (petals, 0.05, 0.12, 0.25))):
        off = ring_i * 3.1416 / cnt
        for k in range(cnt):
            a = off + 6.2832 * k / cnt
            d = V((math.cos(a), math.sin(a), 0))
            s = V((-math.sin(a), math.cos(a), 0)) * rad * 0.45
            b0, b1 = bm.verts.new(base + d * rad * 0.15 - s * 0.5), bm.verts.new(base + d * rad * 0.15 + s * 0.5)
            m0, m1 = bm.verts.new(base + d * rad - s + V((0, 0, hgt * 0.45))), bm.verts.new(base + d * rad + s + V((0, 0, hgt * 0.45)))
            tip = bm.verts.new(base + d * rad * (1.0 + tilt) + V((0, 0, hgt)))
            for vs in ((b0, b1, m1, m0), (m0, m1, tip)):
                f = bm.faces.new(vs); mats.append((f, 1))
                f2 = bm.faces.new([bm.verts.new(v.co) for v in vs[::-1]]); mats.append((f2, 1))
    for f, mi_ in mats:
        f.material_index = mi_
    bm.normal_update()
    bpy.ops.wm.read_factory_settings(use_empty=True)  # noqa: F821
    me = bpy.data.meshes.new(name)  # noqa: F821
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials.new("Leaf"))  # noqa: F821
    me.materials.append(bpy.data.materials.new("Bloom"))  # noqa: F821
    ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
    for p in me.polygons:
        p.use_smooth = False
        nn = p.normal
        col = (nn.dot(LP_LIGHT) * 0.5 + 0.5 if p.material_index else rng.uniform(0.35, 1.0), nn.z * 0.5 + 0.5, rng.random(), 1.0)
        for li in p.loop_indices:
            ca.data[li].color = col
    ob = bpy.data.objects.new(name, me)  # noqa: F821
    bpy.context.scene.collection.objects.link(ob)  # noqa: F821
    bpy.context.view_layer.objects.active = ob  # noqa: F821
    ob.select_set(True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, name + ".fbx"), use_selection=True,  # noqa: F821
                             apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", add_leaf_bones=False, colors_type="LINEAR",
                             bake_space_transform=True, axis_forward="-Y", axis_up="Z")
    DONE.append(name)
    print("EXPORTED", name, len(me.polygons), "faces", [round(v, 2) for v in ob.dimensions])


lowpoly_lily("SM_LP2_LilyA", 1601, 0.34, 6, 1)
lowpoly_lily("SM_LP2_LilyB", 1613, 0.3, 5, 2)
print("SUNKEN_RUINS_V16_DONE", len(DONE))
