"""Painted silhouette layers for chapter 1's depth (in the spirit of layered 2.5D forests): shapes in the alpha channel,
brightness in RGB (lighter low down = mist rising from the swamp). All tile left/right seamlessly when a copy is mirrored
next to the original. Writes Saved/DepthTex/T_DL_<name>.png; imported and placed by Tools/forest_depth.py.
  Trees     near back layer: big mossy trunks, buttress roots, canopy masses, hanging moss
  Hills     middle layer: rolling hills / rock shelves with tree crowns on top
  Peaks     far layer: jagged mountains
  FGPlants  foreground: ferns, grass blades and broad leaves rising from the bottom edge
  FGHang    foreground: leaves and vines hanging from the top edge
Run: <uemcp venv python> Tools/make_depth_textures.py"""
import math
import os
import random
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "Saved", "DepthTex")
os.makedirs(OUT, exist_ok=True)
SS = 2


def canvas(w, h):
    return Image.new("L", (w * SS, h * SS), 0)


def capsule(d, a, b, w1, w2=None):
    w2 = w1 if w2 is None else w2
    (ax, ay), (bx, by) = a, b
    dx, dy = bx - ax, by - ay
    ln = math.hypot(dx, dy) or 1e-6
    nx, ny = -dy / ln, dx / ln
    P = lambda pts: [(x * SS, y * SS) for x, y in pts]
    d.polygon(P([(ax + nx * w1 / 2, ay + ny * w1 / 2), (bx + nx * w2 / 2, by + ny * w2 / 2), (bx - nx * w2 / 2, by - ny * w2 / 2), (ax - nx * w1 / 2, ay - ny * w1 / 2)]), fill=255)
    d.ellipse(((ax - w1 / 2) * SS, (ay - w1 / 2) * SS, (ax + w1 / 2) * SS, (ay + w1 / 2) * SS), fill=255)
    d.ellipse(((bx - w2 / 2) * SS, (by - w2 / 2) * SS, (bx + w2 / 2) * SS, (by + w2 / 2) * SS), fill=255)


def leaf(d, x, y, ang, ln, wd, droop=0.25):
    """A pointed leaf from (x, y) at ang (radians, 0 = right, pi/2 = down), bending down toward its tip."""
    pts_l, pts_r = [], []
    for k in range(7):
        t = k / 6
        a = ang + droop * t * (1 if math.cos(ang) >= 0 else -1)
        cx, cy = x + math.cos(a) * ln * t, y + math.sin(a) * ln * t + droop * ln * 0.3 * t * t
        w = wd * math.sin(math.pi * min(1.0, t * 1.15)) * 0.5
        nx, ny = -math.sin(a), math.cos(a)
        pts_l.append(((cx + nx * w) * SS, (cy + ny * w) * SS))
        pts_r.append(((cx - nx * w) * SS, (cy - ny * w) * SS))
    d.polygon(pts_l + pts_r[::-1], fill=255)


def blob(d, cx, cy, rx, ry, rng, n=9):
    """A foliage mass: a solid core of leaf clumps, then leaves fanning out of its edge (drooping a little)."""
    for _ in range(n * 2):
        a = rng.uniform(0, 2 * math.pi)
        rr = rng.uniform(0, 1) ** 0.7
        x, y = cx + math.cos(a) * rx * rr * 0.55, cy + math.sin(a) * ry * rr * 0.5
        r = rng.uniform(0.18, 0.32) * (rx + ry) * 0.5
        d.ellipse(((x - r) * SS, (y - r * 0.8) * SS, (x + r) * SS, (y + r * 0.8) * SS), fill=255)
    for _ in range(n * 5):
        a = rng.uniform(-math.pi * 0.95, math.pi * 0.95) + math.pi / 2 * 0          # all round, more of them low down
        if rng.random() < 0.4:
            a = rng.uniform(0.2, math.pi - 0.2)                                       # extra leaves hanging below
        x, y = cx + math.cos(a) * rx * 0.55, cy + math.sin(a) * ry * 0.5
        leaf(d, x, y, a, rng.uniform(0.35, 0.6) * (rx + ry) * 0.5, rng.uniform(0.1, 0.16) * (rx + ry) * 0.5, rng.uniform(0.1, 0.45))


