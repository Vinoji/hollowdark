"""M_LabGlass_Off: a copy of the lab tube glass with its glow cut to 2% (the power-off look; AHollowPowerLever swaps it in)."""
import unreal
MEL = unreal.MaterialEditingLibrary
src = "/Game/LostForest/Lab/M_LabGlass"; dst = "/Game/LostForest/Lab/M_LabGlass_Off"
if unreal.EditorAssetLibrary.does_asset_exist(dst):
    unreal.EditorAssetLibrary.delete_asset(dst)
m = unreal.EditorAssetLibrary.duplicate_asset(src, dst)
out = []
for prop in (unreal.MaterialProperty.MP_EMISSIVE_COLOR, unreal.MaterialProperty.MP_BASE_COLOR):
    n = MEL.get_material_property_input_node(m, prop)
    out.append((str(prop), n.get_class().get_name() if n else None))
    if n and prop == unreal.MaterialProperty.MP_EMISSIVE_COLOR:
        mul = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, n.get_editor_property("material_expression_editor_x") + 200, n.get_editor_property("material_expression_editor_y"))
        mul.set_editor_property("const_b", 0.02)
        MEL.connect_material_expressions(n, "", mul, "A")
        MEL.connect_material_property(mul, "", prop)
MEL.recompile_material(m)
unreal.EditorAssetLibrary.save_loaded_asset(m)
print("GLASS_OFF", out, m.get_editor_property("blend_mode"))
