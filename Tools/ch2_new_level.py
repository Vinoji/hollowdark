"""Chapter 2 level setup. /Game/Ruins/Lvl_Ruins02 starts as a saved duplicate of chapter 1 (Saved/ch2_dup.py; chapter 1
itself is not changed). This opens it and removes everything except the night sky, moon light, fog, post process,
menu and player start. Safe to rerun: it never touches actors tagged Ch2 (the greybox)."""
import unreal
PATH = '/Game/Ruins/Lvl_Ruins02'
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
LES.load_level(PATH)
W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert W.get_name() == 'Lvl_Ruins02', W.get_name()
want = ('MoonLight', 'SkyLight', 'Fog', 'PostProcess', 'SkyDome', 'At_Moon', 'Menu', 'PlayerStart')
gone = [a for a in EAS.get_all_level_actors() if a.get_actor_label() not in want
        and not isinstance(a, (unreal.WorldSettings, unreal.Brush))
        and not any(str(t).startswith('Ch2') for t in a.tags)]
print('REMOVE', len(gone))
if gone:
    EAS.destroy_actors(gone)
got = EAS.get_all_level_actors()
print('LEFT', sorted(a.get_actor_label() for a in got if not any(str(t).startswith('Ch2') for t in a.tags)))
for a in got:
    if isinstance(a, unreal.HollowMenu):
        a.set_editor_property('play_intro', False)
        a.set_editor_property('chapter_title', 'Chapter Two\nThe Sunken Ruins')
    if isinstance(a, unreal.PlayerStart):
        a.set_actor_location(unreal.Vector(200, 0, 240), False, False)
print('SAVED', LES.save_current_level())
