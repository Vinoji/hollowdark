"""Shadow crate (33640) made fairer: a reed hiding spot between the guard and the crate (33100) and a big stone to
hide behind inside the searchlight's sweep (34000). Rerunnable (tag CrateHide)."""
import unreal
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
for a in EAS.get_all_level_actors():
    if "CrateHide" in [str(t) for t in a.tags]:
        EAS.destroy_actor(a)
acts = EAS.get_all_level_actors()
skip = [a for a in acts if a.get_actor_label().startswith("HideReeds") or isinstance(a, unreal.HollowHideSpot)
        or isinstance(a, unreal.Character) or isinstance(a, unreal.HollowPushBox)]


def ground(x):
    hit = unreal.SystemLibrary.line_trace_single(W, unreal.Vector(x, 0, 900), unreal.Vector(x, 0, -500),
                                                 unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, skip, unreal.DrawDebugTrace.NONE, True)
    return hit.to_tuple()[4].z if hit else None


def tag(d, label):
    d.set_actor_label(label)
    d.tags = list(d.tags) + [unreal.Name("CrateHide")]


# 1) reeds: copy the 32530 group to 33100, lifted / lowered to the ground there
SRC, DST = 32530.0, 33100.0
dz = (ground(DST) or 0) - (ground(SRC) or 0)
n = 0
for a in acts:
    l = a.get_actor_label(); p = a.get_actor_location()
    if (l.startswith("HideReeds") or isinstance(a, unreal.HollowHideSpot)) and SRC - 150 < p.x < SRC + 150:
        d = EAS.duplicate_actor(a, None, unreal.Vector(DST - SRC, 0, dz))
        tag(d, l + "_Crate")
        n += 1

# 2) a big stone at 34000 with a hiding spot behind it (same hiding volume as the reeds)
STONE = 34000.0
gz = ground(STONE) or 120.0
spot = [a for a in acts if isinstance(a, unreal.HollowHideSpot) and abs(a.get_actor_location().x - SRC) < 150][0]
d = EAS.duplicate_actor(spot, None, unreal.Vector(STONE - SRC, 0, gz - (ground(SRC) or gz)))
tag(d, "HideSpot_Stone")
rock_back = unreal.load_asset('/Game/Forest/Meshes/SM_LP_Rock_B')
rock_front = unreal.load_asset('/Game/Forest/Meshes/SM_LP_Rock_A')
moss = unreal.load_asset('/Game/Forest/Atmo/SM_AT_MossRock_A')
for mesh, loc, yaw, sc, label in ((rock_back, (STONE, -170, gz - 20), 20, 2.0, "HideStone"),
                                  (rock_front, (STONE + 20, 150, gz - 15), 140, 0.9, "HideStone_Front"),
                                  (moss, (STONE - 80, 140, gz - 10), 60, 0.55, "HideStone_Moss")):
    a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*loc), unreal.Rotator(pitch=0, yaw=yaw, roll=0))
    a.static_mesh_component.set_static_mesh(mesh)
    a.set_actor_scale3d(unreal.Vector(sc, sc, sc))
    a.static_mesh_component.set_collision_profile_name('NoCollision')
    a.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    tag(a, label)
print("CRATE HIDE reeds", n, "dz", round(dz), "stone ground", round(gz),
      "saved", unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level())
