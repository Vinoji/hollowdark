"""Blender script: the set pieces of chapter 1 from the player's environment sheet (low poly, faceted):
waterfalls on stepped cliffs with mossy tops, cliff modules, mossy rocks, a wooden pier bridge, an abandoned stilt
shack, the research facility, the dam with spillways, a cave arch with glowing crystals and a rope bridge.
Front (the side the game camera sees) = -Y here (comes out as +Y in Unreal); +Z up; metres.
Slots: "Dark" rock / wood, "Leaf" moss, "Glow" + "Glow2" two accents per piece (see forest_atmo_import.py PLACE_MATS):
falls / dam: water + splash; shack / facility: lantern or red lights + lit windows; cave: crystals; bridges: lamps.
Exports Saved/ForestAtmo/SM_AT_*.fbx (imported by Tools/forest_atmo_import.py, placed by Tools/forest_places.py).
Run: blender -b -P Tools/blender_forest_places.py"""
import math
import os
import random

_here = os.path.dirname(os.path.abspath(__file__))
_code = open(os.path.join(_here, "blender_lost_forest.py"), encoding="utf-8").read()
exec(_code[:_code.index("# ================================================================ export everything")])

OUT = os.path.join(os.path.dirname(_here), "Saved", "ForestAtmo")
os.makedirs(OUT, exist_ok=True)
WATER, SPLASH, MOSS = RED, LIGHT, LEAF      # slot roles on the water pieces
# Stylized waterfall after Kristof Dedene's Blender tutorial ("Stylized waterfall in Blender"): the fall is a smooth
# sheet with a scrolling stretched-cell streak shader ("Fall"), the bend over the lip is a curved strip of foam
# ("Edge"); the boiling splash balls and the foam rings at the foot are separate actors (Tools/forest_places.py).
SLOTS = SLOTS + ("Fall", "Edge")
FALL, EDGE = len(SLOTS) - 2, len(SLOTS) - 1
N = [0]


def done(k, name):
    k.export(name)
    N[0] += 1


def block(k, c, size, rng, slot=DARK, jit=0.07, moss=False, lean=0.0):
    """A faceted rock block: a box with every corner nudged, optionally leaning, with a moss cap on top."""
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    for v in tmp.verts:
        top = v.co.z > 0
        v.co = V((v.co.x * size[0] * (1 + rng.uniform(-jit, jit)) + (lean * size[2] if top else 0.0),
                  v.co.y * size[1] * (1 + rng.uniform(-jit, jit)),
                  v.co.z * size[2] + (rng.uniform(-jit, jit) * size[2] if top else 0.0)))
        v.co += V(c)
    k.merge(tmp, slot)
    if moss:
        k.box((c[0] + lean * size[2] * 0.5, c[1] - size[1] * 0.04, c[2] + size[2] / 2 + 0.1),
              (size[0] * 1.03, size[1] * 1.05, 0.28), rot=(0, rng.uniform(-0.03, 0.03), 0), slot=MOSS)


def chute(k, rng, x, w, z_top, z_bot, y_top, y_bot, strips=3):
    """One sheet of falling water: a few flat strips side by side, each tilted a little differently (facets)."""
    sw = w / strips
    for i in range(strips):
        cx = x - w / 2 + sw * (i + 0.5)
        h = z_top - z_bot
        yy = (y_top + y_bot) / 2 + rng.uniform(-0.12, 0.12)
        tilt = math.atan2(y_bot - y_top, h)
        k.box((cx, yy, (z_top + z_bot) / 2), (sw * 0.98, 0.35, math.hypot(h, y_bot - y_top) + 0.3),
              rot=(tilt + rng.uniform(-0.03, 0.03), 0, rng.uniform(-0.05, 0.05)), slot=WATER)
    k.box((x, y_top + 0.25, z_top + 0.05), (w, 0.9, 0.3), rot=(R(-28), 0, 0), slot=WATER)      # the lip


