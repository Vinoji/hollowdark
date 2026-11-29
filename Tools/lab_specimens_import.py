"""Import Saved/LabSpecimens/*.fbx (Tools/blender_lab_specimens.py) to /Game/LostForest/Lab and build the materials:
M_LabGlass (unlit translucent, bright at the edges), M_LabLiquid (unlit translucent cyan, slow shimmer rising),
M_Specimen (pale lit skin with a cyan rim glow), M_LabScreen (unlit, T_LabScreen), MI_LabFloor (dark, glossy).
Slots: Metal -> MI_Metal, Red -> MI_Glow_Red, Glass, Liquid, Flesh -> M_Specimen, Eye -> MI_Metal, Screen.
Run inside the editor: Tools/ue_run.py Tools/lab_specimens_import.py"""
import os
import unreal

A = unreal.EditorAssetLibrary
M = unreal.MaterialEditingLibrary
T = unreal.AssetToolsHelpers.get_asset_tools()
E = unreal.MaterialProperty
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
SRC = os.path.join(ROOT, "Saved", "LabSpecimens")
DEST = "/Game/LostForest/Lab"
A.make_directory(DEST)


def node(m, cls, x, y, **props):
    n = M.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
    for k, v in props.items():
        n.set_editor_property(k, v)
    return n


def link(a, b, pin, out=""):
    M.connect_material_expressions(a, out, b, pin)


def mul(m, a, b, x, y):
    n = node(m, "Multiply", x, y)
    link(a, n, "A"); link(b, n, "B")
    return n


def add(m, a, b, x, y):
    n = node(m, "Add", x, y)
    link(a, n, "A"); link(b, n, "B")
    return n


def const(m, v, x, y):
    return node(m, "Constant", x, y, r=v)


def material(name, build):
    path = DEST + "/" + name
    m = unreal.load_asset(path) if A.does_asset_exist(path) else T.create_asset(name, DEST, unreal.Material, unreal.MaterialFactoryNew())
    M.delete_all_material_expressions(m)
    build(m)
    M.recompile_material(m)
    A.save_loaded_asset(m)
    return m


def glass(m):
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    col = node(m, "VectorParameter", -900, -200, parameter_name="Color", default_value=unreal.LinearColor(0.35, 0.9, 1.0, 1))
    fr = node(m, "Fresnel", -900, 0, exponent=3.0, base_reflect_fraction=0.03)
    em = mul(m, col, add(m, mul(m, fr, const(m, 1.8, -900, 150), -700, 50), const(m, 0.12, -700, 150), -550, 50), -350, -100)
    M.connect_material_property(em, "", E.MP_EMISSIVE_COLOR)
    op = add(m, mul(m, fr, const(m, 0.5, -900, 300), -700, 250), const(m, 0.05, -700, 350), -500, 250)
    M.connect_material_property(op, "", E.MP_OPACITY)


def liquid(m):
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    col = node(m, "VectorParameter", -1100, -300, parameter_name="Color", default_value=unreal.LinearColor(0.03, 0.55, 0.8, 1))
    fr = node(m, "Fresnel", -1100, -100, exponent=2.0, base_reflect_fraction=0.0)
    # slow shimmer drifting upwards
    wp = node(m, "WorldPosition", -1500, 200)
    tm = node(m, "Time", -1500, 350)
    up = mul(m, tm, node(m, "Constant3Vector", -1500, 450, constant=unreal.LinearColor(0, 0, 25, 0)), -1300, 400)
    p = add(m, wp, up, -1150, 250)
    nz = node(m, "Noise", -950, 250, scale=0.03, quality=1, levels=3, output_min=0.88, output_max=1.12)
    link(p, nz, "World Position")
    base = add(m, mul(m, fr, const(m, 1.1, -1100, 50), -900, 0), node(m, "ScalarParameter", -1100, 120,
               parameter_name="Strength", default_value=0.28), -750, 0)
    em = mul(m, mul(m, col, base, -600, -150), nz, -400, -100)
    M.connect_material_property(em, "", E.MP_EMISSIVE_COLOR)
    op = add(m, mul(m, fr, const(m, 0.3, -900, 500), -700, 450), const(m, 0.22, -700, 550), -500, 450)
    M.connect_material_property(op, "", E.MP_OPACITY)


