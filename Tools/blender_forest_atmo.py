"""Blender script: atmosphere / nature pieces for the swamp forest - what makes it a forest instead of a row of poles.
Canopy masses, hanging vines, ferns, grass, mangrove roots, lily pads, big boughs, a far tree line, a mountain ridge,
a perched crow and a half-sunk boat. Same faceted low-poly Kit as the forest props; metres, +Z up.
Slots: "Dark" (silhouette) and "Glow2" (the lily flower). Exports Saved/ForestAtmo/SM_AT_*.fbx;
Tools/forest_atmo_import.py imports them, Tools/forest_atmo.py scatters them through chapter 1.
Run: blender -b -P Tools/blender_forest_atmo.py"""
import math
import os
import random

_here = os.path.dirname(os.path.abspath(__file__))
_code = open(os.path.join(_here, "blender_lost_forest.py"), encoding="utf-8").read()
exec(_code[:_code.index("# ================================================================ export everything")])

OUT = os.path.join(os.path.dirname(_here), "Saved", "ForestAtmo")
os.makedirs(OUT, exist_ok=True)
N = [0]


def done(k, name):
    k.export(name)
    N[0] += 1


def wander(rng, start, d, length, segs, wobble, pull=(0, 0, 0)):
    """Points of a crooked line from start along d; pull bends it steadily (gravity for vines, up for boughs)."""
    pts = [V(start)]
    d = V(d).normalized()
    for _ in range(segs):
        d = (d + V((rng.uniform(-wobble, wobble), rng.uniform(-wobble, wobble), rng.uniform(-wobble, wobble)))
             + V(pull)).normalized()
        pts.append(pts[-1] + d * (length / segs))
    return pts


def leaf(k, p, size, rng):
    """One faceted leaf: a thin diamond hanging at a random tilt."""
    k.box(p, (size, size * 0.45, 0.012), rot=(rng.uniform(-0.9, 0.9), rng.uniform(0.5, 1.3), rng.uniform(0, 6.28)))


# ---------------------------------------------------------------- canopy: a ragged mass of leaves seen from below
def canopy(k, seed, w=9.0):
    rng = random.Random(seed)
    for i in range(9):
        x = rng.uniform(-w / 2, w / 2)
        y = rng.uniform(-1.6, 1.6)
        s = rng.uniform(1.2, 2.3) * (1.0 - 0.45 * abs(x) / (w / 2))
        k.blob((x, y, rng.uniform(0.2, 1.3)), (s * 1.25, s, s * 0.6), subdiv=1, jitter=0.28, seed=seed * 31 + i)
    for i in range(34):                                   # leaf drips along the underside: the ragged edge
        x = rng.uniform(-w / 2, w / 2)
        y = rng.uniform(-1.4, 1.4)
        z = rng.uniform(-0.25, 0.25) + 0.35 * abs(x) / (w / 2)
        h = rng.uniform(0.25, 0.8)
        spike(k, (x, y, z), (x + rng.uniform(-0.2, 0.2), y, z - h), rng.uniform(0.12, 0.25), sides=4)
    for i in range(3):                                    # a few twigs poking out of the mass
        a = rng.uniform(0, 6.28)
        p = (rng.uniform(-w / 3, w / 3), 0, rng.uniform(0.2, 0.8))
        pts = wander(rng, p, (math.cos(a), 0.2, -0.35), rng.uniform(1.2, 2.2), 3, 0.3)
        k.limb(pts, [0.06, 0.045, 0.03, 0.012], sides=4)
        for q in pts[1:]:
            leaf(k, q, rng.uniform(0.25, 0.4), rng)


