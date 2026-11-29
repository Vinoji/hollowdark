"""Original music for the opening comic, synthesized with numpy (no samples):
  M_Sorrow   the brother-and-sister theme: slow piano over soft strings, A minor, 66 bpm, seamless loop.
  M_Gameplay quiet epic underscore while playing: low strings, choir swells, distant drums, a lonely piano motif,
             D minor, 72 bpm, seamless loop.
  M_Villain  the villain theme: taiko-style drums, low brass, a dark choir pad and a driving string ostinato,
             D minor, 92 bpm, seamless loop.
Writes Saved/IntroMusic/*.wav (44.1 kHz, 16-bit stereo); imported by Tools/intro_import.py.
Run with a python that has numpy, e.g. Blender's:  "<Blender>/5.2/python/bin/python.exe" Tools/make_intro_music.py"""
import os
import wave

import numpy as np

SR = 44100
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "Saved", "IntroMusic")
rng = np.random.default_rng(5)


def hz(note):
    """'A4', 'C#3', 'Eb2' -> frequency."""
    names = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
    n = names[note[0]]
    i = 1
    if note[1] in "#b":
        n += 1 if note[1] == "#" else -1
        i = 2
    octave = int(note[i:])
    return 440.0 * 2 ** ((n + 12 * (octave + 1) - 69) / 12)


def lowpass(x, cutoff, order=2):
    """Smooth low-pass in the frequency domain (fine for whole buffers)."""
    X = np.fft.rfft(x, axis=0)
    f = np.fft.rfftfreq(x.shape[0], 1 / SR)
    g = 1 / np.sqrt(1 + (f / cutoff) ** (2 * order))
    return np.fft.irfft(X * (g[:, None] if x.ndim == 2 else g), n=x.shape[0], axis=0)


def env(n, a, d, s, r, total):
    """ADSR in seconds; total = note length incl. release."""
    t = np.arange(int(total * SR)) / SR
    e = np.where(t < a, t / max(a, 1e-4), 1.0)
    e = np.where(t >= a, np.maximum(s, 1 - (1 - s) * (t - a) / max(d, 1e-4)), e)
    rel_start = total - r
    e = np.where(t > rel_start, e * np.maximum(0, 1 - (t - rel_start) / max(r, 1e-4)), e)
    return e


def place(buf, sig, start, pan=0.0, gain=1.0):
    i = int(start * SR)
    j = min(len(buf), i + len(sig))
    if j <= i:
        return
    l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    buf[i:j, 0] += sig[: j - i] * gain * l
    buf[i:j, 1] += sig[: j - i] * gain * r


def wrap_place(buf, sig, start, pan=0.0, gain=1.0):
    """Place with wrap-around so tails ring into the start of the loop (seamless loop)."""
    n = len(buf)
    i = int(start * SR) % n
    k = 0
    while k < len(sig):
        j = min(n, i + len(sig) - k)
        l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
        buf[i:j, 0] += sig[k:k + j - i] * gain * l
        buf[i:j, 1] += sig[k:k + j - i] * gain * r
        k += j - i
        i = 0


# ---------------------------------------------------------------------------------------------- instruments
def piano(f, length, vel=1.0):
    t = np.arange(int(length * SR)) / SR
    out = np.zeros_like(t)
    for k in range(1, 9):
        fk = f * k * np.sqrt(1 + 0.0004 * k * k)                 # slight string inharmonicity
        if fk > 12000:
            break
        decay = 1.2 + 2.6 * k ** 0.9 / (1 + f / 600)
        out += np.sin(2 * np.pi * fk * t + rng.uniform(0, 6.28)) * np.exp(-t * decay) / k ** 1.1
    hammer = rng.standard_normal(len(t)) * np.exp(-t * 90) * 0.05
    out = out + lowpass(hammer, 2500)
    a = np.minimum(1, t / 0.004)
    tail = np.minimum(1, np.maximum(0, (length - t) / 0.25))
    return out * a * tail * vel * 0.32