def moss(d, x, y, ln, wd, rng):
    """A ragged beard of moss hanging from (x, y): a chain of uneven lumps, thinning toward the bottom."""
    k = 0.0
    while k < ln:
        t = k / ln
        w = wd * (1 - t * 0.75) * rng.uniform(0.7, 1.2)
        xx = x + math.sin(k * 0.05 + x) * wd * 0.4
        d.ellipse(((xx - w) * SS, (y + k - w * 1.3) * SS, (xx + w) * SS, (y + k + w * 1.3) * SS), fill=255)
        k += w * 1.2


def poly(d, pts):
    d.polygon([(x * SS, y * SS) for x, y in pts], fill=255)


def wrap(w, fn):
    """Draw fn(dx) three times so shapes that cross an edge come back on the other side (seamless tiling)."""
    for dx in (-w, 0, w):
        fn(dx)


def save(name, mask, w, h, grad=(0.55, 1.0), soften=0.6):
    m = mask.resize((w, h), Image.LANCZOS)
    if soften:
        m = m.filter(ImageFilter.GaussianBlur(soften))
    # brightness: darker at the top, lighter at the bottom (mist), as a vertical gradient
    g = Image.new("L", (1, h))
    for y in range(h):
        t = y / (h - 1)
        g.putpixel((0, y), int(255 * (grad[0] + (grad[1] - grad[0]) * t ** 1.6)))
    g = g.resize((w, h))
    img = Image.merge("RGBA", (g, g, g, m))
    img.save(os.path.join(OUT, "T_DL_%s.png" % name))
    print("TEX", name, w, h)


def trees(w=2048, h=1024, seed=1):
    rng = random.Random(seed)
    m = canvas(w, h)
    d = ImageDraw.Draw(m)
    xs = []
    x = rng.uniform(0, 120)
    while x < w:
        xs.append((x, rng.uniform(46, 110), rng.random()))
        x += rng.uniform(200, 420)

    def draw(dx):
        r2 = random.Random(seed + 7)
        for x, tw, k in xs:
            x += dx
            lean = r2.uniform(-40, 40)
            top = (x + lean, r2.uniform(-60, 120))
            capsule(d, (x, h + 20), top, tw, tw * 0.55)
            # buttress roots
            for s in (-1, 1):
                capsule(d, (x + s * tw * 0.4, h - r2.uniform(80, 150)), (x + s * tw * r2.uniform(1.3, 2.0), h + 10), tw * 0.35, tw * 0.2)
            # branches with leaf masses
            for b in range(r2.randint(2, 4)):
                by = r2.uniform(80, h * 0.55)
                bx = x + lean * (1 - by / h)
                s = r2.choice((-1, 1))
                ln = r2.uniform(120, 260)
                end = (bx + s * ln, by - r2.uniform(20, 90))
                capsule(d, (bx, by), end, tw * 0.28, tw * 0.1)
                blob(d, end[0], end[1], r2.uniform(90, 170), r2.uniform(50, 90), r2, 8)
            # hanging moss strands
            for _ in range(r2.randint(3, 7)):
                mx = x + r2.uniform(-180, 180)
                my = r2.uniform(60, h * 0.45)
                ln = r2.uniform(70, 220)
                moss(d, mx, my, ln, r2.uniform(6, 13), r2)
        # the canopy: a ragged band across the top
        for i in range(int(w / 70) + 4):
            blob(d, i * 70 + dx + r2.uniform(-20, 20), r2.uniform(-10, 60), r2.uniform(90, 160), r2.uniform(60, 110), r2, 5)
        # undergrowth: shrubs and ferns along the bottom
        for i in range(int(w / 60) + 4):
            blob(d, i * 60 + dx, h - r2.uniform(20, 70), r2.uniform(50, 110), r2.uniform(40, 80), r2, 4)
    wrap(w, draw)
    save("Trees", m, w, h, (0.45, 1.0))


def hills(w=2048, h=1024, seed=2):
    rng = random.Random(seed)
    m = canvas(w, h)
    d = ImageDraw.Draw(m)
    # the ground line: smooth noise that tiles (sum of whole-period sines)
    ph = [rng.uniform(0, 6.28) for _ in range(4)]

    def ground(x):
        t = x / w * 2 * math.pi
        return h * 0.62 - 90 * math.sin(t + ph[0]) - 50 * math.sin(2 * t + ph[1]) - 30 * math.sin(5 * t + ph[2]) - 14 * math.sin(11 * t + ph[3])

    poly(d, [(0, h + 5)] + [(x, ground(x)) for x in range(0, w + 1, 8)] + [(w, h + 5)])
    crowns = [(rng.uniform(0, w), rng.uniform(40, 120)) for _ in range(46)]

    def draw(dx):
        r2 = random.Random(seed + 3)
        for x, r in crowns:
            gy = ground(x % w)
            capsule(d, (x + dx, gy + 10), (x + dx, gy - r * 1.2), r * 0.18, r * 0.1)
            blob(d, x + dx, gy - r * 1.3, r, r * 0.8, r2, 7)
        # rock shelves sticking out of the hillside
        for i in range(7):
            x = (i + 0.5) * w / 7 + dx
            gy = ground((x - dx) % w)
            poly(d, [(x - 120, gy + 40), (x - 90, gy - 70), (x + 40, gy - 110), (x + 140, gy - 40), (x + 150, gy + 50)])
    wrap(w, draw)
    save("Hills", m, w, h, (0.5, 1.0))


