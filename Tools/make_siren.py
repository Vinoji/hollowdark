"""Synthesises Saved/Audio/S_Siren.wav: a low impact hit + a distant two-tone wailing siren (3.4 s, mono 44.1 kHz)."""
import math, random, struct, wave, os
SR, DUR = 44100, 3.4
N = int(SR * DUR)
rnd = random.Random(7)
out = [0.0] * N
ph = 0.0
for i in range(N):
    t = i / SR
    # wail: pitch glides 420 -> 760 Hz and back, 1.3 s per cycle
    f = 420 + 340 * (0.5 - 0.5 * math.cos(2 * math.pi * t / 1.3))
    ph += 2 * math.pi * f / SR
    tone = math.sin(ph) + 0.35 * math.sin(2 * ph) + 0.18 * math.sin(3 * ph)
    env = min(1.0, t / 0.25) * min(1.0, (DUR - t) / 0.9)
    s = 0.32 * tone * env
    # impact: low thump with noise at the start
    if t < 0.8:
        k = math.exp(-t * 6)
        s += 0.9 * k * math.sin(2 * math.pi * (55 - 20 * t) * t) + 0.25 * k * k * (rnd.random() * 2 - 1)
    out[i] = s
# distance: simple echoes + low-pass
for d, g in ((0.19, 0.45), (0.37, 0.3), (0.61, 0.18)):
    o = int(d * SR)
    for i in range(N - 1, o - 1, -1):
        out[i] += g * out[i - o]
lp, a = 0.0, 0.35
for i in range(N):
    lp += a * (out[i] - lp)
    out[i] = lp
peak = max(abs(v) for v in out)
os.makedirs("Saved/Audio", exist_ok=True)
with wave.open("Saved/Audio/S_Siren.wav", "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(b"".join(struct.pack("<h", int(32767 * 0.85 * v / peak)) for v in out))
print("wrote", N, "samples")