def splash(k, rng, x, w, y, z=0.0, n=12):
    for i in range(n):
        px = x + rng.uniform(-w / 2 - 0.6, w / 2 + 0.6)
        h = rng.uniform(0.5, 1.8) * (1.0 - 0.5 * abs(px - x) / (w / 2 + 0.6))
        spike(k, (px, y + rng.uniform(-0.5, 0.4), z - 0.2), (px + rng.uniform(-0.3, 0.3), y - 0.3, z + h), rng.uniform(0.18, 0.4),
              sides=4, slot=SPLASH)
    k.box((x, y - 0.3, z + 0.05), (w + 1.6, 1.6, 0.14), slot=SPLASH)


def crag(k, rng, x, y, w, d, h, slope=0.28, moss=True, z0=-1.5):
    """A faceted crag: wide at the foot, narrower at the top, its front face leaning back, every top corner at its
    own height - so each face catches the light differently. Moss lies on top and hangs a little over the front."""
    tw, td = w * (1.0 - slope * rng.uniform(0.5, 1.0)), d * rng.uniform(0.6, 0.8)
    back = y + d / 2
    bot = [V((x - w / 2, y - d / 2, z0)), V((x + w / 2, y - d / 2, z0)), V((x + w / 2, back, z0)), V((x - w / 2, back, z0))]
    cx = x + rng.uniform(-0.12, 0.12) * w
    top = [V((cx - tw / 2, back - td, h * rng.uniform(0.9, 1.0))), V((cx + tw / 2, back - td, h * rng.uniform(0.9, 1.0))),
           V((cx + tw / 2, back, h * rng.uniform(0.97, 1.06))), V((cx - tw / 2, back, h * rng.uniform(0.97, 1.06)))]
    bv = [k.bm.verts.new(v) for v in bot]
    tv = [k.bm.verts.new(v) for v in top]
    for i in range(4):
        j = (i + 1) % 4
        k.bm.faces.new((bv[i], bv[j], tv[j])).material_index = DARK        # two triangles per side: hard facets
        k.bm.faces.new((bv[i], tv[j], tv[i])).material_index = DARK
    k.bm.faces.new((tv[0], tv[1], tv[2], tv[3])).material_index = DARK
    if moss:
        up = V((0, 0, 0.16))
        mv = [k.bm.verts.new(v + up + V((0, -0.12 if i < 2 else 0.0, 0))) for i, v in enumerate(top)]
        k.bm.faces.new((mv[0], mv[1], mv[2], mv[3])).material_index = MOSS
        lip = [k.bm.verts.new(top[0] + V((0, -0.14, -0.45))), k.bm.verts.new(top[1] + V((0, -0.14, -0.38)))]
        k.bm.faces.new((lip[0], lip[1], mv[1], mv[0])).material_index = MOSS   # the overhang down the front edge
    return max(v.z for v in top)


def sheet(k, rng, x, w, z_top, z_bot, y_top, y_bot, flare=1.22):
    """One fall: a smooth sheet that leaves the lip, curves out and drops, a little wider at the foot ("Fall"),
    and over its top a curved strip where the water bends over the edge ("Edge", foam)."""
    n, rows = 6, 9
    grid = []
    for r in range(rows + 1):
        t = r / rows
        arc = math.sin(min(1.0, t * 2.2) * math.pi / 2)              # leaves the lip forward, then straight down
        yy = y_top - 0.75 * arc + (y_bot - y_top + 0.75) * t * t
        zz = z_top + (z_bot - z_top) * (t ** 1.25)
        wide = 1.0 + (flare - 1.0) * t
        grid.append([k.bm.verts.new((x + (i / n - 0.5) * w * wide, yy, zz)) for i in range(n + 1)])
    for r in range(rows):
        for i in range(n):
            k.bm.faces.new((grid[r][i], grid[r][i + 1], grid[r + 1][i + 1], grid[r + 1][i])).material_index = FALL
    # sides: the water wraps back into the rock (no paper-thin edge from an angle), and a dark wall behind it
    back = V((0, 2.6, 0))
    for col, sx in ((0, -1), (n, 1)):
        side = [(grid[r][col], k.bm.verts.new(grid[r][col].co + back + V((sx * 0.35, 0, 0)))) for r in range(rows + 1)]
        for r in range(rows):
            k.bm.faces.new((side[r][0], side[r + 1][0], side[r + 1][1], side[r][1])).material_index = FALL
    yb = max(v.co.y for row in grid for v in row) + 0.5
    hw = w * flare / 2 + 0.4
    wall = [k.bm.verts.new(c) for c in ((x - hw, yb, z_bot - 0.3), (x + hw, yb, z_bot - 0.3),
                                         (x + hw, yb, z_top + 0.6), (x - hw, yb, z_top + 0.6))]
    k.bm.faces.new(wall).material_index = DARK
    segs = 6                                                          # the bend over the lip
    ring = []
    for j in range(segs + 1):
        a_ = j / segs * math.pi * 0.62
        yy = y_top + 1.1 - 1.35 * math.sin(a_) - 0.12
        zz = z_top + 0.22 - 1.5 * (1 - math.cos(a_))
        ring.append([k.bm.verts.new((x + (i / n - 0.5) * (w + 0.25), yy, zz)) for i in range(n + 1)])
    for j in range(segs):
        for i in range(n):
            k.bm.faces.new((ring[j][i], ring[j][i + 1], ring[j + 1][i + 1], ring[j + 1][i])).material_index = EDGE


