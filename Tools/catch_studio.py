"""Preview poses for the catch animations: figures (any skeletal mesh) posed from an animation frame, lit plainly on a
grey floor in a new blank (unsaved) map, shot from the side (the game's view) to
Saved/Screenshots/WindowsEditor/<name>.png.
Set builtins.HL_STUDIO = dict(name=..., items=[dict(mesh, anim, t, x, z=0, yaw=0 (0 = faces +X), scale=1, bones=[(bone, (p, y, r))])],
cam_x=..., cam_z=..., dist=..., fov=...) and exec this file in the editor."""
import builtins
import os
import unreal

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
EAL = unreal.EditorAssetLibrary
LEVEL = "/Game/Intro/Lvl_IntroStudio"
TAG = "CatchStudio"
SHOTS = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + "Screenshots/WindowsEditor/"
V = unreal.Vector
R = lambda p=0.0, y=0.0, r=0.0: unreal.Rotator(roll=r, pitch=p, yaw=y)


def tagged(a):
    a.tags = [TAG]
    return a


def cfg_bias():
    return (getattr(builtins, "HL_STUDIO", None) or {}).get("bias", 0.0)


def setup():
    # a fresh unsaved map each time (also makes the viewport render the queued shot)
    unreal.EditorLoadingAndSavingUtils.new_blank_map(False)
    for a in EAS.get_all_level_actors():
        if TAG in [str(t) for t in a.tags] or str(a.get_actor_label()).startswith(("IntroScene", "Intro_")) or "IntroScene" in [str(t) for t in a.tags]:
            EAS.destroy_actor(a)
    floor = tagged(EAS.spawn_actor_from_object(unreal.load_asset("/Engine/BasicShapes/Plane"), V(0, 0, 0)))
    floor.set_actor_scale3d(V(200, 60, 1))
    floor.static_mesh_component.set_material(0, unreal.load_asset("/Engine/BasicShapes/BasicShapeMaterial"))
    sun = tagged(EAS.spawn_actor_from_class(unreal.DirectionalLight, V(0, 0, 800), R(-40, -60, 0)))
    sun.light_component.set_intensity(6.0)
    sky = tagged(EAS.spawn_actor_from_class(unreal.SkyLight, V(0, 0, 500)))
    sky.light_component.set_intensity(1.5)
    sky.light_component.set_editor_property("source_type", unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP)
    sky.light_component.set_editor_property("cubemap", unreal.load_asset("/Engine/MapTemplates/Sky/SunsetAmbientCubemap"))
    sky.light_component.recapture_sky()
    pp = tagged(EAS.spawn_actor_from_class(unreal.PostProcessVolume, V(0, 0, 0)))
    pp.set_editor_property("unbound", True)
    s = pp.settings
    s.set_editor_property("override_auto_exposure_method", True)
    s.set_editor_property("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL)
    s.set_editor_property("override_auto_exposure_bias", True)
    s.set_editor_property("auto_exposure_bias", cfg_bias())
    pp.settings = s


def figure(it):
    a = tagged(EAS.spawn_actor_from_class(unreal.HollowPosedFigure, V(it["x"], it.get("y", 0), it.get("z", 0)), R(0, it.get("yaw", 0) + it.get("yaw_off", -90.0), 0)))
    sc = it.get("scale", 1.0)
    a.set_actor_scale3d(V(sc, sc, sc))
    a.set_body(unreal.load_asset(it["mesh"]), None)
    if it.get("anim"):
        a.pose_from_anim(unreal.load_asset(it["anim"]), it.get("t", 0.0))
    for b in it.get("bones", []):
        a.rotate_bone(b[0], R(*b[1]))
    return a


def shoot(cfg):
    """Capture the scene from the side (camera on +Y looking at -Y) straight to <name>.png."""
    cx, cz, dist = cfg.get("cam_x", 0), cfg.get("cam_z", 100), cfg.get("dist", 900)
    # a scene capture writes the picture straight to a file (the editor viewport may not render in the background)
    cap = tagged(EAS.spawn_actor_from_class(unreal.SceneCapture2D, V(cx, dist, cz), R(0, -90, 0)))
    cc = cap.capture_component2d
    w = unreal.EditorLevelLibrary.get_editor_world()
    rt = unreal.RenderingLibrary.create_render_target2d(w, 1600, 900, unreal.TextureRenderTargetFormat.RTF_RGBA8_SRGB)
    cc.set_editor_property("texture_target", rt)
    cc.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_TONE_CURVE_HDR)
    cc.set_editor_property("fov_angle", cfg.get("fov", 50))
    cc.set_editor_property("capture_every_frame", False)
    pps = cc.get_editor_property("post_process_settings")
    pps.set_editor_property("override_auto_exposure_method", True)
    pps.set_editor_property("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL)
    pps.set_editor_property("override_auto_exposure_bias", True)
    pps.set_editor_property("auto_exposure_bias", cfg.get("bias", 0.0))
    cc.set_editor_property("post_process_settings", pps)
    cc.capture_scene()
    unreal.RenderingLibrary.export_render_target(w, rt, SHOTS, cfg["name"] + ".png")
    unreal.log_warning("STUDIO_SHOT " + cfg["name"])


def run(cfg):
    setup()
    for it in cfg["items"]:
        figure(it)
    shoot(cfg)


if getattr(builtins, "HL_STUDIO", None):
    run(builtins.HL_STUDIO)
    print("STUDIO_QUEUED", builtins.HL_STUDIO["name"])
