"""Chapter 1 low-poly moonlit look (skill: .claude/skills/hollowlight-ch1-look, references in Docs/LookRef).
  - M_LPFacet: unlit; per-face vertex colour (R = face . moon light, G = face . up, B = per-face random) -> dark /
    mid / lime bands, so flat faces read as facets.
  - the forest tree layers (Tree_Near / Tree_Mid / Tree_Far / At_BareTree*) become SM_LP2_Tree* (Blender v9
    lowpoly_tree) - labels kept.
  - recolours the old silhouette materials: moss ground, slate rocks, navy water, green reeds / lilies / plants,
    glowing white flowers.
Runs on Lvl_Forest01; rerunnable. Exec'd at the end of Tools/forest_look.py (after sky_toon)."""
import math
import os
import random
import unreal

M = unreal.MaterialEditingLibrary
A = unreal.EditorAssetLibrary
T = unreal.AssetToolsHelpers.get_asset_tools()
E = unreal.MaterialProperty
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
PROJ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
MATS = "/Game/Forest/Materials"
KIT = "/Game/Ruins/Kit"
SRC = os.path.join(PROJ, "Saved", "SunkenRuins")
if "Lvl_Forest01" not in LES.get_current_level().get_path_name():
    LES.load_level("/Game/Forest/Lvl_Forest01")


def node(m, cls, x, y, **props):
    n = M.create_material_expression(m, getattr(unreal, "MaterialExpression" + cls), x, y)
    for k, v in props.items():
        n.set_editor_property(k, v)
    return n


def link(a, b, pin, out=""):
    M.connect_material_expressions(a, out, b, pin)


def sp(m, name, v, x, y):
    return node(m, "ScalarParameter", x, y, parameter_name=name, default_value=v)


def vp(m, name, c, x, y):
    return node(m, "VectorParameter", x, y, parameter_name=name, default_value=unreal.LinearColor(*c, 1))


def mask(m, src, ch, x, y):
    n = node(m, "ComponentMask", x, y, r=ch == 0, g=ch == 1, b=ch == 2, a=False)
    link(src, n, "")
    return n


def rgb(m, v, x, y):
    return mask3(m, v, x, y)


def mask3(m, src, x, y):
    n = node(m, "ComponentMask", x, y, r=True, g=True, b=True, a=False)
    link(src, n, "")
    return n


def build_facet(m):
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    vc = node(m, "VertexColor", -2200, 0)
    r, g, b = mask(m, vc, 0, -2000, -100), mask(m, vc, 1, -2000, 0), mask(m, vc, 2, -2000, 100)
    lt = node(m, "LinearInterpolate", -1800, -50); link(r, lt, "A"); link(g, lt, "B"); link(sp(m, "UpMix", 0.35, -2000, 200), lt, "Alpha")

    def step(name, v, y):
        p = sp(m, name, v, -1700, y)
        lo = node(m, "Subtract", -1550, y, const_b=0.025); link(p, lo, "A")
        hi = node(m, "Add", -1550, y + 60, const_b=0.025); link(p, hi, "A")
        s = node(m, "SmoothStep", -1400, y); link(lo, s, "Min"); link(hi, s, "Max"); link(lt, s, "Value")
        return s
    s1, s2 = step("Band1", 0.5, 150), step("Band2", 0.8, 300)
    c1 = node(m, "LinearInterpolate", -1150, -300)
    link(mask3(m, vp(m, "ColorDark", (0.006, 0.022, 0.035), -1500, -450), -1300, -450), c1, "A")
    link(mask3(m, vp(m, "ColorMid", (0.025, 0.12, 0.045), -1500, -350), -1300, -350), c1, "B"); link(s1, c1, "Alpha")
    c2 = node(m, "LinearInterpolate", -1000, -200)
    link(c1, c2, "A"); link(mask3(m, vp(m, "ColorLight", (0.23, 0.33, 0.02), -1300, -250), -1150, -250), c2, "B"); link(s2, c2, "Alpha")
    var = node(m, "Subtract", -1800, 450, const_b=0.5); link(b, var, "A")
    vk = node(m, "Multiply", -1650, 450); link(var, vk, "A"); link(sp(m, "Var", 0.25, -1800, 550), vk, "B")
    v1 = node(m, "Add", -1500, 450, const_a=1.0); link(vk, v1, "B")
    cv = node(m, "Multiply", -850, -150); link(c2, cv, "A"); link(v1, cv, "B")
    em = node(m, "Multiply", -700, -150); link(cv, em, "A"); link(sp(m, "Strength", 1.0, -850, 0), em, "B")
    M.connect_material_property(em, "", E.MP_EMISSIVE_COLOR)


def material(name, build):
    path = MATS + "/" + name
    m = unreal.load_asset(path) if A.does_asset_exist(path) else None
    if m:
        M.delete_all_material_expressions(m)
    else:
        m = T.create_asset(name, MATS, unreal.Material, unreal.MaterialFactoryNew())
    build(m)
    M.recompile_material(m)
    A.save_loaded_asset(m)
    return m


