"""Import the hero's head + scarf (Saved/KidProps), make their materials, and work out how they sit on the mannequin.
Writes Saved/kid_offsets.json: for each part, the socket and the relative transform (socket space) that puts the part
upright, facing the character's forward, at its final world size when the body mesh is scaled by KID_SCALE.
Run inside the Hollowlight editor: Tools/ue_run.py Tools/kid_import.py"""
import json
import os
import unreal

A = unreal.EditorAssetLibrary
M = unreal.MaterialEditingLibrary
T = unreal.AssetToolsHelpers.get_asset_tools()
SRC = os.path.join(unreal.Paths.project_saved_dir(), "KidProps")
DST, MATS = "/Game/Kid", "/Game/Kid/Materials"
KID_SCALE = 0.52
A.make_directory(DST)
A.make_directory(MATS)


def material(name, build):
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


def instance(name, parent, vecs=None, scalars=None):
    path = MATS + "/" + name
    inst = unreal.load_asset(path) or T.create_asset(name, MATS, unreal.MaterialInstanceConstant,
                                                     unreal.MaterialInstanceConstantFactoryNew())
    M.set_material_instance_parent(inst, parent)
    for k, v in (vecs or {}).items():
        M.set_material_instance_vector_parameter_value(inst, k, unreal.LinearColor(*v))
    for k, v in (scalars or {}).items():
        M.set_material_instance_scalar_parameter_value(inst, k, v)
    A.save_loaded_asset(inst)
    return inst


def expr(m, cls, x, y, **props):
    n = M.create_material_expression(m, cls, x, y)
    for k, v in props.items():
        n.set_editor_property(k, v)
    return n


