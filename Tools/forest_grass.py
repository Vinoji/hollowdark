"""Chapter 1 Ghibli grass (after Kristof Dedene "Ghibli/BoTW Anime Stylized Grass"): unlit emission blades whose
colour is a painted ramp from dark roots to bright tips (vertex colour R = height, G = per-clump shift), with soft
painted shadow patches across the ground, and little flowers. Keeps M_Sway's wind and the bend away from the child
and the hunters (MPC_Hollow KidPos / EnemyPos). Meshes: Tools/blender_sunken_ruins.py v8 (SM_RU_GGrass*).
Swaps the forest's grass tufts (At_Grass_*, At_GrassPath). Rerunnable; exec'd from Tools/forest_places.py."""
import os
import random
import unreal

M = unreal.MaterialEditingLibrary
A = unreal.EditorAssetLibrary
T = unreal.AssetToolsHelpers.get_asset_tools()
E = unreal.MaterialProperty
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
PROJ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
MATS = "/Game/Forest/Materials"
KIT = "/Game/Ruins/Kit"
SRC = os.path.join(PROJ, "Saved", "SunkenRuins")
MPC = unreal.load_asset(MATS + "/MPC_Hollow")


def node(m, cls, x, y, **props):
    n = M.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
    for k, v in props.items():
        n.set_editor_property(k, v)
    return n


def link(a, b, pin, out=""):
    M.connect_material_expressions(a, out, b, pin)


_src = open(os.path.join(PROJ, "Tools", "forest_atmo_import." + "p" + "y"), encoding="utf-8").read()
exec(_src[_src.index("def bend("):_src.index("def material(")])          # bend() + build_sway(): wind and the push


def vp(m, name, c, x, y):
    return node(m, "VectorParameter", x, y, parameter_name=name, default_value=unreal.LinearColor(*c, 1))


def sp(m, name, v, x, y):
    return node(m, "ScalarParameter", x, y, parameter_name=name, default_value=v)


def build_toon_grass(m):
    build_sway(m)                                                           # noqa: F821  (WPO: sway + bend)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    vc = node(m, "VertexColor", -2600, -900)
    t = node(m, "ComponentMask", -2400, -950, r=True, g=False, b=False, a=False); link(vc, t, "")
    g = node(m, "ComponentMask", -2400, -850, r=False, g=True, b=False, a=False); link(vc, g, "")
    gs = node(m, "Subtract", -2250, -850, const_b=0.5); link(g, gs, "A")
    gk = node(m, "Multiply", -2100, -850, const_b=0.18); link(gs, gk, "A")
    tt = node(m, "Add", -1950, -920); link(t, tt, "A"); link(gk, tt, "B")      # each clump's ramp a little shifted

    def step(name, v, y, val):
        p = sp(m, name, v, -1950, y)
        p2 = node(m, "Add", -1800, y + 50, const_b=0.04); link(p, p2, "A")
        s = node(m, "SmoothStep", -1650, y); link(p, s, "Min"); link(p2, s, "Max"); link(val, s, "Value")
        return s
    s1, s2 = step("Band1", 0.3, -800, tt), step("Band2", 0.68, -700, tt)
    c1 = node(m, "LinearInterpolate", -1450, -1100)
    link(vp(m, "ColorRoot", (0.01, 0.025, 0.02), -1700, -1250), c1, "A")
    link(vp(m, "ColorMid", (0.035, 0.09, 0.05), -1700, -1150), c1, "B"); link(s1, c1, "Alpha")
    c2 = node(m, "LinearInterpolate", -1300, -1000)
    link(c1, c2, "A"); link(vp(m, "ColorTip", (0.12, 0.28, 0.12), -1500, -950), c2, "B"); link(s2, c2, "Alpha")
    wp = node(m, "WorldPosition", -2600, -500)                              # painted shadow patches over the ground
    wd = node(m, "Divide", -2400, -500); link(wp, wd, "A"); link(sp(m, "PatchSize", 420.0, -2600, -400), wd, "B")
    nz = node(m, "Noise", -2200, -500)
    nz.set_editor_property("scale", 1.0); nz.set_editor_property("levels", 2)
    nz.set_editor_property("output_min", 0.0); nz.set_editor_property("output_max", 1.0)
    link(wd, nz, "World Position")
    ps = node(m, "SmoothStep", -2000, -500)
    link(node(m, "Constant", -2200, -380, r=0.52), ps, "Min"); link(node(m, "Constant", -2200, -330, r=0.58), ps, "Max"); link(nz, ps, "Value")
    sh = node(m, "LinearInterpolate", -1800, -500)
    link(node(m, "Constant", -2000, -380, r=1.0), sh, "A"); link(sp(m, "ShadowMul", 0.55, -2000, -300), sh, "B"); link(ps, sh, "Alpha")
    cs = node(m, "Multiply", -1100, -900); link(c2, cs, "A"); link(sh, cs, "B")
    em = node(m, "Multiply", -950, -900); link(cs, em, "A"); link(sp(m, "Strength", 1.0, -1100, -780), em, "B")
    M.connect_material_property(em, "", E.MP_EMISSIVE_COLOR)


def material(name, build):
    path = MATS + "/" + name
    m = unreal.load_asset(path) if A.does_asset_exist(path) else None
    if m:
        M.delete_all_material_expressions(m)
    else:
        m = T.create_asset(name, MATS, unreal.Material, unreal.MaterialFactoryNew())
    build(m)
    M.recompile_material(m)
    A.save_loaded_asset(m)
    return m