def mi(name, parent, vecs=None, scalars=None, path=MATS):
    p = path + "/" + name
    inst = unreal.load_asset(p) if A.does_asset_exist(p) else \
        T.create_asset(name, path, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    if parent is not None:
        M.set_material_instance_parent(inst, parent)
    for k, v in (vecs or {}).items():
        M.set_material_instance_vector_parameter_value(inst, k, unreal.LinearColor(*v, 1))
    for k, v in (scalars or {}).items():
        M.set_material_instance_scalar_parameter_value(inst, k, v)
    A.save_loaded_asset(inst)
    return inst


# ---------------------------------------------------------------- materials (palette from the skill)
FACET = material("M_LPFacet", build_facet)
LEAF = mi("MI_FO_LPLeaf", FACET, {"ColorDark": (0.003, 0.011, 0.016), "ColorMid": (0.014, 0.06, 0.018), "ColorLight": (0.17, 0.28, 0.018)})
LEAF2 = mi("MI_FO_LPLeafTeal", FACET, {"ColorDark": (0.003, 0.01, 0.02), "ColorMid": (0.01, 0.045, 0.03), "ColorLight": (0.1, 0.22, 0.04)})
FAR = mi("MI_FO_LPFar", FACET, {"ColorDark": (0.007, 0.018, 0.05), "ColorMid": (0.012, 0.03, 0.08), "ColorLight": (0.02, 0.05, 0.12)}, {"Var": 0.1})
TRUNK = mi("MI_FO_LPTrunk", FACET, {"ColorDark": (0.004, 0.003, 0.004), "ColorMid": (0.012, 0.008, 0.007), "ColorLight": (0.032, 0.021, 0.016)}, {"UpMix": 0.0})
TRUNKF = mi("MI_FO_LPTrunkFar", FACET, {"ColorDark": (0.01, 0.022, 0.06), "ColorMid": (0.014, 0.03, 0.08), "ColorLight": (0.02, 0.045, 0.11)}, {"UpMix": 0.0, "Var": 0.05})
SURF = unreal.load_asset("/Game/Forest/SetPieces/MI_SP_Rock").get_editor_property("parent")     # M_SetSurface
ROCK = mi("MI_FO_LPRock", SURF, {"Color": (0.06, 0.08, 0.17)}, {"TexScale": 900.0, "WetDark": 0.15, "Roughness": 0.85, "Specular": 0.15})
MOSS = mi("MI_FO_Moss", SURF, {"Color": (0.022, 0.05, 0.04), "Moss": (0.04, 0.1, 0.035)}, {"TexScale": 500.0, "WetDark": 0.3, "Roughness": 0.95, "Specular": 0.08})
SIL = unreal.load_asset(MATS + "/MI_Wood").get_editor_property("parent")                         # M_Silhouette
REEDS = mi("MI_FO_Reeds", SIL, {"Color": (0.018, 0.05, 0.008)}, {"Roughness": 0.8})
SWAY = unreal.load_asset(MATS + "/MI_FoliageLow").get_editor_property("parent")                  # M_Sway
LILY = mi("MI_FO_Lily", SWAY, {"Color": (0.05, 0.2, 0.035)}, {"SwayAmount": 0.0})
mi("MI_FoliageLow", None, {"Color": (0.025, 0.07, 0.03)})                                            # blades, ferns, front plants
mi("MI_Foliage", None, {"Color": (0.03, 0.09, 0.035)})                                               # vines
mi("MI_Wood", None, {"Color": (0.04, 0.032, 0.035)})                                                 # snags, logs, branches
mi("MI_HG_Back", None, {"Tint": (0.01, 0.032, 0.008)}, None, "/Game/Forest/Depth")                  # hide-grass cards: deep green, not grey-teal
mi("MI_HG_Back2", None, {"Tint": (0.016, 0.046, 0.01)}, None, "/Game/Forest/Depth")
mi("MI_Water", None, {"Color": (0.006, 0.013, 0.034)}, {"Ripple": 0.07, "Roughness": 0.025, "Specular": 1.0})   # near-mirror: trees, glows, sky reflect
mi("MI_FO_ToonFlower", None, {"ColorRoot": (0.25, 0.3, 0.2), "ColorMid": (0.9, 0.95, 0.75), "ColorTip": (1.6, 1.7, 1.3)}, {"Strength": 1.6})

# ---------------------------------------------------------------- the low-poly tree meshes
NAMES = ("SM_LP2_TreeA", "SM_LP2_TreeB", "SM_LP2_TreeC", "SM_LP2_TreeD", "SM_LP2_RuinStep", "SM_LP2_RuinPillar", "SM_LP2_RuinLow",
         "SM_LP2_RockA", "SM_LP2_RockB", "SM_LP2_RockC", "SM_LP2_RockD", "SM_LP2_RockE",
         "SM_LP2_TulipsA", "SM_LP2_TulipsB", "SM_LP2_TulipsC", "SM_LP2_LogA", "SM_LP2_LogB", "SM_LP2_GrassA", "SM_LP2_GrassB", "SM_LP2_GrassC", "SM_LP2_VineA", "SM_LP2_VineB", "SM_LP2_VineC", "SM_LP2_LilyA", "SM_LP2_LilyB")
LILYF = mi("MI_FO_LPLilyPad", FACET, {"ColorDark": (0.008, 0.04, 0.012), "ColorMid": (0.03, 0.12, 0.02), "ColorLight": (0.07, 0.22, 0.03)}, {"UpMix": 0.0, "Var": 0.2})
VINE = mi("MI_FO_LPVine", FACET, {"ColorDark": (0.016, 0.05, 0.008), "ColorMid": (0.07, 0.16, 0.01), "ColorLight": (0.19, 0.31, 0.018)}, {"UpMix": 0.0, "Var": 0.25})
LPGRASS = mi("MI_FO_LPGrass", unreal.load_asset(MATS + "/MI_FO_ToonGrass"), {"ColorRoot": (0.003, 0.01, 0.006), "ColorMid": (0.022, 0.075, 0.014), "ColorTip": (0.17, 0.29, 0.016)},
             {"Band1": 0.34, "Band2": 0.72, "Strength": 1.0})        # child of the toon grass MI: keeps its wind
TFLOWER = unreal.load_asset(MATS + "/MI_FO_ToonFlower")
LOGW = mi("MI_FO_LPLog", FACET, {"ColorDark": (0.012, 0.009, 0.014), "ColorMid": (0.05, 0.034, 0.028), "ColorLight": (0.14, 0.09, 0.055)}, {"UpMix": 0.3})
TLEAF = mi("MI_FO_TulipLeaf", FACET, {"ColorDark": (0.008, 0.03, 0.015), "ColorMid": (0.03, 0.1, 0.03), "ColorLight": (0.09, 0.2, 0.04)}, {"UpMix": 0.3})
TGLOW = mi("MI_FO_TulipGlow", unreal.load_asset(MATS + "/M_Glow"), {"Color": (0.92, 0.96, 0.82)}, {"Strength": 7.0})
FRONTROCK = mi("MI_FO_LPRockFront", FACET, {"ColorDark": (0.003, 0.004, 0.011), "ColorMid": (0.007, 0.009, 0.021), "ColorLight": (0.011, 0.014, 0.032)}, {"UpMix": 0.2, "Var": 0.3})
ROCKF = mi("MI_FO_LPRockFacet", FACET, {"ColorDark": (0.01, 0.013, 0.032), "ColorMid": (0.026, 0.034, 0.075), "ColorLight": (0.06, 0.075, 0.15)}, {"UpMix": 0.45, "Var": 0.3})
ROCKMOSS = mi("MI_FO_LPRockMoss", FACET, {"ColorDark": (0.012, 0.03, 0.012), "ColorMid": (0.03, 0.07, 0.014), "ColorLight": (0.065, 0.12, 0.016)}, {"UpMix": 0.5, "Var": 0.25})
STONE = mi("MI_FO_LPStone", FACET, {"ColorDark": (0.005, 0.007, 0.018), "ColorMid": (0.013, 0.018, 0.042), "ColorLight": (0.03, 0.04, 0.085)}, {"UpMix": 0.3, "Var": 0.35})
MOSSLP = mi("MI_FO_LPMoss", FACET, {"ColorDark": (0.02, 0.06, 0.01), "ColorMid": (0.1, 0.22, 0.015), "ColorLight": (0.2, 0.34, 0.02)}, {"UpMix": 0.5, "Var": 0.2})
for name in NAMES:
    if A.does_asset_exist(KIT + "/" + name):
        unreal.load_asset(KIT + "/" + name).get_editor_property("asset_import_data").set_editor_property(
            "vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)
tasks = []
for name in NAMES:
    t = unreal.AssetImportTask()
    t.filename = os.path.join(SRC, name + ".fbx")
    t.destination_path = KIT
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
    d.vertex_color_import_option = unreal.VertexColorImportOption.REPLACE
    d.build_nanite = False
    d.auto_generate_collision = False
    d.generate_lightmap_u_vs = False
    t.options = opt
    tasks.append(t)
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
try:
    T.import_asset_tasks(tasks)
finally:
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 1")
meshes = {}
for name in NAMES:
    sm = unreal.load_asset(KIT + "/" + name)
    for i, s in enumerate(sm.get_editor_property("static_materials")):
        slot = str(s.get_editor_property("material_slot_name"))
        rock = "_Rock" in name
        if "_Lily" in name:
            sm.set_material(i, TGLOW if slot.startswith("Bloom") else LILYF)
            continue
        if "_Vine" in name:
            sm.set_material(i, VINE)
            continue
        if "_Grass" in name:
            sm.set_material(i, TFLOWER if slot.startswith("Flower") else LPGRASS)
            continue
        if "_Log" in name:
            sm.set_material(i, ROCKMOSS if slot.startswith("Moss") else LOGW)
            continue
        if "Tulips" in name:
            sm.set_material(i, TGLOW if slot.startswith("Bloom") else TLEAF)
            continue
        sm.set_material(i, TRUNK if slot.startswith("Wood") else (ROCKF if rock else STONE) if slot.startswith("Stone")
                        else (ROCKMOSS if rock else MOSSLP) if slot.startswith("Moss") else LEAF)
    A.save_loaded_asset(sm)
    meshes[name.replace("SM_LP2_", "")] = sm                 # "TreeA", "RuinStep" ...

# ---------------------------------------------------------------- swap the tree layers, recolour the rest
rng = random.Random(733)
LAYER = {  # label: (meshes, scale range, leaf sets, trunk)
    "Tree_Near": (("TreeA", "TreeB", "TreeC"), (0.95, 1.2), (LEAF, LEAF, LEAF2), TRUNK),
    "Tree_Mid": (("TreeA", "TreeD", "TreeB"), (1.1, 1.4), (LEAF2, LEAF), TRUNK),
    "Tree_Far": (("TreeD", "TreeB", "TreeA"), (1.6, 2.2), (FAR,), TRUNKF),
    "At_BareTree": (("TreeA", "TreeC", "TreeD"), (0.95, 1.3), (LEAF, LEAF2), TRUNK),
}
ROCKS = ("SM_LP_Rock_A", "SM_LP_Rock_B", "SM_LP_Rock_C", "SM_LP_Rock_D", "SM_LF_Boulder_M", "SM_LF_Boulder_S")
PLAIN, MOSSY = ("RockA", "RockB", "RockC", "RockA"), ("RockD", "RockE", "RockD")
SWAP = {"Rock_Front": PLAIN, "SV2_FrontRock_A": PLAIN, "SV2_FrontRock_B": PLAIN, "Rock_Mid": PLAIN + MOSSY,
        "SV2_Rock_A": PLAIN, "SV2_Rock_B": MOSSY, "Pl_MossRock_A": MOSSY, "Pl_MossRock_B": MOSSY,
        "Env_Boulder_M": PLAIN, "Env_Boulder_S": PLAIN, "CB_RockNear": PLAIN, "CB_RockFar": PLAIN,
        "CB_BoulderNear": ("RockC", "RockA"), "CB_BoulderFar": ("RockC", "RockA")}
n = {"trees": 0, "rocks": 0, "moss": 0, "reeds": 0, "lily": 0}
for a in EAS.get_all_level_actors():
    if not isinstance(a, unreal.StaticMeshActor):
        continue
    lab = a.get_actor_label()
    c = a.static_mesh_component
    sm = c.static_mesh.get_name() if c.static_mesh else ""
    key = "At_BareTree" if lab.startswith("At_BareTree") else lab
    if key in LAYER:
        names, (s0, s1), sets, trunk = LAYER[key]
        c.set_static_mesh(meshes[rng.choice(names)])
        s = rng.uniform(s0, s1)
        a.set_actor_scale3d(unreal.Vector(s, s * rng.uniform(0.9, 1.1), s))
        a.set_actor_rotation(unreal.Rotator(pitch=0, yaw=rng.uniform(-25, 25), roll=0), False)   # light is baked: face the camera
        c.set_material(0, rng.choice(sets))
        if c.get_num_materials() > 1:
            c.set_material(1, trunk)
        c.set_collision_profile_name("NoCollision")
        n["trees"] += 1
    elif lab.startswith("Mound") or sm == "SM_LP_Bank":
        c.set_material(0, MOSS); n["moss"] += 1
    elif sm in ROCKS and lab.rstrip("0123456789_") in SWAP:          # decorative rock -> angular low-poly boulder, same footprint
        ob = c.static_mesh.get_bounding_box()
        old_ext = (ob.max - ob.min) * a.get_actor_scale3d()
        mesh = meshes[rng.choice(SWAP[lab.rstrip("0123456789_")])]
        nb = mesh.get_bounding_box()
        ne = nb.max - nb.min
        c.set_static_mesh(mesh)
        for i in range(c.get_num_materials()):
            c.set_material(i, None)                         # the mesh's own facet / moss materials
        sz = max(0.4, min(abs(old_ext.z) / ne.z, 2.5 * max(abs(old_ext.x) / ne.x, abs(old_ext.y) / ne.y)))
        a.set_actor_scale3d(unreal.Vector(abs(old_ext.x) / ne.x, abs(old_ext.y) / ne.y, sz))
        a.set_actor_rotation(unreal.Rotator(pitch=0, yaw=rng.uniform(-30, 30), roll=0), False)    # light is baked
        n["lprocks"] = n.get("lprocks", 0) + 1
    elif (sm.startswith("SM_RU_GGrass") or sm.startswith("SM_LP2_Grass")) and lab.startswith(("At_Grass", "At_GGrassFill")):
        c.set_static_mesh(meshes["Grass" + sm[-1]])                    # soft Ghibli tuft -> low-poly lime-tip clump (A/B/C kept)
        for i in range(c.get_num_materials()):
            c.set_material(i, None)
        n["grass"] = n.get("grass", 0) + 1
    elif sm.startswith("SM_LP2_Rock"):
        for i in range(c.get_num_materials()):
            c.set_material(i, None)
        n["lprocks"] = n.get("lprocks", 0) + 1
    elif sm in ROCKS:
        c.set_material(0, ROCK); n["rocks"] += 1
    elif sm == "SM_LP_Reeds":
        for i in range(c.get_num_materials()):
            c.set_material(i, REEDS)
        n["reeds"] += 1
    elif sm.startswith("SM_AT_LilyPads"):
        c.set_material(0, LILY); n["lily"] += 1

# ---------------------------------------------------------------- mossy stone ruins + blue-white falls at the two waterfalls
# (the falls reference picture: block walls stepping up beside the water, lime moss caps and drips, bright streaky falls)
FALL = mi("MI_FO_LPFall", unreal.load_asset(MATS + "/MI_Toon_Fall").get_editor_property("parent"),
          {"ColorDeep": (0.035, 0.11, 0.3), "ColorFoam": (0.7, 0.86, 1.0)},
          {"CellAcross": 24.0, "CellAlong": 520.0, "Speed": 1.1, "RampLo": 0.36, "RampHi": 0.42, "Strength": 0.8, "Horizontal": 0.0, "MaskOut": 0.0})
EDGE = mi("MI_FO_LPFallEdge", unreal.load_asset(MATS + "/MI_Toon_Edge").get_editor_property("parent"),
          {"ColorDeep": (0.06, 0.16, 0.36), "ColorFoam": (0.7, 0.85, 1.0)},
          {"CellAcross": 18.0, "CellAlong": 120.0, "Speed": 1.2, "RampLo": 0.35, "RampHi": 0.45, "Strength": 0.8, "Horizontal": 0.0, "MaskOut": 1.0})
WGLOW = mi("MI_FO_LPFallGlow", unreal.load_asset(MATS + "/MI_Waterfall").get_editor_property("parent"), {"Color": (0.08, 0.2, 0.42)}, {"Glow": 0.12})
SPRAY = mi("MI_FO_LPFallSpray", unreal.load_asset(MATS + "/MI_WaterSplash").get_editor_property("parent"), {"Color": (0.55, 0.72, 0.95)}, {"Glow": 0.3})
LIMEMOSS = mi("MI_FO_LimeMoss", SURF, {"Color": (0.12, 0.26, 0.03), "Moss": (0.16, 0.32, 0.03)}, {"TexScale": 400.0, "WetDark": 0.2, "Roughness": 0.9, "Specular": 0.1})
FALL_SLOTS = {"Dark": ROCK, "Glow": WGLOW, "Leaf": LIMEMOSS, "Glow2": SPRAY, "Fall": FALL, "Edge": EDGE}
for a in EAS.get_all_level_actors():
    if "LPRuin" in [str(t) for t in a.tags]:
        a.destroy_actor()
        continue
    lab = a.get_actor_label()
    if isinstance(a, unreal.StaticMeshActor) and (lab.startswith("Pl_Falls") or lab.startswith("Pl_Cliff")):
        c = a.static_mesh_component
        for i, s in enumerate(c.static_mesh.get_editor_property("static_materials")):
            mat = FALL_SLOTS.get(str(s.get_editor_property("material_slot_name")))
            if mat:
                c.set_material(i, mat)
        n["falls"] = n.get("falls", 0) + 1
RUINS = [  # mesh, x, y, z, yaw, scale - in front of the cliff faces beside the start falls (x 2700) and the middle falls
    # (x 17400-19150); the cliffs reach toward the camera to y -970 / -724 (start) and -770 / -454 (middle)
    ("RuinStep", 1300, -880, -60, 0, 1.15), ("RuinStep", 4150, -620, -60, 180, 1.15),
    ("RuinPillar", 2080, -900, -60, 0, 1.1), ("RuinPillar", 3330, -640, -60, 180, 1.05),
    ("RuinLow", 450, -620, -50, 8, 1.0), ("RuinLow", 5000, -560, -50, 172, 1.1),
    ("RuinStep", 15700, -680, -60, 0, 1.4), ("RuinStep", 20700, -360, -60, 180, 1.35),
    ("RuinPillar", 16750, -700, -60, 0, 1.25), ("RuinPillar", 19750, -380, -60, 180, 1.2),
    ("RuinLow", 14600, -560, -50, 6, 1.2), ("RuinLow", 21900, -340, -50, 175, 1.1),
]
ruin_acts = []
for mesh, x, y, z, yaw, sc in RUINS:
    r = EAS.spawn_actor_from_object(meshes[mesh], unreal.Vector(x, y, z), unreal.Rotator(pitch=0, yaw=yaw, roll=0))
    r.set_actor_scale3d(unreal.Vector(sc, sc, sc))
    r.static_mesh_component.set_collision_profile_name("NoCollision")
    r.static_mesh_component.set_editor_property("cast_shadow", False)
    r.set_actor_label("LP_Ruin_" + mesh)
    r.set_folder_path("LowPoly")
    r.tags = [unreal.Name("LPRuin")]
    n["ruins"] = n.get("ruins", 0) + 1
    ruin_acts.append(r)


# hanging lime moss vines down the front of each ruin (pond picture): trace each ruin's top along its front edge
# (collision on just for the trace), hang a vine from the edge every 40-70 cm, about half the spots
vrng = random.Random(1551)
_w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
nv = 0
for r in ruin_acts:
    c = r.static_mesh_component
    c.set_collision_profile_name("BlockAll")
    o, e = r.get_actor_bounds(False)
    fy = o.y + e.y
    vx = o.x - e.x + 20
    while vx < o.x + e.x - 20:
        hit = unreal.SystemLibrary.line_trace_single(_w, unreal.Vector(vx, fy - 14, o.z + e.z + 60), unreal.Vector(vx, fy - 14, o.z - e.z),
                                                     unreal.TraceTypeQuery.ECC_VISIBILITY, True, [], unreal.DrawDebugTrace.NONE, True)
        t = hit.to_tuple() if hit else ()
        hz = next((v.z for v in t if isinstance(v, unreal.Vector)), None)
        ha = next((v for v in t if isinstance(v, unreal.Actor)), None)
        if hz is not None and ha == r and hz > o.z - e.z + 60 and vrng.random() < 0.7:
            v = EAS.spawn_actor_from_object(meshes[vrng.choice(("VineA", "VineB", "VineC", "VineA"))],
                                            unreal.Vector(vx + vrng.uniform(-8, 8), fy + 3 + vrng.uniform(0, 6), hz + 4),
                                            unreal.Rotator(pitch=0, yaw=vrng.uniform(-12, 12), roll=0))
            sc = vrng.uniform(1.0, 1.6)
            wsc = sc * vrng.uniform(1.8, 2.5)                         # chunky leaves: read from the play camera
            v.set_actor_scale3d(unreal.Vector(wsc, wsc, min(sc * vrng.uniform(0.8, 1.3), (hz - (o.z - e.z) - 20) / 180.0)))
            v.static_mesh_component.set_collision_profile_name("NoCollision")
            v.static_mesh_component.set_editor_property("cast_shadow", False)
            v.set_actor_label("LP_Vine")
            v.set_folder_path("LowPoly")
            v.tags = [unreal.Name("LPRuin")]
            nv += 1
        vx += vrng.uniform(40, 70)
    c.set_collision_profile_name("NoCollision")
# and down the waterfall cliffs: for each x along a cliff, step back from its front until a downward trace lands on the
# cliff's top, then hang a vine just in front of that edge
for cl in [a for a in EAS.get_all_level_actors() if a.get_actor_label().startswith("Pl_Cliff")]:
    c = cl.static_mesh_component
    prof = c.get_collision_profile_name()
    c.set_collision_profile_name("BlockAll")
    o, e = cl.get_actor_bounds(False)
    vx = o.x - e.x + 30
    while vx < o.x + e.x - 30:
        for yy in range(int(o.y + e.y), int(o.y + e.y) - 400, -25):
            hit = unreal.SystemLibrary.line_trace_single(_w, unreal.Vector(vx, yy, o.z + e.z + 80), unreal.Vector(vx, yy, o.z - e.z),
                                                         unreal.TraceTypeQuery.ECC_VISIBILITY, True, [], unreal.DrawDebugTrace.NONE, True)
            t = hit.to_tuple() if hit else ()
            hz = next((v.z for v in t if isinstance(v, unreal.Vector)), None)
            ha = next((v for v in t if isinstance(v, unreal.Actor)), None)
            if hz is not None and ha == cl:
                if hz > 150 and vrng.random() < 0.5:
                    v = EAS.spawn_actor_from_object(meshes[vrng.choice(("VineA", "VineC", "VineC", "VineB"))],
                                                    unreal.Vector(vx + vrng.uniform(-10, 10), yy + 16, hz + 4),
                                                    unreal.Rotator(pitch=0, yaw=vrng.uniform(-12, 12), roll=0))
                    sc = vrng.uniform(1.2, 2.0)
                    wsc = sc * vrng.uniform(1.8, 2.4)
                    v.set_actor_scale3d(unreal.Vector(wsc, wsc, min(sc * vrng.uniform(0.9, 1.4), (hz - 20) / 180.0)))
                    v.static_mesh_component.set_collision_profile_name("NoCollision")
                    v.static_mesh_component.set_editor_property("cast_shadow", False)
                    v.set_actor_label("LP_Vine")
                    v.set_folder_path("LowPoly")
                    v.tags = [unreal.Name("LPRuin")]
                    nv += 1
                break
        vx += vrng.uniform(45, 80)
    c.set_collision_profile_name(prof)
n["vines"] = nv

# ---------------------------------------------------------------- moon glints on the pond + mist at the waterfall feet
# (the pond picture: a broken column of short bright dashes under the moon, and under each waterfall)
GLINT = """float cx = lerp(O.x, C.x + (MoonX - C.x) * (C.y - W.y) / (C.y - MoonY), Follow);
float oy = lerp(O.y, 0.0, Follow);
float along = saturate((W.y - oy - YFar) / (YNear - YFar));
float w = Width * lerp(0.45, 1.4, along);
float dx = abs(W.x - cx);
float colm = 1.0 - smoothstep(w * 0.2, w, dx);
float row = floor(W.y / DashLen);
float2 q = float2(W.x / DashW + frac(sin(row * 91.37) * 437.53), W.y / DashLen);
float2 cell = floor(q);
float2 f = frac(q);
float len2 = frac(sin(dot(cell, float2(5.71, 19.3))) * 917.1);
float tk = floor(T * Rate + frac(sin(dot(cell, float2(3.1, 7.7))) * 31.0));
float h = frac(sin(dot(cell + tk * 0.37, float2(12.9898, 78.233))) * 43758.5453);
float dash = step(0.45 - 0.35 * len2, f.x) * step(f.x, 0.55 + 0.35 * len2) * step(0.4, f.y) * step(f.y, 0.6);
float on = step(1.0 - colm * Density, h);
float ends = smoothstep(0.0, 0.12, along) * (1.0 - smoothstep(0.92, 1.0, along));
return dash * on * ends * (0.5 + 0.5 * colm);"""


def build_glint(m):
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    m.set_editor_property("use_translucency_vertex_fog", False)
    cu = node(m, "Custom", -900, 0)
    cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    cu.set_editor_property("description", "MoonGlint")
    ins = []
    pins = ("W", "C", "O", "T", "MoonX", "MoonY", "Follow", "YFar", "YNear", "Width", "DashW", "DashLen", "Rate", "Density")
    for nm in pins:
        ci = unreal.CustomInput(); ci.set_editor_property("input_name", nm); ins.append(ci)
    cu.set_editor_property("inputs", ins)
    cu.set_editor_property("code", GLINT)
    link(node(m, "WorldPosition", -1200, -300), cu, "W"); link(node(m, "CameraPositionWS", -1200, -220), cu, "C")
    link(node(m, "ObjectPositionWS", -1200, -140), cu, "O"); link(node(m, "Time", -1200, -60), cu, "T")
    defaults = {"MoonX": 21000.0, "MoonY": -100000.0, "Follow": 1.0, "YFar": -900.0, "YNear": 700.0, "Width": 75.0, "DashW": 26.0,
                "DashLen": 16.0, "Rate": 2.5, "Density": 0.55}
    for i, (k, v) in enumerate(defaults.items()):
        link(sp(m, k, v, -1200, 20 + 70 * i), cu, k)
    c = node(m, "Multiply", -650, 0); link(cu, c, "A"); link(vp(m, "Color", (0.75, 0.88, 1.0), -900, 300), c, "B")
    e = node(m, "Multiply", -500, 0); link(c, e, "A"); link(sp(m, "Strength", 4.0, -650, 200), e, "B")
    M.connect_material_property(e, "", E.MP_EMISSIVE_COLOR)


GLINTM = material("M_LPGlint", build_glint)
MOONG = mi("MI_FO_MoonGlint", GLINTM, {}, {"Follow": 1.0, "Strength": 4.0})
FALLG = mi("MI_FO_FallGlint", GLINTM, {"Color": (0.6, 0.8, 1.0)}, {"Follow": 0.0, "Width": 70.0, "DashW": 22.0, "Strength": 2.5, "Density": 0.55, "Rate": 4.0, "YFar": -450.0, "YNear": 450.0})
MISTB = unreal.load_asset(MATS + "/MI_Mist_060").get_editor_property("parent")
FMIST = mi("MI_FO_FallMist", MISTB, {}, {"Opacity": 0.75})
PLANE = unreal.load_asset("/Engine/BasicShapes/Plane")


def card(label, mat, loc, rot, scale):
    g = EAS.spawn_actor_from_object(PLANE, unreal.Vector(*loc), rot)
    g.set_actor_scale3d(unreal.Vector(*scale))
    g.static_mesh_component.set_material(0, mat)
    g.static_mesh_component.set_collision_profile_name("NoCollision")
    g.static_mesh_component.set_editor_property("cast_shadow", False)
    g.set_actor_label(label)
    g.set_folder_path("LowPoly")
    g.tags = [unreal.Name("LPRuin")]
    return g


# the moon column follows the camera, so one long card over the whole pond (hidden under the banks by depth)
card("LP_MoonGlint", MOONG, (17000, -100, 1.5), unreal.Rotator(0, 0, 0), (540, 16, 1))
# each waterfall: a fixed glint column out from its foam, and two soft mist banks at its foot
FALLS = [(2700, -800, 1.0), (17460, -630, 0.8), (18300, -600, 1.0), (19140, -700, 0.9)]
for i, (fx, fy, k) in enumerate(FALLS):
    card("LP_FallGlint_%d" % i, FALLG, (fx, fy + 450, 1.5), unreal.Rotator(0, 0, 0), (4 * k, 9, 1))
    card("LP_FallMist_%d" % i, FMIST, (fx, fy + 60, 150 * k), unreal.Rotator(pitch=0, yaw=0, roll=90), (16 * k, 4.2 * k, 1))
    card("LP_FallMist_%db" % i, FMIST, (fx + 180, fy + 220, 90 * k), unreal.Rotator(pitch=0, yaw=0, roll=90), (20 * k, 2.6 * k, 1))
n["glint"] = 1 + len(FALLS)

# ---------------------------------------------------------------- moonlit glade patches + firefly reflections
# (the forest picture: a soft bright patch on the moss where the moon rays land; the pond picture: each firefly
# leaves a short broken streak on the water)
def build_glade(m):
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    tc = node(m, "TextureCoordinate", -1400, 0)
    d = node(m, "Subtract", -1250, 0, const_b=0.5); link(tc, d, "A")
    ln = node(m, "Length", -1100, 0); link(d, ln, "")
    wp = node(m, "WorldPosition", -1400, 200)
    wd = node(m, "Divide", -1250, 200, const_b=160.0); link(wp, wd, "A")
    nz = node(m, "Noise", -1100, 200)
    nz.set_editor_property("scale", 1.0); nz.set_editor_property("levels", 2)
    nz.set_editor_property("output_min", 0.0); nz.set_editor_property("output_max", 1.0)
    link(wd, nz, "World Position")
    wob = node(m, "Multiply", -950, 200, const_b=0.12); link(nz, wob, "A")
    r = node(m, "Add", -950, 0); link(ln, r, "A"); link(wob, r, "B")
    fall = node(m, "SmoothStep", -800, 0)
    link(node(m, "Constant", -950, 300, r=0.52), fall, "Min"); link(node(m, "Constant", -950, 360, r=0.12), fall, "Max"); link(r, fall, "Value")
    band = node(m, "SmoothStep", -800, 150)                         # a toon edge: a brighter inner pool
    link(node(m, "Constant", -950, 430, r=0.3), band, "Min"); link(node(m, "Constant", -950, 490, r=0.26), band, "Max"); link(r, band, "Value")
    mul = node(m, "Multiply", -650, -50, const_b=0.55); link(fall, mul, "A")
    k2 = node(m, "Add", -550, 0); link(mul, k2, "A"); link(band, k2, "B")
    c = node(m, "Multiply", -400, 0); link(k2, c, "A"); link(vp(m, "Color", (0.16, 0.24, 0.2), -600, 150), c, "B")
    e = node(m, "Multiply", -250, 0); link(c, e, "A"); link(sp(m, "Strength", 1.0, -400, 150), e, "B")
    M.connect_material_property(e, "", E.MP_EMISSIVE_COLOR)


GLADEM = material("M_LPGlade", build_glade)
GLADE = mi("MI_FO_Glade", GLADEM, {"Color": (0.16, 0.24, 0.2)}, {"Strength": 1.0})
GLADE_PATH = mi("MI_FO_GladePath", GLADEM, {"Color": (0.12, 0.2, 0.14)}, {"Strength": 1.0})
FLYG = mi("MI_FO_FlyGlint", GLINTM, {"Color": (1.0, 0.86, 0.32)},
          {"Follow": 0.0, "Width": 26.0, "DashW": 15.0, "DashLen": 13.0, "YFar": -300.0, "YNear": 300.0, "Density": 0.95, "Rate": 3.0, "Strength": 11.0})
mi("MI_Firefly", None, {"Color": (0.95, 1.0, 0.38)}, {"Strength": 70.0})          # brighter dots (pond picture)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def ground_z(x, y, z0):
    hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, z0 + 400), unreal.Vector(x, y, -400),
                                                 unreal.TraceTypeQuery.ECC_VISIBILITY, True, [], unreal.DrawDebugTrace.NONE, True)
    if hit:
        t = hit.to_tuple()
        for v in t:
            if isinstance(v, unreal.Vector) and v.z < z0 + 400:
                return v.z
    return None


