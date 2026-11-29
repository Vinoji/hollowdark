"""Chapter 1 Ghibli trees: the forest's low-poly tree layers (Tree_Near / Tree_Mid / Tree_Far from forest_level.py)
become the soft Ghibli trees of Tools/blender_sunken_ruins.py v7 (SM_RU_GTree*, light baked in vertex colour,
M_ToonLeaf from Tools/ch2_toon.py) in darker night-forest colours. Same places, so set-piece clearings stay clear.
Labels are kept (clear_view still finds them). Rerunnable. Run from Tools/forest_places.py or by itself."""
import random
import unreal

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
if "Lvl_Forest01" not in LES.get_current_level().get_path_name():
    LES.load_level("/Game/Forest/Lvl_Forest01")
KIT = "/Game/Ruins/Kit/SM_RU_"
DST = "/Game/Forest/Materials"
LEAF = unreal.load_asset("/Game/Ruins/Materials/M_ToonLeaf")
BARK = unreal.load_asset("/Game/Ruins/Materials/MI_RU_ToonBark")


def mi(name, vec, sca):
    p = DST + "/" + name
    m = unreal.load_asset(p) if EAL.does_asset_exist(p) else AT.create_asset(name, DST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(m, LEAF)
    for k, v in vec.items():
        MEL.set_material_instance_vector_parameter_value(m, k, unreal.LinearColor(*v, 1))
    for k, v in sca.items():
        MEL.set_material_instance_scalar_parameter_value(m, k, v)
    EAL.save_loaded_asset(m)
    return m


BANDS = {"Glow": 0.26, "CrevK": 0.9, "BandLo": 0.05, "BandHi": 0.55, "RimLo": 0.8}
FOREST = mi("MI_FO_LeafForest", {"ColorDark": (0.01, 0.03, 0.03), "ColorMid": (0.04, 0.11, 0.08), "ColorLight": (0.16, 0.36, 0.22),
                                 "ColorRim": (0.4, 0.6, 0.6)}, BANDS)
MOSS = mi("MI_FO_LeafMoss", {"ColorDark": (0.015, 0.035, 0.02), "ColorMid": (0.065, 0.12, 0.045), "ColorLight": (0.24, 0.38, 0.12),
                             "ColorRim": (0.48, 0.6, 0.44)}, BANDS)
PINE = mi("MI_FO_LeafPine", {"ColorDark": (0.008, 0.02, 0.03), "ColorMid": (0.028, 0.075, 0.09), "ColorLight": (0.1, 0.24, 0.24),
                             "ColorRim": (0.15, 0.3, 0.36)}, BANDS)
rng = random.Random(311)
LAYER = {  # label: (meshes, scale range, leaf sets)
    "Tree_Near": (("GTreeA", "GTreeB", "GTreeC"), (0.95, 1.2), (FOREST, FOREST, MOSS)),
    "Tree_Mid": (("GTreeA", "GTreeB"), (1.3, 1.7), (FOREST, PINE)),
    "Tree_Far": (("GTreeB", "GTreeA"), (2.2, 3.0), (PINE,)),
    "At_BareTree": (("GTreeA", "GTreeC", "GTreeB"), (1.0, 1.5), (FOREST, MOSS, PINE)),   # the bare haunted trees too
}
meshes = {k: unreal.load_asset(KIT + k) for k in ("GTreeA", "GTreeB", "GTreeC")}
n = 0
for a in EAS.get_all_level_actors():
    lab = a.get_actor_label()
    lab = "At_BareTree" if lab.startswith("At_BareTree") else lab
    if lab not in LAYER or not isinstance(a, unreal.StaticMeshActor):
        continue
    names, (s0, s1), sets = LAYER[lab]
    c = a.static_mesh_component
    c.set_static_mesh(meshes[rng.choice(names)])
    s = rng.uniform(s0, s1)
    a.set_actor_scale3d(unreal.Vector(s, s * rng.uniform(0.9, 1.1), s))
    a.set_actor_rotation(unreal.Rotator(pitch=0, yaw=rng.uniform(-15, 15), roll=0), False)    # light is baked: face the camera
    c.set_material(0, rng.choice(sets))
    if c.get_num_materials() > 1:
        c.set_material(1, BARK)
    c.set_collision_profile_name("NoCollision")
    n += 1
LES.save_current_level()
unreal.log_warning("FOREST GHIBLI trees %d" % n)
print("FOREST GHIBLI trees", n)
