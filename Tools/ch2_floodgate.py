"""Chapter 2, section 4 'The floodgate': the wheel on the ledge (AHollowFloodgate), the floating crate in the dry basin
(AHollowPushBox, 90 cm), the drowned door in the far wall. Push the crate to the far wall, turn the wheel, run down and
jump on the crate before the water is deep, ride up to the wall top. Rerunnable (tag Ch2Flood); run with Lvl_Ruins02
open after Tools/ch2_greybox.py (it moves the greybox basin water and door)."""
import unreal

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert W.get_name() == 'Lvl_Ruins02', 'open Lvl_Ruins02 first'
TAG = 'Ch2Flood'
F = 140.0
FLOOR = -260.0
V = unreal.Vector
AUD = '/Game/Audio/'

for a in EAS.get_all_level_actors():
    if TAG in [str(t) for t in a.tags]:
        EAS.destroy_actor(a)
by_label = {a.get_actor_label(): a for a in EAS.get_all_level_actors()}


def tag(a, label):
    a.set_actor_label(label)
    a.tags = list(a.tags) + [unreal.Name(TAG)]
    a.set_folder_path('Ch2Flood')
    return a


# the floating crate: 90 cm (he can jump onto it; a full basin lifts its top to 15 cm under the wall top)
HALF = 45.0
crate = tag(EAS.spawn_actor_from_class(unreal.HollowPushBox, V(24500, 0, FLOOR + HALF)), 'FloatCrate')
mesh = crate.get_component_by_class(unreal.StaticMeshComponent)
mesh.set_static_mesh(unreal.load_asset('/Game/Forest/Meshes/SM_LP_Crate'))
mesh.set_relative_scale3d(V(HALF / 60.0, HALF / 60.0, HALF / 60.0))
crate.get_component_by_class(unreal.AudioComponent).set_sound(unreal.load_asset(AUD + 'S_Scrape'))
crate.set_editor_property('half_size', HALF)
crate.set_editor_property('min_x', 24100.0 + HALF + 10)
crate.set_editor_property('max_x', 25700.0 - HALF - 2)

gate = tag(EAS.spawn_actor_from_class(unreal.HollowFloodgate, V(23250, 0, F)), 'Floodgate')
gate.get_editor_property('wheel').set_static_mesh(unreal.load_asset('/Engine/BasicShapes/Cylinder'))
gate.get_editor_property('wheel').set_relative_scale3d(V(1.4, 0.25, 1.4))
gate.get_editor_property('wheel').set_material(0, unreal.load_asset('/Game/Ruins/Grey/M_Grey_Prop'))
for k, v in (('water', by_label['S4_BasinWater']), ('crate', crate), ('door', by_label['Door_Placeholder']),
             ('door_lift', 200.0), ('low_level', -230.0), ('high_level', 60.0), ('fill_time', 20.0), ('crank_time', 2.0),
             ('basin_min_x', 23500.0), ('basin_max_x', 25700.0), ('drown_depth', 130.0),
             ('crate_draft', 25.0), ('crate_half_size', HALF),
             ('creak_sound', unreal.load_asset(AUD + 'S_Scrape')), ('rush_sound', unreal.load_asset(AUD + 'S_Waterfall')),
             ('splash_sound', unreal.load_asset(AUD + 'S_WaterLand')), ('fallback', V(23100, 0, F + 100))):
    gate.set_editor_property(k, v)

cp = tag(EAS.spawn_actor_from_class(unreal.HollowCheckpoint, V(23050, 0, F + 100)), 'Checkpoint_23050')
cp.set_editor_property('show_note', False)
h = tag(EAS.spawn_actor_from_class(unreal.HollowHint, V(22900, 0, 300)), 'Hint_Floodgate')
h.set_editor_property('trigger_x', 22900.0)
h.set_editor_property('message', unreal.Text("The wall is too high.  Push the crate to it first -\nthen turn the wheel, and get on the crate before the water is deep."))
h.set_editor_property('show_time', 8.0)
# the camera eases out over the basin so the whole puzzle is in view
z = tag(EAS.spawn_actor_from_class(unreal.HollowCameraZone, V(24600, 0, 0)), 'CameraZone_Basin')
for k, v in (('min_x', 23300.0), ('max_x', 25900.0), ('zoom', 1300.0), ('z_offset', 120.0), ('blend_time', 1.5)):
    z.set_editor_property(k, v)
print('CH2 FLOODGATE', len([a for a in EAS.get_all_level_actors() if TAG in [str(t) for t in a.tags]]), 'saved', LES.save_current_level())
