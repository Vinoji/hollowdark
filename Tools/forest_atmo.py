"""Chapter 1 nature / atmosphere pass (Tools/blender_forest_atmo.py -> forest_atmo_import.py -> this):
canopy and vines along the top of the frame, boughs (some with a crow), ferns / grass / mushrooms on dry ground, lily
pads / mangrove roots / wrecked boats in the water, a far tree line, a mountain ridge, a moon and drifting fireflies.
Everything is look-only: no collision, no shadows, tagged "Atmo" (re-running removes the old set first), so it never
changes movement, cover or what the hunters / searchlights see.
The side camera sits 720 cm in front of the path (Y +720), 70 above the child: TOP(y) is the top edge of the picture
at depth y, so pieces can be hung just inside it.
Run in the editor on Lvl_Forest01 (stealth_level.py runs it at the end)."""
import random
import unreal

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
AT = "/Game/Forest/Atmo/SM_AT_"
TAGA = "Atmo"
X0, X1 = -3000.0, 37600.0
YARD = (9700.0, 13100.0)
HIGH = (30800.0, 36400.0)
YARD_Z, HIGH_Z = 46.0, 140.0
rng = random.Random(4711)

for a in EAS.get_all_level_actors():
    if TAGA in [str(t) for t in a.tags]:
        a.destroy_actor()
world = unreal.EditorLevelLibrary.get_editor_world()
HIDDEN = [a for a in EAS.get_all_level_actors()
          if a.get_actor_label() in ("Water", "WadeFloor", "SkyDome")
          or (isinstance(a, unreal.StaticMeshActor) and not a.static_mesh_component.is_visible())]
_cache = {}


def TOP(y, base=170.0):
    return base + (720.0 - y) * 0.5625


def base_z(x):
    """Height the picture is centred on: follows the child (yard + high ground are raised)."""
    return 170.0 + (YARD_Z if YARD[0] < x < YARD[1] else HIGH_Z if HIGH[0] < x < HIGH[1] else 0.0)


def ground(x, y):
    """Top of the visible ground at (x, y), or None over open water."""
    if HIGH[0] < x < HIGH[1] and abs(y) < 420:
        return HIGH_Z - 4.0                       # the high-ground banks are look-only: no trace can see them
    h = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, 500), unreal.Vector(x, y, -200),
                                               unreal.TraceTypeQuery.ECC_VISIBILITY, True, HIDDEN,
                                               unreal.DrawDebugTrace.NONE, True)
    if not h:
        return None
    t = h.to_tuple()
    act, z = t[9], t[4].z
    if act is None or z < 4.0 or z > 200.0:
        return None
    lab = act.get_actor_label()
    if not (lab.startswith("Bank") or lab.startswith("Mound") or lab.startswith("StepRock") or lab.startswith("Rock")):
        return None                               # only earth and rock grow things (not crates, logs, walls)
    return z


def put(name, x, y, z, yaw=0.0, s=1.0, pitch=0.0, roll=0.0, mat=None, label=None):
    path = name if name.startswith("/") else AT + name
    sm = _cache.get(path) or unreal.load_asset(path)
    _cache[path] = sm
    a = EAS.spawn_actor_from_object(sm, unreal.Vector(x, y, z), unreal.Rotator(roll, pitch, yaw))
    sc = s if isinstance(s, (tuple, list)) else (s, s, s)
    a.set_actor_scale3d(unreal.Vector(*sc))
    c = a.static_mesh_component
    c.set_collision_profile_name("NoCollision")
    c.set_editor_property("cast_shadow", False)
    if mat:
        m = _cache.get(mat) or unreal.load_asset(mat)
        _cache[mat] = m
        for i in range(c.get_num_materials()):
            c.set_material(i, m)
    a.set_actor_label("At_" + (label or name.split("/")[-1]))
    a.set_folder_path("Atmo")
    a.tags = [TAGA, "Hollowlight"]
    return a


# ---------------------------------------------------------------- far depth: tree lines, a ridge, the moon
x = X0 - 7000
while x < X1 + 9000:                                  # a wall of pines far behind the swamp
    put(rng.choice(("TreeLine_A", "TreeLine_B", "TreeLine_C")), x, rng.uniform(-9500, -12500), -150,
        yaw=rng.choice((0, 180)), s=(1.3, 1.0, rng.uniform(1.15, 1.6)))
    x += rng.uniform(2200, 3000)
# two mountain ranges behind them: the near one dark, the far one taller and lost in the haze
for x in (-12000, 17000, 46000):
    put("Ridge_A", x + rng.uniform(-3000, 3000), -30000, -400, yaw=rng.choice((0, 180)))
