"""Swamp look v2 (Lvl_Forest01, water x -1000..8000):
 - water: world-scale ripples (two layers of T_Ripple_N drifting different ways) so the reflections shimmer
 - low mist: soft translucent fog cards lying on the water, drifting (M_Mist, T_MistNoise)
 - set dressing: a distant watchtower with a lit window and a red beacon over the swamp, lily pads, a fallen log,
   dark foreground reeds, a bough with vines, fireflies low over the water
Textures come from Tools/make_water_textures.py (blender). Everything added is tagged SwampV2, so a rerun replaces it.
Run in the editor with the level open: Tools/ue_run.py Tools/swamp_v2.py"""
import math
import os
import random

import unreal

A = unreal.EditorAssetLibrary
M = unreal.MaterialEditingLibrary
T = unreal.AssetToolsHelpers.get_asset_tools()
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
TEX = "/Game/Forest/Textures"
MATS = "/Game/Forest/Materials"
SRC = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), "Textures")
TAG = "SwampV2"
rng = random.Random(11)
import builtins
TOWER_X, TOWER_Y = getattr(builtins, "HL_TOWER", (4900, -4200))


# ---------------------------------------------------------------- textures
def import_tex(name, normal):
    t = unreal.AssetImportTask()
    t.filename = os.path.join(SRC, name + ".png")
    t.destination_path = TEX
    t.automated = t.replace_existing = t.save = True
    T.import_asset_tasks([t])
    tex = unreal.load_asset(TEX + "/" + name)
    tex.set_editor_property("srgb", False)
    tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP if normal
                            else unreal.TextureCompressionSettings.TC_GRAYSCALE)
    A.save_loaded_asset(tex)
    return tex


A.make_directory(TEX)
ripple = import_tex("T_Ripple_N", True)
mist_tex = import_tex("T_MistNoise", False)


# ---------------------------------------------------------------- material helpers
def node(m, cls, x, y, **props):
    n = M.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
    for k, v in props.items():
        n.set_editor_property(k, v)
    return n


def link(a, b, pin="", out=""):
    M.connect_material_expressions(a, out, b, pin)


def sparam(m, name, val, x, y):
    return node(m, "ScalarParameter", x, y, parameter_name=name, default_value=val)


def vparam(m, name, val, x, y):
    return node(m, "VectorParameter", x, y, parameter_name=name, default_value=unreal.LinearColor(*val))


def mul(m, a, b, x, y):
    n = node(m, "Multiply", x, y)
    link(a, n, "A")
    link(b, n, "B")
    return n


def add(m, a, b, x, y):
    n = node(m, "Add", x, y)
    link(a, n, "A")
    link(b, n, "B")
    return n


def material(path):
    m = unreal.load_asset(path) if A.does_asset_exist(path) else None
    if m:
        M.delete_all_material_expressions(m)
    else:
        d, n = path.rsplit("/", 1)
        m = T.create_asset(n, d, unreal.Material, unreal.MaterialFactoryNew())
    return m


def drifting_uv(m, xy, scale, speed, x, y):
    """world XY / scale + time * speed"""
    d = node(m, "Divide", x, y)
    link(xy, d, "A")
    link(node(m, "Constant", x - 150, y + 80, r=scale), d, "B")
    tm = node(m, "Time", x - 150, y + 160)
    sp = node(m, "Constant2Vector", x - 150, y + 240, r=speed[0], g=speed[1])
    return add(m, d, mul(m, tm, sp, x + 50, y + 180), x + 200, y + 40)


