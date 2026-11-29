"""Stealth half of the chapter - exec'd at the end of forest_level.py (uses its helpers: mesh, light, solid, cover,
tag, V, EAS, MESH, TAG, TREES, YARD_Z).

Sections (X):
  -1400       start, sneak hint
   1000-4000  S1  a hunter patrols the first water; hide in the reed clumps
   5900-8100  S2  the searchlights + a guard on the far bank who turns around every few seconds
   9700-13100 S3  crate yard; a hunter walks the far side of the wall and comes to look when the crate scrapes
  13300-19800 S4  drowned forest: two hunters, overlapping rounds
  20000-25200 S5  second searchlight tower + a slow hunter
  25500-30600 S6  ambush: a hunter waits in the dark and charges - run, jump the logs, climb the ledge
  30700-36400 S7  the hunters' camp on the high ground: a guard and a patrol
  36450-45600 the factory and the lab (Tools/factory_lab.py), then the end of the demo"""
import random as _random
import os as _os
exec(open(_os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools",
                        "lf_enemies." + "p" + "y")).read())   # robotize(): rigged bots / hounds as hunters

sr = _random.Random(404)
KID_BODY = unreal.load_asset("/Game/Kid/Materials/MI_Kid_Body")
MANNY = unreal.load_asset("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple")
SRC = "/Game/Kid/Anims/Src/Src_"
AUD = "/Game/Audio/"
WATER_STEPS = [unreal.load_asset(AUD + "S_WaterStep_L"), unreal.load_asset(AUD + "S_WaterStep_R")]
LAND_STEPS = [unreal.load_asset(AUD + "S_LandStep")]
HIGH_Z = 140.0             # top of the high ground in S7
WATER_KID_Z = 10.0         # the child's capsule centre while wading
YARD_KID_Z = YARD_Z + 60.0
HIGH_KID_Z = HIGH_Z + 60.0


def checkpoint(x, z):
    return tag(EAS.spawn_actor_from_class(unreal.HollowCheckpoint, V(x, 0, z)), "Checkpoint")


def hint(x, text, show=6.0):
    h = tag(EAS.spawn_actor_from_class(unreal.HollowHint, V(x, 0, 300)), "Hint")
    h.set_editor_property("trigger_x", float(x))
    h.set_editor_property("message", unreal.Text(text))
    h.set_editor_property("show_time", show)
    return h


def hide_spot(x, kid_z, half=95.0):
    spot = tag(EAS.spawn_actor_from_class(unreal.HollowHideSpot, V(x, 0, kid_z)), "HideSpot")
    spot.set_editor_property("half_width", half)
    return spot


def hide(x, kid_z, ground_z, half=95.0, front=True):
    """Hiding place: a thick reed clump around the path (some in front of the child, between him and the camera)."""
    spot = hide_spot(x, kid_z, half)
    for dx, dy, sc in ((-70, -90, 1.9), (0, -115, 2.3), (65, -95, 2.0), (25, -60, 1.6)):
        cover(mesh("SM_LP_Reeds", (x + dx, dy, ground_z - 20), yaw=sr.uniform(0, 360), scale=sc, label="HideReeds"))
    if front:
        for dx, dy, sc in ((-55, 85, 1.5), (30, 110, 1.7), (80, 75, 1.3)):
            mesh("SM_LP_Reeds", (x + dx, dy, ground_z - 20), yaw=sr.uniform(0, 360), scale=sc, shadow=False,
                 label="HideReeds_Front")
    return spot


