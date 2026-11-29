"""Imports the real water footstep recordings (Saved/Downloads/water_steps/*.flac, CC-BY 3.0 Blender Foundation,
see Docs/Credits.txt) and puts them on the kid; also sets his walking speed."""
import os, unreal
SRC = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), "Downloads", "water_steps")
tasks = []
for f in ("sfx_step_water_l.flac", "sfx_step_water_r.flac"):
    t = unreal.AssetImportTask()
    t.filename = os.path.join(SRC, f)
    t.destination_path = "/Game/Audio"
    t.destination_name = "S_WaterStep_" + f[-6].upper()
    t.replace_existing = True
    t.automated = True
    t.save = True
    tasks.append(t)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
sounds = [unreal.load_asset("/Game/Audio/" + t.destination_name) for t in tasks]
unreal.log_warning("WATERSTEPS %s" % [(s.get_name(), round(s.get_editor_property("duration"), 2)) if s else None for s in sounds])
bp = unreal.load_asset("/Game/Variant_SideScrolling/Blueprints/BP_SideScrollingCharacter")
cdo = unreal.get_default_object(bp.generated_class())
cdo.set_editor_property("wade_step_sounds", [s for s in sounds if s])
cdo.get_editor_property("character_movement").set_editor_property("max_walk_speed", 380.0)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
unreal.EditorAssetLibrary.save_loaded_asset(bp)
print("WATERSTEPS_DONE", len([s for s in sounds if s]))