rays = [a for a in EAS.get_all_level_actors() if a.get_actor_label().startswith("RayCard")]
flies = [a for a in EAS.get_all_level_actors() if a.get_actor_label().startswith(("At_Firefly", "SV2_Firefly"))]
ng = 0
for a in rays:
    tr = a.get_actor_transform()
    cs = sorted((tr.transform_location(unreal.Vector(sx * 50.0, sy * 50.0, 0.0)) for sx in (-1, 1) for sy in (-1, 1)), key=lambda v: v.z)
    lo = (cs[0] + cs[1]) * 0.5
    wid = max(150.0, (cs[0] - cs[1]).length())
    gz = ground_z(lo.x, lo.y, max(lo.z, 50.0))
    z = (gz if gz is not None else max(lo.z, 0.0)) + 2.0
    card("LP_Glade_%d" % ng, GLADE, (lo.x, lo.y, z), unreal.Rotator(0, 0, 0), (wid * 1.7 / 100.0, wid * 1.1 / 100.0, 1))
    ng += 1
    pz = ground_z(lo.x, -30.0, 300.0)                       # and a pool on the walking path under the ray, where the
    if pz is not None and pz > 5.0:                          # light seems to land from the camera (skip over water)
        card("LP_Glade_%d" % ng, GLADE_PATH, (lo.x, -30.0, pz + 1.5), unreal.Rotator(0, 0, 0), (5.2, 3.0, 1))
        ng += 1
