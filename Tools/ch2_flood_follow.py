"""Chapter 2 flood basin (x 22500-30500): what lies ON the basin water rises with it when the floodgate fills it
(AHollowFloodgate.FollowWater keeps each actor's height above the water). Run with Lvl_Ruins02 open; Tools/ch2_polish.py
runs it at its end (its lilies and glints are rebuilt every polish run, so the list is rebuilt here too).

  follow: the glowing lilies, their glints, the lamp glints, the foam under the two step falls, the flood planes
  no longer: the ripple rings around the rocks - full, the rocks are under water and the rings floated round nothing"""
import unreal

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
X0, X1 = 22500.0, 30500.0
KEEP = ('Flood_', 'Floating_', 'Sheen_')               # the flood planes, their floating planks, the water sheen
ON_WATER = ('Ch2GlowLily', 'Ch2LilyGlint', 'Ch2LampGlint', 'StepFoam')
for g in EAS.get_all_level_actors():
    if not isinstance(g, unreal.HollowFloodgate):
        continue
    low = g.get_editor_property('low_level')
    follow = [a for a in g.get_editor_property('follow_water') if a and a.get_actor_label().startswith(KEEP)]
    rings = [a for a in g.get_editor_property('follow_water') if a and a.get_actor_label().startswith('Rings_')]
    for a in EAS.get_all_level_actors():
        l = a.get_actor_location()
        if a.get_actor_label().startswith(ON_WATER) and X0 - 150 <= l.x <= X1 + 150 and abs(l.z - low) < 15 and a not in follow:
            a.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
            follow.append(a)
    for r in rings:                                     # stay down with their rocks
        r.set_actor_hidden_in_game(False)
    g.set_editor_property('follow_water', follow)
    print('FLOOD FOLLOW', len(follow), sorted(set(a.get_actor_label() for a in follow)), 'rings dropped', len(rings))
# the basin water stopped at y -450 but the sluice pours at y -430..-520: as the flood rose, the foot of the fall hung
# over the dark gap behind the water. The basin water (and its sheen) reach back to the sluice wall (y -720 .. 250)
for a in EAS.get_all_level_actors():
    if a.get_actor_label() in ('S4_BasinWater', 'Sheen_24600'):
        l, s = a.get_actor_location(), a.get_actor_scale3d()
        o, e = a.get_actor_bounds(False)
        y0, y1 = -720.0, 250.0
        a.set_actor_scale3d(unreal.Vector(s.x, s.y * (y1 - y0) / max(2 * e.y, 1.0), s.z))
        a.set_actor_location(unreal.Vector(l.x, (y0 + y1) / 2 + (l.y - o.y), l.z), False, False)
        o, e = a.get_actor_bounds(False)
        print('BASIN WATER', a.get_actor_label(), 'y', round(o.y - e.y), round(o.y + e.y))
# the water by the dam is dark and mirrors the wall, so the foot of the pour seemed to hang in the air: a ripple ring
# on the surface where it lands, riding on the sluice foam (attached: it rises, pulses and hides with it -
# AHollowFloodgate hides the foam's attached actors with it)
for a in EAS.get_all_level_actors():
    if a.get_actor_label() == 'PourRings':
        EAS.destroy_actor(a)
foam = [a for a in EAS.get_all_level_actors() if a.get_actor_label() == 'Foam_24830']
if foam:
    fo = foam[0]
    fl = fo.get_actor_location()
    r = EAS.spawn_actor_from_object(unreal.load_asset('/Engine/BasicShapes/Plane'), unreal.Vector(fl.x + 60, fl.y + 60, fl.z + 1.0))
    r.static_mesh_component.set_material(0, unreal.load_asset('/Game/Ruins/Materials/MI_RU_ToonRings'))
    r.static_mesh_component.set_collision_profile_name('NoCollision')
    r.static_mesh_component.set_editor_property('cast_shadow', False)
    r.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    r.set_actor_scale3d(unreal.Vector(4.6, 4.6, 1.0))
    r.set_actor_label('PourRings')
    # the churn a little wider, and a flat foam patch spread on the surface round it (the mirror-dark water by the
    # wall needs a bright band where the fall meets it, or the fall looks cut off above it)
    fo.set_actor_scale3d(unreal.Vector(2.2, 1.6, 1.6))
    for a in EAS.get_all_level_actors():
        if a.get_actor_label() == 'PourFoamPatch':
            EAS.destroy_actor(a)
    pp = EAS.spawn_actor_from_object(unreal.load_asset('/Engine/BasicShapes/Plane'), unreal.Vector(fl.x + 70, fl.y + 120, fl.z + 1.5))
    pp.static_mesh_component.set_material(0, unreal.load_asset('/Game/Ruins/Materials/MI_RU_ToonSplash'))
    pp.static_mesh_component.set_collision_profile_name('NoCollision')
    pp.static_mesh_component.set_editor_property('cast_shadow', False)
    pp.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    pp.set_actor_scale3d(unreal.Vector(3.6, 2.2, 1.0))
    pp.set_actor_label('PourFoamPatch')
    pp.attach_to_actor(fo, unreal.Name(), unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD,
                       unreal.AttachmentRule.KEEP_WORLD, False)
    r.attach_to_actor(fo, unreal.Name(), unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD,
                      unreal.AttachmentRule.KEEP_WORLD, False)
    print('POUR RINGS on', fo.get_actor_label())
