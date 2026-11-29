"""Compose Docs/Hollowlight_Boy_Sheet.png from the studio shots (Saved/sheet_setup.py + Saved/sheet_shots.py in PIE).
Run with any Python that has PIL: uemcp-venv python Tools/make_boy_sheet.py"""
from PIL import Image, ImageDraw, ImageFont
S = r"C:/vinoji/Unreal/Hollowlight/Saved/Screenshots/WindowsEditor/sheet_%s.png"
def F(n, b=False):
    return ImageFont.truetype("C:/Windows/Fonts/%s.ttf" % ("arialbd" if b else "arial"), n)
W, H = 2400, 1500
sh = Image.new("RGB", (W, H), (22, 25, 31))
d = ImageDraw.Draw(sh)
d.text((60, 40), "HOLLOWLIGHT  //  THE BOY", font=F(64, True), fill=(235, 238, 242))
d.text((60, 120), "Character sheet - current in-game model (v8, 2026-11-19)   Life Glitch Toons", font=F(30), fill=(150, 160, 172))
d.rectangle((60, 172, 360, 178), fill=(214, 58, 52))
views = [("v_front", "FRONT"), ("v_q", "3/4"), ("v_side", "SIDE"), ("v_back", "BACK")]
x0, y0, cw = 60, 220, 400
chh = int(cw * 640 / 560)
for i, (k, lab) in enumerate(views):
    im = Image.open(S % k).convert("RGB").crop((1920 - 280, 1400, 1920 + 280, 2040)).resize((cw, chh))
    sh.paste(im, (x0 + i * (cw + 20), y0))
    d.text((x0 + i * (cw + 20) + 14, y0 + 12), lab, font=F(30, True), fill=(30, 34, 40))
ex = [("e_Normal", "NORMAL", "calm"), ("e_Angled", "ALERT", "focused: a hunter is onto him"), ("e_Tired", "TIRED", "caught"),
      ("e_Closed", "BLINK", "every 2-4.5 s")]
ey = y0 + chh + 40
d.text((60, ey), "EXPRESSIONS  (the eyes change in game; they dim while he hides)", font=F(32, True), fill=(235, 238, 242))
for i, (k, lab, sub) in enumerate(ex):
    im = Image.open(S % k).convert("RGB").crop((1920 - 150, 1470, 1920 + 150, 1720)).resize((300, 250))
    xx = 60 + i * 330
    sh.paste(im, (xx, ey + 50))
    d.text((xx, ey + 310), lab, font=F(26, True), fill=(235, 238, 242))
    d.text((xx, ey + 342), sub, font=F(22), fill=(150, 160, 172))
rx = 1760
d.text((rx, 220), "PALETTE", font=F(32, True), fill=(235, 238, 242))
pal = [("Jacket / body", (46, 52, 64)), ("Trousers", (36, 40, 48)), ("Scarf (key colour)", (224, 70, 62)),
       ("Backpack - leather", (124, 86, 52)), ("Flap / boots", (64, 48, 36)), ("Eyes - soft glow", (226, 240, 255)),
       ("Edge light (moon)", (120, 160, 182))]
for i, (n, c) in enumerate(pal):
    yy = 280 + i * 70
    d.rectangle((rx, yy, rx + 52, yy + 52), fill=c, outline=(90, 96, 106))
    d.text((rx + 72, yy + 12), n, font=F(26), fill=(210, 214, 220))
d.text((rx, 800), "DESIGN NOTES", font=F(32, True), fill=(235, 238, 242))
notes = ["A shadow child: dark body,", "  one red scarf, two glowing eyes.", "Hair: 9 connected spiky clusters,", "  tall and layered.",
         "Head 17% smaller than v5.", "Waist taper, soft shoulders,", "  no small plates.",
         "Relaxed elbows, hands turned in;", "  smooth knee / elbow / ankle bend.", "Brown backpack: flap, pocket,",
         "  buckle, two shoulder straps.", "Scarf tails long + short (above", "  the knee), soft folds, breeze."]
for i, n in enumerate(notes):
    d.text((rx, 860 + i * 38), n, font=F(24), fill=(185, 192, 200))
out = r"C:/vinoji/Unreal/Hollowlight/Docs/Hollowlight_Boy_Sheet.png"
sh.save(out)
sh.resize((1200, 750)).save(r"C:/vinoji/Unreal/Hollowlight/Saved/QA/sheet_small.png")
print("SHEET", out)