for x in (-25000, 12000, 50000):
    put("Ridge_B", x + rng.uniform(-3000, 3000), -52000, -400, yaw=rng.choice((0, 180)), s=1.25)
put("/Engine/BasicShapes/Sphere", 21000, -100000, 24500, s=(58, 4, 58), mat="/Game/Forest/Materials/MI_Glow_Moon",
    label="Moon")

# ---------------------------------------------------------------- canopy, vines and boughs just inside the top edge
_off = lambda *a, **k: None                           # draws the same random numbers, places nothing
x = X0
while x < X1:
    b = base_z(x)
    if rng.random() < 0.12:                           # (placement off: from below a leaf mass reads as a floating plank)
        y = rng.uniform(-250, -900)
        _off(rng.choice(("Canopy_A", "Canopy_B", "Canopy_C")), x, y, TOP(y, b) - rng.uniform(20, 110),
            yaw=rng.uniform(-25, 25) + rng.choice((0, 180)), s=rng.uniform(1.0, 1.5), roll=rng.uniform(-6, 6))
    if rng.random() < 0.0:                            # (off: deep leaf masses read as blobs in the fog)
        y = rng.uniform(-1300, -2400)
        put(rng.choice(("Canopy_A", "Canopy_C")), x + rng.uniform(-300, 300), y, TOP(y, b) - rng.uniform(0, 120),
            yaw=rng.uniform(0, 360), s=rng.uniform(1.6, 2.2))
    x += rng.uniform(750, 1150)
x = X0 + 300
while x < X1:
    b = base_z(x)
    y = rng.uniform(-140, -700)
    near = y > -330
    name = "Vines_C" if near else rng.choice(("Vines_A", "Vines_B", "Vines_C"))
    put(name, x, y, TOP(y, b) + rng.uniform(-20, 60), yaw=rng.uniform(-30, 30), s=rng.uniform(0.85, 1.25))
    x += rng.uniform(1100, 1900)
x = X0 + 900
while x < X1:                                         # a few right in front of the camera: big dark shapes at the top
    b = base_z(x)
    y = rng.uniform(170, 330)
    put("Vines_C", x, y, TOP(y, b) + rng.uniform(40, 90), yaw=rng.uniform(-20, 20), s=rng.uniform(0.8, 1.0))
    if rng.random() < 0.5:                            # (placement off: a floating dark slab right over the camera)
        _off("Canopy_B", x + rng.uniform(-200, 200), y + 40, TOP(y, b) + rng.uniform(90, 150), yaw=rng.uniform(-15, 15), s=0.8)
    x += rng.uniform(2600, 4200)
x = X0 + 500
while x < X1:
    b = base_z(x)
    y = rng.uniform(-380, -850)
    put(rng.choice(("Bough_A", "Bough_B", "Bough_Crow")), x, y, TOP(y, b) - rng.uniform(140, 300),
        yaw=rng.choice((0, 180)) + rng.uniform(-18, 18), s=rng.uniform(0.9, 1.3), roll=rng.uniform(-8, 8))
    x += rng.uniform(1500, 2600)

# ---------------------------------------------------------------- bare swamp trees: thick, leaning, branching
# (the reference look): a near row right behind the path, a mid row half in the fog, a few huge ones far back
x = X0 + 200
while x < X1:
    y = rng.uniform(-480, -820)          # not right behind the path: the child must not vanish against a black trunk
    if ground(x, y) is None or True:
        put(rng.choice(("BareTree_A", "BareTree_B", "BareTree_C")), x, y, base_z(x) - 170.0 - 40, yaw=rng.uniform(0, 360),
            s=rng.uniform(0.85, 1.2))
    x += rng.uniform(1900, 3200)
x = X0 + 700
while x < X1:
    y = rng.uniform(-1100, -2100)
    put(rng.choice(("BareTree_A", "BareTree_B", "BareTree_C")), x, y, -70, yaw=rng.uniform(0, 360), s=rng.uniform(1.3, 1.9))
    x += rng.uniform(900, 1700)
x = X0
while x < X1 + 2000:
    y = rng.uniform(-3200, -5200)
    put(rng.choice(("BareTree_A", "BareTree_C")), x, y, -100, yaw=rng.uniform(0, 360), s=rng.uniform(2.2, 3.2))
    x += rng.uniform(1500, 2600)