nf = 0
for f in flies:
    l = f.get_actor_location()
    if l.z < 5 or abs(l.y) > 2500:
        continue
    card("LP_FlyGlint_%d" % nf, FLYG, (l.x, l.y + 200.0, 1.2), unreal.Rotator(0, 0, 0), (0.9, 6.0, 1))
    nf += 1
n["glade"] = ng
n["flyglint"] = nf

# ---------------------------------------------------------------- glowing tulips along the path + framing front rocks
# (the forest picture: little white cup flowers glowing beside the path; both pictures: big dark slate rocks in the
# bottom corners). The play camera sits 1000 in front of the kid (y +1000), 100 up, level, FOV 65: rocks at y 450-560
# with tops around z 40-80 show in the bottom of the screen and stay below the kid's feet.
trng = random.Random(941)
cands = [a for a in EAS.get_all_level_actors() if a.get_actor_label().startswith(("At_GrassPath", "At_Grass_"))
         and -260 < a.get_actor_location().y < 220 and a.get_actor_location().x < 36000]
trng.shuffle(cands)
used = []
nt = 0
for a in cands:
    l = a.get_actor_location()
    if any(abs(l.x - u) < 260 for u in used):
        continue
    used.append(l.x)
    t = EAS.spawn_actor_from_object(meshes[trng.choice(("TulipsA", "TulipsB", "TulipsC"))],
                                    unreal.Vector(l.x + trng.uniform(-50, 50), l.y + trng.uniform(-30, 30), l.z),
                                    unreal.Rotator(pitch=0, yaw=trng.uniform(0, 360), roll=0))
    sc = trng.uniform(0.9, 1.35)
    t.set_actor_scale3d(unreal.Vector(sc, sc, sc))
    t.static_mesh_component.set_collision_profile_name("NoCollision")
    t.static_mesh_component.set_editor_property("cast_shadow", False)
    t.set_actor_label("LP_Tulips")
    t.set_folder_path("LowPoly")
    t.tags = [unreal.Name("LPRuin")]
    nt += 1
    if nt >= 75:
        break
