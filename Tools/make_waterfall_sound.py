"""S_Waterfall into Saved/Audio: a seamless loop of falling water - a low rumble, a broad rush and a bright hiss
that swell slightly out of step (pure Python synthesis, no downloads). Tools/sound_import.py marks it looping."""
import math, random, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_sounds import write, lowpass, highpass, loop, OUT

SR = 32000


def waterfall(dur=7.0):
    r = random.Random(31)
    n = int(SR * dur)
    white = [r.random() * 2 - 1 for _ in range(n)]
    rumble = lowpass(lowpass(white, 0.012), 0.03)
    rush = highpass(lowpass(white, 0.22), 0.03)
    hiss = highpass(white, 0.35)
    out = []
    for i in range(n):
        t = i / SR
        a = 0.85 + 0.15 * math.sin(2 * math.pi * 0.31 * t)
        b = 0.8 + 0.2 * math.sin(2 * math.pi * 0.47 * t + 1.3)
        c = 0.7 + 0.3 * math.sin(2 * math.pi * 0.83 * t + 2.1)
        out.append(9.0 * rumble[i] * a + 1.0 * rush[i] * b + 0.22 * hiss[i] * c)
    return loop(out, SR, 1.2)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    write("S_Waterfall", waterfall(), SR, 0.8)
