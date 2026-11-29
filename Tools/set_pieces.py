"""Chapter 1 set pieces less flat: the waterfall cliffs, cliffs, cave arch and the dam get a real surface (rock strata /
cast concrete, projected in world space so it never stretches with the mesh), darker and wetter toward the water,
mossy on the tops; and dark vines / moss hanging over their top edges plus ferns at their feet break up the box shapes.
Textures: Tools/make_set_textures.py (Saved/DepthTex/T_SP_*.png). Dressing cards are look-only, tagged "SetDress"
(re-running replaces them). Every rock in the swamp switches to the new rock material; concrete only on the dam.
Run in the editor on Lvl_Forest01 (saves the level)."""
import os
import random
import unreal

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
SRC = os.path.join(ROOT, "Saved", "DepthTex")
DST = "/Game/Forest/SetPieces"
TAG = "SetDress"
PLANE = unreal.load_asset("/Engine/BasicShapes/Plane")
rng = random.Random(404)

tasks = []
for n in ("Rock", "Concrete", "Mud", "Metal"):
    t = unreal.AssetImportTask()
    t.filename = os.path.join(SRC, "T_SP_%s.png" % n)
    t.destination_path = DST
    t.automated = True
    t.replace_existing = True
    t.save = True
    tasks.append(t)
AT.import_asset_tasks(tasks)
TEX = {n: unreal.load_asset(DST + "/T_SP_" + n) for n in ("Rock", "Concrete", "Mud", "Metal")}
for tx in TEX.values():
    tx.set_editor_property("srgb", False)
    EAL.save_loaded_asset(tx)

MPATH = DST + "/M_SetSurface"
if EAL.does_asset_exist(MPATH):
    mat = unreal.load_asset(MPATH)
    MEL.delete_all_material_expressions(mat)
else:
    mat = AT.create_asset("M_SetSurface", DST, unreal.Material, unreal.MaterialFactoryNew())