nr = 0
x = -2600.0
while x < 36000:
    gp = ground_z(x, -20, 600)
    if gp is None or gp < -60:
        gp = 0.0
    for _ in range(trng.choice((1, 1, 2))):
        rx, ry = x + trng.uniform(-150, 150), trng.uniform(450, 560)
        gl = ground_z(rx, ry, gp + 200)
        base = (gl if gl is not None and gl > -80 else -75) - 15
        r = EAS.spawn_actor_from_object(meshes[trng.choice(("RockB", "RockC", "RockB", "RockA"))],
                                        unreal.Vector(rx, ry, base),
                                        unreal.Rotator(pitch=trng.uniform(-9, 9), yaw=trng.uniform(-40, 40), roll=trng.uniform(-9, 9)))
        sxy = trng.uniform(1.4, 2.2)
        r.set_actor_scale3d(unreal.Vector(sxy, sxy * trng.uniform(0.8, 1.1), 1.0))
        o, e = r.get_actor_bounds(False)
        h0 = max(2 * e.z, 1.0)
        top = max(gp, base + 15) + trng.uniform(45, 95)   # camera: frame bottom ~path+20 here, feet ~76% down
        r.set_actor_scale3d(unreal.Vector(sxy, sxy * trng.uniform(0.8, 1.1), max(top - base, 40) / h0))
        c = r.static_mesh_component
        c.set_material(0, FRONTROCK)
        c.set_collision_profile_name("NoCollision")
        c.set_editor_property("cast_shadow", False)
        r.set_actor_label("LP_FrontRock")
        r.set_folder_path("LowPoly")
        r.tags = [unreal.Name("LPRuin")]
        nr += 1
    x += trng.uniform(550, 1000)
