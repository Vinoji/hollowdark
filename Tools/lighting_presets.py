"""Cinematic lighting presets for THE LOST FOREST chapters (PC / mobile scalable). Applies one preset to the open level:
updates the moon (DirectionalLight), SkyLight, ExponentialHeightFog and the unbound PostProcessVolume, creating any
that are missing (tagged LightingPreset). Other lights (lamps, searchlights, hunter lamps) are left alone.

Run in the editor:  Tools/ue_run.py Tools/lighting_presets.py   (applies builtins.HL_LIGHT_PRESET, default
"HauntedForest", to the open level and saves it). forest_level.py applies HauntedForest at the end of a rebuild.

Units: moon lux, temperature Kelvin, exposure compensation EV (auto exposure, clamped so a flash or a dark corner
does not pump the picture), fog density / falloff as in the Details panel."""
import builtins
import unreal

PRESETS = {
    # chapter 1 - the forest. The user's "Haunted Forest" preset + the cinematic sheet's key settings
    "HauntedForest": dict(
        # brightened 2026-11-13 (player: "too dark"): moon 0.5 -> 0.9 lux, sky 0.2 -> 0.4, exposure -1.0 -> -0.1 EV
        moon_lux=0.9, moon_kelvin=9000, moon_tint=(207, 228, 255), moon_pitch=-38, moon_yaw=135, moon_shafts=2.5,
        sky=0.4, fog_density=0.035, fog_falloff=0.25, fog_color=(0.07, 0.1, 0.15), volumetric=True,
        vol_albedo=(200, 215, 255), vol_anisotropy=0.8, vol_extinction=1.0,
        exposure=-0.1, ev_min=-2.6, ev_max=-1.0, bloom=0.15, vignette=0.25, grain=0.06,
        contrast=1.3, saturation=0.85, shadows_tint=(0.88, 0.96, 1.12), highlights_tint=(1.05, 1.0, 0.94)),
    # 2026-11-14: the player's reference picture - thick grey-blue fog that swallows the far layers, soft moon rays,
    # muted slate colours, strong vignette. (The old brighter, bluer look is kept as "HauntedForestClear".)
    "MistySwamp": dict(
        moon_lux=1.1, moon_kelvin=8600, moon_tint=(205, 222, 248), moon_pitch=-34, moon_yaw=135, moon_shafts=4.0,
        sky=0.45, fog_density=0.048, fog_falloff=0.07, fog_color=(0.052, 0.072, 0.098), volumetric=True,
        vol_albedo=(196, 212, 236), vol_anisotropy=0.72, vol_extinction=1.05,
        exposure=-1.0, ev_min=-2.6, ev_max=-0.6, bloom=0.3, vignette=0.55, grain=0.08,
        contrast=1.2, saturation=0.72, shadows_tint=(0.9, 0.97, 1.1), highlights_tint=(0.98, 1.0, 1.03)),
    # the compound outside the factory: same moon, red alarm accents, a little more haze
    "FacilityExterior": dict(
        moon_lux=0.8, moon_kelvin=8500, moon_tint=(200, 222, 255), moon_pitch=-35, moon_yaw=140, moon_shafts=3.0,
        sky=0.2, fog_density=0.045, fog_falloff=0.2, fog_color=(0.06, 0.07, 0.1), volumetric=True,
        vol_albedo=(210, 210, 230), vol_anisotropy=0.75, vol_extinction=1.0,
        exposure=-0.8, ev_min=-4.0, ev_max=-1.0, bloom=0.25, vignette=0.35, grain=0.06,
        contrast=1.25, saturation=0.85, shadows_tint=(0.9, 0.95, 1.1), highlights_tint=(1.08, 0.98, 0.95)),
    "Lab": dict(
        moon_lux=0.1, moon_kelvin=10000, moon_tint=(200, 230, 255), moon_pitch=-60, moon_yaw=135, moon_shafts=0.5,
        sky=0.1, fog_density=0.02, fog_falloff=0.3, fog_color=(0.02, 0.07, 0.09), volumetric=True,
        vol_albedo=(170, 240, 255), vol_anisotropy=0.6, vol_extinction=0.8,
        exposure=-0.5, ev_min=-5.0, ev_max=-1.0, bloom=0.4, vignette=0.35, grain=0.05,
        contrast=1.2, saturation=0.9, shadows_tint=(0.85, 1.0, 1.1), highlights_tint=(0.95, 1.05, 1.1)),
    "Factory": dict(
        moon_lux=0.2, moon_kelvin=7000, moon_tint=(220, 225, 240), moon_pitch=-50, moon_yaw=120, moon_shafts=1.0,
        sky=0.12, fog_density=0.04, fog_falloff=0.2, fog_color=(0.09, 0.06, 0.04), volumetric=True,
        vol_albedo=(255, 220, 170), vol_anisotropy=0.7, vol_extinction=1.0,
        exposure=-0.7, ev_min=-5.0, ev_max=-1.0, bloom=0.3, vignette=0.4, grain=0.07,
        contrast=1.3, saturation=0.85, shadows_tint=(0.95, 0.95, 1.05), highlights_tint=(1.12, 1.0, 0.85)),
    "Dam": dict(
        moon_lux=1.0, moon_kelvin=9500, moon_tint=(205, 225, 255), moon_pitch=-30, moon_yaw=150, moon_shafts=2.0,
        sky=0.3, fog_density=0.05, fog_falloff=0.15, fog_color=(0.08, 0.1, 0.13), volumetric=True,
        vol_albedo=(215, 225, 255), vol_anisotropy=0.8, vol_extinction=1.2,
        exposure=-0.8, ev_min=-4.0, ev_max=-1.0, bloom=0.2, vignette=0.3, grain=0.06,
        contrast=1.2, saturation=0.8, shadows_tint=(0.9, 0.97, 1.1), highlights_tint=(1.0, 1.0, 1.0)),
    "Underground": dict(
        moon_lux=0.0, moon_kelvin=9000, moon_tint=(200, 220, 255), moon_pitch=-70, moon_yaw=135, moon_shafts=0.0,
        sky=0.05, fog_density=0.03, fog_falloff=0.3, fog_color=(0.08, 0.02, 0.02), volumetric=True,
        vol_albedo=(255, 190, 190), vol_anisotropy=0.6, vol_extinction=1.0,
        exposure=-0.3, ev_min=-6.0, ev_max=-1.5, bloom=0.35, vignette=0.45, grain=0.08,
        contrast=1.35, saturation=0.85, shadows_tint=(1.05, 0.92, 0.92), highlights_tint=(1.15, 0.95, 0.9)),
}
PRESETS["HauntedForestClear"] = PRESETS["HauntedForest"]
PRESETS["HauntedForest"] = PRESETS["MistySwamp"]          # chapter 1 now uses the misty look
# 2026-11-24: the player's low-poly concept picture - bright moonlit blue night, saturated greens, soft mist low down,
# clear moon rays (the misty-swamp look stays as "MistySwamp")
PRESETS["MoonlitBlue"] = dict(
    moon_lux=2.4, moon_kelvin=10500, moon_tint=(196, 218, 255), moon_pitch=-36, moon_yaw=135, moon_shafts=2.0,
    sky=1.0, fog_density=0.022, fog_falloff=0.12, fog_color=(0.035, 0.07, 0.15), volumetric=True,
    vol_albedo=(190, 212, 255), vol_anisotropy=0.75, vol_extinction=0.8,
    exposure=-0.4, ev_min=-2.6, ev_max=-0.4, bloom=0.3, vignette=0.28, grain=0.03,
    contrast=1.08, saturation=1.02, shadows_tint=(0.9, 0.97, 1.12), highlights_tint=(1.0, 1.02, 1.04))
