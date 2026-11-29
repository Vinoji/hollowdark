"""Blender script: low-poly props for the crate-and-wall puzzle (same Kit and look as blender_forest_props.py).
  SM_LP_Crate  1.2 m wooden crate, origin at the bottom centre
  SM_LP_Wall   concrete wall 0.6 m thick (X) x 5 m wide (Y) x 2.3 m tall, chipped top, rebar; origin bottom centre
Run: blender -b -P Tools/blender_puzzle_props.py"""
import os
import random

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "blender_forest_props.py")
code = open(SRC, encoding="utf-8").read()
exec(code[:code.index("def bent(")])  # Kit, OUT, imports

from mathutils import Vector  # noqa: E402


def crate():
    kit = Kit()  # noqa: F821
    S = 1.2
    kit.box((0, 0, S / 2), (S - 0.08, S - 0.08, S - 0.08))
    # edge frame (slightly proud) and a diagonal brace on the four sides
    for sx in (-1, 1):
        for sy in (-1, 1):
            kit.box((sx * (S / 2 - 0.05), sy * (S / 2 - 0.05), S / 2), (0.12, 0.12, S))
    for z in (0.06, S - 0.06):
        for sx in (-1, 1):
            kit.box((sx * (S / 2 - 0.05), 0, z), (0.12, S, 0.12))
            kit.box((0, sx * (S / 2 - 0.05), z), (S, 0.12, 0.12))
    import math
    d = math.atan2(S - 0.2, S - 0.2)
    for sx in (-1, 1):
        kit.box((sx * (S / 2 - 0.03), 0, S / 2), (0.06, 0.1, (S - 0.2) * 1.38), rot=(d * sx, 0, 0))
        kit.box((0, sx * (S / 2 - 0.03), S / 2), (0.1, 0.06, (S - 0.2) * 1.38), rot=(0, d * sx, 0))
    kit.export("SM_LP_Crate")


def wall():
    kit = Kit()  # noqa: F821
    rng = random.Random(5)
    T, W, H = 0.6, 5.0, 2.3
    kit.box((0, 0, H / 2 - 0.25), (T, W, H + 0.5))
    # chipped top: a row of faceted chunks sitting on the wall
    y = -W / 2 + 0.25
    while y < W / 2 - 0.2:
        kit.blob((rng.uniform(-0.05, 0.05), y, H - 0.04), (T * 0.55, rng.uniform(0.25, 0.4), rng.uniform(0.06, 0.12)),
                 subdiv=1, jitter=0.25, seed=rng.randint(0, 999))
        y += rng.uniform(0.35, 0.55)
    # rebar poking out of a broken corner, a pipe along the face, a few stains of moss as small blobs
    for i in range(4):
        x0 = rng.uniform(-0.2, 0.2)
        y0 = W / 2 - 0.3 - i * 0.15
        kit.limb([Vector((x0, y0, H - 0.1)), Vector((x0 + rng.uniform(-0.1, 0.1), y0 + 0.05, H + rng.uniform(0.25, 0.5)))],
                 [0.015, 0.012], sides=3)
    kit.limb([Vector((T / 2 + 0.08, -W / 2, 1.5)), Vector((T / 2 + 0.08, W / 2, 1.5))], [0.07, 0.07], sides=6)
    for yy in (-1.5, 0.2, 1.8):
        kit.box((T / 2 + 0.04, yy, 1.5), (0.1, 0.06, 0.18))
    kit.export("SM_LP_Wall")


crate()
wall()
print("PUZZLE_PROPS_DONE")
