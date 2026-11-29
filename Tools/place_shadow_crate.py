"""Chapter 1 shadow-crate puzzle on the high ground (x 33500..34400): a low searchlight on a post at x 34550 sweeps
back along the path at body height. Out in the open he is seen; behind the crate he is in its shadow (the crate
blocks the light's visibility trace). He pushes the crate toward the light, then slips into the reeds at 34300.
The reeds there are made see-through for the light's trace (hiding in them still works through the hide spot).
Hunter_S7 is moved east (35600..36300) so he does not hear the crate scrape. Safe to rerun."""
import unreal
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
LES.load_level("/Game/Forest/Lvl_Forest01")
LX, LY, LZ = 34550.0, -40.0, 330.0
out = []
acts = EAS.get_all_level_actors()
for a in acts:
    if "ShadowPuzzle" in [str(t) for t in a.tags]:
        EAS.destroy_actor(a)
acts = EAS.get_all_level_actors()
src_crate = next(a for a in acts if a.get_actor_label() == "PushCrate")
src_light = next(a for a in acts if a.get_actor_label() == "Searchlight")
for a in acts:
    lab = a.get_actor_label()
    o, e = a.get_actor_bounds(False)
    if lab in ("HideReeds", "HideReeds_Front") and 34100 < o.x < 34500:
        a.static_mesh_component.set_collision_response_to_channel(unreal.CollisionChannel.ECC_VISIBILITY, unreal.CollisionResponseType.ECR_IGNORE)
        out.append("reed clear %d" % o.x)
    if lab == "Hunter_S7":
        a.set_editor_property("patrol_min_x", 35600.0); a.set_editor_property("patrol_max_x", 36300.0)
        a.set_actor_location(unreal.Vector(36300, a.get_actor_location().y, a.get_actor_location().z), False, False)
        out.append("Hunter_S7 35600..36300")

crate = EAS.duplicate_actor(src_crate, None, unreal.Vector(0, 0, 0))
crate.set_actor_location(unreal.Vector(33640, 0, 190), False, False)
crate.set_actor_label("ShadowCrate")
crate.set_editor_property("min_x", 33600.0)
crate.set_editor_property("max_x", 34150.0)
crate.tags = ["ShadowPuzzle"]

sl = EAS.duplicate_actor(src_light, None, unreal.Vector(0, 0, 0))
sl.set_actor_location(unreal.Vector(LX, LY, LZ), False, False)
sl.set_actor_label("ShadowLight")
for k, v in (("sweep_min_x", 33720.0), ("sweep_max_x", 34250.0), ("aim_y", 0.0), ("aim_z", 183.0), ("sweep_period", 3.6),
             ("sweep_phase", 0.0), ("detect_angle", 5.0), ("respawn_location", unreal.Vector(33500, 0, 190)),
             ("alarm_lamp_tag", "ShadowAlarm")):
    sl.set_editor_property(k, v)
sl.tags = ["ShadowPuzzle"]

post = EAS.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(LX + 6, LY - 26, 128), unreal.Rotator(0, 0, 0))
post.static_mesh_component.set_static_mesh(unreal.load_asset("/Game/Forest/Meshes/SM_LP_LanternPost"))
post.set_actor_scale3d(unreal.Vector(1.2, 1.2, 0.62))
post.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
post.set_actor_label("ShadowLightPost")
post.tags = ["ShadowPuzzle"]
LES.save_current_level()
print("SHADOW_PLACED", out)
