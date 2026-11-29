"""Chapter 1 QA pass (run in the editor with Lvl_Forest01): writes Saved/QA/qa_report.txt + shots in Saved/QA.
 1. static audit: everything solid to the child near the path line that the player cannot see (hidden actors, hidden
    components, flat picture cards), and picture cards that still have collision
 2. PIE walk: the child is put down every 250 cm from start to the lab, falls/settles, and we log where he ends:
    holes (falls below the water floor), standing far above the visible ground (invisible floors), stuck in geometry
    (pushed away from the path line), plus the frame time at each place
 3. every hiding spot: standing still inside must hide him, 350 cm outside must not
 4. a visual sweep shot every 2500 cm
 5. warnings/errors the game printed during the run
Hunters and searchlights are switched off for 2-4 (this is a world check, not a stealth balance check)."""
import os
import time
import unreal

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
SAVED = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir())
OUT = SAVED + "QA/"
SHOTS = SAVED + "Screenshots/WindowsEditor/"
os.makedirs(OUT, exist_ok=True)
LOG = SAVED + "Logs/Hollowlight.log"
X0, X1, STEP = -3000, 44800, 250
REPORT = []


def rep(s):
    REPORT.append(s)


# ------------------------------------------------------------------ 1. static audit (editor world)
rep("== 1. INVISIBLE SOLID THINGS ON THE PATH (|y| < 120) ==")
cards_solid = 0
invis = []
for a in EAS.get_all_level_actors():
    for c in a.get_components_by_class(unreal.PrimitiveComponent):
        if c.get_collision_enabled() in (unreal.CollisionEnabled.NO_COLLISION, unreal.CollisionEnabled.QUERY_ONLY) and \
                c.get_collision_enabled() != unreal.CollisionEnabled.QUERY_ONLY:
            continue
        if c.get_collision_enabled() == unreal.CollisionEnabled.NO_COLLISION:
            continue
        if c.get_collision_response_to_channel(unreal.CollisionChannel.ECC_PAWN) != unreal.CollisionResponseType.ECR_BLOCK:
            continue
        if c.get_collision_enabled() == unreal.CollisionEnabled.QUERY_ONLY:
            continue
        mesh = c.static_mesh if isinstance(c, unreal.StaticMeshComponent) else None
        is_card = mesh is not None and mesh.get_name() == "Plane"
        tags = [str(t) for t in a.tags]
        if is_card and any(t in tags for t in ("HideGrass", "SetDress", "DepthLayers")):
            cards_solid += 1
            continue
        o, e, _r = unreal.SystemLibrary.get_component_bounds(c)
        if o.y - e.y > 120 or o.y + e.y < -120 or o.x + e.x < X0 or o.x - e.x > X1:
            continue
        hidden = a.get_editor_property("hidden") or not c.is_visible() or c.get_editor_property("hidden_in_game")
        if hidden or is_card:
            invis.append((o.x, "  %-26s %-14s x %6.0f..%6.0f  z %5.0f..%5.0f  %s" % (str(a.get_actor_label())[:26], (mesh.get_name() if mesh else c.get_class().get_name())[:14], o.x - e.x, o.x + e.x, o.z - e.z, o.z + e.z, "CARD" if is_card else "hidden")))
for _, r in sorted(invis):
    rep(r)
rep("  picture cards that are still solid: %d (should be 0)" % cards_solid)

# expected visible walking surface per x: highest *visible* thing the line y=0 hits below the previous surface + 300
def trace_down(world, x, z_from, z_to, visible_only):
    hits = unreal.SystemLibrary.line_trace_multi_for_objects(
        world, unreal.Vector(x, 0, z_from), unreal.Vector(x, 0, z_to),
        [unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY1, unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY2], False, [],
        unreal.DrawDebugTrace.NONE, True)
    res = []
    for h in hits or []:
        t = h.to_tuple()
        comp, actor, loc = None, None, None
        for v in t:
            if isinstance(v, unreal.PrimitiveComponent) and comp is None:
                comp = v
            if isinstance(v, unreal.Actor) and actor is None:
                actor = v
        loc = t[4] if len(t) > 4 and isinstance(t[4], unreal.Vector) else t[5]
        if comp is None:
            continue
        vis = comp.is_visible() and not comp.get_editor_property("hidden_in_game") and not actor.get_editor_property("hidden")
        if any(str(t) in ("HideGrass", "SetDress", "DepthLayers") for t in actor.tags):
            continue                                  # picture cards are not ground
        res.append((loc.z, str(actor.get_actor_label()), vis))
    return res