def mi(name, parent, vecs, scalars):
    path = MATS + "/" + name
    inst = unreal.load_asset(path) if A.does_asset_exist(path) else \
        T.create_asset(name, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    M.set_material_instance_parent(inst, parent)
    for k, v in vecs.items():
        M.set_material_instance_vector_parameter_value(inst, k, unreal.LinearColor(*v, 1))
    for k, v in scalars.items():
        M.set_material_instance_scalar_parameter_value(inst, k, v)
    A.save_loaded_asset(inst)
    return inst


WIND = {"SwayAmount": 5.0, "SwayHeight": 70.0, "SwaySpeed": 0.4, "Bend": 36.0, "BendRadius": 105.0}
base = material("M_ToonGrass", build_toon_grass)
GRASS = mi("MI_FO_ToonGrass", base, {"ColorRoot": (0.006, 0.016, 0.014), "ColorMid": (0.022, 0.058, 0.036), "ColorTip": (0.07, 0.16, 0.075)},
           dict(WIND, Strength=0.85, Band1=0.4, Band2=0.8))
FLOWER = mi("MI_FO_ToonFlower", base, {"ColorRoot": (0.3, 0.2, 0.3), "ColorMid": (0.3, 0.2, 0.3), "ColorTip": (0.4, 0.3, 0.42)},
            dict(WIND, Strength=0.6, ShadowMul=0.8))

NAMES = ("SM_RU_GGrassA", "SM_RU_GGrassB", "SM_RU_GGrassC")
for name in NAMES:                                     # a reimport keeps the asset's stored options: vertex colours on
    old = unreal.load_asset(KIT + "/" + name) if A.does_asset_exist(KIT + "/" + name) else None
    if old:
        old.get_editor_property("asset_import_data").set_editor_property("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)
tasks = []
for name in NAMES:
    t = unreal.AssetImportTask()
    t.filename = os.path.join(SRC, name + ".fbx")
    t.destination_path = KIT
    t.automated = True
    t.replace_existing = True
    t.save = True
    opt = unreal.FbxImportUI()
    opt.import_mesh = True
    opt.import_materials = False
    opt.import_textures = False
    opt.import_as_skeletal = False
    opt.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
    d = opt.static_mesh_import_data
    d.combine_meshes = True
    d.import_uniform_scale = 100.0
    d.vertex_color_import_option = unreal.VertexColorImportOption.REPLACE
    d.build_nanite = False
    d.auto_generate_collision = False
    d.generate_lightmap_u_vs = False
    t.options = opt
    tasks.append(t)
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
try:
    T.import_asset_tasks(tasks)
finally:
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 1")
meshes = {}
for name in NAMES:
    sm = unreal.load_asset(KIT + "/" + name)
    for i, s in enumerate(sm.get_editor_property("static_materials")):
        sm.set_material(i, FLOWER if str(s.get_editor_property("material_slot_name")).startswith("Flower") else GRASS)
    A.save_loaded_asset(sm)
    meshes[name] = sm

if "Lvl_Forest01" not in LES.get_current_level().get_path_name():
    LES.load_level("/Game/Forest/Lvl_Forest01")
rng = random.Random(421)
for a in EAS.get_all_level_actors():                    # rerun: drop the fill tufts of the last run first
    if a.get_actor_label().startswith("At_GGrassFill"):
        a.destroy_actor()
n = 0
for a in EAS.get_all_level_actors():
    lab = a.get_actor_label()
    if not (lab.startswith("At_Grass_") or lab.startswith("At_GrassPath")) or not isinstance(a, unreal.StaticMeshActor):
        continue
    path = lab.startswith("At_GrassPath")
    sm = meshes[rng.choice(("SM_RU_GGrassC", "SM_RU_GGrassA") if path else ("SM_RU_GGrassA", "SM_RU_GGrassB", "SM_RU_GGrassA", "SM_RU_GGrassC"))]
    c = a.static_mesh_component
    c.set_static_mesh(sm)
    for i in range(c.get_num_materials()):
        c.set_material(i, None)                         # use the mesh's own grass / flower materials
    n += 1
    if not path and a.get_actor_location().y < 0 and rng.random() < 0.8:      # thicker: two more tufts around each one behind the path
        for _ in range(2):
            l = a.get_actor_location()
            b = EAS.spawn_actor_from_object(meshes[rng.choice(("SM_RU_GGrassA", "SM_RU_GGrassC"))],
                                            unreal.Vector(l.x + rng.uniform(-90, 90), l.y + rng.uniform(-60, 40), l.z - 2),
                                            unreal.Rotator(0, 0, rng.uniform(0, 360)))
            sc = a.get_actor_scale3d().x * rng.uniform(0.7, 1.1)
            b.set_actor_scale3d(unreal.Vector(sc, sc, sc))
            b.static_mesh_component.set_collision_profile_name("NoCollision")
            b.static_mesh_component.set_editor_property("cast_shadow", False)
            b.set_actor_label("At_GGrassFill")
            b.set_folder_path("Atmo")
            b.tags = a.tags
            n += 1
LES.save_current_level()
unreal.log_warning("FOREST GRASS %d" % n)
print("FOREST GRASS tufts", n)
