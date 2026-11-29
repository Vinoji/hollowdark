"""Tiling overlay textures for the comic Fx (white on transparent, 512 px, seamless):
Saved/IntroFx/T_FxRain.png (slanted streaks) and T_FxSnow.png (soft flakes / motes). Run with the uemcp venv python."""
import math, os, random
from PIL import Image, ImageDraw, ImageFilter

S = 512
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Saved", "IntroFx")
os.makedirs(OUT, exist_ok=True)
rng = random.Random(7)


def tiled(draw_fn):
    img = Image.new("RGBA", (S, S), (255, 255, 255, 0))
    d = ImageDraw.Draw(img)
    for ox in (-S, 0, S):
        for oy in (-S, 0, S):
            draw_fn(d, ox, oy)
    return img


streaks = [(rng.uniform(0, S), rng.uniform(0, S), rng.uniform(25, 90), rng.randint(50, 150), rng.choice((1, 1, 2))) for _ in range(140)]
ang = math.atan2(160, 1300)


def rain(d, ox, oy):
    for x, y, ln, a, w in streaks:
        d.line((x + ox, y + oy, x + ox + math.sin(ang) * ln, y + oy + math.cos(ang) * ln), fill=(255, 255, 255, a), width=w)


flakes = [(rng.uniform(0, S), rng.uniform(0, S), rng.uniform(1.0, 4.5), rng.randint(90, 230)) for _ in range(110)]


def snow(d, ox, oy):
    for x, y, r, a in flakes:
        d.ellipse((x + ox - r, y + oy - r, x + ox + r, y + oy + r), fill=(255, 255, 255, a))


r = tiled(rain)
r.save(os.path.join(OUT, "T_FxRain.png"))
s = tiled(snow)
# soften the flakes (blur alpha only, wrap by tiling 3x3 then crop)
big = Image.new("RGBA", (S * 3, S * 3))
for i in range(3):
    for j in range(3):
        big.paste(s, (i * S, j * S))
big = big.filter(ImageFilter.GaussianBlur(1.6)).crop((S, S, 2 * S, 2 * S))
big.save(os.path.join(OUT, "T_FxSnow.png"))
print("FX_TEXTURES_OK")