def burst(k, rng, x, w, y, z=0.0, n=16, size=1.0):
    """(The splash at the foot of a fall is built from actors in Tools/forest_places.py: boiling balls + foam rings.)"""
    return


def falls(k, seed, wide=True):
    """A waterfall cliff: a dark massif behind, three (or one) falls dropping in steps, crags between them stepping
    down to the pool, boulders in the water."""
    rng = random.Random(seed)
    W = 30.0 if wide else 12.0
    # (x, width, top z, [steps: (z where this drop ends, y at its top, y at its foot)])
    drops = ((8.5, 6.0, 15.0, ((0.0, 2.2, -1.6),)),
             (0.5, 4.6, 12.5, ((6.2, 2.0, 0.6), (0.0, -0.9, -2.6))),
             (-7.5, 3.4, 9.0, ((4.0, 1.6, 0.5), (0.0, -0.9, -2.3)))) if wide else ((0.0, 4.2, 10.5, ((5.0, 1.8, 0.5), (0.0, -0.9, -2.4))),)
    x = -W / 2 - 1                                          # massif: tall crags behind everything
    while x < W / 2 + 1:
        w = rng.uniform(4.0, 6.5)
        top = max((d[2] for d in drops if abs(d[0] - (x + w / 2)) < d[1] / 2 + w / 2), default=0.0)
        h = (top + rng.uniform(0.3, 1.2)) if top else rng.uniform(11.0, 18.0) * (1.0 if wide else 0.75)
        crag(k, rng, x + w / 2, 5.2 + rng.uniform(-0.5, 0.8), w * 1.4, 7.0, h, slope=0.15)   # wide overlap: no see-through seams
        x += w
    spans = []
    for dx, dw, ztop, steps in drops:
        z = ztop
        for i, (zend, y0, y1) in enumerate(steps):
            if i > 0:                                       # the shelf the upper drop lands on
                crag(k, rng, dx, y0 + 1.2, dw + 2.6, 3.4, z - 0.25, slope=0.12, moss=False)
                burst(k, rng, dx, dw, y0 + 1.0, z - 0.2, n=6, size=0.6)
            sw = dw * (1.0 + 0.12 * i)
            sheet(k, rng, dx, sw, z, zend - 0.15, y0, y1)
            front, rear = y1 - 0.4, y0 + 3.4                 # solid cheeks hugging both sides of the drop
            for sx in (-1, 1):
                cw = 2.6
                cx = dx + sx * (sw * 0.5 + cw * 0.5 - 0.6)
                crag(k, rng, cx, (front + rear) / 2, cw, rear - front, z + rng.uniform(0.3, 0.7), slope=0.05,
                     z0=zend - 1.5)
            z = zend
        burst(k, rng, dx, dw * 1.2, steps[-1][2] - 0.4, 0.0)
        spans.append((dx - dw / 2 - 0.9, dx + dw / 2 + 0.9, ztop))
    edges = sorted(spans)
    cuts = [(-W / 2, None)] + edges + [(None, W / 2)]
    for i in range(len(edges) + 1):                         # crags between the falls, stepping down toward the water
        x0 = -W / 2 if i == 0 else edges[i - 1][1]
        x1 = W / 2 if i == len(edges) else edges[i][0]
        if x1 - x0 < 1.2:
            continue
        near = max(edges[min(i, len(edges) - 1)][2], edges[max(i - 1, 0)][2])
        n = max(1, int((x1 - x0) / 3.2))
        for j in range(n):
            w = (x1 - x0) / n
            cx = x0 + w * (j + 0.5)
            h = near * rng.uniform(0.75, 1.1)
            crag(k, rng, cx, 1.6 + rng.uniform(-0.4, 0.4), w * 1.45, 5.6, h)
            h2 = h * rng.uniform(0.42, 0.62)
            crag(k, rng, cx + rng.uniform(-0.4, 0.4), -1.0, w * 1.35, 3.8, h2)
            if rng.random() < 0.75:
                crag(k, rng, cx + rng.uniform(-0.6, 0.6), -3.2, w * 1.1, 2.8, h2 * rng.uniform(0.3, 0.5))
    for i in range(9 if wide else 4):                       # boulders in the pool
        sz = rng.uniform(0.8, 1.8)
        crag(k, rng, rng.uniform(-W / 2, W / 2), rng.uniform(-7.0, -4.6), sz * 2.0, sz * 1.5, sz * 0.8, slope=0.45,
             moss=rng.random() < 0.3, z0=-1.0)