# ---------------------------------------------------------------- hanging vines (pivot at the top)
def vines(k, seed, n=6, spread=2.4, lo=1.8, hi=4.6):
    rng = random.Random(seed)
    for i in range(n):
        x = rng.uniform(-spread / 2, spread / 2)
        y = rng.uniform(-0.35, 0.35)
        length = rng.uniform(lo, hi)
        pts = wander(rng, (x, y, 0.3), (0, 0, -1), length, 6, 0.16, pull=(0, 0, -0.5))
        k.limb(pts, [0.035, 0.03, 0.028, 0.024, 0.02, 0.016, 0.008], sides=3)
        for j, q in enumerate(pts[1:]):
            if rng.random() < 0.75:
                leaf(k, q + V((rng.uniform(-0.1, 0.1), 0, 0)), rng.uniform(0.16, 0.3), rng)
        if rng.random() < 0.5:                             # a tuft of moss at the end
            spike(k, pts[-1], pts[-1] + V((0, 0, -rng.uniform(0.3, 0.6))), 0.07, sides=4)
    k.limb([V((-spread / 2 - 0.3, 0, 0.3)), V((0, 0, 0.42)), V((spread / 2 + 0.3, 0, 0.3))], [0.07, 0.09, 0.07], sides=4)


# ---------------------------------------------------------------- fern: thin arched ribs with leaflets (no flat boards:
# a flat frond catches the moonlight and reads as a pale plank near the camera)
def fern(k, seed, fronds=9, size=0.9):
    rng = random.Random(seed)
    for i in range(fronds):
        a = i / fronds * 6.283 + rng.uniform(-0.3, 0.3)
        d = V((math.cos(a), math.sin(a), 0))
        side = V((-d.y, d.x, 0))
        ln = size * rng.uniform(0.7, 1.15)
        rise = rng.uniform(1.5, 2.1)
        pts = []
        for s_ in range(6):                                # rib: rises steeply, then droops at the tip
            t = s_ / 5
            pts.append(d * (ln * t) + V((0, 0, ln * (rise * t - (rise - 0.25) * t * t))))
        k.limb(pts, [0.02, 0.018, 0.015, 0.012, 0.008, 0.003], sides=3, cap=False)
        for s_ in range(1, 6):                             # leaflets: pairs of thin spikes, shorter toward the tip
            t = s_ / 5
            w = ln * 0.24 * (1.0 - 0.8 * t) + 0.02
            for sg in (-1, 1):
                tip = pts[s_] + side * (sg * w) + d * (w * 0.5) + V((0, 0, -w * 0.25))
                spike(k, pts[s_], tip, 0.016, sides=3)


# ---------------------------------------------------------------- grass tuft: many thin tapered blades from one clump
def grass(k, seed, blades=30, h=0.55):
    rng = random.Random(seed)
    for i in range(blades):
        r = rng.uniform(0, 0.16)
        a = rng.uniform(0, 6.283)
        x, y = math.cos(a) * r, math.sin(a) * r
        hh = h * rng.uniform(0.45, 1.25)
        lean = rng.uniform(0.05, 0.4) * hh                 # blades fan outward from the middle of the clump
        la = a + rng.uniform(-0.6, 0.6)
        top = V((x + math.cos(la) * lean, y + math.sin(la) * lean, hh))
        mid = V((x + math.cos(la) * lean * 0.3, y + math.sin(la) * lean * 0.3, hh * 0.55))
        k.limb([V((x, y, -0.04)), mid, top], [0.011, 0.008, 0.0015], sides=3, cap=False)


