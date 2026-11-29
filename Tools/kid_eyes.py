"""Boy v6 expressions: the glowing eyes are their own meshes now (Tools/blender_kid.py exports SM_Kid_Eyes_Normal /
Angled / Tired / Closed, same origin as the head). Re-runs kid_v4_apply.py (head without eyes + hair + rim), imports
the four eye meshes next to SM_Kid_Head with MI_Kid_Eyes, and sets them on BP_SideScrollingCharacter; the C++
(ASideScrollingCharacter::UpdateEyes) swaps them: angled while a hunter is onto him, tired when caught, plus a blink.
Run in the editor: Tools/ue_run.py Tools/kid_eyes.py"""
import os
import unreal

A = unreal.EditorAssetLibrary
T = unreal.AssetToolsHelpers.get_asset_tools()
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
exec(open(os.path.join(ROOT, "Tools", "kid_v4_apply.py"), encoding="utf-8").read())

head_path = [p for p in A.list_assets("/Game/Kid", recursive=True) if p.split(".")[-1] == "SM_Kid_Head"][0]
DIR = head_path.rsplit("/", 1)[0]
EYES = unreal.load_asset("/Game/Kid/Materials/MI_Kid_Eyes")
tasks = []
for n in ("Normal", "Angled", "Tired", "Closed"):
    t = unreal.AssetImportTask()
    t.filename, t.destination_path = os.path.join(ROOT, "Saved", "KidProps", "SM_Kid_Eyes_%s.fbx" % n), DIR
    t.automated = t.replace_existing = t.save = True
    o = unreal.FbxImportUI()
    o.import_mesh, o.import_materials, o.import_textures, o.import_as_skeletal = True, False, False, False
    o.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
    d = o.static_mesh_import_data
    d.combine_meshes = True
    d.import_uniform_scale = 100.0
    d.auto_generate_collision = False
    d.build_nanite = False
    t.options = o
    tasks.append(t)
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
try:
    T.import_asset_tasks(tasks)
finally:
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 1")
meshes = {}
for n in ("Normal", "Angled", "Tired", "Closed"):
    m = unreal.load_asset(DIR + "/SM_Kid_Eyes_" + n)
    m.set_material(0, EYES)
    A.save_loaded_asset(m)
    meshes[n] = m

bp = unreal.load_asset("/Game/Variant_SideScrolling/Blueprints/BP_SideScrollingCharacter")
cdo = unreal.get_default_object(bp.generated_class())
for n, m in meshes.items():
    cdo.set_editor_property("eyes_" + n.lower(), m)
cdo.set_editor_property("eyes_material", EYES)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)     # spawned boys only copy values the compiled class knows about
A.save_loaded_asset(bp)
print("KID_EYES_DONE", DIR, list(meshes), "head slots", [str(s.material_slot_name) for s in unreal.load_asset(head_path).static_materials])

# a boy already placed in the open level keeps the values it was loaded with: give it the eyes as well
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
placed = 0
for a in EAS.get_all_level_actors():
    if isinstance(a, unreal.SideScrollingCharacter):
        for n, m in meshes.items():
            a.set_editor_property("eyes_" + n.lower(), m)
        a.set_editor_property("eyes_material", EYES)
        placed += 1
if placed:
    unreal.EditorLoadingAndSavingUtils.save_current_level()
print("KID_EYES_PLACED", placed)
