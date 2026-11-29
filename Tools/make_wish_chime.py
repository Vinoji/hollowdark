"""S_WishChime: the soft "make a wish" chime for a shooting star (pure Python, no downloads). A quick rising
sparkle of glassy bell notes (E major add 9) over a faint shimmer, about 2.6 s, quiet tail. Saved/Audio/S_WishChime.wav."""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(__file__))
from make_sounds import write, lowpass, OUT

SR = 44100
rnd = random.Random(77)


def chime(dur=2.6):
    n = int(SR * dur)
    out = [0.0] * n
    notes = ((0.00, 1318.5, 0.9), (0.07, 1661.2, 0.8), (0.14, 1975.5, 0.75), (0.21, 2489.0, 0.6), (0.30, 2637.0, 0.5))
    for start, f, a in notes:
        for i in range(int(start * SR), n):
            t = i / SR - start
            att = min(1.0, t / 0.004)
            out[i] += a * att * math.exp(-t * 2.6) * (math.sin(2 * math.pi * f * t)
                                                        + 0.35 * math.sin(2 * math.pi * f * 2.0 * t) * math.exp(-t * 5)
                                                        + 0.15 * math.sin(2 * math.pi * f * 3.01 * t) * math.exp(-t * 9))
    for _ in range(40):                                        # a faint glittery shimmer under the notes
        s = rnd.uniform(0.05, 1.3)
        f = rnd.uniform(3000, 6000)
        a = rnd.uniform(0.04, 0.1) * (1.0 - s / 1.6)
        for i in range(int(s * SR), min(n, int((s + 0.25) * SR))):
            t = i / SR - s
            out[i] += a * math.exp(-t * 18) * math.sin(2 * math.pi * f * t)
    for i in range(n):                                         # fade the very end to silence
        t = i / SR
        out[i] *= min(1.0, (dur - t) / 0.4)
    return lowpass(out, 0.6)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    write("S_WishChime", chime(), SR, 0.7)
