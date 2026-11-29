"""Import Saved/ForestProps/*.fbx to /Game/Forest/Meshes and build the forest materials in /Game/Forest/Materials.
Slot "Dark" -> MI_Wood / MI_Ground (rocks), "Leaf" -> MI_Leaf, slot "Glow" -> a per-mesh glow instance (lantern orange, mushroom pink,
watcher eyes pale yellow). Walkable pieces (bank, rocks) use complex collision.
Run inside the Hollowlight editor: Tools/ue_run.py Tools/forest_import.py"""
import os
import unreal

A = unreal.EditorAssetLibrary
M = unreal.MaterialEditingLibrary
T = unreal.AssetToolsHelpers.get_asset_tools()
SRC = os.path.join(unreal.Paths.project_saved_dir(), "ForestProps")
MATS, MESHES = "/Game/Forest/Materials", "/Game/Forest/Meshes"


def new_material(name, build):
    path = MATS + "/" + name
    m = unreal.load_asset(path)
    if m:
        M.delete_all_material_expressions(m)
    else:
        m = T.create_asset(name, MATS, unreal.Material, unreal.MaterialFactoryNew())
    build(m)
    M.recompile_material(m)
    A.save_loaded_asset(m)
    return m


def vparam(m, name, val, x=-600, y=0):
    n = M.create_material_expression(m, unreal.MaterialExpressionVectorParameter, x, y)
    n.set_editor_property("parameter_name", name)
    n.set_editor_property("default_value", unreal.LinearColor(*val))
    return n


def sparam(m, name, val, x=-600, y=200):
    n = M.create_material_expression(m, unreal.MaterialExpressionScalarParameter, x, y)
    n.set_editor_property("parameter_name", name)
    n.set_editor_property("default_value", val)
    return n


def build_silhouette(m):
    m.set_editor_property("two_sided", True)
    c = vparam(m, "Color", (0.012, 0.014, 0.018, 1))
    M.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
    M.connect_material_property(sparam(m, "Roughness", 0.85), "", unreal.MaterialProperty.MP_ROUGHNESS)
    M.connect_material_property(sparam(m, "Specular", 0.25, y=350), "", unreal.MaterialProperty.MP_SPECULAR)


def build_glow(m):
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    mul = M.create_material_expression(m, unreal.MaterialExpressionMultiply, -300, 0)
    M.connect_material_expressions(vparam(m, "Color", (1.0, 0.55, 0.18, 1)), "", mul, "A")
    M.connect_material_expressions(sparam(m, "Strength", 20.0), "", mul, "B")
    M.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)


def build_water(m):
    M.connect_material_property(vparam(m, "Color", (0.004, 0.008, 0.014, 1)), "", unreal.MaterialProperty.MP_BASE_COLOR)
    M.connect_material_property(sparam(m, "Roughness", 0.04), "", unreal.MaterialProperty.MP_ROUGHNESS)
    M.connect_material_property(sparam(m, "Specular", 1.0, y=350), "", unreal.MaterialProperty.MP_SPECULAR)
    # gentle ripples: panning noise into the normal
    tc = M.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, -900, 500)
    tc.set_editor_property("u_tiling", 6.0)
    tc.set_editor_property("v_tiling", 6.0)
    pan = M.create_material_expression(m, unreal.MaterialExpressionPanner, -700, 500)
    pan.set_editor_property("speed_x", 0.01)
    pan.set_editor_property("speed_y", 0.02)
    M.connect_material_expressions(tc, "", pan, "Coordinate")
    tex = M.create_material_expression(m, unreal.MaterialExpressionTextureSample, -450, 500)
    tex.set_editor_property("texture", unreal.load_asset("/Engine/EngineMaterials/DefaultNormal"))
    waves = unreal.load_asset("/Engine/Functions/Engine_MaterialFunctions02/ExampleContent/Textures/T_Water_N") if A.does_asset_exist("/Engine/Functions/Engine_MaterialFunctions02/ExampleContent/Textures/T_Water_N") else None
    for cand in ("/Engine/EngineMaterials/T_Default_Material_Grid_N", "/Engine/VREditor/LaserPointer/T_Noise_N"):
        if waves is None and A.does_asset_exist(cand):
            waves = unreal.load_asset(cand)
    if waves:
        tex.set_editor_property("texture", waves)
        tex.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    M.connect_material_expressions(pan, "", tex, "UVs")
    flat = M.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -450, 750)
    flat.set_editor_property("constant", unreal.LinearColor(0, 0, 1, 1))
    lerp = M.create_material_expression(m, unreal.MaterialExpressionLinearInterpolate, -200, 550)
    M.connect_material_expressions(flat, "", lerp, "A")
    M.connect_material_expressions(tex, "RGB", lerp, "B")
    M.connect_material_expressions(sparam(m, "Ripple", 0.25, y=900), "", lerp, "Alpha")
    M.connect_material_property(lerp, "", unreal.MaterialProperty.MP_NORMAL)