def specimen(m):
    col = node(m, "VectorParameter", -800, -300, parameter_name="Color", default_value=unreal.LinearColor(0.16, 0.24, 0.26, 1))
    M.connect_material_property(col, "", E.MP_BASE_COLOR)
    M.connect_material_property(const(m, 0.38, -800, -150), "", E.MP_ROUGHNESS)
    M.connect_material_property(const(m, 0.55, -800, -80), "", E.MP_SPECULAR)
    fr = node(m, "Fresnel", -800, 50, exponent=2.5, base_reflect_fraction=0.0)
    rim = node(m, "VectorParameter", -800, 200, parameter_name="Rim", default_value=unreal.LinearColor(0.15, 0.8, 1.0, 1))
    em = mul(m, mul(m, fr, rim, -600, 100), node(m, "ScalarParameter", -800, 350, parameter_name="RimStrength",
                                                 default_value=1.4), -400, 150)
    M.connect_material_property(em, "", E.MP_EMISSIVE_COLOR)


def screen_mat(tex):
    def build(m):
        m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
        ts = node(m, "TextureSample", -700, 0, texture=tex)
        em = mul(m, ts, node(m, "ScalarParameter", -700, 250, parameter_name="Strength", default_value=2.2), -400, 0)
        M.connect_material_property(em, "", E.MP_EMISSIVE_COLOR)
    return build


def bubbles_mat(m):
    """Additive glints; each bubble (vertex colour R = phase, G = speed) rises ~185 cm through the liquid, wobbling,
    fading in at the bottom and out at the surface."""
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    vc = node(m, "VertexColor", -1700, 200)
    ph = node(m, "ComponentMask", -1500, 150, r=True, g=False, b=False, a=False)
    sp = node(m, "ComponentMask", -1500, 300, r=False, g=True, b=False, a=False)
    link(vc, ph, ""); link(vc, sp, "")
    speed = add(m, mul(m, sp, const(m, 0.22, -1500, 400), -1300, 330), const(m, 0.13, -1300, 430), -1150, 350)
    tm = node(m, "Time", -1500, 0)
    t = node(m, "Frac", -850, 150)
    link(add(m, mul(m, tm, speed, -1000, 100), ph, -900, 50), t, "")
    rise = mul(m, t, node(m, "ScalarParameter", -850, 300, parameter_name="Rise", default_value=185.0), -650, 200)
    wob = node(m, "Sine", -850, 450)
    link(add(m, mul(m, tm, const(m, 2.6, -1100, 550), -1000, 500), mul(m, ph, const(m, 40.0, -1100, 650), -1000, 600),
             -900, 500), wob, "")
    wobx = mul(m, wob, const(m, 1.6, -850, 550), -650, 480)
    xy = node(m, "AppendVector", -500, 400)
    link(wobx, xy, "A"); link(const(m, 0.0, -650, 600), xy, "B")
    off = node(m, "AppendVector", -350, 300)
    link(xy, off, "A"); link(rise, off, "B")
    M.connect_material_property(off, "", E.MP_WORLD_POSITION_OFFSET)
    fin = node(m, "Saturate", -650, -100)
    link(mul(m, t, const(m, 10.0, -850, -50), -750, -100), fin, "")
    om = node(m, "OneMinus", -1000, -300)
    link(t, om, "")
    fo = node(m, "Saturate", -650, -350)
    link(mul(m, om, const(m, 6.0, -1000, -200), -800, -300), fo, "")
    fade = mul(m, fin, fo, -500, -200)
    col = node(m, "VectorParameter", -500, -450, parameter_name="Color", default_value=unreal.LinearColor(0.55, 0.95, 1.0, 1))
    em = mul(m, mul(m, col, fade, -300, -300), node(m, "ScalarParameter", -500, -50, parameter_name="Strength",
                                                    default_value=1.6), -150, -250)
    M.connect_material_property(em, "", E.MP_EMISSIVE_COLOR)


