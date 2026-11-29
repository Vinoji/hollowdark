"""Surface textures for the big chapter 1 set pieces (waterfall cliffs, cave arch, dam). Tileable greyscale (1.0 =
material colour), seen from the side camera: rock = slanted strata, cracks and weathered blotches; concrete = cast
panels with seams, rust-dark water stains running down, grime at the bottom.
Writes Saved/DepthTex/T_SP_Rock.png and T_SP_Concrete.png (used by Tools/set_pieces.py).
Run: uemcp-venv python Tools/make_set_textures.py"""
import math
import os
import random
from PIL import Image, ImageDraw, ImageFilter, ImageChops

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Saved", "DepthTex")
S = 1024


def tiled_noise(rng, cells, blur):
    """Smooth value noise that wraps around."""
    small = Image.new("L", (cells, cells))
    small.putdata([rng.randint(0, 255) for _ in range(cells * cells)])
    big = Image.new("L", (cells * 3, cells * 3))
    for i in range(3):
        for j in range(3):
            big.paste(small, (i * cells, j * cells))
    big = big.resize((S * 3, S * 3), Image.BICUBIC).filter(ImageFilter.GaussianBlur(blur))
    return big.crop((S, S, 2 * S, 2 * S))


def wrap_line(d, pts, fill, width):
    for ox in (-S, 0, S):
        for oy in (-S, 0, S):
            d.line([(x + ox, y + oy) for x, y in pts], fill=fill, width=width)