n["tulips"] = nt

# ---------------------------------------------------------------- blue background mist between the far trunks (forest
# picture 2): tall drifting M_Mist cards, thick at the ground and fading up, in two rows behind the path. The factory
# compound (x 5000-13000) keeps its own look.
HAZEC = r"""
float h = saturate((W.z - O.z) / (2.0 * HalfH) + 0.5);
float up = pow(1.0 - h, 2.2);
float side = sin(3.14159265 * saturate(UV.x));
float drift = 0.72 + 0.28 * sin(W.x * 0.0011 + T * 0.05) * sin(W.x * 0.0023 - T * 0.031 + 1.7);
return up * side * side * drift;"""


def build_haze(m):
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    m.set_editor_property("two_sided", True)
    cu = node(m, "Custom", -900, 0)
    cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    cu.set_editor_property("description", "LPHaze")
    ins = []
    for nm in ("W", "O", "UV", "T", "HalfH"):
        ci = unreal.CustomInput(); ci.set_editor_property("input_name", nm); ins.append(ci)
    cu.set_editor_property("inputs", ins)
    cu.set_editor_property("code", HAZEC)
    link(node(m, "WorldPosition", -1200, -300), cu, "W"); link(node(m, "ObjectPositionWS", -1200, -220), cu, "O")
    link(node(m, "TextureCoordinate", -1200, -140), cu, "UV"); link(node(m, "Time", -1200, -60), cu, "T")
    link(sp(m, "HalfH", 500.0, -1200, 20), cu, "HalfH")
    df = node(m, "DepthFade", -900, 250); link(sp(m, "FadeDist", 250.0, -1100, 300), df, "FadeDistance")
    a = node(m, "Multiply", -700, 0); link(cu, a, "A"); link(df, a, "B")
    c = node(m, "Multiply", -550, 0); link(a, c, "A"); link(vp(m, "Color", (0.1, 0.2, 0.45), -900, 450), c, "B")
    e = node(m, "Multiply", -400, 0); link(c, e, "A"); link(sp(m, "Strength", 1.0, -550, 200), e, "B")
    M.connect_material_property(e, "", E.MP_EMISSIVE_COLOR)


HAZEM = material("M_LPHaze", build_haze)
HAZE = mi("MI_FO_BackHaze", HAZEM, {"Color": (0.05, 0.1, 0.24)}, {"HalfH": 500.0, "Strength": 1.6})
HAZE2 = mi("MI_FO_BackHazeFar", HAZEM, {"Color": (0.06, 0.12, 0.28)}, {"HalfH": 600.0, "Strength": 1.6})
nh = 0
for row, (hy, mat, off) in enumerate(((-1500, HAZE, 0), (-2700, HAZE2, 1300))):
    hx = -3500 + off
    while hx < 37000:
        if not 5000 < hx < 13000:
            sw = trng.uniform(24, 32)
            card("LP_BackHaze_%d" % nh, mat, (hx, hy + trng.uniform(-150, 150), 430 + 60 * row), unreal.Rotator(pitch=0, yaw=0, roll=90),
                 (sw, 10 + 2 * row, 1))
            nh += 1
        hx += 2600
FHAZE = mi("MI_FO_FallHaze", HAZEM, {"Color": (0.08, 0.17, 0.38)}, {"HalfH": 320.0, "Strength": 1.7})
for x0, x1, hy in ((1300, 4300, -690), (16000, 21000, -430)):     # in front of the cliff faces, round each falls pond
    hx = x0
    while hx <= x1:
        card("LP_BackHaze_%d" % nh, FHAZE, (hx + trng.uniform(-120, 120), hy + trng.uniform(-30, 30), 250), unreal.Rotator(pitch=0, yaw=0, roll=90),
             (trng.uniform(12, 16), 6.4, 1))
        nh += 1
        hx += 850
n["haze"] = nh

# ---------------------------------------------------------------- fallen mossy logs beside the path (forest picture)
blk = []
for a in EAS.get_all_level_actors():
    lb = a.get_actor_label()
    if lb.startswith(("Reeds", "HideReeds", "CoverReeds", "Tree_Near", "At_BareTree", "StepRock", "CoverRock", "LP_Tulips")):
        lo = a.get_actor_location()
        if -450 < lo.y < 150:
            blk.append(lo.x)
nl = 0
last = -99999.0
for lx in range(2000, 35500, 250):
    if lx - last < 5500 or any(abs(lx - b) < 200 for b in blk):
        continue
    gz = ground_z(lx, -140, 600)
    gz2 = ground_z(lx + 120, -140, 600)
    if gz is None or gz2 is None or gz < -30 or abs(gz - gz2) > 25:
        continue
    lg = EAS.spawn_actor_from_object(meshes["LogA" if nl % 2 == 0 else "LogB"], unreal.Vector(lx, -140, gz - 6),
                                     unreal.Rotator(pitch=0, yaw=trng.uniform(-14, 14), roll=trng.uniform(-6, 6)))
    sc = trng.uniform(1.35, 1.6)
    lg.set_actor_scale3d(unreal.Vector(sc, sc, sc))
    lg.static_mesh_component.set_collision_profile_name("NoCollision")
    lg.static_mesh_component.set_editor_property("cast_shadow", True)
    lg.set_actor_label("LP_FallenLog")
    lg.set_folder_path("LowPoly")
    lg.tags = [unreal.Name("LPRuin")]
    unreal.log_warning("LOGAT %d %d" % (lx, gz))
    nl += 1
    last = lx
n["logs"] = nl

# ---------------------------------------------------------------- crisp white low-poly ripple rings round the wading kid
# (pond picture). The kid's C++ spawns 1 m planes that grow and fade (param Fade); this draws two broken 9-sided rings
# instead of the old soft round glow. Set on the hero blueprint, so it shows in every chapter.
RING = r"""
float2 p = (UV - 0.5) * 2.0;
float a = atan2(p.y, p.x) + 3.14159265;
float seg = 6.2831853 / 9.0;
float side = floor(a / seg);
float r = length(p) * cos(seg * 0.5) / cos(fmod(a, seg) - seg * 0.5);
float t = 1.0 - pow(saturate(Fade), 0.625);
float w = lerp(0.13, 0.06, t);
float on1 = step(0.2, frac(side * 0.618034 + 0.31));
float on2 = step(0.45, frac(side * 0.754878 + 0.77));
float r1 = step(abs(r - 0.8), w) * on1;
float r2 = step(abs(r - 0.5), w * 0.75) * on2 * 0.7;
return (r1 + r2) * step(r, 1.0) * saturate(Fade * 1.6);"""


