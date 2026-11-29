"""S_WindGust into Saved/Audio: a breathy, airy wind rush with sand hiss, seamless loop (pure Python synthesis,
original). AHollowWindGusts (C++) swells its volume in step with the blowing sand of chapter 3."""
import math, random, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_sounds import write, lowpass, highpass, loop, OUT

SR = 32000


def gust(dur=9.0):
    r = random.Random(73)
    n = int(SR * dur)
    white = [r.random() * 2 - 1 for _ in range(n)]
    body = highpass(lowpass(lowpass(white, 0.06), 0.09), 0.004)      # the rush
    hiss = highpass(lowpass(white, 0.5), 0.2)                         # sand grains
    out = []
    for i in range(n):
        t = i / SR
        flutter = 0.75 + 0.25 * math.sin(2 * math.pi * 0.9 * t + math.sin(2 * math.pi * 0.23 * t) * 2)
        grains = 0.6 + 0.4 * math.sin(2 * math.pi * 3.1 * t) * math.sin(2 * math.pi * 0.41 * t)
        out.append(4.5 * body[i] * flutter + 0.12 * hiss[i] * grains)
    return loop(out, SR, 1.5)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    write("S_WindGust", gust(), SR, 0.8)
