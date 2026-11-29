"""Blender script: the human hunters' night-vision goggles (glowing eyes for the mannequin hunters).
Two lens tubes on a frame with side straps; the outer part of each lens is the "Glow2" slot, so the light shows from
the front AND from the side (the game camera). Origin = between the eyes on the face, +X forward, +Z up, metres.
Exports Saved/HunterGoggles/SM_HunterGoggles.fbx; Tools/hunter_eyes.py imports it and fits it to every human hunter.
Run: blender -b -P Tools/blender_hunter_goggles.py"""
import os

_here = os.path.dirname(os.path.abspath(__file__))
_code = open(os.path.join(_here, "blender_lost_forest.py"), encoding="utf-8").read()
exec(_code[:_code.index("# ================================================================ export everything")])

OUT = os.path.join(os.path.dirname(_here), "Saved", "HunterGoggles")
os.makedirs(OUT, exist_ok=True)

k = Kit()  # noqa: F821
k.box((-0.005, 0, 0.0), (0.03, 0.15, 0.04))                               # frame across the eyes
for sy in (-1, 1):
    cyl(k, (0.0, sy * 0.036, 0.0), (0.022, sy * 0.036, 0.0), 0.027, sides=8)          # dark lens housing
    cyl(k, (0.022, sy * 0.036, 0.0), (0.05, sy * 0.036, 0.0), 0.024, sides=8, slot=LIGHT)   # glowing lens
    cyl(k, (0.05, sy * 0.036, 0.0), (0.056, sy * 0.036, 0.0), 0.028, sides=8)         # thin hood rim
    k.box((-0.07, sy * 0.083, 0.005), (0.15, 0.014, 0.03), rot=(0, 0, R(sy * -8)))     # side strap  # noqa: F821
k.box((0.0, 0, 0.032), (0.035, 0.05, 0.03))                               # mount on the forehead
k.export("SM_HunterGoggles")
print("GOGGLES_DONE")
