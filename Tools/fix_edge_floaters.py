"""Things whose CENTRE hangs over air / water although a corner touches the bank (they float in the camera view).
Each one is moved toward the path (y -> 0) until its centre is over the visible bank and set down on it; grass and reeds
with no bank near enough go into the shallow water instead; things over a bank/floor below them are dropped onto it.
Tagged EdgeFix. Run in the editor: Tools/ue_run.py Tools/fix_edge_floaters.py"""
import unreal
exec(open(r"C:/vinoji/Unreal/Hollowlight/Tools/qa_ground_scan.py", encoding="utf-8").read().split("rows, fixed = [], 0")[0])
LEAVE = ("FL_Wall", "FL_Press", "FL_MachineVent", "FL_Conveyor", "FL_Sign", "Lantern", "ShadowLightPost", "At_Bough",
         "FL_PillarFront", "FL_GatePillar", "Env_StreetLamp")
SOFT = ("Grass", "Reeds", "Spikes", "Fern", "Blades")


def underside(a, c, o, e, x, y):
    bot = o.z - e.z
    hs = SL.line_trace_multi_for_objects(EW, unreal.Vector(x, y, bot - 5), unreal.Vector(x, y, o.z + e.z + 5), OBJ, True, [], unreal.DrawDebugTrace.NONE, True)
    for h in hs or []:
        t = h.to_tuple()
        if next((v for v in t if isinstance(v, unreal.PrimitiveComponent)), None) == c:
            return (t[4] if isinstance(t[4], unreal.Vector) else t[5]).z
    return bot


log = []
try:
    for a in actors:
        lab = a.get_actor_label(); c = a.static_mesh_component
        if c not in VIS or any(s in lab for s in SKIP + HANG + WALL + TREES) or any(str(g) in SKIP_TAGS for g in a.tags): continue
        if "SetDress" in [str(g) for g in a.tags] or any(lab.startswith(s) for s in LEAVE): continue
        o, e = a.get_actor_bounds(False)
        bot = o.z - e.z
        if e.x > 600 or e.y > 600 or e.z < 8 or bot < 8 or "Bank" in lab or "Water" in lab: continue
        u = underside(a, c, o, e, o.x, o.y)
        z, l = first_vis(unreal.Vector(o.x, o.y, u + 60), unreal.Vector(o.x, o.y, u - 800), a)
        g = 999 if z is None else u - z
        if g <= 25:
            continue
        drop_bot = u - bot                      # how far the underside at the centre is above the bounds bottom
        if l and l != "Water" and g < 160:
            a.set_actor_location(a.get_actor_location() - unreal.Vector(0, 0, g - 2), False, False)
            log.append("drop %-20s x %6d by %d (onto %s)" % (lab, o.x, g - 2, l))
        else:
            moved = False
            sgn = -1 if o.y > 0 else 1
            for d in range(15, 241, 15):
                y2 = o.y + sgn * d
                z2, l2 = first_vis(unreal.Vector(o.x, y2, bot + 40), unreal.Vector(o.x, y2, bot - 300), a)
                if z2 is not None and l2 != "Water" and z2 > bot - 60:
                    p = a.get_actor_location()
                    a.set_actor_location(unreal.Vector(p.x, p.y + sgn * d, p.z - (bot - z2) - 2), False, False)
                    log.append("move %-20s x %6d y %5d -> %5d, down %d (onto %s)" % (lab, o.x, o.y, y2, bot - z2 + 2, l2))
                    moved = True
                    break
            if not moved and any(s in lab for s in SOFT):
                a.set_actor_location(a.get_actor_location() - unreal.Vector(0, 0, bot + 6), False, False)
                log.append("water %-19s x %6d (into the shallows)" % (lab, o.x))
                moved = True
            if not moved and "Rock" in lab and g < 80:
                a.set_actor_location(a.get_actor_location() - unreal.Vector(0, 0, g + 12), False, False)
                log.append("sink %-20s x %6d by %d" % (lab, o.x, g + 12)); moved = True
            if not moved:
                log.append("LEFT %-20s x %6d y %5d gap %d" % (lab, o.x, o.y, g))
                continue
        a.tags = list(a.tags) + ["EdgeFix"]
finally:
    for c, ce, ot in restore: c.set_collision_enabled(ce)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
for s in log: print("EF", s)
print("EF total", len(log))