def hunter(x, y, ground_z, pmin, pmax, cmin, cmax, water=True, face=-1, label="Hunter", kind=None, **props):
    h = tag(EAS.spawn_actor_from_class(unreal.HollowHunter, V(x, y, ground_z + 110),
                                       unreal.Rotator(0, 0, 0 if face > 0 else 180)), label)
    m = h.mesh
    if hasattr(m, "set_skinned_asset_and_update"):
        m.set_skinned_asset_and_update(MANNY)
    else:
        m.set_skeletal_mesh(MANNY)
    for k, v in (("patrol_min_x", pmin), ("patrol_max_x", pmax), ("chase_min_x", cmin), ("chase_max_x", cmax)):
        h.set_editor_property(k, float(v))
    h.set_editor_property("body_material", KID_BODY)
    # Mixamo clips (Tools/mixamo_retarget.py): a wary look-around when standing, a heavy limping patrol walk
    mx = "/Game/Kid/Anims/A_MX_"
    idle = unreal.load_asset(mx + "LookAround") or unreal.load_asset(SRC + "idle")
    walk = unreal.load_asset(mx + "HurtWalk")
    h.set_editor_property("idle_anim", idle)
    h.set_editor_property("walk_anim", walk or unreal.load_asset(SRC + "walk"))
    h.set_editor_property("run_anim", unreal.load_asset(SRC + "jog"))
    h.set_editor_property("walk_anim_speed", 95.0 if walk else 130.0)
    h.set_editor_property("run_anim_speed", 300.0)
    h.set_editor_property("spot_sound", unreal.load_asset(AUD + "S_Spotted"))
    h.set_editor_property("catch_sound", unreal.load_asset(AUD + "S_Caught"))
    # the catch (human): arms out as a held pose (the push clip frozen), the child lifted in his grip
    h.set_editor_property("grab_anim", unreal.load_asset("/Game/Kid/Anims/A_MX_Push"))
    h.set_editor_property("grab_pose_time", 0.3)
    h.set_editor_property("grab_reach", 50.0)
    h.set_editor_property("grab_lift", 62.0)
    h.set_editor_property("step_sounds", WATER_STEPS if water else LAND_STEPS)
    h.set_editor_property("step_pitch", 0.62 if water else 0.75)
    for k, v in props.items():
        h.set_editor_property(k, v)
    for c in h.get_components_by_class(unreal.PointLightComponent):
        if isinstance(c, unreal.SpotLightComponent):     # a strong headlamp: the beam must read clearly
            c.set_intensity(220000.0)
            c.set_editor_property("outer_cone_angle", 13.0)
            c.set_editor_property("inner_cone_angle", 4.0)
            c.set_editor_property("volumetric_scattering_intensity", 14.0)
            c.set_editor_property("attenuation_radius", 1700.0)
        else:
            c.set_intensity(25.0)
    for i in range(m.get_num_materials()):
        m.set_material(i, KID_BODY)
    if kind:                                              # a rigged Lost Forest enemy instead of a man
        robotize(h, kind)
    return h


