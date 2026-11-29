"""Put the hero look on BP_SideScrollingCharacter (properties from ASideScrollingCharacter, offsets from
Saved/kid_offsets.json written by kid_import.py). Run in the editor: Tools/ue_run.py Tools/kid_apply.py"""
import json, os
import unreal
d = json.load(open(os.path.join(unreal.Paths.project_saved_dir(), "kid_offsets.json")))
bp = unreal.load_asset("/Game/Variant_SideScrolling/Blueprints/BP_SideScrollingCharacter")
cdo = unreal.get_default_object(bp.generated_class())
HEAD_SIZE = 0.92  # v3: about 3.4 heads tall on the child body (was 1.6 on the old thin mannequin body)


def xf(o, size=1.0):
    return unreal.Transform(unreal.Vector(*o["loc"]), unreal.Rotator(*o["rot"]), unreal.Vector(*o["scale"]) * size)
cdo.set_editor_property("kid_scale", d["kid_scale"])
cdo.set_editor_property("kid_capsule_radius", 19.0)
cdo.set_editor_property("kid_capsule_half_height", 51.0)
cdo.set_editor_property("body_material", unreal.load_asset("/Game/Kid/Materials/MI_Kid_Body"))
cdo.set_editor_property("head_mesh", unreal.load_asset("/Game/Kid/SM_Kid_Head"))
cdo.set_editor_property("head_socket", d["head"]["socket"])
cdo.set_editor_property("head_offset", xf(d["head"], HEAD_SIZE))
cdo.set_editor_property("scarf_mesh", unreal.load_asset("/Game/Kid/SM_Kid_Scarf"))
cdo.set_editor_property("scarf_socket", d["scarf"]["socket"])
cdo.set_editor_property("scarf_offset", xf(d["scarf"]))
parts = []
for e in d.get("extras", []):
    kp = unreal.KidPart()
    kp.mesh = unreal.load_asset(e["mesh"])
    kp.socket = e["socket"]
    kp.offset = xf(e)
    parts.append(kp)
cdo.set_editor_property("extra_parts", parts)
cdo.set_editor_property("water_surface_z", 0.0)
cdo.set_editor_property("ripple_mesh", unreal.load_asset("/Engine/BasicShapes/Plane"))
cdo.set_editor_property("ripple_material", unreal.load_asset("/Game/Kid/Materials/M_Ripple"))
cdo.set_editor_property("splash_mesh", unreal.load_asset("/Game/Kid/SM_Kid_Splash"))
cdo.set_editor_property("splash_material", unreal.load_asset("/Game/Kid/Materials/M_Splash"))
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
unreal.EditorAssetLibrary.save_loaded_asset(bp)
print("KID_APPLIED", cdo.get_editor_property("head_mesh").get_name(), cdo.get_editor_property("head_offset"))