def cliff(k, seed, w=13.0, top=12.0):
    """Stepped mossy cliff module: three rows of crags, tall at the back, low at the water."""
    rng = random.Random(seed)
    x = -w / 2
    while x < w / 2:
        bw = rng.uniform(3.2, 5.0)
        h = top * rng.uniform(0.75, 1.12)
        crag(k, rng, x + bw / 2, 3.6 + rng.uniform(-0.5, 0.5), bw * 1.4, 6.0, h, slope=0.18)
        if rng.random() < 0.85:
            crag(k, rng, x + bw / 2 + rng.uniform(-0.4, 0.4), 0.2, bw * 1.35, 4.0, h * rng.uniform(0.45, 0.7))
        if rng.random() < 0.6:
            crag(k, rng, x + bw / 2 + rng.uniform(-0.6, 0.6), -2.4, bw * 1.1, 2.8, h * rng.uniform(0.15, 0.3))
        x += bw


def moss_rock(k, seed, s=1.0):
    rng = random.Random(seed)
    k.blob((0, 0, 0.45 * s), (1.5 * s, 1.1 * s, 0.9 * s), subdiv=1, jitter=0.2, seed=seed, flat_top=0.55)
    k.blob((0.1 * s, 0, 0.9 * s), (1.2 * s, 0.9 * s, 0.25 * s), subdiv=1, jitter=0.15, seed=seed + 3, slot=MOSS, flat_top=0.3)
    if rng.random() < 0.7:
        k.blob((1.3 * s, -0.3 * s, 0.2 * s), (0.7 * s, 0.6 * s, 0.45 * s), subdiv=1, jitter=0.2, seed=seed + 9)


def wood_bridge(k, seed, length=30.0, z=4.0):
    """A plank bridge on piles with railings and red lamp posts (the waterfall picture)."""
    rng = random.Random(seed)
    k.box((0, 0, z), (length, 2.4, 0.3))
    for sy in (-1.15, 1.15):
        k.box((0, sy, z + 1.0), (length, 0.12, 0.12))
        k.box((0, sy, z + 0.55), (length, 0.08, 0.08))
    x = -length / 2 + 1
    i = 0
    while x < length / 2:
        for sy in (-1.15, 1.15):
            k.box((x, sy, z + 0.55), (0.16, 0.16, 1.2))
        if i % 3 == 0:                                      # piles down into the water
            for sy in (-0.9, 0.9):
                k.limb([V((x, sy, z)), V((x + rng.uniform(-0.15, 0.15), sy, -2.0))], [0.22, 0.26], sides=6)
            k.box((x, 0, z - 0.5), (0.3, 2.4, 0.3))
        if i % 5 == 2:                                      # red lamp post
            k.box((x, -1.15, z + 1.6), (0.12, 0.12, 2.2))
            k.box((x, -1.15, z + 2.8), (0.26, 0.26, 0.3), slot=RED)
        x += 2.0
        i += 1


