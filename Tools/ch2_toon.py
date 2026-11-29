"""Chapter 2 Ghibli look: M_ToonRock (painted cel bands from a fixed 'paint light' direction, so the rocks read the same
everywhere: dark underside, mid side, pale lit top), stone + moss instances, the SM_RU_Rock* meshes from
Saved/SunkenRuins (Tools/blender_sunken_ruins.py v5) and the toon water instances (foam streaks over the water,
foam rings around rocks). Run in the editor: Tools/ue_run.py Tools/ch2_toon.py, then Tools/ch2_dress.py."""
import os
import unreal

M = unreal.MaterialEditingLibrary
A = unreal.EditorAssetLibrary
T = unreal.AssetToolsHelpers.get_asset_tools()
E = unreal.MaterialProperty
DST = '/Game/Ruins/Materials'
MESH = '/Game/Ruins/Kit'
SRC = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), 'SunkenRuins')


def node(m, cls, x, y, **props):
    n = M.create_material_expression(m, getattr(unreal, 'MaterialExpression' + cls), x, y)
    for k, v in props.items():
        n.set_editor_property(k, v)
    return n


def link(a, b, pin, out=''):
    M.connect_material_expressions(a, out, b, pin)


def vp(m, name, c, x, y):
    return node(m, 'VectorParameter', x, y, parameter_name=name, default_value=unreal.LinearColor(*c, 1))


def sp(m, name, v, x, y):
    return node(m, 'ScalarParameter', x, y, parameter_name=name, default_value=v)


def build_toon_rock(m):
    m.set_editor_property('two_sided', False)
    nrm = node(m, 'VertexNormalWS', -1400, 0)
    pd = node(m, 'Normalize', -1400, 150)
    pm = node(m, 'ComponentMask', -1500, 150, r=True, g=True, b=True, a=False)
    link(vp(m, 'PaintDir', (-0.35, 0.45, 0.82), -1700, 150), pm, '')
    link(pm, pd, '')
    d = node(m, 'DotProduct', -1200, 50)
    link(nrm, d, 'A'); link(pd, d, 'B')
    s1 = node(m, 'SmoothStep', -1000, 0)
    link(sp(m, 'BandLo', -0.05, -1200, 200), s1, 'Min')
    lo2 = node(m, 'Add', -1050, 250, const_b=0.06)
    link(sp(m, 'BandLo', -0.05, -1200, 200), lo2, 'A')
    link(lo2, s1, 'Max'); link(d, s1, 'Value')
    s2 = node(m, 'SmoothStep', -1000, 350)
    hi = sp(m, 'BandHi', 0.55, -1200, 400)
    hi2 = node(m, 'Add', -1050, 480, const_b=0.06)
    link(hi, hi2, 'A')
    link(hi, s2, 'Min'); link(hi2, s2, 'Max'); link(d, s2, 'Value')
    c1 = node(m, 'LinearInterpolate', -800, -100)
    link(vp(m, 'ColorDark', (0.05, 0.07, 0.1), -1000, -300), c1, 'A')
    link(vp(m, 'ColorMid', (0.16, 0.2, 0.24), -1000, -180), c1, 'B')
    link(s1, c1, 'Alpha')
    c2 = node(m, 'LinearInterpolate', -600, 0)
    link(c1, c2, 'A'); link(vp(m, 'ColorLight', (0.38, 0.44, 0.46), -800, 150), c2, 'B'); link(s2, c2, 'Alpha')
    M.connect_material_property(c2, '', E.MP_BASE_COLOR)
    em = node(m, 'Multiply', -400, 100)
    link(c2, em, 'A'); link(sp(m, 'Glow', 0.25, -600, 250), em, 'B')
    M.connect_material_property(em, '', E.MP_EMISSIVE_COLOR)
    M.connect_material_property(sp(m, 'Roughness', 0.95, -600, 350), '', E.MP_ROUGHNESS)
    M.connect_material_property(sp(m, 'Specular', 0.1, -600, 450), '', E.MP_SPECULAR)


def material(name, fn):
    p = DST + '/' + name
    if A.does_asset_exist(p):
        A.delete_asset(p) if False else None
        m = unreal.load_asset(p)
        M.delete_all_material_expressions(m)
    else:
        m = T.create_asset(name, DST, unreal.Material, unreal.MaterialFactoryNew())
    fn(m)
    M.recompile_material(m)
    A.save_loaded_asset(m)
    return m