def build_sky(m):
    """Unlit dome: dark navy at the top, lighter blue haze toward the horizon (by pixel normal Z, dome seen from inside)."""
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    wp = M.create_material_expression(m, unreal.MaterialExpressionCameraVectorWS, -900, 0)
    mask = M.create_material_expression(m, unreal.MaterialExpressionComponentMask, -750, 0)
    mask.set_editor_property("b", True)
    mask.set_editor_property("r", False)
    mask.set_editor_property("g", False)
    M.connect_material_expressions(wp, "", mask, "")
    absn = M.create_material_expression(m, unreal.MaterialExpressionAbs, -620, 0)
    M.connect_material_expressions(mask, "", absn, "")
    lerp = M.create_material_expression(m, unreal.MaterialExpressionLinearInterpolate, -350, 0)
    M.connect_material_expressions(vparam(m, "Horizon", (0.07, 0.1, 0.14, 1), y=-250), "", lerp, "A")
    M.connect_material_expressions(vparam(m, "Zenith", (0.015, 0.022, 0.035, 1), y=-100), "", lerp, "B")
    pw = M.create_material_expression(m, unreal.MaterialExpressionPower, -500, 100)
    M.connect_material_expressions(absn, "", pw, "Base")
    M.connect_material_expressions(sparam(m, "Falloff", 0.6, y=250), "", pw, "Exp")
    M.connect_material_expressions(pw, "", lerp, "Alpha")
    mul = M.create_material_expression(m, unreal.MaterialExpressionMultiply, -150, 0)
    M.connect_material_expressions(lerp, "", mul, "A")
    M.connect_material_expressions(sparam(m, "Strength", 1.0, y=400), "", mul, "B")
    M.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)


def build_firefly(m):
    """Unlit glow that drifts and pulses; each actor gets its own phase from its world position."""
    build_glow(m)
    t = M.create_material_expression(m, unreal.MaterialExpressionTime, -1300, 600)
    op = M.create_material_expression(m, unreal.MaterialExpressionObjectPositionWS, -1300, 750)
    dot = M.create_material_expression(m, unreal.MaterialExpressionDotProduct, -1100, 750)
    M.connect_material_expressions(op, "", dot, "A")
    k = M.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -1300, 900)
    k.set_editor_property("constant", unreal.LinearColor(0.0131, 0.0173, 0.0097, 0))
    M.connect_material_expressions(k, "", dot, "B")
    ph = M.create_material_expression(m, unreal.MaterialExpressionAdd, -950, 650)
    M.connect_material_expressions(t, "", ph, "A")
    M.connect_material_expressions(dot, "", ph, "B")
    s1 = M.create_material_expression(m, unreal.MaterialExpressionSine, -800, 600)
    s1.set_editor_property("period", 7.0)
    M.connect_material_expressions(ph, "", s1, "")
    s2 = M.create_material_expression(m, unreal.MaterialExpressionCosine, -800, 720)
    s2.set_editor_property("period", 5.0)
    M.connect_material_expressions(ph, "", s2, "")
    app = M.create_material_expression(m, unreal.MaterialExpressionAppendVector, -650, 650)
    M.connect_material_expressions(s1, "", app, "A")
    zero = M.create_material_expression(m, unreal.MaterialExpressionConstant, -800, 820)
    M.connect_material_expressions(zero, "", app, "B")
    app2 = M.create_material_expression(m, unreal.MaterialExpressionAppendVector, -520, 700)
    M.connect_material_expressions(app, "", app2, "A")
    M.connect_material_expressions(s2, "", app2, "B")
    amp = M.create_material_expression(m, unreal.MaterialExpressionMultiply, -380, 700)
    M.connect_material_expressions(app2, "", amp, "A")
    M.connect_material_expressions(sparam(m, "Drift", 25.0, x=-520, y=850), "", amp, "B")
    M.connect_material_property(amp, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)


