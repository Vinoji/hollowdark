"""Chapter 3 giant walker sounds into Saved/Audio (pure Python synthesis, original, no downloads):
  S_WalkerHum     a deep slow mechanical drone, seamless loop (Tools/sound_import.py marks it looping)
  S_WalkerCreak1/2 a leg lifting: a strained metal groan sliding in pitch, a servo whine, a soft far thud at the end
Played by AHollowWalker (Source/Hollowlight/HollowWalker.cpp)."""
import math, random, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_sounds import write, lowpass, highpass, loop, OUT

SR = 32000


def walker_hum(dur=8.0):
    r = random.Random(5)
    n = int(SR * dur)
    rumble = lowpass(lowpass([r.random() * 2 - 1 for _ in range(n)], 0.008), 0.02)
    out = []
    for i in range(n):
        t = i / SR
        swell = 0.75 + 0.25 * math.sin(2 * math.pi * 0.25 * t)          # 2 swells in the loop
        throb = 0.85 + 0.15 * math.sin(2 * math.pi * 1.5 * t)
        s = (math.sin(2 * math.pi * 41.0 * t) * 0.55 + math.sin(2 * math.pi * 61.5 * t) * 0.3 * throb
             + math.sin(2 * math.pi * 82.0 * t + 0.7) * 0.18 + math.sin(2 * math.pi * 123.0 * t) * 0.06 * swell)
        out.append(s * swell + 6.0 * rumble[i])
    return loop(out, SR, 1.5)


def creak(seed, dur=2.2):
    r = random.Random(seed)
    n = int(SR * dur)
    f0, f1 = r.uniform(95, 120), r.uniform(150, 190)
    noise = highpass([r.random() * 2 - 1 for _ in range(n)], 0.05)
    out, ph, ph2 = [], 0.0, 0.0
    for i in range(n):
        t = i / SR
        u = t / dur
        f = f0 + (f1 - f0) * math.sin(min(u / 0.7, 1.0) * math.pi / 2) + 6 * math.sin(2 * math.pi * 7.3 * t)
        ph += f / SR
        saw = 2 * (ph % 1.0) - 1                                          # the groan: a rough saw, stick-slip
        stick = 0.6 + 0.4 * (1 if math.sin(2 * math.pi * 23 * t + r.random() * 0.3) > 0 else 0)
        env = min(u / 0.08, 1.0) * max(0.0, 1 - max(0.0, u - 0.6) / 0.35)
        ph2 += (900 - 300 * u) / SR                                       # servo whine
        whine = math.sin(2 * math.pi * ph2) * 0.12 * env
        thud = 0.0
        if u > 0.82:                                                     # foot back down, far away
            tt = t - 0.82 * dur
            thud = math.sin(2 * math.pi * 48 * tt) * math.exp(-tt * 9) * 0.9
        out.append(saw * 0.35 * env * stick + noise[i] * 0.05 * env + whine + thud)
    return lowpass(out, 0.25)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    write("S_WalkerHum", walker_hum(), SR, 0.8)
    write("S_WalkerCreak1", creak(11), SR, 0.8)
    write("S_WalkerCreak2", creak(23), SR, 0.8)
    print("WALKER SOUNDS OK")
