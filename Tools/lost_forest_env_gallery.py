"""Gallery map /Game/LostForest/Lvl_EnvGallery: the environment library (Tools/blender_lost_forest_env.py) a row per
group, shots to Saved/Shots/env_<group>.png. Same builder as lost_forest_gallery.py."""
import os
import unreal

_p = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "lost_forest_gallery." + "p" + "y")
_src = open(_p, encoding="utf-8").read()
_rows = '''ROWS = [
    ("terrain", ["Platform", "Ramp", "Step", "Ledge", "BrokenEdge", "Cliff"], 150),
    ("rocks", ["Boulder_S", "Boulder_M", "Boulder_L", "RockPillar", "CaveEntrance", "Stalagmites", "RockArch"], 0),
    ("trees", ["DeadTree_A", "DeadTree_B", "DeadTree_C", "TreeBroken", "Stump", "Branch", "Bush", "Grass"], 0),
    ("industrial", ["Walkway", "TrussSupport", "Gantry", "Stairs", "Bridge", "Scaffold", "Watchtower"], 0),
    ("buildings", ["Shed", "Factory", "Warehouse", "ControlRoom", "GuardPost"], 0),
    ("props", ["WoodCrate", "WoodCrate_S", "MetalCrate", "Pallet", "Drum", "IBCTank", "CableSpool", "Sandbags"], 0),
    ("machinery", ["Generator", "ControlPanel", "Lever", "Valve", "Pump", "Conveyor"], 0),
    ("pipes", ["PipeJunction", "ValvePipe", "WallVent", "Fan", "Duct", "SteamStack"], 0),
    ("fences", ["ChainFence", "BarbedFence", "ConcreteBarrier", "Railing", "SlidingGate", "Turnstile", "CCTV"], 0),
    ("water_lights", ["Waterfall", "LeakPipe", "Puddle", "StreetLamp", "CageLamp", "Spotlight", "WallLight",
                      "AlarmLight", "Floodlight"], 0),
    ("dressing", ["Rebar", "SignBoard", "Barricade", "Cone", "TarpCover", "Tire", "BrokenWall", "ConcreteSlab"], 0),
    ("rooms", ["FloorTile", "WallPanel", "WallWindow", "WallDoor", "RoomVent", "RollerDoor", "SecurityDoor",
               "CellGate"], 0),
]
'''
_src = _src[:_src.index("ROWS = [")] + _rows + _src[_src.index("if unreal.EditorAssetLibrary.does_asset_exist(LEVEL)"):]
_src = _src.replace('LEVEL = "/Game/LostForest/Lvl_Gallery"', 'LEVEL = "/Game/LostForest/Lvl_EnvGallery"')
_src = _src.replace('MESH = "/Game/LostForest/Meshes/SM_LF_"', 'MESH = "/Game/LostForest/Env/SM_LF_"')
_src = _src.replace('"gallery_%s.png"', '"env_%s.png"').replace("HL_GALLERY", "HL_ENVGALLERY")
_src = _src.replace('scale = 3.0 if it == "Leech" else 1.0', 'scale = 1.0')
exec(_src)
