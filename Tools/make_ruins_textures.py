"""Chapter 2 texture: T_RU_Blocks - tileable stone-block courses (staggered, uneven widths, dark mortar, chipped
edges, per-block tone) for the world-projected walkway fronts. Writes Saved/RuinsTex/T_RU_Blocks.png.
Run: python Tools/make_ruins_textures.py"""
import os
import random
from PIL import Image, ImageDraw, ImageFilter

N = 1024
rng = random.Random(77)
img = Image.new('L', (N, N), 60)
d = ImageDraw.Draw(img)
rows = 8
rh = N // rows
for r in range(rows):
    y0 = r * rh
    x = -rng.randint(0, 120) if r % 2 else 0
    while x < N:
        w = rng.randint(130, 230)
        tone = rng.randint(120, 175)
        for dx in (-N, 0, N):                       # wrap so it tiles
            a, b = x + dx + 5, x + w + dx - 5
            d.rectangle([a, y0 + 5, b, y0 + rh - 5], fill=tone)
            for i in range(3):                      # chipped corners
                cx = rng.choice((a, b)); cy = rng.choice((y0 + 5, y0 + rh - 5))
                s = rng.randint(6, 16)
                d.polygon([(cx, cy), (cx + (s if cx == a else -s), cy), (cx, cy + (s if cy == y0 + 5 else -s))], fill=60)
        x += w
noise = Image.effect_noise((N, N), 22).convert('L')
img = Image.blend(img, noise, 0.18).filter(ImageFilter.GaussianBlur(1.2))
out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'Saved', 'RuinsTex', 'T_RU_Blocks.png')
img.convert('RGB').save(out)
print('TEX OK', out)