def build_shaft(m):
    """Cinematic light ray: additive, unlit, soft across its width (U) and fading toward both ends (V), fades out
    where it meets geometry (depth fade) so it never shows a hard edge."""
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    m.set_editor_property("two_sided", True)
    tc = M.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, -1400, 300)
    mu = M.create_material_expression(m, unreal.MaterialExpressionComponentMask, -1250, 250)
    mu.set_editor_property("r", True); mu.set_editor_property("g", False)
    mv = M.create_material_expression(m, unreal.MaterialExpressionComponentMask, -1250, 450)
    mv.set_editor_property("r", False); mv.set_editor_property("g", True)
    M.connect_material_expressions(tc, "", mu, "")
    M.connect_material_expressions(tc, "", mv, "")
    def bell(src, x, y, power):
        # (sin(pi * t)) ^ power : 0 at both edges, 1 in the middle
        sn = M.create_material_expression(m, unreal.MaterialExpressionSine, x, y)
        sn.set_editor_property("period", 2.0)
        M.connect_material_expressions(src, "", sn, "")
        cl = M.create_material_expression(m, unreal.MaterialExpressionSaturate, x + 120, y)
        M.connect_material_expressions(sn, "", cl, "")
        pw = M.create_material_expression(m, unreal.MaterialExpressionPower, x + 240, y)
        M.connect_material_expressions(cl, "", pw, "Base")
        c = M.create_material_expression(m, unreal.MaterialExpressionConstant, x + 120, y + 80)
        c.set_editor_property("r", power)
        M.connect_material_expressions(c, "", pw, "Exp")
        return pw
    bu = bell(mu, -1100, 250, 2.5)
    bv = bell(mv, -1100, 450, 0.8)
    m1 = M.create_material_expression(m, unreal.MaterialExpressionMultiply, -700, 300)
    M.connect_material_expressions(bu, "", m1, "A")
    M.connect_material_expressions(bv, "", m1, "B")
    df = M.create_material_expression(m, unreal.MaterialExpressionDepthFade, -700, 500)
    fd = M.create_material_expression(m, unreal.MaterialExpressionConstant, -850, 550)
    fd.set_editor_property("r", 250.0)
    M.connect_material_expressions(fd, "", df, "FadeDistance")
    m2 = M.create_material_expression(m, unreal.MaterialExpressionMultiply, -550, 350)
    M.connect_material_expressions(m1, "", m2, "A")
    M.connect_material_expressions(df, "", m2, "B")
    col = M.create_material_expression(m, unreal.MaterialExpressionMultiply, -400, 200)
    M.connect_material_expressions(vparam(m, "Color", (0.55, 0.7, 1.0, 1), x=-700, y=0), "", col, "A")
    M.connect_material_expressions(sparam(m, "Strength", 0.35, x=-700, y=150), "", col, "B")
    out = M.create_material_expression(m, unreal.MaterialExpressionMultiply, -200, 300)
    M.connect_material_expressions(col, "", out, "A")
    M.connect_material_expressions(m2, "", out, "B")
    M.connect_material_property(out, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)


