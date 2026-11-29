"""THE LOST MAZE launch teaser: silhouette motion-comic pictures in the Hollowlight style (black shapes against
layered fog and light), telling the Lost Maze story: the camp, the glowing clouds, the Master of the Mountain, the
friend taken, the maze. Accent colours: campfire orange, the Master's amber visor, the maze's blue crystals.
Uses the drawing kit in make_intro_panels.py. Writes Saved/MazeTeaser/Raw/panel_NN.png (2400x1350).
Run: <uemcp venv python> Tools/make_maze_teaser_panels.py [n ...]"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_intro_panels as K                                     # noqa: E402
from make_intro_panels import Panel, W, H, INK, capsule, ell, poly, rect, add, mix, figure, ground  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
K.OUT = os.path.join(ROOT, "Saved", "MazeTeaser", "Raw")
os.makedirs(K.OUT, exist_ok=True)

FIRE = (255, 140, 50)
AMBER = (255, 176, 70)
CRYSTAL = (70, 170, 255)
GLOW = (70, 76, 92)

K.KINDS["leo"] = dict(head=0.078, leg=0.46, torso=0.30, ua=0.17, fa=0.16, limb=0.062, body=0.17, hair="spiky", jacket=True)
K.KINDS["mia"] = dict(head=0.076, leg=0.47, torso=0.30, ua=0.17, fa=0.16, limb=0.056, body=0.15, hair="bun", jacket=True)
K.KINDS["golem"] = dict(head=0.058, leg=0.42, torso=0.36, ua=0.20, fa=0.20, limb=0.115, body=0.34)


def backlight(pn, x, ground_y, h, pelvis=None):
    cy = (pelvis if pelvis is not None else ground_y - h * 0.45) - h * 0.15
    rx, ry = h * 0.45, h * 0.6
    pn.light(lambda d, s: d.ellipse(((x - rx) * s, (cy - ry) * s, (x + rx) * s, (cy + ry) * s), fill=GLOW), blur=h * 0.22)


def kid(pn, x, gy, h, who, f, pose=None, eyes=1, glow=True):
    if glow:
        backlight(pn, x, gy, h, (pose or {}).get("pelvis"))
    return figure(pn, x, gy, h, who, f, pose=pose, eyes=eyes)


def golem(pn, x, gy, h, f, pose=None, visor=True):
    """The Master of the Mountain: a giant of armoured stone, a crown of stone spikes, spiked shoulders, a glowing visor."""
    rng = random.Random(int(x + h))

    def extra(d, s, J):
        hd, hr, sh = J["head"], J["hr"], J["shoulder"]
        # the crown: a ring of jagged spikes
        for i in range(9):
            a = math.radians(-160 + i * 17.5)
            base = (hd[0] + math.cos(a) * hr * 0.8, hd[1] + math.sin(a) * hr * 0.6)
            ln = hr * rng.uniform(1.4, 2.6) * (1.25 if 3 <= i <= 5 else 1.0)
            tip = (base[0] + math.cos(a) * ln * 0.35, base[1] - ln)
            poly(d, s, [(base[0] - hr * 0.22, base[1]), tip, (base[0] + hr * 0.22, base[1])])
        ell(d, s, hd[0], hd[1], hr * 1.25, hr * 1.15)
        # spiked shoulder plates
        bw = K.KINDS["golem"]["body"] * h
        for side in (-1, 1):
            c = add(sh, (side * bw * 0.55, bw * 0.05))
            ell(d, s, c[0], c[1], bw * 0.36, bw * 0.26)
            for j in range(4):
                bx = c[0] + side * bw * (-0.15 + j * 0.12)
                ln = bw * rng.uniform(0.35, 0.7)
                poly(d, s, [(bx - bw * 0.06, c[1] - bw * 0.1), (bx + side * ln * 0.25, c[1] - bw * 0.1 - ln), (bx + bw * 0.06, c[1] - bw * 0.1)])
        # stone fists and slab feet
        for nm in ("armF", "armB"):
            hx, hy = J[nm][1]
            ell(d, s, hx, hy, bw * 0.12, bw * 0.12)
        # jagged plates down the body
        pel = J["pel"]
        for j in range(5):
            px = pel[0] + (j - 2) * bw * 0.22
            poly(d, s, [(px - bw * 0.1, pel[1] - bw * 0.1), (px, pel[1] + bw * rng.uniform(0.35, 0.55)), (px + bw * 0.1, pel[1] - bw * 0.1)])

    p = dict(pose or {})
    p["extra"] = extra
    J = figure(pn, x, gy, h, "golem", f, pose=p)
    if visor:
        hd, hr = J["head"], J["hr"]
        v0 = (hd[0] - f * hr * 0.15, hd[1] + hr * 0.05)
        v1 = (hd[0] + f * hr * 1.05, hd[1] + hr * 0.1)
        pn.light(lambda d, s: d.line((v0[0] * s, v0[1] * s, v1[0] * s, v1[1] * s), fill=AMBER, width=max(2, int(hr * 0.28 * s))), blur=hr * 0.15)
        pn.light(lambda d, s: d.line((v0[0] * s, v0[1] * s, v1[0] * s, v1[1] * s), fill=mix((0, 0, 0), AMBER, 0.6), width=max(2, int(hr * 0.9 * s))), blur=hr * 0.9)
        # the hole in his chest glows faintly
        c = add(J["neck"], (f * h * 0.03, h * 0.1))
        pn.light(lambda d, s: d.ellipse(((c[0] - h * 0.035) * s, (c[1] - h * 0.035) * s, (c[0] + h * 0.035) * s, (c[1] + h * 0.035) * s), outline=AMBER, width=max(1, int(h * 0.01 * s))), blur=h * 0.008)
    return J


def mountains(pn, color, base, peaks, seed, jag=40):
    """A mountain range silhouette: peaks = [(x, height), ...]."""
    rng = random.Random(seed)

    def f(d, s):
        pts = [(-50, H + 10), (-50, base)]
        xs = sorted(peaks)
        for i, (px, ph) in enumerate(xs):
            prev = xs[i - 1][0] if i else -50
            mid = (prev + px) / 2
            pts.append((mid, base - ph * rng.uniform(0.25, 0.45)))
            for t in (0.35, 0.7):
                qx = mid + (px - mid) * t
                pts.append((qx, base - ph * (0.35 + 0.6 * t) + rng.uniform(-jag, jag)))
            pts.append((px, base - ph))
        pts += [(W + 50, base - xs[-1][1] * 0.3), (W + 50, H + 10)]
        poly(d, s, pts)
    pn.layer(color, f)


def stars(pn, n, y1, seed=5):
    rng = random.Random(seed)

    def f(d, s):
        for _ in range(n):
            x, y, r = rng.uniform(0, W), rng.uniform(0, y1), rng.uniform(1.2, 3.2)
            d.ellipse(((x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s), fill=int(rng.uniform(60, 200)))
    pn.tint((230, 235, 255), f)


def fire(pn, x, y, sc=1.0, sparks=40):
    pn.light(lambda d, s: d.ellipse(((x - 420 * sc) * s, (y - 300 * sc) * s, (x + 420 * sc) * s, (y + 120 * sc) * s), fill=(90, 40, 12)), blur=160 * sc)
    rng = random.Random(int(x))

    def flames(d, s):
        for i in range(7):
            fx = x + (i - 3) * 14 * sc
            ht = rng.uniform(60, 120) * sc * (1.3 - abs(i - 3) * 0.15)
            poly(d, s, [(fx - 18 * sc, y), (fx + rng.uniform(-14, 14) * sc, y - ht), (fx + 18 * sc, y)])
    pn.layer(FIRE, flames)
    pn.layer((255, 220, 140), lambda d, s: poly(d, s, [(x - 22 * sc, y), (x, y - 70 * sc), (x + 22 * sc, y)]))
    pn.light(lambda d, s: d.ellipse(((x - 70 * sc) * s, (y - 110 * sc) * s, (x + 70 * sc) * s, (y + 10 * sc) * s), fill=(120, 60, 20)), blur=30 * sc)

    def sp(d, s):
        for _ in range(sparks):
            sx, sy = x + rng.uniform(-120, 160) * sc, y - rng.uniform(80, 600) * sc
            r = rng.uniform(1.5, 3.5) * sc
            d.ellipse(((sx - r) * s, (sy - r) * s, (sx + r) * s, (sy + r) * s), fill=(255, 170, 70))
    pn.light(sp, blur=2)
    pn.layer(INK, lambda d, s: [capsule(d, s, (x - 70 * sc, y + 4 * sc), (x + 70 * sc, y - 6 * sc), 16 * sc), capsule(d, s, (x - 60 * sc, y - 8 * sc), (x + 66 * sc, y + 6 * sc), 14 * sc)])


def tent(pn, x, y, sc, lit=True):
    pn.layer(INK, lambda d, s: (poly(d, s, [(x - 160 * sc, y), (x, y - 170 * sc), (x + 160 * sc, y)]),
                                capsule(d, s, (x, y - 170 * sc), (x + 10 * sc, y - 210 * sc), 6 * sc)))
    if lit:
        pn.layer((150, 80, 30), lambda d, s: poly(d, s, [(x - 30 * sc, y), (x, y - 120 * sc), (x + 30 * sc, y)]))


def glow_clouds(pn, cx, cy, wid, color, seed, alpha=255):
    rng = random.Random(seed)
    blobs = [(cx + rng.uniform(-wid, wid), cy + rng.uniform(-wid * 0.12, wid * 0.12), rng.uniform(wid * 0.18, wid * 0.4)) for _ in range(16)]
    pn.light(lambda d, s: [d.ellipse(((bx - r) * s, (by - r * 0.45) * s, (bx + r) * s, (by + r * 0.45) * s), fill=mix((0, 0, 0), color, 0.35)) for bx, by, r in blobs], blur=wid * 0.12)
    pn.light(lambda d, s: d.ellipse(((cx - wid * 0.5) * s, (cy - wid * 0.12) * s, (cx + wid * 0.5) * s, (cy + wid * 0.14) * s), fill=color), blur=wid * 0.18)


def maze_wall(pn, color, x0, x1, top, bottom, seed, glyphs=None):
    rng = random.Random(seed)

    def f(d, s):
        rect(d, s, x0, top, x1, bottom)
        x = x0
        while x < x1:                                             # broken battlements
            w = rng.uniform(40, 110)
            rect(d, s, x, top - rng.uniform(0, 50), x + w * 0.7, top + 5)
            x += w
    pn.layer(color, f)
    if glyphs:
        def g(d, s):
            for _ in range(int((x1 - x0) / 90)):
                gx, gy = rng.uniform(x0 + 20, x1 - 40), rng.uniform(top + 60, bottom - 80)
                d.rectangle((gx * s, gy * s, (gx + 22) * s, (gy + 4) * s), fill=glyphs)
                d.rectangle((gx * s, gy * s, (gx + 4) * s, (gy + 26) * s), fill=glyphs)
        pn.light(g, blur=2)


def crystal(pn, x, y, sz):
    pn.layer((150, 215, 255), lambda d, s: poly(d, s, [(x - sz * 0.25, y), (x - sz * 0.1, y - sz), (x + sz * 0.05, y - sz * 1.2), (x + sz * 0.25, y)]))
    pn.light(lambda d, s: d.ellipse(((x - sz * 2) * s, (y - sz * 2) * s, (x + sz * 2) * s, (y + sz * 0.6) * s), fill=mix((0, 0, 0), CRYSTAL, 0.7)), blur=sz * 1.2)


def held(pn, hx, hy, h, f=-1, reach=None):
    """Mia caught round the waist in a stone fist at (hx, hy), legs kicking, arms reaching out (toward f)."""
    k = h / 340.0
    rx, ry = reach if reach else (hx + f * 240 * k, hy - 140 * k)
    kid(pn, hx - f * 10 * k, hy + 200 * k, h, "mia", f, pose=dict(pelvis=hy + 30 * k, legF=(25, 50), legB=(-30, 25),
        handF=(rx, ry), handB=(rx - f * 40 * k, ry + 40 * k), lean=-22, head=-10), eyes=1)

    def fist(d, s):
        ell(d, s, hx + (-f) * 55 * k, hy + 5 * k, 70 * k, 52 * k)
        for i in range(3):
            y = hy - 22 * k + i * 24 * k
            capsule(d, s, (hx - f * 50 * k, y), (hx + f * (40 + i * 4) * k, y + 6 * k), 24 * k, 20 * k)
    pn.layer(INK, fist)


# ------------------------------------------------------------------ the panels
def m01():
    """High in the mountains at dusk: a tiny tent and a campfire on a ridge above valleys of mist."""
    pn = Panel((40, 30, 70), (210, 110, 80), (120, 60, 90))
    stars(pn, 160, 500)
    pn.dot_glow(1700, 760, 70, (255, 200, 150))
    mountains(pn, (110, 62, 86), 900, [(300, 380), (900, 520), (1500, 420), (2100, 560)], 1)
    pn.fog_band(760, 960, (200, 120, 110), 140, 60)
    mountains(pn, (60, 34, 60), 1050, [(150, 300), (700, 420), (1250, 330), (1900, 460), (2350, 380)], 2)
    pn.fog_band(940, 1100, (150, 80, 90), 130, 60)
    pn.layer(INK, lambda d, s: poly(d, s, [(-50, H), (-50, 1060), (500, 1000), (900, 930), (1300, 950), (1800, 1040), (2450, 1120), (2450, H)]))
    tent(pn, 980, 935, 0.9)
    fire(pn, 1180, 948, 0.55, 25)
    figure(pn, 1110, 948, 120, "leo", 1, pose=dict(pelvis=926, legF=(75, 75), legB=(70, 90), armF=(30, 40)))
    figure(pn, 1250, 948, 116, "mia", -1, pose=dict(pelvis=926, legF=(75, 75), legB=(70, 90), armF=(30, 40)))
    K.birds(pn, (40, 24, 40), 5, 400, 900, 300, 450, 3)
    pn.finish("panel_01")


def m02():
    """By the fire: the two friends sitting close, sparks rising into the stars."""
    pn = Panel((18, 16, 40), (60, 30, 40), (40, 26, 56))
    stars(pn, 220, 700, 8)
    mountains(pn, (36, 26, 50), 900, [(400, 500), (1200, 700), (2000, 520)], 4)
    pn.fog_band(800, 1000, (70, 40, 60), 120, 60)
    ground(pn, INK, 1150, 6)
    fire(pn, 1200, 1150, 1.6, 70)
    backlight(pn, 820, 1150, 500, 1060)
    backlight(pn, 1590, 1150, 480, 1060)
    pn.layer(INK, lambda d, s: (ell(d, s, 800, 1110, 150, 50), ell(d, s, 1620, 1110, 150, 50)))      # rocks to sit on
    kid(pn, 820, 1150, 500, "leo", 1, pose=dict(pelvis=1060, legF=(80, 80), legB=(72, 95), handF=(1000, 980), armB=(-15, 30), lean=6, head=-6), glow=False)
    kid(pn, 1590, 1150, 480, "mia", -1, pose=dict(pelvis=1060, legF=(80, 80), legB=(72, 95), armF=(60, 70), armB=(20, 40), lean=8, head=-14), glow=False)
    pn.finish("panel_02")


def m03():
    """The peak: the wind stops, the clouds above it glow from inside. The friend points up."""
    pn = Panel((14, 14, 30), (40, 30, 50), (24, 20, 40))
    stars(pn, 120, 400, 9)
    glow_clouds(pn, 1300, 300, 900, AMBER, 3)
    pn.layer(INK, lambda d, s: poly(d, s, [(500, H), (1100, 520), (1250, 430), (1330, 470), (1500, 560), (2200, H)]))
    pn.fog_band(700, 900, (60, 44, 50), 100, 80)
    pn.layer(INK, lambda d, s: poly(d, s, [(-50, H), (-50, 1120), (700, 1080), (1400, 1110), (2450, 1180), (2450, H)]))
    fire(pn, 1700, 1105, 0.7, 20)
    kid(pn, 1480, 1110, 330, "mia", 1, pose=dict(handF=(1640, 640), armB=(-20, 20), head=-25, lean=-4))
    kid(pn, 1300, 1110, 345, "leo", 1, pose=dict(armF=(20, 15), armB=(-15, 20), head=-20))
    pn.finish("panel_03")


def m04():
    """The Master of the Mountain steps down out of the glowing clouds; far below, the two friends and their fire."""
    pn = Panel((30, 20, 24), (14, 12, 22), (70, 40, 30))
    glow_clouds(pn, 1200, 230, 1200, AMBER, 6)
    glow_clouds(pn, 1300, 420, 700, (255, 120, 50), 7)
    golem(pn, 1250, 1180, 1200, -1, pose=dict(legF=(30, 25), legB=(-12, 6), armF=(28, 30), armB=(-25, 20), lean=6, head=12))
    pn.fog_band(980, 1200, (40, 30, 34), 140, 60)
    pn.layer(INK, lambda d, s: poly(d, s, [(-50, H), (-50, 1220), (900, 1190), (1700, 1210), (2450, 1250), (2450, H)]))
    fire(pn, 520, 1215, 0.35, 10)
    kid(pn, 430, 1215, 120, "leo", 1, pose=dict(armF=(60, 10), armB=(-40, 20), lean=-8))
    kid(pn, 600, 1215, 116, "mia", 1, pose=dict(armF=(150, 20), armB=(120, 30), lean=-10))
    pn.finish("panel_04")


def m05():
    """The stone hand closes around the friend and lifts her; the hero runs, reaching."""
    pn = Panel((50, 26, 20), (10, 10, 18), (90, 50, 30))
    glow_clouds(pn, 1500, 300, 900, AMBER, 9)
    pn.light(lambda d, s: d.ellipse((900 * s, 300 * s, 1800 * s, 1100 * s), fill=(110, 60, 25)), blur=160)
    golem(pn, 2420, 2350, 2600, -1, pose=dict(handF=(1560, 705), armB=(-20, 20), lean=6, head=20))
    held(pn, 1400, 700, 340, -1, reach=(1110, 560))
    pn.layer(INK, lambda d, s: poly(d, s, [(-50, H), (-50, 1180), (1200, 1160), (2450, 1200), (2450, H)]))
    kid(pn, 620, 1180, 420, "leo", 1, pose=dict(lean=18, handF=(940, 760), armB=(-60, 40), legF=(45, 40), legB=(-40, 60), head=-25))
    pn.finish("panel_05")


def maze_gate(pn, cx, gy, w, h, seed, inner=CRYSTAL):
    """The mouth of the ancient maze: a huge carved stone gateway, blue light deep inside."""
    pn.light(lambda d, s: d.rectangle(((cx - w * 0.28) * s, (gy - h * 0.7) * s, (cx + w * 0.28) * s, gy * s), fill=mix((0, 0, 0), inner, 0.45)), blur=w * 0.08)
    pn.light(lambda d, s: d.ellipse(((cx - w * 0.6) * s, (gy - h * 0.9) * s, (cx + w * 0.6) * s, (gy + h * 0.2) * s), fill=mix((0, 0, 0), inner, 0.25)), blur=w * 0.25)

    def g(d, s):
        rect(d, s, cx - w / 2, gy - h, cx - w * 0.28, gy)
        rect(d, s, cx + w * 0.28, gy - h, cx + w / 2, gy)
        rect(d, s, cx - w * 0.56, gy - h - h * 0.12, cx + w * 0.56, gy - h * 0.72)
        poly(d, s, [(cx - w * 0.3, gy - h - h * 0.12), (cx, gy - h - h * 0.4), (cx + w * 0.3, gy - h - h * 0.12)])
        rng = random.Random(seed)
        for i in range(7):                                        # broken teeth along the top
            tx = cx - w * 0.5 + i * w / 6
            poly(d, s, [(tx - 20, gy - h - h * 0.11), (tx + rng.uniform(-10, 10), gy - h - h * rng.uniform(0.2, 0.3)), (tx + 20, gy - h - h * 0.11)])
    pn.layer(INK, g)
    # carved glyphs glowing faintly
    rng = random.Random(seed + 1)

    def gl(d, s):
        for _ in range(14):
            gx = cx + rng.choice((-1, 1)) * rng.uniform(w * 0.32, w * 0.46)
            gy_ = gy - rng.uniform(h * 0.15, h * 0.85)
            d.rectangle((gx * s, gy_ * s, (gx + 18) * s, (gy_ + 4) * s), fill=(40, 100, 150))
            d.rectangle((gx * s, gy_ * s, (gx + 4) * s, (gy_ + 20) * s), fill=(40, 100, 150))
    pn.light(gl, blur=2)


def m06():
    """It carries her down the mountain, into the mouth of an ancient maze."""
    pn = Panel((16, 20, 40), (8, 10, 20), (26, 32, 56))
    stars(pn, 140, 500, 12)
    pn.dot_glow(1080, 330, 150, (200, 210, 240))
    pn.light(lambda d, s: d.ellipse((930 * s, 180 * s, 1230 * s, 480 * s), fill=(225, 230, 250)), blur=8)
    mountains(pn, (26, 32, 54), 900, [(300, 520), (1100, 640), (1900, 560)], 13)
    pn.fog_band(760, 960, (40, 50, 76), 140, 60)
    maze_wall(pn, (18, 22, 36), -50, 2450, 860, 1100, 14)
    maze_gate(pn, 1850, 1150, 800, 760, 15)
    golem(pn, 760, 1150, 820, 1, pose=dict(legF=(25, 15), legB=(-25, 20), handF=(1000, 382), armB=(-30, 20), lean=6))
    held(pn, 1060, 380, 190, 1, reach=(820, 290))
    pn.layer(INK, lambda d, s: poly(d, s, [(-50, H), (-50, 1150), (2450, 1150), (2450, H)]))
    pn.finish("panel_06")


def m07():
    """The hero alone at the maze entrance, blue light inside: Hold on. I'm coming."""
    pn = Panel((10, 14, 28), (6, 8, 14), (16, 22, 40))
    stars(pn, 90, 300, 21)
    maze_gate(pn, 1200, 1180, 1700, 1050, 22)
    crystal(pn, 1150, 1000, 50)
    crystal(pn, 1290, 1010, 34)
    pn.fog_band(1000, 1200, (30, 60, 90), 110, 60)
    pn.layer(INK, lambda d, s: poly(d, s, [(-50, H), (-50, 1180), (2450, 1180), (2450, H)]))
    kid(pn, 1200, 1185, 430, "leo", -1, pose=dict(armF=(8, 10), armB=(-8, 10), legF=(6, 3), legB=(-6, 3)), eyes=None)
    pn.finish("panel_07")


