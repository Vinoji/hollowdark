"""Gallery map /Game/LostForest/Lvl_Gallery: every Lost Forest asset on a row per group, a camera per row,
screenshots to Saved/Shots/gallery_<group>.png. Run in the editor (Tools/ue_run.py)."""
import math
import os
import unreal

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
LEVEL = "/Game/LostForest/Lvl_Gallery"
MESH = "/Game/LostForest/Meshes/SM_LF_"
SHOTS = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), "Shots")
V = unreal.Vector

ROWS = [
    ("hounds", ["Hound", "Hound_Stand", "Hound_Pounce", "Hound_Sniff", "SentryDog", "AlphaHound"], 0),
    ("drones", ["ScoutDrone", "SearchDrone", "AlarmDrone", "SnareDrone", "HeavyDrone"], 140),
    ("machines", ["Walker", "Walker_Scan", "Crawler", "ClimbBot", "DrillBot", "StunBot", "GasBot", "TrackingProbe",
                  "Turret", "MimicCrate"], 0),
    ("bots", ["SecurityBot", "SecurityBot_Alert", "WorkerBot", "WorkerBot_Operate", "Enforcer", "RiotUnit"], 0),
    ("living", ["Leech", "ParasiteVine", "SporePuff", "ShadowStalker", "CamoStalker", "RootMonster", "HangingWatcher"], 0),
    ("bosses", ["GuardianMech", "ForestGuardian", "AssimilationCore", "Harvester", "TransportBot", "CageHunter"], 0),
    ("hazards", ["Press", "Saw", "Crusher", "SpikePit", "ElectricFence", "LaserEmitter", "SteamVent", "Debris_A",
                 "MovingPlatform", "Floodgate"], 0),
    ("industry", ["Pipe", "PipeElbow", "Tank", "Catwalk", "Chimney", "FactoryRuin", "Barrel", "HazardSign", "SatelliteDish"], 0),
    ("mines_lab", ["MineSupport", "MineRail", "MineCart", "MineLamp", "CraneHook", "LabTank", "LabConsole", "Ladder",
                   "VentGrate", "CrawlTunnel"], 0),
    ("ruins", ["BuildingRuin", "DamWall", "Arch", "Pillar", "PillarBroken", "Pine_A", "Pine_B", "SnowRock", "Debris_B"], 0),
]

if unreal.EditorAssetLibrary.does_asset_exist(LEVEL):
    LES.load_level(LEVEL)
else:
    LES.new_level(LEVEL)
for a in EAS.get_all_level_actors():
    a.destroy_actor()


def spawn_mesh(path, loc, rot=(0, 0, 0), scale=(1, 1, 1)):
    a = EAS.spawn_actor_from_object(unreal.load_asset(path), V(*loc), unreal.Rotator(*rot))
    a.set_actor_scale3d(V(*scale))
    return a


# light: a cool moon from the camera side, sky fill, bright fog behind for silhouettes
sun = EAS.spawn_actor_from_class(unreal.DirectionalLight, V(0, 0, 2000), unreal.Rotator(0, -35, -60))
sc = sun.get_component_by_class(unreal.DirectionalLightComponent)
sc.set_editor_property("intensity", 3.5)
sc.set_editor_property("light_color", unreal.Color(r=190, g=210, b=255, a=255))
sky = EAS.spawn_actor_from_class(unreal.SkyLight, V(0, 0, 500))
skc = sky.get_component_by_class(unreal.SkyLightComponent)
skc.set_editor_property("intensity", 1.2)
skc.set_editor_property("real_time_capture", False)
fog = EAS.spawn_actor_from_class(unreal.ExponentialHeightFog, V(0, 0, 0))
fc = fog.component
fc.set_editor_property("fog_density", 0.008)
fc.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(0.12, 0.16, 0.22, 1))
pp = EAS.spawn_actor_from_class(unreal.PostProcessVolume, V(0, 0, 0))
pp.set_editor_property("unbound", True)
s = pp.settings
s.set_editor_property("override_auto_exposure_method", True)
s.set_editor_property("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL)
s.set_editor_property("override_auto_exposure_bias", True)
s.set_editor_property("auto_exposure_bias", -1.2)
s.set_editor_property("override_auto_exposure_apply_physical_camera_exposure", True)
s.set_editor_property("auto_exposure_apply_physical_camera_exposure", False)
pp.settings = s

shots = []
for r, (group, items, lift) in enumerate(ROWS):
    x0 = r * 30000.0
    x = x0
    centers = []
    tall = 0.0
    for it in items:
        sm = unreal.load_asset(MESH + it)
        if not sm:
            unreal.log_warning("GALLERY missing " + it)
            continue
        bb = sm.get_bounding_box()
        w = bb.max.x - bb.min.x
        tall = max(tall, bb.max.z)
        scale = 3.0 if it == "Leech" else 1.0
        x += -bb.min.x * scale
        spawn_mesh(MESH + it, (x, 0, lift), (0, 0, 0), (scale, scale, scale))
        centers.append(x)
        x += bb.max.x * scale + 120
    width = x - x0
    floor = spawn_mesh("/Engine/BasicShapes/Plane", (x0 + width / 2, 0, 0), scale=(width / 100 + 40, 60, 1))
    floor.static_mesh_component.set_material(0, unreal.load_asset("/Game/Forest/Materials/MI_Ground"))
    back = spawn_mesh("/Engine/BasicShapes/Plane", (x0 + width / 2, -2500, 1500), (90, 0, 0), (width / 100 + 60, 40, 1))
    back.static_mesh_component.set_material(0, unreal.load_asset("/Game/Forest/Materials/MI_Glow_Moon"))
    fov = 40.0
    dist = max(width * 0.55, tall * 1.2) / math.tan(math.radians(fov / 2))
    cz = max(tall * 0.45, 120) + lift
    cam = EAS.spawn_actor_from_class(unreal.CineCameraActor, V(x0 + width / 2, dist, cz + dist * 0.12),
                                     unreal.Rotator(0, -7, -90))
    cc = cam.get_cine_camera_component()
    fs = cc.focus_settings
    fs.focus_method = unreal.CameraFocusMethod.DISABLE
    cc.focus_settings = fs
    cc.set_editor_property("current_focal_length", 36.0 / (2 * math.tan(math.radians(fov / 2))) * 0.66)
    shots.append((group, cam))

LES.save_current_level()
import builtins
import time


def _make_queue():
    st = {"i": 0, "t": time.monotonic()}

    def tick(dt):
        if time.monotonic() - st["t"] < 1.5:          # one screenshot every 1.5 s (one request per frame only)
            return
        st["t"] = time.monotonic()
        if st["i"] >= len(shots):
            unreal.unregister_slate_post_tick_callback(st["h"])
            unreal.log_warning("GALLERY_SHOTS_DONE")
            return
        group, cam = shots[st["i"]]
        unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, os.path.join(SHOTS, "gallery_%s.png" % group), camera=cam)
        st["i"] += 1
    st["h"] = unreal.register_slate_post_tick_callback(tick)
    builtins.HL_GALLERY = st


_make_queue()
print("GALLERY_DONE", len(shots))