def node(cls, x, y, **props):
    e = MEL.create_material_expression(mat, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


def link(a, b, pin="", out=""):
    MEL.connect_material_expressions(a, out, b, pin)


# world-space projection: u = (x + y) / scale, v = -z / scale  (faces toward the camera and side faces both read)
wp = node(unreal.MaterialExpressionWorldPosition, -1800, 0)
mx = node(unreal.MaterialExpressionComponentMask, -1600, -60, r=True, g=False, b=False, a=False)
my = node(unreal.MaterialExpressionComponentMask, -1600, 20, r=False, g=True, b=False, a=False)
mz = node(unreal.MaterialExpressionComponentMask, -1600, 100, r=False, g=False, b=True, a=False)
for m in (mx, my, mz):
    link(wp, m)
u = node(unreal.MaterialExpressionAdd, -1420, -20)
link(mx, u, "A"); link(my, u, "B")
vneg = node(unreal.MaterialExpressionMultiply, -1420, 100, const_b=-1.0)
link(mz, vneg, "A")
uv = node(unreal.MaterialExpressionAppendVector, -1260, 40)
link(u, uv, "A"); link(vneg, uv, "B")
scale = node(unreal.MaterialExpressionScalarParameter, -1260, 160, parameter_name="TexScale", default_value=900.0)
uvs = node(unreal.MaterialExpressionDivide, -1100, 60)
link(uv, uvs, "A"); link(scale, uvs, "B")
tex = node(unreal.MaterialExpressionTextureSampleParameter2D, -920, 40, parameter_name="Tex", texture=TEX["Rock"],
           sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
link(uvs, tex, "UVs")
tr = node(unreal.MaterialExpressionComponentMask, -700, 40, r=True, g=False, b=False, a=False)
link(tex, tr, "", "RGB")
# wet / dark toward the water line: lerp(WetDark, 1, saturate((z - WetZ) / WetH))
wz = node(unreal.MaterialExpressionScalarParameter, -1100, 300, parameter_name="WetZ", default_value=-120.0)
wh = node(unreal.MaterialExpressionScalarParameter, -1100, 380, parameter_name="WetH", default_value=700.0)
zsub = node(unreal.MaterialExpressionSubtract, -920, 280)
link(mz, zsub, "A"); link(wz, zsub, "B")
zdiv = node(unreal.MaterialExpressionDivide, -780, 300)
link(zsub, zdiv, "A"); link(wh, zdiv, "B")
zsat = node(unreal.MaterialExpressionSaturate, -650, 300)
link(zdiv, zsat)
wd = node(unreal.MaterialExpressionScalarParameter, -650, 400, parameter_name="WetDark", default_value=0.35)
wet = node(unreal.MaterialExpressionLinearInterpolate, -500, 320, const_b=1.0)
link(wd, wet, "A"); link(zsat, wet, "Alpha")
col = node(unreal.MaterialExpressionVectorParameter, -700, -160, parameter_name="Color", default_value=unreal.LinearColor(0.1, 0.13, 0.2, 1))
c1 = node(unreal.MaterialExpressionMultiply, -500, -60)
link(col, c1, "A"); link(tr, c1, "B")
c2 = node(unreal.MaterialExpressionMultiply, -350, 0)
link(c1, c2, "A"); link(wet, c2, "B")
# moss on surfaces facing up
nrm = node(unreal.MaterialExpressionVertexNormalWS, -900, 520)
nz = node(unreal.MaterialExpressionComponentMask, -750, 520, r=False, g=False, b=True, a=False)
link(nrm, nz)
nzs = node(unreal.MaterialExpressionMultiply, -620, 520, const_b=3.0)
link(nz, nzs, "A")
nzo = node(unreal.MaterialExpressionSubtract, -500, 520, const_b=1.8)
link(nzs, nzo, "A")
nsat = node(unreal.MaterialExpressionSaturate, -380, 520)
link(nzo, nsat)
moss = node(unreal.MaterialExpressionVectorParameter, -500, 640, parameter_name="Moss", default_value=unreal.LinearColor(0.035, 0.07, 0.05, 1))
# tops: their own projection from above (x, y), so flat ground is not streaked
uvt = node(unreal.MaterialExpressionAppendVector, -1260, 760)
link(mx, uvt, "A"); link(my, uvt, "B")
uvts = node(unreal.MaterialExpressionDivide, -1100, 760)
link(uvt, uvts, "A"); link(scale, uvts, "B")
tex2 = node(unreal.MaterialExpressionTextureSampleParameter2D, -920, 760, parameter_name="Tex", texture=TEX["Rock"],
            sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
link(uvts, tex2, "UVs")
tr2 = node(unreal.MaterialExpressionComponentMask, -700, 760, r=True, g=False, b=False, a=False)
link(tex2, tr2, "", "RGB")
mm = node(unreal.MaterialExpressionMultiply, -350, 640)
link(moss, mm, "A"); link(tr2, mm, "B")
fin = node(unreal.MaterialExpressionLinearInterpolate, -180, 200)
link(c2, fin, "A"); link(mm, fin, "B"); link(nsat, fin, "Alpha")
MEL.connect_material_property(fin, "", unreal.MaterialProperty.MP_BASE_COLOR)
rough = node(unreal.MaterialExpressionScalarParameter, -180, 420, parameter_name="Roughness", default_value=0.8)
spec = node(unreal.MaterialExpressionScalarParameter, -180, 500, parameter_name="Specular", default_value=0.3)
MEL.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
MEL.connect_material_property(spec, "", unreal.MaterialProperty.MP_SPECULAR)
MEL.recompile_material(mat)
EAL.save_loaded_asset(mat)


def mi(name, texname, color, scale, wetdark, rough, spec, moss=None):
    p = DST + "/MI_SP_" + name
    m = unreal.load_asset(p) if EAL.does_asset_exist(p) else AT.create_asset("MI_SP_" + name, DST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    m.set_editor_property("parent", mat)
    MEL.set_material_instance_texture_parameter_value(m, "Tex", TEX[texname])
    MEL.set_material_instance_vector_parameter_value(m, "Color", unreal.LinearColor(*color, 1))
    if moss:
        MEL.set_material_instance_vector_parameter_value(m, "Moss", unreal.LinearColor(*moss, 1))
    for k, v in (("TexScale", scale), ("WetDark", wetdark), ("Roughness", rough), ("Specular", spec)):
        MEL.set_material_instance_scalar_parameter_value(m, k, v)
    EAL.save_loaded_asset(m)
    return m


ROCK = mi("Rock", "Rock", (0.085, 0.11, 0.165), 700.0, 0.3, 0.75, 0.3)
MOSS = mi("Moss", "Rock", (0.03, 0.058, 0.03), 500.0, 0.5, 0.9, 0.15)       # the moss ledges on the falls
GROUND = mi("Ground", "Mud", (0.05, 0.055, 0.06), 420.0, 0.45, 0.95, 0.08, moss=(0.034, 0.042, 0.034))
METAL = mi("Metal", "Metal", (0.060, 0.066, 0.075), 500.0, 0.5, 0.55, 0.45, moss=(0.03, 0.04, 0.032))
CONC = mi("Concrete", "Concrete", (0.085, 0.092, 0.105), 1100.0, 0.4, 0.85, 0.2)

# ------------------------------------------------------------------ swap the materials
swapped = 0
big = []
for a in EAS.get_all_level_actors():
    if not isinstance(a, unreal.StaticMeshActor):
        continue
    c = a.static_mesh_component
    lab = str(a.get_actor_label())
    if lab == "FL_FactoryOutside":                        # the factory's outside wall: corrugated cladding
        for i in range(c.get_num_materials()):
            if c.get_material(i) and c.get_material(i).get_name() == "MI_Metal":
                c.set_material(i, METAL); swapped += 1
        continue                                          # no vines: from the game camera they float inside the factory
        continue
    if lab == "FL_Base":                                  # its concrete foundation
        c.set_material(0, CONC); swapped += 1
        continue
    if a.get_actor_location().x > 40000:
        continue
    for i in range(c.get_num_materials()):
        m = c.get_material(i)
        n = m.get_name() if m else ""
        if n == "MI_Rock":
            c.set_material(i, ROCK); swapped += 1
        elif n == "MI_Ground":
            c.set_material(i, GROUND); swapped += 1
        elif n == "MI_Moss" and lab.startswith("Pl_"):
            c.set_material(i, MOSS); swapped += 1
        elif n == "MI_Concrete" and lab.startswith("Pl_"):
            c.set_material(i, CONC); swapped += 1
    if lab.startswith(("Pl_Falls", "Pl_Cliff", "Pl_CaveArch", "Pl_Dam")):
        big.append(a)

# ------------------------------------------------------------------ dressing: vines over the top, ferns at the feet
for a in EAS.get_all_level_actors():
    if TAG in [str(t) for t in a.tags]:
        a.destroy_actor()
D = "/Game/Forest/Depth/"
HANG_T = unreal.load_asset(D + "T_DL_FGHang")
PLANT_T = unreal.load_asset(D + "T_DL_FGPlants")
DEPTH_M = unreal.load_asset(D + "M_DepthCard")


def dmi(name, tex, color):
    p = DST + "/MI_SD_" + name
    m = unreal.load_asset(p) if EAL.does_asset_exist(p) else AT.create_asset("MI_SD_" + name, DST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    m.set_editor_property("parent", DEPTH_M)
    MEL.set_material_instance_texture_parameter_value(m, "Tex", tex)
    MEL.set_material_instance_vector_parameter_value(m, "Tint", unreal.LinearColor(*color, 1))
    EAL.save_loaded_asset(m)
    return m


VINE = dmi("Vines", HANG_T, (0.006, 0.011, 0.012))
FERN = dmi("Ferns", PLANT_T, (0.005, 0.009, 0.010))
count = [0]


def card(m, x, y, z_bottom, w, h, flip):
    a = EAS.spawn_actor_from_object(PLANE, unreal.Vector(x, y, z_bottom + h / 2), unreal.Rotator(roll=90.0, pitch=0.0, yaw=0.0))
    a.set_actor_scale3d(unreal.Vector((-1 if flip else 1) * w / 100.0, h / 100.0, 1))
    c = a.static_mesh_component
    c.set_material(0, m)
    c.set_collision_profile_name("NoCollision")
    c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    c.set_editor_property("cast_shadow", False)
    a.tags = [TAG]
    a.set_actor_label("SD_%d" % count[0])
    a.set_folder_path("SetDress")
    count[0] += 1


for a in big:
    o, e = a.get_actor_bounds(False)
    front = o.y + e.y + 25.0
    top, x0, x1 = o.z + e.z, o.x - e.x, o.x + e.x
    # vines draping over the top edge: kept inside the piece's width and hung from just below its top, so none
    # hang in the air beside it or above it
    x = x0
    while x < x1 - 150:
        h = rng.uniform(650, 1050)           # long: their ends must reach down into the picture (top ~z 1000 here)
        w = min(h * 4.0 * 0.4, (x1 - x0) * 0.6)
        cx = min(x + w / 2, x1 - w / 2)
        card(VINE, cx, front + rng.uniform(0, 40), top - 30 - h, w, h, rng.random() < 0.5)
        x += w * rng.uniform(0.7, 1.1)
    x = x0 - 120
    while x < x1 + 120:                     # ferns and rubble at the foot
        h = rng.uniform(110, 180)
        card(FERN, x, front + rng.uniform(10, 60), -40.0, h * 4.0 * 0.6, h, rng.random() < 0.5)
        x += h * 4.0 * 0.6 * rng.uniform(0.7, 1.1)

# low dark grass along the front edge of the raised yard / high ground banks (the bright edge line)
GRASS = unreal.load_asset("/Game/Forest/Depth/MI_HG_Deco")       # made by hide_grass.py (dark, no moonlit tips)
for a in EAS.get_all_level_actors():
    lab = str(a.get_actor_label())
    if not lab.startswith(("Bank_Yard", "Bank_High", "Bank_Rest", "Bank_End")):
        continue
    o, e = a.get_actor_bounds(False)
    x = o.x - e.x
    while x < o.x + e.x:
        h = rng.uniform(70, 120)
        card(GRASS, x + h * 0.5, o.y + e.y - rng.uniform(20, 60), o.z + e.z - h * 0.45, h, h, rng.random() < 0.5)
        x += h * rng.uniform(0.6, 0.9)

unreal.EditorLoadingAndSavingUtils.save_current_level()
print("SETPIECES_DONE swapped", swapped, "big", len(big), "cards", count[0])
