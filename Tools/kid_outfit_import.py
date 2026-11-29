"""Import Saved/KidOutfit/SKM_Kid_Outfit.fbx as a skeletal mesh on SK_Mannequin (/Game/Kid/SKM_Kid_Outfit), give it
the boy's palette, and compare its reference pose with the body mesh (must match for the animations).
Run in the editor: Tools/ue_run.py Tools/kid_outfit_import.py"""
import os
import unreal

A = unreal.EditorAssetLibrary
T = unreal.AssetToolsHelpers.get_asset_tools()
M = unreal.MaterialEditingLibrary
SRC = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), "KidOutfit",
                   "SKM_Kid_Outfit.fbx")
DST, MATS = "/Game/Kid", "/Game/Kid/Materials"
SKEL = unreal.load_asset("/Game/Characters/Mannequins/Meshes/SK_Mannequin")

t = unreal.AssetImportTask()
t.filename, t.destination_path = SRC, DST
t.automated = t.replace_existing = t.save = True
o = unreal.FbxImportUI()
o.import_mesh, o.import_materials, o.import_textures, o.import_animations = True, False, False, False
o.import_as_skeletal = True
o.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH
o.skeleton = SKEL
o.create_physics_asset = False
d = o.skeletal_mesh_import_data
d.normal_import_method = unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
t.options = o
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
try:
    T.import_asset_tasks([t])
finally:
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 1")
print("IMPORTED", t.imported_object_paths)

sil = unreal.load_asset("/Game/Forest/Materials/M_Silhouette")


def inst(name, rgb, rough=0.8, spec=0.25):
    path = MATS + "/" + name
    mi = unreal.load_asset(path) or T.create_asset(name, MATS, unreal.MaterialInstanceConstant,
                                                   unreal.MaterialInstanceConstantFactoryNew())
    M.set_material_instance_parent(mi, sil)
    M.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1))
    M.set_material_instance_scalar_parameter_value(mi, "Roughness", rough)
    M.set_material_instance_scalar_parameter_value(mi, "Specular", spec)
    A.save_loaded_asset(mi)
    return mi


def lin(hexs, k=1.0):
    """sRGB hex -> linear, times k (the world is very dark; M_Silhouette colours are linear)"""
    c = [int(hexs[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return [k * (x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c]


PAL = {"Jacket": inst("MI_KidO_Jacket", lin("2B313B")), "Trim": inst("MI_KidO_Trim", lin("565F6E")),
       "Pants": inst("MI_KidO_Pants", lin("1E222A")), "Skin": inst("MI_KidO_Skin", lin("0B0D13"), 0.65, 0.35),
       "Boot": inst("MI_KidO_Boot", lin("4A3A2E")), "Sole": inst("MI_KidO_Sole", lin("141210"), 0.9, 0.2),
       "Accent": unreal.load_asset(MATS + "/M_Kid_Scarf"), "Bag": inst("MI_KidO_Bag", lin("6B5442"), 0.75, 0.3)}
sk = unreal.load_asset(DST + "/SKM_Kid_Outfit")
mats = sk.get_editor_property("materials")
for m in mats:
    slot = str(m.material_slot_name)
    for k, v in PAL.items():
        if slot.startswith(k):
            m.material_interface = v
sk.set_editor_property("materials", mats)
A.save_loaded_asset(sk)

# reference pose check against the body
body = unreal.load_asset("/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple")
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
res = []
for mesh in (body, sk):
    a = EAS.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(0, 0, -60000))
    c = a.skeletal_mesh_component
    c.set_skeletal_mesh_asset(mesh)
    res.append({n: c.get_socket_transform(n, unreal.RelativeTransformSpace.RTS_PARENT_BONE_SPACE)
                for n in ("root", "pelvis", "spine_03", "head", "upperarm_l", "lowerarm_l", "hand_l", "thigh_r",
                          "calf_r", "foot_r", "ball_r", "middle_01_l")})
    print("BONES", mesh.get_name(), c.get_num_bones())
    a.destroy_actor()
worst = 0.0
for n in res[0]:
    a, b = res[0][n], res[1][n]
    dp = (a.translation - b.translation).length()
    dr = unreal.MathLibrary.quat_angular_distance(a.rotation, b.rotation) if hasattr(unreal.MathLibrary, "quat_angular_distance") else \
        (a.rotation.rotator() - b.rotation.rotator()).get_manhattan_distance(unreal.Rotator()) if False else 0
    ra, rb = a.rotation.rotator(), b.rotation.rotator()
    print("CMP", n, round(dp, 3), [round(x, 1) for x in (ra.roll, ra.pitch, ra.yaw)], [round(x, 1) for x in (rb.roll, rb.pitch, rb.yaw)],
          [round(x, 3) for x in b.scale3d.to_tuple()])
print("OUTFIT_IMPORT_DONE", [str(m.material_slot_name) for m in sk.get_editor_property("materials")])