def shack(k, seed):
    """Abandoned station: a crooked wooden shack on stilts over the water, porch, pier, lit windows and a lantern."""
    rng = random.Random(seed)
    fz = 2.2                                                 # floor height
    k.box((0, 0, fz), (9.0, 6.0, 0.3))                       # deck
    for x in (-4.0, -1.3, 1.3, 4.0):
        for y in (-2.6, 2.6):
            k.limb([V((x, y, fz)), V((x + rng.uniform(-0.2, 0.2), y, -2.0))], [0.2, 0.24], sides=6)
    for x in (-4.0, 4.0):                                    # cross braces
        bar(k, (x, -2.6, fz - 0.2), (x, 2.6, 0.2), 0.12)
    k.box((-0.8, 0.6, fz + 1.75), (5.6, 4.0, 3.2))           # the room
    for i in range(7):                                        # plank lines on the front wall
        k.box((-3.4 + i * 0.87, -1.43, fz + 1.75), (0.06, 0.06, 3.2))
    for sx, tilt in ((-1, R(-34)), (1, R(34))):               # crooked pitched roof (ridge up the middle)
        k.box((-0.8 + sx * 1.65, 0.6, fz + 4.2), (3.9, 4.8, 0.22), rot=(0, tilt, 0))
    k.box((-0.8, 0.6, fz + 5.2), (0.4, 5.0, 0.3))
    k.box((0.9, 1.6, fz + 5.3), (0.5, 0.5, 1.6))              # chimney
    k.box((0.9, 1.6, fz + 6.2), (0.7, 0.7, 0.15))
    for x in (-2.4, -1.5):                                    # window: two lit panes
        k.box((x, -1.47, fz + 2.2), (0.75, 0.08, 1.0), slot=LIGHT)
    k.box((-1.95, -1.5, fz + 2.2), (0.1, 0.1, 1.1))
    k.box((-1.95, -1.5, fz + 2.2), (1.8, 0.1, 0.1))
    k.box((0.6, -1.47, fz + 1.2), (1.0, 0.1, 2.0))            # door, ajar
    k.box((1.05, -1.75, fz + 1.2), (0.08, 0.6, 2.0), slot=LIGHT)
    k.box((2.9, -0.4, fz + 3.0), (2.8, 5.0, 0.16), rot=(0, R(-10), 0))        # porch roof
    for y in (-2.6, 1.8):
        k.box((4.1, y, fz + 1.45), (0.16, 0.16, 2.9))
    k.box((3.6, -2.6, fz + 2.9), (0.9, 0.08, 0.08))           # lantern arm + lantern
    k.box((3.3, -2.6, fz + 2.45), (0.3, 0.3, 0.45), slot=RED)
    k.box((3.3, -2.6, fz + 2.75), (0.4, 0.4, 0.08))
    for sy in (-2.9,):                                        # railing along the front
        k.box((0, sy, fz + 1.0), (9.0, 0.1, 0.1))
        for x in range(-4, 5, 2):
            k.box((x, sy, fz + 0.55), (0.12, 0.12, 1.0))
    k.box((7.5, -1.6, fz - 0.4), (7.0, 1.8, 0.22), rot=(0, R(8), 0))          # sagging pier out to the side
    for x in (5.5, 8.0, 10.5):
        for y in (-2.3, -0.9):
            k.limb([V((x, y, fz - 0.3 - (x - 4) * 0.13)), V((x, y, -2.0))], [0.14, 0.16], sides=5)
    k.box((3.2, 1.4, fz + 0.65), (1.1, 1.1, 1.0))             # crates + barrel on the deck
    k.box((3.3, 1.5, fz + 1.55), (0.8, 0.8, 0.8), rot=(0, 0, 0.4))
    cyl(k, (2.2, -2.0, fz + 0.15), (2.2, -2.0, fz + 1.1), 0.36, sides=8)
    k.limb([V((-3.2, -2.9, fz + 0.2)), V((-3.4, -3.3, -1.5))], [0.07, 0.07], sides=4)      # ladder
    k.limb([V((-2.6, -2.9, fz + 0.2)), V((-2.8, -3.3, -1.5))], [0.07, 0.07], sides=4)
    for i in range(5):
        k.box((-3.0 - 0.03 * i, -2.95 - 0.07 * i, fz - 0.2 - i * 0.55), (0.7, 0.07, 0.07))
    k.limb([V((-0.8, 0.6, fz + 5.3)), V((-0.8, 0.6, fz + 6.6))], [0.05, 0.03], sides=4)      # weather vane
    k.box((-0.8, 0.6, fz + 6.5), (0.9, 0.04, 0.2))


