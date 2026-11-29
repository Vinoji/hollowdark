"""Chapter 2 ambience: wind over the drowned town and the night everywhere, water rushing near the pools and the
basin, a deep hum near the Guardian. Rerunnable (tag Ch2Sound)."""
import unreal
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert W.get_name() == 'Lvl_Ruins02', 'open Lvl_Ruins02 first'
TAG = 'Ch2Sound'
V = unreal.Vector
for a in EAS.get_all_level_actors():
    if TAG in [str(t) for t in a.tags]:
        EAS.destroy_actor(a)


def ambient(name, loc, volume, label, falloff=None, pitch=1.0):
    a = EAS.spawn_actor_from_class(unreal.AmbientSound, V(*loc))
    a.set_actor_label(label)
    a.tags = [unreal.Name(TAG)]
    a.set_folder_path('Ch2Sound')
    c = a.get_component_by_class(unreal.AudioComponent)
    c.set_sound(unreal.load_asset('/Game/Audio/' + name))
    c.set_editor_property('volume_multiplier', volume)
    c.set_editor_property('pitch_multiplier', pitch)
    if falloff:
        c.set_editor_property('allow_spatialization', True)
        c.set_editor_property('override_attenuation', True)
        att = c.get_editor_property('attenuation_overrides')
        att.set_editor_property('attenuation_shape_extents', V(falloff[0], 0, 0))
        att.set_editor_property('falloff_distance', falloff[1])
        c.set_editor_property('attenuation_overrides', att)
    else:
        c.set_editor_property('allow_spatialization', False)
    return a


ambient('S_Wind', (20000, 0, 600), 0.32, 'Amb_Wind')
ambient('S_Night', (20000, 0, 300), 0.22, 'Amb_Night')
ambient('S_Waterfall', (8800, -600, 0), 0.25, 'Amb_Pool1', (700, 1600), 0.8)
ambient('S_Waterfall', (11950, -600, 0), 0.25, 'Amb_Pool2', (700, 1600), 0.8)
ambient('S_Waterfall', (24900, -900, -200), 0.18, 'Amb_Basin', (900, 1800), 0.7)
ambient('S_Wind', (34000, 0, 900), 0.3, 'Amb_RoofWind', (3500, 2500), 1.15)    # stronger up on the chase roofs
ambient('S_Hum', (42700, -2400, -300), 0.5, 'Amb_Guardian', (800, 3500), 0.5)
print('CH2 SOUND saved', LES.save_current_level())