# deeper night (the player's 2nd picture set: navy low key, only moon-lit tops and glows read bright)
PRESETS["MoonlitDeep"] = dict(PRESETS["MoonlitBlue"], moon_lux=1.8, sky=0.7, fog_color=(0.018, 0.036, 0.08),
                              exposure=-1.2, ev_max=-1.2, bloom=0.45, vignette=0.42, contrast=1.16, saturation=0.88,
                              shadows_tint=(0.85, 0.93, 1.15))
PRESETS["HauntedForest"] = PRESETS["MoonlitDeep"]         # chapter 1 now uses the low-poly moonlit look
# colour-grading variants of the sheet's LUT strip (moon / fog from HauntedForest)
PRESETS["FoggyPale"] = dict(PRESETS["HauntedForestClear"], fog_density=0.06, fog_falloff=0.12, fog_color=(0.12, 0.14, 0.16),
                            contrast=1.1, saturation=0.6, exposure=-0.6)
PRESETS["AlarmRed"] = dict(PRESETS["HauntedForestClear"], fog_color=(0.12, 0.02, 0.02), vol_albedo=(255, 170, 170),
                           shadows_tint=(1.1, 0.85, 0.85), highlights_tint=(1.2, 0.9, 0.85), saturation=0.95)

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def _find(cls, label):
    acts = [a for a in EAS.get_all_level_actors() if isinstance(a, cls)]
    for a in acts:
        if a.get_actor_label() == label:
            return a
    if cls is unreal.PostProcessVolume:
        acts = [a for a in acts if a.get_editor_property("unbound")]
    if acts:
        return acts[0]
    a = EAS.spawn_actor_from_class(cls, unreal.Vector(0, 0, 1500))
    a.set_actor_label(label)
    a.tags = list(a.tags) + ["LightingPreset"]
    return a


