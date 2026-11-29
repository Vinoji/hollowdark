"""Chapter 3 kit import: the faceted desert meshes from Tools/blender_desert.py (Saved/Desert/*.fbx) into
/Game/Desert/Kit, and their moonlit sand colours (children of M_LPFacet, the chapter 1 low-poly material: the light is
baked into the vertex colours, the MI picks the dark / mid / light colours)."""
import os
import unreal

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
PROJ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
SRC = os.path.join(PROJ, 'Saved', 'Desert')
KIT = '/Game/Desert/Kit'
MATS = '/Game/Desert/Materials'
FACET = unreal.load_asset('/Game/Forest/Materials/M_LPFacet')
for d in (KIT, MATS):
    if not EAL.does_directory_exist(d):
        EAL.make_directory(d)


def mi(name, vecs, scalars):
    p = MATS + '/' + name
    m = unreal.load_asset(p) if EAL.does_asset_exist(p) else \
        AT.create_asset(name, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(m, FACET)
    for k, v in vecs.items():
        MEL.set_material_instance_vector_parameter_value(m, k, unreal.LinearColor(*v, 1))
    for k, v in scalars.items():
        MEL.set_material_instance_scalar_parameter_value(m, k, v)
    EAL.save_loaded_asset(m)
    return m


# the palette (skill hollowlight-ch3-look), v5 = the user's art notes of 2026-11-28 (desaturated, backlit from the upper
# right): sand base #8793A8, sand highlight #B1C9E5 (only the slopes facing the moon), shade #374A6B, stone ruins
# #465269 with bevelled lit edges, foreground rocks #202B40, sky #101D3B -> #416B9E, dry grass #4C4945. Bands: flat ground
# (R ~0.90 with the v5 light) = base; moon-facing slopes = highlight; slopes away / toward the camera = shade
B = {'Band1': 0.82, 'Band2': 0.94}
BD = {'Band1': 0.85, 'Band2': 0.958}   # v6: dunes - most of their gentle faces fell in the highlight band; now only moon-facing slopes
SAND = mi('MI_DS_Sand', {'ColorDark': (0.038, 0.069, 0.147), 'ColorMid': (0.075, 0.14, 0.34), 'ColorLight': (0.45, 0.6, 0.82)},
          dict(BD, UpMix=0.1, Var=0.05))
PATH = mi('MI_DS_SandPath', {'ColorDark': (0.038, 0.069, 0.147), 'ColorMid': (0.07, 0.125, 0.3), 'ColorLight': (0.4, 0.55, 0.78)},
          dict(B, UpMix=0.1, Var=0.04))
BACK = mi('MI_DS_SandBack', {'ColorDark': (0.045, 0.075, 0.15), 'ColorMid': (0.06, 0.12, 0.31), 'ColorLight': (0.36, 0.52, 0.78)},
          dict(BD, UpMix=0.1, Var=0.05))
NEAR = mi('MI_DS_SandNear', {'ColorDark': (0.008, 0.013, 0.03), 'ColorMid': (0.014, 0.024, 0.051), 'ColorLight': (0.03, 0.045, 0.085)},
          {'UpMix': 0.3, 'Var': 0.1})
MID = mi('MI_DS_SandMid', {'ColorDark': (0.05, 0.08, 0.16), 'ColorMid': (0.11, 0.15, 0.25), 'ColorLight': (0.22, 0.3, 0.45)},
         dict(B, UpMix=0.3, Var=0.05))
FAR = mi('MI_DS_SandFar', {'ColorDark': (0.045, 0.11, 0.26), 'ColorMid': (0.053, 0.147, 0.341), 'ColorLight': (0.09, 0.2, 0.42)},
         {'UpMix': 0.2, 'Var': 0.03})
MOUNT = mi('MI_DS_Mountain', {'ColorDark': (0.035, 0.08, 0.2), 'ColorMid': (0.045, 0.11, 0.26), 'ColorLight': (0.07, 0.15, 0.32)},
           {'UpMix': 0.25, 'Var': 0.04})
ROCK = mi('MI_DS_Rock', {'ColorDark': (0.008, 0.013, 0.03), 'ColorMid': (0.014, 0.024, 0.051), 'ColorLight': (0.08, 0.11, 0.18)},
          {'UpMix': 0.25, 'Var': 0.15})
GATE = mi('MI_DS_Gate', {'ColorDark': (0.006, 0.012, 0.035), 'ColorMid': (0.01, 0.02, 0.055), 'ColorLight': (0.018, 0.034, 0.085)},
          {'UpMix': 0.0, 'Var': 0.05})        # the iron gate: no baked facets on that mesh, so all bands stay dark
RUIN = mi('MI_DS_Ruin', {'ColorDark': (0.025, 0.035, 0.065), 'ColorMid': (0.035, 0.052, 0.11), 'ColorLight': (0.2, 0.27, 0.42)},
          {'UpMix': 0.25, 'Var': 0.25})        # stone #465269, the bevels facing the moon lit
RUINFAR = mi('MI_DS_RuinFar', {'ColorDark': (0.05, 0.09, 0.2), 'ColorMid': (0.065, 0.12, 0.25), 'ColorLight': (0.1, 0.17, 0.32)},
             {'UpMix': 0.15, 'Var': 0.06})
CLOTH = mi('MI_DS_Cloth', {'ColorDark': (0.06, 0.004, 0.014), 'ColorMid': (0.17, 0.008, 0.024), 'ColorLight': (0.33, 0.015, 0.04)},
           {'UpMix': 0.1, 'Var': 0.1})
WOOD = mi('MI_DS_Wood', {'ColorDark': (0.008, 0.007, 0.012), 'ColorMid': (0.025, 0.02, 0.03), 'ColorLight': (0.07, 0.055, 0.07)},
          {'UpMix': 0.1, 'Var': 0.1})
CLOUD = mi('MI_DS_Cloud', {'ColorDark': (0.03, 0.07, 0.18), 'ColorMid': (0.06, 0.13, 0.3), 'ColorLight': (0.22, 0.34, 0.6)},
           {'UpMix': 0.45, 'Var': 0.05})
GRASS = mi('MI_DS_Grass', {'ColorDark': (0.02, 0.019, 0.017), 'ColorMid': (0.072, 0.067, 0.059), 'ColorLight': (0.15, 0.14, 0.12)},
           {'UpMix': 0.2, 'Var': 0.15})        # dry grass #4C4945

# 2026-11-28 day kit (Tools/blender_desert_machines.py): robot body #344A50, glow #00D9E8, dust #EBCBA0
ROBOT = mi('MI_DS_Robot', {'ColorDark': (0.05, 0.085, 0.095), 'ColorMid': (0.1, 0.16, 0.17), 'ColorLight': (0.3, 0.38, 0.38)},
           {'Band1': 0.55, 'Band2': 0.8, 'UpMix': 0.35, 'Var': 0.15})   # grey-teal shell, top facets lit
GLOW = mi('MI_DS_RobotGlow', {'ColorDark': (0.0, 0.693, 0.807), 'ColorMid': (0.0, 0.693, 0.807), 'ColorLight': (0.2, 0.85, 0.9)},
          {'UpMix': 0.0, 'Var': 0.0, 'Strength': 1.4})
RING = mi('MI_DS_Ring', {'ColorDark': (0.13, 0.34, 0.38), 'ColorMid': (0.16, 0.39, 0.43), 'ColorLight': (0.22, 0.46, 0.49)},
          {'UpMix': 0.2, 'Var': 0.02})
MESA = mi('MI_DS_Mesa', {'ColorDark': (0.3, 0.42, 0.4), 'ColorMid': (0.38, 0.5, 0.47), 'ColorLight': (0.47, 0.58, 0.53)},
          {'Band1': 0.8, 'Band2': 0.93, 'UpMix': 0.3, 'Var': 0.03})
DUST = mi('MI_DS_Dust', {'ColorDark': (0.7, 0.5, 0.29), 'ColorMid': (0.79, 0.57, 0.33), 'ColorLight': (0.88, 0.66, 0.4)},   # soft: low contrast
          {'Band1': 0.75, 'Band2': 0.9, 'UpMix': 0.5, 'Var': 0.04})

NAMES = sorted(f[:-4] for f in os.listdir(SRC) if f.startswith('SM_DS_') and f.endswith('.fbx'))
for name in NAMES:
    if EAL.does_asset_exist(KIT + '/' + name):
        try:                                      # Interchange-imported assets have no such property
            unreal.load_asset(KIT + '/' + name).get_editor_property('asset_import_data').set_editor_property(
                'vertex_color_import_option', unreal.VertexColorImportOption.REPLACE)
        except Exception:
            pass
tasks = []
for name in NAMES:
    t = unreal.AssetImportTask()
    t.filename = os.path.join(SRC, name + '.fbx')
    t.destination_path = KIT
    t.automated = True
    t.replace_existing = True
    t.save = True
    opt = unreal.FbxImportUI()
    opt.import_mesh = True
    opt.import_materials = False
    opt.import_textures = False
    opt.import_as_skeletal = False
    opt.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
    d = opt.static_mesh_import_data
    d.combine_meshes = True
    d.import_uniform_scale = 100.0
    d.vertex_color_import_option = unreal.VertexColorImportOption.REPLACE
    d.build_nanite = False
    d.auto_generate_collision = False
    d.generate_lightmap_u_vs = False
    t.options = opt
    tasks.append(t)
unreal.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')
try:
    AT.import_asset_tasks(tasks)
finally:
    unreal.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 1')
for name in NAMES:
    sm = unreal.load_asset(KIT + '/' + name)
    slots = [str(m.material_slot_name) for m in sm.get_editor_property('static_materials')]
    for i, slot in enumerate(slots):
        m = {'Wood': WOOD, 'Cloth': CLOTH, 'Cloud': CLOUD, 'Grass': GRASS, 'Stone': RUIN, 'Rock': ROCK, 'Mountain': MOUNT,
             'Robot': ROBOT, 'Glow': GLOW, 'Ring': RING, 'Mesa': MESA, 'Dust': DUST}.get(slot)
        if m is None:
            m = FAR if 'Far' in name else SAND
        if 'Stake' in name:
            m = WOOD
        sm.set_material(i, m)
    EAL.save_loaded_asset(sm)
print('CH3 KIT', NAMES)
