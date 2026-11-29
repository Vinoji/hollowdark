"""Chapter 1 depth pass: painted silhouette layers far behind the path (trees, hills, peaks; each one hazier with
distance), and dark foreground plants / hanging vines framing the bottom and top of the picture in front of it.
Textures from Tools/make_depth_textures.py (Saved/DepthTex). Every card is look-only: unlit, no collision, no shadows,
tagged "DepthLayers" (re-running replaces the set). The side camera sits 1000 cm in front of the child (Y +1000), 100
above him, FOV 65 (16:9): at camera distance D the picture is 1.27*D wide and 0.72*D tall.
Run in the editor on Lvl_Forest01: Tools/ue_run.py Tools/forest_depth.py  (saves the level)."""
import os
import random
import unreal

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
SRC = os.path.join(ROOT, "Saved", "DepthTex")
DST = "/Game/Forest/Depth"
TAG = "DepthLayers"
PLANE = unreal.load_asset("/Engine/BasicShapes/Plane")
X0, X1 = -4000.0, 40000.0                   # outdoors (the lab interior starts past 40000)
YARD = (9700.0, 13100.0)
HIGH = (30800.0, 36400.0)
rng = random.Random(2026)

# ------------------------------------------------------------------ textures + material
tasks = []
for f in sorted(os.listdir(SRC)):
    if f.startswith("T_DL_") and f.endswith(".png"):
        t = unreal.AssetImportTask()
        t.filename = os.path.join(SRC, f)
        t.destination_path = DST
        t.automated = True
        t.replace_existing = True
        t.save = True
        tasks.append(t)
AT.import_asset_tasks(tasks)
TEX = {n: unreal.load_asset(DST + "/T_DL_" + n) for n in ("Trees", "Hills", "Peaks", "FGPlants", "FGHang", "Trunk")}
for tx in TEX.values():
    tx.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP)
    tx.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
    EAL.save_loaded_asset(tx)

MPATH = DST + "/M_DepthCard"
if EAL.does_asset_exist(MPATH):
    mat = unreal.load_asset(MPATH)
    MEL.delete_all_material_expressions(mat)
else:
    mat = AT.create_asset("M_DepthCard", DST, unreal.Material, unreal.MaterialFactoryNew())
mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
mat.set_editor_property("two_sided", True)
tex = MEL.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, -600, 0)
tex.set_editor_property("parameter_name", "Tex")
tex.set_editor_property("texture", TEX["Trees"])
tint = MEL.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -600, 300)
tint.set_editor_property("parameter_name", "Tint")
tint.set_editor_property("default_value", unreal.LinearColor(0.04, 0.06, 0.08, 1))
mul = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, -250, 100)
MEL.connect_material_expressions(tex, "RGB", mul, "A")
MEL.connect_material_expressions(tint, "", mul, "B")
MEL.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
MEL.connect_material_property(tex, "A", unreal.MaterialProperty.MP_OPACITY_MASK)
MEL.recompile_material(mat)
EAL.save_loaded_asset(mat)