def strings(f, length, bright=1800, vib=5.2):
    t = np.arange(int(length * SR)) / SR
    out = np.zeros_like(t)
    for det in (-0.006, -0.002, 0.003, 0.007):
        ph = 2 * np.pi * f * (1 + det) * t + 0.004 * np.sin(2 * np.pi * vib * t) * f / 40
        out += 2 * ((ph / (2 * np.pi)) % 1) - 1                  # saw
    out = lowpass(out, bright)
    return out * env(len(t), 0.9, 0.5, 0.85, 1.2, length) * 0.06


def brass(f, length, bright=900):
    t = np.arange(int(length * SR)) / SR
    out = np.zeros_like(t)
    for det in (-0.004, 0.0, 0.005):
        ph = f * (1 + det) * t
        out += 2 * (ph % 1) - 1
    # the brass "blat": brightness opens on the attack
    e = env(len(t), 0.06, 0.4, 0.75, 0.5, length)
    out = lowpass(out, bright) * 0.6 + lowpass(out, bright * 2.5) * 0.4 * np.exp(-t * 3)
    return np.tanh(out * 1.6) * e * 0.12


def choir(f, length):
    t = np.arange(int(length * SR)) / SR
    out = np.zeros_like(t)
    for det in (-0.008, -0.003, 0.0, 0.004, 0.009):
        vib = 0.003 * np.sin(2 * np.pi * (4.6 + det * 100) * t)
        ph = f * (1 + det) * t + np.cumsum(vib) * f / SR
        out += 2 * np.abs(2 * (ph % 1) - 1) - 1                  # triangle
    # "ah" formants: emphasise ~700 Hz and ~1200 Hz bands
    lo = lowpass(out, 1300) - lowpass(out, 500)
    out = lowpass(out, 600) * 0.6 + lo * 0.9
    return out * env(len(t), 1.2, 0.5, 0.9, 1.5, length) * 0.09


def taiko(length=1.2, pitch=58, vel=1.0):
    t = np.arange(int(length * SR)) / SR
    f = pitch * (1 + 1.6 * np.exp(-t * 28))
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 4.5)
    skin = lowpass(rng.standard_normal(len(t)), 900) * np.exp(-t * 30) * 0.9
    return np.tanh((body + skin) * 2.2) * vel * 0.5


def hit(length=2.5):
    """Big low boom + noise swell for downbeats."""
    t = np.arange(int(length * SR)) / SR
    f = 38 * (1 + 0.8 * np.exp(-t * 12))
    boom = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.0)
    noise = lowpass(rng.standard_normal(len(t)), 400) * np.exp(-t * 3)
    return np.tanh((boom + noise * 0.5) * 2) * 0.55


def reverb(x, seconds=2.8, mix=0.3, bright=4500):
    n = int(seconds * SR)
    t = np.arange(n) / SR
    ir = rng.standard_normal((n, 2)) * np.exp(-t * 6.9 / seconds)[:, None]
    ir = lowpass(ir, bright)
    ir[: int(0.012 * SR)] = 0                                     # pre-delay
    ir /= np.sqrt((ir ** 2).sum(axis=0))
    L = len(x) + n
    size = 1 << int(np.ceil(np.log2(L)))
    wet = np.fft.irfft(np.fft.rfft(x, size, axis=0) * np.fft.rfft(ir, size, axis=0), size, axis=0)[:L]
    # fold the tail back onto the start so the loop stays seamless
    wet[: L - len(x)] += wet[len(x):]
    wet = wet[: len(x)]
    return x * (1 - mix) + wet * mix * 2.2


def master(x, peak=0.89):
    x = x - x.mean(axis=0)
    x = np.tanh(x / np.abs(x).max() * 1.3) / np.tanh(1.3)
    return x * peak


