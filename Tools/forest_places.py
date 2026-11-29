"""Chapter 1 set pieces, one per stretch, after the player's environment sheet (Tools/blender_forest_places.py):
  1  start, first water (X 0..5000)          Forest - Deep Woods: a far waterfall between low cliffs, mossy rocks
  2  searchlight stretch (5000..9700)        Research Facility - Exterior: the big complex with dish, mast, lit windows
  3  crate yard (9700..13100)                Abandoned Station / Shack: stilt shack with a pier behind the yard
  4  open water, hound patrol (13100..20000) Waterfall - Cliff Area: the big falls, cliffs, plank bridge, watchtower
  5  second tower stretch (20000..25500)     Dam / Water Gate: dam wall with three spillways and red lamps
  6  the ambush (25500..30700)               Cave: rock arch with glowing crystals, crystal clusters along the path
  7  hunters' camp, high ground (30700..36400)  Rope Bridge over a gorge between two cliffs, a fall behind it
Everything is scenery behind the path: no collision, no shadows, tagged "Places" (re-running replaces the set).
Run in the editor on Lvl_Forest01 (stealth_level.py runs it at the end)."""
import random
import unreal

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
AT = "/Game/Forest/Atmo/SM_AT_"
TAGP = "Places"
HIGH_Z = 140.0
FRONT = 0.0            # yaw that turns a piece's front to the camera
rng = random.Random(977)
_cache = {}

for a in EAS.get_all_level_actors():
    if TAGP in [str(t) for t in a.tags] or a.get_actor_label() in ("Env_Cliff", "Env_Waterfall"):
        a.destroy_actor()


def mark(a, label):
    a.set_actor_label("Pl_" + label)
    a.set_folder_path("Places")
    a.tags = [TAGP, "Hollowlight"]
    return a


def put(name, x, y, z, yaw=0.0, s=1.0, label=None, mat=None):
    path = name if name.startswith("/") else AT + name
    sm = _cache.get(path) or unreal.load_asset(path)
    _cache[path] = sm
    a = EAS.spawn_actor_from_object(sm, unreal.Vector(x, y, z), unreal.Rotator(0, 0, FRONT + yaw))
    sc = s if isinstance(s, (tuple, list)) else (s, s, s)
    a.set_actor_scale3d(unreal.Vector(*sc))
    c = a.static_mesh_component
    c.set_collision_profile_name("NoCollision")
    c.set_editor_property("cast_shadow", False)
    if mat:
        for i in range(c.get_num_materials()):
            c.set_material(i, unreal.load_asset(mat))
    return mark(a, label or name.split("/")[-1])


def lamp(x, y, z, rgb, intensity, radius, scatter=2.0, label="Light"):
    a = EAS.spawn_actor_from_class(unreal.PointLight, unreal.Vector(x, y, z))
    c = a.get_component_by_class(unreal.PointLightComponent)
    c.set_editor_property("intensity", intensity * 0.55)
    c.set_editor_property("attenuation_radius", radius)
    c.set_editor_property("light_color", unreal.Color(r=rgb[0], g=rgb[1], b=rgb[2], a=255))
    # little fog scattering: a strong one turns every lamp into a fuzzy ball that hides the piece behind it
    c.set_editor_property("volumetric_scattering_intensity", scatter * 0.2)
    c.set_editor_property("cast_shadows", False)
    return mark(a, label)


def sound(name, x, y, z, volume, inner, falloff):
    a = EAS.spawn_actor_from_class(unreal.AmbientSound, unreal.Vector(x, y, z))
    c = a.get_component_by_class(unreal.AudioComponent)
    c.set_sound(unreal.load_asset("/Game/Audio/" + name))
    c.set_editor_property("volume_multiplier", volume)
    c.set_editor_property("allow_spatialization", True)
    c.set_editor_property("override_attenuation", True)
    att = c.get_editor_property("attenuation_overrides")
    att.set_editor_property("attenuation_shape_extents", unreal.Vector(inner, 0, 0))
    att.set_editor_property("falloff_distance", falloff)
    c.set_editor_property("attenuation_overrides", att)
    return mark(a, "Sound_" + name)


