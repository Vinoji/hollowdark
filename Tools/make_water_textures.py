"""Tileable water ripple normal map + soft mist noise (original, generated). Run: blender -b -P Tools/make_water_textures.py
Writes Saved/Textures/T_Ripple_N.png and T_MistNoise.png (imported by Tools/swamp_v2.py)."""
import os
import numpy as np

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Saved", "Textures")
os.makedirs(OUT, exist_ok=True)
N = 512
rng = np.random.default_rng(7)


def filtered_noise(lo, hi, power):
    """periodic noise: random spectrum kept between wave numbers lo..hi with 1/k^power falloff"""
    k = np.fft.fftfreq(N) * N
    kx, ky = np.meshgrid(k, k)
    kr = np.sqrt(kx ** 2 + ky ** 2)
    spec = (rng.normal(size=(N, N)) + 1j * rng.normal(size=(N, N)))
    w = np.where((kr >= lo) & (kr <= hi), 1.0 / np.maximum(kr, 1.0) ** power, 0.0)
    f = np.real(np.fft.ifft2(spec * w))
    return (f - f.mean()) / (f.std() + 1e-9)


def save(name, rgb):
    """raw 8-bit RGB next to the png path; Tools/swamp_v2.py (Pillow) turns it into the PNG"""
    raw = (np.clip(rgb, 0, 1) * 255.0 + 0.5).astype(np.uint8)
    path = os.path.join(OUT, name + ".rgb")
    with open(path, "wb") as f:
        f.write(raw.tobytes())
    print("WROTE", path, raw.shape)


# ripples: a few long soft swells + small capillary ripples, all periodic
h = 0.6 * filtered_noise(3, 9, 1.0) + 0.35 * filtered_noise(10, 28, 1.3) + 0.12 * filtered_noise(30, 70, 1.5)
s = 2.2
dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5 * s
dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5 * s
n = np.stack([-dx, -dy, np.ones_like(h)], -1)
n /= np.linalg.norm(n, axis=-1, keepdims=True)
save("T_Ripple_N", n * 0.5 + 0.5)

# mist: soft billows, 0..1
m = 0.7 * filtered_noise(2, 6, 0.5) + 0.3 * filtered_noise(6, 16, 1.0)
m = (m - m.min()) / (m.max() - m.min())
save("T_MistNoise", np.repeat(m[..., None], 3, -1))
