"""Glowing eyes for the human (mannequin) hunters: night-vision goggles (Tools/blender_hunter_goggles.py) on the
C++ AHollowHunter 'Eyes' component, attached to the head bone. Their lenses glow in the lamp colour (white calm ->
red alarm) through EyeMaterial like the robots' eye slits. Robots (tag Kind_*) get no goggles.
Run in the editor on Lvl_Forest01 (stealth_level.py runs it at the end); imports the mesh on first use."""
import os
import unreal

A = unreal.EditorAssetLibrary
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
DEST, NAME = "/Game/Forest/Hunter", "SM_HunterGoggles"
FBX = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), "HunterGoggles", NAME + ".fbx")
FWD, UP = 10.5, 9.5           # face centre from the head bone (cm, world, in the bind pose)
GOGGLE_SCALE = 1.0

if not A.does_asset_exist(DEST + "/" + NAME) or os.environ.get("HL_REIMPORT_GOGGLES"):
    t = unreal.AssetImportTask()
    t.filename, t.destination_path, t.automated, t.replace_existing, t.save = FBX, DEST, True, True, True
    o = unreal.FbxImportUI()
    o.import_mesh, o.import_as_skeletal, o.import_materials, o.import_textures = True, False, False, False
    o.static_mesh_import_data.import_uniform_scale = 100.0
    o.static_mesh_import_data.combine_meshes = True
    t.options = o
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
    try:
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    finally:
        unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 1")
goggles = unreal.load_asset(DEST + "/" + NAME)
eye_mat = unreal.load_asset("/Game/Forest/Materials/MI_Glow_Search")
body = unreal.load_asset("/Game/Kid/Materials/MI_Kid_Body")

n = 0
for h in EAS.get_all_level_actors():
    if not isinstance(h, unreal.HollowHunter):
        continue
    eyes = h.get_editor_property("eyes")
    if any(str(t).startswith("Kind_") for t in h.tags):
        eyes.set_static_mesh(None)
        continue
    eyes.set_static_mesh(goggles)
    for i in range(eyes.get_num_materials()):
        eyes.set_material(i, body)
    m = h.mesh
    head = m.get_socket_transform("head", unreal.RelativeTransformSpace.RTS_WORLD)
    fwd = h.get_actor_forward_vector()
    loc = head.translation + fwd * FWD + unreal.Vector(0, 0, UP)
    want = unreal.Transform(loc, h.get_actor_rotation(), unreal.Vector(GOGGLE_SCALE, GOGGLE_SCALE, GOGGLE_SCALE))
    rel = want.make_relative(head)
    eyes.set_relative_transform(rel, False, False)
    h.set_editor_property("eye_material", eye_mat)
    h.set_editor_property("eye_strength", 180.0)
    n += 1
    print("GOGGLES", h.get_actor_label(), [round(v, 1) for v in rel.translation.to_tuple()],
          [round(v) for v in rel.rotation.rotator().to_tuple()])
print("HUNTER_EYES_DONE", n)
