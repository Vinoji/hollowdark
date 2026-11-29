"""End of chapter 1 - the Factory interior and the Lab (after the hunters' camp, X 37350 ->).
Exec'd at the end of Tools/stealth_level.py, or run on its own in the editor (Tools/ue_run.py Tools/factory_lab.py).
Every actor it spawns is tagged "FactoryLab" and removed on re-run; it also moves the demo end and the chapter-end
wall from the camp to the lab exit.

The floor stays at the camp's height (Z 140). Cutaway building: back wall at Y -560, roof at Z ~960, open toward the
camera (+Y), with dark pillars in the foreground.

  37350-37900  F0  the gate: the factory ahead, a doorway
  37900-40300  F1  the hall: a ceiling scanner (searchlight) sweeps the floor; hide behind crate stacks
  40300-41600  F2  the machine wall: push the crate to the 2.3 m machine, climb over, drop down
  41700-45300  F3  the lab: green tanks, a security bot on patrol, hide behind the lab crates
  45600        the exit door - end of chapter 1"""
import math
import os
import random
import unreal

MESH = "/Game/Forest/Meshes/"
MAT = "/Game/Forest/Materials/"
LF = "/Game/LostForest/"
AUD = "/Game/Audio/"
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
TAG = "FactoryLab"
TREES = ("SM_LP_Tree_A", "SM_LP_Tree_B", "SM_LP_Tree_D")
YARD_Z = 30.0
FLOOR = 140.0                  # walk surface (= HIGH_Z of the camp)
KID_Z = FLOOR + 60.0
ROOF_Z = 960.0
X0, X1 = 37350.0, 46600.0
fr = random.Random(9137)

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


def lf(name, loc, **kw):
    sub = "Meshes/" if name in ("LabTank", "LabConsole", "Press", "Pipe", "Pillar", "Catwalk", "Tank", "FactoryRuin") else "Env/"
    return mesh(LF + sub + "SM_LF_" + name, loc, **kw)


def light(cls, loc, rot=(0, 0, 0), label=None, **props):
    a = EAS.spawn_actor_from_class(cls, V(*loc), unreal.Rotator(*rot))
    c = a.get_component_by_class(unreal.LightComponentBase)
    for k, v in props.items():
        c.set_editor_property(k, v)
    return tag(a, label)


def solid(loc, scale, label):
    b = mesh("/Engine/BasicShapes/Cube", loc, scale=scale, walk=True, label=label)
    b.set_actor_hidden_in_game(True)
    b.static_mesh_component.set_editor_property("visible", False)
    return b


def cover(a):
    c = a.static_mesh_component
    c.set_collision_enabled(unreal.CollisionEnabled.QUERY_ONLY)
    c.set_collision_response_to_all_channels(unreal.CollisionResponseType.ECR_IGNORE)
    c.set_collision_response_to_channel(unreal.CollisionChannel.ECC_VISIBILITY, unreal.CollisionResponseType.ECR_BLOCK)
    return a


def col(r, g, b):
    return unreal.Color(r=r, g=g, b=b, a=255)


# the stealth helpers (checkpoint, hint, hide_spot, hunter ...) without the stealth level itself
_root = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
_src = open(os.path.join(_root, "Tools", "stealth_level." + "p" + "y"), encoding="utf-8").read()
exec(_src.split("# ================================================================ hints")[0])

# ---------------------------------------------------------------- move the end of the demo to the lab exit
END_X = 45600.0
for a in EAS.get_all_level_actors():
    lab = a.get_actor_label()
    if isinstance(a, unreal.HollowDemoEnd):
        a.set_actor_location(V(END_X, 0, 300), False, True)
        a.set_editor_property("trigger_x", END_X)
    elif lab == "ChapterEnd":
        a.set_actor_location(V(X1 - 200, 0, 600), False, True)

