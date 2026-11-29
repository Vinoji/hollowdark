"""Blender script: the bridge-winch puzzle props (same Kit and faceted look as blender_forest_props.py).
  SM_LP_LogBridge   7.8 m bridge of planks lashed on two logs; runs along X, origin at the TOP centre (walk surface z=0)
  SM_LP_Winch       wooden winch: two A-frame posts, rope drum across Y, rope coil; origin bottom centre
  SM_LP_WinchCrank  crank arm + handle (handle = Glow so it reads as "use me"); origin at the drum axis, turns about Y
  SM_LP_Rope        1 m rope (6-sided, radius 3 cm) along +Z from the origin; stretched in the game
Run: blender -b -P Tools/blender_bridge_winch.py"""
import math
import os
import random

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "blender_forest_props.py")
code = open(SRC, encoding="utf-8").read()
exec(code[:code.index("def bent(")])  # Kit, OUT, imports

from mathutils import Vector  # noqa: E402

L = 7.8          # bridge length (m)
W = 1.0          # bridge width
DRUM_Z = 0.62    # drum axis height on the winch


def log_bridge():
    kit = Kit()  # noqa: F821
    rng = random.Random(11)
    # two long logs under the planks (6 sides, slightly wobbly)
    for sy in (-1, 1):
        pts = [Vector((-L / 2 + L * t, sy * (W / 2 - 0.12) + rng.uniform(-0.02, 0.02), -0.16 + rng.uniform(-0.015, 0.015)))
               for t in (0.0, 0.25, 0.5, 0.75, 1.0)]
        kit.limb(pts, [0.12, 0.13, 0.12, 0.13, 0.11], sides=6)
    # planks across, small gaps, each a little rotated / uneven
    x = -L / 2 + 0.1
    while x < L / 2 - 0.1:
        w = rng.uniform(0.17, 0.22)
        kit.box((x + w / 2, rng.uniform(-0.03, 0.03), -0.035 + rng.uniform(-0.008, 0.008)),
                (w - 0.025, W + rng.uniform(-0.04, 0.1), 0.07), rot=(rng.uniform(-0.03, 0.03), 0, rng.uniform(-0.04, 0.04)))
        x += w
    # rope lashing at both ends and the middle (where the hanging ropes tie on)
    for xx in (-L / 2 + 0.3, 0.0, L / 2 - 0.3):
        for sy in (-1, 1):
            kit.box((xx, sy * (W / 2 - 0.12), -0.12), (0.09, 0.3, 0.3), rot=(0.785, 0, 0))
    kit.export("SM_LP_LogBridge")


def winch():
    kit = Kit()  # noqa: F821
    # base sleepers
    for sy in (-1, 1):
        kit.box((0, sy * 0.38, 0.06), (0.9, 0.16, 0.12))
    # two A-frames holding the drum
    for sy in (-1, 1):
        for sx in (-1, 1):
            kit.limb([Vector((sx * 0.34, sy * 0.38, 0.08)), Vector((sx * 0.05, sy * 0.38, DRUM_Z + 0.12))], [0.06, 0.05], sides=5)
        kit.box((0, sy * 0.38, DRUM_Z), (0.18, 0.12, 0.16))
    kit.box((0, 0, 0.3), (0.06, 0.76, 0.08))                       # cross brace
    # drum with rope wound on it, end discs
    kit.limb([Vector((0, -0.34, DRUM_Z)), Vector((0, 0.34, DRUM_Z))], [0.13, 0.13], sides=8)
    for k in range(7):
        y = -0.24 + k * 0.08
        kit.limb([Vector((0, y - 0.035, DRUM_Z)), Vector((0, y + 0.035, DRUM_Z))], [0.155, 0.155], sides=8, slot=2)
    for sy in (-1, 1):
        kit.limb([Vector((0, sy * 0.3, DRUM_Z)), Vector((0, sy * 0.33, DRUM_Z))], [0.22, 0.22], sides=8)
    # axle stub sticking out toward the camera (+Y side faces the player)
    kit.limb([Vector((0, 0.38, DRUM_Z)), Vector((0, 0.5, DRUM_Z))], [0.035, 0.035], sides=6)
    kit.export("SM_LP_Winch")


def crank():
    kit = Kit()  # noqa: F821
    # origin = drum axis; arm out along +X, handle sticking out along +Y
    kit.box((0.17, 0.0, 0), (0.38, 0.05, 0.06))
    kit.limb([Vector((0.34, 0.0, 0)), Vector((0.34, 0.2, 0))], [0.035, 0.035], sides=6, slot=1)
    kit.export("SM_LP_WinchCrank")


def rope():
    kit = Kit()  # noqa: F821
    kit.limb([Vector((0, 0, 0)), Vector((0, 0, 1.0))], [0.03, 0.03], sides=6, cap=False)
    kit.export("SM_LP_Rope")


log_bridge()
winch()
crank()
rope()
print("BRIDGE_WINCH_DONE", OUT)
