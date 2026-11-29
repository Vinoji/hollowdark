"""Bridge winch made fair: Hunter_S7 patrols away from the winch (34700..35650), a reed hiding spot right by the winch
(36170), shorter cranking and less slip-back, hunters hear it from 1000. Rerunnable (tag WinchHide)."""
import unreal
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
acts = EAS.get_all_level_actors()
for a in acts:
    if "WinchHide" in [str(t) for t in a.tags]:
        EAS.destroy_actor(a)
acts = EAS.get_all_level_actors()
DX = 270.0   # 35900 group -> 36170
n = 0
for a in acts:
    l = a.get_actor_label(); p = a.get_actor_location()
    if (l.startswith("HideReeds") or isinstance(a, unreal.HollowHideSpot)) and 35800 < p.x < 36000:
        d = EAS.duplicate_actor(a, None, unreal.Vector(DX, 0, 0))
        d.set_actor_label(l + "_Winch")
        d.tags = list(d.tags) + [unreal.Name("WinchHide")]
        n += 1
h = [a for a in acts if a.get_actor_label() == "Hunter_S7"][0]
loc = h.get_actor_location()
h.set_actor_location(unreal.Vector(35650, loc.y, loc.z), False, False)
h.set_editor_property("patrol_min_x", 34700.0)
h.set_editor_property("patrol_max_x", 35650.0)
h.set_editor_property("chase_max_x", 36300.0)
w = [a for a in acts if isinstance(a, unreal.HollowBridgeWinch)][0]
w.set_editor_property("lower_time", 5.0)
w.set_editor_property("slip_back", 0.12)
w.set_editor_property("hear_range", 1000.0)
print("WF dup", n, "saved", unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level())
