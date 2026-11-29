"""The hint for the lights-out lever: shown (by AHollowPowerLever) the first time he reaches the locked shutter."""
import unreal
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for a in EAS.get_all_level_actors():
    if isinstance(a, unreal.HollowHint) and "LabPower" in [str(t) for t in a.tags]:
        EAS.destroy_actor(a)
h = EAS.spawn_actor_from_class(unreal.HollowHint, unreal.Vector(45200, 0, 200), unreal.Rotator(0, 0, 0))
h.set_actor_label("Hint_PowerLocked")
h.set_editor_property("trigger_x", 1.0e8)
h.set_editor_property("message", "Locked while the lab has power.\nThe fuse box by the entrance can cut it.")
h.set_editor_property("show_time", 7.0)
h.tags = ["LabPower"]
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("HINT_PLACED")
