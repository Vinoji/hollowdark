"""Turns the Hollowdark logo art (Saved/title_art/Hollowdark_logo_source.webp, black background) into
Saved/title_art/T_TitleLogo.png with a soft transparent edge: bright parts stay solid, the black around the art
fades out, and the dark silhouettes inside the art (the boy) stay solid because they sit inside a dark halo."""
import os
from PIL import Image, ImageFilter, ImageChops
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = Image.open(os.path.join(ROOT, "Saved/title_art/Hollowdark_logo_source.webp")).convert("RGB")
lum = src.convert("L")
solid = lum.point(lambda v: min(255, int(max(0, v - 8) * 4)))          # anything lit is fully opaque
mask = lum.point(lambda v: 255 if v > 18 else 0)
halo = mask.filter(ImageFilter.MaxFilter(31)).filter(ImageFilter.MaxFilter(31)).filter(ImageFilter.GaussianBlur(28))
halo = halo.point(lambda v: int(v * 0.92))
alpha = ImageChops.lighter(solid, halo)
out = src.copy(); out.putalpha(alpha)
out = out.crop(alpha.point(lambda v: 255 if v > 6 else 0).getbbox())
out.save(os.path.join(ROOT, "Saved/title_art/T_TitleLogo.png"))
print("LOGO", out.size)