def peaks(w=2048, h=1024, seed=3):
    rng = random.Random(seed)
    m = canvas(w, h)
    d = ImageDraw.Draw(m)
    pts = [(0, h + 5)]
    n = 14
    tops = [(i * w / n + rng.uniform(-30, 30), rng.uniform(h * 0.12, h * 0.5)) for i in range(n)]
    tops.append((w, tops[0][1]))
    tops[0] = (0, tops[0][1])
    for i in range(n):
        (x0, y0), (x1, y1) = tops[i], tops[i + 1]
        pts.append((x0, y0))
        for k in range(1, 6):
            t = k / 6
            valley = max(y0, y1) + rng.uniform(80, 260) * math.sin(t * math.pi)
            pts.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + (valley - max(y0, y1)) * 0.9 + rng.uniform(-25, 25)))
    pts += [(w, tops[-1][1]), (w, h + 5)]
    poly(d, pts)
    save("Peaks", m, w, h, (0.6, 1.0), soften=1.0)


def fg_plants(w=2048, h=512, seed=4):
    m = canvas(w, h)
    d = ImageDraw.Draw(m)

    def draw(dx):
        r2 = random.Random(seed)
        x = 0
        while x < w:
            kind = r2.random()
            bx = x + dx
            if kind < 0.45:                                       # a fern: arching fronds
                for _ in range(r2.randint(5, 9)):
                    a = math.radians(r2.uniform(-70, 70))
                    ln = r2.uniform(180, 420)
                    pts = []
                    for k in range(8):
                        t = k / 7
                        pts.append((bx + math.sin(a) * ln * t + math.sin(a) * ln * 0.25 * t * t, h - math.cos(a) * ln * t + ln * 0.35 * t * t))
                    for p0, p1 in zip(pts, pts[1:]):
                        capsule(d, p0, p1, 26, 18)
                    for k in range(1, 7):                          # leaflets along the frond
                        px, py = pts[k]
                        for s in (-1, 1):
                            capsule(d, (px, py), (px + s * 34 * math.cos(a), py + s * 34 * math.sin(a) - 12), 14, 3)
            elif kind < 0.8:                                      # grass blades
                for _ in range(r2.randint(8, 16)):
                    a = math.radians(r2.uniform(-30, 30))
                    ln = r2.uniform(150, 460)
                    tip = (bx + r2.uniform(-40, 40) + math.sin(a) * ln, h - math.cos(a) * ln)
                    capsule(d, (bx + r2.uniform(-30, 30), h + 10), tip, r2.uniform(10, 18), 1.5)
            else:                                                 # broad leaves
                for _ in range(r2.randint(4, 7)):
                    a = math.radians(r2.uniform(-150, -30))
                    ln = r2.uniform(200, 380)
                    leaf(d, bx + r2.uniform(-30, 30), h + 5, a, ln, ln * r2.uniform(0.16, 0.24), r2.uniform(0.3, 0.7))
            x += r2.uniform(90, 260)
        # a ragged ground line along the very bottom
        for i in range(int(w / 24) + 3):
            leaf(d, i * 24 + dx, h + 4, math.radians(r2.uniform(-140, -40)), r2.uniform(30, 90), r2.uniform(10, 22), 0.3)
    wrap(w, draw)
    save("FGPlants", m, w, h, (1.0, 1.0), soften=0.4)