def hazard_mat(tex):
    def build(m):
        m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
        ts = node(m, "TextureSample", -700, 0, texture=tex)
        M.connect_material_property(ts, "RGB", E.MP_BASE_COLOR)
        M.connect_material_property(ts, "A", E.MP_OPACITY_MASK)
        M.connect_material_property(const(m, 0.55, -500, 250), "", E.MP_ROUGHNESS)
        # a faint self-glow so the sign still reads in the dark lab
        M.connect_material_property(mul(m, ts, const(m, 0.06, -700, 300), -400, 200), "", E.MP_EMISSIVE_COLOR)
    return build


def imp_tex(name, ui=True):
    t = unreal.AssetImportTask()
    t.filename = os.path.join(ROOT, "Saved", "title_art", name + ".png")
    t.destination_path, t.destination_name = DEST, name
    t.replace_existing, t.automated, t.save = True, True, False
    T.import_asset_tasks([t])
    tex = unreal.load_asset(DEST + "/" + name)
    if ui:
        tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
    A.save_loaded_asset(tex)
    return tex


tex = imp_tex("T_LabScreen")
hz_tex = imp_tex("T_HazardSign", ui=False)
M_BUB = material("M_LabBubbles", bubbles_mat)
M_HAZ = material("M_HazardSign", hazard_mat(hz_tex))
M_GLASS = material("M_LabGlass", glass)
M_LIQ = material("M_LabLiquid", liquid)
M_SPEC = material("M_Specimen", specimen)
M_SCREEN = material("M_LabScreen", screen_mat(tex))

sil = unreal.load_asset("/Game/Forest/Materials/M_Silhouette")
fpath = DEST + "/MI_LabFloor"
floor = unreal.load_asset(fpath) if A.does_asset_exist(fpath) else \
    T.create_asset("MI_LabFloor", DEST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
M.set_material_instance_parent(floor, sil)
M.set_material_instance_vector_parameter_value(floor, "Color", unreal.LinearColor(0.02, 0.027, 0.032, 1))
M.set_material_instance_scalar_parameter_value(floor, "Roughness", 0.12)
M.set_material_instance_scalar_parameter_value(floor, "Specular", 0.9)
A.save_loaded_asset(floor)

metal = unreal.load_asset("/Game/LostForest/Materials/MI_Metal")
red = unreal.load_asset("/Game/Forest/Materials/MI_Glow_Red")
SLOT = {"Bubble": M_BUB, "Metal": metal, "Red": red, "Glass": M_GLASS, "Liquid": M_LIQ, "Flesh": M_SPEC, "Eye": metal, "Screen": M_SCREEN}

for f in sorted(os.listdir(SRC)):
    if not f.endswith(".fbx"):
        continue
    name = f[:-4]
    t = unreal.AssetImportTask()
    t.filename = os.path.join(SRC, f)
    t.destination_path, t.destination_name = DEST, name
    t.replace_existing, t.automated, t.save = True, True, False
    opt = unreal.FbxImportUI()
    opt.import_mesh = True
    opt.import_materials = False
    opt.import_textures = False
    opt.import_as_skeletal = False
    opt.static_mesh_import_data.combine_meshes = True
    opt.static_mesh_import_data.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    opt.static_mesh_import_data.auto_generate_collision = False
    opt.static_mesh_import_data.vertex_color_import_option = unreal.VertexColorImportOption.REPLACE
    t.options = opt
    T.import_asset_tasks([t])
    sm = unreal.load_asset(DEST + "/" + name)
    mats = list(sm.get_editor_property("static_materials"))
    for i, s in enumerate(mats):
        slot = str(s.get_editor_property("material_slot_name")).split(".")[0]
        if slot in SLOT:
            sm.set_material(i, SLOT[slot])
    A.save_loaded_asset(sm)
    print("MESH", name, [str(s.get_editor_property("material_slot_name")) for s in mats],
          sm.get_bounding_box().max - sm.get_bounding_box().min)
print("LAB_IMPORT_DONE")