def build_scarf(m):
    """Red cloth that flutters: vertex colour R (0 at the neck, 1 at the tips) scales a travelling wave."""
    m.set_editor_property("two_sided", True)
    col = expr(m, unreal.MaterialExpressionVectorParameter, -600, -200, parameter_name="Color",
               default_value=unreal.LinearColor(0.55, 0.015, 0.012, 1))
    M.connect_material_property(col, "", unreal.MaterialProperty.MP_BASE_COLOR)
    glow = expr(m, unreal.MaterialExpressionMultiply, -350, -50)
    M.connect_material_expressions(col, "", glow, "A")
    M.connect_material_expressions(expr(m, unreal.MaterialExpressionScalarParameter, -600, 0, parameter_name="Glow",
                                        default_value=0.6), "", glow, "B")
    M.connect_material_property(glow, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    M.connect_material_property(expr(m, unreal.MaterialExpressionConstant, -300, 100, r=0.55), "",
                                unreal.MaterialProperty.MP_ROUGHNESS)
    vc = expr(m, unreal.MaterialExpressionVertexColor, -1300, 400)
    t = expr(m, unreal.MaterialExpressionTime, -1300, 600)
    def wave(speed, k, x, y, cos=False):
        ts = expr(m, unreal.MaterialExpressionMultiply, x, y, const_b=speed)
        M.connect_material_expressions(t, "", ts, "A")
        rk = expr(m, unreal.MaterialExpressionMultiply, x, y + 100, const_b=k)
        M.connect_material_expressions(vc, "R", rk, "A")
        sub = expr(m, unreal.MaterialExpressionSubtract, x + 150, y + 50)
        M.connect_material_expressions(ts, "", sub, "A")
        M.connect_material_expressions(rk, "", sub, "B")
        s = expr(m, unreal.MaterialExpressionCosine if cos else unreal.MaterialExpressionSine, x + 300, y + 50,
                 period=6.283185)
        M.connect_material_expressions(sub, "", s, "")
        return s
    w1 = wave(11.0, 7.0, -1100, 400)
    w2 = wave(8.0, 5.0, -1100, 650, cos=True)
    zero = expr(m, unreal.MaterialExpressionConstant, -700, 900)
    xy = expr(m, unreal.MaterialExpressionAppendVector, -650, 500)
    M.connect_material_expressions(zero, "", xy, "A")
    M.connect_material_expressions(w1, "", xy, "B")
    xyz = expr(m, unreal.MaterialExpressionAppendVector, -500, 550)
    M.connect_material_expressions(xy, "", xyz, "A")
    M.connect_material_expressions(w2, "", xyz, "B")
    amp = expr(m, unreal.MaterialExpressionMultiply, -350, 550)
    M.connect_material_expressions(xyz, "", amp, "A")
    ra = expr(m, unreal.MaterialExpressionMultiply, -500, 750)
    M.connect_material_expressions(vc, "R", ra, "A")
    M.connect_material_expressions(expr(m, unreal.MaterialExpressionScalarParameter, -700, 800,
                                        parameter_name="Flutter", default_value=4.0), "", ra, "B")
    M.connect_material_expressions(ra, "", amp, "B")
    M.connect_material_property(amp, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)


def build_additive_fade(m, ring):
    """Additive unlit water light: Color * Strength * Fade (* a soft ring from the UVs for ripples)."""
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    m.set_editor_property("two_sided", True)
    col = expr(m, unreal.MaterialExpressionVectorParameter, -900, -200, parameter_name="Color",
               default_value=unreal.LinearColor(0.55, 0.68, 0.85, 1))
    k = expr(m, unreal.MaterialExpressionMultiply, -650, -100)
    M.connect_material_expressions(col, "", k, "A")
    M.connect_material_expressions(expr(m, unreal.MaterialExpressionScalarParameter, -900, 0,
                                        parameter_name="Strength", default_value=1.4 if ring else 1.0), "", k, "B")
    f = expr(m, unreal.MaterialExpressionMultiply, -450, 0)
    M.connect_material_expressions(k, "", f, "A")
    M.connect_material_expressions(expr(m, unreal.MaterialExpressionScalarParameter, -900, 150,
                                        parameter_name="Fade", default_value=1.0), "", f, "B")
    out = f
    if ring:
        # d = distance(uv, 0.5) * 2 ; ring = saturate(1 - |d - 0.78| / 0.1) ^ 1.5, plus a faint inner ring
        tc = expr(m, unreal.MaterialExpressionTextureCoordinate, -1500, 400)
        c5 = expr(m, unreal.MaterialExpressionConstant2Vector, -1500, 550, r=0.5, g=0.5)
        dist = expr(m, unreal.MaterialExpressionDistance, -1350, 450)
        M.connect_material_expressions(tc, "", dist, "A")
        M.connect_material_expressions(c5, "", dist, "B")
        d2 = expr(m, unreal.MaterialExpressionMultiply, -1220, 450, const_b=2.0)
        M.connect_material_expressions(dist, "", d2, "A")
        def band(center, width, x, y):
            sub = expr(m, unreal.MaterialExpressionSubtract, x, y, const_b=center)
            M.connect_material_expressions(d2, "", sub, "A")
            ab = expr(m, unreal.MaterialExpressionAbs, x + 120, y)
            M.connect_material_expressions(sub, "", ab, "")
            dv = expr(m, unreal.MaterialExpressionDivide, x + 240, y, const_b=width)
            M.connect_material_expressions(ab, "", dv, "A")
            om = expr(m, unreal.MaterialExpressionOneMinus, x + 360, y)
            M.connect_material_expressions(dv, "", om, "")
            sat = expr(m, unreal.MaterialExpressionSaturate, x + 480, y)
            M.connect_material_expressions(om, "", sat, "")
            return sat
        r1 = band(0.78, 0.1, -1100, 400)
        r2 = band(0.5, 0.07, -1100, 600)
        r2h = expr(m, unreal.MaterialExpressionMultiply, -500, 600, const_b=0.45)
        M.connect_material_expressions(r2, "", r2h, "A")
        both = expr(m, unreal.MaterialExpressionAdd, -380, 500)
        M.connect_material_expressions(r1, "", both, "A")
        M.connect_material_expressions(r2h, "", both, "B")
        out = expr(m, unreal.MaterialExpressionMultiply, -250, 200)
        M.connect_material_expressions(f, "", out, "A")
        M.connect_material_expressions(both, "", out, "B")
    M.connect_material_property(out, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)


# ---------------------------------------------------------------- import (legacy FBX importer, keep facets + colours)
tasks = []
for f in ("SM_Kid_Head.fbx", "SM_Kid_Scarf.fbx", "SM_Kid_Splash.fbx", "SM_Kid_Backpack.fbx", "SM_Kid_Glove.fbx",
          "SM_Kid_Boot.fbx", "SM_Kid_Pocket.fbx", "SM_Kid_Limb.fbx", "SM_Kid_Torso.fbx"):
    t = unreal.AssetImportTask()
    t.filename = os.path.join(SRC, f)
    t.destination_path = DST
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
    tasks.append(t)
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
try:
    T.import_asset_tasks(tasks)
finally:
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 1")

sil = unreal.load_asset("/Game/Forest/Materials/M_Silhouette")
glow = unreal.load_asset("/Game/Forest/Materials/M_Glow")
body = instance("MI_Kid_Body", sil, {"Color": (0.027, 0.031, 0.039, 1)}, {"Roughness": 0.7, "Specular": 0.3})
skin = instance("MI_Kid_Head", sil, {"Color": (0.0033, 0.0048, 0.007, 1)}, {"Roughness": 0.65, "Specular": 0.35})
eyes = instance("MI_Kid_Eyes", glow, {"Color": (0.92, 0.97, 1.0, 1)}, {"Strength": 25})
scarf = material("M_Kid_Scarf", build_scarf)
head = unreal.load_asset(DST + "/SM_Kid_Head")
for i, s in enumerate(head.static_materials):
    head.set_material(i, eyes if "Glow" in str(s.material_slot_name) else skin)
A.save_loaded_asset(head)
material("M_Ripple", lambda m: build_additive_fade(m, True))
splash_mat = material("M_Splash", lambda m: build_additive_fade(m, False))
sp = unreal.load_asset(DST + "/SM_Kid_Splash")
sp.set_material(0, splash_mat)
A.save_loaded_asset(sp)
gear = instance("MI_Kid_Gear", sil, {"Color": (0.03, 0.022, 0.016, 1)}, {"Roughness": 0.75, "Specular": 0.25})
cloth2 = instance("MI_Kid_Cloth2", sil, {"Color": (0.05, 0.055, 0.066, 1)}, {"Roughness": 0.8, "Specular": 0.25})
metal = instance("MI_Kid_Metal", sil, {"Color": (0.25, 0.24, 0.2, 1)}, {"Roughness": 0.35, "Specular": 0.8})
sole = instance("MI_Kid_Sole", sil, {"Color": (0.006, 0.006, 0.006, 1)}, {"Roughness": 0.9, "Specular": 0.2})
for nm, mats in (("SM_Kid_Backpack", (gear, metal)), ("SM_Kid_Glove", (gear,)), ("SM_Kid_Boot", (gear, sole)),
                 ("SM_Kid_Pocket", (cloth2,)), ("SM_Kid_Limb", (body,)), ("SM_Kid_Torso", (body,))):
    sm = unreal.load_asset(DST + "/" + nm)
    for i in range(len(sm.static_materials)):
        sm.set_material(i, mats[min(i, len(mats) - 1)])
    A.save_loaded_asset(sm)
sc = unreal.load_asset(DST + "/SM_Kid_Scarf")
sc.set_material(0, scarf)
A.save_loaded_asset(sc)

# ---------------------------------------------------------------- where do head + scarf go on the mannequin?
bp = unreal.load_asset("/Game/Variant_SideScrolling/Blueprints/BP_SideScrollingCharacter")
cdo = unreal.get_default_object(bp.generated_class())
skm = cdo.get_editor_property("mesh").get_editor_property("skeletal_mesh_asset")
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
probe = EAS.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(0, 0, -50000))
pc = probe.skeletal_mesh_component
pc.set_skeletal_mesh_asset(skm)


