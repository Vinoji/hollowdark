"""Chapter 2 look: blue-teal moonlit night (sky dome, fog, moonlight, sky light) and teal water, and the stone-block texture
(Tools/make_ruins_textures.py) on the walkway fronts. Chapter 2 only: new instances, chapter 1's are not touched.
Run with Lvl_Ruins02 open (saves the level)."""
import os
import unreal

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
A = unreal.EditorAssetLibrary
T = unreal.AssetToolsHelpers.get_asset_tools()
ML = unreal.MaterialEditingLibrary
W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert W.get_name() == 'Lvl_Ruins02', 'open Lvl_Ruins02 first'
MATS = '/Game/Ruins/Materials'
LC = unreal.LinearColor
FILL = 0.7

# the block texture
t = unreal.AssetImportTask()
t.filename = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), 'RuinsTex', 'T_RU_Blocks.png')
t.destination_path = MATS
t.automated = True
t.replace_existing = True
t.save = True
T.import_asset_tasks([t])
blocks = unreal.load_asset(MATS + '/T_RU_Blocks')


def mi(name, parent, vecs=None, scalars=None, tex=None):
    path = MATS + '/' + name
    inst = unreal.load_asset(path) if A.does_asset_exist(path) else \
        T.create_asset(name, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    ML.set_material_instance_parent(inst, parent)
    for k, v in (vecs or {}).items():
        ML.set_material_instance_vector_parameter_value(inst, k, LC(*v))
    for k, v in (scalars or {}).items():
        ML.set_material_instance_scalar_parameter_value(inst, k, v)
    for k, v in (tex or {}).items():
        ML.set_material_instance_texture_parameter_value(inst, k, v)
    A.save_loaded_asset(inst)
    return inst


# walkway fronts: stone blocks (the tops get flagstones from ch2_dress.py)
for n, sc in (('MI_RU_Stone', 420.0), ('MI_RU_Step', 380.0), ('MI_RU_Roof', 420.0)):
    m = unreal.load_asset(MATS + '/' + n)
    ML.set_material_instance_texture_parameter_value(m, 'Tex', blocks)
    ML.set_material_instance_scalar_parameter_value(m, 'TexScale', sc)
    A.save_loaded_asset(m)

sky = mi('MI_RU_SkyTeal', unreal.load_asset('/Game/Forest/Materials/M_SkyDome'),
         {'Zenith': (0.016, 0.04, 0.085, 1), 'Horizon': (0.06, 0.13, 0.18, 1)}, {'Falloff': 0.8, 'Strength': 1.0})
water = mi('MI_RU_Water', unreal.load_asset('/Game/Forest/Materials/M_Water'),
           {'Color': (0.007, 0.036, 0.055, 1)}, {'Ripple': 0.2, 'Roughness': 0.08, 'Specular': 0.7})

n_water = 0
for a in EAS.get_all_level_actors():
    lab = a.get_actor_label()
    if lab == 'SkyDome':
        a.static_mesh_component.set_material(0, sky)
    elif isinstance(a, unreal.ExponentialHeightFog):
        f = a.get_component_by_class(unreal.ExponentialHeightFogComponent)
        f.set_editor_property('fog_inscattering_luminance', LC(0.03, 0.075, 0.11, 1))
    elif isinstance(a, unreal.DirectionalLight):
        a.light_component.set_light_color(LC(0.7, 0.85, 1.0, 1))
        a.light_component.set_intensity(1.5)                  # brighter moon: the stone reads, the shadows stay blue
    elif isinstance(a, unreal.PostProcessVolume):
        st = a.settings
        st.override_auto_exposure_bias = True
        st.auto_exposure_bias = -0.5
        a.settings = st
    elif isinstance(a, unreal.SkyLight):
        c = a.light_component
        c.set_editor_property('light_color', unreal.Color(r=160, g=200, b=240, a=255))
        c.set_intensity(1.2)                                  # lifts the shadowed fronts to blue, not black
    elif isinstance(a, unreal.StaticMeshActor) and a.static_mesh_component.get_material(0) and \
            a.static_mesh_component.get_material(0).get_name() in ('MI_Water', 'MI_RU_Water'):
        a.static_mesh_component.set_material(0, water)
        n_water += 1
# front fill: a soft, shadowless blue light from the camera side, so the platform fronts that face the player
# show their stone instead of reading as black blocks (the moon lights them from behind)
fill = next((a for a in EAS.get_all_level_actors() if a.get_actor_label() == 'FrontFill'), None)
if not fill:
    fill = EAS.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 2000, 1500))
    fill.set_actor_label('FrontFill')
fill.set_actor_rotation(unreal.Rotator(pitch=-18, yaw=-100, roll=0), False)
fc = fill.light_component
fc.set_intensity(FILL)
fc.set_light_color(LC(0.55, 0.7, 1.0, 1))
fc.set_cast_shadows(False)
fc.set_editor_property('atmosphere_sun_light', False)
fc.set_editor_property('volumetric_scattering_intensity', 0.0)
fc.set_editor_property('specular_scale', 0.3)
fill.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
print('CH2 LOOK water planes', n_water, 'saved', LES.save_current_level())
