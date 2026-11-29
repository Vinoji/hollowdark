"""Import Saved/MixamoPrep/MX_Clips.fbx (Tools/blender_mixamo_prep.py) and retarget its clips onto the kid's mannequin
skeleton: /Game/Kid/Mixamo/SK_MX (+ clips), IK_MX, IK_Kid, RTG_MX_to_Kid -> /Game/Kid/Anims/A_MX_<Clip>.
Run in the editor (fresh folders; delete /Game/Kid/Mixamo and restart the editor before running it again)."""
import os
import unreal

A = unreal.EditorAssetLibrary
T = unreal.AssetToolsHelpers.get_asset_tools()
SRC = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), "MixamoPrep", "MX_Clips.fbx")
MX = "/Game/Kid/Mixamo"
OUT = "/Game/Kid/Anims"
KID_MESH = "/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple"
ONE_SHOT = ("Kneel", "Climb")

# ---------------------------------------------------------------- import
if not A.does_asset_exist(MX + "/SK_MX"):
    A.make_directory(MX)
    t = unreal.AssetImportTask()
    t.filename = SRC
    t.destination_path = MX
    t.destination_name = "SK_MX"
    t.automated = t.replace_existing = t.save = True
    o = unreal.FbxImportUI()
    o.import_mesh = o.import_as_skeletal = o.import_animations = True
    o.import_materials = o.import_textures = False
    o.create_physics_asset = False
    o.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH
    o.skeletal_mesh_import_data.import_uniform_scale = 1.0
    o.skeletal_mesh_import_data.set_editor_property("use_t0_as_ref_pose", False)
    o.anim_sequence_import_data.import_uniform_scale = 1.0
    o.anim_sequence_import_data.set_editor_property("animation_length", unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
    o.anim_sequence_import_data.set_editor_property("remove_redundant_keys", False)
    t.options = o
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
    try:
        T.import_asset_tasks([t])
    finally:
        unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 1")
mesh = None
clips = []
for p in A.list_assets(MX, recursive=False):
    a = unreal.load_asset(p)
    if isinstance(a, unreal.SkeletalMesh):
        mesh = a
    elif isinstance(a, unreal.AnimSequence):
        clips.append(a)
print("MX mesh", mesh and mesh.get_path_name(), "bounds", mesh and mesh.get_bounds().box_extent, "clips",
      [c.get_name() for c in clips])

# ---------------------------------------------------------------- IK rigs + retargeter
def ik_rig(name, skm):
    path = MX + "/" + name
    rig = unreal.load_asset(path) if A.does_asset_exist(path) else         unreal.IKRigDefinitionFactory.create_new_ik_rig_asset(MX, name)
    c = unreal.IKRigController.get_controller(rig)
    c.set_skeletal_mesh(skm)
    ok = c.apply_auto_generated_retarget_definition()
    print("IKRIG", name, "template", ok, "chains", [ch.chain_name for ch in c.get_retarget_chains()])
    A.save_loaded_asset(rig)
    return rig


src_rig = ik_rig("IK_MX", mesh)
dst_rig = ik_rig("IK_Kid", unreal.load_asset(KID_MESH))
rpath = MX + "/RTG_MX_to_Kid"
rtg = unreal.load_asset(rpath) if A.does_asset_exist(rpath) else     T.create_asset("RTG_MX_to_Kid", MX, unreal.IKRetargeter, unreal.IKRetargetFactory())
rc = unreal.IKRetargeterController.get_controller(rtg)
rc.set_ik_rig(unreal.RetargetSourceOrTarget.SOURCE, src_rig)
rc.set_ik_rig(unreal.RetargetSourceOrTarget.TARGET, dst_rig)
rc.add_default_ops()
rc.assign_ik_rig_to_all_ops(unreal.RetargetSourceOrTarget.SOURCE, src_rig)
rc.assign_ik_rig_to_all_ops(unreal.RetargetSourceOrTarget.TARGET, dst_rig)
rc.auto_map_chains(unreal.AutoMapChainType.FUZZY, True)
rc.auto_align_all_bones(unreal.RetargetSourceOrTarget.TARGET)   # target A-pose -> match the Mixamo T-pose
A.save_loaded_asset(rtg)

# ---------------------------------------------------------------- retarget the clips
for c in clips:
    clip = c.get_name().split("|")[-1].split("_")[-1]
    old = OUT + "/A_MX_" + clip
    if A.does_asset_exist(old):
        A.delete_asset(old)
res = unreal.IKRetargetBatchOperation.duplicate_and_retarget(
    [A.find_asset_data(c.get_path_name()) for c in clips], mesh, unreal.load_asset(KID_MESH), rtg, "", "", "RT_", "", OUT, False, False, True)
for ad in res:
    a = unreal.load_asset(str(ad.package_name))
    if not isinstance(a, unreal.AnimSequence):
        continue
    clip = a.get_name().split("|")[-1].split("_")[-1]
    new = "A_MX_" + clip
    T.rename_assets([unreal.AssetRenameData(a, OUT, new)])
    a = unreal.load_asset(OUT + "/" + new)
    a.set_editor_property("enable_root_motion", False)
    A.save_loaded_asset(a)
    print("RETARGETED", new, round(a.get_play_length(), 2))
print("MX_RETARGET_DONE")
