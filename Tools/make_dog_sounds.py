"""Hound / sentry dog sounds into Saved/Audio (pure Python synthesis, no downloads):
  S_DogBark1/2/3 - single barks (pulse train with a falling pitch through throat formants + breath noise)
  S_DogGrowl     - a long low growl (rough, slow swell): he has noticed something
  S_DogPant      - quiet panting while he patrols
  S_DogBite      - the catch: jaws snap, then a snarling shake
Tools/sound_import.py imports them; Tools/lf_enemies.py gives them to the dogs."""
import math, random, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_sounds import write, lowpass, highpass, thud, OUT

SR = 44100


def resonate(x, f, r):
    """Two-pole resonator (one formant)."""
    w = 2 * math.pi * f / SR
    a1, a2 = 2 * r * math.cos(w), -r * r
    y1 = y2 = 0.0
    out = []
    g = 1 - r
    for v in x:
        y = g * v + a1 * y1 + a2 * y2
        y2, y1 = y1, y
        out.append(y)
    return out


def throat(src, formants):
    out = [0.0] * len(src)
    for f, r, g in formants:
        for i, v in enumerate(resonate(src, f, r)):
            out[i] += g * v
    return out


def voice(dur, f0, rnd, jitter=0.03, rough=0.0, rough_hz=30.0, breath=0.25):
    """Glottal pulse train: f0(t) in Hz; rough = depth of a sub-audio amplitude flutter (growl)."""
    n = int(SR * dur)
    out = []
    ph = 0.0
    jit = 0.0
    for i in range(n):
        t = i / SR
        if i % 64 == 0:
            jit = rnd.uniform(-jitter, jitter)
        ph += f0(t) * (1 + jit) / SR
        p = ph % 1.0
        pulse = (1 - p) ** 3 * 2 - 0.5                      # sharp closing pulse: lots of harmonics
        am = 1.0 - rough * (0.5 + 0.5 * math.sin(2 * math.pi * rough_hz * t + 3 * math.sin(2 * math.pi * 3.1 * t)))
        out.append(pulse * am + breath * (rnd.random() * 2 - 1))
    return out


def bark(seed, f_hi, f_lo, dur=0.24, size=1.0):
    rnd = random.Random(seed)
    src = voice(dur, lambda t: f_lo + (f_hi - f_lo) * math.exp(-t * 14), rnd, jitter=0.05, rough=0.35, rough_hz=55, breath=0.45)
    y = throat(src, ((620 / size, 0.985, 1.0), (1250 / size, 0.98, 0.8), (2500 / size, 0.97, 0.45), (3600, 0.96, 0.2)))
    n = len(y)
    for i in range(n):
        t = i / SR
        env = min(1.0, t / 0.008) * math.exp(-max(0.0, t - 0.05) * 16) * min(1.0, (dur - t) / 0.02)
        y[i] *= env
    return y


def growl(seed, dur=1.7):
    rnd = random.Random(seed)
    src = voice(dur, lambda t: 78 + 10 * math.sin(2 * math.pi * 0.7 * t) + 6 * math.sin(2 * math.pi * 5.3 * t), rnd,
                jitter=0.09, rough=0.75, rough_hz=27, breath=0.3)
    y = throat(src, ((380, 0.99, 1.0), (900, 0.985, 0.6), (2100, 0.97, 0.25)))
    for i in range(len(y)):
        t = i / SR
        y[i] *= min(1.0, t / 0.35) * min(1.0, (dur - t) / 0.4) * (0.8 + 0.2 * math.sin(2 * math.pi * 1.3 * t))
    return y


def pant(seed, dur=1.6):
    rnd = random.Random(seed)
    n = int(SR * dur)
    noise = [rnd.random() * 2 - 1 for _ in range(n)]
    y = throat(noise, ((1400, 0.96, 1.0), (2600, 0.95, 0.5)))
    y = highpass(y, 0.05)
    for i in range(n):
        t = i / SR
        c = math.sin(2 * math.pi * 3.6 * t)
        breath = max(0.0, c) ** 1.5 + 0.55 * max(0.0, -c) ** 2      # out (louder), in (softer)
        y[i] *= breath * min(1.0, t / 0.1) * min(1.0, (dur - t) / 0.15)
    return y


def bite(seed, dur=1.3):
    rnd = random.Random(seed)
    n = int(SR * dur)
    out = [0.0] * n
    snap = highpass([rnd.random() * 2 - 1 for _ in range(int(SR * 0.05))], 0.3)      # teeth
    for i, v in enumerate(snap):
        out[i] += 1.4 * v * math.exp(-i / SR * 90)
    for i, v in enumerate(thud(SR, 0.35, 3.0, 5)):
        if i < n:
            out[i] += 0.8 * v
    src = voice(dur - 0.06, lambda t: 115 + 30 * math.sin(2 * math.pi * 9 * t), rnd, jitter=0.1, rough=0.85, rough_hz=38, breath=0.5)
    y = throat(src, ((520, 0.985, 1.0), (1150, 0.98, 0.8), (2400, 0.97, 0.4)))
    off = int(SR * 0.06)
    for i, v in enumerate(y):
        t = i / SR
        shake = 0.55 + 0.45 * math.sin(2 * math.pi * 11 * t) ** 2          # the head shaking the catch
        env = min(1.0, t / 0.04) * min(1.0, (dur - 0.06 - t) / 0.3)
        out[off + i] += 1.1 * v * shake * env
    return out


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    write("S_DogBark1", bark(1, 330, 190), SR, 0.9)
    write("S_DogBark2", bark(2, 300, 170, 0.27, 1.08), SR, 0.9)
    write("S_DogBark3", bark(3, 360, 205, 0.21, 0.95), SR, 0.85)
    write("S_DogGrowl", growl(4), SR, 0.8)
    write("S_DogPant", pant(5), SR, 0.5)
    write("S_DogBite", bite(6), SR, 0.95)