# ---------------------------------------------------------------- foreground: broad dark blades at the bottom edge,
# close to the camera (their tips stay below the child's feet on screen)
x = X0
while x < X1:
    if rng.random() < 0.75:
        y = rng.uniform(430, 520)
        b = base_z(x) - 170.0
        for _ in range(rng.randint(1, 3)):
            put(rng.choice(("Blades_A", "Blades_B")), x + rng.uniform(-90, 90), y + rng.uniform(-20, 20), b - 74 + rng.uniform(-12, 8),
                yaw=rng.uniform(-25, 25), s=rng.uniform(0.7, 1.0))
    x += rng.uniform(260, 620)

# ---------------------------------------------------------------- ground cover on dry land, lilies and roots in the water
n_land = n_water = 0
x = X0
while x < X1:
    for band in ((-150, -330), (150, 290)):
        if rng.random() < 0.72:
            y = rng.uniform(*band)
            g = ground(x, y)
            if g is not None:
                r = rng.random()
                front = band[0] > 0
                # in front of the path (close to the camera): only small grass, so nothing big or pale sits in the
                # foreground; behind it: clumps of grass, some ferns, a few mushrooms
                if front or r < 0.62:
                    for _ in range(1 if front else rng.randint(1, 3)):
                        gx, gy = x + rng.uniform(-35, 35), y + rng.uniform(-25, 25)
                        gg = ground(gx, gy)
                        if gg is not None:
                            put(rng.choice(("Grass_A", "Grass_B")), gx, gy, gg - 1, yaw=rng.uniform(0, 360),
                                s=rng.uniform(0.55, 0.85) if front else rng.uniform(0.8, 1.5))
                elif r < 0.9:
                    put(rng.choice(("Fern_A", "Fern_B")), x, y, g - 1, yaw=rng.uniform(0, 360), s=rng.uniform(0.6, 1.0))
                else:
                    put("/Game/Forest/Meshes/SM_LP_Mushrooms", x, y, g - 2, yaw=rng.uniform(0, 360), s=rng.uniform(0.7, 1.1))
                n_land += 1
            elif band[0] < 0 and rng.random() < 0.28:    # lilies only behind the path: near the camera they are slabs
                put(rng.choice(("LilyPads_A", "LilyPads_B")), x, y - rng.uniform(40, 260), 1.5,
                    yaw=rng.uniform(0, 360), s=rng.uniform(0.6, 1.0), mat="/Game/Forest/Materials/MI_FoliageLow")
                n_water += 1
    # on the path itself: small tufts the child (and the hunters) walk through - they part around his feet
    # (M_Sway "Bend": pushed away from MPC_Hollow KidPos / EnemyPos)
    if rng.random() < 0.4:
        y = rng.uniform(-70, 70)
        g = ground(x, y)
        if g is not None:
            put(rng.choice(("Grass_A", "Grass_B")), x, y, g - 1, yaw=rng.uniform(0, 360), s=rng.uniform(0.6, 0.95), label="GrassPath")
            n_land += 1
    x += rng.uniform(70, 150)
x = X0 + 400
while x < X1:
    y = rng.uniform(-380, -1100)
    if ground(x, y) is None and ground(x, -200) is None:
        # sunk deep and squat: low root arches at the waterline, never a tall legged shape (those are enemies)
        sc = rng.uniform(1.2, 1.9)
        put(rng.choice(("Roots_A", "Roots_B")), x, y, rng.uniform(-150, -120) * sc * 0.62, yaw=rng.uniform(0, 360), s=(sc, sc, sc * 0.62))
    x += rng.uniform(1500, 2600)
for x, y, yaw, roll in ((2350, -520, 25, 14), (17800, -430, 200, -12), (27600, -620, -40, 16)):
    put("Boat", x, y, -14, yaw=yaw, roll=roll, pitch=4)

# ---------------------------------------------------------------- fireflies: small swarms, each dot drifts on its own
n_fly = 0
x = X0 + 600
while x < X1:
    b = base_z(x) - 170.0
    cx, cy = x, rng.uniform(-420, 60)
    for _ in range(rng.randint(5, 9)):
        put("/Engine/BasicShapes/Sphere", cx + rng.uniform(-260, 260), cy + rng.uniform(-160, 160),
            b + rng.uniform(45, 300), s=rng.uniform(0.035, 0.06), mat="/Game/Forest/Materials/MI_Firefly", label="Firefly")
        n_fly += 1
    x += rng.uniform(1100, 1900)

n = len([a for a in EAS.get_all_level_actors() if TAGA in [str(t) for t in a.tags]])
print("ATMO_PLACED", n, "land", n_land, "water", n_water, "fireflies", n_fly)