def build_ring(m):
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    m.set_editor_property("two_sided", True)
    m.set_editor_property("use_translucency_vertex_fog", False)
    cu = node(m, "Custom", -900, 0)
    cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    cu.set_editor_property("description", "LPRipple")
    ins = []
    for nm in ("UV", "Fade"):
        ci = unreal.CustomInput(); ci.set_editor_property("input_name", nm); ins.append(ci)
    cu.set_editor_property("inputs", ins)
    cu.set_editor_property("code", RING)
    link(node(m, "TextureCoordinate", -1200, -100), cu, "UV")
    link(sp(m, "Fade", 1.0, -1200, 0), cu, "Fade")
    c = node(m, "Multiply", -650, 0); link(cu, c, "A"); link(vp(m, "Color", (0.8, 0.9, 1.0), -900, 300), c, "B")
    e = node(m, "Multiply", -500, 0); link(c, e, "A"); link(sp(m, "Strength", 3.0, -650, 200), e, "B")
    M.connect_material_property(e, "", E.MP_EMISSIVE_COLOR)


KIDM = "/Game/Kid/Materials"
_rm = unreal.load_asset(KIDM + "/M_LPRipple") if A.does_asset_exist(KIDM + "/M_LPRipple") else \
    T.create_asset("M_LPRipple", KIDM, unreal.Material, unreal.MaterialFactoryNew())
M.delete_all_material_expressions(_rm)
build_ring(_rm)
M.recompile_material(_rm)
A.save_loaded_asset(_rm)
RIPM = mi("MI_LPRipple", _rm, {"Color": (0.82, 0.92, 1.0)}, {"Strength": 3.5}, KIDM)
_bp = unreal.load_asset("/Game/Variant_SideScrolling/Blueprints/BP_SideScrollingCharacter")
_cdo = unreal.get_default_object(_bp.generated_class())
_cdo.set_editor_property("ripple_material", RIPM)
unreal.BlueprintEditorLibrary.compile_blueprint(_bp)
A.save_loaded_asset(_bp)
n["frontrocks"] = nr

# ---------------------------------------------------------------- a bigger moon with a soft halo and stars around it
# (pond picture), and a soft halo on every firefly that drifts with it (same WPO formula as M_Firefly)
SPRITE = """
float2 p = (UV - 0.5) * 2.0;
float d = length(p);
float halo = pow(saturate(1.0 - d), 2.4) * 0.8 + pow(saturate(1.0 - d), 8.0) * 1.2;
float ring = (1.0 - smoothstep(0.0, 0.03, abs(d - Ring))) * 0.12;
float sx = saturate(1.0 - abs(p.x) * 14.0) * saturate(1.0 - abs(p.y));
float sy = saturate(1.0 - abs(p.y) * 14.0) * saturate(1.0 - abs(p.x));
float star = pow(saturate(1.0 - d * 3.0), 3.0) + pow(sx, 2.0) + pow(sy, 2.0);
float tw = 0.6 + 0.4 * sin(T * 2.2 + dot(O, float3(0.0013, 0.0021, 0.0017)));
return lerp(halo + ring * step(0.01, Ring), star * tw, Kind) * step(d, 1.0);"""
DRIFT = """float ph = T + dot(O, float3(0.0131, 0.0173, 0.0097));
return float3(sin(ph * 6.2831853 / 7.0), 0.0, cos(ph * 6.2831853 / 5.0)) * Drift;"""


def build_sprite(m, drift):
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    m.set_editor_property("two_sided", True)
    m.set_editor_property("use_translucency_vertex_fog", False)
    cu = node(m, "Custom", -900, 0)
    cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    cu.set_editor_property("description", "LPSprite")
    ins = []
    for nm in ("UV", "T", "O", "Kind", "Ring"):
        ci = unreal.CustomInput(); ci.set_editor_property("input_name", nm); ins.append(ci)
    cu.set_editor_property("inputs", ins)
    cu.set_editor_property("code", SPRITE)
    link(node(m, "TextureCoordinate", -1200, -200), cu, "UV"); link(node(m, "Time", -1200, -120), cu, "T")
    link(node(m, "ObjectPositionWS", -1200, -40), cu, "O")
    link(sp(m, "Kind", 0.0, -1200, 40), cu, "Kind"); link(sp(m, "Ring", 0.0, -1200, 120), cu, "Ring")
    c = node(m, "Multiply", -650, 0); link(cu, c, "A"); link(vp(m, "Color", (0.8, 0.9, 1.0), -900, 300), c, "B")
    e = node(m, "Multiply", -500, 0); link(c, e, "A"); link(sp(m, "Strength", 2.0, -650, 200), e, "B")
    M.connect_material_property(e, "", E.MP_EMISSIVE_COLOR)
    if drift:                                         # = M_Firefly: (sin(ph, period 7), 0, cos(ph, period 5)) * Drift
        wc = node(m, "Custom", -900, 600)
        wc.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
        wc.set_editor_property("description", "FlyDrift")
        ins = []
        for nm in ("T", "O", "Drift"):
            ci = unreal.CustomInput(); ci.set_editor_property("input_name", nm); ins.append(ci)
        wc.set_editor_property("inputs", ins)
        wc.set_editor_property("code", DRIFT)
        link(node(m, "Time", -1200, 600), wc, "T"); link(node(m, "ObjectPositionWS", -1200, 680), wc, "O")
        link(sp(m, "Drift", 38.0, -1200, 760), wc, "Drift")
        M.connect_material_property(wc, "", E.MP_WORLD_POSITION_OFFSET)


SPRITEM = material("M_LPSprite", lambda m: build_sprite(m, False))
FLYHALOM = material("M_LPFlyHalo", lambda m: build_sprite(m, True))
MOONHALO = mi("MI_FO_MoonHalo", SPRITEM, {"Color": (0.32, 0.48, 0.85)}, {"Kind": 0.0, "Ring": 0.42, "Strength": 4.0})
MOONSTAR = mi("MI_FO_MoonStar", SPRITEM, {"Color": (0.85, 0.92, 1.0)}, {"Kind": 1.0, "Strength": 9.0})
fdrift = 38.0
for v in unreal.load_asset(MATS + "/MI_Firefly").scalar_parameter_values:
    if str(v.parameter_info.name) == "Drift":
        fdrift = v.parameter_value
