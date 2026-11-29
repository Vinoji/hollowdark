"""Find places where the child would stand on air: along his path line every 25 cm, compare the top of what he stands
on (the highest pawn-blocking collision, hidden blockers included) with the top of what the player SEES there (the
highest visible mesh triangle within +-60 cm of the path in depth, collision or not). He floats where the standing top
is more than 30 cm above the visible top. To see meshes without collision, the scan briefly switches them to
query-only in the editor world and back (nothing is saved).
Run in the editor (no PIE): Tools/ue_run.py Tools/qa_float_scan.py -> Saved/QA/float_scan.txt"""
import unreal
SL = unreal.SystemLibrary
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level("/Game/Forest/Lvl_Forest01")
EW = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
OBJ = [unreal.ObjectTypeQuery.ECC_WORLD_STATIC, unreal.ObjectTypeQuery.ECC_WORLD_DYNAMIC]
SKIP_TAGS = ("HideGrass", "SetDress", "DepthLayers")
SKIP_LAB = ("SkyDome", "Water", "Firefly", "Leaf", "Mist", "Ray", "LightShaft", "Tree_Far", "Hill", "DL_", "Fog")


def walk_top(x):
    hs = SL.line_trace_multi_for_objects(EW, unreal.Vector(x, 0, 1400), unreal.Vector(x, 0, -400), OBJ, False, [],
                                         unreal.DrawDebugTrace.NONE, True)
    for h in hs or []:
        t = h.to_tuple()
        c = next((v for v in t if isinstance(v, unreal.PrimitiveComponent)), None)
        a = next((v for v in t if isinstance(v, unreal.Actor)), None)
        loc = t[4] if isinstance(t[4], unreal.Vector) else t[5]
        if c is None or a is None or any(str(g) in SKIP_TAGS for g in a.tags):
            continue
        if c.get_collision_response_to_channel(unreal.CollisionChannel.ECC_PAWN) != unreal.CollisionResponseType.ECR_BLOCK:
            continue
        return loc.z, str(a.get_actor_label())
    return None, None


# make every visible mesh near the path traceable (complex), remember what to restore
restore = []
for a in EAS.get_all_level_actors():
    if not isinstance(a, unreal.StaticMeshActor) or a.get_editor_property("hidden"):
        continue
    lab = str(a.get_actor_label())
    if any(str(g) in SKIP_TAGS for g in a.tags) or any(s in lab for s in SKIP_LAB):
        continue
    o, e = a.get_actor_bounds(False)
    if abs(o.y) - e.y > 80 or e.z < 5:
        continue
    c = a.static_mesh_component
    if not c.is_visible():
        continue
    restore.append((c, c.get_collision_enabled()))
    if c.get_collision_enabled() == unreal.CollisionEnabled.NO_COLLISION:
        c.set_collision_enabled(unreal.CollisionEnabled.QUERY_ONLY)
VIS = set(c for c, _ in restore)


def seen_top(x):
    best = None
    for y in (-60, -30, 0, 30, 60):
        hs = SL.line_trace_multi_for_objects(EW, unreal.Vector(x, y, 1400), unreal.Vector(x, y, -400), OBJ, True, [],
                                             unreal.DrawDebugTrace.NONE, True)
        for h in hs or []:
            t = h.to_tuple()
            c = next((v for v in t if isinstance(v, unreal.PrimitiveComponent)), None)
            loc = t[4] if isinstance(t[4], unreal.Vector) else t[5]
            if c in VIS and (best is None or loc.z > best[0]):
                best = (loc.z, str(c.get_owner().get_actor_label()))
                break
    return best


rows, cur = [], None
try:
    for x in range(-3000, 46600, 25):
        wz, wl = walk_top(x)
        if wz is None or wl == "WadeFloor":
            bad = False
        else:
            st = seen_top(x)
            bad = st is None or wz > st[0] + 30
        if bad:
            if cur and cur[1] == x - 25 and cur[2] == wl:
                cur[1] = x; cur[4] = max(cur[4], wz - (st[0] if st else -999))
            else:
                cur = [x, x, wl, wz, wz - (st[0] if st else -999), st[1] if st else "nothing"]
                rows.append(cur)
finally:
    for c, ce in restore:
        c.set_collision_enabled(ce)
lines = ["== he would stand on air (standing surface > 30 cm above anything visible) =="]
for x0, x1, wl, wz, gap, sl in rows:
    lines.append("  x %6d..%6d  stands on %-20s at z %4.0f  up to %4.0f cm above the visible top (%s)" % (x0, x1, wl[:20], wz, gap, sl[:20]))
lines.append("  stretches: %d" % len(rows))
open(unreal.Paths.project_saved_dir() + "QA/float_scan.txt", "w").write("\n".join(lines))
print("\n".join(lines))
