"""Brighter ripple rings / splash for the hero (instances of M_Ripple / M_Splash put on BP_SideScrollingCharacter)."""
import unreal
A = unreal.EditorAssetLibrary; M = unreal.MaterialEditingLibrary; T = unreal.AssetToolsHelpers.get_asset_tools()
def mi(name, parent, strength, color):
    path = "/Game/Kid/Materials/" + name
    inst = unreal.load_asset(path) or T.create_asset(name, "/Game/Kid/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    M.set_material_instance_parent(inst, unreal.load_asset("/Game/Kid/Materials/" + parent))
    M.set_material_instance_scalar_parameter_value(inst, "Strength", strength)
    M.set_material_instance_vector_parameter_value(inst, "Color", unreal.LinearColor(*color))
    A.save_loaded_asset(inst)
    return inst
bp = unreal.load_asset("/Game/Variant_SideScrolling/Blueprints/BP_SideScrollingCharacter")
cdo = unreal.get_default_object(bp.generated_class())
cdo.set_editor_property("ripple_material", mi("MI_Ripple", "M_Ripple", 4.0, (0.6, 0.72, 0.9, 1)))
cdo.set_editor_property("splash_material", mi("MI_Splash", "M_Splash", 2.5, (0.6, 0.72, 0.9, 1)))
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
A.save_loaded_asset(bp)
print("WATER_FX_TUNED")
