"""Dress the human (mannequin) hunters: hat, coat with pack + rifle, coat skirt, boots and sleeves
(Tools/blender_hunter_outfit.py) as C++ AHollowHunter::OutfitParts - static meshes fixed to bones, created when the
game starts. Robots (tag Kind_*) get none. The fit is measured on the hunter's bind pose in the level: the standing-
frame meshes (origin on the floor between the feet) are expressed in each bone's space.
Writes Saved/hunter_outfit.json (socket, mesh, relative transform) for Saved/enemy_sheet.py.
Run in the editor on Lvl_Forest01 (stealth_level.py runs it at the end); imports the meshes when they are missing
or when HL_REIMPORT_OUTFIT is set."""
import json
import os
import unreal

A = unreal.EditorAssetLibrary
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
DEST = "/Game/Forest/Hunter"
SAVED = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir())
SRC = os.path.join(SAVED, "HunterOutfit")
NAMES = ("SM_Hunter_Hat", "SM_Hunter_Coat", "SM_Hunter_Skirt", "SM_Hunter_Boot", "SM_Hunter_Sleeve")

if os.environ.get("HL_REIMPORT_OUTFIT") or not all(A.does_asset_exist(DEST + "/" + n) for n in NAMES) or globals().get("REIMPORT_OUTFIT"):
    tasks = []
    for n in NAMES:
        t = unreal.AssetImportTask()
        t.filename, t.destination_path, t.automated, t.replace_existing, t.save = os.path.join(SRC, n + ".fbx"), DEST, True, True, True
        o = unreal.FbxImportUI()
        o.import_mesh, o.import_as_skeletal, o.import_materials, o.import_textures = True, False, False, False
        o.static_mesh_import_data.import_uniform_scale = 100.0
        o.static_mesh_import_data.combine_meshes = True
        o.static_mesh_import_data.auto_generate_collision = False
        t.options = o
        tasks.append(t)
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
    try:
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    finally:
        unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 1")
MESH = {n: unreal.load_asset(DEST + "/" + n) for n in NAMES}
WORLD = unreal.RelativeTransformSpace.RTS_WORLD
ONE = unreal.Vector(1, 1, 1)


def fit(h):
    """[(mesh name, socket, relative transform)] for this hunter, from his bind pose."""
    m = h.mesh
    bone = lambda b: m.get_socket_transform(b, WORLD)
    loc = h.get_actor_location()
    feet = unreal.Vector(loc.x, loc.y, loc.z - h.capsule_component.get_scaled_capsule_half_height())
    rot = h.get_actor_rotation()
    stand = unreal.Transform(feet, rot, ONE)
    chest = "spine_04" if m.does_socket_exist("spine_04") else "spine_03"
    out = [("SM_Hunter_Hat", "head", stand.make_relative(bone("head"))),
           ("SM_Hunter_Coat", chest, stand.make_relative(bone(chest))),
           ("SM_Hunter_Skirt", "pelvis", stand.make_relative(bone("pelvis")))]
    for side in ("l", "r"):
        f = bone("foot_" + side)
        under = unreal.Transform(unreal.Vector(f.translation.x, f.translation.y, feet.z), rot, ONE)
        out.append(("SM_Hunter_Boot", "foot_" + side, under.make_relative(f)))
        for b, child, sc in (("upperarm_", "lowerarm_", 1.0), ("lowerarm_", "hand_", 0.86)):
            bt = bone(b + side)
            # which way the bone runs along its own X (the right side of the mannequin is mirrored)
            along = unreal.MathLibrary.inverse_transform_location(bt, bone(child + side).translation).x
            sx = 1.0 if along > 0 else -1.0
            out.append(("SM_Hunter_Sleeve", b + side, unreal.Transform(unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0),
                                                                        unreal.Vector(sx * sc, 1.0, 1.0))))
    return out


n, dump = 0, None
for h in EAS.get_all_level_actors():
    if not isinstance(h, unreal.HollowHunter):
        continue
    if any(str(t).startswith("Kind_") for t in h.tags):
        h.set_editor_property("outfit_parts", [])
        continue
    parts = fit(h)
    arr = []
    for name, sock, rel in parts:
        p = unreal.KidPart()
        p.set_editor_property("mesh", MESH[name])
        p.set_editor_property("socket", sock)
        p.set_editor_property("offset", rel)
        arr.append(p)
    h.set_editor_property("outfit_parts", arr)
    n += 1
    if dump is None:
        dump = [dict(mesh=name, socket=sock, loc=list(rel.translation.to_tuple()),
                     quat=[rel.rotation.x, rel.rotation.y, rel.rotation.z, rel.rotation.w],
                     scale=list(rel.scale3d.to_tuple())) for name, sock, rel in parts]
if dump:
    json.dump(dump, open(os.path.join(SAVED, "hunter_outfit.json"), "w"), indent=1)
print("HUNTER_OUTFIT_DONE", n, "parts", len(dump or []))