def key(x, y, z, aim, rgb=(170, 200, 255), intensity=9000.0, radius=3200.0, cone=48.0, gain=0.022):
    """A soft spot from the path side onto a set piece: lights its facets, adds nothing to the fog (no blob)."""
    d = unreal.Vector(aim[0] - x, aim[1] - y, aim[2] - z)
    a = EAS.spawn_actor_from_class(unreal.SpotLight, unreal.Vector(x, y, z), d.rotator())
    c = a.get_component_by_class(unreal.SpotLightComponent)
    c.set_editor_property("intensity", intensity * gain)      # (9000 unscaled burned the falls out to pure white)
    c.set_editor_property("attenuation_radius", radius)
    c.set_editor_property("outer_cone_angle", cone)
    c.set_editor_property("inner_cone_angle", cone * 0.5)
    c.set_editor_property("light_color", unreal.Color(r=rgb[0], g=rgb[1], b=rgb[2], a=255))
    c.set_editor_property("volumetric_scattering_intensity", 0.0)
    c.set_editor_property("cast_shadows", False)
    return mark(a, "KeyLight")


def clear_view(x0, x1, y_min=-1500.0):
    """Nothing tall stands between the path and a set piece: old pole trees, snags and the new bare trees go."""
    n = 0
    for a in EAS.get_all_level_actors():
        lab = a.get_actor_label()
        if lab in ("Tree_Near", "Tree_Mid", "Snag") or lab.startswith("At_BareTree") or lab.startswith("At_Bough") \
                or lab.startswith("At_Canopy") or lab.startswith("At_Vines"):
            l = a.get_actor_location()
            if x0 < l.x < x1 and y_min < l.y < 150:
                a.destroy_actor()
                n += 1
    return n


SPLASH_MI, RINGS_MI = "/Game/Forest/Materials/MI_Toon_Splash", "/Game/Forest/Materials/MI_Toon_Rings"
# feet of the falls in each mesh's own metres (x, y toward the camera, z, width) - from blender_forest_places.py
FEET = {"Falls_A": ((8.5, 1.6, 0.0, 7.2), (0.5, 2.6, 0.0, 5.6), (-7.5, 2.3, 0.0, 4.2), (0.5, -0.6, 6.2, 4.6), (-7.5, -0.5, 4.0, 3.4)),
        "Falls_B": ((0.0, 2.4, 0.0, 5.0), (0.0, -0.5, 5.0, 4.2)),
        "Dam": ((-16.0, 3.6, 0.0, 5.6), (0.0, 3.6, 0.0, 5.6), (16.0, 3.6, 0.0, 5.6))}


def water_fx(name, x, y, z, s):
    """The tutorial's splash zone and foam under each fall of a placed piece (pieces placed with yaw 0)."""
    for fx, fy, fz, w in FEET[name]:
        wx, wy, wz = x + fx * 100 * s, y + fy * 100 * s, z + fz * 100 * s
        on_water = fz == 0.0
        for i in range(3 if on_water else 2):                    # boiling balls
            dx = (i - 1) * w * 28 * s if on_water else (i - 0.5) * w * 30 * s
            sc = (w * 0.42 * s, 1.5 * s, (1.5 if on_water else 0.9) * s * rng.uniform(0.85, 1.2))
            put("/Engine/BasicShapes/Sphere", wx + dx, wy - 30 * s, max(wz, 5.0) + 25 * s, s=sc, label="Splash", mat=SPLASH_MI)
        if on_water:                                             # rings spreading on the pool
            put("/Engine/BasicShapes/Plane", wx, wy + 120 * s, 3.0, s=(11.0 * s, 11.0 * s, 1.0), label="FoamRings", mat=RINGS_MI)


def red_lamp(x, y, z):
    put("/Engine/BasicShapes/Sphere", x, y, z, s=0.35, label="RedLamp", mat="/Game/Forest/Materials/MI_Glow_Red")
    lamp(x, y - 60, z, (255, 30, 20), 6.0, 500.0, 3.0, "RedLampLight")


def rocks(x0, x1, n, y0=-380, y1=-1000, z=-30):
    for _ in range(n):
        put(rng.choice(("MossRock_A", "MossRock_B")), rng.uniform(x0, x1), rng.uniform(y0, y1), z + rng.uniform(-20, 5),
            yaw=rng.uniform(0, 360), s=rng.uniform(0.7, 1.5))


BLUE, CYAN, WARM, COLD = (150, 195, 255), (90, 215, 255), (255, 175, 100), (200, 220, 255)

# The fog swallows anything deeper than ~20 m behind the path, so every set piece stands close behind it
# (Y -700..-1700) - near enough to read, far enough that the child never walks in front of a wall of rock.

# ---- 1  Forest - Deep Woods: a waterfall between low cliffs
put("Falls_B", 2700, -1250, -40, s=1.2)
water_fx("Falls_B", 2700, -1250, -40, 1.2)
put("Cliff_C", 1750, -1350, -40, s=1.1)
put("Cliff_C", 3700, -1400, -40, yaw=180, s=1.2)
key(2700, -250, 500, (2700, -1250, 450))
clear_view(1500, 3900)
sound("S_Waterfall", 2700, -900, 100, 0.45, 600.0, 3200.0)
rocks(200, 4900, 8)