# ---------------------------------------------------------------- water
w = material(MATS + "/M_Water")
wp = node(w, "WorldPosition", -1800, 400)
xy = node(w, "ComponentMask", -1650, 400, r=True, g=True, b=False, a=False)
link(wp, xy)
uv1 = drifting_uv(w, xy, 900.0, (0.006, 0.004), -1450, 300)
uv2 = drifting_uv(w, xy, 380.0, (-0.005, 0.008), -1450, 650)
n1 = node(w, "TextureSample", -1050, 300, texture=ripple, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
link(uv1, n1, "UVs")
n2 = node(w, "TextureSample", -1050, 650, texture=ripple, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
link(uv2, n2, "UVs")
rg1 = node(w, "ComponentMask", -850, 300, r=True, g=True, b=False, a=False)
link(n1, rg1)
rg2 = node(w, "ComponentMask", -850, 650, r=True, g=True, b=False, a=False)
link(n2, rg2)
rg2s = mul(w, rg2, node(w, "Constant", -850, 760, r=0.6), -700, 650)
rgsum = add(w, rg1, rg2s, -550, 450)
rgk = mul(w, rgsum, sparam(w, "Ripple", 0.35, -700, 850), -400, 450)
nrm = node(w, "AppendVector", -250, 450)
link(rgk, nrm, "A")
link(node(w, "Constant", -400, 600, r=1.0), nrm, "B")
nn = node(w, "Normalize", -100, 450)
link(nrm, nn)
M.connect_material_property(nn, "", unreal.MaterialProperty.MP_NORMAL)
M.connect_material_property(vparam(w, "Color", (0.003, 0.005, 0.009, 1), -400, -200), "", unreal.MaterialProperty.MP_BASE_COLOR)
M.connect_material_property(sparam(w, "Roughness", 0.1, -400, 0), "", unreal.MaterialProperty.MP_ROUGHNESS)
M.connect_material_property(sparam(w, "Specular", 0.6, -400, 100), "", unreal.MaterialProperty.MP_SPECULAR)
M.recompile_material(w)
A.save_loaded_asset(w)
mi_w = unreal.load_asset(MATS + "/MI_Water")
M.set_material_instance_scalar_parameter_value(mi_w, "Ripple", 0.16)
M.set_material_instance_scalar_parameter_value(mi_w, "Roughness", 0.1)
A.save_loaded_asset(mi_w)

# ---------------------------------------------------------------- mist
m = material(MATS + "/M_Mist")
m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
m.set_editor_property("two_sided", True)
wp = node(m, "WorldPosition", -1800, 300)
xz = node(m, "ComponentMask", -1650, 300, r=True, g=False, b=True, a=False)
link(wp, xz)
uva = drifting_uv(m, xz, 900.0, (0.012, 0.002), -1450, 200)
uvb = drifting_uv(m, xz, 420.0, (-0.006, 0.004), -1450, 550)
ta = node(m, "TextureSample", -1050, 200, texture=mist_tex, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE)
link(uva, ta, "UVs")
tb = node(m, "TextureSample", -1050, 550, texture=mist_tex, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE)
link(uvb, tb, "UVs")
billow = mul(m, ta, tb, -800, 350)
billow = mul(m, billow, node(m, "Constant", -950, 450, r=2.2), -650, 350)
# card shape: thick at the bottom (water), fading upward; soft left/right ends
tc = node(m, "TextureCoordinate", -1450, 900)
u = node(m, "ComponentMask", -1300, 850, r=True, g=False, b=False, a=False)
link(tc, u)
v = node(m, "ComponentMask", -1300, 1000, r=False, g=True, b=False, a=False)
link(tc, v)
su = node(m, "Sine", -1150, 850, period=2.0)
link(mul(m, u, node(m, "Constant", -1300, 930, r=1.0), -1200, 850), su)
vbot = node(m, "Power", -1000, 1000)
link(v, vbot, "Base")
link(node(m, "Constant", -1150, 1080, r=1.6), vbot, "Exp")
shape = mul(m, su, vbot, -850, 900)
df = node(m, "DepthFade", -850, 1100)
link(node(m, "Constant", -1000, 1200, r=120.0), df, "FadeDistance")
# fade out close to the camera: saturate((pixel depth - 150) / 400)
pd = node(m, "PixelDepth", -1150, 1250)
pdo = add(m, pd, node(m, "Constant", -1150, 1330, r=-150.0), -1000, 1250)
pdd = mul(m, pdo, node(m, "Constant", -1000, 1350, r=1.0 / 400.0), -900, 1250)
cdf = node(m, "Saturate", -800, 1250)
link(pdd, cdf)
op = mul(m, billow, shape, -500, 600)
op = mul(m, op, df, -350, 700)
op = mul(m, op, cdf, -200, 800)
op = mul(m, op, sparam(m, "Opacity", 0.35, -350, 950), -50, 800)
sat = node(m, "Saturate", 100, 800)
link(op, sat)
M.connect_material_property(sat, "", unreal.MaterialProperty.MP_OPACITY)
M.connect_material_property(mul(m, vparam(m, "Color", (0.42, 0.5, 0.66, 1), -350, 100),
                                sparam(m, "Brightness", 0.55, -350, 250), -100, 150), "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
M.recompile_material(m)
A.save_loaded_asset(m)

# ---------------------------------------------------------------- level dressing
for a in EAS.get_all_level_actors():
    if TAG in [str(t) for t in a.tags]:
        EAS.destroy_actor(a)
by_label = {}
for a in EAS.get_all_level_actors():
    by_label.setdefault(a.get_actor_label(), a)


def find(prefix):
    for l, a in by_label.items():
        if l.startswith(prefix):
            return a
    raise RuntimeError("no actor " + prefix)


def tagit(a, label):
    a.set_actor_label("SV2_" + label)
    a.tags = list(a.tags) + [TAG]
    a.set_folder_path("SwampV2")
    return a


def copy(src_prefix, label, loc, yaw=None, scale=None):
    src = find(src_prefix)
    a = EAS.duplicate_actor(src)
    a.set_actor_location(unreal.Vector(*loc), False, False)
    if yaw is not None:
        r = src.get_actor_rotation()
        a.set_actor_rotation(unreal.Rotator(r.roll, r.pitch, yaw), False)
    if scale is not None:
        a.set_actor_scale3d(src.get_actor_scale3d() * scale)
    return tagit(a, label)


# mist cards: vertical planes standing in the water, several depths, overlapping along the swamp
plane = unreal.load_asset("/Engine/BasicShapes/Plane")
mist_mat = unreal.load_asset(MATS + "/M_Mist")
k = 0
# (a 4th, tall far layer cost ~4 ms of GPU for little: the height fog already hazes that distance)
# (no layer in front of the path: between camera and player it covered the whole screen and cost ~5 ms)
for y, height, op, step in ((-260, 150, 0.45, 1600), (-750, 220, 0.5, 2000), (-1500, 300, 0.55, 2400)):
    x = -900.0 + rng.uniform(0, step * 0.5)
    while x < 8600:
        length = step * rng.uniform(1.3, 1.5)
        a = EAS.spawn_actor_from_object(plane, unreal.Vector(x, y + rng.uniform(-60, 60), height * 0.5 - 35), unreal.Rotator(90, 0, 0))
        a.set_actor_scale3d(unreal.Vector(length / 100.0, height / 100.0, 1.0))
        c = a.static_mesh_component
        c.set_material(0, mist_mat)
        c.set_cast_shadow(False)
        c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        tagit(a, "Mist_%02d" % k)
        k += 1
        x += step
# per-card opacity via a material instance per depth layer (keeps it data-only)
layers = {}
for a in EAS.get_all_level_actors():
    l = a.get_actor_label()
    if l.startswith("SV2_Mist_"):
        y = a.get_actor_location().y
        op = 0.3 if y > 0 else (0.6 if y > -500 else 0.65 if y > -1100 else 0.7 if y > -2000 else 0.75)
        key = "%.2f" % op
        if key not in layers:
            path = MATS + "/MI_Mist_%s" % key.replace(".", "")
            mi = unreal.load_asset(path) if A.does_asset_exist(path) else T.create_asset(
                path.rsplit("/", 1)[1], MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
            mi.set_editor_property("parent", mist_mat)
            M.set_material_instance_scalar_parameter_value(mi, "Opacity", op)
            A.save_loaded_asset(mi)
            layers[key] = mi
        a.static_mesh_component.set_material(0, layers[key])

# distant watchtower over the swamp: lit window + red beacon (reflects in the water)
tw = copy("Watchtower", "Tower", (TOWER_X, TOWER_Y, -40), yaw=200.0, scale=1.0)
o, e = tw.get_actor_bounds(False)
top = o.z + e.z
lamp = copy("RedLamp", "Beacon", (o.x, o.y, top + 10), scale=1.0)
copy("RedLampLight", "BeaconLight", (o.x, o.y, top + 25))
src_tw, src_win = find("Watchtower"), find("TowerWindowLight")
off = src_win.get_actor_location() - src_tw.get_actor_location()
yaw = math.radians(200.0 - src_tw.get_actor_rotation().yaw)
rx = off.x * math.cos(yaw) - off.y * math.sin(yaw)
ry = off.x * math.sin(yaw) + off.y * math.cos(yaw)
tl = tw.get_actor_location()
copy("TowerWindowLight", "TowerWindow", (tl.x + rx, tl.y + ry, tl.z + off.z))

# lily pads and leaves on the water around the path (not on it)
for i in range(14):
    x = rng.uniform(2300, 4300)
    y = rng.choice([rng.uniform(-750, -90), rng.uniform(70, 260)])
    copy("At_LilyPads_A" if i % 2 else "At_LilyPads_B", "Lily_%02d" % i, (x, y, 2), yaw=rng.uniform(0, 360),
         scale=rng.uniform(0.7, 1.2))
for i in range(10):
    copy("Leaf", "Leaf_%02d" % i, (rng.uniform(2300, 4300), rng.uniform(-500, 220), 1), yaw=rng.uniform(0, 360))

# a mossy fallen log lying across the back of the pond
copy("FallenLog_Water", "Log", (3300, -760, -35), yaw=28.0, scale=1.1)
copy("Pl_MossRock_A", "Rock_A", (2950, -330, -30), yaw=40.0)
copy("Pl_MossRock_B", "Rock_B", (3950, -420, -40), yaw=110.0)

# dark foreground reeds between the camera and the pond (sparse, at different depths)
for i, x in enumerate(range(2450, 4400, 380)):
    copy("Reeds_Front", "FrontReeds_%02d" % i, (x + rng.uniform(-90, 90), rng.uniform(380, 520), -105),
         yaw=rng.uniform(0, 360), scale=rng.uniform(0.8, 1.25))
copy("Rock_Front", "FrontRock_A", (2700, 470, -70), yaw=30.0)
copy("Rock_Front", "FrontRock_B", (4050, 430, -70), yaw=200.0, scale=0.8)

# a bough with hanging vines over the pond
copy("At_Bough_B", "Bough", (3250, -430, 640), yaw=170.0)
copy("At_Vines_C", "Vines_A", (3150, -260, 680))
copy("At_Vines_B", "Vines_B", (3600, -520, 860))

# fireflies low over the water
for i in range(10):
    copy("At_Firefly", "Firefly_%02d" % i, (rng.uniform(2300, 4300), rng.uniform(-700, -60), rng.uniform(40, 170)))

LES.save_current_level()
print("SWAMP_V2_DONE", k, "mist cards;", len([a for a in EAS.get_all_level_actors() if TAG in [str(t) for t in a.tags]]), "actors")
