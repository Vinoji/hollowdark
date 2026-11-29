"""Chapter 2, section 3 'The drones' (x 14000-22000): two search drones (AHollowDrone) glide over the plaza, their
beams swinging ahead and behind; the four roofs (greybox S3_Roof_*, they block Visibility) are the cover - wait in
the shade until the light has passed, then run to the next roof. Rerunnable (tag Ch2Drones); run with Lvl_Ruins02
open after Tools/ch2_greybox.py."""
import unreal

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert W.get_name() == 'Lvl_Ruins02', 'open Lvl_Ruins02 first'
TAG = 'Ch2Drones'
F = 140.0
V = unreal.Vector
R = '/Game/LostForest/Characters/SearchDrone/'

for a in EAS.get_all_level_actors():
    if TAG in [str(t) for t in a.tags]:
        EAS.destroy_actor(a)
    elif a.get_actor_label().startswith('Drone_Placeholder') or a.get_actor_label().startswith('Label_DRONE'):
        a.set_actor_hidden_in_game(True)
        a.set_is_temporarily_hidden_in_editor(True)


def tag(a, label):
    a.set_actor_label(label)
    a.tags = list(a.tags) + [unreal.Name(TAG)]
    a.set_folder_path('Ch2Drones')
    return a


def drone(label, x0, x1, period, phase, z=F + 520):
    d = tag(EAS.spawn_actor_from_class(unreal.HollowDrone, V((x0 + x1) / 2, 0, z)), label)
    body = d.get_editor_property('body')
    skm = unreal.load_asset(R + 'SK_LF_SearchDrone')
    if hasattr(body, 'set_skinned_asset_and_update'):
        body.set_skinned_asset_and_update(skm)
    else:
        body.set_skeletal_mesh(skm)
    body.set_relative_scale3d(V(1.3, 1.3, 1.3))
    black = unreal.load_asset('/Game/Kid/Materials/MI_Kid_Body')
    glow = unreal.load_asset('/Game/Forest/Materials/MI_Glow_Search')
    for i, n in enumerate(body.get_material_slot_names()):
        body.set_material(i, glow if str(n).startswith('Glow') else black)
    for k, v in (('fly_anim', unreal.load_asset(R + 'A_SearchDrone_Fly')), ('fly_min_x', float(x0)), ('fly_max_x', float(x1)),
                 ('fly_z', float(z)), ('fly_period', float(period)), ('fly_phase', float(phase)),
                 ('aim_y', 0.0), ('aim_z', F), ('respawn_location', V(14200, 0, F + 100)),
                 ('beam_cone_material', unreal.load_asset('/Game/Forest/Materials/M_BeamCone')), ('beam_cone_strength', 0.35),
                 ('alarm_sound', unreal.load_asset('/Game/Audio/S_Siren')),
                 ('detect_angle', 13.0), ('suspicion_rise', 3.0), ('beam_swing', 180.0)):
        d.set_editor_property(k, v)
    beam = d.get_component_by_class(unreal.SpotLightComponent)
    beam.set_editor_property('outer_cone_angle', 13.0)    # the light is as wide as what it sees
    beam.set_editor_property('inner_cone_angle', 8.0)
    return d


drone('Drone_A', 14600, 17800, 22.0, 0.0)
drone('Drone_B', 18200, 21600, 24.0, 0.5)

h = tag(EAS.spawn_actor_from_class(unreal.HollowHint, V(14250, 0, 300)), 'Hint_Drones')
h.set_editor_property('trigger_x', 14250.0)
h.set_editor_property('message', unreal.Text("Search drones watch from the sky.\nWait under a roof until the light has passed - then run."))
h.set_editor_property('show_time', 7.0)
# the camera eases out over the plaza so the drones and their beams are in the picture
z = tag(EAS.spawn_actor_from_class(unreal.HollowCameraZone, V(18000, 0, 400)), 'CameraZone_Drones')
for k, v in (('min_x', 14100.0), ('max_x', 22000.0), ('zoom', 1250.0), ('z_offset', 300.0), ('blend_time', 2.0)):
    z.set_editor_property(k, v)
cp = tag(EAS.spawn_actor_from_class(unreal.HollowCheckpoint, V(18400, 0, F + 100)), 'Checkpoint_18400')
print('CH2 DRONES', len([a for a in EAS.get_all_level_actors() if TAG in [str(t) for t in a.tags]]), 'saved', LES.save_current_level())