def research(k, seed):
    """Research facility exterior: stacked blocks, a tower with a mast, a radar dish, lit windows, red lights."""
    rng = random.Random(seed)
    k.box((0, 6, 6), (46, 16, 14))                            # main hall
    k.box((-13, 4, 15.5), (16, 12, 5))
    k.box((12, 5, 16), (12, 10, 6))                           # tower block
    k.box((12, 5, 21), (7, 7, 4))
    k.limb([V((12, 5, 23)), V((12, 5, 33))], [0.35, 0.1], sides=4)             # mast
    for z in (26, 29, 32.6):
        k.box((12, 4.9, z), (0.6, 0.6, 0.5), slot=RED)
    for sx in (-1, 1):                                        # sloped roofs
        k.box((-13 + sx * 4, 4, 18.6), (8.6, 12.4, 0.5), rot=(0, sx * R(-14), 0))
    for row, z in enumerate((4.5, 8.5)):                      # window bands, some lit
        for i in range(14):
            x = -20 + i * 3.1
            lit = rng.random() < 0.38
            k.box((x, -2.05, z), (1.6, 0.15, 1.5), slot=LIGHT if lit else DARK)
    for i in range(4):
        k.box((8.8 + i * 2.1, -0.1, 17), (1.2, 0.15, 1.6), slot=LIGHT if i % 2 == 0 else DARK)
    # radar dish on the low roof
    k.limb([V((-17, 3, 18)), V((-17, 3, 22))], [0.5, 0.35], sides=6)
    for i in range(8):
        a0, a1 = i / 8 * 6.283, (i + 1) / 8 * 6.283
        for r0, r1, d0, d1 in ((0.4, 2.2, 0.0, 0.7), (2.2, 3.6, 0.7, 1.9)):
            p = [V((-17 + math.cos(a) * r, 3 - d * 0.9 - 1.0, 23.5 + math.sin(a) * r)) for a, r, d in
                 ((a0, r0, d0), (a1, r0, d0), (a1, r1, d1), (a0, r1, d1))]
            f = k.bm.faces.new([k.bm.verts.new(q) for q in p])
            f.material_index = DARK
    k.limb([V((-17, 2.0, 23.5)), V((-17, -0.6, 23.5))], [0.12, 0.05], sides=4)
    for x in (-22, 22):                                       # smoke stacks
        cyl(k, (x, 9, 13), (x, 9, 24), 1.1, sides=8, r2=0.8)
        k.box((x, 9, 24.2), (0.5, 0.5, 0.5), slot=RED)
    k.box((30, -1, 8), (16, 2.2, 0.5))                        # walkway out to the side with rail + lamps
    k.box((30, -2.0, 9), (16, 0.12, 0.12))
    for x in range(23, 39, 3):
        k.box((x, -2.0, 8.6), (0.14, 0.14, 1.0))
        k.limb([V((x, -1, 8)), V((x, -1, -2))], [0.25, 0.3], sides=5)
    for x in (26, 34):
        k.box((x, -2.0, 10.2), (0.14, 0.14, 2.4))
        k.box((x, -2.0, 11.5), (0.3, 0.3, 0.3), slot=RED)
    for x in (-21, -7, 5, 20):                                # pipes down the front
        cyl(k, (x, -2.3, 0), (x, -2.3, 12.8), 0.3, sides=6)
    k.box((0, -2.6, 1.2), (46, 0.6, 0.6))