def dress(x0, x1, ground_z=-30):
    """Forest around a new stretch: tree layers, path-edge reeds, front reeds, mounds, light shafts."""
    x = x0
    while x < x1:
        s_, t_ = sr.uniform(1.0, 1.15), sr.uniform(1.3, 1.9)
        mesh(sr.choice(TREES), (x + sr.uniform(-350, 350), sr.uniform(-380, -800), -40), yaw=sr.uniform(0, 360),
             scale=(s_ * t_, s_ * t_, s_ * 1.35), label="Tree_Near")
        x += 1500
    x = x0
    while x < x1:
        s_, t_ = sr.uniform(1.0, 1.25), sr.uniform(1.1, 1.6)
        mesh(sr.choice(("SM_LP_Tree_A", "SM_LP_Tree_B", "SM_LP_Tree_D")),
             (x + sr.uniform(-300, 300), sr.uniform(-1500, -2500), -70), yaw=sr.uniform(0, 360),
             scale=(s_ * t_, s_ * t_, s_ * 1.9), label="Tree_Mid")
        x += 1150
    for i in range(int((x1 - x0) / 700)):
        s_ = sr.uniform(1.1, 1.5)
        mesh(sr.choice(("SM_LP_Tree_A", "SM_LP_Tree_B", "SM_LP_Tree_D")),
             (sr.uniform(x0, x1), sr.uniform(-4500, -8500), -100), yaw=sr.uniform(0, 360),
             scale=(s_ * 1.6, s_ * 1.6, s_ * 2.8), shadow=False, label="Tree_Far")
    for i in range(int((x1 - x0) / 300)):
        mesh("SM_LP_Reeds", (sr.uniform(x0, x1), -sr.uniform(240, 340), ground_z + sr.uniform(-10, 30)),
             yaw=sr.uniform(0, 360), scale=sr.uniform(0.8, 1.4), shadow=False, label="Reeds")
    for i in range(int((x1 - x0) / 620)):
        xx = x0 + i * 620 + sr.uniform(-200, 200)
        mesh("SM_LP_Reeds", (xx, sr.uniform(300, 420), sr.uniform(-120, -80)), yaw=sr.uniform(0, 360),
             scale=sr.uniform(0.9, 1.4), shadow=False, label="Reeds_Front")
        if sr.random() < 0.5:
            mesh(sr.choice(("SM_LP_Rock_B", "SM_LP_Rock_A")), (xx + sr.uniform(-250, 250), sr.uniform(330, 450), -70),
                 yaw=sr.uniform(0, 360), scale=sr.uniform(0.4, 0.65), label="Rock_Front")
    for i in range(int((x1 - x0) / 900)):
        mesh(sr.choice(("SM_LP_Rock_C", "SM_LP_Rock_D")), (sr.uniform(x0, x1), sr.uniform(-450, -1300), sr.uniform(-80, 10)),
             yaw=sr.uniform(0, 360), scale=(sr.uniform(1.2, 2.2), sr.uniform(1.0, 1.6), sr.uniform(0.4, 0.9)), label="Mound")
    for i in range(int((x1 - x0) / 1200)):
        mesh("SM_LP_Snag", (sr.uniform(x0, x1), sr.uniform(-400, -2000), sr.uniform(-30, 10)), yaw=sr.uniform(0, 360),
             scale=sr.uniform(0.8, 1.6), label="Snag")
    x = x0 + 800
    while x < x1:
        card = mesh("/Engine/BasicShapes/Plane", (x, sr.uniform(-900, -1700), 1100),
                    scale=(sr.uniform(1.4, 3.2), sr.uniform(24, 32), 1), shadow=False, mat="M_LightShaft", label="RayCard")
        card.set_actor_rotation(unreal.Rotator(roll=90, pitch=0, yaw=0), False)
        card.add_actor_world_rotation(unreal.Rotator(roll=0, pitch=-30 + sr.uniform(-5, 5), yaw=0), False, False)
        x += 2600
    for xx in range(int(x0) + 1500, int(x1), 5200):
        light(unreal.SpotLight, (xx + 1800, -1300, 3200), rot=(0, -62, 205), label="LightShaft", intensity=30000.0,
              attenuation_radius=7000.0, outer_cone_angle=8.0, inner_cone_angle=2.5, cast_shadows=True,
              light_color=unreal.Color(r=200, g=222, b=255, a=255), volumetric_scattering_intensity=12.0)


def lantern(x, ground_z, y=-150):
    mesh("SM_LP_LanternPost", (x, y, ground_z), yaw=180, label="Lantern")
    light(unreal.PointLight, (x, y + 80, ground_z + 210), label="LanternLight", intensity=22.0, attenuation_radius=850.0,
          light_color=unreal.Color(r=255, g=170, b=90, a=255), volumetric_scattering_intensity=4.0, cast_shadows=True)


# ================================================================ hints and the first checkpoints
hint(-1250, "Hold  Ctrl / Shift / left trigger  to sneak.\nIn tall reeds, keep low and still - they can't see you.", 8.0)
hint(900, "A hunter.  Running splashes - he will hear you.", 5.0)
checkpoint(-1400, 160)
checkpoint(300, WATER_KID_Z + 60)

# ================================================================ S1: hunter in the first water
hunter(3700, -200, -50, 1600, 3700, 600, 4100, label="Hunter_S1")
for x in (1250, 2350, 3350):
    hide(x, WATER_KID_Z, -40)