def _c(rgb):
    return unreal.Color(r=rgb[0], g=rgb[1], b=rgb[2], a=255)


def apply(name):
    p = PRESETS[name]
    moon = _find(unreal.DirectionalLight, "MoonLight")
    moon.set_actor_rotation(unreal.Rotator(0, p["moon_pitch"], p["moon_yaw"]), False)
    mc = moon.get_component_by_class(unreal.DirectionalLightComponent)
    mc.set_editor_property("intensity", p["moon_lux"])
    mc.set_editor_property("use_temperature", True)
    mc.set_editor_property("temperature", float(p["moon_kelvin"]))
    mc.set_editor_property("light_color", _c(p["moon_tint"]))
    mc.set_editor_property("volumetric_scattering_intensity", p["moon_shafts"])
    mc.set_editor_property("visible", p["moon_lux"] > 0)

    sky = _find(unreal.SkyLight, "SkyLight")
    sc = sky.get_component_by_class(unreal.SkyLightComponent)
    sc.set_editor_property("intensity", p["sky"])
    sc.set_editor_property("source_type", unreal.SkyLightSourceType.SLS_CAPTURED_SCENE)
    sc.recapture_sky()

    fog = _find(unreal.ExponentialHeightFog, "Fog")
    fc = fog.component
    fc.set_editor_property("fog_density", p["fog_density"])
    fc.set_editor_property("fog_height_falloff", p["fog_falloff"])
    fc.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(*p["fog_color"], 1))
    fc.set_editor_property("enable_volumetric_fog", p["volumetric"])       # dropped automatically on mobile
    fc.set_editor_property("volumetric_fog_albedo", _c(p["vol_albedo"]))
    fc.set_editor_property("volumetric_fog_scattering_distribution", p["vol_anisotropy"])
    fc.set_editor_property("volumetric_fog_extinction_scale", p["vol_extinction"])

    ppv = _find(unreal.PostProcessVolume, "PostProcess")
    ppv.set_editor_property("unbound", True)
    s = ppv.settings
    sat, con = p["saturation"], p["contrast"]
    sh, hi = p["shadows_tint"], p["highlights_tint"]
    for k, v in (("auto_exposure_method", unreal.AutoExposureMethod.AEM_HISTOGRAM),
                 ("auto_exposure_bias", p["exposure"]),
                 ("auto_exposure_min_brightness", p["ev_min"]), ("auto_exposure_max_brightness", p["ev_max"]),
                 ("auto_exposure_speed_up", 2.0), ("auto_exposure_speed_down", 1.0),
                 ("auto_exposure_apply_physical_camera_exposure", False),
                 ("bloom_intensity", p["bloom"]), ("vignette_intensity", p["vignette"]),
                 ("film_grain_intensity", p["grain"]), ("lens_flare_intensity", 0.0),
                 ("color_saturation", unreal.Vector4(sat, sat, sat, 1.0)),
                 ("color_contrast", unreal.Vector4(con, con, con, 1.0)),
                 ("color_gain_shadows", unreal.Vector4(sh[0], sh[1], sh[2], 1.0)),
                 ("color_gain_highlights", unreal.Vector4(hi[0], hi[1], hi[2], 1.0))):
        s.set_editor_property("override_" + k, True)
        s.set_editor_property(k, v)
    ppv.settings = s
    print("LIGHTING_PRESET", name, "applied")


apply(getattr(builtins, "HL_LIGHT_PRESET", "HauntedForest"))
if getattr(builtins, "HL_LIGHT_SAVE", True):
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
