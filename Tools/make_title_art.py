"""Makes the title-menu art (PNG, transparent) into Saved/title_art/:
  T_TitleLogo.png   - HOLLOWDARK in a rough brush hand (Permanent Marker, Apache 2.0), white -> icy blue,
                      scratched, spiky brush tails, a glowing red slash through the D, underline.
  T_BrushStroke.png - a dry red brush stroke for behind the selected menu item.
Run: <venv python> Tools/make_title_art.py"""
import math, os, random
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "Saved", "title_art")
FONT = os.path.join(ROOT, "Saved", "fonts_dl", "PermanentMarker-Regular.ttf")
os.makedirs(OUT, exist_ok=True)
rng = random.Random(7)

W, H = 2048, 640


def logo():
    font_big = ImageFont.truetype(FONT, 250)
    font_small = ImageFont.truetype(FONT, 205)
    text = "HOLLOWDARK"
    mask = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(mask)
    x = 120
    base = 430
    slash_x = None
    for i, ch in enumerate(text):
        f = font_big if i in (0, 6) else font_small      # big H and big L, like a hand-lettered logo
        bb = f.getbbox(ch)
        glyph = Image.new("L", (bb[2] + 60, 420), 0)
        ImageDraw.Draw(glyph).text((30, 400 - f.getmetrics()[0]), ch, font=f, fill=255)
        glyph = glyph.rotate(rng.uniform(-4, 4), resample=Image.BICUBIC, expand=False)
        y = base - 400 + rng.randint(-8, 8)
        mask.paste(255, (x - 30, y), glyph)
        if i == 6:
            slash_x = x + bb[2] * 0.35
        x += bb[2] - 6
    right = x

    # brush tails: thin tapering spikes off the strokes (horizontal flicks and a few vertical drips)
    d = ImageDraw.Draw(mask)
    for _ in range(46):
        sx = rng.uniform(140, right - 40)
        sy = rng.choice([rng.uniform(250, 290), rng.uniform(410, 445)])
        if mask.getpixel((int(sx), int(sy))) < 128:
            continue
        ang = rng.choice([math.pi, 0.0]) + rng.uniform(-0.25, 0.25)
        if rng.random() < 0.3:
            ang = math.pi / 2 + rng.uniform(-0.2, 0.2) if sy > 350 else -math.pi / 2 + rng.uniform(-0.2, 0.2)
        ln = rng.uniform(30, 120)
        wd = rng.uniform(3, 9)
        ex, ey = sx + math.cos(ang) * ln, sy + math.sin(ang) * ln
        nx, ny = -math.sin(ang) * wd, math.cos(ang) * wd
        d.polygon([(sx + nx, sy + ny), (sx - nx, sy - ny), (ex, ey)], fill=255)
    # a long flick off the last T and the first H
    d.polygon([(right - 60, 262), (right - 60, 280), (right + 140, 266)], fill=255)
    d.polygon([(150, 300), (150, 318), (40, 330)], fill=255)

    # dry-brush scratches cut through the letters
    cut = Image.new("L", (W, H), 0)
    cd = ImageDraw.Draw(cut)
    for _ in range(90):
        sx = rng.uniform(100, right)
        sy = rng.uniform(170, 470)
        ln = rng.uniform(20, 140)
        ang = rng.uniform(-0.35, 0.15)
        cd.line([(sx, sy), (sx + math.cos(ang) * ln, sy + math.sin(ang) * ln)], fill=255, width=rng.choice([1, 1, 2]))
    mask = ImageChops.subtract(mask, cut)
    # rough edges
    speck = Image.effect_noise((W, H), 90).point(lambda v: 255 if v > 70 else 0)
    edge = mask.filter(ImageFilter.MinFilter(5))
    mask = ImageChops.lighter(edge, ImageChops.multiply(mask, speck))

    # colour: white at the top of the letters -> icy blue at the bottom, with streaks
    col = Image.new("RGB", (W, H))
    px = col.load()
    streak = [rng.uniform(-0.12, 0.12) for _ in range(H)]
    for yy in range(H):
        t = min(max((yy - 300) / 150.0, 0.0), 1.0) ** 1.3 + streak[yy] * 0.6
        t = min(max(t, 0.0), 1.0)
        r = int(242 * (1 - t) + 70 * t)
        g = int(246 * (1 - t) + 140 * t)
        b = int(255 * (1 - t) + 235 * t)
        for xx in range(W):
            px[xx, yy] = (r, g, b)

    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # soft dark shadow + faint blue glow behind
    shadow = mask.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.85))
    img.paste((2, 4, 12, 255), (8, 12), shadow)
    glow = mask.filter(ImageFilter.GaussianBlur(30)).point(lambda v: int(v * 0.18))
    img.paste((60, 120, 255, 255), (0, 0), glow)
    img.paste(col, (0, 0), mask)

    # underline: icy on the left, red in the middle, fading out right
    line = Image.new("L", (W, H), 0)
    ld = ImageDraw.Draw(line)
    ly = 486
    ld.polygon([(260, ly), (right + 60, ly - 2), (right + 60, ly + 1), (260, ly + 4)], fill=255)
    lc = Image.new("RGB", (W, H))
    lp = ImageDraw.Draw(lc)
    for xx in range(W):
        u = (xx - 260) / max(right - 200, 1)
        if 0.18 < u < 0.62:
            c = (200, 20, 22)
        else:
            c = (190, 215, 255)
        lp.line([(xx, 0), (xx, H)], fill=c)
    fade = Image.linear_gradient("L").rotate(90, expand=True).resize((W, H))  # 255 left -> 0 right
    fade = fade.point(lambda v: min(255, int(v * 1.6)))
    img.paste(lc, (0, 0), ImageChops.multiply(line, fade.transpose(Image.FLIP_LEFT_RIGHT).point(lambda v: 255 - v // 3)))

    # the red slash through the D, with a glow
    sl = Image.new("L", (W, H), 0)
    sd = ImageDraw.Draw(sl)
    cx = slash_x + 40
    sd.polygon([(cx + 30, 90), (cx + 38, 96), (cx + 26, 300), (cx + 4, 560), (cx - 6, 610), (cx - 8, 540), (cx + 10, 300)], fill=255)
    red_glow = sl.filter(ImageFilter.GaussianBlur(22)).point(lambda v: min(255, int(v * 1.5)))
    img.paste((255, 30, 30, 255), (0, 0), red_glow)
    img.paste((225, 18, 22, 255), (0, 0), sl)
    hi = sl.filter(ImageFilter.MinFilter(5))
    img.paste((255, 120, 110, 255), (0, 0), hi)

    img = img.crop(img.getbbox())
    img.save(os.path.join(OUT, "T_TitleLogo.png"))
    print("LOGO", img.size)


def brush():
    BW, BH = 1024, 170
    m = Image.new("L", (BW, BH), 0)
    d = ImageDraw.Draw(m)
    # many dry bristle strokes; the left end is ragged, the right end trails off
    for _ in range(420):
        y = rng.gauss(BH / 2, BH / 5.2)
        if not 8 < y < BH - 8:
            continue
        edge = abs(y - BH / 2) / (BH / 2)
        x0 = rng.uniform(10, 90) + edge * rng.uniform(0, 140)
        x1 = BW - rng.uniform(40, 260) - edge * rng.uniform(0, 300)
        a = int(rng.uniform(150, 255) * (1 - edge * 0.5))
        d.line([(x0, y), (x1, y + rng.uniform(-6, 6))], fill=a, width=rng.choice([2, 3, 4, 5]))
    for _ in range(40):          # gaps in the paint
        y = rng.uniform(20, BH - 20)
        x = rng.uniform(150, BW - 100)
        d.line([(x, y), (x + rng.uniform(40, 200), y)], fill=0, width=rng.choice([1, 2]))
    m = m.filter(ImageFilter.GaussianBlur(1.2))
    img = Image.new("RGBA", (BW, BH), (205, 22, 28, 0))
    img.putalpha(m)
    img.save(os.path.join(OUT, "T_BrushStroke.png"))
    print("BRUSH", img.size)





def hint_glow():
    """soft red glow, wide ellipse, for behind hint text"""
    GW, GH = 512, 128
    m = Image.new("L", (GW, GH), 0)
    ImageDraw.Draw(m).ellipse([60, 34, GW - 60, GH - 34], fill=150)
    m = m.filter(ImageFilter.GaussianBlur(22))
    img = Image.new("RGBA", (GW, GH), (220, 28, 30, 0))
    img.putalpha(m)
    img.save(os.path.join(OUT, "T_HintGlow.png"))
    print("GLOW", img.size)


logo()
brush()
hint_glow()