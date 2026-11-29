"""Boy v4 (silhouette pass): new head (soft swept mop + cowlick, bigger eyes) and wider scarf from Blender
(Tools/blender_kid.py, Tools/blender_kid_scarf_rig.py), plus a faint cold moonlight rim on his outline so he separates
from the dark swamp. Re-imports SM_Kid_Head via kid_hair.py (keeps the hair spring), SK_Kid_ScarfRig in place
(same bones - the C++ cloth sim is unchanged), builds M_KidRim and puts the outfit/body instances on it.
v3 files are kept in Saved/KidProps/v3_backup. Run in the editor: Tools/ue_run.py Tools/kid_v4_apply.py"""
import os
import unreal

A = unreal.EditorAssetLibrary
M = unreal.MaterialEditingLibrary
T = unreal.AssetToolsHelpers.get_asset_tools()
E = unreal.MaterialProperty
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
MATS = "/Game/Kid/Materials"
RIM_COLOR = unreal.LinearColor(0.26, 0.40, 0.48, 1)
RIM = 0.2                        # v6: thinner, dimmer edge (0.32 lit every facet grey)

# ---------------------------------------------------------------- head (reimport + hair material, existing tool)
exec(open(os.path.join(ROOT, "Tools", "kid_hair.py"), encoding="utf-8").read())

# ---------------------------------------------------------------- scarf rig (reimport onto the same skeleton)
src = os.path.join(ROOT, "Saved", "KidProps", "SK_Kid_ScarfRig.fbx")
t = unreal.AssetImportTask()
t.filename, t.destination_path = src, "/Game/Kid"
t.automated = t.replace_existing = t.save = True
o = unreal.FbxImportUI()
o.import_mesh, o.import_materials, o.import_textures, o.import_animations = True, False, False, False
o.import_as_skeletal = True
o.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH
o.create_physics_asset = False
o.skeleton = unreal.load_asset("/Game/Kid/SK_Kid_ScarfRig_Skeleton")
d = o.skeletal_mesh_import_data
d.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
d.vertex_color_import_option = unreal.VertexColorImportOption.REPLACE
t.options = o
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
try:
    T.import_asset_tasks([t])
finally:
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 1")
rig = unreal.load_asset("/Game/Kid/SK_Kid_ScarfRig")
smi = unreal.load_asset(MATS + "/MI_Kid_Scarf")
new = []
for s in rig.get_editor_property("materials"):
    k = unreal.SkeletalMaterial()
    k.set_editor_property("material_interface", smi)
    k.set_editor_property("material_slot_name", s.material_slot_name)
    new.append(k)
rig.set_editor_property("materials", new)
A.save_loaded_asset(rig)


# ---------------------------------------------------------------- rim light
def add_rim(m, x=-600, y=500):
    fr = M.create_material_expression(m, unreal.MaterialExpressionFresnel, x, y)
    fr.set_editor_property("exponent", 4.5)
    fr.set_editor_property("base_reflect_fraction", 0.0)
    rc = M.create_material_expression(m, unreal.MaterialExpressionVectorParameter, x, y + 150)
    rc.set_editor_property("parameter_name", "RimColor")
    rc.set_editor_property("default_value", RIM_COLOR)
    rs = M.create_material_expression(m, unreal.MaterialExpressionScalarParameter, x, y + 300)
    rs.set_editor_property("parameter_name", "Rim")
    rs.set_editor_property("default_value", RIM)
    a = M.create_material_expression(m, unreal.MaterialExpressionMultiply, x + 200, y + 80)
    M.connect_material_expressions(fr, "", a, "A")
    M.connect_material_expressions(rc, "", a, "B")
    b = M.create_material_expression(m, unreal.MaterialExpressionMultiply, x + 350, y + 150)
    M.connect_material_expressions(a, "", b, "A")
    M.connect_material_expressions(rs, "", b, "B")
    M.connect_material_property(b, "", E.MP_EMISSIVE_COLOR)


path = MATS + "/M_KidRim"
rim = unreal.load_asset(path) if A.does_asset_exist(path) else None
if rim:
    M.delete_all_material_expressions(rim)
else:
    rim = T.create_asset("M_KidRim", MATS, unreal.Material, unreal.MaterialFactoryNew())
col = M.create_material_expression(rim, unreal.MaterialExpressionVectorParameter, -600, -200)
col.set_editor_property("parameter_name", "Color")
col.set_editor_property("default_value", unreal.LinearColor(0.02, 0.025, 0.035, 1))
M.connect_material_property(col, "", E.MP_BASE_COLOR)
for i, (n, v, p) in enumerate((("Roughness", 0.8, E.MP_ROUGHNESS), ("Specular", 0.25, E.MP_SPECULAR))):
    sp = M.create_material_expression(rim, unreal.MaterialExpressionScalarParameter, -600, i * 100)
    sp.set_editor_property("parameter_name", n)
    sp.set_editor_property("default_value", v)
    M.connect_material_property(sp, "", p)
add_rim(rim)
M.recompile_material(rim)
A.save_loaded_asset(rim)
moved = []
for n in ("MI_KidO_Jacket", "MI_KidO_Pants", "MI_KidO_Skin", "MI_KidO_Boot", "MI_KidO_Trim", "MI_KidO_Bag",
          "MI_KidO_Sole", "MI_KidO_Accent", "MI_Kid_Body", "MI_Kid_Head"):
    mi = unreal.load_asset(MATS + "/" + n)
    if mi:
        M.set_material_instance_parent(mi, rim)
        A.save_loaded_asset(mi)
        moved.append(n)

# the hair material (rebuilt by kid_hair.py above) gets the same rim
hair = unreal.load_asset(MATS + "/M_Kid_Hair")
add_rim(hair, -600, 1000)
M.recompile_material(hair)
A.save_loaded_asset(hair)
print("KID_V4_DONE rim on", moved)
