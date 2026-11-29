"""Headless sanity check: the side-scrolling Blueprints load with C++ parents from the Hollowlight module, and the level opens."""
import unreal
L = lambda *a: unreal.log_warning('CHECK ' + ' '.join(map(str, a)))
for n in ['BP_SideScrollingCharacter', 'BP_SideScrollingGameMode', 'BP_SideScrollingPlayerController', 'BP_SideScrollingCameraManager']:
    bp = unreal.EditorAssetLibrary.load_asset('/Game/Variant_SideScrolling/Blueprints/' + n)
    L(n, unreal.get_default_object(bp.generated_class()).get_class().get_path_name() + ' cdo_ok' if bp else 'MISSING')
unreal.EditorLoadingAndSavingUtils.load_map('/Game/Variant_SideScrolling/Lvl_SideScrolling')
acts = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
L('level actors', len(acts))
for a in acts:
    c = a.get_class().get_path_name()
    if '/Script/Hollowlight' in c or 'SideScrolling' in c: L('  ', a.get_name(), c)
