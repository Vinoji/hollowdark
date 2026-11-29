"""Chapter 1 "misty swamp" look (the player's reference picture), on top of the lighting preset:
  - the sky dome takes the fog's colour (no bright sky behind the trees: everything far melts into mist)
  - the ray cards (flat light-shaft planes) become soft, wide and faint instead of hard white bars
  - the shaft spot lights are dimmed so the volumetric fog shows gentle rays
Run in the editor on Lvl_Forest01 after lighting_presets.py (stealth_level.py runs it at the end)."""
import unreal

A = unreal.EditorAssetLibrary
M = unreal.MaterialEditingLibrary
T = unreal.AssetToolsHelpers.get_asset_tools()
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
MATS = "/Game/Forest/Materials"
FOG = (0.052, 0.072, 0.098)


def mi(name, parent, vecs=None, scalars=None):
    path = MATS + "/" + name
    inst = unreal.load_asset(path) if A.does_asset_exist(path) else \
        T.create_asset(name, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    M.set_material_instance_parent(inst, unreal.load_asset(MATS + "/" + parent))
    for k, v in (vecs or {}).items():
        M.set_material_instance_vector_parameter_value(inst, k, unreal.LinearColor(*v))
    for k, v in (scalars or {}).items():
        M.set_material_instance_scalar_parameter_value(inst, k, v)
    A.save_loaded_asset(inst)
    return inst


sky = mi("MI_SkyMist", "M_SkyDome", {"Horizon": (FOG[0] * 1.25, FOG[1] * 1.25, FOG[2] * 1.25, 1),
                                     "Zenith": (FOG[0] * 0.7, FOG[1] * 0.72, FOG[2] * 0.75, 1)}, {"Falloff": 0.8, "Strength": 1.0})
ray = mi("MI_LightShaft_Soft", "M_LightShaft", {"Color": (0.62, 0.72, 0.84, 1)}, {"Strength": 0.1})
n_ray = n_spot = 0
for a in EAS.get_all_level_actors():
    lab = a.get_actor_label()
    if lab == "SkyDome":
        a.static_mesh_component.set_material(0, sky)
    elif lab == "RayCard":
        c = a.static_mesh_component
        c.set_material(0, ray)
        if "RaySoft" not in [str(t) for t in a.tags]:        # widen once
            s = a.get_actor_scale3d()
            a.set_actor_scale3d(unreal.Vector(s.x * 2.0, s.y, s.z))
            a.tags = list(a.tags) + ["RaySoft"]
        n_ray += 1
    elif lab == "LightShaft":
        lc = a.get_component_by_class(unreal.SpotLightComponent)
        if lc and "RaySoft" not in [str(t) for t in a.tags]:
            lc.set_editor_property("intensity", lc.get_editor_property("intensity") * 0.45)
            lc.set_editor_property("outer_cone_angle", min(60.0, lc.get_editor_property("outer_cone_angle") * 1.35))
            a.tags = list(a.tags) + ["RaySoft"]
            n_spot += 1
print("FOREST_LOOK_DONE rays", n_ray, "spots", n_spot)

# Ghibli clouds and the anime night sky (Tools/sky_toon.py): runs last so the sky dome keeps its anime gradient
import os as _os
exec(open(_os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "sky_toon." + "p" + "y"), encoding="utf-8").read())

# chapter 1 low-poly moonlit look (Tools/forest_lowpoly.py, skill hollowlight-ch1-look): runs last
exec(open(_os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "forest_lowpoly." + "p" + "y"), encoding="utf-8").read())