def mi(name, texname, color):
    p = DST + "/MI_DL_" + name
    m = unreal.load_asset(p) if EAL.does_asset_exist(p) else AT.create_asset("MI_DL_" + name, DST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    m.set_editor_property("parent", mat)
    MEL.set_material_instance_texture_parameter_value(m, "Tex", TEX[texname])
    MEL.set_material_instance_vector_parameter_value(m, "Tint", unreal.LinearColor(*color, 1))
    EAL.save_loaded_asset(m)
    return m


# ------------------------------------------------------------------ placing
for a in EAS.get_all_level_actors():
    if TAG in [str(t) for t in a.tags]:
        a.destroy_actor()
count = [0]


def card(m, x, y, z_bottom, w, h, flip=False, label="DL"):
    """A flat picture facing the camera: w wide, h tall, its bottom edge at z_bottom, centred on x."""
    a = EAS.spawn_actor_from_object(PLANE, unreal.Vector(x, y, z_bottom + h / 2), unreal.Rotator(roll=90.0, pitch=0.0, yaw=0.0))
    a.set_actor_scale3d(unreal.Vector((-1 if flip else 1) * w / 100.0, h / 100.0, 1))
    c = a.static_mesh_component
    c.set_material(0, m)
    c.set_collision_profile_name("NoCollision")
    c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    c.set_editor_property("cast_shadow", False)
    c.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
    a.tags = [TAG]
    a.set_actor_label("%s_%d" % (label, count[0]))
    a.set_folder_path("DepthLayers")
    count[0] += 1
    return a


def base_z(x):
    """Height the picture is centred on (the camera follows the child; the yard and the high ground are raised)."""
    return 170.0 + (46.0 if YARD[0] < x < YARD[1] else 140.0 if HIGH[0] < x < HIGH[1] else 0.0)


# far layers: (texture, depth Y, height, bottom z, colour). Width = height * 2 (texture aspect), tiled with mirroring.
LAYERS = [
    ("Trees", -4200.0, 3000.0, -500.0, (0.026, 0.056, 0.058)),
    ("Hills", -6900.0, 3300.0, -900.0, (0.036, 0.070, 0.076)),
    ("Peaks", -10800.0, 3600.0, -500.0, (0.050, 0.084, 0.098)),
]
for name, y, h, zb, col in LAYERS:
    m = mi(name, name, col)
    w = h * 2.0
    D = 1000.0 - y
    margin = 0.64 * D + w                                   # the camera sees this far left/right of the child
    x = X0 - margin + rng.uniform(0, w)
    i = 0
    while x < X1 + margin:
        card(m, x, y + rng.uniform(-60, 60), zb + rng.uniform(-80, 80), w, h, flip=bool(i % 2), label="DL_" + name)
        x += w
        i += 1

# foreground: dark plants rising into the bottom of the picture, vines hanging into the top (sparse clusters)
FGY = 520.0
D = 1000.0 - FGY                                            # 480: the picture is 610 wide, 345 tall at this depth
fgp = mi("FGPlants", "FGPlants", (0.0035, 0.0045, 0.006))
fgh = mi("FGHang", "FGHang", (0.0035, 0.0045, 0.006))
x = X0
while x < X1:
    x += rng.uniform(800, 1700)
    n = rng.choice((1, 2, 2, 3))
    for k in range(n):
        h = rng.uniform(95, 125)
        cz = base_z(x)
        card(fgp, x + k * h * 4.0, FGY + rng.uniform(-40, 40), cz - 0.36 * D - 35, h * 4.0, h, flip=rng.random() < 0.5, label="FG_Plants")
for _ in range(int((X1 - X0) / 2200)):
    x = rng.uniform(X0, X1)
    h = rng.uniform(90, 120)
    cz = base_z(x)
    card(fgh, x, FGY + rng.uniform(-40, 40), cz + 0.36 * D - h * 0.62, h * 4.0, h, flip=rng.random() < 0.5, label="FG_Hang")

# mid-depth hanging moss and vines along the top of the picture (behind the path, in front of the tree layer)
mh = mi("MidHang", "FGHang", (0.010, 0.020, 0.022))
for y, gap, hgt in ((-700.0, (1800, 3400), (330, 430)), (-1500.0, (2200, 4200), (480, 620))):
    D = 1000.0 - y
    x = X0
    while x < X1:
        x += rng.uniform(*gap)
        h = rng.uniform(*hgt)
        card(mh, x, y + rng.uniform(-80, 80), base_z(x) + 0.36 * D - h * 0.55, h * 4.0, h, flip=rng.random() < 0.5, label="DL_MidHang")

# a few huge old trees in the middle distance, in front of the big set pieces, breaking up their flat shapes
mt = mi("Trunk", "Trunk", (0.014, 0.026, 0.028))
x = X0
while x < X1:
    x += rng.uniform(2600, 4600)
    h = rng.uniform(2200, 2800)
    card(mt, x, rng.uniform(-1300, -1050), -260.0, h * 0.5, h, flip=rng.random() < 0.5, label="DL_Trunk")

# the mist a shade greener (teal) for the deep-forest feel; still as dark
for f in EAS.get_all_level_actors():
    if isinstance(f, unreal.ExponentialHeightFog):
        f.component.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(0.044, 0.074, 0.084, 1))

unreal.EditorLoadingAndSavingUtils.save_current_level()
print("DEPTH_DONE cards", count[0])