FLYHALO = mi("MI_FO_FlyHalo", FLYHALOM, {"Color": (0.9, 0.85, 0.3)}, {"Kind": 0.0, "Ring": 0.0, "Strength": 0.9, "Drift": fdrift})
moon = next((a for a in EAS.get_all_level_actors() if a.get_actor_label() in ("At_Moon", "Moon")), None)
nm_ = 0
n["gap"] = 0
# The far ridge (At_Ridge_A, y -31000) fills the top of the play frame, so the moon sits IN FRONT of it, over the glade
# at x 26000, 15 deg up from the play camera, 3 deg radius. Decorative pieces in the way are opened up: narrow trees
# slide sideways out of the moon's cone, the wide backdrop cards (DL_*) drop just below it. Only blockers move, so a
# rerun changes nothing more.
MX, MY, MEL, MRAD = 26000.0, -25000.0, math.radians(15.0), math.radians(3.0)
cz = (ground_z(MX, 0, 300) or 0.0) + 190.0
MZ = cz + (1000.0 - MY) * math.tan(MEL)
if moon:
    r_m = (1000.0 - MY) * math.tan(MRAD)
    moon.set_actor_location(unreal.Vector(MX, MY, MZ), False, False)
    moon.set_actor_scale3d(unreal.Vector(r_m / 50.0, 1.0, r_m / 50.0))
    mi("MI_Glow_Moon", None, {"Color": (0.88, 0.94, 1.0)}, {"Strength": 30.0})
    M.set_material_instance_scalar_parameter_value(MOONG, "MoonX", MX)        # the pond glint column follows the moon
    M.set_material_instance_scalar_parameter_value(MOONG, "MoonY", MY)
    A.save_loaded_asset(MOONG)
    card("LP_MoonHalo", MOONHALO, (MX, MY - 300, MZ), unreal.Rotator(pitch=0, yaw=0, roll=90), (r_m * 9 / 100.0, r_m * 9 / 100.0, 1))
    srng = random.Random(1601)
    for k in range(16):
        a = srng.uniform(0, 6.2832)
        rr = r_m * srng.uniform(2.2, 7.0)
        sz = r_m * srng.uniform(0.12, 0.3) * (1.4 if k < 3 else 1.0) / 100.0
        card("LP_MoonStar", MOONSTAR, (MX + math.cos(a) * rr * 1.5, MY - 200, MZ + math.sin(a) * rr * 0.8), unreal.Rotator(pitch=0, yaw=0, roll=90),
             (sz, sz, 1))
        nm_ += 1
    GAPMOVE = ("Tree_", "At_BareTree", "DL_Trunk", "Env_DeadTree", "Env_TreeBroken", "At_Bough", "At_TreeLine")
    GAPDROP = ("DL_Trees", "DL_Hills", "DL_Peaks")
    cone = math.radians(4.5)                                   # disc + a bit of halo
    cams = [unreal.Vector(kx, 1000.0, (ground_z(kx, 0, 300) or 0.0) + 190.0) for kx in (MX - 700, MX, MX + 700)]
    for a in EAS.get_all_level_actors():
        lb = a.get_actor_label()
        if not isinstance(a, unreal.StaticMeshActor) or not lb.startswith(GAPMOVE + GAPDROP):
            continue
        o, e = a.get_actor_bounds(False)
        if not (MY < o.y < 900) or abs(o.x - MX) > 12000:
            continue
        d = (1000.0 - o.y)                                      # depth of this piece from the camera
        k = d / (1000.0 - MY)
        w = d * math.tan(cone)
        lxs = [c.x + (MX - c.x) * k for c in cams]              # where the moon's centre line crosses this depth
        lzs = [c.z + (MZ - c.z) * k for c in cams]
        x_lo, x_hi, z_lo = min(lxs) - w, max(lxs) + w, min(lzs) - w   # the union of the three views' cones
        hw = e.x * 0.85
        if lb.startswith(GAPDROP):
            # flat backdrop cards: lowering one showed its straight top edge as a hard line across the sky (user's
            # frame, 2026-11-24), so a card in the moon's columns is hidden in game instead; the real far trees and
            # pine tree lines behind it read better under the moon
            if o.x + e.x > x_lo and o.x - e.x < x_hi and not a.is_hidden_ed() and not a.get_editor_property("hidden"):
                a.set_actor_hidden_in_game(True)
                n["gap"] += 1
                unreal.log_warning("GAP hid %s" % lb)
            continue
        if o.x + hw > x_lo and o.x - hw < x_hi and o.z + e.z * 0.9 > z_lo and o.z - e.z < max(lzs) + w:
            l = a.get_actor_location()
            if lb.startswith(GAPDROP):
                a.set_actor_location(unreal.Vector(l.x, l.y, l.z - ((o.z + e.z * 0.9) - z_lo + 20)), False, False)
            else:
                to_r, to_l = (x_hi + hw + 30) - o.x, (x_lo - hw - 30) - o.x
                a.set_actor_location(unreal.Vector(l.x + (to_r if abs(to_r) < abs(to_l) else to_l), l.y, l.z), False, False)
            n["gap"] += 1
            unreal.log_warning("GAP moved %s" % lb)
nfh = 0
for f in flies:
    l = f.get_actor_location()
    card("LP_FlyHalo", FLYHALO, (l.x, l.y + 2, l.z), unreal.Rotator(pitch=0, yaw=0, roll=90), (0.55, 0.55, 1))
    nfh += 1

# ---------------------------------------------------------------- the moon's reflection on the glade water: each water
# pixel bounces the view ray off the surface (z = 0) and checks whether it lands on the moon's disc at the moon's depth;
# a slow ripple wobbles the bounce height, so the disc stretches into a soft broken column like the pond picture
REFL = """
float d = max(C.y - W.y, 1.0);
float D = C.y - MoonY;
float zr = C.z * (D / d - 1.0);
float xr = C.x + (W.x - C.x) * D / d;
float wv = 0.55 * sin(W.y * 0.09 + T * 1.7) + 0.45 * sin(W.y * 0.23 - T * 2.3 + W.x * 0.011);
zr += wv * Rad * Rip;
float r = length(float2(xr - MoonX, (zr - MoonZ) * 0.7)) / Rad;
float core = 1.0 - smoothstep(0.75, 1.05, r);
float glow = pow(saturate(1.0 - r / 3.2), 2.0) * 0.3;
float edge = smoothstep(0.0, 400.0, d);
float seen = 1.0 - smoothstep(Rad * 0.9, Rad * 1.7, abs(C.x - MoonX));   // only from the glade, where the moon shows
return (core + glow) * edge * seen;"""


def build_refl(m):
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    m.set_editor_property("use_translucency_vertex_fog", False)
    cu = node(m, "Custom", -900, 0)
    cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    cu.set_editor_property("description", "MoonRefl")
    ins = []
    pins = ("W", "C", "T", "MoonX", "MoonY", "MoonZ", "Rad", "Rip")
    for nm in pins:
        ci = unreal.CustomInput(); ci.set_editor_property("input_name", nm); ins.append(ci)
    cu.set_editor_property("inputs", ins)
    cu.set_editor_property("code", REFL)
    link(node(m, "WorldPosition", -1200, -300), cu, "W"); link(node(m, "CameraPositionWS", -1200, -220), cu, "C")
    link(node(m, "Time", -1200, -140), cu, "T")
    for i, (k, v) in enumerate({"MoonX": 26000.0, "MoonY": -25000.0, "MoonZ": 7000.0, "Rad": 1360.0, "Rip": 0.9}.items()):
        link(sp(m, k, v, -1200, -60 + 70 * i), cu, k)
    c = node(m, "Multiply", -650, 0); link(cu, c, "A"); link(vp(m, "Color", (0.7, 0.82, 1.0), -900, 350), c, "B")
    e = node(m, "Multiply", -500, 0); link(c, e, "A"); link(sp(m, "Strength", 2.0, -650, 250), e, "B")
    M.connect_material_property(e, "", E.MP_EMISSIVE_COLOR)


REFLM = material("M_LPMoonRefl", build_refl)
if moon:
    MREFL = mi("MI_FO_MoonRefl", REFLM, {"Color": (0.72, 0.84, 1.0)},
               {"MoonX": MX, "MoonY": MY, "MoonZ": MZ, "Rad": r_m, "Rip": 0.9, "Strength": 2.2})
    card("LP_MoonRefl", MREFL, (MX, -150, 1.7), unreal.Rotator(0, 0, 0), (110, 22, 1))   # over the glade pond; land hides it
n["moonstars"] = nm_
lrng = random.Random(1661)
pads = sorted([a for a in EAS.get_all_level_actors() if a.get_actor_label().startswith(("At_LilyPads", "SV2_Lily"))],
              key=lambda a: a.get_actor_location().x)
lastx, nl2 = -99999.0, 0
for pd in pads:
    l = pd.get_actor_location()
    if l.x - lastx < 1800 or abs(l.y) > 900:
        continue
    lastx = l.x
    ly = EAS.spawn_actor_from_object(meshes[lrng.choice(("LilyA", "LilyB"))],
                                     unreal.Vector(l.x + lrng.uniform(60, 140) * lrng.choice((-1, 1)), l.y + lrng.uniform(-40, 40), l.z + 0.8),
                                     unreal.Rotator(pitch=0, yaw=lrng.uniform(0, 360), roll=0))
    sc = lrng.uniform(2.0, 2.6)                                   # read from the play camera ~13 m away
    ly.set_actor_scale3d(unreal.Vector(sc, sc, sc))
    ly.static_mesh_component.set_collision_profile_name("NoCollision")
    ly.static_mesh_component.set_editor_property("cast_shadow", False)
    ly.set_actor_label("LP_GlowLily")
    ly.set_folder_path("LowPoly")
    ly.tags = [unreal.Name("LPRuin")]
    nl2 += 1
n["glowlilies"] = nl2
LILYG = mi("MI_FO_LilyGlint", GLINTM, {"Color": (0.85, 0.92, 1.0)},
           {"Follow": 0.0, "Width": 40.0, "DashW": 16.0, "DashLen": 13.0, "YFar": -300.0, "YNear": 300.0, "Density": 0.9, "Rate": 2.2, "Strength": 6.0})
for ly in [a for a in EAS.get_all_level_actors() if a.get_actor_label().startswith("LP_GlowLily")]:
    l = ly.get_actor_location()
    card("LP_LilyGlint", LILYG, (l.x, l.y + 230.0, 1.3), unreal.Rotator(0, 0, 0), (1.1, 6.0, 1))
n["flyhalos"] = nfh
LES.save_current_level()
unreal.log_warning("FOREST LOWPOLY %s" % n)
print("FOREST LOWPOLY", n)
