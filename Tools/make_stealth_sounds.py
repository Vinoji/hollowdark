"""Hunter sounds into Saved/Audio:
  S_Spotted - he sees you: a harsh low brass-like stab with a rising scrape on top
  S_Caught  - he grabs you: a heavy thump and a low swell
  S_Chase   - looping tense pulse (not used yet)"""
import math, random, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_sounds import write, lowpass, thud, OUT

r = random.Random(5)


def spotted(sr, dur):
    n = int(sr * dur)
    out = [0.0] * n
    # detuned low saw stack (C#2 + G2: a tritone) with a fast attack
    for f in (69.3, 69.9, 98.0, 98.7, 138.6):
        ph = r.uniform(0, 1)
        for i in range(n):
            t = i / sr
            env = min(1.0, t / 0.015) * math.exp(-t * 1.6)
            p = (f * t + ph) % 1.0
            out[i] += 0.25 * env * (2 * p - 1)
    out = lowpass(out, 0.12)
    # rising high scrape (noise through a moving resonance)
    y1 = y2 = 0.0
    for i in range(n):
        t = i / sr
        fc = 1200 + 2600 * min(1.0, t / dur)
        w = 2 * math.pi * fc / sr
        a = 0.06
        x = r.random() * 2 - 1
        y1 += w * (x - y1 - a * y2) * 0.5
        y2 += w * y1
        env = min(1.0, t / 0.05) * math.exp(-t * 2.2)
        out[i] += 0.5 * env * y2
    # boom
    for i, v in enumerate(thud(sr, 0.9, 3.0, 9)):
        out[i] += 0.5 * v
    return out


def caught(sr, dur):
    n = int(sr * dur)
    out = [0.0] * n
    for i, v in enumerate(thud(sr, 0.7, 2.6, 21)):
        out[i] += v
    for f in (55.0, 55.6, 82.4):
        for i in range(n):
            t = i / sr
            env = min(1.0, t / 0.4) * math.exp(-t * 1.1)
            out[i] += 0.35 * env * math.sin(2 * math.pi * f * t)
    return out


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    write("S_Spotted", spotted(44100, 1.8), 44100, 0.9)
    write("S_Caught", caught(44100, 2.2), 44100, 0.9)