# the waterline: by the walls the still water mirrors the bricks so well that the surface read as more wall (the pour,
# the lilies and the glints there seemed to hang in the air). A thin foam line where the water meets the back wall and
# the sluice face shows the surface; it rides up with the flood
for a in EAS.get_all_level_actors():
    if a.get_actor_label() == 'WaterLine':
        EAS.destroy_actor(a)
gates = [g for g in EAS.get_all_level_actors() if isinstance(g, unreal.HollowFloodgate)]
if gates:
    g = gates[0]
    low = g.get_editor_property('low_level')
    lines = []
    for x0, x1, y, w in ((23500.0, 24571.0, -700.0, 26.0), (25203.0, 25700.0, -700.0, 26.0), (24571.0, 25203.0, -505.0, 30.0)):
        ln = EAS.spawn_actor_from_object(unreal.load_asset('/Engine/BasicShapes/Plane'), unreal.Vector((x0 + x1) / 2, y, low + 1.2))
        ln.static_mesh_component.set_material(0, unreal.load_asset('/Game/Ruins/Materials/MI_RU_ToonSplash'))
        ln.static_mesh_component.set_collision_profile_name('NoCollision')
        ln.static_mesh_component.set_editor_property('cast_shadow', False)
        ln.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        ln.set_actor_scale3d(unreal.Vector((x1 - x0) / 100.0, w / 100.0, 1.0))
        ln.set_actor_label('WaterLine')
        lines.append(ln)
    g.set_editor_property('follow_water', list(g.get_editor_property('follow_water')) + lines)
    print('WATERLINES', len(lines), 'follow', len(g.get_editor_property('follow_water')))
# and the still water by the wall gets a clearer moving sheen (its own MI: MI_RU_SheenStill elsewhere is unchanged),
# so it reads as a water surface and not as the mirrored wall
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
SB = '/Game/Ruins/Materials/MI_RU_SheenBasin'
if not EAL.does_asset_exist(SB):
    EAL.duplicate_asset('/Game/Ruins/Materials/MI_RU_SheenStill', SB)
sb = unreal.load_asset(SB)
MEL.set_material_instance_scalar_parameter_value(sb, 'Strength', 1.3)
MEL.set_material_instance_scalar_parameter_value(sb, 'Speed', 0.06)
EAL.save_loaded_asset(sb)
for a in EAS.get_all_level_actors():
    if a.get_actor_label() == 'BasinBackSheen':
        EAS.destroy_actor(a)
if gates:
    bs = EAS.spawn_actor_from_object(unreal.load_asset('/Engine/BasicShapes/Plane'), unreal.Vector(24600, -470, low + 0.8))
    bs.static_mesh_component.set_material(0, sb)
    bs.static_mesh_component.set_collision_profile_name('NoCollision')
    bs.static_mesh_component.set_editor_property('cast_shadow', False)
    bs.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    bs.set_actor_scale3d(unreal.Vector(22.0, 5.0, 1.0))
    bs.set_actor_label('BasinBackSheen')
    g.set_editor_property('follow_water', list(g.get_editor_property('follow_water')) + [bs])
    print('BACK SHEEN follow', len(g.get_editor_property('follow_water')))
# the real cause: MI_RU_Water is a near mirror (roughness 0.08), and in the walled basin it showed the walls' bricks
# sharp under the waterline, so the surface read as more wall. The basin water gets its own rougher copy: the wall
# reflection blurs into a sheen and the surface reads as water (the street / front water keep their mirror)
WB = '/Game/Ruins/Materials/MI_RU_WaterBasin'
if not EAL.does_asset_exist(WB):
    EAL.duplicate_asset('/Game/Ruins/Materials/MI_RU_Water', WB)
wb = unreal.load_asset(WB)
MEL.set_material_instance_scalar_parameter_value(wb, 'Roughness', 0.42)
MEL.set_material_instance_scalar_parameter_value(wb, 'Specular', 0.45)
MEL.set_material_instance_vector_parameter_value(wb, 'Color', unreal.LinearColor(0.011, 0.05, 0.075, 1))
EAL.save_loaded_asset(wb)
for a in EAS.get_all_level_actors():
    if a.get_actor_label() == 'S4_BasinWater':
        a.static_mesh_component.set_material(0, wb)
        print('BASIN WATER material', WB)
# THE bug behind "the water rises but it looks like water under the river": the basin's own water (the floodgate's
# Water, S4_BasinWater) was Static, so in game it never moved - only the front flood planes rose, and behind them the
# basin stayed at -230 under the walls. Movable now (and so is everything that follows it)
for g in gates:
    for a in [g.get_editor_property('water')] + list(g.get_editor_property('follow_water')):
        if a and a.root_component.mobility != unreal.ComponentMobility.MOVABLE:
            a.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
            print('MOVABLE', a.get_actor_label())
