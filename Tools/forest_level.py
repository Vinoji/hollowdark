"""Build /Game/Forest/Lvl_Forest01 - Hollowlight demo, area 1: low-poly misty swamp, cinematic light.
Water surface at Z=0; the child wades on an invisible floor at Z=-50 and climbs onto faceted rock banks (top ~+45).
Player runs along +X at Y=0; camera sits at +Y looking toward -Y.
Layers, front to back: foreground reeds/rocks (Y +330..+650, darkest) -> path (banks, log, branches, reeds) ->
near trees (Y -350..-800, thick, dark) -> mounds -> mid trees (Y -1500..-2500, half in fog) -> pipe bridge ->
far hills + trees (Y -2600..-8500, pale) -> the abandoned compound: facility with two searchlights, watchtower with a
lit window, red warning lamps, fence. Dark fog with strong light shafts for contrast.
Every spawned actor is tagged "ForestGen" and removed on re-run. Run in the editor: Tools/ue_run.py Tools/forest_level.py"""
import builtins
import os
import random
import unreal

LEVEL = "/Game/Forest/Lvl_Forest01"
MESH = "/Game/Forest/Meshes/"
MAT = "/Game/Forest/Materials/"
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
A = unreal.EditorAssetLibrary
TAG = "ForestGen"
rng = random.Random(21)

if A.does_asset_exist(LEVEL):
    LES.load_level(LEVEL)
else:
    LES.new_level(LEVEL)
for a in EAS.get_all_level_actors():
    if TAG in [str(t) for t in a.tags]:
        a.destroy_actor()


def V(x, y, z):
    return unreal.Vector(x, y, z)


def tag(a, label=None, extra=()):
    a.tags = [TAG, *extra]
    if label:
        a.set_actor_label(label)
    return a


def mesh(name, loc, yaw=0.0, scale=1.0, walk=False, shadow=True, mat=None, label=None, pitch=0.0, roll=0.0):
    sm = unreal.load_asset(name if name.startswith("/") else MESH + name)
    a = EAS.spawn_actor_from_object(sm, V(*loc), unreal.Rotator(roll, pitch, yaw))
    s = scale if isinstance(scale, (tuple, list)) else (scale, scale, scale)
    a.set_actor_scale3d(V(*s))
    c = a.static_mesh_component
    c.set_collision_profile_name("BlockAll" if walk else "NoCollision")
    c.set_editor_property("cast_shadow", shadow)
    if mat:
        c.set_material(0, unreal.load_asset(mat if mat.startswith("/") else MAT + mat))
    return tag(a, label)


def light(cls, loc, rot=(0, 0, 0), label=None, **props):
    a = EAS.spawn_actor_from_class(cls, V(*loc), unreal.Rotator(*rot))
    c = a.get_component_by_class(unreal.LightComponentBase)
    for k, v in props.items():
        c.set_editor_property(k, v)
    return tag(a, label)


# ---------------------------------------------------------------- water, wading floor, banks, uneven ground
mesh("/Engine/BasicShapes/Plane", (17000, -6000, 0), scale=(540, 160, 1), mat="MI_Water", shadow=False, label="Water")
floor = mesh("/Engine/BasicShapes/Cube", (17000, 0, -100), scale=(540, 7, 1), walk=True, label="WadeFloor")
floor.static_mesh_component.set_editor_property("visible", False)
floor.set_actor_hidden_in_game(True)
for x, yaw in ((-2600, 0), (-1800, 2)):
    mesh("SM_LP_Bank", (x, 0, 0), yaw=yaw, walk=True, label="Bank_Start")
for x, yaw in ((4200, 0), (5000, -2)):
    mesh("SM_LP_Bank", (x, 0, 0), yaw=yaw, walk=True, label="Bank_Mid")
for x in (8200, 9000):
    mesh("SM_LP_Bank", (x, 0, 0), walk=True, label="Bank_End")
for n, x, z, s, yaw in (("SM_LP_Rock_B", 900, -8, 1.0, 30), ("SM_LP_Rock_A", 2500, -18, 0.8, 70),
                        ("SM_LP_Rock_B", 6600, -6, 1.1, 10), ("SM_LP_Rock_A", 7400, -14, 0.9, 200)):
    mesh(n, (x, 0, z), yaw=yaw, scale=s, walk=True, label="StepRock")