# ================================================================ S2: searchlights + the guard on the far bank
checkpoint(4600, 160)
checkpoint(5300, 120)
for x in (6250, 6950, 7650):                     # the cover reeds there become hiding places too
    hide_spot(x, WATER_KID_Z, 110.0)
hide(8250, 90, 30)
hunter(8650, -120, 40, 8650, 8650, 8400, 9400, water=False, label="Guard_S2", kind="SecurityBot", pause_time=6.0,
       view_distance=800.0, suspicion_rise=1.0)   # sees to X 7850: wait in the last reeds (7650) for his back, then go
hide(8770, 90, 30, half=120.0)   # right behind the guard: slip in while his back is turned, wait, then go

# ================================================================ S3: crate yard - a hunter behind the wall
checkpoint(9500, 160)
hunter(12700, -120, YARD_Z, 11500, 12700, 11330, 13050, water=False, label="Hunter_S3", kind="Enforcer", patrol_speed=105.0)
hide(11750, YARD_KID_Z, YARD_Z)
hide(12900, YARD_KID_Z, YARD_Z)
hint(9900, "Crates scrape.  Hunters hear that.", 5.0)

# ================================================================ S4: the drowned forest - two hunters
mesh("SM_LP_Rock_C", (13250, -40, -40), yaw=30, scale=(0.9, 0.9, 0.5), walk=True, label="StepRock")
checkpoint(13450, WATER_KID_Z + 60)
hunter(16600, -200, -50, 14000, 16600, 13300, 17000, label="Hunter_S4a")
hunter(16950, -200, -50, 16950, 19300, 16500, 19800, face=1, label="Hunter_S4b", kind="Hound", patrol_speed=135.0)
for x in (13950, 15000, 16000, 16780, 17850, 18850):
    hide(x, WATER_KID_Z, -40)
dress(13100, 20000)

# ================================================================ S5: second searchlight tower + a slow hunter
checkpoint(19950, WATER_KID_Z + 60)
mesh("SM_LP_Watchtower", (23000, -2700, -40), yaw=-8, label="Watchtower")
sl = tag(EAS.spawn_actor_from_class(unreal.HollowSearchlight, V(23000, -2650, 1150)), "Searchlight")
lamp_ = sl.get_component_by_class(unreal.StaticMeshComponent)
lamp_.set_static_mesh(unreal.load_asset(MESH + "SM_LP_Searchlight"))
lamp_.set_relative_scale3d(V(1.3, 1.3, 1.3))
for k, v in (("sweep_min_x", 20400.0), ("sweep_max_x", 25000.0), ("sweep_period", 8.5), ("sweep_phase", 0.25),
             ("respawn_location", V(19950, 0, 70)), ("alarm_sound", unreal.load_asset(AUD + "S_Siren")),
             ("alarm_lamp_boost", 45.0)):
    sl.set_editor_property(k, v)
mesh("SM_LP_RedLamp", (23000, -2700, 1700), scale=1.2, shadow=False, label="RedLamp")
rl = light(unreal.PointLight, (23000, -2700, 1700), label="RedLampLight", intensity=8.0, attenuation_radius=1400.0,
           light_color=unreal.Color(r=255, g=20, b=15, a=255), volumetric_scattering_intensity=6.0, cast_shadows=False)
rl.tags = [TAG, "AlarmLamp"]
rl.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
hunter(25000, -200, -50, 21000, 25000, 20300, 25400, label="Hunter_S5", patrol_speed=100.0)
for x in (20700, 21700, 22750, 23750, 24750):
    hide(x, WATER_KID_Z, -40)
dress(20000, 25500)

# ================================================================ S6: the ambush - run!
for x in (25500, 26300):
    mesh("SM_LP_Bank", (x, 0, 0), yaw=sr.uniform(-3, 3), walk=True, label="Bank_Rest")
checkpoint(25700, 160)
hunter(25950, -200, -50, 25950, 25950, 25900, 30500, label="Hunter_Ambush", kind="SentryDog", face=1,
       ambush_x=26600.0, chase_speed=425.0)