# the side camera stopped at the camp (X 36700): let it follow the child to the lab exit
_cam = unreal.load_asset("/Game/Variant_SideScrolling/Blueprints/BP_SideScrollingCameraManager")
unreal.get_default_object(_cam.generated_class()).set_editor_property("camera_x_max_bounds", 45900.0)
unreal.EditorAssetLibrary.save_loaded_asset(_cam, False)

# ---------------------------------------------------------------- shell: floor, back wall, roof, pillars
solid(((X0 + X1) / 2, 0, FLOOR - 50), ((X1 - X0) / 100, 5, 1), "FL_Floor")
for x in range(int(X0) + 200, int(X1), 400):                    # concrete floor tiles from the camp's edge (no gap)
    for y in (-30, -430):
        lf("FloorTile", (x, y, FLOOR), yaw=fr.choice((0, 90, 180, 270)), label="FL_Tile")
# a dark concrete base under the floor, out to the camera side: the swamp's water plane ends at X 44000 and the pale
# fog would show under the floor edge
mesh("/Engine/BasicShapes/Cube", ((X0 + X1) / 2, -100, FLOOR - 302), scale=((X1 - X0) / 100, 10.0, 6.0),
     mat="MI_Concrete", shadow=False, label="FL_Base")
WALL_Y = -600
x = 37900
while x < X1:
    lab_part = x > 41700
    kind = "WallWindow" if (x // 400) % 3 == 1 else "WallPanel"
    lf(kind, (x + 200, WALL_Y, FLOOR), label="FL_Wall")
    lf("WallPanel", (x + 200, WALL_Y, FLOOR + 400), label="FL_Wall")
    if kind == "WallWindow":                                      # cold moonlight falling in through the window
        light(unreal.SpotLight, (x + 200, WALL_Y - 600, FLOOR + 900), rot=(0, -38, 90), label="FL_WindowShaft",
              intensity=260.0, attenuation_radius=2600.0, outer_cone_angle=12.0, inner_cone_angle=5.0,
              light_color=col(150, 185, 255) if not lab_part else col(150, 255, 220), cast_shadows=True,
              volumetric_scattering_intensity=4.0)
    x += 400
roof = mesh("/Engine/BasicShapes/Cube", ((37880 + X1) / 2, -180, ROOF_Z), scale=((X1 - 37880) / 100, 9.6, 0.4),
            mat="MI_Concrete", label="FL_Roof")
for x in range(38000, int(X1), 800):                             # roof trusses + pillars along the back
    lf("Gantry", (x, -330, ROOF_Z - 520), yaw=90, scale=(1.0, 1.0, 1.0), label="FL_Truss")
for x in range(38300, int(X1), 1600):                            # dark pillars in front: depth, never in the way
    lf("Pillar", (x + fr.uniform(-150, 150), 380, FLOOR - 20), scale=(1.0, 1.0, 1.7), shadow=False, label="FL_PillarFront")
# the gate: the factory seen from the camp, a doorway frame where the roof begins
lf("Factory", (38900, -1500, FLOOR - 40), yaw=180, scale=1.3, label="FL_FactoryOutside")
for y in (-420, 330):
    lf("Pillar", (37880, y, FLOOR - 20), scale=(1.2, 1.2, 1.6), label="FL_GatePillar")
lf("SignBoard", (37700, -300, FLOOR), yaw=15, label="FL_Sign")
lf("Barricade", (37550, -260, FLOOR), yaw=80, label="FL_Barricade")
light(unreal.PointLight, (37950, -150, FLOOR + 380), label="FL_GateLamp", intensity=14.0, attenuation_radius=700.0,
      light_color=col(255, 170, 95), volumetric_scattering_intensity=0.4, cast_shadows=True)
lf("CageLamp", (37950, -200, FLOOR + 340), label="FL_GateLampLook")
hint(37800, "The old factory.  Its machines still watch.", 5.0)
checkpoint(37980, KID_Z + 50)


def hanging_lamp(x, y=-120, rgb=(255, 205, 150), power=180.0, z=None):
    z = z if z is not None else ROOF_Z - 40
    lf("HangingLamp", (x, y, z), label="FL_HangLamp")
    light(unreal.SpotLight, (x, y, z - 130), rot=(0, -90, 0), label="FL_LampPool", intensity=power,
          attenuation_radius=900.0, outer_cone_angle=38.0, inner_cone_angle=14.0, light_color=col(*rgb),
          cast_shadows=True, volumetric_scattering_intensity=1.2)


def crate_hide(x, half=110.0):
    """Hiding place inside: a stack of crates behind the path and a low one in front (between child and camera)."""
    spot = hide_spot(x, KID_Z, half)
    for dx, dy, nm, sc in ((-60, -110, "MetalCrate", 1.0), (55, -115, "WoodCrate", 1.1), (0, -110, "MetalCrate", 0.9)):
        cover(lf(nm, (x + dx, dy, FLOOR + (114 if sc < 1.0 else 0)), yaw=fr.uniform(-8, 8), scale=sc, label="FL_HideCrate"))
    lf("WoodCrate_S", (x + fr.uniform(-30, 30), 105, FLOOR), yaw=fr.uniform(0, 360), shadow=False, label="FL_HideCrateFront")
    return spot


# ---------------------------------------------------------------- F1 the hall: the ceiling scanner
for x in range(38400, 40300, 700):
    hanging_lamp(x, power=120.0)
for x, nm in ((38250, "Generator"), (38900, "IBCTank"), (39500, "Pump"), (40000, "ControlPanel")):
    lf(nm, (x, -330, FLOOR), yaw=fr.uniform(-10, 10), label="FL_Machine")
lf("Conveyor", (39200, -420, FLOOR), label="FL_Conveyor")
lf("Duct", (38700, -480, ROOF_Z - 360), label="FL_Duct")
for x in (38650, 39450, 40150):
    crate_hide(x)
SCAN = tag(EAS.spawn_actor_from_class(unreal.HollowSearchlight, V(39300, -260, ROOF_Z - 60)), "FL_CeilingScanner")
_lamp = SCAN.get_component_by_class(unreal.StaticMeshComponent)
_lamp.set_static_mesh(unreal.load_asset(MESH + "SM_LP_Searchlight"))
# a ceiling lamp is close to the floor: the outdoor 4 deg cone would make a 0.5 m spot that sweeps past in 0.1 s and
# never catches anyone - a wide cone (1.5 m spot) on a slower sweep, the light as wide as what it sees
_beam = SCAN.get_component_by_class(unreal.SpotLightComponent)
_beam.set_editor_property("outer_cone_angle", 14.0)
_beam.set_editor_property("inner_cone_angle", 9.0)
_beam.set_editor_property("intensity", 30000.0)
for k, v in (("detect_angle", 11.0), ("beam_cone_strength", 0.32),
             ("sweep_min_x", 38250.0), ("sweep_max_x", 40350.0), ("sweep_period", 16.0), ("sweep_phase", 0.1),
             ("aim_y", 0.0), ("aim_z", FLOOR), ("respawn_location", V(37980, 0, KID_Z + 60)),
             ("alarm_sound", unreal.load_asset(AUD + "S_Siren")), ("alarm_lamp_boost", 30.0),
             ("beam_cone_material", unreal.load_asset(MAT + "M_BeamCone"))):
    SCAN.set_editor_property(k, v)
lf("Walkway", (39300, -260, ROOF_Z - 140), label="FL_ScannerRail")
for x in (38300, 40300):
    lf("AlarmLight", (x, -520, FLOOR + 420), label="FL_AlarmLook")
    al = light(unreal.PointLight, (x, -480, FLOOR + 600), label="FL_AlarmLamp", intensity=3.0, attenuation_radius=900.0,
               light_color=col(255, 25, 15), volumetric_scattering_intensity=0.6, cast_shadows=False)
    al.tags = [TAG, "AlarmLamp"]
    al.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)

