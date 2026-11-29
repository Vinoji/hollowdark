"""Import the bridge-winch props from Saved/ForestProps (see Tools/blender_bridge_winch.py); Glow slots get the lever glow."""
import os
import unreal

SRC = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), "ForestProps")
MESHES = "/Game/Forest/Meshes"
NAMES = {"SM_LP_LogBridge": "/Game/Forest/Materials/MI_Wood", "SM_LP_Winch": "/Game/Forest/Materials/MI_Wood", "SM_LP_WinchCrank": "/Game/Forest/Materials/MI_Wood", "SM_LP_Rope": "/Game/Forest/Materials/MI_Wood"}

tasks = []
for name in NAMES:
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
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
finally:
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 1")

for name, mat in NAMES.items():
    sm = unreal.load_asset(MESHES + "/" + name)
    for i in range(len(sm.get_editor_property("static_materials"))):
        sm.set_material(i, unreal.load_asset(mat))
    unreal.EditorAssetLibrary.save_loaded_asset(sm)
    bb = sm.get_bounding_box()
    print("MESH", name, sm.get_num_triangles(0), "min", [round(v) for v in bb.min.to_tuple()], "max", [round(v) for v in bb.max.to_tuple()])
print("BRIDGE_IMPORT_DONE")
lever = unreal.load_asset("/Game/LostForest/Env/SM_LF_Lever")
glow = [s.material_interface for s in lever.static_materials if str(s.material_slot_name) == "Glow"]
for name in NAMES:
    sm = unreal.load_asset(MESHES + "/" + name)
    for i, s in enumerate(sm.static_materials):
        if str(s.material_slot_name) == "Glow" and glow:
            sm.set_material(i, glow[0])
        if str(s.material_slot_name) == "Leaf":
            sm.set_material(i, unreal.load_asset("/Game/Forest/Materials/MI_Ground") or unreal.load_asset("/Game/Forest/Materials/MI_Wood"))
    unreal.EditorAssetLibrary.save_loaded_asset(sm)
print("GLOW", glow[0].get_name() if glow else None)