EW = unreal.EditorLevelLibrary.get_editor_world()
VIS_TOP = {}
for x in range(X0, X1 + 1, STEP):
    zs = [z for z, lab, v in trace_down(EW, x, 1150 if x < 37350 else 600, -400, True) if v and "Water" not in lab]
    VIS_TOP[x] = max(zs) if zs else None

# ------------------------------------------------------------------ 2-5 in PIE
LES.load_level("/Game/Forest/Lvl_Forest01") if "Forest01" not in EW.get_name() else None
unreal.SystemLibrary.execute_console_command(None, "t.IdleWhenNotForeground 0")
log_start = os.path.getsize(LOG) if os.path.exists(LOG) else 0
XS = list(range(X0 + 2000, X1 + 1, STEP))
SPOTS = [(s.get_actor_location(), s.get_editor_property("half_width")) for s in EAS.get_all_level_actors() if isinstance(s, unreal.HollowHideSpot)]
SWEEP = [x for x in XS if x % 2500 == 0]


def run():
    st = {'t': time.monotonic(), 'phase': 'start', 'i': 0, 'walk': [], 'hide': [], 'dts': [], 'shot': 0}

    def tick(dt):
        e = time.monotonic() - st['t']
        w = unreal.EditorLevelLibrary.get_game_world()
        if not w:
            return
        kid = unreal.GameplayStatics.get_player_pawn(w, 0)
        if kid:
            st['dts'].append(unreal.GameplayStatics.get_world_delta_seconds(w))
        ph = st['phase']
        if ph == 'start' and e > 4:
            m = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.HollowMenu)
            if m:
                m[0].set_editor_property("play_intro", False)
                m[0].start_game()
            for cls in (unreal.HollowHunter, unreal.HollowSearchlight):
                for h in unreal.GameplayStatics.get_all_actors_of_class(w, cls):
                    h.set_actor_tick_enabled(False)
            st['phase'] = 'walk_place'; st['tp'] = e + 2; st['z'] = 300.0
        # ---- walk
        elif ph == 'walk_place' and e > st['tp']:
            if st['i'] >= len(XS):
                st['phase'] = 'hide_place'; st['i'] = 0; st['tp'] = e + 0.5; return
            x = XS[st['i']]
            vt = VIS_TOP.get(x)
            z = (vt + 130) if vt is not None else st['z'] + 100
            kid.set_actor_location(unreal.Vector(x, 0, z), False, True)
            kid.set_actor_rotation(unreal.Rotator(0, 0, 0), True)
            st['dts'] = []
            st['g'] = unreal.GameplayStatics.get_time_seconds(w); st['phase'] = 'walk_wait'
        elif ph == 'walk_wait' and unreal.GameplayStatics.get_time_seconds(w) - st['g'] > 2.5:
            x = XS[st['i']]
            l = kid.get_actor_location()
            mv = kid.get_component_by_class(unreal.CharacterMovementComponent)
            ground = mv.is_moving_on_ground()
            swim = mv.is_swimming() if hasattr(mv, "is_swimming") else False
            falling = mv.is_falling()
            dt = sum(st['dts']) / max(1, len(st['dts']))
            fl = mv.current_floor if hasattr(mv, "current_floor") else None
            under = trace_down(w, l.x, l.z, l.z - 400, False)
            st['walk'].append((x, l.x, l.y, l.z, ground, falling, swim, VIS_TOP.get(x), dt, under[0][1] if under else "-", str(mv.movement_mode)))
            st['z'] = l.z
            if x in SWEEP:
                unreal.AutomationLibrary.take_high_res_screenshot(1280, 720, "qa_%d.png" % x)
                st['phase'] = 'shot_wait'; st['ts'] = e; return
            st['i'] += 1; st['phase'] = 'walk_place'; st['tp'] = e + 0.05
        elif ph == 'shot_wait' and (os.path.exists(SHOTS + "qa_%d.png" % XS[st['i']]) or e - st['ts'] > 20):
            st['i'] += 1; st['phase'] = 'walk_place'; st['tp'] = e + 0.3
        # ---- hide spots
        elif ph == 'hide_place' and e > st['tp']:
            if st['i'] >= 2 * len(SPOTS):
                LES.editor_request_end_play(); unreal.unregister_slate_post_tick_callback(st['h'])
                report(st); return
            loc, half = SPOTS[st['i'] // 2]
            off = 0 if st['i'] % 2 == 0 else half + 350
            kid.set_actor_location(unreal.Vector(loc.x + off, 0, loc.z + 60), False, True)
            st['g'] = unreal.GameplayStatics.get_time_seconds(w); st['phase'] = 'hide_wait'
        elif ph == 'hide_wait' and unreal.GameplayStatics.get_time_seconds(w) - st['g'] > 1.2:
            loc, half = SPOTS[st['i'] // 2]
            l = kid.get_actor_location()
            st['hide'].append((loc.x, st['i'] % 2 == 0, kid.is_hidden_from_enemies(), l.x, l.z, kid.get_component_by_class(unreal.CharacterMovementComponent).is_moving_on_ground()))
            st['i'] += 1; st['phase'] = 'hide_place'; st['tp'] = e + 0.05

    st['h'] = unreal.register_slate_post_tick_callback(tick)
    LES.editor_request_begin_play()


def report(st):
    rep("")
    rep("== 2. WALK TEST (child put down every %d cm) ==" % STEP)
    bad = 0
    worst = []
    for x, lx, ly, lz, ground, falling, swim, vt, dt, under, mode in st['walk']:
        feet = lz - 90
        issues = []
        if lz < -350:
            issues.append("FELL THROUGH / HOLE")
        if falling:
            issues.append("still falling")
        if abs(ly) > 40:
            issues.append("pushed off the path line (y %.0f)" % ly)
        if abs(lx - x) > 150:
            issues.append("pushed sideways %.0f cm" % (lx - x))
        if vt is not None and ground and feet > vt + 45:
            issues.append("STANDING %.0f cm ABOVE VISIBLE GROUND (invisible floor?)" % (feet - vt))
        worst.append((dt, x))
        if issues:
            bad += 1
            rep("  x %6d  feet z %6.0f  visible ground %s  under him: %s  mode %s -> %s" % (x, feet, "%.0f" % vt if vt is not None else "none", under, mode, "; ".join(issues)))
    rep("  places checked: %d, with a problem: %d" % (len(st['walk']), bad))
    rep("")
    rep("== 3. FRAME TIME (editor PIE, 1600x900-ish window) ==")
    worst.sort(reverse=True)
    allv = [d for d, _ in worst]
    if allv:
        rep("  average %.1f ms (%.0f fps), worst places:" % (1000 * sum(allv) / len(allv), len(allv) / max(1e-6, sum(allv))))
        for d, x in worst[:6]:
            rep("    x %6d  %.1f ms (%.0f fps)" % (x, d * 1000, 1 / max(d, 1e-6)))
    rep("")
    rep("== 4. HIDING SPOTS (inside + standing still must hide; 350 cm outside must not) ==")
    fails = 0
    for sx, inside, hidden, lx, lz, gnd in st['hide']:
        ok = hidden == inside
        if not inside and any(abs(lx - l2.x) < h2 for l2, h2 in SPOTS):
            ok = True                                # the outside test point is inside the next spot
        if not ok:
            fails += 1
            rep("  spot x %6.0f  %s  hidden=%s  (child at x %.0f z %.0f, on ground %s)  -> FAIL" % (sx, "inside " if inside else "outside", hidden, lx, lz, gnd))
    rep("  spots: %d, failures: %d" % (len(SPOTS), fails))
    rep("")
    rep("== 5. GAME LOG during the run ==")
    try:
        with open(LOG, "r", encoding="utf-8", errors="ignore") as f:
            f.seek(log_start)
            lines = f.read().splitlines()
        keep = {}
        for ln in lines:
            if ("Error" in ln or "Warning" in ln) and "TOUR" not in ln and "LogPython" not in ln:
                k = ln.split("]", 2)[-1].strip()[:150]
                keep[k] = keep.get(k, 0) + 1
        for k, n in sorted(keep.items(), key=lambda kv: -kv[1])[:40]:
            rep("  %4dx %s" % (n, k))
        rep("  distinct warnings/errors: %d" % len(keep))
    except Exception as ex:
        rep("  could not read log: %s" % ex)
    with open(OUT + "qa_report.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(REPORT))
    unreal.log_warning("QA_DONE")


run()
print("QA_STARTED", len(XS), "positions", len(SPOTS), "spots")