mesh("SM_LP_FallenLog", (4500, 60, 20), yaw=8, walk=True, label="FallenLog")          # climb over on the mid bank
mesh("SM_LP_FallenLog", (1500, -520, -35), yaw=160, scale=1.2, label="FallenLog_Water")
mesh("SM_LP_FallenLog", (7000, -700, -40), yaw=-20, scale=1.3, label="FallenLog_Water")
for i in range(14):  # broken branches lying in the shallows and on the banks
    mesh("SM_LP_BrokenBranch", (rng.uniform(-2600, 9800), rng.uniform(-500, 260), rng.uniform(-12, 30)),
         yaw=rng.uniform(0, 360), pitch=rng.uniform(-8, 8), scale=rng.uniform(0.7, 1.3), label="BrokenBranch")
for i in range(18):  # low mounds of different heights behind the path
    n = rng.choice(("SM_LP_Rock_C", "SM_LP_Rock_C", "SM_LP_Bank", "SM_LP_Rock_D"))
    mesh(n, (rng.uniform(-3000, 10500), rng.uniform(-450, -1300), rng.uniform(-80, 10)), yaw=rng.uniform(0, 360),
         scale=(rng.uniform(1.2, 2.2), rng.uniform(1.0, 1.6), rng.uniform(0.4, 0.9)), label="Mound")
for i in range(12):  # far hills
    mesh("SM_LP_Rock_C", (rng.uniform(-4000, 12000), rng.uniform(-2600, -4200), -120), yaw=rng.uniform(0, 360),
         scale=(rng.uniform(3, 6), rng.uniform(2, 3), rng.uniform(1.0, 2.2)), shadow=False, label="Hill_Far")
for i in range(16):
    mesh(rng.choice(("SM_LP_Rock_A", "SM_LP_Rock_B", "SM_LP_Rock_D")),
         (rng.uniform(-3000, 10000), rng.uniform(-350, -1100), rng.uniform(-40, -10)), yaw=rng.uniform(0, 360),
         scale=rng.uniform(0.6, 1.3), label="Rock_Mid")

# ---------------------------------------------------------------- foreground layer (darkest, nearest the camera)
for i in range(22):
    x = -3000 + i * 620 + rng.uniform(-200, 200)
    mesh("SM_LP_Reeds", (x, rng.uniform(300, 420), rng.uniform(-120, -80)), yaw=rng.uniform(0, 360),
         scale=rng.uniform(0.9, 1.4), shadow=False, label="Reeds_Front")
    if rng.random() < 0.55:
        mesh(rng.choice(("SM_LP_Rock_B", "SM_LP_Rock_A")),
             (x + rng.uniform(-250, 250), rng.uniform(330, 450), rng.uniform(-80, -60)), yaw=rng.uniform(0, 360),
             scale=rng.uniform(0.4, 0.65), label="Rock_Front")
for x in (-2200, 3500, 9000):
    mesh("SM_LP_Tree_A", (x, 430, -60), yaw=rng.uniform(0, 360), scale=(0.4, 0.4, 1.5), label="Tree_Front")
for i in range(34):  # reeds along the path edges and in the shallows
    mesh("SM_LP_Reeds", (rng.uniform(-2600, 9800), -rng.uniform(190, 330), rng.uniform(-30, 25)),
         yaw=rng.uniform(0, 360), scale=rng.uniform(0.8, 1.4), shadow=False, label="Reeds")
for i in range(14):
    mesh("SM_LP_Spikes", (rng.uniform(-2600, 9800), -rng.uniform(150, 240), 30),
         yaw=rng.uniform(0, 360), scale=rng.uniform(0.9, 1.6), shadow=False, label="Spikes")

# ---------------------------------------------------------------- three tree layers
TREES = ("SM_LP_Tree_A", "SM_LP_Tree_B", "SM_LP_Tree_C", "SM_LP_Tree_D")
for i in range(9):    # near: thick and dark, right behind the path
    s_, t_ = rng.uniform(1.0, 1.15), rng.uniform(1.3, 1.9)
    mesh(rng.choice(TREES), (-2900 + i * 1550 + rng.uniform(-350, 350), rng.uniform(-350, -800), -40),
         yaw=rng.uniform(0, 360), scale=(s_ * t_, s_ * t_, s_ * 1.35), label="Tree_Near")
