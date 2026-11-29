"""Chapter 3 ground fit (2026-11-28): every hidden step box the kid stands on must have a visible rock / wreck whose
top is as high as the box top, or he seems to float. For each box below, the tallest visible mesh over it (by label)
is stretched up in Z about its pivot until its top meets the box top. Exec'd at the end of Tools/ch3_puzzles.py;
check with Saved/c3_floatscan.py (no !! lines)."""
import unreal
_EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
PAIRS = (('Wreck_BotHead_Block', 'Wreck_BotHead'), ('Ledge_', 'LedgeRock'), ('Gate_Ledge', 'Gate_LedgeRock'),
         ('Chase_Rubble', 'Chase_RubbleRock'))
_all = _EAS.get_all_level_actors()
for bl, vl in PAIRS:
    vis = [a for a in _all if a.get_actor_label().startswith(vl) and not a.get_actor_label().endswith('_Block')]
    boxes = [a for a in _all if a.get_actor_label().startswith(bl) and a not in vis]
    for b in boxes:
        bo, be = b.get_actor_bounds(False)
        top = bo.z + be.z
        over = []
        for v in vis:
            vo, ve = v.get_actor_bounds(False)
            if abs(vo.x - bo.x) < be.x:          # the rock's centre is over this box (not a neighbour's)
                over.append(v)
        if not over:
            print('FIT no mesh over', b.get_actor_label())
            continue
        for v in over:      # every rock over the box reaches the top (the Gate ledge is three rocks)
            vo, ve = v.get_actor_bounds(False)
            vt = vo.z + ve.z
            if vt >= top - 6:
                continue
            p = v.get_actor_location().z
            k = (top - 2 - p) / max(vt - p, 1.0)
            s = v.get_actor_scale3d()
            v.set_actor_scale3d(unreal.Vector(s.x, s.y, s.z * k))
            print('FIT %-18s over %-20s top %4d -> %4d (z x%.2f)' % (v.get_actor_label(), b.get_actor_label(), vt, top - 2, k))
