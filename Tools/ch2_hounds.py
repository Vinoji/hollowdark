"""Chapter 2, section 2 'The hounds' (x 6000-14000): two robot hounds (AHollowHunter with bHound: reeds don't fool
them, they smell the child close by, but water hides him), hints, reeds that DON'T work on hounds, extra checkpoints.
Rerunnable (tag Ch2Hounds). Run with Lvl_Ruins02 open, after Tools/ch2_greybox.py.

Layout from the greybox: street 6000-8000 | pool 1 8000-9700 | street 9700-11000 | pool 2 11000-12900 |
street 12900-14000. Hound A walks pool 1 + street 2, hound B pool 2 + street 3: they wade right past a child
standing in the water (no scent there), so the pools are the hiding places - let him pass, then slip on behind
him (sneak while he is close: hounds hear walking at 6 m, running at 10 m). Spotted on a street: run for the water."""
import unreal, os

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert W.get_name() == 'Lvl_Ruins02', 'open Lvl_Ruins02 first'
exec(open(os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools",
                       "lf_enemies." + "p" + "y")).read())
TAG = 'Ch2Hounds'
F = 140.0
V = unreal.Vector

for a in EAS.get_all_level_actors():
    if TAG in [str(t) for t in a.tags]:
        EAS.destroy_actor(a)
    elif a.get_actor_label().startswith('Hound_Placeholder') or a.get_actor_label().startswith('Label_HOUND'):
        a.set_actor_hidden_in_game(True)          # greybox markers: the real hounds stand there now
        a.set_is_temporarily_hidden_in_editor(True)


def tag(a, label):
    a.set_actor_label(label)
    a.tags = list(a.tags) + [unreal.Name(TAG)]
    a.set_folder_path('Ch2Hounds')
    return a


AUD = "/Game/Audio/"
LAND_STEPS = [unreal.load_asset(AUD + "S_LandStep")]


def hound(x, pmin, pmax, cmin, cmax, face=-1, label='Hound', **props):
    h = tag(EAS.spawn_actor_from_class(unreal.HollowHunter, V(x, 0, F + 110),
                                       unreal.Rotator(pitch=0, yaw=0 if face > 0 else 180, roll=0)), label)
    for k, v in (("patrol_min_x", pmin), ("patrol_max_x", pmax), ("chase_min_x", cmin), ("chase_max_x", cmax)):
        h.set_editor_property(k, float(v))
    base = dict(hound=True, scent_range=280.0, view_distance=750.0, hear_walk=600.0, hear_run=1000.0,
                patrol_speed=135.0, search_speed=210.0, chase_speed=360.0,   # a little slower than his run: escape is fair
                suspicion_rise=1.2, catch_distance=95.0, pause_time=2.5,
                spot_sound=unreal.load_asset(AUD + "S_Spotted"), step_sounds=LAND_STEPS, step_pitch=0.9,
                respawn_location=V(pmin - 600, 0, F + 100))
    base.update(props)
    for k, v in base.items():
        h.set_editor_property(k, v)
    for c in h.get_components_by_class(unreal.PointLightComponent):
        if isinstance(c, unreal.SpotLightComponent):    # the hound's head lamp: a clear beam shows where he looks
            c.set_intensity(220000.0)
            c.set_editor_property("outer_cone_angle", 13.0)
            c.set_editor_property("inner_cone_angle", 4.0)
            c.set_editor_property("volumetric_scattering_intensity", 14.0)
            c.set_editor_property("attenuation_radius", 1100.0)
        else:
            c.set_intensity(25.0)
    robotize(h, "Hound")
    return h


def hint(x, text, show=6.0):
    h = tag(EAS.spawn_actor_from_class(unreal.HollowHint, V(x, 0, 300)), 'Hint_%d' % x)
    h.set_editor_property("trigger_x", float(x))
    h.set_editor_property("message", unreal.Text(text))
    h.set_editor_property("show_time", show)
    return h


def checkpoint(x, z):
    return tag(EAS.spawn_actor_from_class(unreal.HollowCheckpoint, V(x, 0, z)), 'Checkpoint_%d' % x)


# hound A on the street between the pools, hound B on the last street before the drones
hound(10400, 8500, 10850, 7950, 10950, face=-1, label='Hound_A')
hound(13450, 12000, 13850, 11000, 13950, face=-1, label='Hound_B', pause_time=1.8)

# reeds that don't help: a hiding place a hound walks straight through
reeds = unreal.load_asset('/Game/Forest/Meshes/SM_LP_Reeds')
spot = tag(EAS.spawn_actor_from_class(unreal.HollowHideSpot, V(10150, 0, F + 60)), 'HideSpot_Hounds')
spot.set_editor_property('half_width', 90.0)
for dx, dy, sc in ((-70, -90, 1.9), (0, -115, 2.3), (65, -95, 2.0), (-40, 80, 1.4), (50, 100, 1.6)):
    a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, V(10150 + dx, dy, F - 15))
    a.static_mesh_component.set_static_mesh(reeds)
    a.set_actor_scale3d(V(sc, sc, sc))
    a.static_mesh_component.set_collision_profile_name('NoCollision')
    tag(a, 'Reeds_Hounds')

hint(6250, "Robot hounds hunt by sound and smell.\nSneak past them - or get into the water: it hides your scent.", 7.0)
hint(8100, "Stand still in the water. Let the hound walk past you.", 6.0)
hint(10000, "Reeds won't hide you from a hound.", 4.0)
hint(12300, "Spotted? Run for the water.", 4.0)

# restart in the pools, not back at the section start
checkpoint(9000, 60)
checkpoint(12000, 60)

print('CH2 HOUNDS', len([a for a in EAS.get_all_level_actors() if TAG in [str(t) for t in a.tags]]),
      'saved', LES.save_current_level())