# ---- 2  Research Facility - Exterior
put("Research", 9900, -2600, -60, yaw=4, s=0.5)   # small and right of the searchlights, so it blocks no beam
lamp(9900, -2150, 600, COLD, 30.0, 1600.0, 3.0)
rocks(5100, 9600, 5)

# ---- 3  Abandoned Station / Shack behind the crate yard
put("Shack", 12300, -860, -20, yaw=-5)
clear_view(11700, 13000, -1000.0)
lamp(12620, -640, 470, WARM, 14.0, 700.0, 4.0)
lamp(12080, -620, 420, WARM, 7.0, 450.0, 2.0)
rocks(9800, 13000, 4, y0=-450, y1=-1100)

# ---- 4  Waterfall - Cliff Area
put("Falls_A", 18250, -1000, -50, s=1.05)
water_fx("Falls_A", 18250, -1000, -50, 1.05)
put("Cliff_B", 16500, -1150, -50, s=1.0)
put("Cliff_A", 20000, -1150, -50, yaw=180, s=1.05)
put("WoodBridge", 16200, -720, -40, yaw=2)
put("/Game/Forest/Meshes/SM_LP_Watchtower", 16500, -1050, 1400, yaw=10, s=0.8, label="FallsTower")
lamp(16500, -950, 2150, WARM, 16.0, 800.0, 4.0)
key(17400, -150, 700, (17800, -1000, 600))
key(19100, -150, 700, (18700, -1000, 600))
clear_view(15900, 20700)
sound("S_Waterfall", 18250, -600, 100, 0.95, 1000.0, 4800.0)
rocks(15200, 19900, 9, y0=-420, y1=-800)

# ---- 5  Dam / Water Gate
put("Dam", 22900, -1500, -60, s=0.72)
water_fx("Dam", 22900, -1500, -60, 0.72)
for dx in (-1150, 0, 1150):
    red_lamp(22900 + dx, -1540, 1830)
for dx in (-2090, 2090):
    red_lamp(22900 + dx, -1470, 2040)
key(22000, -350, 800, (22400, -1500, 900), intensity=14000.0, radius=4200.0)
key(23800, -350, 800, (23400, -1500, 900), intensity=14000.0, radius=4200.0)
clear_view(21000, 24800, -1700.0)
sound("S_Waterfall", 22900, -1000, 100, 0.6, 900.0, 4000.0)
rocks(20200, 25300, 6)

# ---- 6  Cave: arch + crystals
put("CaveArch", 28250, -850, -50, s=1.0)
clear_view(27300, 29200, -1100.0)
lamp(28250, -700, 220, CYAN, 40.0, 1100.0, 4.0)
for _ in range(9):
    x, y = rng.uniform(26400, 30300), rng.uniform(-300, -750)
    put("Crystals", x, y, -35, yaw=rng.uniform(0, 360), s=rng.uniform(0.6, 1.25))
    if rng.random() < 0.4:
        lamp(x, y + 60, 90, CYAN, 12.0, 450.0, 3.0)
rocks(25700, 30500, 6)

# ---- 7  Rope bridge over the gorge behind the camp
put("Cliff_A", 32400, -1150, 0, s=1.1)
put("Cliff_B", 35400, -1200, 0, yaw=180, s=1.0)
put("RopeBridge", 33900, -1050, 1250)
put("Falls_B", 33900, -1700, 0, s=1.5)
water_fx("Falls_B", 33900, -1700, 0, 1.5)
key(33900, -350, 900, (33900, -1700, 800), intensity=12000.0, radius=3600.0)
clear_view(32300, 35500, -1800.0)
for dx in (-1450, 1450):
    lamp(33900 + dx, -1000, 1550, WARM, 10.0, 600.0, 4.0)
sound("S_Waterfall", 33900, -1300, 300, 0.4, 700.0, 3000.0)
rocks(30900, 36300, 6, z=HIGH_Z - 25, y0=-430, y1=-900)

