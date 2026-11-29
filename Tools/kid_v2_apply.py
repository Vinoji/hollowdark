"""Boy v2 on BP_SideScrollingCharacter: re-import the new scarf (the head is re-imported by kid_hair.py, run it first),
softer eyes, stronger scarf flutter, plain red patch on the outfit, the skinned outfit on, the old rigid shells off.
Run in the editor after kid_outfit_import.py and kid_hair.py: Tools/ue_run.py Tools/kid_v2_apply.py"""
import os
import unreal

A = unreal.EditorAssetLibrary
M = unreal.MaterialEditingLibrary
T = unreal.AssetToolsHelpers.get_asset_tools()
SRC = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), "KidProps")
MATS = "/Game/Kid/Materials"

t = unreal.AssetImportTask()
t.filename, t.destination_path = os.path.join(SRC, "SM_Kid_Scarf.fbx"), "/Game/Kid"
t.automated = t.replace_existing = t.save = True
o = unreal.FbxImportUI()
o.import_mesh, o.import_materials, o.import_textures, o.import_as_skeletal = True, False, False, False
o.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
d = o.static_mesh_import_data
d.combine_meshes = True
d.import_uniform_scale = 100.0
d.auto_generate_collision = False
d.build_nanite = False
d.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
d.vertex_color_import_option = unreal.VertexColorImportOption.REPLACE
t.options = o
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
try:
    T.import_asset_tasks([t])
finally:
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 1")


def inst(name, parent, vecs=None, scalars=None):
    path = MATS + "/" + name
    mi = unreal.load_asset(path) or T.create_asset(name, MATS, unreal.MaterialInstanceConstant,
                                                   unreal.MaterialInstanceConstantFactoryNew())
    M.set_material_instance_parent(mi, parent)
    for k, v in (vecs or {}).items():
        M.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*v))
    for k, v in (scalars or {}).items():
        M.set_material_instance_scalar_parameter_value(mi, k, v)
    A.save_loaded_asset(mi)
    return mi


def scarf_material():
    """M_Kid_Scarf2: red cloth; WPO = travelling flutter waves * Flutter + the child's movement spring
    (MPC_Hollow.HairOffset, trails when he runs, lifts when he falls, swings when he stops) * Trail, both scaled by
    vertex colour R (0 at the neck -> 1 at the tail tips)."""
    path = MATS + "/M_Kid_Scarf2"
    m = unreal.load_asset(path) if A.does_asset_exist(path) else None
    if m:
        M.delete_all_material_expressions(m)
    else:
        m = T.create_asset("M_Kid_Scarf2", MATS, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("two_sided", True)
    E = unreal.MaterialProperty

    def n(cls, x, y, **kw):
        e = M.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
        for k, v in kw.items():
            e.set_editor_property(k, v)
        return e

    def ln(a, b, pin, out=""):
        M.connect_material_expressions(a, out, b, pin)

    col = n("VectorParameter", -600, -300, parameter_name="Color", default_value=unreal.LinearColor(0.55, 0.015, 0.012, 1))
    M.connect_material_property(col, "", E.MP_BASE_COLOR)
    gl = n("Multiply", -350, -150)
    ln(col, gl, "A"); ln(n("ScalarParameter", -600, -100, parameter_name="Glow", default_value=0.6), gl, "B")
    M.connect_material_property(gl, "", E.MP_EMISSIVE_COLOR)
    M.connect_material_property(n("Constant", -350, 0, r=0.6), "", E.MP_ROUGHNESS)
    vc = n("VertexColor", -1600, 300)
    r = n("ComponentMask", -1450, 300, r=True, g=False, b=False, a=False)
    ln(vc, r, "")
    tm = n("Time", -1600, 500)

    def wave(speed, k, x, y, cos=False):
        ts = n("Multiply", x, y, const_b=speed); ln(tm, ts, "A")
        rk = n("Multiply", x, y + 80, const_b=k); ln(r, rk, "A")
        sb = n("Subtract", x + 150, y + 40); ln(ts, sb, "A"); ln(rk, sb, "B")
        s = n("Cosine" if cos else "Sine", x + 300, y + 40, period=6.283185); ln(sb, s, "")
        return s
    w1 = wave(9.0, 6.0, -1300, 450)
    w2 = wave(6.5, 4.5, -1300, 650, cos=True)
    xy = n("AppendVector", -850, 500); ln(n("Constant", -1000, 420, r=0.0), xy, "A"); ln(w1, xy, "B")
    xyz = n("AppendVector", -700, 550); ln(xy, xyz, "A"); ln(w2, xyz, "B")
    fl = n("Multiply", -550, 550); ln(xyz, fl, "A")
    ln(n("ScalarParameter", -700, 700, parameter_name="Flutter", default_value=4.5), fl, "B")
    cp = n("CollectionParameter", -1000, 850)
    cp.set_editor_property("collection", unreal.load_asset("/Game/Forest/Materials/MPC_Hollow"))
    cp.set_editor_property("parameter_name", "HairOffset")
    off = n("ComponentMask", -850, 850, r=True, g=True, b=True, a=False); ln(cp, off, "")
    tr = n("Multiply", -700, 850); ln(off, tr, "A")
    ln(n("ScalarParameter", -850, 980, parameter_name="Trail", default_value=1.6), tr, "B")
    tot = n("Add", -400, 650); ln(fl, tot, "A"); ln(tr, tot, "B")
    wpo = n("Multiply", -250, 600); ln(tot, wpo, "A"); ln(r, wpo, "B")
    M.connect_material_property(wpo, "", E.MP_WORLD_POSITION_OFFSET)
    M.recompile_material(m)
    A.save_loaded_asset(m)
    return m


# scarf: restrained flutter + secondary motion from his movement
scarf_mi = inst("MI_Kid_Scarf", scarf_material(), scalars={"Flutter": 4.5, "Trail": 1.6})
sc = unreal.load_asset("/Game/Kid/SM_Kid_Scarf")
sc.set_material(0, scarf_mi)
A.save_loaded_asset(sc)
# eyes: same white, softer glow
eyes = unreal.load_asset(MATS + "/MI_Kid_Eyes")
M.set_material_instance_scalar_parameter_value(eyes, "Strength", 10.0)
A.save_loaded_asset(eyes)
# the red patch on the sleeve: plain red (the scarf material would flutter it)
accent = inst("MI_KidO_Accent", unreal.load_asset("/Game/Forest/Materials/M_Silhouette"),
              {"Color": (0.68, 0.019, 0.045, 1)}, {"Roughness": 0.6, "Specular": 0.3})
outfit = unreal.load_asset("/Game/Kid/SKM_Kid_Outfit")
mats = outfit.get_editor_property("materials")
for m in mats:
    if str(m.material_slot_name).startswith("Accent"):
        m.material_interface = accent
outfit.set_editor_property("materials", mats)
A.save_loaded_asset(outfit)

bp = unreal.load_asset("/Game/Variant_SideScrolling/Blueprints/BP_SideScrollingCharacter")
cdo = unreal.get_default_object(bp.generated_class())
cdo.set_editor_property("outfit_mesh", outfit)
cdo.set_editor_property("extra_parts", [])
unreal.SideScrollingCharacter.use_kid_retargeting(outfit.skeleton)   # bone lengths from the child mesh
A.save_loaded_asset(outfit.skeleton)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
A.save_loaded_asset(bp)
print("KID_V2_DONE", cdo.get_editor_property("outfit_mesh").get_name(), len(cdo.get_editor_property("extra_parts")))
