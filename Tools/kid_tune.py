"""Kid movement + crate animations on BP_SideScrollingCharacter: a small child walks, he doesn't sprint."""
import unreal
bp = unreal.load_asset("/Game/Variant_SideScrolling/Blueprints/BP_SideScrollingCharacter")
cdo = unreal.get_default_object(bp.generated_class())
cdo.get_editor_property("character_movement").set_editor_property("max_walk_speed", 380.0)
K = "/Game/Kid/Anims/"
def anim(mx, fallback):
    return unreal.load_asset(K + "A_MX_" + mx) or unreal.load_asset(K + fallback)
# Mixamo clips (Tools/mixamo_retarget.py), falling back to the hand-made ones
cdo.set_editor_property("push_anim", anim("Push", "A_Kid_Push"))
cdo.set_editor_property("pull_anim", anim("Pull", "A_Kid_Pull"))
cdo.set_editor_property("hold_anim", unreal.load_asset(K + "A_Kid_Hold"))
cdo.set_editor_property("push_anim_speed", 40.0)     # cm/s each cycle covers at the child's size
cdo.set_editor_property("pull_anim_speed", 30.0)
cdo.set_editor_property("sneak_walk_anim", anim("SneakWalk", "A_Kid_SneakWalk"))
cdo.set_editor_property("sneak_anim_speed", 125.0)
cdo.set_editor_property("sneak_idle_anim", unreal.load_asset(K + "A_Kid_SneakIdle"))
cdo.set_editor_property("idle_anim", unreal.load_asset(K + "A_MX_NervousIdle"))
cdo.set_editor_property("hide_anim", unreal.load_asset(K + "A_MX_Kneel"))
cdo.set_editor_property("climb_anim", unreal.load_asset(K + "A_MX_Climb"))
cdo.set_editor_property("climb_max_height", 115.0)
cdo.set_editor_property("climb_anim_rate", 1.6)       # ~1.5 s climb   # the forest ledges stand ~1 m out of the water floor
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
unreal.EditorAssetLibrary.save_loaded_asset(bp)
print("KID_TUNED", cdo.get_editor_property("character_movement").get_editor_property("max_walk_speed"))