def m08():
    """Inside the maze: a stone guard's beam sweeps the corridor; the hero hides in the shadow of a wall."""
    pn = Panel((12, 14, 24), (4, 6, 10), (18, 22, 36))
    maze_wall(pn, (24, 28, 42), -50, 2450, 300, 1200, 31, glyphs=(30, 60, 90))
    for x, y, sz in ((300, 1150, 60), (420, 1160, 40), (2150, 1150, 70)):
        crystal(pn, x, y, sz)
    pn.ray(1650, 520, 55, 22, 1300, (120, 90, 40), blur=50)
    golem(pn, 1650, 1180, 760, -1, pose=dict(legF=(18, 10), legB=(-16, 14), armF=(20, 20), armB=(-14, 16)), visor=True)
    pn.layer(INK, lambda d, s: rect(d, s, 700, 420, 960, 1200))                     # the wall he hides behind
    kid(pn, 640, 1185, 380, "leo", 1, pose=dict(lean=-6, handF=(705, 860), armB=(-20, 30), head=-6, legF=(10, 8), legB=(-12, 10)))
    pn.layer(INK, lambda d, s: rect(d, s, -50, 1180, W + 50, H))
    pn.finish("panel_08")


def m09():
    """Run: a rolling stone trap thunders down the corridor behind him."""
    pn = Panel((14, 16, 26), (4, 6, 10), (22, 26, 40))
    maze_wall(pn, (26, 30, 46), -50, 2450, 260, 1200, 41, glyphs=(30, 60, 90))
    crystal(pn, 2050, 1150, 70)
    crystal(pn, 1900, 1160, 44)
    pn.light(lambda d, s: d.ellipse((150 * s, 400 * s, 1100 * s, 1250 * s), fill=(40, 30, 20)), blur=120)
    pn.layer(INK, lambda d, s: ell(d, s, 600, 830, 380, 380))                       # the boulder
    pn.layer((40, 44, 60), lambda d, s: [d.arc(((600 - r) * s, (830 - r) * s, (600 + r) * s, (830 + r) * s), 200, 320, fill=255, width=int(8 * s)) for r in (300, 220)])
    pn.layer(INK, lambda d, s: rect(d, s, -50, 1200, W + 50, H))
    kid(pn, 1420, 1205, 440, "leo", 1, pose=dict(lean=22, armF=(70, 60), armB=(-60, 40), legF=(55, 50), legB=(-40, 70), head=-10))
    pn.finish("panel_09")


PANELS = [m01, m02, m03, m04, m05, m06, m07, m08, m09]
if __name__ == "__main__":
    want = {int(a) for a in sys.argv[1:]}
    for i, fn in enumerate(PANELS, 1):
        if not want or i in want:
            fn()
    print("TEASER_PANELS_DONE")
