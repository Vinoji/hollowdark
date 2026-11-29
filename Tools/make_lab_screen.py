"""Makes Saved/title_art/T_LabScreen.png: a lab monitor showing a body scan of the specimen (cyan on dark teal),
read-outs and bars on the right. Run: <venv python> Tools/make_lab_screen.py"""
import os, random
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "Saved", "title_art", "T_LabScreen.png")
W, H = 512, 352
rng = random.Random(3)
img = Image.new("RGB", (W, H), (6, 24, 30))
d = ImageDraw.Draw(img)
CY, DIM, RED = (90, 235, 255), (30, 95, 110), (255, 70, 60)
for x in range(0, W, 32):
    d.line([(x, 0), (x, H)], fill=(10, 34, 42))
for y in range(0, H, 32):
    d.line([(0, y), (W, y)], fill=(10, 34, 42))
# left panel: the specimen, front view (big skull, thin limbs, ribs)
d.rectangle([14, 14, 236, 338], outline=DIM, width=2)
cx = 125
d.ellipse([cx - 30, 34, cx + 30, 104], outline=CY, width=3)                    # skull
d.ellipse([cx - 18, 62, cx - 6, 80], fill=CY); d.ellipse([cx + 6, 62, cx + 18, 80], fill=CY)   # eyes
d.line([(cx, 104), (cx, 120)], fill=CY, width=3)                              # neck
d.polygon([(cx - 26, 122), (cx + 26, 122), (cx + 14, 200), (cx - 14, 200)], outline=CY, width=3)   # torso
for i in range(5):
    y = 134 + i * 12
    d.arc([cx - 24 + i * 2, y - 6, cx + 24 - i * 2, y + 10], 200, 340, fill=CY, width=2)    # ribs
for s in (-1, 1):
    d.line([(cx + s * 26, 124), (cx + s * 50, 190), (cx + s * 56, 262)], fill=CY, width=3)   # arms
    for f in (-6, 0, 6):
        d.line([(cx + s * 56, 262), (cx + s * 56 + f, 290)], fill=CY, width=2)             # claws
    d.line([(cx + s * 10, 200), (cx + s * 24, 262), (cx + s * 18, 322)], fill=CY, width=3)    # legs
d.line([(20, 176), (230, 176)], fill=RED, width=2)                           # scan line
glow = img.filter(ImageFilter.GaussianBlur(4))
img = Image.blend(img, glow, 0.35)
d = ImageDraw.Draw(img)
# right panel: read-outs
d.rectangle([250, 14, 498, 338], outline=DIM, width=2)
for i in range(7):
    y = 34 + i * 20
    d.rectangle([264, y, 264 + rng.randint(40, 100), y + 8], fill=CY if i != 3 else RED)
    d.rectangle([380, y, 380 + rng.randint(20, 100), y + 8], fill=DIM)
pts = [(264 + i * 7, 260 + rng.randint(-30, 30) * (1 if i % 5 else 0)) for i in range(34)]
d.line(pts, fill=CY, width=2)                                                  # vital trace
d.rectangle([264, 300, 484, 324], outline=RED, width=2)
d.rectangle([270, 306, 270 + 150, 318], fill=RED)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
img.save(OUT)
print("SCREEN", img.size)

# T_HazardSign.png: yellow warning triangle (black border, black biohazard-like trefoil), worn edges, transparent
S = 512
sign = Image.new("RGBA", (S, S), (0, 0, 0, 0))
sd = ImageDraw.Draw(sign)
tri = [(S / 2, 30), (S - 24, S - 50), (24, S - 50)]
sd.polygon(tri, fill=(20, 18, 12, 255))
inner = [(S / 2, 78), (S - 66, S - 74), (66, S - 74)]
sd.polygon(inner, fill=(236, 186, 30, 255))
cx, cy = S / 2, 330
for k in range(3):                                   # three lobes round a hub (an original warning mark)
    import math
    a = math.radians(-90 + k * 120)
    lx, ly = cx + math.cos(a) * 52, cy + math.sin(a) * 52
    sd.ellipse([lx - 42, ly - 42, lx + 42, ly + 42], fill=(20, 18, 12, 255))
    sd.ellipse([lx - 18 + math.cos(a) * 14, ly - 18 + math.sin(a) * 14, lx + 18 + math.cos(a) * 14,
                ly + 18 + math.sin(a) * 14], fill=(236, 186, 30, 255))
sd.ellipse([cx - 26, cy - 26, cx + 26, cy + 26], fill=(236, 186, 30, 255))
sd.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=(20, 18, 12, 255))
# wear: scratches and chips take paint off
for _ in range(220):
    x, y = rng.uniform(40, S - 40), rng.uniform(60, S - 60)
    ln = rng.uniform(4, 30)
    sd.line([(x, y), (x + ln, y + rng.uniform(-6, 6))], fill=(90, 80, 50, 255), width=1)
for _ in range(25):
    x, y = rng.uniform(40, S - 40), rng.uniform(60, S - 60)
    if sign.getpixel((int(x), int(y)))[3] > 0:
        r = rng.uniform(3, 9)
        sd.ellipse([x - r, y - r, x + r, y + r], fill=(55, 50, 38, 255))
shape = Image.new("L", (S, S), 0)
ImageDraw.Draw(shape).polygon(tri, fill=255)
sign.putalpha(shape)                                 # wear only inside the sign
sign.save(os.path.join(os.path.dirname(OUT), "T_HazardSign.png"))
print("HAZARD", sign.size)
