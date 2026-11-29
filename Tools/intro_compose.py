"""Compose the final opening pictures from the editor renders (Saved/Screenshots/WindowsEditor/intro_NN.png):
panel 2 and 7 get a comic inset (21 = the document, 71 = the lock), framed white and tilted.
Writes Saved/IntroFinal/panel_01..08.png (2400x1350). Run with the uemcp venv python (has Pillow)."""
import os
from PIL import Image, ImageFilter, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "Saved", "Screenshots", "WindowsEditor")
OUT = os.path.join(ROOT, "Saved", "IntroFinal")
os.makedirs(OUT, exist_ok=True)
INSETS = {2: (21, -5.0, "br"), 7: (71, 4.0, "tr")}


def inset(base, img, angle, corner="br", frac=0.36, margin=60):
    w = int(base.width * frac)
    h = int(w * img.height / img.width)
    card = img.resize((w, h), Image.LANCZOS)
    b = 12
    framed = Image.new("RGBA", (w + 2 * b, h + 2 * b), (235, 232, 225, 255))
    framed.paste(card, (b, b))
    edge = ImageDraw.Draw(framed)
    edge.rectangle((0, 0, framed.width - 1, framed.height - 1), outline=(10, 10, 12, 255), width=4)
    rot = framed.rotate(angle, resample=Image.BICUBIC, expand=True)
    shadow = Image.new("RGBA", rot.size, (0, 0, 0, 0))
    shadow.paste((0, 0, 0, 170), (0, 0), rot.split()[3])
    shadow = shadow.filter(ImageFilter.GaussianBlur(14))
    x = base.width - rot.width - margin
    y = base.height - rot.height - margin if corner == "br" else margin
    out = base.convert("RGBA")
    out.alpha_composite(shadow, (x + 14, y + 18))
    out.alpha_composite(rot, (x, y))
    return out.convert("RGB")


for n in range(1, 9):
    p = os.path.join(SRC, "intro_%02d.png" % n)
    img = Image.open(p).convert("RGB")
    if n in INSETS:
        k, ang, corner = INSETS[n]
        img = inset(img, Image.open(os.path.join(SRC, "intro_%02d.png" % k)).convert("RGB"), ang, corner)
    img.save(os.path.join(OUT, "panel_%02d.png" % n))
    print("PANEL", n, img.size)
