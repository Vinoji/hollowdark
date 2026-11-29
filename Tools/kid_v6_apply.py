"""Boy v6 (critique pass, 2026-11-19): smaller head (-13 %), connected layered hair locks (smooth shaded), softer eyes,
smooth 12-sided outfit with rounder shoulders, bigger hands and no small grey patch / pocket / zip pieces, a darker
closer palette (a shadow, not a robot), thinner rim, softer uneven scarf (the C++ adds a breeze: ScarfBreeze).
Blender first: blender_kid.py, blender_kid_outfit_v3.py, blender_kid_scarf_rig.py. v5 files: Saved/KidProps/v6_backup.
Run in the editor: Tools/ue_run.py Tools/kid_v6_apply.py"""
import os
import unreal

A = unreal.EditorAssetLibrary
M = unreal.MaterialEditingLibrary
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
exec(open(os.path.join(ROOT, "Tools", "kid_outfit_import.py"), encoding="utf-8").read())
exec(open(os.path.join(ROOT, "Tools", "kid_eyes.py"), encoding="utf-8").read())   # head + hair + scarf rig + rim + eyes

MATS = "/Game/Kid/Materials/"
PAL = {"MI_KidO_Jacket": (0.018, 0.022, 0.031), "MI_KidO_Trim": (0.03, 0.035, 0.046), "MI_KidO_Pants": (0.011, 0.013, 0.019),
       "MI_KidO_Boot": (0.05, 0.03, 0.018), "MI_KidO_Bag": (0.2, 0.105, 0.05), "MI_KidO_Skin": (0.0033, 0.004, 0.0065),
       "MI_KidO_Sole": (0.006, 0.0055, 0.005)}
for n, c in PAL.items():
    mi = unreal.load_asset(MATS + n)
    M.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(c[0], c[1], c[2], 1))
    A.save_loaded_asset(mi)
# the bag (and its flap, on the boot colour) catch a warm leather edge light: it reads as a bag even backlit
for n, rim in (("MI_KidO_Bag", 0.7), ("MI_KidO_Boot", 0.35)):
    mi = unreal.load_asset(MATS + n)
    M.set_material_instance_vector_parameter_value(mi, "RimColor", unreal.LinearColor(0.55, 0.32, 0.15, 1))
    M.set_material_instance_scalar_parameter_value(mi, "Rim", rim)
    A.save_loaded_asset(mi)
eyes = unreal.load_asset(MATS + "MI_Kid_Eyes")
M.set_material_instance_scalar_parameter_value(eyes, "Strength", 4.5)         # was 10: mysterious, not a torch
M.set_material_instance_vector_parameter_value(eyes, "Color", unreal.LinearColor(0.84, 0.93, 1.0, 1))
A.save_loaded_asset(eyes)

bp = unreal.load_asset("/Game/Variant_SideScrolling/Blueprints/BP_SideScrollingCharacter")
cdo = unreal.get_default_object(bp.generated_class())
ho = cdo.get_editor_property("head_offset")
HEAD_SCALE = 1.47                                     # v5 was 1.769; v6 1.54; v8 -5 %
cdo.set_editor_property("head_offset", unreal.Transform(ho.translation, ho.rotation.rotator(), unreal.Vector(HEAD_SCALE, HEAD_SCALE, HEAD_SCALE)))
# the standing idle: no more A_MX_NervousIdle (hands clutched at the chest after 1.5 s still) - MM_Idle (arms down,
# loose fists, breathing, from kid_body_language.py) keeps playing. To bring it back: /Game/Kid/Anims/A_MX_NervousIdle
cdo.set_editor_property("idle_anim", None)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
A.save_loaded_asset(bp)
print("KID_V6_DONE head", cdo.get_editor_property("head_offset").scale3d, "breeze", cdo.get_editor_property("scarf_breeze"))
