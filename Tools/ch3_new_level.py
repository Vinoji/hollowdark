"""Chapter 3 level setup. /Game/Desert/Lvl_Desert03 starts as a copy of chapter 2 (chapter 2 itself is not changed):
the copy keeps only the moonlit sky (dome, clouds, stars, moon, the wish chime), the moon light, fill light, sky light,
fog, post process, the kid's glow, the menu and the player start. Safe to rerun: it never touches actors tagged Ch3*."""
import unreal

SRC = '/Game/Ruins/Lvl_Ruins02'
PATH = '/Game/Desert/Lvl_Desert03'
EAL = unreal.EditorAssetLibrary
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)

if not EAL.does_asset_exist(PATH):
    if not EAL.does_directory_exist('/Game/Desert'):
        EAL.make_directory('/Game/Desert')
    ok = EAL.duplicate_asset(SRC, PATH) is not None
    print('DUPLICATED', ok, 'SAVE', EAL.save_asset(PATH, False))
    unreal.SystemLibrary.collect_garbage()
    raise SystemExit('copied - run this script again to strip the copy')     # loading it in the same call crashed
LES.load_level(PATH)
W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert W.get_name() == 'Lvl_Desert03', W.get_name()

KEEP = ('MoonLight', 'FrontFill', 'SkyLight', 'Fog', 'PostProcess', 'SkyDome', 'SkyStars', 'At_Moon', 'Menu',
        'PlayerStart', 'SkyWishChime', 'KidGlow')
gone = [a for a in EAS.get_all_level_actors()
        if not (a.get_actor_label() in KEEP or a.get_actor_label().startswith('SkyCloud'))
        and not isinstance(a, (unreal.WorldSettings, unreal.Brush))
        and not any(str(t).startswith('Ch3') for t in a.tags)]
print('REMOVE', len(gone))
if gone:
    EAS.destroy_actors(gone)
for a in EAS.get_all_level_actors():
    if isinstance(a, unreal.HollowMenu):
        a.set_editor_property('play_intro', False)
        a.set_editor_property('chapter_title', 'Chapter Three\nThe Silent Sands')
    if isinstance(a, unreal.PlayerStart):
        a.set_actor_location(unreal.Vector(200, 0, 240), False, False)
print('LEFT', sorted(a.get_actor_label() for a in EAS.get_all_level_actors()))
print('SAVED', LES.save_current_level())