def save(name, x):
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, name + ".wav")
    d = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    with wave.open(p, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(d.tobytes())
    print("MUSIC", name, "%.1fs" % (len(x) / SR), p)


# ---------------------------------------------------------------------------------------------- the pieces
def sorrow():
    bpm, bars = 66, 16
    beat = 60 / bpm
    bar = beat * 4
    buf = np.zeros((int(bar * bars * SR), 2))
    prog = [("A2", ["A3", "C4", "E4"]), ("F2", ["F3", "A3", "C4"]), ("C3", ["G3", "C4", "E4"]), ("G2", ["G3", "B3", "D4"]),
            ("A2", ["A3", "C4", "E4"]), ("F2", ["F3", "A3", "C4"]), ("D2", ["F3", "A3", "D4"]), ("E2", ["E3", "G#3", "B3"])]
    # melody (note, beats), two phrases of 8 bars; the second answers the first
    mel = [("E5", 2), ("D5", 1), ("C5", 1), ("C5", 3), ("A4", 1), ("G4", 2), ("E5", 2), ("D5", 4),
           ("E5", 2), ("F5", 1), ("E5", 1), ("C5", 3), ("B4", 1), ("A4", 2), ("B4", 1), ("C5", 1), ("B4", 4),
           ("A4", 2), ("C5", 1), ("E5", 1), ("A5", 3), ("G5", 1), ("E5", 2), ("D5", 1), ("C5", 1), ("D5", 4),
           ("E5", 2), ("C5", 1), ("A4", 1), ("F4", 2), ("A4", 2), ("G#4", 2), ("B4", 2), ("A4", 4)]
    for b in range(bars):
        root, chord = prog[b % 8]
        t0 = b * bar
        wrap_place(buf, strings(hz(root), bar + 1.5, 900), t0, -0.3, 1.0)
        for i, n in enumerate(chord):
            wrap_place(buf, strings(hz(n), bar + 1.5, 1400), t0, (i - 1) * 0.5, 0.55)
        # left hand: broken chord in eighths
        arp = [root.replace("2", "3") if root[-1] == "2" else root] + chord + chord[::-1][1:2] + chord[:1] + chord[1:2] + chord[2:3]
        for k in range(8):
            n = arp[k % len(arp)]
            wrap_place(buf, piano(hz(n), 2.6, 0.45 + 0.1 * (k % 4 == 0)), t0 + k * beat / 2, -0.25, 1.0)
    t = 0.0
    for n, beats in mel:
        wrap_place(buf, piano(hz(n), beats * beat + 1.8, 0.95), t + 0.01, 0.2, 1.0)
        t += beats * beat
    buf = reverb(buf, 3.4, 0.38)
    return master(buf)


def villain():
    bpm, bars = 92, 16
    beat = 60 / bpm
    bar = beat * 4
    buf = np.zeros((int(bar * bars * SR), 2))
    # dark progression in D minor: i - bVI - bVII - i, then i - bII (phrygian menace) - bVI - V
    prog = [("D2", ["D3", "F3", "A3"]), ("Bb1", ["Bb2", "D3", "F3"]), ("C2", ["C3", "E3", "G3"]), ("D2", ["D3", "F3", "A3"]),
            ("D2", ["D3", "F3", "A3"]), ("Eb2", ["Eb3", "G3", "Bb3"]), ("Bb1", ["Bb2", "D3", "F3"]), ("A1", ["A2", "C#3", "E3"])]
    for b in range(bars):
        root, chord = prog[b % 8]
        t0 = b * bar
        loud = 0.7 if b < 4 else 1.0                              # builds after the first phrase
        # choir pad
        for i, n in enumerate(chord):
            wrap_place(buf, choir(hz(n), bar + 1.0), t0, (i - 1) * 0.6, 0.9 * loud)
        # low brass: long notes, with a fifth on top
        wrap_place(buf, brass(hz(root), bar * 0.95, 700), t0, -0.1, 1.1 * loud)
        wrap_place(buf, brass(hz(root) * 1.5, bar * 0.95, 900), t0, 0.15, 0.6 * loud)
        # string ostinato in sixteenths: root, root, fifth-ish, root, flat-second, root...
        pat = [0, 0, 7, 0, 1, 0, 8, 7]
        f0 = hz(root) * 2
        for k in range(16):
            semis = pat[k % 8]
            n = strings(f0 * 2 ** (semis / 12), beat / 4 * 0.9 + 0.12, 2600, 0)
            n *= np.exp(-np.arange(len(n)) / SR * 9)
            wrap_place(buf, n * 3.0, t0 + k * beat / 4, 0.35 if k % 2 else -0.35, 0.8 * loud)
        # drums: boom on 1, taiko pattern, flams before the bar
        wrap_place(buf, hit(), t0, 0.0, 1.0 * loud)
        for k, v in ((0, 1.0), (1.5, 0.6), (2, 0.85), (3, 0.7), (3.5, 0.55), (3.75, 0.5)):
            wrap_place(buf, taiko(1.0, 62 if k % 1 == 0 else 74, v), t0 + k * beat, rng.uniform(-0.3, 0.3), 0.9 * loud)
        if b % 4 == 3:                                            # a drum fill into the next phrase
            for k in range(8):
                wrap_place(buf, taiko(0.6, 80 + k * 3, 0.4 + k * 0.07), t0 + 2 * beat + k * beat / 4, 0.0, 0.8)
    # the brass horn call over the second half: D - A - Bb - A ... (a slow, menacing motif)
    call = [("D4", 2), ("A3", 1), ("Bb3", 1), ("A3", 4), ("D4", 2), ("F4", 1), ("E4", 1), ("Eb4", 2), ("D4", 2),
            ("D4", 2), ("A3", 1), ("Bb3", 1), ("A3", 4), ("F4", 2), ("E4", 2), ("C#4", 2), ("D4", 2)]
    t = bar * 8
    for n, beats in call:
        wrap_place(buf, brass(hz(n), beats * beat * 0.95 + 0.2, 1500), t, 0.0, 0.85)
        t += beats * beat
    buf = reverb(buf, 2.6, 0.3, 3500)
    return master(buf)


def gameplay():
    """Quiet epic underscore for play: slow low strings and choir swelling, distant drums, a lonely piano motif.
    Built to sit under the game's sounds at low volume."""
    bpm, bars = 72, 24
    beat = 60 / bpm
    bar = beat * 4
    buf = np.zeros((int(bar * bars * SR), 2))
    prog = [("D2", ["D3", "F3", "A3"]), ("Bb1", ["Bb2", "D3", "F3"]), ("F2", ["F3", "A3", "C4"]), ("C2", ["C3", "E3", "G3"]),
            ("D2", ["D3", "F3", "A3"]), ("Bb1", ["Bb2", "D3", "F3"]), ("G1", ["G2", "Bb2", "D3"]), ("A1", ["A2", "C#3", "E3"])]
    for b in range(bars):
        root, chord = prog[b % 8]
        t0 = b * bar
        swell = 0.55 + 0.45 * np.sin(np.pi * (b % 8) / 8)      # each 8-bar phrase rises and falls
        wrap_place(buf, strings(hz(root), bar + 2.0, 700), t0, -0.2, 1.3 * swell)
        for i, n in enumerate(chord):
            wrap_place(buf, strings(hz(n), bar + 2.0, 1200), t0, (i - 1) * 0.6, 0.6 * swell)
        if b >= 8:
            for i, n in enumerate(chord):
                wrap_place(buf, choir(hz(n) * 2, bar + 1.5), t0, (1 - i) * 0.5, 0.55 * swell)
        # distant drums: a soft boom on 1, taiko on 3 (heavier in the last phrase)
        wrap_place(buf, lowpass(hit(), 300), t0, 0.0, 0.5 * swell)
        wrap_place(buf, lowpass(taiko(1.0, 55, 0.6), 500), t0 + 2 * beat, 0.1, 0.5 * (1.4 if b >= 16 else 1.0))
        if b >= 16 and b % 2 == 1:
            for k in range(4):
                wrap_place(buf, lowpass(taiko(0.6, 70, 0.35 + 0.1 * k), 600), t0 + 3 * beat + k * beat / 4, 0.0, 0.5)
    # a lonely piano motif every 4 bars, answered an octave down
    motif = [("A4", 1), ("D5", 1), ("F5", 2), ("E5", 1), ("C5", 1), ("D5", 2)]
    for start_bar, octave in ((0, 0), (4, -1), (12, 0), (20, -1)):
        t = start_bar * bar
        for n, beats in motif:
            f = hz(n) * (0.5 if octave else 1.0)
            wrap_place(buf, piano(f, beats * beat + 2.0, 0.6), t, 0.25, 0.8)
            t += beats * beat
    buf = reverb(buf, 4.0, 0.45, 3000)
    return master(buf, 0.8)


if __name__ == "__main__":
    save("M_Sorrow", sorrow())
    save("M_Villain", villain())
    save("M_Gameplay", gameplay())