# ---------------------------------------------------------------- F2 the machine wall: push the crate, climb over
WALL_X0, WALL_X1, WALL_TOP = 40800.0, 41550.0, FLOOR + 230.0
solid(((WALL_X0 + WALL_X1) / 2, 0, FLOOR + 115), ((WALL_X1 - WALL_X0) / 100, 5, 2.3), "FL_MachineWallCollision")
mesh("/Engine/BasicShapes/Cube", ((WALL_X0 + WALL_X1) / 2, -40, FLOOR + 115),
     scale=((WALL_X1 - WALL_X0) / 100, 3.4, 2.3), mat="MI_Concrete", label="FL_MachineBlock")
lf("Platform_Long", ((WALL_X0 + WALL_X1) / 2, -30, WALL_TOP + 2), scale=((WALL_X1 - WALL_X0) / 812, 1.4, 0.3),
   label="FL_MachineTop")
for x in (WALL_X0 + 150, WALL_X1 - 150):
    lf("Press", (x, -260, WALL_TOP), label="FL_Press")
lf("WallVent", ((WALL_X0 + WALL_X1) / 2, 140, FLOOR + 60), label="FL_MachineVent")
crate = tag(EAS.spawn_actor_from_class(unreal.HollowPushBox, V(40500, 0, FLOOR + 60)), "FL_PushCrate")
crate.get_component_by_class(unreal.StaticMeshComponent).set_static_mesh(unreal.load_asset(MESH + "SM_LP_Crate"))
crate.get_component_by_class(unreal.AudioComponent).set_sound(unreal.load_asset(AUD + "S_Scrape"))
crate.set_editor_property("min_x", 40450.0)
crate.set_editor_property("max_x", WALL_X0 - 60)
light(unreal.PointLight, (40500, -140, FLOOR + 170), label="FL_CrateRim", intensity=4.0, attenuation_radius=450.0,
      light_color=col(170, 200, 255), volumetric_scattering_intensity=0.3, cast_shadows=False)
