"""Import Saved/ForestAtmo/SM_AT_*.fbx (Tools/blender_forest_atmo.py) to /Game/Forest/Atmo and build their materials:
M_Sway (dark silhouette that sways in the wind: the further a vertex is from the mesh pivot in Z, the more it moves) ->
MI_Foliage; MI_Firefly (drifting glow dot, parent M_Firefly); MI_Glow_Lily (pale flower).
Run inside the editor: Tools/ue_run.py Tools/forest_atmo_import.py"""
import os
import unreal

A = unreal.EditorAssetLibrary
M = unreal.MaterialEditingLibrary
T = unreal.AssetToolsHelpers.get_asset_tools()
SRC = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), "ForestAtmo")
DEST, MATS = "/Game/Forest/Atmo", "/Game/Forest/Materials"
E = unreal.MaterialProperty


def node(m, cls, x, y, **props):
    n = M.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
    for k, v in props.items():
        n.set_editor_property(k, v)
    return n


def link(a, b, pin, out=""):
    M.connect_material_expressions(a, out, b, pin)


def world_params():
    """MPC_Hollow: world-wide material parameters the child writes every frame (C++ UpdateWorldParams):
    KidPos / EnemyPos (feet of the child / the nearest hunter: grass bends away), HairOffset (the hair spring)."""
    path = MATS + "/MPC_Hollow"
    mpc = unreal.load_asset(path) if A.does_asset_exist(path) else         T.create_asset("MPC_Hollow", MATS, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    have = {str(v.get_editor_property("parameter_name")) for v in mpc.get_editor_property("vector_parameters")}
    vecs = list(mpc.get_editor_property("vector_parameters"))
    for name, val in (("KidPos", (0, 0, -100000, 0)), ("EnemyPos", (0, 0, -100000, 0)), ("HairOffset", (0, 0, 0, 0)),
                      ("HairOffset2", (0, 0, 0, 0))):
        if name not in have:
            v = unreal.CollectionVectorParameter()
            v.set_editor_property("parameter_name", name)
            v.set_editor_property("default_value", unreal.LinearColor(*val))
            vecs.append(v)
    mpc.set_editor_property("vector_parameters", vecs)
    A.save_loaded_asset(mpc)
    return mpc


MPC = world_params()


def bend(m, wp, mask, name, y):
    """Push away from a world point (collection parameter `name`): strongest at the point, nothing past BendRadius."""
    cp = node(m, "CollectionParameter", -1900, y)
    cp.set_editor_property("collection", MPC)
    cp.set_editor_property("parameter_name", name)
    p3 = node(m, "ComponentMask", -1700, y, r=True, g=True, b=True, a=False)
    link(cp, p3, "")
    d = node(m, "Subtract", -1500, y)
    link(wp, d, "A"); link(p3, d, "B")
    ln = node(m, "Length", -1350, y + 80)
    link(d, ln, "")
    dv = node(m, "Divide", -1200, y + 80)
    link(ln, dv, "A"); link(node(m, "ScalarParameter", -1400, y + 180, parameter_name="BendRadius", default_value=85.0), dv, "B")
    om = node(m, "OneMinus", -1050, y + 80)
    link(dv, om, "")
    fall = node(m, "Saturate", -900, y + 80)
    link(om, fall, "")
    dxy = node(m, "ComponentMask", -1350, y, r=True, g=True, b=False, a=False)
    link(d, dxy, "")
    nrm = node(m, "Normalize", -1200, y)
    link(dxy, nrm, "VectorInput")
    out3 = node(m, "AppendVector", -1050, y)
    link(nrm, out3, "A"); link(node(m, "Constant", -1200, y - 80, r=-0.55), out3, "B")     # outward and pressed down
    w = node(m, "Multiply", -750, y + 40)
    link(fall, w, "A"); link(mask, w, "B")
    res = node(m, "Multiply", -600, y)
    link(out3, res, "A"); link(w, res, "B")
    return res


def build_sway(m):
    m.set_editor_property("two_sided", True)
    col = node(m, "VectorParameter", -500, -300, parameter_name="Color", default_value=unreal.LinearColor(0.014, 0.019, 0.018, 1))
    M.connect_material_property(col, "", E.MP_BASE_COLOR)
    M.connect_material_property(node(m, "ScalarParameter", -500, -100, parameter_name="Roughness", default_value=0.9), "", E.MP_ROUGHNESS)
    M.connect_material_property(node(m, "ScalarParameter", -500, 0, parameter_name="Specular", default_value=0.15), "", E.MP_SPECULAR)
    wp = node(m, "WorldPosition", -1900, 300)
    op = node(m, "ObjectPositionWS", -1900, 500)
    wz = node(m, "ComponentMask", -1700, 300, r=False, g=False, b=True, a=False)
    oz = node(m, "ComponentMask", -1700, 500, r=False, g=False, b=True, a=False)
    wx = node(m, "ComponentMask", -1700, 150, r=True, g=False, b=False, a=False)
    link(wp, wz, ""); link(op, oz, ""); link(wp, wx, "")
    dz = node(m, "Subtract", -1500, 400)
    link(wz, dz, "A"); link(oz, dz, "B")
    ab = node(m, "Abs", -1350, 400)
    link(dz, ab, "")
    dv = node(m, "Divide", -1200, 400)
    link(ab, dv, "A"); link(node(m, "ScalarParameter", -1400, 560, parameter_name="SwayHeight", default_value=300.0), dv, "B")
    mask = node(m, "Saturate", -1050, 400)
    link(dv, mask, "")
    # phase = time * speed + x * 0.003 (a wave travelling along the path) + z * 0.004
    t = node(m, "Time", -1700, 700)
    ts = node(m, "Multiply", -1500, 700)
    link(t, ts, "A"); link(node(m, "ScalarParameter", -1700, 820, parameter_name="SwaySpeed", default_value=0.22), ts, "B")
    xs = node(m, "Multiply", -1500, 150, const_b=0.0009)
    link(wx, xs, "A")
    zs = node(m, "Multiply", -1500, 260, const_b=0.0013)
    link(wz, zs, "A")
    ph = node(m, "Add", -1300, 650)
    link(ts, ph, "A"); link(xs, ph, "B")
    ph2 = node(m, "Add", -1150, 650)
    link(ph, ph2, "A"); link(zs, ph2, "B")
    s1 = node(m, "Sine", -1000, 650, period=1.0)
    link(ph2, s1, "")
    ph3 = node(m, "Multiply", -1150, 800, const_b=2.7)
    link(ph2, ph3, "A")
    s2 = node(m, "Sine", -1000, 800, period=1.0)
    link(ph3, s2, "")
    s2a = node(m, "Multiply", -850, 800, const_b=0.3)
    link(s2, s2a, "A")
    ss = node(m, "Add", -700, 700)
    link(s1, ss, "A"); link(s2a, ss, "B")
    am = node(m, "Multiply", -550, 600)
    link(ss, am, "A"); link(mask, am, "B")
    am2 = node(m, "Multiply", -400, 600)
    link(am, am2, "A"); link(node(m, "ScalarParameter", -600, 780, parameter_name="SwayAmount", default_value=14.0), am2, "B")
    xy = node(m, "AppendVector", -250, 600)
    link(am2, xy, "A"); link(node(m, "Constant", -400, 760, r=0.0), xy, "B")
    xyz = node(m, "AppendVector", -100, 600)
    link(xy, xyz, "A"); link(node(m, "Constant", -250, 780, r=0.0), xyz, "B")
    # "physics": the blades are pushed aside by the child and by the nearest hunter walking through them
    b1 = bend(m, wp, mask, "KidPos", 1100)
    b2 = bend(m, wp, mask, "EnemyPos", 1500)
    bsum = node(m, "Add", -400, 1200)
    link(b1, bsum, "A"); link(b2, bsum, "B")
    bamt = node(m, "Multiply", -250, 1200)
    link(bsum, bamt, "A"); link(node(m, "ScalarParameter", -450, 1350, parameter_name="Bend", default_value=0.0), bamt, "B")
    total = node(m, "Add", 50, 800)
    link(xyz, total, "A"); link(bamt, total, "B")
    M.connect_material_property(total, "", E.MP_WORLD_POSITION_OFFSET)


def material(name, build):
    path = MATS + "/" + name
    m = unreal.load_asset(path) if A.does_asset_exist(path) else None
    if m:
        M.delete_all_material_expressions(m)
    else:
        m = T.create_asset(name, MATS, unreal.Material, unreal.MaterialFactoryNew())
    build(m)
    M.recompile_material(m)
    A.save_loaded_asset(m)
    return m


def mi(name, parent, vecs=None, scalars=None):
    path = MATS + "/" + name
    inst = unreal.load_asset(path) if A.does_asset_exist(path) else \
        T.create_asset(name, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    M.set_material_instance_parent(inst, parent)
    for k, v in (vecs or {}).items():
        M.set_material_instance_vector_parameter_value(inst, k, unreal.LinearColor(*v))
    for k, v in (scalars or {}).items():
        M.set_material_instance_scalar_parameter_value(inst, k, v)
    A.save_loaded_asset(inst)
    return inst


def build_waterfall(m):
    """Falling water: lit (so the facets shade differently) with its own glow that pulses downward (bands travelling
    down the sheet), plus an optional bob (the splash shards jump)."""
    m.set_editor_property("two_sided", True)
    col = node(m, "VectorParameter", -900, -300, parameter_name="Color", default_value=unreal.LinearColor(0.42, 0.62, 1.0, 1))
    M.connect_material_property(col, "", E.MP_BASE_COLOR)
    M.connect_material_property(node(m, "ScalarParameter", -500, -150, parameter_name="Roughness", default_value=0.35), "", E.MP_ROUGHNESS)
    wp = node(m, "WorldPosition", -1900, 200)
    wz = node(m, "ComponentMask", -1700, 200, r=False, g=False, b=True, a=False)
    wx = node(m, "ComponentMask", -1700, 320, r=True, g=False, b=False, a=False)
    link(wp, wz, ""); link(wp, wx, "")
    t = node(m, "Time", -1900, 450)
    ts = node(m, "Multiply", -1700, 450)
    link(t, ts, "A"); link(node(m, "ScalarParameter", -1900, 560, parameter_name="FlowSpeed", default_value=0.9), ts, "B")
    zs = node(m, "Multiply", -1500, 200, const_b=0.006)
    link(wz, zs, "A")
    xs = node(m, "Multiply", -1500, 320, const_b=0.0021)
    link(wx, xs, "A")
    ph = node(m, "Add", -1300, 260)
    link(zs, ph, "A"); link(ts, ph, "B")
    ph2 = node(m, "Add", -1150, 300)
    link(ph, ph2, "A"); link(xs, ph2, "B")
    sn = node(m, "Sine", -1000, 300, period=1.0)
    link(ph2, sn, "")
    amp = node(m, "Multiply", -850, 300, const_b=0.28)
    link(sn, amp, "A")
    flow = node(m, "Add", -700, 300, const_b=0.72)
    link(amp, flow, "A")
    g1 = node(m, "Multiply", -550, 100)
    link(col, g1, "A"); link(flow, g1, "B")
    g2 = node(m, "Multiply", -400, 100)
    link(g1, g2, "A"); link(node(m, "ScalarParameter", -600, 220, parameter_name="Glow", default_value=0.35), g2, "B")
    M.connect_material_property(g2, "", E.MP_EMISSIVE_COLOR)
    bt = node(m, "Multiply", -1500, 700, const_b=1.4)
    link(t, bt, "A")
    bx = node(m, "Multiply", -1500, 820, const_b=0.011)
    link(wx, bx, "A")
    bp = node(m, "Add", -1300, 760)
    link(bt, bp, "A"); link(bx, bp, "B")
    bs = node(m, "Sine", -1150, 760, period=1.0)
    link(bp, bs, "")
    bz = node(m, "Multiply", -1000, 760)
    link(bs, bz, "A"); link(node(m, "ScalarParameter", -1200, 900, parameter_name="Bob", default_value=0.0), bz, "B")
    xy = node(m, "AppendVector", -850, 700)
    link(node(m, "Constant", -1000, 640, r=0.0), xy, "A"); link(node(m, "Constant", -1000, 680, r=0.0), xy, "B")
    xyz = node(m, "AppendVector", -700, 720)
    link(xy, xyz, "A"); link(bz, xyz, "B")
    M.connect_material_property(xyz, "", E.MP_WORLD_POSITION_OFFSET)


def _voronoi(m, pos, x, y):
    n = node(m, "Noise", x, y)
    n.set_editor_property("noise_function", unreal.NoiseFunction.NOISEFUNCTION_VORONOI_ALU)
    n.set_editor_property("quality", 1)
    n.set_editor_property("levels", 1)
    n.set_editor_property("turbulence", False)
    n.set_editor_property("scale", 1.0)
    n.set_editor_property("output_min", 0.0)
    n.set_editor_property("output_max", 1.0)
    link(pos, n, "World Position")
    return n


def build_toon_water(m):
    """Tutorial-style stylized water (Kristof Dedene, "Stylized waterfall in Blender"), in world space so the meshes
    need no special UVs: an unlit sheet, cells stretched along the flow into long streaks, a ramp that keeps only the
    cell cores as pale foam on deep blue, the whole pattern scrolling down (or along Y for a river: Horizontal = 1).
    MaskOut = 1 cuts the blue away and leaves only the foam (the bend over the lip)."""
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    m.set_editor_property("two_sided", True)
    wp = node(m, "WorldPosition", -2300, 0)
    wx = node(m, "ComponentMask", -2100, -80, r=True, g=False, b=False, a=False)
    wy = node(m, "ComponentMask", -2100, 20, r=False, g=True, b=False, a=False)
    wz = node(m, "ComponentMask", -2100, 120, r=False, g=False, b=True, a=False)
    for c in (wx, wy, wz):
        link(wp, c, "")
    flow = node(m, "LinearInterpolate", -1900, 80)
    link(wz, flow, "A"); link(wy, flow, "B")
    link(node(m, "ScalarParameter", -2100, 240, parameter_name="Horizontal", default_value=0.0), flow, "Alpha")
    fx = node(m, "Divide", -1700, -80)
    link(wx, fx, "A"); link(node(m, "ScalarParameter", -1900, -180, parameter_name="CellAcross", default_value=28.0), fx, "B")
    ff = node(m, "Divide", -1700, 80)
    link(flow, ff, "A"); link(node(m, "ScalarParameter", -1900, 200, parameter_name="CellAlong", default_value=420.0), ff, "B")
    t = node(m, "Time", -1900, 330)
    ts = node(m, "Multiply", -1700, 330)
    link(t, ts, "A"); link(node(m, "ScalarParameter", -1900, 430, parameter_name="Speed", default_value=0.9), ts, "B")
    fs = node(m, "Add", -1500, 150)
    link(ff, fs, "A"); link(ts, fs, "B")
    p2 = node(m, "AppendVector", -1300, 0)
    link(fx, p2, "A"); link(fs, p2, "B")
    p3 = node(m, "AppendVector", -1150, 0)
    link(p2, p3, "A"); link(node(m, "Constant", -1300, 120, r=0.37), p3, "B")
    vor = _voronoi(m, p3, -950, 0)
    ss = node(m, "SmoothStep", -700, 0)
    link(node(m, "ScalarParameter", -950, 200, parameter_name="RampLo", default_value=0.1), ss, "Min")
    link(node(m, "ScalarParameter", -950, 300, parameter_name="RampHi", default_value=0.2), ss, "Max")
    link(vor, ss, "Value")
    foam = node(m, "OneMinus", -520, 0)                                   # pale where the cell core is
    link(ss, foam, "")
    col = node(m, "LinearInterpolate", -320, -200)
    link(node(m, "VectorParameter", -700, -420, parameter_name="ColorDeep", default_value=unreal.LinearColor(0.05, 0.2, 0.55, 1)), col, "A")
    link(node(m, "VectorParameter", -700, -220, parameter_name="ColorFoam", default_value=unreal.LinearColor(0.75, 0.9, 1.0, 1)), col, "B")
    link(foam, col, "Alpha")
    em = node(m, "Multiply", -120, -200)
    link(col, em, "A"); link(node(m, "ScalarParameter", -320, -40, parameter_name="Strength", default_value=0.35), em, "B")
    M.connect_material_property(em, "", E.MP_EMISSIVE_COLOR)
    om = node(m, "LinearInterpolate", -320, 200)
    link(node(m, "Constant", -520, 160, r=1.0), om, "A"); link(foam, om, "B")
    link(node(m, "ScalarParameter", -520, 300, parameter_name="MaskOut", default_value=0.0), om, "Alpha")
    M.connect_material_property(om, "", E.MP_OPACITY_MASK)


def build_beam_cone(m):
    """The visible searchlight cone (AHollowSearchlight.BeamCone): additive, unlit, bright down its middle and soft
    toward its outline (inverse fresnel), strongest at the lamp and fading toward the ground, gone where it meets
    geometry (depth fade). The engine cone's flat cap (normal along Axis) is hidden. Color/Origin/Axis/Length come
    from the actor every frame."""
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    m.set_editor_property("two_sided", False)
    fr = node(m, "Fresnel", -900, 0, exponent=1.6, base_reflect_fraction=0.0)
    core = node(m, "OneMinus", -720, 0)
    link(fr, core, "")
    c2 = node(m, "LinearInterpolate", -560, 0)                         # never fully off: the beams often point
    link(node(m, "Constant", -720, 80, r=1.0), c2, "A"); link(core, c2, "B")  # at the camera (seen end-on)
    link(node(m, "Constant", -720, 140, r=0.45), c2, "Alpha")
    # hide the cap: |dot(normal, axis)| near 1
    axis = node(m, "VectorParameter", -1300, 400, parameter_name="Axis", default_value=unreal.LinearColor(0, 0, -1, 0))
    axm = node(m, "ComponentMask", -1120, 400, r=True, g=True, b=True, a=False)
    link(axis, axm, "")
    dn = node(m, "DotProduct", -950, 400)
    link(node(m, "VertexNormalWS", -1120, 500), dn, "A"); link(axm, dn, "B")
    ab = node(m, "Abs", -820, 400)
    link(dn, ab, "")
    capss = node(m, "SmoothStep", -680, 400)
    link(node(m, "Constant", -820, 480, r=0.75), capss, "Min"); link(node(m, "Constant", -820, 540, r=0.92), capss, "Max")
    link(ab, capss, "Value")
    side = node(m, "OneMinus", -540, 400)
    link(capss, side, "")
    # fade along the beam: 1 at the lamp -> Tail at the ground
    org = node(m, "VectorParameter", -1300, 700, parameter_name="Origin", default_value=unreal.LinearColor(0, 0, 0, 0))
    orm = node(m, "ComponentMask", -1120, 700, r=True, g=True, b=True, a=False)
    link(org, orm, "")
    dist = node(m, "Distance", -950, 700)
    link(node(m, "WorldPosition", -1120, 800), dist, "A"); link(orm, dist, "B")
    tt = node(m, "Divide", -800, 700)
    link(dist, tt, "A"); link(node(m, "ScalarParameter", -950, 850, parameter_name="Length", default_value=1000.0), tt, "B")
    tsat = node(m, "Saturate", -680, 700)
    link(tt, tsat, "")
    fade = node(m, "LinearInterpolate", -540, 700)
    link(node(m, "Constant", -680, 800, r=1.0), fade, "A")
    link(node(m, "ScalarParameter", -680, 880, parameter_name="Tail", default_value=0.35), fade, "B")
    link(tsat, fade, "Alpha")
    df = node(m, "DepthFade", -720, 200)
    link(node(m, "Constant", -900, 240, r=120.0), df, "FadeDistance")
    a = node(m, "Multiply", -400, 80)
    link(c2, a, "A"); link(df, a, "B")
    b = node(m, "Multiply", -330, 300)
    link(side, b, "A"); link(fade, b, "B")
    ab2 = node(m, "Multiply", -260, 150)
    link(a, ab2, "A"); link(b, ab2, "B")
    col = node(m, "Multiply", -400, -150)
    link(node(m, "VectorParameter", -700, -250, parameter_name="Color", default_value=unreal.LinearColor(0.9, 0.94, 1.0, 1)), col, "A")
    link(node(m, "ScalarParameter", -700, -120, parameter_name="Strength", default_value=0.27), col, "B")
    out = node(m, "Multiply", -120, 0)
    link(col, out, "A"); link(ab2, out, "B")
    M.connect_material_property(out, "", E.MP_EMISSIVE_COLOR)

def build_toon_splash(m):
    """The splash zone of the tutorial: a ball whose surface is pushed in and out by a moving cell pattern (the
    tutorial's displace modifier driven by a moving empty), white cells with the gaps cut away."""
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    m.set_editor_property("two_sided", True)
    wp = node(m, "WorldPosition", -2000, 0)
    sc = node(m, "Divide", -1800, 0)
    link(wp, sc, "A"); link(node(m, "ScalarParameter", -2000, 120, parameter_name="Cell", default_value=55.0), sc, "B")
    t = node(m, "Time", -2000, 260)
    ts = node(m, "Multiply", -1800, 260)
    link(t, ts, "A"); link(node(m, "ScalarParameter", -2000, 360, parameter_name="Speed", default_value=1.1), ts, "B")
    up = node(m, "AppendVector", -1600, 300)
    link(node(m, "Constant", -1800, 400, r=0.0), up, "A"); link(node(m, "Constant", -1800, 440, r=0.0), up, "B")
    up3 = node(m, "AppendVector", -1450, 300)
    link(up, up3, "A"); link(ts, up3, "B")
    pos = node(m, "Subtract", -1300, 100)                               # the pattern rises through the ball
    link(sc, pos, "A"); link(up3, pos, "B")
    vor = _voronoi(m, pos, -1100, 100)
    nrm = node(m, "VertexNormalWS", -1100, 400)
    ce = node(m, "Subtract", -900, 250, const_b=0.35)
    link(vor, ce, "A")
    d1 = node(m, "Multiply", -750, 300)
    link(nrm, d1, "A"); link(ce, d1, "B")
    d2 = node(m, "Multiply", -600, 300)
    link(d1, d2, "A"); link(node(m, "ScalarParameter", -800, 460, parameter_name="Puff", default_value=45.0), d2, "B")
    M.connect_material_property(d2, "", E.MP_WORLD_POSITION_OFFSET)
    ss = node(m, "SmoothStep", -800, -50)
    link(node(m, "ScalarParameter", -1100, -150, parameter_name="RampLo", default_value=0.2), ss, "Min")
    link(node(m, "ScalarParameter", -1100, -60, parameter_name="RampHi", default_value=0.32), ss, "Max")
    link(vor, ss, "Value")
    cells = node(m, "OneMinus", -620, -50)
    link(ss, cells, "")
    M.connect_material_property(cells, "", E.MP_OPACITY_MASK)
    col = node(m, "Multiply", -400, -250)
    link(node(m, "VectorParameter", -700, -350, parameter_name="ColorFoam", default_value=unreal.LinearColor(0.8, 0.92, 1.0, 1)), col, "A")
    link(node(m, "ScalarParameter", -700, -180, parameter_name="Strength", default_value=0.45), col, "B")
    M.connect_material_property(col, "", E.MP_EMISSIVE_COLOR)


def build_toon_rings(m):
    """The foam plane of the tutorial: rings that grow outward from the foot of the fall (its wave texture set to
    rings with an animated phase), wobbled by noise, fading with distance (its spherical gradient)."""
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    m.set_editor_property("two_sided", True)
    wp = node(m, "WorldPosition", -2200, 0)
    op = node(m, "ObjectPositionWS", -2200, 150)
    d = node(m, "Subtract", -2000, 60)
    link(wp, d, "A"); link(op, d, "B")
    dxy = node(m, "ComponentMask", -1850, 60, r=True, g=True, b=False, a=False)
    link(d, dxy, "")
    dist = node(m, "Length", -1700, 60)
    link(dxy, dist, "")
    wsc = node(m, "Divide", -2000, 320, const_b=70.0)
    link(wp, wsc, "A")
    wob = _voronoi(m, wsc, -1800, 320)
    wob2 = node(m, "Multiply", -1600, 320, const_b=45.0)
    link(wob, wob2, "A")
    dd = node(m, "Add", -1450, 120)
    link(dist, dd, "A"); link(wob2, dd, "B")
    dn = node(m, "Divide", -1300, 120)
    link(dd, dn, "A"); link(node(m, "ScalarParameter", -1500, 260, parameter_name="RingSize", default_value=95.0), dn, "B")
    t = node(m, "Time", -1500, 400)
    ts = node(m, "Multiply", -1300, 400)
    link(t, ts, "A"); link(node(m, "ScalarParameter", -1500, 500, parameter_name="Speed", default_value=0.55), ts, "B")
    ph = node(m, "Subtract", -1100, 200)
    link(dn, ph, "A"); link(ts, ph, "B")
    fr = node(m, "Frac", -950, 200)
    link(ph, fr, "")
    band = node(m, "SmoothStep", -780, 200)
    link(node(m, "Constant", -950, 320, r=0.62), band, "Min"); link(node(m, "Constant", -950, 360, r=0.74), band, "Max")
    link(fr, band, "Value")
    fall = node(m, "Divide", -1300, -120)
    link(dist, fall, "A"); link(node(m, "ScalarParameter", -1500, -40, parameter_name="Radius", default_value=520.0), fall, "B")
    fade = node(m, "OneMinus", -1150, -120)
    link(fall, fade, "")
    fsat = node(m, "Saturate", -1000, -120)
    link(fade, fsat, "")
    msk = node(m, "Multiply", -600, 100)
    link(band, msk, "A"); link(fsat, msk, "B")
    M.connect_material_property(msk, "", E.MP_OPACITY_MASK)
    col = node(m, "Multiply", -400, -250)
    link(node(m, "VectorParameter", -700, -350, parameter_name="ColorFoam", default_value=unreal.LinearColor(0.8, 0.92, 1.0, 1)), col, "A")
    link(node(m, "ScalarParameter", -700, -180, parameter_name="Strength", default_value=0.4), col, "B")
    M.connect_material_property(col, "", E.MP_EMISSIVE_COLOR)


sway = material("M_Sway", build_sway)
foliage = mi("MI_Foliage", sway, {"Color": (0.014, 0.02, 0.018, 1)}, {"SwayAmount": 14.0, "SwayHeight": 300.0, "SwaySpeed": 0.22})
grass_mi = mi("MI_FoliageLow", sway, {"Color": (0.016, 0.022, 0.018, 1)}, {"SwayAmount": 5.0, "SwayHeight": 70.0, "SwaySpeed": 0.4, "Bend": 36.0, "BendRadius": 105.0})
mi("MI_Firefly", unreal.load_asset(MATS + "/M_Firefly"), {"Color": (0.72, 1.0, 0.35, 1)}, {"Strength": 30.0, "Drift": 38.0})
lily = mi("MI_Glow_Lily", unreal.load_asset(MATS + "/M_Glow"), {"Color": (0.8, 0.9, 1.0, 1)}, {"Strength": 2.5})
wood = unreal.load_asset(MATS + "/MI_Wood")
# ---- set pieces (Tools/blender_forest_places.py): what each slot of each piece wears
_sil = unreal.load_asset(MATS + "/M_Silhouette")
_glow = unreal.load_asset(MATS + "/M_Glow")
_wf = material("M_Waterfall", build_waterfall)
rock = mi("MI_Rock", _sil, {"Color": (0.13, 0.17, 0.26, 1)}, {"Roughness": 0.75, "Specular": 0.3})
concrete = mi("MI_Concrete", _sil, {"Color": (0.07, 0.078, 0.09, 1)}, {"Roughness": 0.85, "Specular": 0.2})
moss = mi("MI_Moss", _sil, {"Color": (0.08, 0.15, 0.05, 1)}, {"Roughness": 0.9, "Specular": 0.15})
water = mi("MI_Waterfall", _wf, {"Color": (0.3, 0.5, 0.95, 1)}, {"Glow": 0.05, "Bob": 0.0})
foam = mi("MI_WaterSplash", _wf, {"Color": (0.8, 0.9, 1.0, 1)}, {"Glow": 0.16, "Bob": 5.0, "FlowSpeed": 2.2})
crystal = mi("MI_Glow_Crystal", _glow, {"Color": (0.25, 0.8, 1.0, 1)}, {"Strength": 1.1})
material("M_BeamCone", build_beam_cone)
_tw = material("M_ToonWater", build_toon_water)
toon_fall = mi("MI_Toon_Fall", _tw, {"ColorDeep": (0.03, 0.13, 0.42, 1), "ColorFoam": (0.75, 0.9, 1.0, 1)},
               {"CellAcross": 22.0, "CellAlong": 260.0, "Speed": 0.9, "RampLo": 0.3, "RampHi": 0.38, "Strength": 0.4,
                "Horizontal": 0.0, "MaskOut": 0.0})
toon_edge = mi("MI_Toon_Edge", _tw, {"ColorDeep": (0.3, 0.55, 0.95, 1), "ColorFoam": (0.85, 0.95, 1.0, 1)},
               {"CellAcross": 26.0, "CellAlong": 90.0, "Speed": 1.0, "RampLo": 0.45, "RampHi": 0.55, "Strength": 0.45,
                "Horizontal": 0.0, "MaskOut": 1.0})
mi("MI_Toon_Splash", material("M_ToonSplash", build_toon_splash), {"ColorFoam": (0.8, 0.92, 1.0, 1)},
   {"Cell": 40.0, "Speed": 1.1, "Puff": 45.0, "Strength": 0.45, "RampLo": 0.5, "RampHi": 0.6})
mi("MI_Toon_Rings", material("M_ToonRings", build_toon_rings), {"ColorFoam": (0.8, 0.92, 1.0, 1)},
   {"RingSize": 95.0, "Speed": 0.55, "Radius": 520.0, "Strength": 0.4})
_win, _lan, _red = (unreal.load_asset(MATS + "/" + n) for n in ("MI_Glow_Window", "MI_Glow_Lantern", "MI_Glow_Red"))
PLACE_MATS = {
    "Falls": dict(Dark=rock, Leaf=moss, Glow=water, Glow2=foam, Fall=toon_fall, Edge=toon_edge),
    "Cliff": dict(Dark=rock, Leaf=moss),
    "MossRock": dict(Dark=rock, Leaf=moss),
    "Dam": dict(Dark=concrete, Leaf=moss, Glow=water, Glow2=foam, Fall=toon_fall, Edge=toon_edge),
    "CaveArch": dict(Dark=rock, Leaf=moss, Glow2=crystal),
    "Crystals": dict(Glow2=crystal),
    "WoodBridge": dict(Dark=wood, Glow=_red),
    "RopeBridge": dict(Dark=wood, Glow=_lan),
    "Shack": dict(Dark=wood, Glow=_lan, Glow2=_win),
    "Research": dict(Dark=concrete, Glow=_red, Glow2=_win),
}


A.make_directory(DEST)
tasks = []
for f in sorted(os.listdir(SRC)):
    if not f.endswith(".fbx"):
        continue
    t = unreal.AssetImportTask()
    t.filename, t.destination_path, t.automated, t.replace_existing, t.save = os.path.join(SRC, f), DEST, True, True, True
    o = unreal.FbxImportUI()
    o.import_mesh, o.import_as_skeletal, o.import_materials, o.import_textures = True, False, False, False
    o.static_mesh_import_data.import_uniform_scale = 100.0
    o.static_mesh_import_data.combine_meshes = True
    o.static_mesh_import_data.auto_generate_collision = False
    t.options = o
    tasks.append(t)
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
try:
    T.import_asset_tasks(tasks)
finally:
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 1")

SWAY_HI = ("Canopy", "Vines")
SWAY_LO = ("Fern", "Grass", "Blades")
n = 0
for p in A.list_assets(DEST, recursive=False):
    sm = unreal.load_asset(p)
    if not isinstance(sm, unreal.StaticMesh):
        continue
    name = sm.get_name()
    base = foliage if any(s in name for s in SWAY_HI) else grass_mi if any(s in name for s in SWAY_LO) else wood
    mats = sm.get_editor_property("static_materials")
    place = next((v for k_, v in PLACE_MATS.items() if ("SM_AT_" + k_) in name), None)
    # StaticMesh.set_material per slot (writing the static_materials array back silently left the default grid
    # material on re-imports), then read back to be sure
    for i, sm_mat in enumerate(mats):
        slot = str(sm_mat.get_editor_property("material_slot_name"))
        want = place.get(slot, wood) if place is not None else (lily if "Glow" in slot else base)
        sm.set_material(i, want)
    bad = [i for i in range(len(mats)) if sm.get_material(i) is None or sm.get_material(i).get_name() == "WorldGridMaterial"]
    if bad:
        print("ATMO_MATERIAL_MISSING", name, bad)
    A.save_loaded_asset(sm)
    b = sm.get_bounds().box_extent
    print("ATMO", name, [round(v) for v in (b.x, b.y, b.z)], [str(x.get_editor_property("material_slot_name")) for x in mats])
    n += 1
print("ATMO_IMPORT_DONE", n)