# ---------------------------------------------------------------- mangrove roots: arches standing in the water
def roots(k, seed):
    rng = random.Random(seed)
    k.limb([V((0, 0, 1.0)), V((0.05, 0, 1.9)), V((-0.05, 0.05, 2.7))], [0.3, 0.24, 0.16], sides=6)   # the stub they hold up
    for i in range(7):
        a = i / 7 * 6.283 + rng.uniform(-0.3, 0.3)
        r = rng.uniform(0.9, 1.9)
        top = V((0, 0, rng.uniform(1.0, 1.7)))
        knee = V((math.cos(a) * r * 0.55, math.sin(a) * r * 0.55, top.z + rng.uniform(-0.1, 0.35)))
        foot = V((math.cos(a) * r, math.sin(a) * r, -0.7))
        k.limb([top, knee, knee.lerp(foot, 0.55) + V((0, 0, 0.15)), foot], [0.11, 0.09, 0.07, 0.05], sides=4,
               twist=rng.uniform(0, 1))
        if rng.random() < 0.5:                             # a thin side root
            f2 = V((foot.x * 1.25 + rng.uniform(-0.3, 0.3), foot.y * 1.25, -0.7))
            k.limb([knee, knee.lerp(f2, 0.6) + V((0, 0, 0.1)), f2], [0.05, 0.04, 0.03], sides=3)


# ---------------------------------------------------------------- lily pads on the water (z = water surface)
def lily_pads(k, seed):
    rng = random.Random(seed)
    for i in range(8):
        x, y = rng.uniform(-1.3, 1.3), rng.uniform(-0.8, 0.8)
        r = rng.uniform(0.16, 0.42)
        cyl(k, (x, y, 0.0), (x, y, 0.015), r, sides=7)
    x, y = rng.uniform(-0.6, 0.6), rng.uniform(-0.4, 0.4)   # one pale flower
    for j in range(5):
        a = j / 5 * 6.283
        spike(k, (x + math.cos(a) * 0.04, y + math.sin(a) * 0.04, 0.02),
              (x + math.cos(a) * 0.13, y + math.sin(a) * 0.13, 0.13), 0.045, sides=3, slot=LIGHT)


# ---------------------------------------------------------------- a perched crow (faces +X)
def crow(k):
    k.blob((0, 0, 0.16), (0.15, 0.08, 0.1), subdiv=1, jitter=0.08, seed=4)
    k.blob((0.13, 0, 0.27), (0.065, 0.055, 0.06), subdiv=1, jitter=0.05, seed=5)
    spike(k, (0.17, 0, 0.27), (0.3, 0, 0.24), 0.028, sides=3)                      # beak
    k.limb([V((-0.1, 0, 0.15)), V((-0.34, 0, 0.04))], [0.06, 0.03], sides=3)      # tail
    for s in (-1, 1):
        k.box((-0.02, s * 0.075, 0.17), (0.24, 0.02, 0.1), rot=(0, 0.25, s * 0.08))  # folded wing
        k.limb([V((0.02, s * 0.03, 0.08)), V((0.03, s * 0.03, 0.0))], [0.012, 0.01], sides=3, cap=False)


# ---------------------------------------------------------------- bough: a big crooked branch (pivot at the trunk end)
def bough(k, seed, length=7.0, bird=False):
    rng = random.Random(seed)
    pts = wander(rng, (0, 0, 0), (1, 0, 0.12), length, 6, 0.14, pull=(0, 0, 0.03))
    k.limb(pts, [0.3, 0.26, 0.21, 0.16, 0.11, 0.07, 0.025], sides=6, twist=0.3)
    if bird:                                               # a crow sitting on it, looking along the branch
        q = pts[3].lerp(pts[4], 0.4)
        sub(k, crow, M((q.x, q.y, q.z + 0.12), (0, 0, 180 if seed % 2 else 0)))
    for i in (2, 3, 4, 5):
        for _ in range(rng.randint(1, 2)):
            d = V((rng.uniform(0.2, 1.0), rng.uniform(-0.5, 0.5), rng.uniform(-0.2, 0.9)))
            tw = wander(rng, pts[i], d, rng.uniform(0.9, 2.2), 3, 0.3)
            k.limb(tw, [0.07, 0.05, 0.03, 0.01], sides=4)
            if rng.random() < 0.6:
                for q in tw[2:]:
                    leaf(k, q, rng.uniform(0.2, 0.35), rng)
    for i in (2, 3, 4):                                    # hanging moss
        if rng.random() < 0.8:
            q = pts[i].lerp(pts[i + 1], rng.random())
            for _ in range(rng.randint(2, 4)):
                o = V((rng.uniform(-0.25, 0.25), 0, -0.12))
                spike(k, q + o, q + o + V((rng.uniform(-0.08, 0.08), 0, -rng.uniform(0.5, 1.5))), 0.05, sides=3)