def offset(socket, up, fwd):
    """Part transform relative to the socket: upright, facing mesh +Y (= character forward), final size after the
    body is scaled by KID_SCALE. up/fwd are nudges in centimetres of final world size."""
    s = pc.get_socket_transform(socket, unreal.RelativeTransformSpace.RTS_COMPONENT)
    loc = s.translation + unreal.Vector(0, fwd / KID_SCALE, up / KID_SCALE)
    want = unreal.Transform(loc, unreal.Rotator(0, 0, 90), unreal.Vector(1, 1, 1) / KID_SCALE)
    rel = unreal.MathLibrary.compose_transforms(want, unreal.MathLibrary.invert_transform(s))
    r = rel.rotation.rotator()
    return {"socket": socket, "loc": list(rel.translation.to_tuple()), "rot": [r.roll, r.pitch, r.yaw],
            "scale": list(rel.scale3d.to_tuple()), "socket_cs": list(s.translation.to_tuple())}


def cs(name):
    return pc.get_socket_transform(name, unreal.RelativeTransformSpace.RTS_COMPONENT).translation


def has(name):
    return pc.does_socket_exist(name)


def place(mesh, socket, loc, scale_z=1.0, yaw=90.0):
    """Part placed at component-space loc (unscaled mesh units), upright, part +X = character forward."""
    s = pc.get_socket_transform(socket, unreal.RelativeTransformSpace.RTS_COMPONENT)
    want = unreal.Transform(loc, unreal.Rotator(0, 0, yaw), unreal.Vector(1, 1, scale_z) / KID_SCALE)
    rel = unreal.MathLibrary.compose_transforms(want, unreal.MathLibrary.invert_transform(s))
    r = rel.rotation.rotator()
    return {"mesh": DST + "/" + mesh, "socket": socket, "loc": list(rel.translation.to_tuple()),
            "rot": [r.roll, r.pitch, r.yaw], "scale": list(rel.scale3d.to_tuple())}


