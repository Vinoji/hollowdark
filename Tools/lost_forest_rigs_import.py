"""Import Saved/LostForestRigs/SK_LF_*.fbx (Tools/blender_lost_forest_rigs.py) as skeletal meshes with their clips:
/Game/LostForest/Characters/<Name>/SK_LF_<Name>, its skeleton, and A_<Name>_<Clip> anim sequences (looping clips).
Materials as for the static set. Run inside the editor (Tools/ue_run.py).
RE-IMPORT: UE keeps deleted assets in memory and then does a mesh-only "atomic reimport" (no clips). So first run
Saved/rig_wipe.py (deletes everything under Characters), restart the editor, then run this."""
import os
import unreal

A = unreal.EditorAssetLibrary
T = unreal.AssetToolsHelpers.get_asset_tools()
SRC = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), "LostForestRigs")
ROOT = "/Game/LostForest/Characters"
FM, LM = "/Game/Forest/Materials/", "/Game/LostForest/Materials/"
metal, wood = unreal.load_asset(LM + "MI_Metal"), unreal.load_asset(FM + "MI_Wood")
red, white = unreal.load_asset(FM + "MI_Glow_Red"), unreal.load_asset(FM + "MI_Glow_Search")
ONE_SHOT = {"Pounce"}

report = []
for f in sorted(os.listdir(SRC)):
    if not f.endswith(".fbx"):
        continue
    name = f[:-4]                                  # SK_LF_Hound
    short = name[len("SK_LF_"):]
    folder = ROOT + "/" + short
    if A.does_directory_exist(folder):
        A.delete_directory(folder)
    A.make_directory(folder)
    t = unreal.AssetImportTask()
    t.filename = os.path.join(SRC, f)
    t.destination_path = folder
    t.automated = True
    t.replace_existing = True
    t.save = True
    opt = unreal.FbxImportUI()
    opt.import_mesh = True
    opt.import_as_skeletal = True
    opt.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH
    opt.import_animations = True
    opt.import_materials = False
    opt.import_textures = False
    opt.create_physics_asset = False
    sk = opt.skeletal_mesh_import_data
    sk.import_uniform_scale = 100.0
    sk.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    sk.set_editor_property("use_t0_as_ref_pose", False)
    an = opt.anim_sequence_import_data
    an.import_uniform_scale = 100.0
    an.set_editor_property("animation_length", unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
    an.set_editor_property("remove_redundant_keys", False)
    t.options = opt
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
    try:
        T.import_asset_tasks([t])
    finally:
        unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 1")

    assets = A.list_assets(folder, recursive=False)
    mesh, anims = None, []
    for p in assets:
        a = unreal.load_asset(p)
        if isinstance(a, unreal.SkeletalMesh):
            mesh = a
        elif isinstance(a, unreal.AnimSequence):
            anims.append(a)
    if not mesh:
        report.append((name, "NO MESH"))
        continue
    creature = short in ("Hound", "SentryDog", "AlphaHound")
    mats = mesh.get_editor_property("materials")
    for m in mats:
        slot = str(m.get_editor_property("material_slot_name"))
        m.set_editor_property("material_interface", white if "Glow2" in slot else red if "Glow" in slot
                              else (wood if creature else metal))
    mesh.set_editor_property("materials", mats)
    A.save_loaded_asset(mesh)
    clips = []
    for a in anims:
        # Blender takes come in as "<file>_Anim_<Armature>|<Clip>" or similar: keep only the clip name
        raw = a.get_name()
        clip = raw.split("|")[-1].split("_")[-1]
        new = "A_%s_%s" % (short, clip)
        if raw != new:
            T.rename_assets([unreal.AssetRenameData(a, folder, new)])
        a = unreal.load_asset(folder + "/" + new)
        a.set_editor_property("enable_root_motion", False)
        try:
            a.set_editor_property("b_loop", clip not in ONE_SHOT)
        except Exception:
            pass
        A.save_loaded_asset(a)
        clips.append((clip, round(a.get_play_length(), 2)))
    b = mesh.get_bounds()
    report.append((name, len(mesh.skeleton.get_editor_property("bone_tree")) if hasattr(mesh.skeleton, "bone_tree") else "-",
                   clips, [round(v) for v in b.box_extent.to_tuple()]))
for r in report:
    print("RIGIMPORT", r)
print("RIG_IMPORT_DONE", len(report))
