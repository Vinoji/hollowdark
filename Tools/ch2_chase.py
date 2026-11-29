"""Chapter 2, section 5 'The chase' (x 30000-38000): the hounds burst out behind him on the rooftops and the bridge
breaks behind him (AHollowChase). Rerunnable (tag Ch2Chase); run with Lvl_Ruins02 open after Tools/ch2_greybox.py."""
import unreal

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert W.get_name() == 'Lvl_Ruins02', 'open Lvl_Ruins02 first'
TAG = 'Ch2Chase'
F = 140.0
V = unreal.Vector
AUD = '/Game/Audio/'
R = '/Game/LostForest/Characters/Hound/'

for a in EAS.get_all_level_actors():
    if TAG in [str(t) for t in a.tags]:
        EAS.destroy_actor(a)
    else:
        lab = a.get_actor_label()
        if lab.startswith('ChaseHound_Placeholder') or lab == 'Bridge_Placeholder' or 'BREAKING_BRIDGE' in lab:
            a.set_actor_hidden_in_game(True)        # the real hounds and planks replace them in game
            a.set_actor_enable_collision(False)


def tag(a, label):
    a.set_actor_label(label)
    a.tags = list(a.tags) + [unreal.Name(TAG)]
    a.set_folder_path('Ch2Chase')
    return a


c = tag(EAS.spawn_actor_from_class(unreal.HollowChase, V(30500, 0, F)), 'Chase')
skm = unreal.load_asset(R + 'SK_LF_Hound')
body = unreal.load_asset('/Game/Kid/Materials/MI_Kid_Body')
for n in ('hound_a', 'hound_b'):
    m = c.get_editor_property(n)
    m.set_skinned_asset_and_update(skm) if hasattr(m, 'set_skinned_asset_and_update') else m.set_skeletal_mesh(skm)
    for i in range(m.get_num_materials()):
        m.set_material(i, body)
    glow = unreal.load_asset('/Game/Forest/Materials/MI_Glow_Search')
    for i, s in enumerate(m.get_material_slot_names()):
        if str(s).startswith('Glow'):
            m.set_material(i, glow)
snd = lambda n: unreal.load_asset(AUD + n)
for k, v in (('run_anim', unreal.load_asset(R + 'A_Hound_Run')), ('bite_anim', unreal.load_asset(R + 'A_Hound_Bite')),
             ('snarl_anim', unreal.load_asset(R + 'A_Hound_Snarl')), ('run_anim_speed', 260.0),
             ('bark_sounds', [snd('S_DogBark1'), snd('S_DogBark2'), snd('S_DogBark3')]), ('bite_sound', snd('S_DogBite')),
             ('crack_sound', snd('S_LandThud')), ('fall_sound', snd('S_Scrape')),
             ('trigger_x', 30500.0), ('path_min_x', 29000.0), ('ease_gap', 330.0),
             ('bridge_min_x', 36000.0), ('bridge_max_x', 37300.0), ('bridge_top_z', F), ('plank_count', 13),
             ('plank_mesh', unreal.load_asset('/Engine/BasicShapes/Cube')),
             ('plank_material', unreal.load_asset('/Game/Ruins/Grey/M_Grey_Prop')),
             ('fallback', V(30200, 0, F + 100))):
    c.set_editor_property(k, v)

h = tag(EAS.spawn_actor_from_class(unreal.HollowHint, V(30550, 0, 300)), 'Hint_Chase')
h.set_editor_property('trigger_x', 30550.0)
h.set_editor_property('message', unreal.Text("RUN!"))
h.set_editor_property('show_time', 2.5)
# a little wider view so the hounds behind him are in the picture
z = tag(EAS.spawn_actor_from_class(unreal.HollowCameraZone, V(34000, 0, 0)), 'CameraZone_Chase')
for k, v in (('min_x', 30300.0), ('max_x', 37800.0), ('zoom', 1050.0), ('z_offset', 60.0), ('blend_time', 0.8)):
    z.set_editor_property(k, v)
print('CH2 CHASE', len([a for a in EAS.get_all_level_actors() if TAG in [str(t) for t in a.tags]]), 'saved', LES.save_current_level())
