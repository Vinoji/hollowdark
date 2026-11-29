"""Chapter 1 dressing with the Lost Forest environment library (/Game/LostForest/Env, Tools/lost_forest_env_import.py).
Everything is background or behind the play lane (Y <= -150), has no collision (so no effect on movement, cover or
searchlight / hunter sight) and is tagged EnvDress: re-running removes the old set first.
Run in the editor on Lvl_Forest01 (forest_level.py runs it too, before the lighting preset)."""
import unreal

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
ENV = "/Game/LostForest/Env/SM_LF_"
TAGD = "EnvDress"
YARD_Z, HIGH_Z = 46.0, 140.0

for a in EAS.get_all_level_actors():
    if TAGD in [str(t) for t in a.tags]:
        a.destroy_actor()


WATER_FLOOR = -45.0       # a prop with no visible ground under it stands in the shallow water instead of floating
SNAP = ("WoodCrate", "WoodCrate_S", "Pallet", "Tire", "Cone", "CableSpool", "TarpCover", "Drum", "Generator",
        "StreetLamp", "Barricade", "Sandbags", "ConcreteBarrier", "SignBoard", "AlarmLight", "Stump", "Boulder_S")


def ground_z(x, y, above):
    """Top of the visible ground under (x, y): skips the invisible collision boxes and the water plane."""
    world = unreal.EditorLevelLibrary.get_editor_world()
    skip = []
    for _ in range(8):
        h = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, above + 400), unreal.Vector(x, y, -300),
                                                   unreal.TraceTypeQuery.ECC_VISIBILITY, True, skip,
                                                   unreal.DrawDebugTrace.NONE, True)
        if h is None:
            return WATER_FLOOR
        t = h.to_tuple()
        act, loc = t[9], t[4]
        if act is None:
            return WATER_FLOOR
        hidden = act.get_actor_label() in ("Water", "WadeFloor") or (
            isinstance(act, unreal.StaticMeshActor) and not act.static_mesh_component.is_visible())
        if not hidden:
            return loc.z
        skip.append(act)
    return WATER_FLOOR


def put(name, x, y, z, yaw=0.0, s=1.0, shadow=True, pitch=0.0, roll=0.0, stack=0.0):
    # sit on what is really under it (+ stack: on top of another prop). Not on the S7 high ground: its banks are
    # look-only meshes without collision, so a trace can't see them (those props are placed by hand at HIGH_Z)
    if name in SNAP and z < HIGH_Z - 20:
        z = ground_z(x, y, z) + stack
    a = EAS.spawn_actor_from_object(unreal.load_asset(ENV + name), unreal.Vector(x, y, z), unreal.Rotator(roll, pitch, yaw))
    sc = s if isinstance(s, (tuple, list)) else (s, s, s)
    a.set_actor_scale3d(unreal.Vector(*sc))
    c = a.static_mesh_component
    c.set_collision_profile_name("NoCollision")
    c.set_editor_property("cast_shadow", shadow)
    a.set_actor_label("Env_" + name)
    a.set_folder_path("EnvDress")
    a.tags = [TAGD, "Hollowlight"]
    return a


def lamp(x, y, z, rgb, intensity, radius, scatter=2.0):
    a = EAS.spawn_actor_from_class(unreal.PointLight, unreal.Vector(x, y, z))
    c = a.get_component_by_class(unreal.PointLightComponent)
    c.set_editor_property("intensity", intensity)
    c.set_editor_property("attenuation_radius", radius)
    c.set_editor_property("light_color", unreal.Color(r=rgb[0], g=rgb[1], b=rgb[2], a=255))
    c.set_editor_property("volumetric_scattering_intensity", scatter)
    c.set_editor_property("cast_shadows", False)
    a.set_actor_label("EnvLight")
    a.set_folder_path("EnvDress")
    a.tags = [TAGD, "Hollowlight"]
    return a


WARM, COLD, RED = (255, 170, 95), (190, 215, 255), (255, 30, 20)

# ---- S1 the drowned forest (start .. 5000): dead trees, boulders, fallen wood
put("DeadTree_B", 800, -950, -60, 20)
put("DeadTree_A", 2900, -1200, -60, -30)
put("TreeBroken", 4200, -680, -45, 10, 0.8)
put("Boulder_L", 1700, -620, -80, 30, 0.8)
put("Boulder_M", 3350, -430, -60, 0, 0.7)
put("Stump", 2300, -380, -45, 40, 0.9)
put("Branch", 4700, -400, -35, 15, 0.8)
put("Boulder_S", 500, -330, -35, 70, 0.8)