for i in range(13):   # mid: half lost in the fog
    s_, t_ = rng.uniform(1.0, 1.25), rng.uniform(1.1, 1.6)
    mesh(rng.choice(("SM_LP_Tree_A", "SM_LP_Tree_B", "SM_LP_Tree_D")),
         (-3200 + i * 1150 + rng.uniform(-300, 300), rng.uniform(-1500, -2500), -70),
         yaw=rng.uniform(0, 360), scale=(s_ * t_, s_ * t_, s_ * 1.9), label="Tree_Mid")
for i in range(28):   # far: pale shapes
    s_ = rng.uniform(1.1, 1.5)
    mesh(rng.choice(("SM_LP_Tree_A", "SM_LP_Tree_B", "SM_LP_Tree_D")),
         (rng.uniform(-6000, 13000), rng.uniform(-4500, -8500), -100), yaw=rng.uniform(0, 360),
         scale=(s_ * 1.6, s_ * 1.6, s_ * 2.8), shadow=False, label="Tree_Far")
for i in range(12):
    mesh("SM_LP_Snag", (rng.uniform(-3000, 10000), rng.uniform(-300, -2000), rng.uniform(-30, 10)),
         yaw=rng.uniform(0, 360), scale=rng.uniform(0.8, 1.6), label="Snag")
for i in range(50):
    mesh("SM_LP_Leaf", (rng.uniform(-1000, 8200), rng.uniform(-600, 330), 1.0), yaw=rng.uniform(0, 360),
         scale=rng.uniform(1.2, 2.2), shadow=False, label="Leaf")

# ---------------------------------------------------------------- the abandoned compound (a reason to go right)
mesh("SM_LP_Facility", (6800, -4300, -60), yaw=0, label="Facility")
mesh("SM_LP_PipeBridge", (1500, -2300, -90), yaw=0, label="PipeBridge")
mesh("SM_LP_Watchtower", (9600, -3400, -40), yaw=12, label="Watchtower")
mesh("SM_LP_Bank", (7200, -1500, -10), scale=(1.4, 0.8, 1.0), label="Bank_Fence")
mesh("SM_LP_Fence", (7300, -1450, 20), yaw=-4, label="Fence")
mesh("SM_LP_Fence", (9300, -1500, 20), yaw=6, label="Fence")
# two sweeping searchlights on the roof edge (AHollowSearchlight): they sweep the second water stretch
# (X 5900..8100); stay in a beam without cover and you're caught and restart on the middle bank
for x, phase, period in ((6100, 0.0, 6.0), (6900, 0.5, 7.5)):
    sl = tag(EAS.spawn_actor_from_class(unreal.HollowSearchlight, V(x, -3870, 540)), "Searchlight")
    lamp = sl.get_component_by_class(unreal.StaticMeshComponent)
    lamp.set_static_mesh(unreal.load_asset(MESH + "SM_LP_Searchlight"))
    lamp.set_relative_scale3d(V(1.3, 1.3, 1.3))
    sl.set_editor_property("sweep_phase", phase)
    sl.set_editor_property("sweep_period", period)
    sl.set_editor_property("sweep_max_x", 7450.0)   # the beams stop short of the last reeds: past them only the guard counts
    sl.set_editor_property("respawn_location", V(5300, 0, 120))
    sl.set_editor_property("alarm_sound", unreal.load_asset("/Game/Audio/S_Siren"))
    sl.set_editor_property("alarm_lamp_boost", 45.0)

# cover: tall reed clumps + a rock on the far side of the path; they block the searchlights' view (Visibility
# traces) but not the child, so he can stand behind them in the water


def cover(a):
    c = a.static_mesh_component
    c.set_collision_enabled(unreal.CollisionEnabled.QUERY_ONLY)
    c.set_collision_response_to_all_channels(unreal.CollisionResponseType.ECR_IGNORE)
    c.set_collision_response_to_channel(unreal.CollisionChannel.ECC_VISIBILITY, unreal.CollisionResponseType.ECR_BLOCK)
    return a