# ---- searchlights: you must always SEE the beam that can catch you
# The second searchlight stood on a tower behind the dam, so the dam shadowed its whole beam (an invisible guard):
# it now sits on the dam's crest. Every searchlight gets the soft visible cone, and nothing tall (trees, boughs,
# vines, ray cards) is left standing in a beam's path to cut it up with shadows. Cover reeds and fences stay.
CONE_MAT = unreal.load_asset("/Game/Forest/Materials/M_BeamCone")
DAM_LAMP = unreal.Vector(22900, -1080, 1990)
for a in EAS.get_all_level_actors():
    lab = a.get_actor_label()
    l = a.get_actor_location()
    if isinstance(a, unreal.HollowSearchlight) and 20000 < l.x < 30000:      # the dam light only
        a.set_actor_location(DAM_LAMP, False, True)
        # it sweeps 46 m: at 8.5 s a pass over the child lasted ~0.3 s and could never catch him. Slower + keener.
        a.set_editor_property("sweep_period", 13.0)
        a.set_editor_property("suspicion_rise", 4.5)
    elif lab in ("RedLamp", "RedLampLight") and abs(l.x - 23000) < 50 and l.z > 1500:
        a.set_actor_location(unreal.Vector(22900, -1080, 2260), False, True)


def _in_beam(px, py, a, b, c, pad=150.0):
    import math
    def sd(p, q, r):
        return (p[0] - r[0]) * (q[1] - r[1]) - (q[0] - r[0]) * (p[1] - r[1])
    d1, d2, d3 = sd((px, py), a, b), sd((px, py), b, c), sd((px, py), c, a)
    if not ((d1 < 0 or d2 < 0 or d3 < 0) and (d1 > 0 or d2 > 0 or d3 > 0)):
        return True
    for q, r in ((a, b), (b, c), (c, a)):
        vx, vy = r[0] - q[0], r[1] - q[1]
        t = max(0.0, min(1.0, ((px - q[0]) * vx + (py - q[1]) * vy) / (vx * vx + vy * vy)))
        if math.hypot(px - q[0] - t * vx, py - q[1] - t * vy) < pad:
            return True
    return False


_beam_clear = 0
_sls = [a for a in EAS.get_all_level_actors() if isinstance(a, unreal.HollowSearchlight)]
for sl in _sls:
    if CONE_MAT:
        sl.set_editor_property("beam_cone_material", CONE_MAT)
    o = sl.get_actor_location()
    tri = ((o.x, o.y), (sl.get_editor_property("sweep_min_x") - 250, 120.0), (sl.get_editor_property("sweep_max_x") + 250, 120.0))
    for a in EAS.get_all_level_actors():
        lab = a.get_actor_label()
        if lab in ("Tree_Near", "Tree_Mid", "Snag", "RayCard") or lab.startswith(("At_BareTree", "At_Bough", "At_Canopy", "At_Vines")):
            l = a.get_actor_location()
            if l.y > o.y and _in_beam(l.x, l.y, *tri):
                a.destroy_actor()
                _beam_clear += 1
print("BEAMS cleared", _beam_clear, "searchlights", len(_sls))

# ---- nothing floats: broken branches lie IN the water (a little sunk) or ON the bank under them
_world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
_settled = 0
for a in EAS.get_all_level_actors():
    if a.get_actor_label() not in ("BrokenBranch",):
        continue
    o, e = a.get_actor_bounds(False)
    hit = unreal.SystemLibrary.line_trace_single(_world, unreal.Vector(o.x, o.y, 600), unreal.Vector(o.x, o.y, -400),
                                                 unreal.TraceTypeQuery.ECC_VISIBILITY, True, [a], unreal.DrawDebugTrace.NONE, True)
    h = hit.to_tuple() if hit else (False,)
    ground = 0.0
    if h[0]:
        who = next((x for x in h if isinstance(x, unreal.Actor)), None)
        hz = next((x for x in h if isinstance(x, unreal.Vector)), None)
        if who and hz and "WadeFloor" not in who.get_actor_label():
            ground = max(0.0, hz.z)
    if ground <= 0.5:                                  # in the water: lie flat, half sunk
        r = a.get_actor_rotation()
        a.set_actor_rotation(unreal.Rotator(0.0, 0.0, r.yaw), False)
        o, e = a.get_actor_bounds(False)
    want_min = ground - (14.0 if ground <= 0.5 else 4.0)
    dz = want_min - (o.z - e.z)
    if abs(dz) > 1.0:
        a.add_actor_world_offset(unreal.Vector(0, 0, dz), False, True)
        _settled += 1
print("SETTLED branches", _settled)

n = len([a for a in EAS.get_all_level_actors() if TAGP in [str(t) for t in a.tags]])
print("PLACES_DONE", n)
# the tree layers become soft Ghibli trees (after clear_view, so cleared spots stay clear)
import os as _os
exec(open(_os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "forest_ghibli." + "p" + "y")).read())
# and the grass tufts become Ghibli grass (Tools/forest_grass.py)
exec(open(_os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "forest_grass." + "p" + "y")).read())
