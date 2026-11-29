"""Grounding check for every prop, plant and enemy in Lvl_Forest01: things that stand must touch a visible surface
under them (ground, rock, bank, water, another prop); things that hang (vines, hanging lamps, hanging leaves) must
touch something above them. Visible meshes without collision are made traceable for the scan only (restored after).
Writes Saved/QA/ground_scan.txt and, with FIX = True (globals), drops standing props onto what is under them.
Run in the editor (no PIE): Tools/ue_run.py Tools/qa_ground_scan.py"""
import unreal
SL = unreal.SystemLibrary
FIX = globals().get("FIX", False)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level("/Game/Forest/Lvl_Forest01")
EW = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
OBJ = [unreal.ObjectTypeQuery.ECC_WORLD_STATIC, unreal.ObjectTypeQuery.ECC_WORLD_DYNAMIC]
# not props: sky, far backdrops, light effects, flying things, picture-card layers
SKIP = ("SkyDome", "Firefly", "Mist", "Ray", "LightShaft", "Tree_Far", "Hill", "DL_", "Fog", "Peaks", "Sky", "Cloud",
        "Moon", "Star", "Bird", "Leaf", "Splash", "Lamp Pool", "LampPool", "Godray", "Dust", "Spark", "Smoke")
HANG = ("Hang", "Vine", "Chain")
# mounted on walls / towers / dams at a depth behind them, or meant to float (specimens in their tubes): report only
WALL = ("FL_GateLamp", "FL_Alarm", "FL_Duct", "FL_Scanner", "FL_Pipes", "FL_MachineTop", "FL_Specimen", "RedLamp",
        "SV2_Beacon", "Pl_FallsTower", "Pl_RopeBridge", "FL_CCTV", "FL_Truss", "FL_Tile", "FL_HazardSign")
TREES = ("Tree", "Trunk", "BareTree", "TreeLine", "Snag", "Roots")
SKIP_TAGS = ("HideGrass", "DepthLayers")
TOL = 10.0

actors = [a for a in EAS.get_all_level_actors() if isinstance(a, unreal.StaticMeshActor)]
restore = []
for a in actors:
    c = a.static_mesh_component
    if a.get_editor_property("hidden") or not c.is_visible():
        continue
    restore.append((c, c.get_collision_enabled(), c.get_collision_object_type()))
    if c.get_collision_enabled() == unreal.CollisionEnabled.NO_COLLISION:
        c.set_collision_enabled(unreal.CollisionEnabled.QUERY_ONLY)
VIS = set(r[0] for r in restore)


def first_vis(p0, p1, me):
    hs = SL.line_trace_multi_for_objects(EW, p0, p1, OBJ, True, [me], unreal.DrawDebugTrace.NONE, True)
    for h in hs or []:
        t = h.to_tuple()
        c = next((v for v in t if isinstance(v, unreal.PrimitiveComponent)), None)
        loc = t[4] if isinstance(t[4], unreal.Vector) else t[5]
        if c in VIS:
            return loc.z, str(c.get_owner().get_actor_label())
    return None, None