def shell(mesh, socket, a, b, rx, ry, up=False):
    """Sleeve / trouser / jacket shell from joint a to joint b (component space). rx, ry = final radii in cm
    (rx front-back, ry sideways). Limb shells hang from a toward b (-Z); the jacket grows from a toward b (+Z)."""
    d = b - a
    L = d.length()
    z = d.normal() if up else (d * -1.0).normal()
    rot = unreal.MathLibrary.make_rot_from_zx(z, unreal.Vector(0, 1, 0))
    s = pc.get_socket_transform(socket, unreal.RelativeTransformSpace.RTS_COMPONENT)
    want = unreal.Transform(a, rot, unreal.Vector(rx / 100.0 / KID_SCALE, ry / 100.0 / KID_SCALE, L / 100.0))
    rel = unreal.MathLibrary.compose_transforms(want, unreal.MathLibrary.invert_transform(s))
    r = rel.rotation.rotator()
    return {"mesh": DST + "/" + mesh, "socket": socket, "loc": list(rel.translation.to_tuple()),
            "rot": [r.roll, r.pitch, r.yaw], "scale": list(rel.scale3d.to_tuple())}


extras = []
# jacket over the chest, sleeves to the wrist, baggy cargo trousers to the boots
waist = cs("pelvis") + unreal.Vector(0, 0, 4.0)
extras.append(shell("SM_Kid_Torso", "spine_01" if has("spine_01") else "pelvis", waist, cs("neck_01"), 9.5, 12.0, up=True))
for side in ("l", "r"):
    extras.append(shell("SM_Kid_Limb", "upperarm_" + side, cs("upperarm_" + side), cs("lowerarm_" + side), 3.6, 3.6))
    extras.append(shell("SM_Kid_Limb", "lowerarm_" + side, cs("lowerarm_" + side), cs("hand_" + side), 3.1, 3.1))
    extras.append(shell("SM_Kid_Limb", "thigh_" + side, cs("thigh_" + side), cs("calf_" + side), 5.2, 5.0))
    extras.append(shell("SM_Kid_Limb", "calf_" + side, cs("calf_" + side), cs("foot_" + side), 4.2, 4.0))
chest = "spine_04" if has("spine_04") else "spine_03"
extras.append(place("SM_Kid_Backpack", chest, cs(chest) + unreal.Vector(0, -11.0, -2.0)))
for side in ("l", "r"):
    hand, tip = "hand_" + side, "middle_01_" + side
    hl = cs(hand)
    loc = hl + (cs(tip) - hl) * 0.55 if has(tip) else hl
    extras.append(place("SM_Kid_Glove", hand, loc))
    foot = cs("foot_" + side)
    ankle_m = foot.z * KID_SCALE / 100.0                   # final ankle height above the sole, metres
    extras.append(place("SM_Kid_Boot", "foot_" + side, foot, scale_z=ankle_m / 0.08))
    th, ca = cs("thigh_" + side), cs("calf_" + side)
    mid = th + (ca - th) * 0.45
    out = 1.0 if th.x > 0 else -1.0
    extras.append(place("SM_Kid_Pocket", "thigh_" + side, mid + unreal.Vector(out * 10.5, 0, 0)))


out = {"skeletal_mesh": skm.get_path_name(), "kid_scale": KID_SCALE,
       "mesh_rel": [list(cdo.get_editor_property("mesh").get_editor_property("relative_location").to_tuple()),
                    str(cdo.get_editor_property("mesh").get_editor_property("relative_rotation"))],
       "capsule": [cdo.get_editor_property("capsule_component").get_unscaled_capsule_radius(),
                   cdo.get_editor_property("capsule_component").get_unscaled_capsule_half_height()],
       "head": offset("head", -2.0, 1.0), "scarf": offset("neck_01", 1.0, -0.5), "extras": extras}
probe.destroy_actor()
with open(os.path.join(unreal.Paths.project_saved_dir(), "kid_offsets.json"), "w") as fh:
    json.dump(out, fh, indent=1)
print("KID_IMPORT", json.dumps(out))