# ---------------------------------------------------------------- far tree line: a strip of pointed pines
# (round blob crowns read as piles of rock at this distance; stacked cones read as trees at any size)
def pine(k, rng, x, y, h):
    r = h * rng.uniform(0.16, 0.22)
    k.limb([V((x, y, -1)), V((x, y, h * 0.35))], [h * 0.035, h * 0.03], sides=4, cap=False)
    tiers = rng.randint(3, 4)
    z = h * 0.22
    for i in range(tiers):
        t = i / tiers
        tr = r * (1.0 - 0.62 * t)
        top = z + (h - z) * (0.5 if i < tiers - 1 else 1.0)
        lean = rng.uniform(-0.03, 0.03) * h
        k.limb([V((x, y, z)), V((x + lean, y, top))], [tr, 0.02], sides=5, cap=False, twist=rng.uniform(0, 1.2))
        z += (h - z) * 0.3


def tree_line(k, seed, w=40.0):
    rng = random.Random(seed)
    x = -w / 2
    while x < w / 2:
        pine(k, rng, x, rng.uniform(-1.5, 1.5), rng.uniform(8, 17))
        if rng.random() < 0.35:                            # a young one in front
            pine(k, rng, x + rng.uniform(0.8, 1.6), -2.5, rng.uniform(4, 7))
        if rng.random() < 0.12:                            # a dead bare trunk among them
            k.limb([V((x + 1.2, 1, -1)), V((x + 1.4, 1, rng.uniform(7, 12)))], [0.25, 0.04], sides=4)
        x += rng.uniform(1.5, 3.4)


# ---------------------------------------------------------------- mountain range (very far): overlapping faceted peaks
def ridge(k, seed, w=420.0, hmax=120.0):
    rng = random.Random(seed)
    x = -w / 2
    while x < w / 2:
        h = hmax * rng.uniform(0.35, 1.0)
        br = h * rng.uniform(0.75, 1.25)
        px, py = x + rng.uniform(-10, 10), rng.uniform(-25, 25)
        ring = []
        n = 6
        for i in range(n):
            a = i / n * 6.283 + rng.uniform(-0.3, 0.3)
            rr = br * rng.uniform(0.75, 1.2)
            ring.append(k.bm.verts.new((px + math.cos(a) * rr, py + math.sin(a) * rr * 0.5, -8)))
        mid = []
        for i in range(n):                                  # a shoulder ring: breaks the cone into crags
            a = i / n * 6.283 + rng.uniform(-0.35, 0.35)
            rr = br * rng.uniform(0.3, 0.55)
            mid.append(k.bm.verts.new((px + math.cos(a) * rr, py + math.sin(a) * rr * 0.5, h * rng.uniform(0.45, 0.7))))
        tip = k.bm.verts.new((px + rng.uniform(-0.1, 0.1) * br, py, h))
        for i in range(n):
            j = (i + 1) % n
            k.bm.faces.new((ring[i], ring[j], mid[j], mid[i])).material_index = DARK
            k.bm.faces.new((mid[i], mid[j], tip)).material_index = DARK
        x += br * rng.uniform(0.55, 1.0)