def mi(name, parent, vec=None, sca=None):
    p = DST + '/' + name
    m = unreal.load_asset(p) if A.does_asset_exist(p) else T.create_asset(name, DST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    M.set_material_instance_parent(m, parent)
    for k, v in (vec or {}).items():
        M.set_material_instance_vector_parameter_value(m, k, unreal.LinearColor(*v, 1))
    for k, v in (sca or {}).items():
        M.set_material_instance_scalar_parameter_value(m, k, v)
    A.save_loaded_asset(m)
    return m


_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else 'C:/vinoji/Unreal/Hollowlight/Tools', 'forest_atmo_import.py'), encoding='utf-8').read()
_src = _src[_src.index('def _voronoi('):_src.index('def build_beam_cone(')]
NL = chr(10)
_NEW = NL.join(['ax = node(m, "LinearInterpolate", -1850, -80)',
                '    link(wx, ax, "A"); link(wy, ax, "B")',
                '    link(node(m, "ScalarParameter", -2100, -260, parameter_name="AcrossY", default_value=0.0), ax, "Alpha")',
                '    link(ax, fx, "A")'])
_src = _src.replace('link(wx, fx, "A")', _NEW)
exec(_src)                        # build_toon_water with an AcrossY switch: for falls that face along X (the gorge edges)
material('M_ToonWaterY', build_toon_water)
rock = material('M_ToonRock', build_toon_rock)
stone = mi('MI_RU_ToonStone', rock, {'ColorDark': (0.03, 0.045, 0.065), 'ColorMid': (0.09, 0.12, 0.15), 'ColorLight': (0.15, 0.19, 0.21)}, {'Glow': 0.08, 'BandHi': 0.65})
moss = mi('MI_RU_ToonMoss', rock, {'ColorDark': (0.02, 0.045, 0.03), 'ColorMid': (0.055, 0.11, 0.05), 'ColorLight': (0.13, 0.22, 0.08)},
          {'Glow': 0.1, 'BandLo': 0.2, 'BandHi': 0.75})
FM = '/Game/Forest/Materials/'
mi('MI_RU_ToonSheen', unreal.load_asset(FM + 'M_ToonWater'), {'ColorDeep': (0.02, 0.07, 0.1), 'ColorFoam': (0.55, 0.78, 0.82)},
   {'CellAcross': 70.0, 'CellAlong': 30.0, 'Speed': 0.12, 'RampLo': 0.16, 'RampHi': 0.2, 'Strength': 0.4, 'Horizontal': 1.0, 'MaskOut': 1.0})
mi('MI_RU_ToonRiver', unreal.load_asset(FM + 'M_ToonWater'), {'ColorDeep': (0.015, 0.06, 0.1), 'ColorFoam': (0.5, 0.78, 0.85)},
   {'CellAcross': 45.0, 'CellAlong': 170.0, 'Speed': 0.6, 'RampLo': 0.3, 'RampHi': 0.36, 'Strength': 0.6, 'Horizontal': 1.0, 'MaskOut': 0.0})
mi('MI_RU_ToonRings', unreal.load_asset(FM + 'M_ToonRings'), {'ColorFoam': (0.6, 0.85, 0.9)},
   {'RingSize': 45.0, 'Speed': 0.35, 'Radius': 160.0, 'Strength': 0.25})

names = sorted(f[:-4] for f in os.listdir(SRC) if f.startswith('SM_RU_Rock') and f.endswith('.fbx'))
tasks = []
for name in names:
    t = unreal.AssetImportTask()
    t.filename = os.path.join(SRC, name + '.fbx')
    t.destination_path = MESH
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
    d.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    d.build_nanite = False
    d.auto_generate_collision = True
    d.generate_lightmap_u_vs = False
    t.options = opt
    tasks.append(t)
unreal.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')
try:
    T.import_asset_tasks(tasks)
finally:
    unreal.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 1')
for name in names:
    sm = unreal.load_asset(MESH + '/' + name)
    for i, s in enumerate(sm.get_editor_property('static_materials')):
        sm.set_material(i, moss if str(s.get_editor_property('material_slot_name')).startswith('Moss') else stone)
    A.save_loaded_asset(sm)
print('CH2 TOON', names)

fy = mi('MI_RU_ToonFallX', unreal.load_asset(DST + '/M_ToonWaterY'), {'ColorDeep': (0.015, 0.07, 0.15), 'ColorFoam': (0.8, 0.97, 1.0)},
        {'CellAcross': 11.0, 'CellAlong': 120.0, 'Speed': 1.5, 'RampLo': 0.42, 'RampHi': 0.47, 'Strength': 0.75, 'Horizontal': 0.0, 'MaskOut': 0.0, 'AcrossY': 1.0})
