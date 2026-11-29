"""Chapter 2 ending: the Guardian - a huge sunken machine below the overlook, half drowned in the mist - and its red
eye that opens in the closing shot (AHollowDemoEnd RevealActor). Rerunnable (tag Ch2End); run after ch2_greybox.py."""
import unreal
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert W.get_name() == 'Lvl_Ruins02', 'open Lvl_Ruins02 first'
TAG = 'Ch2End'
V = unreal.Vector
# the round machine (Tools/blender_sunken_ruins.py guardian): disc centre 8 m up, faces +y; the eye 2.9 m in front of it
GS = 1.25
GX, GY = 42400.0, -2700.0
GZ = -150.0 - 800.0 * GS            # eye centre at z -150: just under the overlook, in the mist
GYAW = 0.0
EYE = (0.0, 290.0 * GS, 800.0 * GS)
for a in EAS.get_all_level_actors():
    if TAG in [str(t) for t in a.tags]:
        EAS.destroy_actor(a)
    elif a.get_actor_label() in ('Guardian_Placeholder', 'Guardian_Eye'):
        a.set_actor_hidden_in_game(True)
        a.set_is_temporarily_hidden_in_editor(True)


def tag(a, label):
    a.set_actor_label(label)
    a.tags = [unreal.Name(TAG)]
    a.set_folder_path('Ch2End')
    return a


g = tag(EAS.spawn_actor_from_object(unreal.load_asset('/Game/Ruins/Kit/SM_RU_Guardian'), V(GX, GY, GZ),
                                    unreal.Rotator(pitch=0, yaw=GYAW, roll=0)), 'Guardian')
g.set_actor_scale3d(V(GS, GS, GS))
g.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
eye = tag(EAS.spawn_actor_from_object(unreal.load_asset('/Game/Ruins/Kit/SM_RU_GuardianEye'), V(GX + EYE[0], GY + EYE[1], GZ + EYE[2])), 'Guardian_EyeGlow')
eye.set_actor_scale3d(V(GS, GS, GS))
for i in range(eye.static_mesh_component.get_num_materials()):
    eye.static_mesh_component.set_material(i, unreal.load_asset('/Game/LostForest/Materials/MI_Glow_Eye'))
eye.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
eye.static_mesh_component.set_editor_property('cast_shadow', False)
lt = tag(EAS.spawn_actor_from_class(unreal.PointLight, V(GX + EYE[0], GY + EYE[1] + 350, GZ + EYE[2])), 'Guardian_EyeLight')
lc = lt.point_light_component
lc.set_intensity(3000.0)
lc.set_light_color(unreal.LinearColor(1.0, 0.08, 0.04, 1))
lc.set_attenuation_radius(1800.0)
lc.set_editor_property('volumetric_scattering_intensity', 0.0)
lc.set_cast_shadows(False)
lt.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
lt.attach_to_actor(eye, '', unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD, False)
for a in EAS.get_all_level_actors():
    if isinstance(a, unreal.HollowDemoEnd):
        a.set_editor_property('reveal_actor', eye)
        a.set_editor_property('reveal_delay', 3.0)
        a.set_editor_property('reveal_time', 2.5)
        a.set_editor_property('reveal_sound', unreal.load_asset('/Game/Audio/S_Hum'))
        a.set_editor_property('chapter_done_text', unreal.Text('End of chapter two.'))
b = g.get_actor_bounds(False)
print('CH2 ENDING guardian top', int(b[0].z + b[1].z), 'saved', LES.save_current_level())
