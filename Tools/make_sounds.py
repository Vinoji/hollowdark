"""Synthesises the level's sounds into Saved/Audio (pure Python, no downloads):
  S_WadeStep  - a step through shallow water        S_WaterLand - landing in water (big splash)
  S_LandStep  - a soft step on wet ground            S_LandThud  - landing on ground
  S_Wind      - looping wind with slow gusts         S_Night     - looping crickets + far frogs
  S_Hum       - looping low electrical drone (placed at the compound)
Loops are cross-faded end-to-start so they repeat without a click."""
import math, random, struct, wave, os

OUT = os.path.join(os.path.dirname(__file__), "..", "Saved", "Audio")
rnd = random.Random(11)


def write(name, data, sr, peak=0.85):
    m = max(abs(v) for v in data) or 1.0
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(b"".join(struct.pack("<h", int(32767 * peak * v / m)) for v in data))
    print("wrote", name, round(len(data) / sr, 2), "s")


def lowpass(data, a):
    y, out = 0.0, []
    for v in data:
        y += a * (v - y); out.append(y)
    return out


def highpass(data, a):
    lp = lowpass(data, a)
    return [v - l for v, l in zip(data, lp)]


def loop(data, sr, fade):
    """Cross-fade the last `fade` seconds onto the start so the sound loops seamlessly."""
    f = int(fade * sr)
    body = data[:-f]
    tail = data[-f:]
    for i in range(f):
        g = i / f
        body[i] = body[i] * g + tail[i] * (1 - g)
    return body


def bubble(out, sr, start, f0, amp, tau):
    """One water bubble: a short sine whose pitch rises as it decays (what makes water sound like water)."""
    n = len(out)
    ph = 0.0
    for i in range(int(start * sr), min(n, int((start + tau * 5) * sr))):
        t = i / sr - start
        f = f0 * (1.0 + 2.5 * t / (tau * 5))
        ph += 2 * math.pi * f / sr
        out[i] += amp * math.sin(ph) * math.exp(-t / tau) * min(1.0, t / 0.002)


def splash(sr, dur, size, seed):
    """Wading step / landing: a soft low slosh (the leg pushing water) plus a cloud of small bubbles and drips."""
    r = random.Random(seed)
    n = int(sr * dur)
    # slosh: heavily filtered noise, slow swell and fall
    noise = lowpass(lowpass([r.random() * 2 - 1 for _ in range(n)], 0.035 * size ** 0.3), 0.08)
    out = []
    for i in range(n):
        t = i / sr
        env = (t / 0.04 if t < 0.04 else math.exp(-(t - 0.04) * 7 / size))
        out.append(6.0 * noise[i] * env)
    # bubbles: most right after the leg moves, a few late drips
    for k in range(int(26 * size)):
        start = abs(r.gauss(0.05, 0.06 * size))
        f0 = r.uniform(350, 1300) / size ** 0.4
        bubble(out, sr, start, f0, r.uniform(0.08, 0.22) * (600 / f0) ** 0.5, r.uniform(0.012, 0.03))
    for k in range(int(5 * size)):
        bubble(out, sr, r.uniform(0.18, dur - 0.1), r.uniform(900, 1800), r.uniform(0.04, 0.09), r.uniform(0.01, 0.02))
    return lowpass(out, 0.5)


def thud(sr, dur, size, seed):
    r = random.Random(seed)
    n = int(sr * dur)
    noise = lowpass([r.random() * 2 - 1 for _ in range(n)], 0.08)
    out, ph = [], 0.0
    for i in range(n):
        t = i / sr
        ph += 2 * math.pi * (85 - 40 * t / dur) / sr
        env = min(1.0, t / 0.004) * math.exp(-t * (28 / size))
        out.append(env * (0.8 * math.sin(ph) + 2.5 * noise[i]))
    return out


def wind(sr, dur):
    n = int(sr * dur)
    white = [rnd.random() * 2 - 1 for _ in range(n)]
    y1 = y2 = 0.0
    out = []
    for i in range(n):
        t = i / sr
        gust = 0.55 + 0.25 * math.sin(2 * math.pi * t / 7.3) + 0.2 * math.sin(2 * math.pi * t / 3.1 + 1.3)
        a = 0.004 + 0.02 * gust * gust          # brighter while it gusts
        y1 += a * (white[i] - y1)
        y2 += a * (y1 - y2)
        out.append(y2 * (0.4 + gust))
    return out