rows, fixed = [], 0
TREE_BOUNDS = [a.get_actor_bounds(False) for a in actors if any(t in str(a.get_actor_label()) for t in TREES)]
try:
    for a in actors:
        lab = str(a.get_actor_label())
        c = a.static_mesh_component
        if c not in VIS or any(s in lab for s in SKIP) or any(str(g) in SKIP_TAGS for g in a.tags):
            continue
        o, e = a.get_actor_bounds(False)
        if e.x > 3000 or e.y > 3000 or e.z < 4:
            continue                                  # huge floors / walls / flat decals
        hang = any(s in lab for s in HANG)
        mat0 = c.get_material(0).get_name() if c.get_material(0) else ""
        if "SetDress" in [str(g) for g in a.tags] and "Vine" in mat0:
            # a vine card on a rock / cliff face: there must be rock right behind its upper part (toward -y)
            backed = False
            for hz in (0.85, 0.6):
                for fx in (-0.25, 0.0, 0.25):
                    p0 = unreal.Vector(o.x + fx * e.x * 2, o.y + e.y + 5, o.z - e.z + hz * e.z * 2)
                    hs = SL.line_trace_multi_for_objects(EW, p0, p0 - unreal.Vector(0, 250, 0), OBJ, True, [a],
                                                         unreal.DrawDebugTrace.NONE, True)
                    if any(next((v for v in h.to_tuple() if isinstance(v, unreal.PrimitiveComponent)), None) in VIS for h in hs or []):
                        backed = True
            if backed:
                continue
            rows.append((o.x, lab, "vine", None, "no rock behind", o, e))
            if FIX:
                a.set_actor_hidden_in_game(True)
                c.set_editor_property("visible", False)
                a.tags = list(a.tags) + ["FloatHidden"]
                fixed += 1
            continue
        if not hang and o.z - e.z <= TOL:
            continue                                  # bottom at or under the swamp water line (z 0): standing in water
        pts = [(0, 0)] + [(sx * 0.35, sy * 0.35) for sx in (-1, 1) for sy in (-1, 1)]
        gaps, under = [], None
        for fx, fy in pts:
            x, y = o.x + fx * e.x * 2, o.y + fy * e.y * 2
            dig = min(e.z, 50.0)                       # a surface this far into the object counts (sunk in = resting)
            if hang:
                zt = o.z + e.z
                z, l = first_vis(unreal.Vector(x, y, zt - dig), unreal.Vector(x, y, zt + 3000), a)
                gaps.append(None if z is None else z - zt)
            else:
                zb = o.z - e.z
                z, l = first_vis(unreal.Vector(x, y, zb + dig), unreal.Vector(x, y, zb - 3000), a)
                gaps.append(None if z is None else zb - z)
            if (fx, fy) == (0, 0):
                under = l
        ok = [g for g in gaps if g is not None and g <= TOL]
        if ok:
            continue                                  # at least one point touches: resting / hanging fine
        # mounted on a wall / trunk / post: something visible right beside it (within 15 cm of its sides)
        side = False
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            for hz in (-0.6, 0.0, 0.6):
                p0 = unreal.Vector(o.x, o.y, o.z + hz * e.z)
                p1 = p0 + unreal.Vector(dx * (e.x + 15), dy * (e.y + 15), 0)
                hs = SL.line_trace_multi_for_objects(EW, p0, p1, OBJ, True, [a], unreal.DrawDebugTrace.NONE, True)
                if any(next((v for v in h.to_tuple() if isinstance(v, unreal.PrimitiveComponent)), None) in VIS for h in hs or []):
                    side = True
                    break
            if side:
                break
        if side:
            continue
        known = [g for g in gaps if g is not None]
        gap = min(known) if known else None
        rows.append((o.x, lab, "hangs" if hang else "stands", gap, under, o, e))
        if FIX:
            bough = "Bough" in lab
            if any(w in lab for w in WALL):
                pass
            elif bough or (hang and (gap is None or gap > 300)):
                # a branch that touches no tree, or a vine hanging from nothing: hide it (kept in the level, tag FloatHidden)
                touch = bough and any(
                    abs(o.x - to.x) <= e.x + te.x and abs(o.y - to.y) <= e.y + te.y and abs(o.z - to.z) <= e.z + te.z
                    for to, te in TREE_BOUNDS)
                if not touch:
                    a.set_actor_hidden_in_game(True)
                    c.set_editor_property("visible", False)
                    a.tags = list(a.tags) + ["FloatHidden"]
                    fixed += 1
            elif gap is not None and gap <= (150 if not hang else 60):
                dz = -(gap + 2.0) if not hang else (gap + 2.0)
                a.set_actor_location(a.get_actor_location() + unreal.Vector(0, 0, dz), False, False)
                fixed += 1
finally:
    for c, ce, ot in restore:
        c.set_collision_enabled(ce)
lines = ["== floating props (no visible contact %s them, tolerance %d cm) ==" % ("under/above", TOL)]
for x, lab, kind, gap, under, o, e in sorted(rows, key=lambda r: r[0]):
    lines.append("  x %7.0f  y %6.0f  z %6.0f  %-26s %-6s gap %s  (%s)" % (x, o.y, o.z - e.z, lab[:26], kind,
                 "%.0f cm" % gap if gap is not None else "NOTHING", under or "-"))
lines.append("  floating: %d   fixed now: %d" % (len(rows), fixed))
if FIX and fixed:
    unreal.EditorLoadingAndSavingUtils.save_current_level()
open(unreal.Paths.project_saved_dir() + "QA/ground_scan.txt", "w").write("\n".join(lines))
print("\n".join(lines[-1:]))