def fg_hang(w=2048, h=512, seed=5):
    m = canvas(w, h)
    d = ImageDraw.Draw(m)

    def draw(dx):
        r2 = random.Random(seed)
        # a branch across the top with leaf clumps and vines
        for i in range(int(w / 80) + 3):
            blob(d, i * 80 + dx, r2.uniform(-20, 40), r2.uniform(80, 140), r2.uniform(50, 90), r2, 5)
        x = 0
        while x < w:
            bx = x + dx
            ln = r2.uniform(120, 440)
            sway = r2.uniform(-30, 30)
            pts = [(bx + sway * math.sin(k / 6 * math.pi) * (k / 6), k / 6 * ln) for k in range(7)]
            for p0, p1 in zip(pts, pts[1:]):
                capsule(d, p0, p1, 9, 7)
            for k in range(1, 7):                                  # leaves on the vine
                px, py = pts[k]
                sd = 1 if k % 2 else -1
                leaf(d, px, py, math.radians(90 - sd * r2.uniform(35, 70)), r2.uniform(36, 60), r2.uniform(16, 24), 0.4)
            x += r2.uniform(60, 200)
    wrap(w, draw)
    save("FGHang", m, w, h, (1.0, 1.0), soften=0.4)


def trunk(w=1024, h=2048, seed=6):
    """One huge old tree for the middle distance: a leaning trunk, buttress roots in the water, a bough with leaves
    and moss, vines hanging down."""
    r2 = random.Random(seed)
    m = canvas(w, h)
    d = ImageDraw.Draw(m)
    cx = w * 0.5
    pts = [(cx + 40 * math.sin(t * 2.2) + (t - 0.5) * 80, h - t * h * 0.95) for t in [k / 12 for k in range(13)]]
    for k, (p0, p1) in enumerate(zip(pts, pts[1:])):
        capsule(d, p0, p1, 210 - k * 9, 210 - (k + 1) * 9)
    for s in (-1, 1):                                             # buttress roots
        for j in range(3):
            capsule(d, (cx + s * 40, h - 300 - j * 80), (cx + s * r2.uniform(260, 470), h + 10), 70 - j * 14, 26)
    for by, s in ((h * 0.42, -1), (h * 0.3, 1), (h * 0.16, -1)):  # boughs with leaves, moss and vines
        b0 = (cx, by)
        b1 = (cx + s * r2.uniform(300, 440), by - r2.uniform(60, 160))
        capsule(d, b0, b1, 70, 26)
        blob(d, b1[0], b1[1], r2.uniform(150, 220), r2.uniform(90, 130), r2, 9)
        for _ in range(4):
            mx = r2.uniform(min(b0[0], b1[0]), max(b0[0], b1[0]))
            moss(d, mx, by - 10, r2.uniform(120, 300), r2.uniform(10, 18), r2)
    blob(d, cx, 40, 420, 170, r2, 14)
    save("Trunk", m, w, h, (0.6, 1.0))


def hide_grass(name, w=1024, h=1024, seed=7, n=150, cattails=6, spread=0.46):
    """A tall grass clump to hide in: dense blades from the base, a few cattail heads; tips lighter (RGB)."""
    r2 = random.Random(seed)
    m = canvas(w, h)
    d = ImageDraw.Draw(m)
    for i in range(n):
        bx = w * 0.5 + r2.gauss(0, w * spread * 0.45)
        bx = min(w - 20, max(20, bx))
        ln = h * r2.uniform(0.45, 0.97) * (1 - abs(bx - w / 2) / w * 0.9)
        lean = r2.uniform(-0.35, 0.35) + (bx - w / 2) / w * 0.6
        bend = r2.uniform(-0.25, 0.25)
        wd = r2.uniform(9, 20)
        pts = []
        for k in range(9):
            t = k / 8
            pts.append((bx + (lean * t + bend * t * t) * ln * 0.55, h + 4 - ln * t))
        for k, (p0, p1) in enumerate(zip(pts, pts[1:])):
            capsule(d, p0, p1, wd * (1 - k / 8 * 0.85), wd * (1 - (k + 1) / 8 * 0.85))
    for i in range(cattails):                                      # a few cattails: the swamp's own reeds
        bx = w * 0.5 + r2.uniform(-w * 0.32, w * 0.32)
        top = h * r2.uniform(0.04, 0.2)
        x2 = bx + r2.uniform(-60, 60)
        capsule(d, (bx, h), (x2, top), 9, 6)
        capsule(d, (x2, top + 30), (x2 + 2, top + 120), 26, 24)
        capsule(d, (x2 + 2, top + 30), (x2 + 2, top - 20), 4, 3)
    save(name, m, w, h, (1.0, 0.45), soften=0.4)                   # light at the top, dark at the base


hide_grass("HideGrass")
hide_grass("HideGrassThin", seed=8, n=55, cattails=3, spread=0.6)
trunk()
trees()
hills()
peaks()
fg_plants()
fg_hang()
print("DEPTH_TEX_DONE")