print('TOON FALL X', bool(fy))


def build_toon_fall_uv(m):
    """the tutorial's waterfall on a UV-mapped sheet (SM_RU_PourUV: u = metres across, v = metres down the curve):
    voronoi cells stretched along v, a ramp keeps the cores as white streaks on deep blue, the pattern runs down v,
    the 'cigar' gradient whitens the lip; MaskOut = 1 keeps only the foam (the alpha-clipped edge layer).
    The actor's scale is read back (local X / Z axis length) so streaks keep their size however it is scaled."""
    m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED)
    m.set_editor_property('two_sided', True)
    tc = node(m, 'TextureCoordinate', -2600, 0)
    u = node(m, 'ComponentMask', -2400, -60, r=True, g=False, b=False, a=False)
    v = node(m, 'ComponentMask', -2400, 60, r=False, g=True, b=False, a=False)
    link(tc, u, ''); link(tc, v, '')
    scl = []
    for i, axis in enumerate(((1, 0, 0), (0, 0, 1))):
        c = node(m, 'Constant3Vector', -2700, 250 + 120 * i, constant=unreal.LinearColor(*axis, 0))
        tr = node(m, 'Transform', -2550, 250 + 120 * i)
        tr.set_editor_property('transform_source_type', unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL)
        tr.set_editor_property('transform_type', unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
        link(c, tr, '')
        ln = node(m, 'Length', -2400, 250 + 120 * i)
        link(tr, ln, '')
        scl.append(ln)
    um = node(m, 'Multiply', -2250, -60); link(u, um, 'A'); link(scl[0], um, 'B')
    vm = node(m, 'Multiply', -2250, 60); link(v, vm, 'A'); link(scl[1], vm, 'B')
    fx = node(m, 'Divide', -2050, -60); link(um, fx, 'A'); link(sp(m, 'CellAcross', 0.12, -2250, -180), fx, 'B')
    fv = node(m, 'Divide', -2050, 60); link(vm, fv, 'A'); link(sp(m, 'CellAlong', 1.1, -2250, 160), fv, 'B')
    ts = node(m, 'Multiply', -2050, 300)
    link(node(m, 'Time', -2250, 300), ts, 'A'); link(sp(m, 'Speed', 1.6, -2250, 400), ts, 'B')
    fs = node(m, 'Subtract', -1850, 100); link(fv, fs, 'A'); link(ts, fs, 'B')
    p2 = node(m, 'AppendVector', -1700, 0); link(fx, p2, 'A'); link(fs, p2, 'B')
    p3 = node(m, 'AppendVector', -1550, 0); link(p2, p3, 'A'); link(node(m, 'Constant', -1700, 120, r=0.37), p3, 'B')
    vor = _voronoi(m, p3, -1350, 0)
    lip = node(m, 'Divide', -1850, 400); link(vm, lip, 'A'); link(sp(m, 'LipLen', 0.8, -2050, 500), lip, 'B')
    lk = node(m, 'OneMinus', -1700, 400); link(lip, lk, '')
    lks = node(m, 'Saturate', -1550, 400); link(lk, lks, '')
    lkm = node(m, 'Multiply', -1400, 400); link(lks, lkm, 'A'); link(sp(m, 'LipFoam', 0.25, -1550, 500), lkm, 'B')
    vv = node(m, 'Subtract', -1150, 100); link(vor, vv, 'A'); link(lkm, vv, 'B')
    ss = node(m, 'SmoothStep', -950, 100)
    link(sp(m, 'RampLo', 0.42, -1150, 250), ss, 'Min'); link(sp(m, 'RampHi', 0.47, -1150, 330), ss, 'Max'); link(vv, ss, 'Value')
    foam = node(m, 'OneMinus', -780, 100); link(ss, foam, '')
    col = node(m, 'LinearInterpolate', -580, -150)
    link(vp(m, 'ColorDeep', (0.015, 0.07, 0.15), -800, -350), col, 'A')
    link(vp(m, 'ColorFoam', (0.8, 0.97, 1.0), -800, -230), col, 'B'); link(foam, col, 'Alpha')
    em = node(m, 'Multiply', -380, -150); link(col, em, 'A'); link(sp(m, 'Strength', 0.75, -580, 0), em, 'B')
    M.connect_material_property(em, '', E.MP_EMISSIVE_COLOR)
    om = node(m, 'LinearInterpolate', -380, 150)
    link(node(m, 'Constant', -580, 120, r=1.0), om, 'A'); link(foam, om, 'B'); link(sp(m, 'MaskOut', 0.0, -580, 250), om, 'Alpha')
    M.connect_material_property(om, '', E.MP_OPACITY_MASK)


_fuv = material('M_ToonFallUV', build_toon_fall_uv)
mi('MI_RU_FallUV', _fuv, {'ColorDeep': (0.015, 0.07, 0.15), 'ColorFoam': (0.8, 0.97, 1.0)},
   {'CellAcross': 0.12, 'CellAlong': 1.8, 'Speed': 1.6, 'RampLo': 0.22, 'RampHi': 0.27, 'Strength': 0.75, 'LipLen': 0.8, 'LipFoam': 0.2, 'MaskOut': 0.0})
mi('MI_RU_FallLipUV', _fuv, {'ColorFoam': (0.85, 0.98, 1.0)},
   {'CellAcross': 0.09, 'CellAlong': 0.35, 'Speed': 0.9, 'RampLo': 0.25, 'RampHi': 0.3, 'Strength': 0.8, 'LipLen': 0.5, 'LipFoam': 0.35, 'MaskOut': 1.0})
_t = []
for name in ('SM_RU_PourUV', 'SM_RU_PourLipUV'):
    t = unreal.AssetImportTask()
    t.filename = os.path.join(SRC, name + '.fbx')
    t.destination_path = MESH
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
    d.build_nanite = False
    d.auto_generate_collision = False
    d.generate_lightmap_u_vs = False
    t.options = opt
    _t.append(t)
unreal.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')
try:
    T.import_asset_tasks(_t)
finally:
    unreal.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 1')
for name, mat in (('SM_RU_PourUV', 'MI_RU_FallUV'), ('SM_RU_PourLipUV', 'MI_RU_FallLipUV')):
    sm = unreal.load_asset(MESH + '/' + name)
    sm.set_material(0, unreal.load_asset(DST + '/' + mat))
    A.save_loaded_asset(sm)
print('TOON FALL UV', bool(unreal.load_asset(MESH + '/SM_RU_PourUV')))


def build_toon_leaf(m):
    """the tutorial's stylized foliage shader: a 3-tone constant ramp over the light term (here a fixed paint light on
    the transferred blob normals), the small spheres' own facets darken where they turn away from the blob (its
    ambient-occlusion detail), a pale rim from a second, stronger light behind"""
    m.set_editor_property('two_sided', False)
    n = node(m, 'VertexNormalWS', -1800, 0)
    wp = node(m, 'WorldPosition', -2200, 400)
    dx = node(m, 'DDX', -2000, 350); link(wp, dx, '')
    dy = node(m, 'DDY', -2000, 450); link(wp, dy, '')
    cr = node(m, 'CrossProduct', -1850, 400); link(dx, cr, 'A'); link(dy, cr, 'B')
    gn = node(m, 'Normalize', -1700, 400); link(cr, gn, '')
    gd = node(m, 'DotProduct', -1550, 400); link(gn, gd, 'A'); link(n, gd, 'B')
    ga = node(m, 'Abs', -1400, 400); link(gd, ga, '')
    gm = node(m, 'Subtract', -1250, 400, const_b=1.0); link(ga, gm, 'A')
    gk = node(m, 'Multiply', -1100, 400); link(gm, gk, 'A'); link(sp(m, 'CrevK', 0.7, -1250, 520), gk, 'B')

    def dirdot(name, val, y):
        pm = node(m, 'ComponentMask', -1800, y, r=True, g=True, b=True, a=False)
        link(vp(m, name, val, -2000, y), pm, '')
        pn = node(m, 'Normalize', -1650, y); link(pm, pn, '')
        d = node(m, 'DotProduct', -1500, y); link(n, d, 'A'); link(pn, d, 'B')
        return d
    d = dirdot('PaintDir', (-0.35, 0.45, 0.82), 100)
    sh = node(m, 'Add', -950, 150); link(d, sh, 'A'); link(gk, sh, 'B')

    def band(lo_name, lo, y):
        p = sp(m, lo_name, lo, -950, y)
        p2 = node(m, 'Add', -800, y + 60, const_b=0.05); link(p, p2, 'A')
        s = node(m, 'SmoothStep', -650, y); link(p, s, 'Min'); link(p2, s, 'Max'); link(sh, s, 'Value')
        return s
    s1, s2 = band('BandLo', -0.25, 250), band('BandHi', 0.35, 400)
    c1 = node(m, 'LinearInterpolate', -450, -150)
    link(vp(m, 'ColorDark', (0.02, 0.06, 0.05), -700, -350), c1, 'A'); link(vp(m, 'ColorMid', (0.05, 0.14, 0.08), -700, -230), c1, 'B'); link(s1, c1, 'Alpha')
    c2 = node(m, 'LinearInterpolate', -300, -50)
    link(c1, c2, 'A'); link(vp(m, 'ColorLight', (0.14, 0.3, 0.14), -500, 0), c2, 'B'); link(s2, c2, 'Alpha')
    rd = dirdot('RimDir', (0.6, -0.5, 0.6), 650)
    rs = node(m, 'SmoothStep', -650, 650)
    link(sp(m, 'RimLo', 0.75, -950, 700), rs, 'Min'); link(node(m, 'Constant', -950, 760, r=0.8), rs, 'Max'); link(rd, rs, 'Value')
    c3 = node(m, 'LinearInterpolate', -150, 50)
    link(c2, c3, 'A'); link(vp(m, 'ColorRim', (0.3, 0.5, 0.42), -350, 200), c3, 'B'); link(rs, c3, 'Alpha')
    M.connect_material_property(c3, '', E.MP_BASE_COLOR)
    em = node(m, 'Multiply', 0, 150); link(c3, em, 'A'); link(sp(m, 'Glow', 0.12, -150, 300), em, 'B')
    M.connect_material_property(em, '', E.MP_EMISSIVE_COLOR)
    M.connect_material_property(sp(m, 'Roughness', 0.95, -150, 400), '', E.MP_ROUGHNESS)
    M.connect_material_property(sp(m, 'Specular', 0.05, -150, 480), '', E.MP_SPECULAR)


def build_toon_leaf_vc(m):
    """the tutorial's foliage shader on light baked in Blender (vertex colour R = paint light on the smooth blob
    normal, G = rim light, B = how much a little sphere turns away from the blob: the ambient-occlusion detail):
    a 3-tone constant ramp, dark leafy breaks, a pale rim"""
    m.set_editor_property('two_sided', False)
    vc = node(m, 'VertexColor', -1900, 0)
    def ch(r, g, b, y):
        c = node(m, 'ComponentMask', -1700, y, r=r, g=g, b=b, a=False); link(vc, c, ''); return c
    R, G, B = ch(True, False, False, 0), ch(False, True, False, 150), ch(False, False, True, 300)
    d = node(m, 'Multiply', -1550, 0, const_b=2.0); link(R, d, 'A')
    d2 = node(m, 'Subtract', -1400, 0, const_b=1.0); link(d, d2, 'A')
    gm = node(m, 'Subtract', -1550, 300, const_b=1.0); link(B, gm, 'A')
    gk = node(m, 'Multiply', -1400, 300); link(gm, gk, 'A'); link(sp(m, 'CrevK', 0.6, -1550, 420), gk, 'B')
    sh = node(m, 'Add', -1200, 150); link(d2, sh, 'A'); link(gk, sh, 'B')

    def band(lo_name, lo, y):
        p = sp(m, lo_name, lo, -950, y)
        p2 = node(m, 'Add', -800, y + 60, const_b=0.05); link(p, p2, 'A')
        st = node(m, 'SmoothStep', -650, y); link(p, st, 'Min'); link(p2, st, 'Max'); link(sh, st, 'Value')
        return st
    s1, s2 = band('BandLo', -0.25, 250), band('BandHi', 0.35, 400)
    c1 = node(m, 'LinearInterpolate', -450, -150)
    link(vp(m, 'ColorDark', (0.02, 0.06, 0.05), -700, -350), c1, 'A'); link(vp(m, 'ColorMid', (0.05, 0.14, 0.08), -700, -230), c1, 'B'); link(s1, c1, 'Alpha')
    c2 = node(m, 'LinearInterpolate', -300, -50)
    link(c1, c2, 'A'); link(vp(m, 'ColorLight', (0.14, 0.3, 0.14), -500, 0), c2, 'B'); link(s2, c2, 'Alpha')
    rd = node(m, 'Multiply', -1550, 150, const_b=2.0); link(G, rd, 'A')
    rd2 = node(m, 'Subtract', -1400, 150, const_b=1.0); link(rd, rd2, 'A')
    rs = node(m, 'SmoothStep', -650, 650)
    rl = sp(m, 'RimLo', 0.75, -950, 700)
    rh = node(m, 'Add', -800, 760, const_b=0.05); link(rl, rh, 'A')
    link(rl, rs, 'Min'); link(rh, rs, 'Max'); link(rd2, rs, 'Value')
    c3 = node(m, 'LinearInterpolate', -150, 50)
    link(c2, c3, 'A'); link(vp(m, 'ColorRim', (0.3, 0.5, 0.42), -350, 200), c3, 'B'); link(rs, c3, 'Alpha')
    M.connect_material_property(c3, '', E.MP_BASE_COLOR)
    em = node(m, 'Multiply', 0, 150); link(c3, em, 'A'); link(sp(m, 'Glow', 0.12, -150, 300), em, 'B')
    M.connect_material_property(em, '', E.MP_EMISSIVE_COLOR)
    M.connect_material_property(sp(m, 'Roughness', 0.95, -150, 400), '', E.MP_ROUGHNESS)
    M.connect_material_property(sp(m, 'Specular', 0.05, -150, 480), '', E.MP_SPECULAR)


_leaf = material('M_ToonLeaf', build_toon_leaf_vc)
LEAFS = {
    'MI_RU_LeafGreen': {'ColorDark': (0.02, 0.06, 0.05), 'ColorMid': (0.05, 0.14, 0.08), 'ColorLight': (0.14, 0.3, 0.14), 'ColorRim': (0.3, 0.5, 0.42)},
    'MI_RU_LeafPine': {'ColorDark': (0.012, 0.03, 0.045), 'ColorMid': (0.025, 0.075, 0.085), 'ColorLight': (0.07, 0.17, 0.16), 'ColorRim': (0.2, 0.38, 0.4)},
    'MI_RU_LeafGold': {'ColorDark': (0.035, 0.05, 0.03), 'ColorMid': (0.1, 0.15, 0.05), 'ColorLight': (0.26, 0.33, 0.1), 'ColorRim': (0.45, 0.5, 0.3)},
}
for k, v in LEAFS.items():
    mi(k, _leaf, v, {'Glow': 0.12, 'CrevK': 0.9, 'BandLo': 0.05, 'BandHi': 0.55, 'RimLo': 0.8})
bark = mi('MI_RU_ToonBark', rock, {'ColorDark': (0.03, 0.025, 0.025), 'ColorMid': (0.07, 0.055, 0.045), 'ColorLight': (0.14, 0.11, 0.08)}, {'Glow': 0.08})
_t = []
for name in ('SM_RU_GTreeA', 'SM_RU_GTreeB', 'SM_RU_GTreeC', 'SM_RU_GBush'):      # a reimport keeps the asset's stored options
    _old = unreal.load_asset(MESH + '/' + name) if A.does_asset_exist(MESH + '/' + name) else None
    if _old:
        _old.get_editor_property('asset_import_data').set_editor_property('vertex_color_import_option', unreal.VertexColorImportOption.REPLACE)
for name in ('SM_RU_GTreeA', 'SM_RU_GTreeB', 'SM_RU_GTreeC', 'SM_RU_GBush'):
    t = unreal.AssetImportTask()
    t.filename = os.path.join(SRC, name + '.fbx')
    t.destination_path = MESH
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
    d.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    d.vertex_color_import_option = unreal.VertexColorImportOption.REPLACE     # the baked blob light lives here
    d.build_nanite = False
    d.auto_generate_collision = False
    d.generate_lightmap_u_vs = False
    t.options = opt
    _t.append(t)
unreal.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')
try:
    T.import_asset_tasks(_t)
finally:
    unreal.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 1')
for name in ('SM_RU_GTreeA', 'SM_RU_GTreeB', 'SM_RU_GTreeC', 'SM_RU_GBush'):
    sm = unreal.load_asset(MESH + '/' + name)
    for i, s in enumerate(sm.get_editor_property('static_materials')):
        sm.set_material(i, bark if str(s.get_editor_property('material_slot_name')).startswith('Wood') else unreal.load_asset(DST + '/MI_RU_LeafGreen'))
    A.save_loaded_asset(sm)
print('GHIBLI TREES', bool(unreal.load_asset(MESH + '/SM_RU_GTreeA')))