def dam(k, seed, W=64.0, H=20.0):
    """Dam / water gate: a sloped wall with buttresses, a walkway with a railing, three spillways and gate houses."""
    rng = random.Random(seed)
    gates = (-16.0, 0.0, 16.0)
    gw = 6.0
    xs = [-W / 2] + [g - gw / 2 for g in gates] + [W / 2]
    for i in range(len(gates) + 1):                           # wall segments between the gates (sloped face)
        x0 = xs[0] if i == 0 else gates[i - 1] + gw / 2
        x1 = xs[i + 1] if i < len(gates) else W / 2
        cx, w = (x0 + x1) / 2, x1 - x0
        k.box((cx, 3.0, H / 2 - 1), (w, 6.0, H + 2))
        k.box((cx, -0.9, H * 0.36 - 1), (w, 3.2, H * 0.72 + 2), rot=(R(-11), 0, 0))
        n = max(1, int(w / 5))
        for j in range(n):                                    # buttress ribs
            bx = x0 + w * (j + 0.5) / n
            k.box((bx, -2.3, H * 0.33 - 1), (0.9, 2.2, H * 0.66 + 2), rot=(R(-13), 0, 0))
    k.box((0, 2.2, H + 0.3), (W, 5.2, 0.6))                    # walkway
    k.box((0, -0.3, H + 1.5), (W, 0.14, 0.14))
    for x in range(int(-W / 2) + 1, int(W / 2), 3):
        k.box((x, -0.3, H + 1.05), (0.16, 0.16, 1.0))
    for g in gates:
        k.box((g, 2.6, H * 0.55), (gw, 5.0, H * 0.3))          # the lintel over the opening
        k.box((g, 2.4, H + 2.4), (gw + 1.6, 4.4, 3.6))         # gate house
        k.box((g, 0.1, H + 2.6), (2.4, 0.12, 1.2), slot=DARK)
        k.box((g, 0.15, H + 4.5), (0.5, 0.5, 0.5), slot=DARK)   # red warning lamp
        k.box((g, 3.2, H * 0.2), (gw, 3.6, H * 0.5))           # sill
        sheet(k, rng, g, gw - 0.6, H * 0.44, -0.2, 1.2, -3.6, flare=1.05)
    for x in (-W / 2 + 3, W / 2 - 3):                          # end towers
        k.box((x, 2.4, H + 3.5), (5.0, 5.0, 6.0))
        k.box((x, 2.4, H + 6.8), (5.8, 5.8, 0.5))
        k.box((x, -0.15, H + 4.2), (1.6, 0.12, 1.1), slot=DARK)
        k.box((x, 2.4, H + 7.6), (0.4, 0.4, 1.2), slot=DARK)


def crystals(k, rng, c, n=6, s=1.0):
    for i in range(n):
        a = rng.uniform(0, 6.283)
        r = rng.uniform(0.0, 0.7) * s
        tilt = rng.uniform(0.0, 0.55)
        h = rng.uniform(0.6, 2.2) * s
        base = V((c[0] + math.cos(a) * r, c[1] + math.sin(a) * r, c[2] - 0.2))
        tip = base + V((math.cos(a) * tilt * h, math.sin(a) * tilt * h, h))
        w = rng.uniform(0.14, 0.3) * s
        k.limb([base, base.lerp(tip, 0.72), tip], [w, w * 0.95, 0.01], sides=5, slot=LIGHT, cap=False)


def cave_arch(k, seed):
    """Cave mouth: two rock shoulders and a heavy lintel, stalactites in the opening, crystals growing at its feet."""
    rng = random.Random(seed)
    for sx in (-1, 1):
        for i in range(4):
            h = 10.5 - i * 1.6 + rng.uniform(-0.6, 0.6)
            x = sx * (5.6 + i * 2.6)
            block(k, (x, 2.2 + rng.uniform(-0.6, 0.6), h / 2 - 1), (3.0, 5.5, h + 2), rng, moss=i > 0, lean=-sx * 0.05)
    for i in range(5):                                         # lintel blocks arching over the opening
        x = -5.2 + i * 2.6
        z = 9.4 + 1.5 * math.cos((i - 2) * 0.55)
        block(k, (x, 2.4, z + 1.2), (3.0, 5.2, 3.4), rng, moss=True)
    k.box((0, 5.5, 5), (11, 1.0, 12))                          # the dark throat
    for i in range(9):                                         # stalactites
        x = rng.uniform(-4.2, 4.2)
        z = 9.2 + 1.2 * math.cos(x * 0.25)
        spike(k, (x, 1.2 + rng.uniform(-0.8, 1.2), z), (x + rng.uniform(-0.2, 0.2), 1.2, z - rng.uniform(0.8, 2.6)),
              rng.uniform(0.2, 0.45), sides=4)
    for cx, cy, n, s in ((-3.6, 0.0, 6, 1.2), (3.9, 0.6, 5, 1.0), (0.8, 2.6, 4, 0.8), (-6.8, -1.8, 4, 0.9), (6.9, -1.6, 5, 1.1)):
        crystals(k, rng, (cx, cy, 0), n, s)
    for i in range(5):
        s = rng.uniform(0.6, 1.3)
        k.blob((rng.uniform(-8, 8), rng.uniform(-3.4, -1.8), s * 0.2), (s * 1.3, s, s * 0.7), subdiv=1, jitter=0.2, seed=seed + i)


