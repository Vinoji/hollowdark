"""Import Saved/SunkenRuins/*.fbx (Tools/blender_sunken_ruins.py) to /Game/Ruins/Kit with materials by slot:
Stone = blue-grey world-projected stone, Moss = MI_Moss, Wood = MI_Wood, Metal = MI_Metal, Glow = warm lantern light,
Red = banner cloth. Run inside the Hollowlight editor: Tools/ue_run.py Tools/sunken_ruins_import.py"""
import os
import unreal
A = unreal.EditorAssetLibrary
T = unreal.AssetToolsHelpers.get_asset_tools()
ML = unreal.MaterialEditingLibrary
SRC = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), "SunkenRuins")
DEST = "/Game/Ruins/Kit"
MATS = "/Game/Ruins/Materials"
A.make_directory(DEST)
A.make_directory(MATS)


def mi(name, parent, vecs=None, scalars=None, tex=None):
    path = MATS + "/" + name
    inst = unreal.load_asset(path) if A.does_asset_exist(path) else \
        T.create_asset(name, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    ML.set_material_instance_parent(inst, parent)
    for k, v in (vecs or {}).items():
        ML.set_material_instance_vector_parameter_value(inst, k, unreal.LinearColor(*v))
    for k, v in (scalars or {}).items():
        ML.set_material_instance_scalar_parameter_value(inst, k, v)
    for k, v in (tex or {}).items():
        ML.set_material_instance_texture_parameter_value(inst, k, unreal.load_asset(v))
    A.save_loaded_asset(inst)
    return inst


SURF = unreal.load_asset("/Game/Forest/SetPieces/M_SetSurface")
SIL = unreal.load_asset("/Game/Forest/Materials/M_Silhouette")
GLOWM = unreal.load_asset("/Game/Forest/Materials/M_Glow")
stone = mi("MI_RU_KitStone", SURF, {"Color": (0.17, 0.185, 0.215, 1), "Moss": (0.05, 0.075, 0.05, 1)},
           {"TexScale": 300.0, "WetDark": 0.35, "Roughness": 0.85, "Specular": 0.25}, {"Tex": "/Game/Forest/SetPieces/T_SP_Concrete"})
moss = mi("MI_RU_Moss", SIL, {"Color": (0.05, 0.1, 0.045, 1)}, {"Roughness": 0.95, "Specular": 0.1})
wood = mi("MI_RU_Wood", SIL, {"Color": (0.13, 0.075, 0.04, 1)}, {"Roughness": 0.85, "Specular": 0.15})
metal = mi("MI_RU_Metal", SIL, {"Color": (0.06, 0.065, 0.075, 1)}, {"Roughness": 0.45, "Specular": 0.6})
glow = mi("MI_RU_Glow", GLOWM, {"Color": (1.0, 0.55, 0.18, 1)}, {"Strength": 14.0})
red = mi("MI_RU_Cloth", SIL, {"Color": (0.32, 0.02, 0.02, 1)}, {"Roughness": 0.9, "Specular": 0.1})
leaf = mi("MI_RU_Leaf", SIL, {"Color": (0.2, 0.3, 0.04, 1)}, {"Roughness": 0.8, "Specular": 0.2})
pale = mi("MI_RU_Pale", SIL, {"Color": (0.55, 0.55, 0.5, 1)}, {"Roughness": 0.9, "Specular": 0.1})
SLOT = {"Stone": stone, "Moss": moss, "Wood": wood, "Metal": metal, "Glow": glow, "Red": red, "Leaf": leaf, "Pale": pale}

names = sorted(f[:-4] for f in os.listdir(SRC) if f.endswith(".fbx"))
tasks = []
for name in names:
    t = unreal.AssetImportTask()
    t.filename = os.path.join(SRC, name + ".fbx")
    t.destination_path = DEST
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
    d.auto_generate_collision = True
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
    sm = unreal.load_asset(DEST + "/" + name)
    if not sm:
        print("MISSING", name)
        continue
    for i, s in enumerate(sm.get_editor_property("static_materials")):
        slot = str(s.get_editor_property("material_slot_name"))
        m = next((v for k, v in SLOT.items() if slot.startswith(k)), stone)
        if name in ('SM_RU_Pour', 'SM_RU_Foam'):
            m = unreal.load_asset('/Game/Forest/Materials/MI_Waterfall' if name == 'SM_RU_Pour' else '/Game/Forest/Materials/MI_WaterSplash')
        if name.startswith('SM_RU_Rock') and A.does_asset_exist('/Game/Ruins/Materials/MI_RU_ToonStone'):     # Ghibli rocks (Tools/ch2_toon.py)
            m = unreal.load_asset('/Game/Ruins/Materials/MI_RU_Toon' + ('Moss' if slot.startswith('Moss') else 'Stone'))
        if name.startswith('SM_RU_Puddle'):
            m = unreal.load_asset('/Game/Ruins/Materials/MI_RU_Water') or unreal.load_asset('/Game/Forest/Materials/MI_Water')
        sm.set_material(i, m)
    A.save_loaded_asset(sm)
    ok += 1
print("RU_IMPORT_DONE", ok, "of", len(names))
