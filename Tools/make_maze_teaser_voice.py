"""Voice-over for the Lost Maze teaser, spoken offline by Piper neural voices (C:/Users/vinov/Tools/piper-voices):
narrator = en_GB alan (slow, low), Leo = en_US joe (pitched up a little, younger), Mia = en_US amy (pitched up a little).
Writes Saved/MazeTeaser/vo/<id>.wav (mono 22050 Hz) and vo/lines.json {id: seconds}.
Run: C:/Users/vinov/Tools/piper-venv/Scripts/python.exe Tools/make_maze_teaser_voice.py"""
import json
import os
import wave

import numpy as np
from piper import PiperVoice, SynthesisConfig

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "Saved", "MazeTeaser", "vo")
VOICES = "C:/Users/vinov/Tools/piper-voices/"
os.makedirs(OUT, exist_ok=True)

# id: (speaker, text)
LINES = {
    "n1": ("narr", "High in the mountains, far from any town, two friends made camp for the night."),
    "m1": ("mia", "No signal, no people... just us, and the stars."),
    "n2": ("narr", "Then the wind stopped. And above the peak... the clouds began to glow."),
    "m2": ("mia", "Leo... something is up there."),
    "n3": ("narr", "A giant of living stone stepped down from the clouds. The Master of the Mountain."),
    "m3": ("mia", "Leo! Help me!"),
    "n4": ("narr", "It took her down the mountain, into the mouth of an ancient maze."),
    "l1": ("leo", "Hold on, Mia. I'm coming."),
    "n5": ("narr", "Stone guards. Ancient traps. Stay out of their light."),
    "l2": ("leo", "Run!"),
    "n6": ("narr", "Lost Maze. Nightmare Mountain. Coming soon."),
}
SPEAKERS = {
    #        model                 length  pitch  noise
    "narr": ("en_GB-alan-medium", 1.18, 0.94, 0.6),
    "leo": ("en_US-joe-medium", 1.0, 1.10, 0.667),
    "mia": ("en_US-amy-medium", 1.0, 1.08, 0.667),
}
loaded = {}
durs = {}
for lid, (who, txt) in LINES.items():
    model, length, pitch, noise = SPEAKERS[who]
    if model not in loaded:
        loaded[model] = PiperVoice.load(VOICES + model + ".onnx")
    v = loaded[model]
    cfg = SynthesisConfig(length_scale=length * pitch, noise_scale=noise)    # longer by the pitch factor, then resampled
    chunks = [c.audio_int16_array for c in v.synthesize(txt, syn_config=cfg)]
    a = np.concatenate(chunks).astype(np.float64)
    sr = v.config.sample_rate
    if pitch != 1.0:                                                         # pitch shift: play it faster (or slower)
        n = int(len(a) / pitch)
        a = np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a)
    a = a / max(1.0, np.abs(a).max()) * 30000
    with wave.open(os.path.join(OUT, lid + ".wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(a.astype(np.int16).tobytes())
    durs[lid] = round(len(a) / sr, 3)
    print("VO", lid, who, durs[lid])
json.dump(dict(rate=sr, durs=durs, text={k: t for k, (_, t) in LINES.items()}), open(os.path.join(OUT, "lines.json"), "w"), indent=1)
print("VO_DONE")
