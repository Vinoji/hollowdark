"""Imports Saved/Audio/*.wav to /Game/Audio, marks the ambient ones as looping and hooks the step/landing sounds
onto BP_SideScrollingCharacter. (The ambient actors themselves are placed by forest_level.py.)"""
import unreal, os

SRC = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), "Audio")
LOOPS = {"S_Wind", "S_Night", "S_Hum", "S_Scrape", "S_Waterfall", "S_WalkerHum", "S_WindGust"}
tasks = []
for f in sorted(os.listdir(SRC)):
    if f.endswith(".wav"):
        t = unreal.AssetImportTask()
        t.filename = os.path.join(SRC, f)
        t.destination_path = "/Game/Audio"
        t.destination_name = f[:-4]
        t.replace_existing = True
        t.automated = True
        t.save = True
        tasks.append(t)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)

for name in LOOPS:
    w = unreal.load_asset("/Game/Audio/" + name)
    w.set_editor_property("looping", True)
    unreal.EditorAssetLibrary.save_loaded_asset(w)

bp = unreal.load_asset("/Game/Variant_SideScrolling/Blueprints/BP_SideScrollingCharacter")
cdo = unreal.get_default_object(bp.generated_class())
for prop, name in (("wade_step_sound", "S_WadeStep"), ("water_land_sound", "S_WaterLand"),
                   ("land_step_sound", "S_LandStep"), ("land_thud_sound", "S_LandThud")):
    cdo.set_editor_property(prop, unreal.load_asset("/Game/Audio/" + name))
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
unreal.EditorAssetLibrary.save_loaded_asset(bp)
for t in tasks:
    unreal.log_warning("SOUND %s" % t.destination_name)
print("SOUNDS_DONE", len(tasks))
