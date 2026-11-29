"""Hollowlight opening "The Red Scarf": silhouette motion-comic panels, drawn in 2D with Pillow.
Everything is black silhouette against layered fog / light; the only colours are the red scarf, warm windows,
cold lab light, alarm red and the children's glowing eyes.
Writes Saved/Intro/panel_NN.png (2400x1350, room for the slow zoom/pan); imported by Tools/intro_import.py.
Run: C:/Users/vinov/Tools/uemcp-venv/Scripts/python.exe Tools/make_intro_panels.py [panel numbers...]"""
import math
import os
import random
import sys
from PIL import Image, ImageDraw, ImageFilter, ImageChops

W, H, SS = 2400, 1350, 2                     # output size, supersampling
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Saved", "Intro")
os.makedirs(OUT, exist_ok=True)
INK = (5, 6, 9)
RED = (196, 22, 30)
RED_DARK = (120, 10, 16)


def lerp(a, b, t):
    return a + (b - a) * t


def mix(c1, c2, t):
    return tuple(int(round(lerp(a, b, t))) for a, b in zip(c1, c2))


class Panel:
    def __init__(self, top, bottom, mid=None):
        self.img = Image.new("RGB", (W * SS, H * SS))
        col = Image.new("RGB", (1, 256))
        for i in range(256):
            t = i / 255
            c = mix(mix(top, mid, t * 2), mid, 0) if mid and t < 0.5 else None
            if mid:
                c = mix(top, mid, t * 2) if t < 0.5 else mix(mid, bottom, (t - 0.5) * 2)
            else:
                c = mix(top, bottom, t)
            col.putpixel((0, i), c)
        self.img = col.resize((W * SS, H * SS), Image.BILINEAR)
        self.glow = Image.new("RGB", (W // 2, H // 2))          # additive light, blurred at the end
        self.gd = ImageDraw.Draw(self.glow)
        self.rng = random.Random(7)

    # ---- drawing in panel units (0..W, 0..H)
    def layer(self, color, fn, blur=0):
        """Draw a silhouette layer: fn(d, s) draws white shapes on a mask with scale s; filled with color."""
        m = Image.new("L", self.img.size)
        fn(ImageDraw.Draw(m), SS)
        if blur:
            m = m.filter(ImageFilter.GaussianBlur(blur * SS))
        self.img.paste(color, (0, 0), m)

    def tint(self, color, alpha_fn, blur=0):
        """Semi-transparent overlay: alpha_fn(d, s) draws grey levels (0..255 = opacity)."""
        self.layer(color, alpha_fn, blur)

    def fog_band(self, y0, y1, color, alpha=150, soft=60):
        def f(d, s):
            d.rectangle((0, y0 * s, W * s, y1 * s), fill=alpha)
        self.tint(color, f, blur=soft)

    def light(self, fn, blur=30):
        """Additive glow: fn(d, s) draws coloured shapes at half resolution (s = 0.5)."""
        g = Image.new("RGB", self.glow.size)
        fn(ImageDraw.Draw(g), 0.5)
        if blur:
            g = g.filter(ImageFilter.GaussianBlur(blur * 0.5))
        # added straight into the picture, so silhouettes drawn afterwards stay black in front of the light
        self.img = ImageChops.add(self.img, g.resize(self.img.size, Image.BILINEAR))

    def dot_glow(self, x, y, r, color, core=True):
        self.light(lambda d, s: d.ellipse(((x - r * 3) * s, (y - r * 3) * s, (x + r * 3) * s, (y + r * 3) * s), fill=mix((0, 0, 0), color, 0.5)), blur=r * 3)
        if core:
            self.light(lambda d, s: d.ellipse(((x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s), fill=color), blur=max(1, r * 0.4))

    def ray(self, x, y, ang, spread, length, color, blur=40):
        """A soft light shaft from (x, y) at ang degrees (0 = straight down, + = toward the right)."""
        def f(d, s):
            a0, a1 = math.radians(ang - spread / 2), math.radians(ang + spread / 2)
            pts = [(x, y), (x + math.sin(a0) * length, y + math.cos(a0) * length), (x + math.sin(a1) * length, y + math.cos(a1) * length)]
            d.polygon([(px * s, py * s) for px, py in pts], fill=color)
        self.light(f, blur)

    def rain(self, n=900, color=(150, 170, 200), alpha=60, slant=0.18, length=(30, 70)):
        rng = random.Random(3)
        def f(d, s):
            for _ in range(n):
                x, y, ln = rng.uniform(-200, W + 200), rng.uniform(-100, H), rng.uniform(*length)
                d.line((x * s, y * s, (x - slant * ln) * s, (y + ln) * s), fill=alpha, width=max(1, int(1.2 * s)))
        self.tint(color, f)

    def finish(self, name, vignette=0.55, grain=6):
        img = self.img.resize((W, H), Image.LANCZOS)
        if vignette:
            v = Image.new("L", (W // 8, H // 8), 0)
            vd = ImageDraw.Draw(v)
            for i in range(40):
                t = i / 40
                vd.ellipse((-W // 8 * 0.25 + t * W // 8 * 0.3, -H // 8 * 0.35 + t * H // 8 * 0.3,
                            W // 8 * 1.25 - t * W // 8 * 0.3, H // 8 * 1.35 - t * H // 8 * 0.3), fill=int(255 * t))
            v = v.filter(ImageFilter.GaussianBlur(6)).resize((W, H), Image.BILINEAR)
            dark = Image.new("RGB", (W, H), (0, 0, 0))
            v = v.point(lambda p: int(255 - (255 - p) * vignette))
            img = Image.composite(img, dark, v)
        if grain:
            rng = random.Random(11)
            n = Image.effect_noise((W // 2, H // 2), 40).resize((W, H), Image.BILINEAR)
            img = ImageChops.add(img, n.point(lambda p: max(0, p - 128) * grain // 40).convert("RGB"))
        path = os.path.join(OUT, name + ".png")
        img.save(path)
        print("PANEL", name, path)


# ------------------------------------------------------------------ shapes
def P(pts, s):
    return [(x * s, y * s) for x, y in pts]


def capsule(d, s, a, b, w1, w2=None, fill=255):
    w2 = w1 if w2 is None else w2
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    ln = math.hypot(dx, dy) or 1e-6
    nx, ny = -dy / ln, dx / ln
    d.polygon(P([(ax + nx * w1 / 2, ay + ny * w1 / 2), (bx + nx * w2 / 2, by + ny * w2 / 2),
                 (bx - nx * w2 / 2, by - ny * w2 / 2), (ax - nx * w1 / 2, ay - ny * w1 / 2)], s), fill=fill)
    d.ellipse(((ax - w1 / 2) * s, (ay - w1 / 2) * s, (ax + w1 / 2) * s, (ay + w1 / 2) * s), fill=fill)
    d.ellipse(((bx - w2 / 2) * s, (by - w2 / 2) * s, (bx + w2 / 2) * s, (by + w2 / 2) * s), fill=fill)


def ell(d, s, cx, cy, rx, ry, fill=255):
    d.ellipse(((cx - rx) * s, (cy - ry) * s, (cx + rx) * s, (cy + ry) * s), fill=fill)


def poly(d, s, pts, fill=255):
    d.polygon(P(pts, s), fill=fill)


def rect(d, s, x0, y0, x1, y1, fill=255):
    d.rectangle((x0 * s, y0 * s, x1 * s, y1 * s), fill=fill)


def dvec(ang, f):
    """Unit vector at ang degrees from straight DOWN, positive toward the facing side f."""
    a = math.radians(ang)
    return (math.sin(a) * f, math.cos(a))


def add(p, v, k=1.0):
    return (p[0] + v[0] * k, p[1] + v[1] * k)


def ik(sh, target, l1, l2, f, bend=1):
    """2-bone IK in the picture plane; bend=1 puts the elbow/knee on the LOWER side of the reach line."""
    dx, dy = target[0] - sh[0], target[1] - sh[1]
    dist = max(1e-3, min(math.hypot(dx, dy), l1 + l2 - 1e-3))
    base = math.atan2(dy, dx)
    c = (l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist)
    a = math.acos(max(-1, min(1, c)))
    cands = []
    for sg in (1, -1):
        ang = base + a * sg
        cands.append((sh[0] + math.cos(ang) * l1, sh[1] + math.sin(ang) * l1))
    cands.sort(key=lambda e: -e[1])                      # lowest first
    el = cands[0] if bend > 0 else cands[1]
    dd = math.hypot(target[0] - el[0], target[1] - el[1]) or 1
    hand = (el[0] + (target[0] - el[0]) / dd * l2, el[1] + (target[1] - el[1]) / dd * l2)
    return el, hand


KID_GLOW = (78, 82, 96)        # backlight colour behind the brother and sister (None = off)

KINDS = {
    #          height-relative proportions
    # head = head RADIUS / height; leg = hip height / height
    "boy":    dict(head=0.115, leg=0.36, torso=0.27, ua=0.15, fa=0.14, limb=0.075, body=0.19, hair="spiky", jacket=True),
    "sister": dict(head=0.088, leg=0.43, torso=0.29, ua=0.17, fa=0.16, limb=0.058, body=0.15, hair="long", skirt=True),
    "guardian": dict(head=0.062, leg=0.48, torso=0.32, ua=0.18, fa=0.17, limb=0.05, body=0.15, coat=0.62, hair="bun"),
    "man":    dict(head=0.062, leg=0.48, torso=0.32, ua=0.18, fa=0.17, limb=0.055, body=0.165, coat=0.66, hat=True),
    "guard":  dict(head=0.068, leg=0.47, torso=0.32, ua=0.18, fa=0.17, limb=0.07, body=0.2, helmet=True, rifle=True),
    "scientist": dict(head=0.064, leg=0.48, torso=0.32, ua=0.18, fa=0.17, limb=0.05, body=0.15, coat=0.75, glasses=True),
    "robot":  dict(head=0.07, leg=0.47, torso=0.31, ua=0.18, fa=0.18, limb=0.07, body=0.21, robot=True),
    "child":  dict(head=0.11, leg=0.37, torso=0.27, ua=0.15, fa=0.14, limb=0.07, body=0.17, hair="messy"),
}


def figure(pn, x, ground, h, kind, f=1, color=INK, pose=None, scarf=None, eyes=None, wind=1.0):
    """Draw one silhouette. pose keys: lean, head (deg), armF/armB (shoulder, elbow) or handF/handB targets,
    legF/legB (hip, knee), pelvis (absolute y), sit (bool). Returns the joints dict."""
    k = KINDS[kind]
    if kind in ("boy", "sister") and KID_GLOW:
        # a soft backlight behind the children so they read clearly against the dark (drawn before the silhouette)
        cy = (pose or {}).get("pelvis", ground - h * 0.4) - h * 0.15
        rx, ry = h * 0.5, h * 0.62
        pn.light(lambda d, s: d.ellipse(((x - rx) * s, (cy - ry) * s, (x + rx) * s, (cy + ry) * s), fill=KID_GLOW), blur=h * 0.22)
        if eyes is None:
            eyes = 1                                  # the sister's eyes glow too
    p = dict(lean=0, head=0, armF=(10, 15), armB=(-10, 15), legF=(4, 4), legB=(-4, 4))
    p.update(pose or {})
    hr = k["head"] * h
    th, sh_ = k["leg"] * h * 0.52, k["leg"] * h * 0.48
    pel = (x, p.get("pelvis", ground - k["leg"] * h * 0.97))
    up = (math.sin(math.radians(p["lean"])) * f, -math.cos(math.radians(p["lean"])))
    neck = add(pel, up, k["torso"] * h)
    hu = (math.sin(math.radians(p["lean"] + p["head"])) * f, -math.cos(math.radians(p["lean"] + p["head"])))
    head = add(neck, hu, hr * 1.05)
    shoulder = add(neck, up, -0.035 * h)
    lw = k["limb"] * h
    J = dict(pel=pel, neck=neck, head=head, hr=hr, shoulder=shoulder, f=f)

    def leg(hip_a, knee_a):
        kn = add(pel, dvec(hip_a, f), th)
        an = add(kn, dvec(hip_a - knee_a, f), sh_)
        return kn, an

    def arm(spec, tgt):
        if tgt is not None:
            return ik(shoulder, tgt, k["ua"] * h, k["fa"] * h, f, spec if isinstance(spec, int) else 1)
        a, e = spec
        el = add(shoulder, dvec(a, f), k["ua"] * h)
        return el, add(el, dvec(a + e, f), k["fa"] * h)

    def draw(d, s):
        # legs (back first)
        for nm in ("legB", "legF"):
            kn, an = leg(*p[nm])
            capsule(d, s, pel, kn, lw * 1.25, lw * 1.0)
            capsule(d, s, kn, an, lw * 1.0, lw * 0.8)
            toe = add(an, dvec(90 + p[nm][0] * 0.0, f), lw * 1.5)
            boot = 1.35 if kind in ("guard", "robot") else 1.0
            capsule(d, s, (an[0], an[1] - lw * 0.15), (toe[0], toe[1] + lw * 0.15), lw * 0.8 * boot, lw * 0.55 * boot)
            J[nm] = (kn, an)
        # torso
        bw = k["body"] * h
        side = (-up[1], up[0])                             # across the body
        top_c, bot_c = add(neck, up, -0.045 * h), add(pel, up, 0.0)
        mid_c = add(top_c, up, -0.12 * h)
        poly(d, s, [add(top_c, side, bw * 0.55), add(top_c, side, -bw * 0.55), add(mid_c, side, -bw * 0.4), add(bot_c, side, -bw * 0.44), add(bot_c, side, bw * 0.44), add(mid_c, side, bw * 0.4)])
        capsule(d, s, add(top_c, side, -bw * 0.32), add(top_c, side, bw * 0.32), bw * 0.42)
        capsule(d, s, add(bot_c, side, -bw * 0.22), add(bot_c, side, bw * 0.22), bw * 0.5)
        if k.get("jacket"):                                # the boy's jacket: a little flare at the hem, a hood bump
            poly(d, s, [add(bot_c, side, bw * 0.6), add(bot_c, side, -bw * 0.6), add(add(bot_c, up, 0.08 * h), side, -bw * 0.5), add(add(bot_c, up, 0.08 * h), side, bw * 0.5)])
            ell(d, s, *add(top_c, (-f * bw * 0.35, -0.01 * h)), bw * 0.32, bw * 0.25)
        if k.get("skirt") and not p.get("sit"):
            sk = k["leg"] * h * 0.5
            side = (up[1] * -1, up[0])
            poly(d, s, [add(pel, up, 0.06 * h), (pel[0] - bw * 0.55 + side[0], pel[1]), (pel[0] - bw * 0.95, pel[1] + sk),
                        (pel[0] + bw * 0.95, pel[1] + sk), (pel[0] + bw * 0.55, pel[1])])
        if k.get("coat"):
            cl = k["coat"] * h * 0.55
            sway = p.get("coat_sway", -0.06) * h * f * wind
            poly(d, s, [add(shoulder, (-bw * 0.55, 0)), add(shoulder, (bw * 0.55, 0)),
                        (pel[0] + bw * 0.75 + sway * 0.3, pel[1] + cl * 0.6), (pel[0] + bw * 0.8 + sway, pel[1] + cl),
                        (pel[0] - bw * 0.8 + sway, pel[1] + cl), (pel[0] - bw * 0.75 + sway * 0.3, pel[1] + cl * 0.6)])
        # arms
        for nm in ("armB", "armF"):
            tgt = p.get("hand" + nm[-1])
            el, hd = arm(p.get(nm, 1) if tgt is not None else p[nm], tgt)
            capsule(d, s, shoulder, el, lw * 1.05, lw * 0.9)
            capsule(d, s, el, hd, lw * 0.9, lw * 0.75)
            ell(d, s, hd[0], hd[1], lw * 0.62, lw * 0.62)
            J[nm] = (el, hd)
        # neck + head
        capsule(d, s, neck, head, lw * 0.9, lw * 0.9)
        if k.get("robot"):
            poly(d, s, [add(head, (-hr * 1.1, -hr)), add(head, (hr * 1.1, -hr * 1.1)), add(head, (hr * 1.2, hr * 0.8)), add(head, (-hr, hr))])
        else:
            ell(d, s, head[0], head[1], hr * 1.02, hr)
        hair = k.get("hair")
        rng = random.Random(int(x * 7 + h))
        if hair == "spiky":                                  # the boy: spiky crown, fringe falling forward
            for i in range(9):
                a = math.radians(-150 + i * 26) if f > 0 else math.radians(-30 - i * 26)
                base = (head[0] + math.cos(a) * hr * 0.75, head[1] + math.sin(a) * hr * 0.75)
                tip = (head[0] + math.cos(a - 0.25 * f) * hr * rng.uniform(1.25, 1.45), head[1] + math.sin(a - 0.25 * f) * hr * rng.uniform(1.25, 1.45))
                capsule(d, s, base, tip, hr * 0.42, hr * 0.06)
            capsule(d, s, add(head, (f * hr * 0.3, -hr * 0.8)), add(head, (f * hr * 1.05, -hr * 0.1)), hr * 0.5, hr * 0.12)
        elif hair == "messy":
            for i in range(7):
                a = math.radians(-160 + i * 24)
                capsule(d, s, (head[0] + math.cos(a) * hr * 0.7, head[1] + math.sin(a) * hr * 0.7),
                        (head[0] + math.cos(a + 0.4) * hr * 1.3, head[1] + math.sin(a + 0.4) * hr * 1.3), hr * 0.4, hr * 0.08)
        elif hair == "long":                                 # the sister: hair to the shoulders, a tail flying back
            poly(d, s, [add(head, (-f * hr * 1.05, -hr * 0.3)), add(head, (f * hr * 0.4, -hr * 1.08)), add(head, (f * hr * 1.0, -hr * 0.5)),
                        add(head, (f * hr * 0.2, -hr * 0.2)), add(head, (-f * hr * 0.6, hr * 1.9)), add(head, (-f * hr * 1.25, hr * 1.7))])
            tail0 = add(head, (-f * hr * 0.9, -hr * 0.4))
            capsule(d, s, tail0, add(tail0, (-f * hr * 1.0 * wind, hr * 1.1)), hr * 0.45, hr * 0.12)
        elif hair == "bun":
            ell(d, s, head[0] - f * hr * 0.8, head[1] - hr * 0.5, hr * 0.55, hr * 0.5)
        if k.get("hat"):
            ell(d, s, head[0], head[1] - hr * 0.55, hr * 2.0, hr * 0.28)
            poly(d, s, [add(head, (-hr * 0.95, -hr * 0.55)), add(head, (-hr * 0.8, -hr * 1.55)), add(head, (hr * 0.85, -hr * 1.5)), add(head, (hr * 0.95, -hr * 0.55))])
        if k.get("helmet"):
            ell(d, s, head[0], head[1] - hr * 0.15, hr * 1.25, hr * 1.12)
            poly(d, s, [add(head, (-f * hr * 1.2, -hr * 0.1)), add(head, (f * hr * 1.35, hr * 0.0)), add(head, (f * hr * 1.1, hr * 0.9)), add(head, (-f * hr * 1.0, hr * 0.8))])
            capsule(d, s, add(shoulder, (-bw * 0.42, bw * 0.05)), add(shoulder, (bw * 0.42, bw * 0.05)), bw * 0.3)       # pads
        if k.get("rifle") and p.get("rifle", True):
            hf = J["armF"][1]
            ang = math.radians(p.get("rifle_ang", -35))
            v = (math.cos(ang) * f, math.sin(ang))
            capsule(d, s, add(hf, v, -0.22 * h), add(hf, v, 0.3 * h), lw * 0.4, lw * 0.3)
            capsule(d, s, add(hf, v, -0.2 * h), add(hf, v, -0.08 * h), lw * 0.8, lw * 0.6)
        if p.get("extra"):
            p["extra"](d, s, J)

    pn.layer(color, draw)
    J["hr"] = hr
    # the red scarf
    if scarf:
        def sdraw(d, s):
            n = J["neck"]
            capsule(d, s, add(n, (-f * hr * 0.55, -hr * 0.05)), add(n, (f * hr * 0.55, hr * 0.12)), hr * 0.42, hr * 0.42)
            pts = [add(n, (-f * hr * 0.4, hr * 0.08))]
            mode = scarf if isinstance(scarf, str) else "fly"
            for i in range(1, 6):
                t = i / 5
                if mode == "fly":
                    pts.append(add(pts[0], (-f * hr * 2.6 * t * wind, hr * (0.5 * t + 0.25 * math.sin(t * 5 + x)) )))
                elif mode == "hang":                         # tail down the back, a slight curl
                    pts.append(add(pts[0], (-f * hr * (0.45 * t + 0.25 * t * t), hr * 1.35 * t)))
                elif mode == "front":
                    pts.append(add(pts[0], (f * hr * 0.55 * t, hr * 1.45 * t)))
            for a, b in zip(pts, pts[1:]):
                capsule(d, s, a, b, hr * 0.32, hr * 0.26)
        pn.layer(RED, sdraw)
    if eyes:
        e = []
        if eyes == 2:
            e = [add(J["head"], (f * hr * 0.15, hr * 0.05)), add(J["head"], (f * hr * 0.62, hr * 0.05))]
        elif eyes == 1:
            e = [add(J["head"], (f * hr * 0.6, hr * 0.02))]
        for ex, ey in e:
            pn.dot_glow(ex, ey, max(2.5, hr * 0.13), (235, 240, 255))
    if kind == "guard" and (pose or {}).get("visor", True):
        v0 = add(J["head"], (f * hr * 0.4, hr * 0.2))
        pn.light(lambda d, s: d.line((v0[0] * s, v0[1] * s, (v0[0] + f * hr * 0.85) * s, (v0[1] + hr * 0.05) * s), fill=(90, 200, 230), width=max(1, int(hr * 0.18 * s))), blur=hr * 0.25)
    if kind == "robot":
        v0 = add(J["head"], (f * hr * 0.2, -hr * 0.15))
        pn.light(lambda d, s: d.line((v0[0] * s, v0[1] * s, (v0[0] + f * hr * 0.95) * s, v0[1] * s), fill=(255, 60, 40), width=max(1, int(hr * 0.25 * s))), blur=hr * 0.3)
    if kind == "scientist":
        for dx in (0.25, 0.75):
            pn.dot_glow(J["head"][0] + f * hr * dx, J["head"][1], hr * 0.1, (200, 230, 255))
    return J


# ------------------------------------------------------------------ set pieces
def houses(pn, color, y_ground, x0, x1, hmin, hmax, seed, windows=None, chimney=True):
    rng = random.Random(seed)
    boxes = []
    x = x0
    while x < x1:
        w = rng.uniform(170, 300)
        hh = rng.uniform(hmin, hmax)
        roof = rng.uniform(0.45, 0.75) * w * 0.6
        boxes.append((x, w, hh, roof, rng.random() < 0.6 and chimney, rng.uniform(0.2, 0.8)))
        x += w + rng.uniform(-20, 30)

    def f(d, s):
        for bx, w, hh, roof, ch, cp in boxes:
            rect(d, s, bx, y_ground - hh, bx + w, y_ground + 5)
            poly(d, s, [(bx - 14, y_ground - hh), (bx + w / 2, y_ground - hh - roof), (bx + w + 14, y_ground - hh)])
            if ch:
                cx = bx + w * cp
                rect(d, s, cx - 14, y_ground - hh - roof * 0.95, cx + 14, y_ground - hh - roof * 0.2)
    pn.layer(color, f)
    if windows:
        def wl(d, s):
            for bx, w, hh, roof, ch, cp in boxes:
                if rng.random() < windows[1]:
                    wx = bx + w * rng.uniform(0.2, 0.6)
                    wy = y_ground - hh * rng.uniform(0.45, 0.8)
                    d.rectangle((wx * s, wy * s, (wx + 30) * s, (wy + 38) * s), fill=windows[0])
        pn.light(wl, blur=3)
        pn.light(wl, blur=30)
    return boxes


def trees(pn, color, y_ground, x0, x1, n, hmin, hmax, seed, bare=True):
    rng = random.Random(seed)
    def f(d, s):
        for _ in range(n):
            x = rng.uniform(x0, x1)
            h = rng.uniform(hmin, hmax)
            w = h * 0.03
            capsule(d, s, (x, y_ground), (x + rng.uniform(-20, 20), y_ground - h), w * 1.6, w * 0.5)
            for b in range(5):
                by = y_ground - h * rng.uniform(0.45, 0.95)
                a = rng.uniform(25, 70) * rng.choice((-1, 1))
                ln = h * rng.uniform(0.15, 0.3)
                capsule(d, s, (x, by), (x + math.sin(math.radians(a)) * ln, by - math.cos(math.radians(a)) * ln), w * 0.7, w * 0.15)
    pn.layer(color, f)


def birds(pn, color, n, x0, x1, y0, y1, seed):
    rng = random.Random(seed)
    def f(d, s):
        for _ in range(n):
            x, y, sz = rng.uniform(x0, x1), rng.uniform(y0, y1), rng.uniform(8, 16)
            d.line(P([(x - sz, y - sz * 0.4), (x, y), (x + sz, y - sz * 0.4)], s), fill=255, width=int(2.5 * s))
    pn.layer(color, f)


def ground(pn, color, y, bumps=0, seed=1):
    rng = random.Random(seed)
    def f(d, s):
        pts = [(0, H + 10)]
        for i in range(25):
            pts.append((i * W / 24, y + rng.uniform(-bumps, bumps)))
        pts.append((W, H + 10))
        poly(d, s, pts)
    pn.layer(color, f)


def van(pn, x, y, sc, f=1, color=INK, lights=True):
    def g(d, s):
        L, Hh = 520 * sc, 230 * sc
        poly(d, s, [(x - L / 2 * f, y - 30 * sc), (x - L / 2 * f, y - Hh), (x + L * 0.22 * f, y - Hh), (x + L * 0.4 * f, y - Hh * 0.55),
                    (x + L / 2 * f, y - Hh * 0.5), (x + L / 2 * f, y - 30 * sc)])
        for wx in (-0.3, 0.3):
            ell(d, s, x + L * wx * f, y - 25 * sc, 46 * sc, 46 * sc)
    pn.layer(color, g)
    if lights:
        hx, hy = x + 255 * sc * f, y - 90 * sc
        pn.dot_glow(hx, hy, 9 * sc, (255, 240, 200))
        pn.ray(hx, hy, 80 * f, 18, 900 * sc, (70, 66, 52), blur=25)


def lab_machine(pn, color, x, y_floor, w, h, seed):
    rng = random.Random(seed)
    def f(d, s):
        rect(d, s, x, y_floor - h, x + w, y_floor)
        for i in range(int(w // 60)):
            px = x + 30 + i * 60
            rect(d, s, px, y_floor - h - rng.uniform(40, 220), px + 18, y_floor - h + 5)
        ell(d, s, x + w * 0.5, y_floor - h, w * 0.5, h * 0.08)
    pn.layer(color, f)


def catwalk(pn, color, y, x0, x1):
    def f(d, s):
        rect(d, s, x0, y, x1, y + 14)
        rect(d, s, x0, y - 70, x1, y - 64)
        x = x0
        while x < x1:
            rect(d, s, x, y - 70, x + 5, y)
            x += 55
    pn.layer(color, f)


# ------------------------------------------------------------------ the panels
def p01():
    """Scene 1: the village at sunset, the sister running ahead pulling her little brother by the hand."""
    pn = Panel((246, 168, 104), (120, 60, 70), (236, 120, 90))
    pn.dot_glow(1650, 640, 110, (255, 210, 150))
    pn.light(lambda d, s: d.ellipse(((1650 - 120) * s, (640 - 120) * s, (1650 + 120) * s, (640 + 120) * s), fill=(255, 225, 170)), blur=6)
    houses(pn, (178, 98, 92), 900, -50, 2500, 180, 300, 3, chimney=True)
    pn.fog_band(780, 950, (230, 130, 100), 120, 50)
    houses(pn, (104, 52, 60), 1000, -80, 2500, 260, 420, 5, windows=((255, 180, 90), 0.5))
    pn.fog_band(940, 1050, (190, 100, 90), 80, 40)
    birds(pn, (60, 30, 40), 9, 600, 1300, 250, 480, 2)
    ground(pn, INK, 1160, 3)
    houses(pn, INK, 1170, 1850, 2500, 520, 640, 8, windows=((255, 170, 80), 0.9))
    houses(pn, INK, 1170, -120, 300, 560, 640, 9)
    figure(pn, 1180, 1160, 330, "sister", 1, pose=dict(lean=12, armF=(55, 10), handB=(1030, 1010), legF=(38, 30), legB=(-30, 50), head=-5), scarf="fly", eyes=None, wind=1.2)
    figure(pn, 990, 1160, 240, "boy", 1, pose=dict(lean=10, handF=(1030, 1010), armB=(-40, 30), legF=(30, 50), legB=(-38, 20), head=-8), eyes=1)
    pn.finish("panel_01")


def p02():
    """Scene 1: the sister kneels to fix his collar; behind them the guardian watches from the lit doorway."""
    pn = Panel((214, 120, 96), (60, 30, 44), (150, 70, 72))
    houses(pn, (120, 58, 62), 980, -50, 2500, 260, 420, 13)
    pn.fog_band(850, 1020, (170, 86, 80), 110, 50)
    ground(pn, INK, 1180, 2)
    def house(d, s):
        rect(d, s, 1500, 380, 2500, 1185)
        poly(d, s, [(1460, 390), (2000, 120), (2540, 390)])
    pn.layer(INK, house)
    pn.layer((255, 190, 110), lambda d, s: rect(d, s, 1700, 640, 1860, 1180))
    pn.light(lambda d, s: rect(d, s, 1700, 640, 1860, 1180, fill=(255, 170, 80)), blur=60)
    pn.ray(1780, 1150, -60, 30, 600, (90, 50, 20), blur=40)
    figure(pn, 1780, 1180, 420, "guardian", -1, pose=dict(armF=(5, 5), armB=(-5, 5), legF=(2, 2), legB=(-2, 2)))
    pn.layer((255, 190, 110), lambda d, s: rect(d, s, 2030, 520, 2160, 640))
    figure(pn, 860, 1180, 330, "sister", 1, pose=dict(lean=28, pelvis=1030, legF=(85, 85), legB=(10, 160), handF=(1015, 905), handB=(980, 930), head=10), scarf="hang")
    figure(pn, 1040, 1180, 240, "boy", -1, pose=dict(head=-12, armF=(10, 10), armB=(-5, 10)), eyes=1)
    pn.finish("panel_02")


def p03():
    """Scene 2: night, rain. Outside the house the guardian takes an envelope from a man in a wide hat."""
    pn = Panel((22, 30, 48), (8, 10, 18), (30, 38, 58))
    houses(pn, (30, 38, 56), 960, -50, 2500, 240, 380, 21)
    pn.fog_band(820, 1000, (40, 50, 72), 140, 50)
    ground(pn, (10, 12, 18), 1160, 2)
    pn.dot_glow(1180, 560, 14, (255, 200, 140))                                       # street lamp
    pn.layer(INK, lambda d, s: (rect(d, s, 1172, 560, 1186, 1165), capsule(d, s, (1179, 565), (1230, 545), 10, 6)))
    pn.light(lambda d, s: d.polygon(P([(1200, 570), (1000, 1160), (1450, 1160)], s), fill=(60, 45, 28)), blur=50)
    figure(pn, 1000, 1160, 430, "guardian", 1, pose=dict(handF=(1125, 905), armB=(-5, 5)))
    figure(pn, 1300, 1160, 470, "man", -1, pose=dict(handF=(1150, 900), armB=(-10, 20), lean=4, coat_sway=0.03),
           )
    pn.layer((235, 225, 200), lambda d, s: poly(d, s, [(1112, 880), (1168, 870), (1172, 905), (1116, 915)]))     # the envelope
    pn.light(lambda d, s: poly(d, s, [(1112, 880), (1168, 870), (1172, 905), (1116, 915)], fill=(40, 38, 30)), blur=10)
    def doc(d, s):
        poly(d, s, [(1330, 860), (1395, 870), (1385, 950), (1322, 940)])
    pn.layer((190, 196, 205), doc)
    pn.layer((120, 20, 26), lambda d, s: (d.ellipse(P([(1342, 885), (1372, 915)], s), outline=255, width=int(4 * s)),
                                          ell(d, s, 1357, 900, 5, 5)))            # the lab mark: a ring with an eye
    def house(d, s):
        rect(d, s, -50, 300, 760, 1170)
        poly(d, s, [(-80, 310), (350, 60), (800, 310)])
    pn.layer(INK, house)
    pn.layer((150, 110, 60), lambda d, s: rect(d, s, 420, 520, 560, 680))
    pn.light(lambda d, s: rect(d, s, 420, 520, 560, 680, fill=(80, 50, 20)), blur=40)
    pn.rain(1400)
    pn.finish("panel_03")


def p04():
    """Scene 2: inside, the children asleep under the window; headlights sweep across the wall."""
    pn = Panel((26, 32, 48), (10, 12, 20))
    pn.layer((40, 50, 72), lambda d, s: rect(d, s, 1400, 260, 1900, 700))           # window
    pn.rain(500, alpha=40)
    pn.layer(INK, lambda d, s: (rect(d, s, 1640, 260, 1660, 700), rect(d, s, 1400, 470, 1900, 488)))
    pn.ray(1650, 300, -55, 25, 1600, (60, 60, 52), blur=60)
    pn.ray(1650, 300, -80, 12, 1500, (40, 40, 34), blur=40)
    def bed(d, s):
        rect(d, s, 500, 900, 1900, 1010)
        rect(d, s, 480, 760, 530, 1100)
        rect(d, s, 1880, 840, 1930, 1100)
        rect(d, s, 0, 1100, W, H)
        poly(d, s, [(560, 900), (620, 855), (1200, 845), (1500, 870), (1850, 880), (1860, 905)])          # blanket
    pn.layer(INK, bed)
    def sleepers(d, s):
        ell(d, s, 640, 845, 52, 48)                     # sister's head, hair spread
        poly(d, s, [(600, 820), (560, 860), (600, 900), (700, 880)])
        ell(d, s, 760, 860, 48, 46)                     # the boy's head, spiky
        for i in range(6):
            a = math.radians(-170 + i * 30)
            capsule(d, s, (760 + math.cos(a) * 34, 860 + math.sin(a) * 34), (760 + math.cos(a - 0.3) * 66, 860 + math.sin(a - 0.3) * 66), 24, 4)
    pn.layer(INK, sleepers)
    pn.layer(RED, lambda d, s: capsule(d, s, (600, 905), (690, 900), 22, 18))          # her scarf on the pillow
    pn.finish("panel_04")


def p05():
    """Scene 3: a black van stops outside; two helmeted guards walk to the door."""
    pn = Panel((18, 24, 38), (6, 8, 14), (24, 30, 46))
    houses(pn, (28, 34, 50), 950, -50, 2500, 240, 380, 31)
    pn.fog_band(800, 1000, (36, 44, 64), 150, 50)
    ground(pn, (8, 10, 16), 1150, 2)
    def house(d, s):
        rect(d, s, 1700, 300, 2500, 1160)
        poly(d, s, [(1660, 310), (2100, 60), (2540, 310)])
    pn.layer(INK, house)
    pn.layer((150, 105, 55), lambda d, s: rect(d, s, 1820, 760, 1940, 1150))
    pn.light(lambda d, s: rect(d, s, 1820, 760, 1940, 1150, fill=(90, 55, 20)), blur=50)
    van(pn, 600, 1150, 1.55, 1)
    figure(pn, 1350, 1150, 470, "guard", 1, pose=dict(legF=(25, 15), legB=(-25, 20), armF=(40, 40), armB=(-20, 30)))
    figure(pn, 1560, 1150, 480, "guard", 1, pose=dict(legF=(-10, 10), legB=(20, 20), armF=(40, 40), armB=(10, 30)))
    pn.rain(1500)
    pn.finish("panel_05")


def p06():
    """Scene 3: taken. A guard carries the boy, who reaches for the guardian; the guardian turns away;
    the sister fights the other guard."""
    pn = Panel((22, 28, 44), (6, 8, 14))
    ground(pn, (8, 10, 16), 1160, 2)
    def house(d, s):
        rect(d, s, 1500, 200, 2500, 1170)
    pn.layer(INK, house)
    pn.layer((150, 105, 55), lambda d, s: rect(d, s, 1820, 640, 1990, 1160))
    pn.light(lambda d, s: rect(d, s, 1820, 640, 1990, 1160, fill=(110, 65, 25)), blur=60)
    pn.ray(1900, 1150, -70, 30, 800, (70, 40, 15), blur=50)
    figure(pn, 1905, 1160, 430, "guardian", 1, pose=dict(armF=(30, 90), armB=(-10, 10), head=8))     # back turned
    g = figure(pn, 1180, 1160, 480, "guard", -1, pose=dict(handF=(1110, 820), handB=(1130, 900), lean=-6, rifle=False, legF=(10, 10), legB=(-20, 25)))
    figure(pn, 1060, 950, 240, "boy", 1, pose=dict(pelvis=850, lean=-20, handF=(1450, 690), armB=(-60, 10), legF=(60, 40), legB=(30, 60), head=-15), eyes=1)
    figure(pn, 520, 1160, 470, "guard", 1, pose=dict(handF=(705, 880), lean=8, rifle=False, legF=(20, 10), legB=(-30, 20)))
    figure(pn, 720, 1160, 330, "sister", -1, pose=dict(lean=-25, handF=(860, 830), handB=(705, 880), legF=(-10, 20), legB=(30, 20), head=-20), scarf="fly", wind=0.8)
    pn.rain(1200)
    pn.finish("panel_06")


def p07():
    """Scene 4: the underground laboratory: huge machines, a catwalk, tiny figures escorted along it."""
    pn = Panel((40, 74, 86), (6, 12, 16), (22, 44, 52))
    for i, x in enumerate((150, 700, 1350, 1900)):
        pn.ray(x, -50, 8, 10, 1500, (30, 60, 66), blur=60)
    lab_machine(pn, (26, 48, 56), -50, 1000, 700, 520, 1)
    lab_machine(pn, (26, 48, 56), 1700, 1000, 800, 600, 2)
    pn.fog_band(700, 1000, (40, 80, 90), 120, 60)
    lab_machine(pn, (14, 26, 32), 300, 1150, 500, 700, 3)
    def pipes(d, s):
        for y in (180, 230, 300):
            rect(d, s, 0, y, W, y + 22)
        rect(d, s, 1200, 0, 1240, 1300)
    pn.layer((14, 24, 30), pipes)
    catwalk(pn, INK, 920, 600, 2500)
    figure(pn, 1300, 920, 175, "guard", 1, pose=dict(legF=(20, 10), legB=(-20, 15)))
    figure(pn, 1430, 920, 95, "boy", 1, pose=dict(legF=(18, 10), legB=(-18, 15), head=10, lean=4), scarf=None)
    figure(pn, 1510, 920, 125, "sister", 1, pose=dict(legF=(-15, 10), legB=(18, 15), handB=(1460, 860)), scarf="hang")
    figure(pn, 1650, 920, 178, "guard", 1, pose=dict(legF=(-20, 10), legB=(20, 15)))
    pn.layer(INK, lambda d, s: rect(d, s, 0, 1180, W, H))
    for x in range(100, 2400, 300):
        pn.dot_glow(x, 1165, 5, (120, 230, 240))
    pn.finish("panel_07")


def p08():
    """Scene 4: a corridor of cells; small lit windows show other children; the scientist watches from dark glass."""
    pn = Panel((16, 30, 36), (4, 8, 10))
    def wall(d, s):
        rect(d, s, 0, 0, W, H)
    pn.layer((10, 18, 22), wall)
    for i, x in enumerate((180, 620, 1060)):
        pn.layer((70, 130, 140), lambda d, s, x=x: rect(d, s, x, 420, x + 180, 560))
        pn.light(lambda d, s, x=x: rect(d, s, x, 420, x + 180, 560, fill=(40, 90, 96)), blur=40)
        figure(pn, x + 95, 760, 190, "child", 1 if i % 2 else -1, color=(16, 34, 38), pose=dict(lean=0, armF=(150, 20) if i == 1 else (5, 5)))
        pn.layer((10, 18, 22), lambda d, s, x=x: (rect(d, s, x - 40, 560, x + 220, 1300), rect(d, s, x - 40, 0, x + 220, 420),
                                                  rect(d, s, x - 40, 0, x, 1300), rect(d, s, x + 180, 0, x + 220, 1300)))
        pn.layer((6, 10, 12), lambda d, s, x=x: (rect(d, s, x - 30, 300, x + 210, 312), rect(d, s, x + 85, 312, x + 95, 420)))
    pn.layer((18, 34, 40), lambda d, s: rect(d, s, 1480, 180, 2300, 820))                # the dark glass
    pn.light(lambda d, s: rect(d, s, 1480, 700, 2300, 820, fill=(20, 50, 56)), blur=60)
    figure(pn, 1900, 1100, 760, "scientist", -1, color=(4, 8, 10), pose=dict(armF=(20, 140), armB=(-20, 150)))
    pn.layer((10, 18, 22), lambda d, s: (rect(d, s, 1440, 820, 2340, H), rect(d, s, 1440, 140, 2340, 180)))
    pn.layer(INK, lambda d, s: rect(d, s, 0, 1170, W, H))
    figure(pn, 900, 1170, 470, "guard", 1, pose=dict(legF=(18, 10), legB=(-18, 15)))
    figure(pn, 700, 1170, 240, "boy", 1, pose=dict(head=-25, legF=(15, 10), legB=(-15, 15)), eyes=1)
    figure(pn, 520, 1170, 330, "sister", 1, pose=dict(handF=(670, 1000), legF=(-12, 10), legB=(15, 15)), scarf="hang")
    figure(pn, 300, 1170, 480, "guard", 1, pose=dict(legF=(-18, 10), legB=(18, 15)))
    pn.finish("panel_08")


def cell_room(pn, door_light=None):
    pn.layer((14, 24, 30), lambda d, s: rect(d, s, 0, 0, W, H))
    def tiles(d, s):
        for y in range(80, 1100, 140):
            rect(d, s, 0, y, W, y + 4)
    pn.tint((22, 36, 44), tiles)
    pn.ray(1200, -60, 0, 14, 1400, (28, 48, 54), blur=70)
    pn.layer(INK, lambda d, s: rect(d, s, 0, 1100, W, H))


def frost(pn, x, y):
    pn.light(lambda d, s: d.ellipse(P([(x, y - 20), (x + 90, y + 25)], s), fill=(40, 50, 56)), blur=25)


def p09():
    """Scene 5: the freezing cell; the sister wraps her red scarf around the trembling boy."""
    pn = Panel((20, 34, 40), (6, 10, 12))
    cell_room(pn)
    figure(pn, 1040, 1100, 340, "sister", 1, pose=dict(pelvis=1075, lean=18, legF=(95, 100), legB=(90, 110), handF=(1265, 840), handB=(1225, 870), head=12))
    figure(pn, 1280, 1100, 240, "boy", -1, pose=dict(pelvis=1078, lean=-8, legF=(100, 120), legB=(95, 125), handF=(1180, 930), armB=(10, 120), head=12), scarf="front", eyes=1)
    frost(pn, 1150, 860)
    pn.finish("panel_09")


def p10():
    """Scene 5: close: the boy holds the scarf tight."""
    pn = Panel((22, 36, 44), (4, 8, 10))
    pn.ray(1300, -100, 6, 20, 1500, (30, 54, 60), blur=80)
    def bust(d, s):
        capsule(d, s, (1150, 1500), (1180, 900), 520, 300)
        ell(d, s, 1200, 640, 260, 250)
        rng = random.Random(4)
        for i in range(11):
            a = math.radians(-175 + i * 17)
            capsule(d, s, (1200 + math.cos(a) * 200, 640 + math.sin(a) * 200),
                    (1200 + math.cos(a - 0.25) * rng.uniform(320, 370), 640 + math.sin(a - 0.25) * rng.uniform(320, 370)), 110, 14)
        capsule(d, s, (1290, 1000), (1340, 1160), 90, 80)                                   # hands up at the chin
        capsule(d, s, (1060, 1010), (1130, 1150), 90, 80)
    pn.layer(INK, bust)
    pn.layer(RED, lambda d, s: (capsule(d, s, (1000, 900), (1420, 930), 150, 150), capsule(d, s, (1180, 950), (1150, 1350), 120, 100)))
    pn.layer(RED_DARK, lambda d, s: capsule(d, s, (1020, 930), (1400, 960), 40, 40))
    pn.layer(INK, lambda d, s: (ell(d, s, 1130, 990, 70, 55), ell(d, s, 1290, 985, 70, 55)))      # fingers on the scarf
    for ex in (1120, 1290):
        pn.dot_glow(ex, 660, 26, (235, 240, 255))
    pn.finish("panel_10")


def p11():
    """Scene 6: the steel door bursts open; a guard drags the sister into the light; the boy reaches for her."""
    pn = Panel((20, 34, 40), (6, 10, 12))
    cell_room(pn)
    pn.layer((230, 240, 235), lambda d, s: rect(d, s, 1500, 260, 1900, 1100))
    pn.light(lambda d, s: rect(d, s, 1500, 260, 1900, 1100, fill=(120, 140, 140)), blur=90)
    pn.light(lambda d, s: d.polygon(P([(1500, 1100), (1900, 1100), (1500, 1350), (700, 1350)], s), fill=(60, 70, 70)), blur=60)
    pn.layer(INK, lambda d, s: poly(d, s, [(1900, 260), (2150, 200), (2150, 1160), (1900, 1100)]))     # the door swung open
    figure(pn, 1760, 1100, 480, "guard", -1, pose=dict(handF=(1520, 860), lean=10, rifle=False, legF=(-20, 10), legB=(25, 20)))
    figure(pn, 1440, 1100, 330, "sister", 1, pose=dict(lean=-35, handF=(1520, 860), handB=(1080, 840), head=-35, legF=(-30, 10), legB=(20, 30)), scarf=None)
    figure(pn, 900, 1100, 240, "boy", 1, pose=dict(lean=22, handF=(1080, 840), armB=(-50, 20), legF=(40, 40), legB=(-35, 30)), scarf="fly", eyes=1, wind=0.8)
    pn.finish("panel_11")


def p12():
    """Scene 6: the door is shut. Alone, the boy pounds on the huge steel door."""
    pn = Panel((16, 26, 32), (4, 8, 10))
    pn.layer((22, 34, 40), lambda d, s: rect(d, s, 600, 80, 1800, 1100))
    def rivets(d, s):
        for x in range(640, 1780, 90):
            for y in (120, 1060):
                ell(d, s, x, y, 9, 9)
        rect(d, s, 600, 560, 1800, 590)
    pn.layer((10, 16, 20), rivets)
    pn.light(lambda d, s: rect(d, s, 600, 1094, 1800, 1100, fill=(70, 90, 90)), blur=6)
    pn.layer(INK, lambda d, s: rect(d, s, 0, 1100, W, H))
    figure(pn, 1180, 1100, 240, "boy", 1, pose=dict(lean=8, armF=(160, 15), armB=(140, 30), head=-15), scarf="hang", eyes=None)
    pn.finish("panel_12")


def p13():
    """Scene 7: time passes; the boy asleep against the wall, curled up in the scarf."""
    pn = Panel((12, 20, 26), (3, 6, 8))
    cell_room(pn)
    figure(pn, 1150, 1100, 240, "boy", 1, pose=dict(pelvis=1080, lean=-12, legF=(120, 150), legB=(110, 145), armF=(110, 70), armB=(100, 80), head=35), scarf="front")
    pn.layer(INK, lambda d, s: rect(d, s, 1000, 0, 1060, 1100))
    pn.finish("panel_13")


def p14():
    """Scene 7: alarm. In a red corridor another child runs; a security robot chases him."""
    pn = Panel((120, 14, 18), (20, 2, 4), (70, 8, 10))
    for x in (300, 1000, 1700):
        pn.dot_glow(x, 140, 30, (255, 60, 40))
        pn.ray(x, 140, 0, 50, 1100, (90, 10, 8), blur=60)
    def corridor(d, s):
        rect(d, s, 0, 0, W, 120)
        for x in range(0, W, 340):
            rect(d, s, x, 120, x + 40, 1120)
    pn.layer((40, 4, 6), corridor)
    pn.layer(INK, lambda d, s: rect(d, s, 0, 1120, W, H))
    figure(pn, 1650, 1120, 250, "child", 1, pose=dict(lean=22, armF=(70, 40), armB=(-60, 40), legF=(55, 50), legB=(-40, 30), head=-10), eyes=1)
    figure(pn, 900, 1120, 520, "robot", 1, pose=dict(lean=18, armF=(80, 10), armB=(-45, 30), legF=(45, 40), legB=(-35, 30)))
    pn.finish("panel_14")


def p15():
    """Scene 7: the lock on the boy's cell blinks green; a quiet click, and the door stands ajar."""
    pn = Panel((40, 10, 12), (6, 2, 3))
    pn.layer((26, 30, 34), lambda d, s: rect(d, s, 300, 0, 1500, 1350))
    pn.layer((14, 16, 18), lambda d, s: rect(d, s, 1500, 0, 1530, 1350))
    pn.light(lambda d, s: rect(d, s, 1505, 0, 1525, 1350, fill=(160, 120, 110)), blur=8)          # light through the gap
    pn.light(lambda d, s: rect(d, s, 1505, 0, 1525, 1350, fill=(100, 50, 40)), blur=50)
    pn.layer((10, 10, 12), lambda d, s: rect(d, s, 1640, 520, 1880, 820))
    pn.layer((40, 46, 50), lambda d, s: rect(d, s, 1670, 560, 1850, 680))
    pn.dot_glow(1760, 740, 22, (60, 255, 120))
    pn.dot_glow(1700, 740, 10, (90, 20, 20), core=True)
    pn.finish("panel_15")


def p16():
    """Scene 8: the boy opens his eyes."""
    pn = Panel((12, 20, 26), (2, 4, 6))
    pn.light(lambda d, s: d.polygon(P([(2000, 0), (2060, 0), (1400, 1350), (1100, 1350)], s), fill=(40, 40, 36)), blur=60)
    def face(d, s):
        ell(d, s, 1150, 700, 520, 500)
        rng = random.Random(9)
        for i in range(13):
            a = math.radians(-180 + i * 15)
            capsule(d, s, (1150 + math.cos(a) * 420, 700 + math.sin(a) * 420),
                    (1150 + math.cos(a - 0.2) * rng.uniform(620, 700), 700 + math.sin(a - 0.2) * rng.uniform(620, 700)), 220, 20)
        capsule(d, s, (1150, 1200), (1150, 1500), 700, 900)
    pn.layer(INK, face)
    pn.layer(RED, lambda d, s: capsule(d, s, (700, 1230), (1600, 1260), 230, 230))
    for ex in (980, 1320):
        pn.dot_glow(ex, 760, 46, (235, 240, 255))
    pn.finish("panel_16")


def p17():
    """Scene 8: the boy at the open door, looking into the dark corridor. The last picture before play."""
    pn = Panel((14, 24, 30), (3, 6, 8))
    pn.layer((10, 18, 22), lambda d, s: rect(d, s, 0, 0, W, H))
    pn.layer((44, 62, 66), lambda d, s: rect(d, s, 1300, 240, 1720, 1100))                  # the doorway
    pn.light(lambda d, s: rect(d, s, 1300, 240, 1720, 1100, fill=(40, 60, 62)), blur=80)
    pn.layer((22, 34, 38), lambda d, s: poly(d, s, [(1380, 300), (1640, 300), (1580, 1000), (1440, 1000)]))     # corridor depth
    pn.layer((14, 22, 24), lambda d, s: rect(d, s, 1470, 560, 1550, 1000))
    pn.layer(INK, lambda d, s: poly(d, s, [(1720, 240), (2000, 160), (2000, 1180), (1720, 1100)]))
    pn.layer(INK, lambda d, s: rect(d, s, 0, 1100, W, H))
    pn.light(lambda d, s: d.polygon(P([(1300, 1100), (1720, 1100), (1500, 1350), (700, 1350)], s), fill=(30, 44, 46)), blur=50)
    figure(pn, 1240, 1100, 240, "boy", 1, pose=dict(handF=(1305, 920), armB=(-5, 20), legF=(12, 8), legB=(-12, 10), head=-5), scarf="hang")
    pn.finish("panel_17")


# ---- the escape: out of the lab, down the drain, into the forest where the game begins
def p18():
    """Escape: the boy creeps out into the red alarm corridor; far away a robot's visor glows."""
    pn = Panel((110, 12, 16), (18, 2, 4), (60, 6, 9))
    for x in (500, 1300, 2100):
        pn.dot_glow(x, 120, 28, (255, 60, 40))
        pn.ray(x, 120, 0, 46, 1100, (80, 8, 8), blur=60)
    def corridor(d, s):                                   # walls running away to a vanishing point
        poly(d, s, [(0, 0), (900, 420), (900, 900), (0, 1350)])
        poly(d, s, [(W, 0), (1500, 420), (1500, 900), (W, 1350)])
        rect(d, s, 0, 0, W, 90)
    pn.layer((34, 4, 6), corridor)
    def ribs(d, s):
        for i in range(6):
            t = (i / 6) ** 0.7
            for x0, x1 in ((0, 900), (W, 1500)):
                x = lerp(x0, x1, t)
                rect(d, s, x - 12 * (1 - t) - 4, lerp(0, 420, t), x + 12 * (1 - t) + 4, lerp(1350, 900, t))
    pn.layer((18, 2, 4), ribs)
    pn.layer(INK, lambda d, s: poly(d, s, [(0, 1350), (900, 900), (1500, 900), (W, 1350)]))
    figure(pn, 1200, 900, 170, "robot", -1, color=(20, 2, 4), pose=dict(legF=(5, 5), legB=(-5, 5)))
    figure(pn, 760, 1260, 330, "boy", 1, pose=dict(lean=28, pelvis=1110, armF=(40, 60), armB=(-30, 40), legF=(70, 80), legB=(-20, 60), head=-25), scarf="hang")
    pn.finish("panel_18")


def p19():
    """Escape: hiding behind the pipes; the robot's searchlight slides over the wall just above him."""
    pn = Panel((24, 6, 8), (6, 2, 3))
    pn.layer((30, 8, 10), lambda d, s: rect(d, s, 0, 0, W, 1150))
    pn.ray(2200, 300, -70, 12, 2600, (170, 170, 150), blur=30)           # the searchlight beam
    pn.light(lambda d, s: d.ellipse((800 * s, 420 * s, 1300 * s, 700 * s), fill=(150, 150, 130)), blur=60)
    figure(pn, 1050, 1250, 300, "boy", 1, pose=dict(pelvis=850, lean=-8, head=-10, armF=(150, 10)), scarf=None, eyes=1)   # behind the pipes: only his head peeks over
    def pipes(d, s):
        for y, w in ((760, 90), (880, 70), (980, 110)):
            rect(d, s, 0, y, W, y + w)
        for x in (420, 1200, 1900):
            rect(d, s, x - 40, 740, x + 40, 1120)
    pn.layer(INK, pipes)
    pn.layer(INK, lambda d, s: rect(d, s, 0, 1100, W, H))
    figure(pn, 2200, 1100, 620, "robot", -1, pose=dict(armF=(60, 30), legF=(10, 5), legB=(-10, 5)))
    pn.finish("panel_19")


def p20():
    """Escape: a broken drain grate, black water roaring below; the robot's claw reaches out of the dark."""
    pn = Panel((10, 26, 30), (2, 6, 8))
    pn.light(lambda d, s: d.ellipse((700 * s, 500 * s, 1700 * s, 1100 * s), fill=(40, 90, 96)), blur=120)   # foam glow
    def rim(d, s):
        ell(d, s, 1200, 760, 760, 600)
        ell(d, s, 1200, 760, 700, 540, fill=0)
        for x in range(1500, 1860, 110):                   # the bent bars left of the grate
            rect(d, s, x, 220, x + 26, 1250)
    pn.layer(INK, rim)
    def water(d, s):
        rng = random.Random(4)
        for _ in range(160):
            x, y = rng.uniform(600, 1800), rng.uniform(450, 1250)
            d.line((x * s, y * s, (x + rng.uniform(40, 140)) * s, (y + rng.uniform(10, 40)) * s), fill=200, width=int(4 * s))
    pn.tint((120, 200, 205), water, blur=2)
    pn.layer(INK, lambda d, s: rect(d, s, 0, 1200, W, H))
    figure(pn, 760, 1200, 250, "boy", 1, pose=dict(lean=35, armF=(60, 10), armB=(-60, 20), legF=(55, 30), legB=(-40, 20), head=10), scarf="fly", eyes=1)
    def claw(d, s):
        capsule(d, s, (-100, 700), (330, 860), 90, 70)
        for a in (-30, 0, 30):
            capsule(d, s, (330, 860), (330 + math.cos(math.radians(a)) * 140, 860 + math.sin(math.radians(a)) * 140), 30, 14)
    pn.layer(INK, claw)
    pn.dot_glow(250, 830, 10, (255, 60, 40))
    pn.finish("panel_20")


def p21():
    """Escape: he falls from the drain pipe in the cliff, down a waterfall into the night river."""
    pn = Panel((22, 36, 58), (4, 8, 14), (16, 26, 42))
    pn.dot_glow(1850, 260, 70, (220, 230, 240))
    pn.light(lambda d, s: d.ellipse((1790 * s, 200 * s, 1910 * s, 320 * s), fill=(235, 240, 245)), blur=4)
    trees(pn, (14, 22, 34), 1150, 1300, 2500, 30, 300, 520, 21)
    pn.fog_band(950, 1200, (40, 56, 80), 140, 60)
    def cliff(d, s):
        poly(d, s, [(0, 0), (720, 0), (760, 300), (690, 700), (760, 1100), (720, H), (0, H)])
        rect(d, s, 620, 300, 860, 470)                      # the drain pipe
    pn.layer(INK, cliff)
    def fall(d, s):
        rng = random.Random(8)
        for _ in range(90):
            x0 = 860 + rng.uniform(0, 60)
            d.line((x0 * s, 400 * s, (x0 + rng.uniform(40, 160)) * s, 1350 * s), fill=170, width=int(rng.uniform(2, 6) * s))
    pn.tint((170, 200, 225), fall, blur=3)
    pn.fog_band(1150, 1350, (120, 150, 180), 120, 40)
    figure(pn, 1180, 900, 230, "boy", 1, pose=dict(lean=120, pelvis=760, armF=(160, 20), armB=(-160, 20), legF=(40, 60), legB=(-30, 40), head=20), scarf="fly", eyes=1, wind=1.4)
    pn.finish("panel_21")


def p22():
    """The forest at dawn: the boy lies on the riverbank at the edge of the dark trees, the scarf still on."""
    pn = Panel((70, 86, 92), (10, 14, 16), (40, 52, 56))
    trees(pn, (36, 46, 50), 980, -100, 2500, 40, 500, 800, 31)
    pn.fog_band(700, 1050, (80, 96, 100), 150, 70)
    trees(pn, (18, 24, 26), 1060, -100, 2500, 22, 700, 1100, 32)
    pn.fog_band(980, 1130, (70, 86, 90), 120, 50)
    pn.ray(1700, -50, -12, 18, 1500, (50, 56, 52), blur=70)
    ground(pn, INK, 1150, 18, seed=4)
    pn.tint((90, 110, 120), lambda d, s: rect(d, s, 1500, 1200, W, H, fill=90))       # the river
    figure(pn, 1150, 1180, 240, "boy", 1, pose=dict(pelvis=1150, lean=-70, head=-20, legF=(80, 0), legB=(70, 10), armF=(150, 30), armB=(-20, 10)), scarf="front", eyes=1)
    pn.finish("panel_22")


def p23():
    """The forest: the boy stands on a rock; far beyond the trees the lab's lights burn on the hill. The game starts here."""
    pn = Panel((30, 40, 52), (6, 8, 10), (20, 26, 34))
    pn.layer((14, 18, 24), lambda d, s: poly(d, s, [(-50, 720), (500, 640), (1100, 560), (1700, 600), (2500, 680), (2500, 900), (-50, 900)]))
    def lab(d, s):
        rect(d, s, 1250, 380, 1520, 580)
        rect(d, s, 1320, 200, 1370, 380)
        rect(d, s, 1430, 260, 1470, 380)
        rect(d, s, 1520, 470, 1700, 600)
    pn.layer((8, 10, 14), lab)
    for x, y in ((1290, 430), (1360, 470), (1450, 430), (1560, 520), (1640, 520)):
        pn.dot_glow(x, y, 9, (110, 230, 240))
    pn.dot_glow(1345, 200, 10, (255, 60, 40))
    pn.ray(1345, 200, 180, 20, 900, (40, 70, 80), blur=60)
    pn.fog_band(560, 820, (40, 56, 66), 150, 70)
    trees(pn, (12, 16, 20), 1000, -100, 2500, 45, 400, 700, 41)
    pn.fog_band(850, 1050, (30, 40, 50), 120, 60)
    trees(pn, INK, 1250, -200, 600, 8, 1000, 1400, 42)
    trees(pn, INK, 1250, 2000, 2600, 6, 1000, 1400, 43)
    pn.layer(INK, lambda d, s: poly(d, s, [(0, H), (0, 1200), (700, 1120), (1100, 1080), (1400, 1140), (2400, 1200), (2400, H)]))
    figure(pn, 1050, 1085, 260, "boy", -1, pose=dict(legF=(10, 5), legB=(-10, 5), armF=(10, 10), head=-8), scarf="fly", eyes=None, wind=0.8)
    pn.finish("panel_23")


PANELS = [p01, p02, p03, p04, p05, p06, p07, p08, p09, p10, p11, p12, p13, p14, p15, p16, p17, p18, p19, p20, p21, p22, p23]
if __name__ == "__main__":
    want = {int(a) for a in sys.argv[1:]}
    for i, fn in enumerate(PANELS, 1):
        if not want or i in want:
            fn()
    print("INTRO_PANELS_DONE")