def night(sr, dur):
    n = int(sr * dur)
    out = [0.0] * n
    # crickets: 4-6 kHz chirps made of 3 quick pulses, each cricket has its own pitch and rhythm
    for c, (freq, every, amp) in enumerate(((4300, 0.82, 1.0), (4900, 1.13, 0.6), (3900, 0.97, 0.4))):
        t0 = rnd.uniform(0, every)
        while t0 < dur - 0.2:
            for p in range(3):
                ps = t0 + p * 0.035
                for i in range(int(ps * sr), min(n, int((ps + 0.025) * sr))):
                    tt = i / sr - ps
                    out[i] += amp * 0.12 * math.sin(2 * math.pi * freq * i / sr) * math.sin(math.pi * tt / 0.025)
            t0 += every * rnd.uniform(0.85, 1.2)
    # far frogs: low croaks (pulsed 140 Hz with harmonics), muffled
    frog = [0.0] * n
    t0 = 1.2
    while t0 < dur - 0.6:
        f0 = rnd.uniform(120, 170)
        length = rnd.uniform(0.25, 0.45)
        for i in range(int(t0 * sr), min(n, int((t0 + length) * sr))):
            tt = i / sr - t0
            puls = 0.5 + 0.5 * math.sin(2 * math.pi * 22 * tt)
            env = math.sin(math.pi * tt / length)
            ph = 2 * math.pi * f0 * i / sr
            frog[i] += env * puls * (math.sin(ph) + 0.5 * math.sin(2 * ph) + 0.3 * math.sin(3 * ph))
        t0 += rnd.uniform(1.5, 3.5)
    frog = lowpass(frog, 0.12)
    return [a + 0.35 * b for a, b in zip(out, frog)]


def hum(sr, dur):
    # all partials are whole multiples of 1/dur Hz so the loop is seamless by itself
    n = int(sr * dur)
    out = []
    for i in range(n):
        t = i / sr
        beat = 0.8 + 0.2 * math.sin(2 * math.pi * t / dur * 4)
        s = (math.sin(2 * math.pi * 55 * t) + 0.6 * math.sin(2 * math.pi * 110.25 * t)
             + 0.25 * math.sin(2 * math.pi * 165 * t) + 0.08 * math.sin(2 * math.pi * 330.5 * t))
        out.append(s * beat)
    return out


def scrape(sr, dur):
    """Wood dragging on wet concrete: gritty low noise with irregular judder."""
    n = int(sr * dur)
    noise = lowpass(highpass([rnd.random() * 2 - 1 for _ in range(n)], 0.02), 0.18)
    out = []
    for i in range(n):
        t = i / sr
        judder = 0.6 + 0.4 * abs(math.sin(2 * math.pi * 7 * t)) * (0.7 + 0.3 * math.sin(2 * math.pi * 1.5 * t))
        out.append(noise[i] * judder + 0.15 * math.sin(2 * math.pi * 62 * t) * judder)
    return out


def end_sting(sr, dur):
    """Ending chord: a slow, slightly detuned pad (A minor add 9) and two soft bell notes."""
    n = int(sr * dur)
    out = [0.0] * n
    for f, a in ((110.0, 1.0), (164.8, 0.7), (246.9, 0.5), (261.6, 0.45), (329.6, 0.25)):
        for det in (-0.6, 0.6):
            ph = rnd.uniform(0, 6.28)
            for i in range(n):
                t = i / sr
                env = min(1.0, t / 2.5) * min(1.0, (dur - t) / 4.0)
                out[i] += a * env * 0.2 * math.sin(2 * math.pi * (f + det) * t + ph + 0.3 * math.sin(2 * math.pi * 0.2 * t))
    for start, f in ((2.6, 987.8), (4.4, 659.3)):
        for i in range(int(start * sr), n):
            t = i / sr - start
            out[i] += 0.18 * math.exp(-t * 0.9) * (math.sin(2 * math.pi * f * t) + 0.3 * math.sin(2 * math.pi * f * 2.76 * t) * math.exp(-t * 3))
    return lowpass(out, 0.4)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    SR = 44100
    write("S_WadeStep", splash(SR, 0.6, 1.0, 1), SR, 0.7)
    write("S_WaterLand", splash(SR, 1.1, 2.0, 2), SR, 0.9)
    write("S_LandStep", thud(SR, 0.16, 0.8, 3), SR, 0.6)
    write("S_LandThud", thud(SR, 0.35, 1.8, 4), SR, 0.85)
    AR = 22050
    write("S_Wind", loop(wind(AR, 21.0), AR, 1.5), AR, 0.8)
    write("S_Night", loop(night(AR, 14.0), AR, 1.0), AR, 0.7)
    write("S_Hum", hum(AR, 8.0), AR, 0.7)
    write("S_EndSting", end_sting(AR, 12.0), AR, 0.8)
    write("S_Scrape", loop(scrape(AR, 2.6), AR, 0.4), AR, 0.7)