hint(26600, "RUN!", 2.5)
for x, vis, sc in ((27700, "SM_LP_FallenLog", 0.7), (28800, "SM_LP_Rock_A", 0.9), (29700, "SM_LP_FallenLog", 0.7)):
    solid((x, 0, -25), (0.6, 1.4, 0.5), "ChaseObstacle")             # top at 0: 50 cm over the wading floor
    mesh(vis, (x, 0, -20), yaw=90 if "Log" in vis else sr.uniform(0, 360), scale=sc, label="ChaseObstacleLook")
# up onto the high ground: a rock step, then the ledge (the hunter stops at the water's edge)
solid((30560, 0, 0), (3.8, 3.0, 1.0), "LedgeStep")                  # X 30370..30750, top at 50
mesh("SM_LP_Rock_B", (30480, 0, -10), yaw=40, scale=1.1, label="LedgeStepLook")
mesh("SM_LP_Rock_C", (30650, 30, -5), yaw=10, scale=(1.1, 1.0, 0.6), label="LedgeStepLook")
dress(25500, 30700)

# ================================================================ S7: the hunters' camp on the high ground
solid((34050, 0, HIGH_Z - 50), (66, 5, 1), "HighGround")              # X 30750..37350, top at HIGH_Z
for x in range(31000, 37400, 800):
    mesh("SM_LP_Bank", (x, 0, HIGH_Z - 46), yaw=sr.uniform(-3, 3), label="Bank_High")
for y, sc in ((-150, 1.3), (60, 1.1), (220, 1.0)):
    mesh("SM_LP_Rock_C", (30700, y, -20), yaw=sr.uniform(0, 360), scale=(0.9, sc, 1.3), label="LedgeRock")
checkpoint(31000, HIGH_KID_Z + 50)
hide(31850, HIGH_KID_Z, HIGH_Z)
hunter(32400, -120, HIGH_Z, 32400, 32400, 31700, 33600, water=False, label="Guard_S7", kind="RiotUnit", pause_time=6.0,
       view_distance=800.0, suspicion_rise=1.0)
lantern(32250, HIGH_Z)
hide(32530, HIGH_KID_Z, HIGH_Z, half=120.0)   # right beside the guard: slip in behind him, wait for him to turn, go
checkpoint(33500, HIGH_KID_Z + 50)
hunter(35500, -120, HIGH_Z, 34000, 35500, 33700, 36300, water=False, label="Hunter_S7", patrol_speed=125.0)
for x in (34300, 35050, 35900):
    hide(x, HIGH_KID_Z, HIGH_Z)
lantern(34800, HIGH_Z)
for x, sc in ((32700, 1.0), (34600, 0.8), (35700, 0.9)):        # camp clutter behind the path
    mesh("SM_LP_Crate", (x, -260, HIGH_Z), yaw=sr.uniform(0, 360), scale=sc, label="CampCrate")
dress(30700, 37500, ground_z=HIGH_Z - 30)

# ================================================================ end of the demo
end = tag(EAS.spawn_actor_from_class(unreal.HollowDemoEnd, V(36450, 0, 300)), "DemoEnd")
end.set_editor_property("trigger_x", 36450.0)
end.set_editor_property("end_sound", unreal.load_asset(AUD + "S_EndSting"))
solid((37350, 0, 600), (1, 5, 10), "ChapterEnd")
exec(open(os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools",
                       "factory_lab." + "p" + "y")).read())   # the factory + lab: end of chapter 1 (moves the demo end)
exec(open(os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools",
                       "hunter_eyes." + "p" + "y")).read())   # glowing goggles on the human hunters
for _f in ("hunter_outfit", "forest_atmo", "forest_places", "forest_look"):      # hunters' coats / hats; canopy, vines, undergrowth, fireflies
    exec(open(os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools",
                           _f + "." + "p" + "y")).read())
print("STEALTH_LEVEL_DONE")
