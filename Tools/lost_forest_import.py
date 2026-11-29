"""Import Saved/LostForest/*.fbx (Tools/blender_lost_forest.py) to /Game/LostForest/Meshes.
Body slot "Dark": MI_Metal (machines, hazards, industrial), MI_Ground (stone, concrete), MI_Wood (creatures, wood).
"Glow": MI_Glow_Red (warning lights / eyes; warm for the mine lamp). "Glow2": white lamp / cyan lab / warm window.
Run inside the Hollowlight editor: Tools/ue_run.py Tools/lost_forest_import.py"""
import os
import unreal

A = unreal.EditorAssetLibrary
ML = unreal.MaterialEditingLibrary
T = unreal.AssetToolsHelpers.get_asset_tools()
SRC = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), "LostForest")
FMATS = "/Game/Forest/Materials"
MATS, MESHES = "/Game/LostForest/Materials", "/Game/LostForest/Meshes"
A.make_directory(MATS)
A.make_directory(MESHES)


def mi(name, parent, vecs=None, scalars=None):
    path = MATS + "/" + name
    inst = unreal.load_asset(path) if A.does_asset_exist(path) else \
        T.create_asset(name, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    ML.set_material_instance_parent(inst, parent)
    for k, v in (vecs or {}).items():
        ML.set_material_instance_vector_parameter_value(inst, k, unreal.LinearColor(*v))
    for k, v in (scalars or {}).items():
        ML.set_material_instance_scalar_parameter_value(inst, k, v)
    A.save_loaded_asset(inst)
    return inst


sil = unreal.load_asset(FMATS + "/M_Silhouette")
glow = unreal.load_asset(FMATS + "/M_Glow")
metal = mi("MI_Metal", sil, {"Color": (0.05, 0.056, 0.066, 1)}, {"Roughness": 0.45, "Specular": 0.6})
wood = unreal.load_asset(FMATS + "/MI_Wood")
ground = unreal.load_asset(FMATS + "/MI_Ground")
red = unreal.load_asset(FMATS + "/MI_Glow_Red")
white = unreal.load_asset(FMATS + "/MI_Glow_Search")
warm = unreal.load_asset(FMATS + "/MI_Glow_Window")
lantern = unreal.load_asset(FMATS + "/MI_Glow_Lantern")
cyan = mi("MI_Glow_Cyan", glow, {"Color": (0.2, 0.85, 1.0, 1)}, {"Strength": 18})

CREATURE = ("Hound", "AlphaHound", "SentryDog_Head", "Leech", "ParasiteVine", "SporePuff", "ShadowStalker",
            "RootMonster", "CamoStalker", "Pine", "MineSupport")
STONE = ("Debris", "DamWall", "Arch", "Pillar", "SnowRock", "BuildingRuin", "FactoryRuin", "Floodgate")


def body_mat(name):
    if name.startswith("SM_LF_SentryDog_Body") or name == "SM_LF_SentryDog":
        return wood
    if any(name.startswith("SM_LF_" + c) for c in CREATURE):
        return wood
    if any(name.startswith("SM_LF_" + c) for c in STONE):
        return ground
    return metal


def light_mat(name):
    if any(s in name for s in ("Lab", "ElectricFence", "VentGrate")):
        return cyan
    if any(s in name for s in ("FactoryRuin",)):
        return warm
    if "MineLamp" in name:
        return lantern
    return white


tasks = []
names = sorted(f[:-4] for f in os.listdir(SRC) if f.endswith(".fbx"))
for name in names:
    if A.does_asset_exist(MESHES + "/" + name):
        A.delete_asset(MESHES + "/" + name)
    t = unreal.AssetImportTask()
    t.filename = os.path.join(SRC, name + ".fbx")
    t.destination_path = MESHES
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
    d.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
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

ok = 0
for name in names:
    sm = unreal.load_asset(MESHES + "/" + name)
    if not sm:
        print("MISSING", name)
        continue
    for i, s in enumerate(sm.get_editor_property("static_materials")):
        slot = str(s.get_editor_property("material_slot_name"))
        if "Glow2" in slot:
            sm.set_material(i, light_mat(name))
        elif "Glow" in slot:
            sm.set_material(i, lantern if "MineLamp" in name else red)
        else:
            sm.set_material(i, body_mat(name))
    A.save_loaded_asset(sm)
    ok += 1
print("LF_IMPORT_DONE", ok, "of", len(names))