for x in (6250, 6950, 7650):
    for dx, dy, sc in ((-70, -95, 1.9), (0, -120, 2.3), (70, -100, 2.0), (30, -70, 1.6)):
        cover(mesh("SM_LP_Reeds", (x + dx, dy, -25), yaw=rng.uniform(0, 360), scale=sc, shadow=True, label="CoverReeds"))
    cover(mesh("SM_LP_Rock_D", (x + 10, -175, -50), yaw=rng.uniform(0, 360), scale=(0.7, 0.6, 0.65), label="CoverRock"))
for loc in ((5700, -4300, 805), (7550, -3950, 795), (9630, -3370, 1890)):
    mesh("SM_LP_RedLamp", loc, scale=1.2, shadow=False, label="RedLamp")
    rl = light(unreal.PointLight, loc, label="RedLampLight", intensity=8.0, attenuation_radius=1400.0,
               light_color=unreal.Color(r=255, g=20, b=15, a=255), volumetric_scattering_intensity=6.0, cast_shadows=False)
    rl.tags = [TAG, "AlarmLamp"]  # flashes when a searchlight catches the child
    rl.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
light(unreal.PointLight, (9600, -3400, 1020), label="TowerWindowLight", intensity=30.0, attenuation_radius=700.0,
      light_color=unreal.Color(r=255, g=190, b=120, a=255), volumetric_scattering_intensity=5.0, cast_shadows=False)

# ---------------------------------------------------------------- light rays between the near and mid trees
for i in range(6):
    x = -2400 + i * 2300 + rng.uniform(-300, 300)
    card = mesh("/Engine/BasicShapes/Plane", (x, rng.uniform(-900, -1700), 1100),
                scale=(rng.uniform(1.4, 3.2), rng.uniform(24, 32), 1), shadow=False, mat="M_LightShaft", label="RayCard")
    card.set_actor_rotation(unreal.Rotator(roll=90, pitch=0, yaw=0), False)
    card.add_actor_world_rotation(unreal.Rotator(roll=0, pitch=-30 + rng.uniform(-5, 5), yaw=0), False, False)

# ---------------------------------------------------------------- sky, light, fog: darker, more contrast
mesh("/Engine/BasicShapes/Sphere", (3000, 0, 0), scale=2400, mat="M_SkyDome", shadow=False, label="SkyDome")
moon = light(unreal.DirectionalLight, (0, 0, 1500), rot=(0, -48, 135), label="MoonLight", intensity=1.6,
             light_color=unreal.Color(r=200, g=218, b=255, a=255), volumetric_scattering_intensity=2.5)
mc = moon.get_component_by_class(unreal.DirectionalLightComponent)
mc.set_editor_property("light_source_angle", 0.8)
mc.set_editor_property("atmosphere_sun_light", False)
light(unreal.SkyLight, (0, 0, 800), label="SkyLight", intensity=0.7, real_time_capture=False,
      source_type=unreal.SkyLightSourceType.SLS_CAPTURED_SCENE)
for x in (-1500, 2600, 7400):
    light(unreal.SpotLight, (x + 1800, -1300, 3200), rot=(0, -62, 205), label="LightShaft", intensity=30000.0,
          attenuation_radius=7000.0, outer_cone_angle=8.0, inner_cone_angle=2.5, cast_shadows=True,
          light_color=unreal.Color(r=200, g=222, b=255, a=255), volumetric_scattering_intensity=12.0)

fog = tag(EAS.spawn_actor_from_class(unreal.ExponentialHeightFog, V(0, 0, -100)), "Fog")
fc = fog.component
fc.set_editor_property("fog_density", 0.06)
fc.set_editor_property("fog_height_falloff", 0.06)
fc.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(0.05, 0.08, 0.12, 1))
fc.set_editor_property("start_distance", 0.0)
fc.set_editor_property("enable_volumetric_fog", True)
fc.set_editor_property("volumetric_fog_albedo", unreal.Color(r=200, g=215, b=255, a=255))
fc.set_editor_property("volumetric_fog_scattering_distribution", 0.75)
fc.set_editor_property("volumetric_fog_extinction_scale", 1.3)
fc.set_editor_property("volumetric_fog_distance", 9000.0)

