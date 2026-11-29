"""Kid locomotion blendspace (BS_Idle_Walk_Run, used by ABP_Manny_SideScroller): retimed for the child's size.
The mannequin clips cover walk 300 / jog 600 cm/s at full size = 156 / 312 cm/s at KidScale 0.52. The kid tops out
at 380 cm/s, so the jog sits at 380 played 1.22x: at full speed he runs (arms pumping) instead of a stiff walk."""
import unreal
bs = unreal.load_asset("/Game/Characters/Mannequins/Anims/Unarmed/BS_Idle_Walk_Run")
WALK_Y, JOG_Y, JOG_RATE = 156.0, 380.0, 1.22
samples = []
for s in bs.get_editor_property("sample_data"):
    v = s.get_editor_property("sample_value")
    if v.y > 0.0:
        jog = v.y > 450.0 or "Jog" in s.get_editor_property("animation").get_name()
        s.set_editor_property("sample_value", unreal.Vector(v.x, JOG_Y if jog else WALK_Y, v.z))
        s.set_editor_property("rate_scale", JOG_RATE if jog else 1.0)
    samples.append(s)
bs.set_editor_property("sample_data", samples)
p = list(bs.get_editor_property("blend_parameters"))
p[1].set_editor_property("max", 400.0)
bs.set_editor_property("blend_parameters", p)
unreal.EditorAssetLibrary.save_loaded_asset(bs)
print("KID_LOCO", sorted({(round(s.get_editor_property("sample_value").y), s.get_editor_property("rate_scale")) for s in bs.get_editor_property("sample_data")}))
