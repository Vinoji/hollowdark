"""Chapter 1 waterfalls in the forest's palette: misty moonlit teal-grey instead of the bright saturated blue
(dark deep water, soft pale-teal foam streaks, splashes and rings a little dimmer). Run in the editor."""
import unreal
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
M = "/Game/Forest/Materials/"
SET = {
    "MI_Toon_Fall": {"ColorDeep": (0.050, 0.098, 0.118), "ColorFoam": (0.40, 0.52, 0.56), "Strength": 0.34, "CellAcross": 34.0},
    "MI_Toon_Edge": {"ColorDeep": (0.100, 0.165, 0.190), "ColorFoam": (0.44, 0.56, 0.60), "Strength": 0.38, "CellAcross": 36.0},
    "MI_Waterfall": {"Color": (0.090, 0.150, 0.180)},
    "MI_WaterSplash": {"Color": (0.40, 0.50, 0.54)},
    "MI_Toon_Splash": {"ColorFoam": (0.40, 0.50, 0.54), "Strength": 0.36},
    "MI_Toon_Rings": {"ColorFoam": (0.50, 0.62, 0.66), "Strength": 0.30},
}
for name, params in SET.items():
    m = unreal.load_asset(M + name)
    for k, v in params.items():
        if isinstance(v, tuple):
            MEL.set_material_instance_vector_parameter_value(m, k, unreal.LinearColor(*v, 1))
        else:
            MEL.set_material_instance_scalar_parameter_value(m, k, v)
    EAL.save_loaded_asset(m)
print("FALLCOLOR_DONE")