def rock():
    rng = random.Random(11)
    band = Image.new("L", (S, S), 200)
    shade = Image.new("L", (S, S), 255)
    bd, sd = ImageDraw.Draw(band), ImageDraw.Draw(shade)
    ledges = []
    y = 0.0
    while y < S - 30:                                   # strata: wavy ledges, each layer its own tone
        y += rng.uniform(55, 130)
        y = min(y, S)
        amp, ph, fq = rng.uniform(5, 16), rng.uniform(0, 6.28), rng.choice((1, 2, 3))
        amp2, ph2 = rng.uniform(2, 6), rng.uniform(0, 6.28)
        ledges.append([(x, y + amp * math.sin(x / S * 2 * math.pi * fq + ph) + amp2 * math.sin(x / S * 2 * math.pi * 7 + ph2)) for x in range(0, S + 1, 8)])
    ledges[-1] = [(x, yy - ledges[-1][0][1] + S) for x, yy in ledges[-1]]   # last ledge = first + S: wraps
    ledges.insert(0, [(x, yy - S) for x, yy in ledges[-1]])
    for top, bot in zip(ledges, ledges[1:]):
        v = rng.randint(150, 235)
        for oy in (-S, 0, S):
            bd.polygon([(x, yy + oy) for x, yy in top] + [(x, yy + oy) for x, yy in reversed(bot)], fill=v)
        for k in range(26):                             # shadow under the overhanging lip, fading down
            val = int(70 + 185 * (k / 25) ** 0.7)
            wrap_line(sd, [(x, yy + k) for x, yy in top], val, 2)
        wrap_line(sd, [(x, yy - 3) for x, yy in top], 255, 3)
    # light lips on top of each ledge
    lip = Image.new("L", (S, S), 0)
    ld = ImageDraw.Draw(lip)
    for top in ledges:
        wrap_line(ld, [(x, yy - 3) for x, yy in top], 60, 4)
    base = ImageChops.multiply(band, shade.filter(ImageFilter.GaussianBlur(1.5)))
    base = ImageChops.add(base, lip.filter(ImageFilter.GaussianBlur(1.5)))
    base = ImageChops.multiply(base, tiled_noise(rng, 6, 40).point(lambda v: 150 + v * 105 // 255))
    base = ImageChops.multiply(base, tiled_noise(rng, 40, 5).point(lambda v: 185 + v * 70 // 255))
    d = ImageDraw.Draw(base)
    for _ in range(34):                                 # vertical joints splitting the layers into blocks
        x, yy = rng.uniform(0, S), rng.uniform(0, S)
        pts = [(x, yy)]
        for _ in range(rng.randint(2, 6)):
            x += rng.uniform(-10, 10)
            yy += rng.uniform(15, 35)
            pts.append((x, yy))
        wrap_line(d, pts, rng.randint(40, 80), rng.randint(2, 4))
    return base.filter(ImageFilter.GaussianBlur(1.0))


def concrete():
    rng = random.Random(5)
    base = ImageChops.multiply(Image.new("L", (S, S), 255), tiled_noise(rng, 8, 30).point(lambda v: 170 + v * 85 // 255))
    base = ImageChops.multiply(base, tiled_noise(rng, 64, 3).point(lambda v: 215 + v * 40 // 255))
    d = ImageDraw.Draw(base)
    # water / rust streaks running down from the panel joints
    streak = Image.new("L", (S, S), 255)
    sd = ImageDraw.Draw(streak)
    for _ in range(70):
        x = rng.uniform(0, S)
        y0 = rng.choice((0, S / 4, S / 2, 3 * S / 4)) + rng.uniform(0, 30)
        ln = rng.uniform(80, 420)
        w = rng.uniform(8, 40)
        for ox in (-S, 0, S):
            for oy in (-S, 0, S):
                sd.polygon([(x - w / 2 + ox, y0 + oy), (x + w / 2 + ox, y0 + oy), (x + w * 0.15 + ox, y0 + ln + oy), (x - w * 0.15 + ox, y0 + ln + oy)], fill=rng.randint(150, 215))
    base = ImageChops.multiply(base, streak.filter(ImageFilter.GaussianBlur(6)))
    d = ImageDraw.Draw(base)
    # cast panels: seams every quarter, tie holes
    for k in range(4):
        p = k * S / 4
        wrap_line(d, [(0, p), (S, p)], 55, 5)
        wrap_line(d, [(0, p + 4), (S, p + 4)], 235, 1)
        wrap_line(d, [(p + (S / 8 if k % 2 else 0), 0), (p + (S / 8 if k % 2 else 0), S)], 70, 4)
        for j in range(4):
            for i in range(2):
                cx, cy = p + S / 16 + i * S / 8, j * S / 4 + S / 8
                d.ellipse((cx - 5, cy - 5, cx + 5, cy + 5), fill=60)
    # cracks
    for _ in range(14):
        x, yy = rng.uniform(0, S), rng.uniform(0, S)
        pts = [(x, yy)]
        for _ in range(rng.randint(3, 8)):
            x += rng.uniform(-22, 22)
            yy += rng.uniform(-6, 30)
            pts.append((x, yy))
        wrap_line(d, pts, rng.randint(50, 90), 2)
    return base.filter(ImageFilter.GaussianBlur(0.8))


def mud():
    """Forest floor: blotchy mud, puddle-dark patches, pebbles, flecks of leaf litter."""
    rng = random.Random(23)
    base = ImageChops.multiply(Image.new("L", (S, S), 255), tiled_noise(rng, 5, 50).point(lambda v: 120 + v * 135 // 255))
    base = ImageChops.multiply(base, tiled_noise(rng, 24, 8).point(lambda v: 170 + v * 85 // 255))
    base = ImageChops.multiply(base, tiled_noise(rng, 96, 2).point(lambda v: 205 + v * 50 // 255))
    d = ImageDraw.Draw(base)
    for _ in range(420):                                # pebbles: dark rim, light top
        x, y, r = rng.uniform(0, S), rng.uniform(0, S), rng.uniform(3, 11)
        for ox in (-S, 0, S):
            for oy in (-S, 0, S):
                d.ellipse((x - r + ox, y - r * 0.7 + oy, x + r + ox, y + r * 0.7 + oy), fill=rng.randint(60, 100))
                d.ellipse((x - r * 0.6 + ox, y - r * 0.55 + oy, x + r * 0.5 + ox, y + r * 0.2 + oy), fill=rng.randint(170, 230))
    for _ in range(900):                                # leaf litter flecks
        x, y, ln, a = rng.uniform(0, S), rng.uniform(0, S), rng.uniform(5, 16), rng.uniform(0, 6.28)
        wrap_line(d, [(x, y), (x + ln * math.cos(a), y + ln * math.sin(a))], rng.choice((70, 90, 230, 250)), rng.randint(2, 4))
    return base.filter(ImageFilter.GaussianBlur(0.9))


def metal():
    """Factory cladding: corrugated sheets (vertical ribs), sheet joins, bolts, rust running down from the joins."""
    rng = random.Random(31)
    base = Image.new("L", (S, S), 255)
    d = ImageDraw.Draw(base)
    rib = S / 32
    for i in range(32):                                  # ribs: light ridge, dark valley
        x = i * rib
        for k in range(int(rib)):
            t = k / rib
            v = int(150 + 90 * (0.5 + 0.5 * math.cos(t * 2 * math.pi)))
            d.line([(x + k, 0), (x + k, S)], fill=v)
    base = ImageChops.multiply(base, tiled_noise(rng, 6, 40).point(lambda v: 165 + v * 90 // 255))
    rust = Image.new("L", (S, S), 255)
    rd = ImageDraw.Draw(rust)
    for _ in range(60):
        x = rng.uniform(0, S)
        y0 = rng.choice((0, S / 2)) + rng.uniform(0, 20)
        ln, w = rng.uniform(60, 380), rng.uniform(6, 30)
        for ox in (-S, 0, S):
            for oy in (-S, 0, S):
                rd.polygon([(x - w / 2 + ox, y0 + oy), (x + w / 2 + ox, y0 + oy), (x + ox + w * 0.1, y0 + ln + oy), (x + ox - w * 0.1, y0 + ln + oy)], fill=rng.randint(130, 200))
    base = ImageChops.multiply(base, rust.filter(ImageFilter.GaussianBlur(5)))
    d = ImageDraw.Draw(base)
    for y in (0, S / 2):                                 # horizontal sheet joins with bolts
        wrap_line(d, [(0, y), (S, y)], 40, 6)
        wrap_line(d, [(0, y + 5), (S, y + 5)], 230, 2)
        for i in range(16):
            cx = i * S / 16 + S / 32
            d.ellipse((cx - 4, y + 10, cx + 4, y + 18), fill=70)
    for x in (0, S / 2):                                 # vertical sheet seams
        wrap_line(d, [(x, 0), (x, S)], 60, 4)
    return base.filter(ImageFilter.GaussianBlur(0.8))


os.makedirs(OUT, exist_ok=True)
metal().save(os.path.join(OUT, "T_SP_Metal.png"))
mud().save(os.path.join(OUT, "T_SP_Mud.png"))
rock().save(os.path.join(OUT, "T_SP_Rock.png"))
concrete().save(os.path.join(OUT, "T_SP_Concrete.png"))
prev = Image.new("L", (2048, 1024))
prev.paste(Image.open(os.path.join(OUT, "T_SP_Rock.png")), (0, 0))
prev.paste(Image.open(os.path.join(OUT, "T_SP_Concrete.png")), (1024, 0))
prev.save(os.path.join(OUT, "view_set.png"))
print("SET_TEX_DONE")