# ---- S2 the compound edge (5000 .. 9700): wire, a guard post, a floodlight, barrels and a warning sign
put("BarbedFence", 5600, -1550, -10, 0)
put("BarbedFence", 8350, -1560, -10, 2)
put("Floodlight", 5350, -1300, -20, 25)
lamp(5350, -1150, 470, COLD, 30.0, 900.0, 4.0)
put("SignBoard", 5950, -560, -40, 8, 0.9)
put("Sandbags", 7950, -1180, -10, -3)
for dx, dy, yaw in ((0, 0, 0), (75, -55, 30), (30, 70, 60)):
    put("Drum", 8250 + dx, -950 + dy, -35, yaw)
put("GuardPost", 8950, -1300, -10, -6)
lamp(8950, -1180, 330, WARM, 12.0, 600.0, 3.0)
put("AlarmLight", 8700, -1150, -10, 0)
lamp(8700, -1110, 190, RED, 6.0, 450.0, 3.0)
put("ConcreteBarrier", 9150, -650, -30, 8)

# ---- the crate yard (9700 .. 13100): a work yard - pallets, crates, a shed, tyres and cones behind the lane
put("WoodCrate", 9930, -190, YARD_Z, 6)
put("WoodCrate_S", 9950, -200, YARD_Z, -10, stack=100.0)
put("Pallet", 10700, -200, YARD_Z, 12)
put("Tire", 11520, -170, YARD_Z, 0)
put("Tire", 11545, -175, YARD_Z, 25, stack=23.0)
put("Cone", 11900, -160, YARD_Z, 0)
put("Cone", 12020, -190, YARD_Z, 0)
put("CableSpool", 12750, -230, YARD_Z, 80)
put("TarpCover", 13020, -330, YARD_Z - 10, -5)
put("Shed", 10950, -1150, -25, 5)
lamp(10950, -950, 260, WARM, 10.0, 600.0, 3.0)

# ---- S3-S4 the open water (13100 .. 20000): rock pillars, an arch and a waterfall off a cliff
put("RockPillar", 14500, -1350, -90, 0, 1.2)
put("Boulder_M", 15300, -520, -70, 50, 0.9)
put("RockArch", 16200, -1750, -90, 10, 1.3)
# (the old far cliff + waterfall here are replaced by the low-poly falls of Tools/forest_places.py)
put("DeadTree_C", 19500, -820, -60, -20)

# ---- S5 (20000 .. 25500): a ruined wall, a second watchtower and a far bridge
put("BrokenWall", 21000, -950, -45, 5)
put("Watchtower", 22300, -2300, -50, -8)
lamp(22300, -2150, 720, WARM, 18.0, 700.0, 4.0)
put("Bridge", 24100, -2900, -80, 0, 1.3, shadow=False)
put("Boulder_S", 23400, -360, -40, 20)

# ---- S6 the ambush (25500 .. 30700): fallen trees and the cave mouth glowing deep in the forest
put("TreeBroken", 26500, -720, -45, -12)
put("Branch", 27300, -380, -35, 160, 0.9)
put("DeadTree_A", 28300, -1250, -60, 70)
put("CaveEntrance", 29700, -1600, -70, 0)
lamp(29700, -1420, 180, WARM, 20.0, 900.0, 5.0)
put("Stalagmites", 30150, -1150, -55, 10, 0.8)

# ---- S7 the hunters' camp on the high ground (30700 .. 36400)
put("TarpCover", 32000, -235, HIGH_Z - 5, 3)
put("Shed", 33350, -620, HIGH_Z - 40, -4)
put("Drum", 34200, -225, HIGH_Z - 5, 0)
put("Drum", 34270, -240, HIGH_Z - 5, 40)
put("Generator", 34850, -240, HIGH_Z - 5, 2)
put("StreetLamp", 34550, -225, HIGH_Z - 5, 0)
lamp(34550, -200, HIGH_Z + 400, WARM, 14.0, 750.0, 4.0)
put("CableSpool", 35700, -235, HIGH_Z - 5, 75)
put("Barricade", 36200, -230, HIGH_Z - 5, -6)

# ---- far background at the end: the factory chapter 2 heads for, steam and a warehouse
put("Factory", 38600, -5400, -120, 0, 1.6, shadow=False)
put("SteamStack", 37500, -4800, -120, 0, 1.5, shadow=False)
put("Warehouse", 35400, -5000, -120, 0, 1.2, shadow=False)
lamp(38600, -4900, 1600, RED, 20.0, 1600.0, 6.0)

n = len([a for a in EAS.get_all_level_actors() if TAGD in [str(t) for t in a.tags]])
print("ENV_DRESS_DONE", n)