hanging_lamp(40650, power=150.0)
hanging_lamp(41200, power=110.0)
hint(40420, "Too high to climb.  Push the crate.", 5.0)
checkpoint(41700, KID_Z + 50)

# ---------------------------------------------------------------- F3 the lab
LAB_GREEN = (110, 255, 170)
lf("SecurityDoor", (41720, -560, FLOOR), label="FL_LabDoorLook")
LAB = "/Game/LostForest/Lab/"
LAB_CYAN = (90, 225, 255)
# specimen tubes along the back: glass + glowing liquid, a creature in each, cables up into the roof
# (pose, yaw, local offset to centre it in the tube, scale)
SPECIMENS = (("A", 180, (-0.25, 0.0), 1.15), ("B", 90, (0.0, 0.0), 1.0), ("C", 120, (-0.17, 0.0), 1.25),
             ("A", 0, (-0.25, 0.0), 1.1), ("B", 70, (0.0, 0.0), 0.97), ("A", 200, (-0.25, 0.0), 1.15), ("C", 60, (-0.17, 0.0), 1.2))
for i, x in enumerate(range(42000, 45300, 520)):
    tube = mesh(LAB + "SM_LabTube", (x, -380, FLOOR), yaw=fr.uniform(-10, 10), shadow=False, label="FL_LabTube")
    pose, yaw, (ox, oy), sc = SPECIMENS[i % len(SPECIMENS)]
    a = math.radians(yaw)
    dx, dy = (ox * math.cos(a) - oy * math.sin(a)) * 100 * sc, (ox * math.sin(a) + oy * math.cos(a)) * 100 * sc
    mesh(LAB + "SM_Specimen_" + pose, (x + dx, -380 + dy, FLOOR + 43), yaw=yaw, scale=sc, shadow=False, label="FL_Specimen")
    mesh(LAB + "SM_LabBubbles", (x, -380, FLOOR + 43), yaw=fr.uniform(0, 360), shadow=False, label="FL_Bubbles")
    light(unreal.PointLight, (x, -380, FLOOR + 170), label="FL_TankInner", intensity=10.0, attenuation_radius=380.0,
          light_color=col(*LAB_CYAN), cast_shadows=False)
    light(unreal.PointLight, (x, -230, FLOOR + 190), label="FL_TankGlow", intensity=6.0, attenuation_radius=520.0,
          light_color=col(*LAB_CYAN), volumetric_scattering_intensity=0.4, cast_shadows=False)
