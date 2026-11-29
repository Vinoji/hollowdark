"""Boy v3: rigged scarf (cloth sim in C++), locomotion retimed for the child's shorter stride (no foot sliding).
Run in the editor after kid_v2_apply.py: Tools/ue_run.py Tools/kid_v3_apply.py"""
import os
import unreal

A = unreal.EditorAssetLibrary
T = unreal.AssetToolsHelpers.get_asset_tools()
M = unreal.MaterialEditingLibrary
STRIDE = 0.84   # leg length of the child mesh vs the animations' (blender_kid_outfit_v2.LEG)

# ---------------------------------------------------------------- scarf rig (own little skeleton)
src = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), "KidProps",
                   "SK_Kid_ScarfRig.fbx")
t = unreal.AssetImportTask()
t.filename, t.destination_path = src, "/Game/Kid"
t.automated = t.replace_existing = t.save = True
o = unreal.FbxImportUI()
o.import_mesh, o.import_materials, o.import_textures, o.import_animations = True, False, False, False
o.import_as_skeletal = True
o.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH
o.create_physics_asset = False
existing = unreal.load_asset("/Game/Kid/SK_Kid_ScarfRig_Skeleton")
if existing:
    o.skeleton = existing
d = o.skeletal_mesh_import_data
d.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
d.vertex_color_import_option = unreal.VertexColorImportOption.REPLACE
t.options = o
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
try:
    T.import_asset_tasks([t])
finally:
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 1")
rig = unreal.load_asset("/Game/Kid/SK_Kid_ScarfRig")
mi = unreal.load_asset("/Game/Kid/Materials/MI_Kid_Scarf")
M.set_material_instance_scalar_parameter_value(mi, "Flutter", 1.2)   # small ripple; the bones do the big motion
M.set_material_instance_scalar_parameter_value(mi, "Trail", 0.0)
A.save_loaded_asset(mi)
new = []
for m in rig.get_editor_property("materials"):
    s = unreal.SkeletalMaterial()
    s.set_editor_property("material_interface", mi)
    s.set_editor_property("material_slot_name", m.material_slot_name)
    new.append(s)
rig.set_editor_property("materials", new)
A.save_loaded_asset(rig)

# ---------------------------------------------------------------- character
bp = unreal.load_asset("/Game/Variant_SideScrolling/Blueprints/BP_SideScrollingCharacter")
cdo = unreal.get_default_object(bp.generated_class())
cdo.set_editor_property("scarf_rig_mesh", rig)
# ground speed of A_Kid_SneakWalk on the child at rate 1, measured by Saved/q_stride2.py (root 293 - foot drift 41,
# x KidScale) - the sneak walk plays at Speed / this, so the planted foot stays put
cdo.set_editor_property("sneak_anim_speed", 131.0)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
A.save_loaded_asset(bp)

# ---------------------------------------------------------------- locomotion blendspace for the shorter stride
# mannequin clips: walk 300 / jog 600 cm/s at full size -> x KidScale 0.52 -> x STRIDE
bs = unreal.load_asset("/Game/Characters/Mannequins/Anims/Unarmed/BS_Idle_Walk_Run")
WALK_Y, JOG_Y = 300.0 * 0.52 * STRIDE, 380.0
JOG_RATE = JOG_Y / (600.0 * 0.52 * STRIDE)
samples = []
for s in bs.get_editor_property("sample_data"):
    v = s.get_editor_property("sample_value")
    if v.y > 0.0:
        jog = v.y > 300.0 or "Run" in s.get_editor_property("animation").get_name() or "Jog" in s.get_editor_property("animation").get_name()
        s.set_editor_property("sample_value", unreal.Vector(v.x, JOG_Y if jog else WALK_Y, v.z))
        s.set_editor_property("rate_scale", JOG_RATE if jog else 1.0)
    samples.append(s)
bs.set_editor_property("sample_data", samples)
A.save_loaded_asset(bs)
print("KID_V3", rig.get_name(), "sneak", cdo.get_editor_property("sneak_anim_speed"),
      sorted({(round(s.get_editor_property("sample_value").y), round(s.get_editor_property("rate_scale"), 2),
               s.get_editor_property("animation").get_name()) for s in bs.get_editor_property("sample_data")}))
