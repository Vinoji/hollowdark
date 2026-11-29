"""Chapter 1 lights-out lever puzzle in the lab: fuse box + lever at the lab entrance (x 42050), the exit shutter at
x 45450, every lab light tagged LabPower, FL_LabBot dormant (tag LabPower) with a route over the whole lab. Safe to rerun."""
import unreal
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
LES.load_level("/Game/Forest/Lvl_Forest01")
out = []
for a in EAS.get_all_level_actors():
    if isinstance(a, unreal.HollowPowerLever):
        EAS.destroy_actor(a)
n = 0
for a in EAS.get_all_level_actors():
    lab = a.get_actor_label(); x = a.get_actor_location().x
    if any(lab.startswith(p) for p in ("FL_LampPool", "FL_ScreenGlow", "FL_TankGlow", "FL_TankInner")) and 41800 < x < 46300:
        if "LabPower" not in [str(t) for t in a.tags]:
            a.tags = list(a.tags) + ["LabPower"]
        n += 1
    if lab == "FL_LabBot":
        if "LabPower" not in [str(t) for t in a.tags]:
            a.tags = list(a.tags) + ["LabPower"]
        a.set_editor_property("dormant", True)
        a.set_editor_property("patrol_min_x", 42500.0)
        a.set_editor_property("patrol_max_x", 45150.0)
        out.append("bot dormant, route 42500..45150")
out.append("lights tagged %d" % n)
lv = EAS.spawn_actor_from_class(unreal.HollowPowerLever, unreal.Vector(42050, -150, 140), unreal.Rotator(0, 0, 0))
lv.set_actor_label("PowerLever")
lv.set_editor_property("shutter_at", unreal.Vector(45450, 0, 140))
LES.save_current_level()
print("POWER_PLACED", out)
# glowing lab meshes dim with the power too
k = 0
for a in EAS.get_all_level_actors():
    lab = a.get_actor_label(); x = a.get_actor_location().x
    if any(lab.startswith(p) for p in ("FL_LabTube", "FL_Specimen", "FL_LabScreen", "FL_HangLamp", "FL_LabMonitor")) and 41800 < x < 46300:
        if "LabPower" not in [str(t) for t in a.tags]:
            a.tags = list(a.tags) + ["LabPower"]
        k += 1
LES.save_current_level()
print("GLOW_TAGGED", k)
# bubbles have no glow parameter: hidden while the power is off (tag PowerHide)
b = 0
for a in EAS.get_all_level_actors():
    if a.get_actor_label().startswith("FL_Bubbles") and 41800 < a.get_actor_location().x < 46300:
        for t in ("LabPower", "PowerHide"):
            if t not in [str(x) for x in a.tags]:
                a.tags = list(a.tags) + [t]
        b += 1
LES.save_current_level()
print("BUBBLES_TAGGED", b)
