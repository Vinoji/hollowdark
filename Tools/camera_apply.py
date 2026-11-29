"""Closer, more cinematic side camera for the child-sized hero."""
import unreal
bp = unreal.load_asset("/Game/Variant_SideScrolling/Blueprints/BP_SideScrollingCameraManager")
cdo = unreal.get_default_object(bp.generated_class())
cdo.set_editor_property("current_zoom", 720.0)
cdo.set_editor_property("camera_z_offset", 70.0)
cdo.set_editor_property("camera_x_min_bounds", -2600.0)
cdo.set_editor_property("camera_x_max_bounds", 36700.0)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
unreal.EditorAssetLibrary.save_loaded_asset(bp)
print("CAMERA", cdo.get_editor_property("current_zoom"), cdo.get_editor_property("camera_z_offset"))
