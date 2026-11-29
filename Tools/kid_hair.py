"""The hero's hair moves: re-import SM_Kid_Head (Tools/blender_kid.py now paints vertex colour R = 0 on the skull ..
1 at the hair tips) and give its dark slot M_Kid_Hair - the head's black silhouette plus a world position offset of
MPC_Hollow.HairOffset * R (the hair spring the child computes in C++: trails when he runs, lifts when he falls,
bounces when he stops or lands) and a faint breeze. Run in the editor after forest_atmo_import.py (it makes MPC_Hollow)."""
import os
import unreal

A = unreal.EditorAssetLibrary
M = unreal.MaterialEditingLibrary
T = unreal.AssetToolsHelpers.get_asset_tools()
E = unreal.MaterialProperty
SRC = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), "KidProps")
DST, MATS = "/Game/Kid/Meshes", "/Game/Kid/Materials"
head_path = [p for p in A.list_assets("/Game/Kid", recursive=True) if p.split(".")[-1] == "SM_Kid_Head"][0]
DST = head_path.rsplit("/", 1)[0]
MATS = unreal.load_asset("/Game/Kid/Materials/MI_Kid_Head").get_path_name().rsplit("/", 1)[0]
MPC = unreal.load_asset("/Game/Forest/Materials/MPC_Hollow")
# second, looser hair spring (C++ writes HairOffset2); each clump mixes the two by its vertex colour G
_vecs = list(MPC.get_editor_property("vector_parameters"))
if "HairOffset2" not in {str(v.get_editor_property("parameter_name")) for v in _vecs}:
    _v = unreal.CollectionVectorParameter()
    _v.set_editor_property("parameter_name", "HairOffset2")
    _v.set_editor_property("default_value", unreal.LinearColor(0, 0, 0, 0))
    _vecs.append(_v)
    MPC.set_editor_property("vector_parameters", _vecs)
    A.save_loaded_asset(MPC)

t = unreal.AssetImportTask()
t.filename, t.destination_path = os.path.join(SRC, "SM_Kid_Head.fbx"), DST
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


def node(m, cls, x, y, **props):
    n = M.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
    for k, v in props.items():
        n.set_editor_property(k, v)
    return n


def link(a, b, pin, out=""):
    M.connect_material_expressions(a, out, b, pin)


path = MATS + "/M_Kid_Hair"
m = unreal.load_asset(path) if A.does_asset_exist(path) else None
if m:
    M.delete_all_material_expressions(m)
else:
    m = T.create_asset("M_Kid_Hair", MATS, unreal.Material, unreal.MaterialFactoryNew())
m.set_editor_property("two_sided", True)
M.connect_material_property(node(m, "VectorParameter", -500, -300, parameter_name="Color",
                                 default_value=unreal.LinearColor(0.0033, 0.0048, 0.007, 1)), "", E.MP_BASE_COLOR)
M.connect_material_property(node(m, "ScalarParameter", -500, -100, parameter_name="Roughness", default_value=0.65), "", E.MP_ROUGHNESS)
M.connect_material_property(node(m, "ScalarParameter", -500, 0, parameter_name="Specular", default_value=0.35), "", E.MP_SPECULAR)
cp = node(m, "CollectionParameter", -1500, 300)
cp.set_editor_property("collection", MPC)
cp.set_editor_property("parameter_name", "HairOffset")
cp2 = node(m, "CollectionParameter", -1500, 150)
cp2.set_editor_property("collection", MPC)
cp2.set_editor_property("parameter_name", "HairOffset2")
vc = node(m, "VertexColor", -1500, 500)
gsel = node(m, "ComponentMask", -1500, 620, r=False, g=True, b=False, a=False)
link(vc, gsel, "")
mix = node(m, "LinearInterpolate", -1400, 250)
link(cp, mix, "A"); link(cp2, mix, "B"); link(gsel, mix, "Alpha")
off = node(m, "ComponentMask", -1300, 300, r=True, g=True, b=True, a=False)
link(mix, off, "")
wgt = node(m, "ComponentMask", -1300, 500, r=True, g=False, b=False, a=False)
link(vc, wgt, "")
sc = node(m, "Multiply", -1100, 300)
link(off, sc, "A"); link(node(m, "ScalarParameter", -1300, 180, parameter_name="HairScale", default_value=0.75), sc, "B")
# faint breeze so the spikes are never dead still: x sways with time and height
tm = node(m, "Time", -1500, 700)
wp = node(m, "WorldPosition", -1500, 800)
wz = node(m, "ComponentMask", -1300, 800, r=False, g=False, b=True, a=False)
link(wp, wz, "")
zs = node(m, "Multiply", -1150, 800, const_b=0.05)
link(wz, zs, "A")
ph = node(m, "Add", -1000, 720)
link(tm, ph, "A"); link(zs, ph, "B")
sn = node(m, "Sine", -850, 720, period=2.6)
link(ph, sn, "")
br = node(m, "Multiply", -700, 720)
link(sn, br, "A"); link(node(m, "ScalarParameter", -900, 880, parameter_name="Breeze", default_value=0.35), br, "B")
bx = node(m, "AppendVector", -550, 720)
link(br, bx, "A"); link(node(m, "Constant", -700, 860, r=0.0), bx, "B")
bxyz = node(m, "AppendVector", -400, 720)
link(bx, bxyz, "A"); link(node(m, "Constant", -550, 880, r=0.0), bxyz, "B")
tot = node(m, "Add", -250, 450)
link(sc, tot, "A"); link(bxyz, tot, "B")
wpo = node(m, "Multiply", -100, 450)
link(tot, wpo, "A"); link(wgt, wpo, "B")
M.connect_material_property(wpo, "", E.MP_WORLD_POSITION_OFFSET)
M.recompile_material(m)
A.save_loaded_asset(m)

head = unreal.load_asset(head_path)
eyes = unreal.load_asset(MATS + "/MI_Kid_Eyes")
for i, s in enumerate(head.static_materials):
    head.set_material(i, eyes if "Glow" in str(s.material_slot_name) else m)
A.save_loaded_asset(head)
print("KID_HAIR_DONE", head_path, [str(s.material_slot_name) for s in head.static_materials])
