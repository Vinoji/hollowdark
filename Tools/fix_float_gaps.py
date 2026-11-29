"""Cover the stretches where a hidden floor has no visible ground on top (found by Tools/qa_float_scan.py): copy the
nearest visible bank piece whose top matches the floor and slide the copy over the gap (tag FloatFix; re-running
replaces the copies). Run in the editor: Tools/ue_run.py Tools/fix_float_gaps.py"""
import unreal
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level("/Game/Forest/Lvl_Forest01")
GAPS = [(9700.0, 9975.0, 46.0), (30750.0, 30975.0, 140.0)]     # (x from, x to, floor top) from float_scan.txt
for a in EAS.get_all_level_actors():
    if "FloatFix" in [str(t) for t in a.tags]:
        a.destroy_actor()
banks = []
for a in EAS.get_all_level_actors():
    if isinstance(a, unreal.StaticMeshActor) and str(a.get_actor_label()).startswith("Bank") and not a.get_editor_property("hidden"):
        o, e = a.get_actor_bounds(False)
        banks.append((a, o, e))
for x0, x1, top in GAPS:
    cand = [(abs(o.x - (x0 + x1) / 2), a, o, e) for a, o, e in banks if abs((o.z + e.z) - top) < 35 and abs(o.y) < 150]
    cand.sort(key=lambda t: t[0])
    _, src, o, e = cand[0]
    cp = EAS.duplicate_actor(src)
    # left edge of the copy a bit before the gap start, so the bank's rounded end is outside the walkable stretch
    shift = (x0 - 120) - (o.x - e.x)
    if (o.x - e.x) > x0:                           # the source starts after the gap: slide left
        cp.set_actor_location(src.get_actor_location() + unreal.Vector(shift, 0, 0), False, False)
    else:                                          # it ends before the gap: slide right
        cp.set_actor_location(src.get_actor_location() + unreal.Vector((x1 + 120) - (o.x + e.x), 0, 0), False, False)
    cp.tags = ["FloatFix"]
    cp.set_actor_label(str(src.get_actor_label()) + "_FloatFix")
    co, ce = cp.get_actor_bounds(False)
    print("FIX gap %d..%d top %d  copied %s -> x %.0f..%.0f top %.0f" % (x0, x1, top, src.get_actor_label(), co.x - ce.x, co.x + ce.x, co.z + ce.z))
unreal.EditorLoadingAndSavingUtils.save_current_level()