# ---------------------------------------------------------------- bare swamp tree: thick leaning trunk, forked branches
def twig(k, rng, p, d, length, r, depth):
    pts = wander(rng, p, d, length, 3, 0.22, pull=(0, 0, 0.06))
    k.limb(pts, [r, r * 0.75, r * 0.5, max(0.012, r * 0.18)], sides=5 if r > 0.12 else 4, twist=rng.uniform(0, 1))
    if depth > 0:
        for i in (1, 2, 3):
            if rng.random() < 0.75:
                side = rng.choice((-1, 1))
                nd = V(d).normalized() + V((side * rng.uniform(0.5, 1.1), rng.uniform(-0.35, 0.35), rng.uniform(0.1, 0.8)))
                twig(k, rng, pts[i], nd, length * rng.uniform(0.45, 0.7), r * (0.55 if i < 3 else 0.4), depth - 1)


def bare_tree(k, seed, h=16.0, base=0.75, lean=0.18):
    rng = random.Random(seed)
    lx = rng.choice((-1, 1)) * lean
    pts = [V((0, 0, -1.5))]
    n = 7
    for i in range(1, n + 1):
        t = i / n
        pts.append(V((lx * h * t * t + rng.uniform(-0.12, 0.12), rng.uniform(-0.1, 0.1), -1.5 + (h + 1.5) * t)))
    radii = [base * 1.45, base * 1.05] + [base * (1.0 - 0.8 * (i / n)) for i in range(2, n + 1)]
    k.limb(pts, radii, sides=7, twist=0.4)
    for i in range(5):                                      # root flare
        a = i / 5 * 6.283 + rng.uniform(-0.4, 0.4)
        k.limb([V((math.cos(a) * base * 0.6, math.sin(a) * base * 0.6, 0.9)),
                V((math.cos(a) * base * 1.5, math.sin(a) * base * 1.5, -0.2)),
                V((math.cos(a) * base * 2.3, math.sin(a) * base * 2.3, -1.2))], [base * 0.4, base * 0.28, base * 0.12], sides=4)
    for i in range(3, n + 1):                               # big limbs from the upper trunk
        for _ in range(rng.randint(1, 2)):
            side = rng.choice((-1, 1))
            d = V((side * rng.uniform(0.7, 1.2), rng.uniform(-0.5, 0.5), rng.uniform(0.25, 0.9)))
            twig(k, rng, pts[i], d, h * rng.uniform(0.22, 0.4), radii[i] * 0.55, 2)
    twig(k, rng, pts[-1], V((lx * 2, 0, 1)), h * 0.2, radii[-1], 1)      # the broken top


# ---------------------------------------------------------------- foreground blades: broad dark leaves near the camera
def blades(k, seed, n=9, h=0.8):
    """Curved, pointed leaves fanning out of one clump (flat ribbons facing the camera)."""
    rng = random.Random(seed)
    for i in range(n):
        x = rng.uniform(-0.35, 0.35)
        hh = h * rng.uniform(0.5, 1.15)
        bend = rng.uniform(-1.0, 1.0) * hh * 0.9
        w = rng.uniform(0.06, 0.1)
        prev = None
        segs = 7
        for j in range(segs + 1):
            t = j / segs
            pnt = V((x + bend * t * t, 0, -0.3 + (hh + 0.3) * (t - 0.18 * t * t * abs(bend) / max(hh, 0.01))))
            ww = w * (1.0 - t) ** 0.8 * (0.55 + 1.6 * t * (1 - t)) + 0.004     # widest a third of the way up, sharp tip
            a_, b_ = k.bm.verts.new(pnt + V((-ww, 0, 0))), k.bm.verts.new(pnt + V((ww, 0, 0)))
            if prev:
                k.bm.faces.new((prev[0], prev[1], b_, a_)).material_index = DARK
            prev = (a_, b_)


