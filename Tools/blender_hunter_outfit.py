"""Blender script: the human hunters' outfit - so they read as men in coats, not bare mannequins.
Hat, coat (collar, shoulder capes, backpack with bedroll and a slung rifle), coat skirt, boot and sleeve.
Hat / coat / skirt are modelled in the hunter's standing frame: origin on the floor between the feet, +X forward,
+Z up, metres, for the 1.95 m hunter (Manny x 1.08). Boot: origin on the floor under the ankle. Sleeve: along +X
from the joint. Tools/hunter_outfit.py fits them to the bones (C++ AHollowHunter::OutfitParts).
Exports Saved/HunterOutfit/SM_Hunter_*.fbx.   Run: blender -b -P Tools/blender_hunter_outfit.py"""
import math
import os

_here = os.path.dirname(os.path.abspath(__file__))
_code = open(os.path.join(_here, "blender_lost_forest.py"), encoding="utf-8").read()
exec(_code[:_code.index("# ================================================================ export everything")])

OUT = os.path.join(os.path.dirname(_here), "Saved", "HunterOutfit")
os.makedirs(OUT, exist_ok=True)


def hat(k):
    """Wide-brimmed bush hat, brim drooping front and back, sitting just above the goggles (eyes at z 1.85)."""
    cyl(k, (0.01, 0, 1.915), (0.01, 0, 2.03), 0.115, sides=8, r2=0.095)             # crown
    k.box((0.01, 0, 2.035), (0.16, 0.15, 0.02))
    cyl(k, (0.01, 0, 1.905), (0.01, 0, 1.925), 0.2, sides=10)                       # brim
    k.box((0.2, 0, 1.895), (0.14, 0.3, 0.02), rot=(0, R(16), 0))                    # front droop
    k.box((-0.19, 0, 1.89), (0.16, 0.3, 0.02), rot=(0, R(-20), 0))                  # back droop
    for sy in (-1, 1):
        k.box((0.0, sy * 0.2, 1.9), (0.3, 0.1, 0.02), rot=(R(sy * -12), 0, 0))


def coat(k):
    """Chest of a heavy coat with a turned-up collar and shoulder capes; backpack, bedroll and a slung rifle behind."""
    k.box((0.01, 0, 1.42), (0.3, 0.45, 0.38))                                        # chest
    k.box((0.02, 0, 1.22), (0.27, 0.4, 0.12))                                        # waist
    k.box((0.0, 0, 1.2), (0.3, 0.42, 0.045))                                         # belt
    for sy in (-1, 1):
        k.box((0.0, sy * 0.25, 1.57), (0.27, 0.19, 0.1), rot=(R(sy * -16), 0, 0))    # shoulder cape
        k.box((0.02, sy * 0.115, 1.67), (0.2, 0.035, 0.13), rot=(R(sy * 14), 0, 0))  # collar sides
    k.box((-0.1, 0, 1.69), (0.045, 0.25, 0.15), rot=(0, R(-10), 0))                  # collar back
    k.box((-0.25, 0, 1.38), (0.19, 0.33, 0.44))                                      # backpack
    k.box((-0.36, 0, 1.3), (0.05, 0.22, 0.2))                                        # its pocket
    cyl(k, (-0.25, -0.21, 1.655), (-0.25, 0.21, 1.655), 0.075, sides=7)              # bedroll
    for sy in (-1, 1):
        k.box((-0.25, sy * 0.13, 1.655), (0.17, 0.03, 0.17))                         # straps
    bar(k, (-0.33, -0.15, 0.98), (-0.27, 0.1, 2.06), 0.035)                          # rifle barrel over the shoulder
    k.box((-0.335, -0.155, 1.0), (0.07, 0.045, 0.26), rot=(0, 0, 0))                 # stock
    k.box((-0.3, -0.03, 1.5), (0.06, 0.05, 0.12))                                    # breech
    cyl(k, (-0.2, 0.2, 1.12), (-0.2, 0.2, 1.3), 0.045, sides=6)                      # canteen on the belt


def skirt(k):
    """Coat tails from the belt to the knee, split at the back; narrower front-to-back than across."""
    cyl(k, (0, 0, 1.2), (0, 0, 0.6), 0.25, sides=8, r2=0.36)
    for sy in (-1, 1):                                                               # ragged hem
        for i in range(3):
            x = -0.2 + i * 0.2
            spike(k, (x, sy * 0.3, 0.62), (x + 0.03, sy * 0.33, 0.47 - 0.03 * (i % 2)), 0.07, sides=4)


def boot(k):
    k.box((0.075, 0, 0.03), (0.34, 0.135, 0.06))                                     # sole
    k.box((0.16, 0, 0.09), (0.16, 0.13, 0.09))                                       # toe cap
    k.box((-0.01, 0, 0.21), (0.17, 0.145, 0.34))                                     # shaft
    k.box((-0.01, 0, 0.385), (0.19, 0.16, 0.04))                                     # cuff


def sleeve(k):
    cyl(k, (-0.03, 0, 0), (0.32, 0, 0), 0.075, sides=6, r2=0.062)
    cyl(k, (0.3, 0, 0), (0.335, 0, 0), 0.075, sides=6)                               # cuff


for name, fn, m in (("SM_Hunter_Hat", hat, M()), ("SM_Hunter_Coat", coat, M()), ("SM_Hunter_Skirt", skirt, M(scale=(0.72, 1, 1))),
                    ("SM_Hunter_Boot", boot, M()), ("SM_Hunter_Sleeve", sleeve, M())):
    k = Kit()  # noqa: F821
    sub(k, fn, m)  # noqa: F821
    k.export(name)
print("OUTFIT_DONE")
