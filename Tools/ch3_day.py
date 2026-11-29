"""Chapter 3 DAY look (user's picture Docs/LookRef/ch3_ref_day.webp, 2026-11-28): a sunny low-poly desert - teal sky
fading to pale cyan at the horizon, warm orange-tan sand with lit facets, slate-teal stone and far pale-teal silhouettes,
warm dust low over the ground, no stars / clouds, a small pale day moon.
Runs AFTER Tools/ch3_import.py + Tools/ch3_desert.py (they build the night look; this recolours on top, so deleting
the exec line at the end of ch3_desert.py brings the night back). Rerunnable; saves the level."""
import unreal

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary
DM = '/Game/Desert/Materials/'
LC = unreal.LinearColor


def setmi(name, vecs=None, scalars=None):
    m = unreal.load_asset(DM + name)
    if m is None:
        print('MISSING MI', name)
        return
    for k, v in (vecs or {}).items():
        MEL.set_material_instance_vector_parameter_value(m, k, LC(*v, 1))
    for k, v in (scalars or {}).items():
        MEL.set_material_instance_scalar_parameter_value(m, k, v)
    EAL.save_loaded_asset(m)


def bands(d, m, l):
    return {'ColorDark': d, 'ColorMid': m, 'ColorLight': l}


B = {'Band1': 0.82, 'Band2': 0.94}
# sand: lit #E6B97C, base #D39C60, shade #A9713F (linear values)
setmi('MI_DS_Sand', bands((0.42, 0.17, 0.05), (0.72, 0.36, 0.11), (0.9, 0.52, 0.18)), dict(B, UpMix=0.15, Var=0.05))
setmi('MI_DS_SandPath', bands((0.4, 0.16, 0.045), (0.68, 0.34, 0.1), (0.86, 0.5, 0.17)), dict(B, UpMix=0.15, Var=0.04))
setmi('MI_DS_SandBack', bands((0.45, 0.19, 0.06), (0.75, 0.4, 0.13), (0.92, 0.56, 0.21)), dict(B, UpMix=0.15, Var=0.05))
setmi('MI_DS_SandNear', bands((0.18, 0.09, 0.04), (0.27, 0.14, 0.06), (0.4, 0.22, 0.1)), {'UpMix': 0.3, 'Var': 0.08})   # layer 5: darker brown foreground
setmi('MI_DS_SandMid', bands((0.7, 0.45, 0.22), (0.9, 0.62, 0.32), (1.05, 0.76, 0.42)), dict(B, UpMix=0.3, Var=0.04))
setmi('MI_DS_SandFar', bands((0.62, 0.6, 0.46), (0.7, 0.68, 0.52), (0.8, 0.76, 0.6)), {'UpMix': 0.2, 'Var': 0.03})
setmi('MI_DS_Mountain', bands((0.12, 0.3, 0.33), (0.17, 0.38, 0.4), (0.24, 0.46, 0.47)), {'UpMix': 0.25, 'Var': 0.03})
# stone: slate-teal like the picture's machines, lit edges pale grey-green
setmi('MI_DS_Rock', bands((0.06, 0.04, 0.03), (0.13, 0.085, 0.06), (0.3, 0.21, 0.14)), {'UpMix': 0.25, 'Var': 0.12})
setmi('MI_DS_Ruin', bands((0.03, 0.05, 0.06), (0.075, 0.12, 0.14), (0.36, 0.44, 0.43)), {'UpMix': 0.25, 'Var': 0.2})
setmi('MI_DS_RuinFar', bands((0.12, 0.3, 0.35), (0.15, 0.36, 0.41), (0.2, 0.43, 0.47)), {'UpMix': 0.15, 'Var': 0.04})
setmi('MI_DS_Gate', bands((0.02, 0.03, 0.035), (0.035, 0.05, 0.06), (0.07, 0.1, 0.11)))
setmi('MI_DS_Grass', bands((0.025, 0.04, 0.01), (0.06, 0.12, 0.025), (0.13, 0.24, 0.045)), {'UpMix': 0.2, 'Var': 0.15})   # green desert succulents
setmi('MI_DS_Wood', bands((0.04, 0.025, 0.015), (0.1, 0.06, 0.035), (0.22, 0.14, 0.08)))
setmi('MI_DS_Cloth', bands((0.25, 0.02, 0.02), (0.55, 0.06, 0.04), (0.8, 0.15, 0.08)))
# sky: teal #0B8AA3 at the top -> pale cyan #A6D6D0 at the horizon
setmi('MI_DS_Sky', {'Zenith': (0.0, 0.262, 0.341), 'Horizon': (0.28, 0.56, 0.54)}, {'Falloff': 0.45})   # #008C9E -> #C4D9C3
setmi('MI_DS_HazeFar', {'Color': (0.12, 0.42, 0.46)}, {'Strength': 0.55})         # pale teal air between the layers
setmi('MI_DS_SandDrift', {'Color': (0.85, 0.6, 0.35)}, {'Strength': 0.7})       # warm dust low over the sand
setmi('MI_DS_Moon', {'Color': (0.75, 0.88, 0.9)}, {'Strength': 0.7})            # a small pale day moon

HIDE = ('MoonHalo', 'MoonCraters', 'SkyStars', 'SandCloud', 'SkyCloud')
for a in EAS.get_all_level_actors():
    lab = a.get_actor_label()
    if lab.rstrip('0123456789_') in HIDE:
        a.set_actor_hidden_in_game(True)
        a.set_is_temporarily_hidden_in_editor(True)
        for c in a.get_components_by_class(unreal.PrimitiveComponent):
            c.set_visibility(False)
    if lab == 'At_Moon':
        a.set_actor_scale3d(unreal.Vector(45, 4, 45))
        a.set_actor_location(unreal.Vector(-6000, -100000, 30000), False, False)   # upper left, like the picture
    if lab == 'MoonLight':                                 # the sun
        for c in a.get_components_by_class(unreal.DirectionalLightComponent):
            c.set_editor_property('light_color', unreal.Color(r=255, g=236, b=210, a=255))
            c.set_editor_property('intensity', 3.0)
    for c in a.get_components_by_class(unreal.SkyLightComponent):
        c.set_editor_property('intensity', 1.0)
    if isinstance(a, unreal.HollowKidGlow):
        a.set_editor_property('light_color', LC(1.0, 0.85, 0.65, 1.0))
        a.set_editor_property('light_intensity', 0.8)
    if isinstance(a, unreal.ExponentialHeightFog):
        fc = a.component
        fc.set_editor_property('fog_density', 0.01)    # the fog paints the far sky its colour in this renderer
        fc.set_editor_property('fog_inscattering_luminance', LC(0.03, 0.3, 0.4, 1))   # teal #309DAA
    if isinstance(a, unreal.PostProcessVolume):
        st = a.get_editor_property('settings')
        st.set_editor_property('override_color_saturation', True)
        st.set_editor_property('color_saturation', unreal.Vector4(0.9, 0.9, 0.9, 1.0))   # art notes: global saturation 0.9
        st.set_editor_property('override_bloom_intensity', True)
        st.set_editor_property('bloom_intensity', 0.15)
        a.set_editor_property('settings', st)
print('CH3 DAY saved', LES.save_current_level())
