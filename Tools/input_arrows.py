"""Kid controls: arrows work the same as WASD (Left/Right = A/D move, Down = S drop, Up and W = jump like Space).
Copies the existing A / D / S / Space mappings (with their modifiers) in IMC_SideScroller; safe to re-run."""
import unreal
imc = unreal.load_asset("/Game/Variant_SideScrolling/Input/IMC_SideScroller")
dk = imc.get_editor_property("default_key_mappings")
ms = list(dk.get_editor_property("mappings"))
have = {(m.action.get_name(), str(m.key.get_editor_property("key_name"))) for m in ms if m.action}
src = {str(m.key.get_editor_property("key_name")): m for m in ms}
for new, like in (("Right", "D"), ("Left", "A"), ("Down", "S"), ("Up", "SpaceBar"), ("W", "SpaceBar")):
    m0 = src[like]
    if (m0.action.get_name(), new) in have:
        continue
    m = unreal.EnhancedActionKeyMapping()
    m.set_editor_property("action", m0.action)
    k = unreal.Key()
    k.set_editor_property("key_name", new)
    m.set_editor_property("key", k)
    m.set_editor_property("modifiers", list(m0.modifiers))
    m.set_editor_property("triggers", list(m0.triggers))
    ms.append(m)
    print("MAPPED", new, "like", like, m0.action.get_name())
dk.set_editor_property("mappings", ms)
imc.set_editor_property("default_key_mappings", dk)
unreal.EditorAssetLibrary.save_loaded_asset(imc)
print("IMC", [(m.action.get_name(), str(m.key.get_editor_property("key_name"))) for m in imc.get_editor_property("default_key_mappings").get_editor_property("mappings")])
