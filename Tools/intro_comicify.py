"""Turn the game renders (Saved/Intro/panel_NN.png, from Tools/intro_scenes.py) into comic-style pictures:
punchier contrast and colour, light posterize, black ink lines on edges, halftone dots in the shadows and mid-tones,
paper grain and a vignette. Writes Saved/IntroComic/panel_NN.png (2400x1350).
Pillow only. Run: <uemcp venv python> Tools/intro_comicify.py [n ...]"""
import os
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "Saved", "Intro")
OUT = os.path.join(ROOT, "Saved", "IntroComic")
SIZE = (2400, 1350)


def ink_lines(img):
    """Black outlines where the brightness changes sharply (silhouette edges, light shafts, windows)."""
    g = img.convert("L").filter(ImageFilter.GaussianBlur(1.6))
    e = g.filter(ImageFilter.FIND_EDGES)
    e = e.point(lambda v: 255 if v > 14 else 0)
    e = e.filter(ImageFilter.MaxFilter(3))                      # thicker, like a brush pen
    e = e.filter(ImageFilter.GaussianBlur(0.8))
    return ImageOps.invert(e)                                   # white paper, black ink


def halftone(img, cell=10, strength=0.5):
    """Dots on a 45-degree grid, bigger where the picture is darker; multiplied over the picture."""
    w, h = img.size
    big = int((w ** 2 + h ** 2) ** 0.5) + cell * 2
    lum = img.convert("L").resize((max(1, w // cell), max(1, h // cell)), Image.BILINEAR)
    dots = Image.new("L", (big, big), 255)
    d = ImageDraw.Draw(dots)
    # sample luminance in picture space, draw in a rotated grid
    import math
    ca, sa = math.cos(math.radians(45)), math.sin(math.radians(45))
    cx, cy = big / 2, big / 2
    lw, lh = lum.size
    px = lum.load()
    for gy in range(0, big, cell):
        for gx in range(0, big, cell):
            # rotate grid point back into picture coordinates
            x = (gx - cx) * ca - (gy - cy) * sa + w / 2
            y = (gx - cx) * sa + (gy - cy) * ca + h / 2
            if not (0 <= x < w and 0 <= y < h):
                continue
            v = px[min(lw - 1, int(x / cell)), min(lh - 1, int(y / cell))] / 255.0
            if v > 0.82 or v < 0.03:                             # no dots on highlights or pure black
                continue
            r = cell * 0.55 * (1.0 - v) ** 0.8
            if r < 0.6:
                continue
            d.ellipse((gx - r, gy - r, gx + r, gy + r), fill=0)
    dots = dots.rotate(-45, resample=Image.BICUBIC, center=(cx, cy))
    left, top = int(cx - w / 2), int(cy - h / 2)
    dots = dots.crop((left, top, left + w, top + h))
    dots = Image.eval(dots, lambda v: int(255 - (255 - v) * strength))
    return dots


def paper(size, seed=3):
    rnd = random.Random(seed)
    n = Image.effect_noise((size[0] // 2, size[1] // 2), 26).resize(size, Image.BILINEAR)
    n = n.point(lambda v: int(232 + (v - 128) * 0.18))
    return Image.merge("RGB", (n, n.point(lambda v: v - 3), n.point(lambda v: v - 10)))


def vignette(size, strength=0.55):
    w, h = size
    m = Image.radial_gradient("L").resize((w, h), Image.BICUBIC)   # 0 centre -> 255 edge
    m = m.point(lambda v: int(255 - max(0, v - 90) * strength * 1.6))
    return Image.merge("RGB", (m, m, m))


def comicify(src):
    img = Image.open(src).convert("RGB").resize(SIZE, Image.LANCZOS)
    img = ImageOps.autocontrast(img, cutoff=0.3)              # dark renders: use the full range
    img = ImageEnhance.Contrast(img).enhance(1.35)
    img = ImageEnhance.Color(img).enhance(1.35)
    img = ImageEnhance.Brightness(img).enhance(1.12)
    poster = ImageOps.posterize(img, 4)
    img = Image.blend(img.filter(ImageFilter.SMOOTH_MORE), poster, 0.45)
    lines = ink_lines(img)
    dots = halftone(img)
    out = ImageChops.multiply(img, Image.merge("RGB", (dots, dots, dots)))
    out = ImageChops.multiply(out, Image.merge("RGB", (lines, lines, lines)))
    # paper tint shows through the lights (screen-ish blend of a warm paper at low strength)
    out = Image.blend(out, ImageChops.multiply(out, paper(SIZE)), 0.6)
    out = ImageChops.multiply(out, vignette(SIZE))
    out = ImageEnhance.Sharpness(out).enhance(1.4)
    return out


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    nums = [int(a) for a in sys.argv[1:]] or list(range(1, 24))
    for n in nums:
        p = os.path.join(SRC, "panel_%02d.png" % n)
        comicify(p).save(os.path.join(OUT, "panel_%02d.png" % n))
        print("COMIC", n)