def mi(name, parent, vecs=None, scalars=None):
    path = MATS + "/" + name
    inst = unreal.load_asset(path) if A.does_asset_exist(path) else         T.create_asset(name, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    M.set_material_instance_parent(inst, parent)
    for k, v in (vecs or {}).items():
        M.set_material_instance_vector_parameter_value(inst, k, unreal.LinearColor(*v))
    for k, v in (scalars or {}).items():
        M.set_material_instance_scalar_parameter_value(inst, k, v)
    A.save_loaded_asset(inst)
    return inst


A.make_directory(MATS)
A.make_directory(MESHES)
m_sil = new_material("M_Silhouette", build_silhouette)
m_glow = new_material("M_Glow", build_glow)
new_material("M_Water", build_water)
new_material("M_SkyDome", build_sky)
new_material("M_Firefly", build_firefly)
new_material("M_LightShaft", build_shaft)
wood = mi("MI_Wood", m_sil, {"Color": (0.03, 0.034, 0.04, 1)}, {"Roughness": 0.9})
ground = mi("MI_Ground", m_sil, {"Color": (0.045, 0.05, 0.058, 1)}, {"Roughness": 0.75, "Specular": 0.35})
leaf = mi("MI_Leaf", m_sil, {"Color": (0.45, 0.17, 0.05, 1)}, {"Roughness": 0.6})
glows = {
    "lantern": mi("MI_Glow_Lantern", m_glow, {"Color": (1.0, 0.5, 0.14, 1)}, {"Strength": 30}),
    "window": mi("MI_Glow_Window", m_glow, {"Color": (1.0, 0.62, 0.25, 1)}, {"Strength": 12}),
    "mushroom": mi("MI_Glow_Mushroom", m_glow, {"Color": (1.0, 0.25, 0.6, 1)}, {"Strength": 6}),
    "eyes": mi("MI_Glow_Eyes", m_glow, {"Color": (1.0, 0.85, 0.45, 1)}, {"Strength": 60}),
    "red": mi("MI_Glow_Red", m_glow, {"Color": (1.0, 0.04, 0.03, 1)}, {"Strength": 40}),
    "search": mi("MI_Glow_Search", m_glow, {"Color": (0.9, 0.95, 1.0, 1)}, {"Strength": 80}),
    "moon": mi("MI_Glow_Moon", m_glow, {"Color": (0.75, 0.88, 1.0, 1)}, {"Strength": 8}),
}
glow_for = {"SM_LP_LanternPost": "lantern", "SM_LP_Mushrooms": "mushroom", "SM_LP_Watcher": "eyes",
            "SM_LP_Watchtower": "window", "SM_LP_RedLamp": "red", "SM_LP_Searchlight": "search"}
walkable = {"SM_LP_Bank", "SM_LP_FallenLog", "SM_LP_Rock_A", "SM_LP_Rock_B", "SM_LP_Rock_C", "SM_LP_Rock_D"}

tasks = []
for f in sorted(os.listdir(SRC)):
    if not f.endswith(".fbx"):
        continue
    t = unreal.AssetImportTask()
    t.filename = os.path.join(SRC, f)
    t.destination_path = MESHES
    t.automated = True
    t.replace_existing = True
    t.save = True
    opt = unreal.FbxImportUI()
    opt.import_mesh = True
    opt.import_materials = False
    opt.import_textures = False
    opt.import_as_skeletal = False
    opt.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
    opt.static_mesh_import_data.combine_meshes = True
    opt.static_mesh_import_data.import_uniform_scale = 100.0
    # keep Blender's flat normals: hard facets are the low-poly look
    opt.static_mesh_import_data.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    opt.static_mesh_import_data.build_nanite = False
    opt.static_mesh_import_data.auto_generate_collision = False
    opt.static_mesh_import_data.generate_lightmap_u_vs = False
    t.options = opt
    tasks.append(t)
# the legacy FBX importer (Interchange gives "Bad MeshDescription" on these Blender exports)
for f in sorted(os.listdir(SRC)):
    if f.endswith(".fbx") and A.does_asset_exist(MESHES + "/" + f[:-4]):
        A.delete_asset(MESHES + "/" + f[:-4])
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
try:
    T.import_asset_tasks(tasks)
finally:
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 1")

for f in sorted(os.listdir(SRC)):
    name = f[:-4]
    sm = unreal.load_asset(MESHES + "/" + name)
    if not sm:
        print("MISSING", name)
        continue
    mats = sm.get_editor_property("static_materials")
    for i, s in enumerate(mats):
        slot = str(s.get_editor_property("material_slot_name"))
        if "Glow" in slot:
            sm.set_material(i, glows[glow_for.get(name, "lantern")])
        elif "Leaf" in slot:
            sm.set_material(i, leaf)
        else:
            sm.set_material(i, ground if ("Rock" in name or "Bank" in name) else wood)
    body = sm.get_editor_property("body_setup")
    if body:
        body.set_editor_property("collision_trace_flag",
                                 unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE if name in walkable
                                 else unreal.CollisionTraceFlag.CTF_USE_DEFAULT)
    A.save_loaded_asset(sm)
    bb = sm.get_bounding_box()
    print("MESH", name, [str(x.get_editor_property("material_slot_name")) for x in mats], sm.get_num_triangles(0), "tris",
          "min", [round(v) for v in bb.min.to_tuple()], "max", [round(v) for v in bb.max.to_tuple()])
print("IMPORT_DONE")