ppv = tag(EAS.spawn_actor_from_class(unreal.PostProcessVolume, V(0, 0, 0)), "PostProcess")
ppv.set_editor_property("unbound", True)
s = ppv.settings
for k, v in (("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL), ("auto_exposure_bias", 0.9),
             ("auto_exposure_apply_physical_camera_exposure", False),
             ("bloom_intensity", 0.9), ("vignette_intensity", 0.7), ("film_grain_intensity", 0.08),
             ("lens_flare_intensity", 0.0), ("color_saturation", unreal.Vector4(0.9, 0.95, 1.0, 0.85)),
             ("color_contrast", unreal.Vector4(1.08, 1.08, 1.08, 1.12)),
             ("color_gain_shadows", unreal.Vector4(0.85, 0.95, 1.12, 0.9)),
             ("local_exposure_highlight_contrast_scale", 0.9), ("local_exposure_shadow_contrast_scale", 0.9)):
    s.set_editor_property("override_" + k, True)
    s.set_editor_property(k, v)
ppv.settings = s

ps = [a for a in EAS.get_all_level_actors() if isinstance(a, unreal.PlayerStart)]
start = ps[0] if ps else EAS.spawn_actor_from_class(unreal.PlayerStart, V(-1400, 0, 160))
start.set_actor_location(V(-1400, 0, 160), False, False)

# cameras for screenshots: a close-up camera the PIE test moves next to the hero, and a static preview camera
tag(EAS.spawn_actor_from_class(unreal.CameraActor, V(-1400, 400, 200)), "KidCloseCam", extra=("KidCloseCam",))
cam = tag(EAS.spawn_actor_from_class(unreal.CineCameraActor, V(-1000, 1000, 150), unreal.Rotator(0, 0, -90)),
          "PreviewCam")
fs = cam.get_cine_camera_component().focus_settings
fs.focus_method = unreal.CameraFocusMethod.DISABLE
cam.get_cine_camera_component().focus_settings = fs

# ---------------------------------------------------------------- puzzle yard past the compound: a broken concrete
# wall blocks the path (too high to jump: 230 cm vs a 164 cm jump). Push the crate against it, climb, jump over.
YARD_Z = 46.0


def solid(loc, scale, label):
    """Invisible flat collision box (the faceted meshes are only the look)."""
    b = mesh("/Engine/BasicShapes/Cube", loc, scale=scale, walk=True, label=label)
    b.set_actor_hidden_in_game(True)
    b.static_mesh_component.set_editor_property("visible", False)
    return b


solid((11400, 0, YARD_Z - 50), (34, 5, 1), "YardFloor")                       # X 9700..13100, top at YARD_Z
for x, yaw in ((10200, 3), (11000, -2), (11800, 1), (12600, -3)):
    mesh("SM_LP_Bank", (x, 0, 0), yaw=yaw, walk=True, label="Bank_Yard")
# look-only bank over the gap 9830..10156 (crate start): without it the child walks on the invisible YardFloor above
# open water there and seems to hang in the air beside the crate
mesh("SM_LP_Bank", (9990, 0, 4), yaw=-4, label="Bank_YardGap")
WALL_X = 11230                                                                 # front face at X 11200
mesh("SM_LP_Wall", (WALL_X, 0, YARD_Z), label="PuzzleWall")
solid((WALL_X, 0, YARD_Z + 115), (0.6, 5.0, 2.3), "PuzzleWallCollision")
mesh("SM_LP_Fence", (WALL_X - 40, -260, YARD_Z - 30), yaw=-90, scale=(0.5, 1, 0.9), label="YardFence")
crate = tag(EAS.spawn_actor_from_class(unreal.HollowPushBox, V(10250, 0, YARD_Z + 60)), "PushCrate")
crate.get_component_by_class(unreal.StaticMeshComponent).set_static_mesh(unreal.load_asset(MESH + "SM_LP_Crate"))
crate.get_component_by_class(unreal.AudioComponent).set_sound(unreal.load_asset("/Game/Audio/S_Scrape"))
crate.set_editor_property("min_x", 9800.0)
crate.set_editor_property("max_x", WALL_X - 30 - 60)
# a pale rim light behind the crate lane so the kid's push / pull silhouette reads against the dark crate
light(unreal.PointLight, (10250, -130, YARD_Z + 170), label="CrateRimLight", intensity=4.0, attenuation_radius=450.0,
      light_color=unreal.Color(r=170, g=200, b=255, a=255), volumetric_scattering_intensity=0.3, cast_shadows=False)
# dressing: rocks by the wall, a lantern on the far side that pulls the eye over the wall
for x, y, sc in ((11320, -150, 0.5), (11120, -190, 0.4), (12950, -120, 0.7), (10600, -200, 0.45)):
    mesh("SM_LP_Rock_C", (x, y, YARD_Z - 20), yaw=rng.uniform(0, 360), scale=sc, label="YardRock")
# the forest continues past the wall (own random stream so the rest of the level keeps its layout)
yr = random.Random(77)
for x, y in ((10500, -520), (11750, -760), (12900, -480), (13800, -650)):
    s_, t_ = yr.uniform(1.0, 1.15), yr.uniform(1.3, 1.9)
    mesh(yr.choice(TREES), (x, y, -40), yaw=yr.uniform(0, 360), scale=(s_ * t_, s_ * t_, s_ * 1.35), label="Tree_Near")
for x in (10300, 11300, 12300, 13300, 14200):
    s_, t_ = yr.uniform(1.0, 1.25), yr.uniform(1.1, 1.6)
    mesh(yr.choice(("SM_LP_Tree_A", "SM_LP_Tree_B", "SM_LP_Tree_D")), (x + yr.uniform(-250, 250), yr.uniform(-1500, -2500), -70),
         yaw=yr.uniform(0, 360), scale=(s_ * t_, s_ * t_, s_ * 1.9), label="Tree_Mid")
for i in range(5):
    mesh("SM_LP_Reeds", (yr.uniform(9900, 13000), -yr.uniform(190, 330), yr.uniform(-30, 25)),
         yaw=yr.uniform(0, 360), scale=yr.uniform(0.9, 1.5), label="Reeds")
mesh("SM_LP_LanternPost", (12400, -140, YARD_Z), yaw=180, label="YardLantern")
light(unreal.PointLight, (12400, -60, YARD_Z + 210), label="YardLanternLight", intensity=25.0, attenuation_radius=900.0,
      light_color=unreal.Color(r=255, g=170, b=90, a=255), volumetric_scattering_intensity=4.0, cast_shadows=True)

tag(EAS.spawn_actor_from_class(unreal.HollowMenu, V(-1400, 0, 300)), "Menu")   # title + pause menus

# ---------------------------------------------------------------- ambient sound: wind + night creatures everywhere,
# an electric hum that gets louder near the compound


def ambient(name, loc, volume, label, falloff=None):
    a = tag(EAS.spawn_actor_from_class(unreal.AmbientSound, V(*loc)), label)
    c = a.get_component_by_class(unreal.AudioComponent)
    c.set_sound(unreal.load_asset("/Game/Audio/" + name))
    c.set_editor_property("volume_multiplier", volume)
    if falloff:
        c.set_editor_property("allow_spatialization", True)
        c.set_editor_property("override_attenuation", True)
        att = c.get_editor_property("attenuation_overrides")
        att.set_editor_property("attenuation_shape_extents", V(falloff[0], 0, 0))
        att.set_editor_property("falloff_distance", falloff[1])
        c.set_editor_property("attenuation_overrides", att)
    else:
        c.set_editor_property("allow_spatialization", False)
    return a


ambient("S_Wind", (3000, 0, 400), 0.55, "Amb_Wind")
ambient("S_Night", (3000, 0, 200), 0.35, "Amb_Night")
ambient("S_Hum", (6800, -3800, 300), 1.2, "Amb_Hum", falloff=(1500.0, 4500.0))

# stealth: hunters, hiding places, checkpoints and the rest of the chapter (X 13100..37300), plus the demo end
exec(open(os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools",
                       "stealth_level." + "p" + "y")).read())

# dressing from the Lost Forest environment library (background only, no collision)
exec(open(os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools",
                       "forest_env_dress." + "p" + "y")).read())

# cinematic lighting: the "HauntedForest" preset (moon 0.5 lux 9000 K, low ground mist, -1 EV) over the base above
builtins.HL_LIGHT_PRESET, builtins.HL_LIGHT_SAVE = "HauntedForest", False
exec(open(os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools",
                       "lighting_presets." + "p" + "y")).read())

LES.save_current_level()
print("LEVEL_DONE", len([a for a in EAS.get_all_level_actors() if TAG in [str(t) for t in a.tags]]), "actors")