for x in (42250, 43300, 44350):
    # a monitor on a pedestal between the tubes, showing a body scan of the specimen
    mesh(LAB + "SM_LabMonitor", (x, -250, FLOOR), yaw=90, label="FL_LabMonitor")
    mesh(LAB + "SM_LabScreen", (x, -250 + 4.6, FLOOR + 142), yaw=90, scale=(1.0, 0.8, 0.56), shadow=False, label="FL_LabScreen")
    light(unreal.PointLight, (x, -180, FLOOR + 150), label="FL_ScreenGlow", intensity=2.0, attenuation_radius=260.0,
          light_color=col(*LAB_CYAN), cast_shadows=False)
    lf("CCTV", (x + 200, -560, FLOOR + 560), yaw=-90, label="FL_CCTV")
# the lab floor is polished: the tubes reflect in it
for a in EAS.get_all_level_actors():
    if a.get_actor_label().startswith("FL_Tile") and a.get_actor_location().x > 41700:
        a.static_mesh_component.set_material(0, unreal.load_asset(LAB + "MI_LabFloor"))
for x in range(42200, 45300, 750):
    hanging_lamp(x, rgb=(200, 245, 255), power=95.0)
lf("PipeJunction", (42800, -520, FLOOR + 600), label="FL_Pipes")
lf("Pipe", (43800, -520, FLOOR + 680), label="FL_Pipes")
lf("Pipe", (44200, -520, FLOOR + 680), label="FL_Pipes")
for x in (42500, 43350, 44150, 44950):
    crate_hide(x)
# yellow hazard signs on the front of the lab crates (the side facing the camera, +Y)
for a in [c for c in EAS.get_all_level_actors() if c.get_actor_label().startswith("FL_HideCrate")]:
    o, ext = a.get_actor_bounds(False)
    if o.x < 41700 or fr.random() < 0.35:
        continue
    size = min(ext.x, ext.z) * 0.9
    mesh(LAB + "SM_LabScreen", (o.x + fr.uniform(-0.25, 0.25) * ext.x, o.y + ext.y + 0.6, o.z + fr.uniform(-0.1, 0.25) * ext.z),
         yaw=90, roll=180 + fr.uniform(-6, 6), scale=(1.0, size / 100, size / 100), shadow=False, mat=LAB + "M_HazardSign",
         label="FL_HazardSign")
hunter(44700, -120, FLOOR, 42300, 44700, 41800, 45400, water=False, label="FL_LabBot", kind="SecurityBot",
       patrol_speed=110.0, pause_time=2.5)

# ---------------------------------------------------------------- the exit: light through an open door
lf("SecurityDoor", (45700, -560, FLOOR), label="FL_ExitDoor")
light(unreal.SpotLight, (45700, -760, FLOOR + 420), rot=(0, -40, 90), label="FL_ExitLight", intensity=150.0,
      attenuation_radius=1300.0, outer_cone_angle=26.0, inner_cone_angle=12.0, light_color=col(225, 235, 255),
      cast_shadows=True, volumetric_scattering_intensity=1.5)
solid((X1 + 50, 0, 600), (1, 5, 10), "FL_EndWall")

n = len([a for a in EAS.get_all_level_actors() if TAG in [str(t) for t in a.tags]])
print("FACTORY_LAB_DONE", n)
