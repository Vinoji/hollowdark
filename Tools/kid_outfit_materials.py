"""Put the boy's palette on SKM_Kid_Outfit's slots (instances made by kid_outfit_import.py / kid_v2_apply.py).
Run in the editor: Tools/ue_run.py Tools/kid_outfit_materials.py"""
import unreal

MATS = "/Game/Kid/Materials/"
PAL = {"Jacket": "MI_KidO_Jacket", "Trim": "MI_KidO_Trim", "Pants": "MI_KidO_Pants", "Skin": "MI_KidO_Skin",
       "Boot": "MI_KidO_Boot", "Sole": "MI_KidO_Sole", "Accent": "MI_KidO_Accent", "Bag": "MI_KidO_Bag"}
sk = unreal.load_asset("/Game/Kid/SKM_Kid_Outfit")
new = []
for m in sk.get_editor_property("materials"):
    name = str(m.material_slot_name)
    mi = next((unreal.load_asset(MATS + v) for k, v in PAL.items() if name.startswith(k)), None)
    s = unreal.SkeletalMaterial()
    s.set_editor_property("material_interface", mi)
    s.set_editor_property("material_slot_name", m.material_slot_name)
    new.append(s)
sk.set_editor_property("materials", new)
unreal.EditorAssetLibrary.save_loaded_asset(sk)
print("OUTFIT_MATS", [(str(m.material_slot_name), m.material_interface.get_name() if m.material_interface else None)
                      for m in sk.get_editor_property("materials")])