# ---------------------------------------------------------------- a half-sunk rowboat
def boat(k):
    hull = [(-1.7, 0.42), (-1.45, 0.0), (1.3, 0.0), (1.9, 0.5), (1.75, 0.5), (1.25, 0.1), (-1.4, 0.1), (-1.6, 0.42)]
    for y0, y1 in ((-0.62, -0.55), (0.55, 0.62)):
        tmp = bmesh.new()
        a = [tmp.verts.new((x, y0, z)) for x, z in hull]
        b = [tmp.verts.new((x, y1, z)) for x, z in hull]
        n = len(hull)
        caps = [tmp.faces.new(a), tmp.faces.new(list(reversed(b)))]
        for i in range(n):
            tmp.faces.new((a[i], b[i], b[(i + 1) % n], a[(i + 1) % n]))
        bmesh.ops.triangulate(tmp, faces=caps, ngon_method="EAR_CLIP")
        k.merge(tmp, DARK)
    k.box((-0.05, 0, 0.03), (2.9, 1.15, 0.06))                                      # bottom
    k.box((-1.55, 0, 0.22), (0.08, 1.15, 0.42), rot=(0, R(-18), 0))                # stern board
    for x in (-0.7, 0.35):
        k.box((x, 0, 0.3), (0.26, 1.12, 0.04))                                      # benches
    k.limb([V((1.5, 0, 0.28)), V((1.95, 0, 0.55))], [0.09, 0.05], sides=4)         # bow post
    bar(k, (-0.4, 0.5, 0.42), (1.3, 1.25, 0.2), 0.05)                              # an oar left hanging over the side
    k.box((1.42, 1.32, 0.18), (0.42, 0.16, 0.02), rot=(0, 0.15, 0.5))


for i, s in enumerate((3, 11, 27)):
    k = Kit(); canopy(k, s, w=(9.0, 7.0, 11.0)[i]); done(k, "SM_AT_Canopy_" + "ABC"[i])
for i, (s, n, sp, lo, hi) in enumerate(((5, 6, 2.4, 1.8, 4.6), (9, 4, 1.6, 2.6, 5.6), (14, 8, 3.4, 1.0, 2.6))):
    k = Kit(); vines(k, s, n, sp, lo, hi); done(k, "SM_AT_Vines_" + "ABC"[i])
for i, s in enumerate((2, 8)):
    k = Kit(); fern(k, s, 9 + i * 2, 0.9 + i * 0.25); done(k, "SM_AT_Fern_" + "AB"[i])
for i, s in enumerate((1, 6)):
    k = Kit(); grass(k, s, 30 + i * 14, 0.5 + i * 0.25); done(k, "SM_AT_Grass_" + "AB"[i])
for i, s in enumerate((4, 12)):
    k = Kit(); roots(k, s); done(k, "SM_AT_Roots_" + "AB"[i])
for i, s in enumerate((7, 15)):
    k = Kit(); lily_pads(k, s); done(k, "SM_AT_LilyPads_" + "AB"[i])
for i, s in enumerate((3, 10)):
    k = Kit(); bough(k, s, 7.0 + i * 2.0); done(k, "SM_AT_Bough_" + "AB"[i])
k = Kit(); bough(k, 3, 7.0, bird=True); done(k, "SM_AT_Bough_Crow")
for i, s in enumerate((2, 9, 21)):
    k = Kit(); tree_line(k, s); done(k, "SM_AT_TreeLine_" + "ABC"[i])
for i, s in enumerate((5, 13)):
    k = Kit(); ridge(k, s, hmax=(120.0, 190.0)[i]); done(k, "SM_AT_Ridge_" + "AB"[i])
for i, (sd, h, b, ln) in enumerate(((3, 17.0, 0.8, 0.2), (8, 14.0, 0.6, 0.12), (15, 19.0, 0.95, 0.26))):
    k = Kit(); bare_tree(k, sd, h, b, ln); done(k, "SM_AT_BareTree_" + "ABC"[i])
for i, sd in enumerate((2, 9)):
    k = Kit(); blades(k, sd, 9 + i * 4, 0.8 + i * 0.2); done(k, "SM_AT_Blades_" + "AB"[i])
k = Kit(); crow(k); done(k, "SM_AT_Crow")
k = Kit(); boat(k); done(k, "SM_AT_Boat")
print("ATMO_DONE", N[0])