def rope_bridge(k, seed, span=28.0, sag=2.6):
    """Rope bridge: planks hanging in a sag between two post gates, rope rails, lanterns on the posts."""
    rng = random.Random(seed)
    n = int(span / 0.55)

    def zc(x, rail=0.0):
        t = x / (span / 2)
        return -sag * (1 - t * t) + rail

    prev = {}
    for i in range(n + 1):
        x = -span / 2 + span * i / n
        if i < n and rng.random() > 0.06:                     # a plank (a few are missing)
            k.box((x + 0.27, 0, zc(x + 0.27)), (0.46, 1.5, 0.08), rot=(rng.uniform(-0.06, 0.06), math.atan2(zc(x) - zc(x + 0.5), 0.5), 0))
        for sy in (-0.8, 0.8):
            for name, rail, r in (("lo", 0.0, 0.045), ("hi", 1.15, 0.04)):
                p = V((x, sy, zc(x, rail) + (0.0 if rail == 0 else 0.25 * (1 - (x / (span / 2)) ** 2))))
                key = (sy, name)
                if key in prev:
                    k.limb([prev[key], p], [r, r], sides=3, cap=False)
                prev[key] = p
            if i % 4 == 0:                                    # hangers
                k.limb([V((x, sy, zc(x))), V((x, sy, zc(x, 1.15) + 0.25 * (1 - (x / (span / 2)) ** 2)))], [0.025, 0.025], sides=3, cap=False)
    for sx in (-1, 1):                                        # post gates + lanterns
        x = sx * (span / 2 + 0.3)
        for sy in (-0.95, 0.95):
            k.limb([V((x, sy, -1.5)), V((x + sx * 0.1, sy, 2.6))], [0.2, 0.15], sides=6)
            k.box((x, sy, 2.75), (0.3, 0.3, 0.4), slot=RED)
            k.box((x, sy, 3.0), (0.42, 0.42, 0.08))
        k.box((x, 0, 2.3), (0.22, 2.2, 0.2))
        k.box((x + sx * 1.6, 0, -0.05), (3.4, 2.4, 0.3))       # landing
    for x in (-span / 4, span / 4):                            # lanterns hung from the rail mid-span
        k.box((x, -0.8, zc(x, 1.15) + 0.0), (0.22, 0.22, 0.3), slot=RED)


k = Kit(); falls(k, 4, True); done(k, "SM_AT_Falls_A")
k = Kit(); falls(k, 9, False); done(k, "SM_AT_Falls_B")
for i, (s, w, t) in enumerate(((3, 13.0, 12.0), (7, 16.0, 15.0), (12, 10.0, 8.0))):
    k = Kit(); cliff(k, s, w, t); done(k, "SM_AT_Cliff_" + "ABC"[i])
for i, s in enumerate((2, 6)):
    k = Kit(); moss_rock(k, s, 1.0 + i * 0.5); done(k, "SM_AT_MossRock_" + "AB"[i])
k = Kit(); wood_bridge(k, 5); done(k, "SM_AT_WoodBridge")
k = Kit(); shack(k, 3); done(k, "SM_AT_Shack")
k = Kit(); research(k, 8); done(k, "SM_AT_Research")
k = Kit(); dam(k, 6); done(k, "SM_AT_Dam")
k = Kit(); cave_arch(k, 5); done(k, "SM_AT_CaveArch")
k = Kit()
crystals(k, random.Random(11), (0, 0, 0), 7, 1.0); done(k, "SM_AT_Crystals")
k = Kit(); rope_bridge(k, 4); done(k, "SM_AT_RopeBridge")
print("PLACES_DONE", N[0])
