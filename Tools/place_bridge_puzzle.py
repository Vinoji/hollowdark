"""Chapter 1 bridge-winch puzzle: cut a gap of deep water between the end of the high ground and the factory
(x 36632..37380), hide the bank piece over it, place the winch and its hanging bridge. Safe to rerun."""
import unreal
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
LES.load_level("/Game/Forest/Lvl_Forest01")
GAP0, GAP1 = 36632.0, 37380.0
out = []
acts = EAS.get_all_level_actors()
for a in acts:
    lab = a.get_actor_label()
    o, e = a.get_actor_bounds(False)
    if lab == "HighGround" and o.x + e.x > GAP0 + 5:
        # shorten the hidden floor so it stops at the gap (keep its west end)
        x0 = o.x - e.x
        s = a.get_actor_scale3d()
        k = (GAP0 - x0) / (2 * e.x)
        a.set_actor_scale3d(unreal.Vector(s.x * k, s.y, s.z))
        o2, e2 = a.get_actor_bounds(False)
        a.set_actor_location(a.get_actor_location() + unreal.Vector(x0 - (o2.x - e2.x), 0, 0), False, False)
        o2, e2 = a.get_actor_bounds(False)
        out.append("HighGround now %d..%d" % (o2.x - e2.x, o2.x + e2.x))
    if lab == "Bank_High" and o.x - e.x > GAP0 - 100 and o.x - e.x < GAP0 and not a.is_hidden_ed():
        a.set_actor_hidden_in_game(True); a.static_mesh_component.set_editor_property("visible", False)
        a.tags = list(a.tags) + ["BridgeGap"]; out.append("hid bank %d..%d" % (o.x - e.x, o.x + e.x))
    if isinstance(a, unreal.HollowHunter):
        mx = a.get_editor_property("patrol_max_x")
        if a.get_editor_property("patrol_min_x") < GAP1 and mx > GAP0 - 150 and a.get_actor_location().x < GAP0:
            a.set_editor_property("patrol_max_x", GAP0 - 250); out.append("%s patrol max %d -> %d" % (lab, mx, GAP0 - 250))
# props that stood on the hidden bank piece
for a in acts:
    if not isinstance(a, unreal.StaticMeshActor) or a.is_hidden_ed() or "BridgeGap" in [str(t) for t in a.tags]: continue
    o, e = a.get_actor_bounds(False)
    if GAP0 + 30 < o.x < GAP1 - 30 and 100 < o.z - e.z < 160 and e.x < 400 and o.y + e.y > -400:
        a.set_actor_hidden_in_game(True); a.static_mesh_component.set_editor_property("visible", False)
        a.tags = list(a.tags) + ["BridgeGap"]; out.append("hid prop " + a.get_actor_label())
for a in acts:
    if isinstance(a, unreal.HollowBridgeWinch):
        EAS.destroy_actor(a)
w = EAS.spawn_actor_from_class(unreal.HollowBridgeWinch, unreal.Vector(GAP0 - 190, -40, 128), unreal.Rotator(0, 0, 0))
w.set_actor_label("BridgeWinch")
w.set_editor_property("bridge_down", unreal.Vector((GAP0 + GAP1) / 2, 0, 133))
w.set_editor_property("bridge_length", 780.0)
w.set_editor_property("raise_height", 360.0)
w.set_editor_property("gap_min_x", GAP0)
w.set_editor_property("gap_max_x", GAP1)
LES.save_current_level()
print("BRIDGE_PLACED", out)
# foreground grass cards (SD_*) that stood on the hidden bank piece over the gap
k = 0
for a in EAS.get_all_level_actors():
    if not a.get_actor_label().startswith("SD_") or a.is_hidden_ed(): continue
    o, e = a.get_actor_bounds(False)
    if GAP0 - 40 < o.x < GAP1 and o.y > 150:
        a.set_actor_hidden_in_game(True); a.get_component_by_class(unreal.StaticMeshComponent).set_editor_property("visible", False)
        a.tags = list(a.tags) + ["BridgeGap"]; k += 1
LES.save_current_level()
print("GAP_CARDS_HIDDEN", k)
