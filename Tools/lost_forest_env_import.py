"""Import Saved/LostForestEnv/*.fbx (Tools/blender_lost_forest_env.py) to /Game/LostForest/Env.
Body: MI_Ground (terrain, rock, concrete), MI_Wood (trees, wood props), MI_Metal (everything else).
"Glow" red lights, "Leaf" hazard orange (MI_Hazard), "Glow2": warm lamp / window, white flood / spot, pale water.
Run inside the Hollowlight editor: Tools/ue_run.py Tools/lost_forest_env_import.py"""
import os
import unreal

_p = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "lost_forest_import." + "p" + "y")
_src = open(_p, encoding="utf-8").read()
exec(_src[_src.index("A = unreal"):_src.index("CREATURE = ")])     # materials + mi() helper

SRC = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), "LostForestEnv")
DEST = "/Game/LostForest/Env"
A.make_directory(DEST)
hazard = mi("MI_Hazard", sil, {"Color": (0.55, 0.22, 0.03, 1)}, {"Roughness": 0.6, "Specular": 0.3})
water_glow = mi("MI_Glow_Water", glow, {"Color": (0.35, 0.45, 0.55, 1)}, {"Strength": 0.3})
STONE = ("Platform", "Ramp", "Step", "Cliff", "Ledge", "BrokenEdge", "Boulder", "RockPillar", "Cave", "Stalac",
         "Stalag", "RockArch", "ConcreteBarrier", "BrokenWall", "ConcreteSlab", "Rebar", "FloorTile", "Sandbags",
         "Waterfall", "Wall")
WOOD = ("DeadTree", "TreeBroken", "Stump", "Branch", "Bush", "Grass", "WoodCrate", "Pallet", "CableSpool", "Shed",
        "Barricade", "SignBoard")
WARM = ("CaveEntrance", "Watchtower", "Shed", "Factory", "Warehouse", "GuardPost", "StreetLamp", "HangingLamp", "CageLamp",
        "WallLight", "Generator", "SecurityDoor")
WATER = ("Waterfall", "LeakPipe", "Puddle")


def body(n):
    if any(s in n for s in WOOD):
        return wood
    if any(s in n for s in STONE) and "Wall" not in n.replace("BrokenWall", ""):
        return ground
    return metal


def light2(n):
    if any(s in n for s in WATER):
        return water_glow
    if any(s in n for s in WARM):
        return lantern if "Lamp" in n or "CageLamp" in n else warm
    if "ControlRoom" in n:
        return cyan
    return white


names = sorted(f[:-4] for f in os.listdir(SRC) if f.endswith(".fbx"))
tasks = []
for name in names:
    t = unreal.AssetImportTask()
    t.filename = os.path.join(SRC, name + ".fbx")
    t.destination_path = DEST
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
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
try:
    T.import_asset_tasks(tasks)
finally:
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 1")

ok = 0
for name in names:
    sm = unreal.load_asset(DEST + "/" + name)
    if not sm:
        print("MISSING", name)
        continue
    for i, s in enumerate(sm.get_editor_property("static_materials")):
        slot = str(s.get_editor_property("material_slot_name"))
        sm.set_material(i, light2(name) if "Glow2" in slot else red if "Glow" in slot else hazard if "Leaf" in slot
                        else body(name))
    A.save_loaded_asset(sm)
    ok += 1
print("LF_ENV_IMPORT_DONE", ok, "of", len(names))
