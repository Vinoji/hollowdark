"""Chapter 1 hiding places: thick tall swamp grass instead of the few thin reeds. Four layers of grass cards at each
forest hide spot (two behind the child, one just in front, one nearer the camera), dense at the base so a crouching
child is half hidden in it, all swaying in the wind (world-position offset, stronger toward the tips).
The old reed meshes stay where they are (they still block the Visibility channel the stealth checks use) but are
hidden. The cards are look-only (no collision, no shadows), tagged "HideGrass"; re-running replaces them.
Textures: Tools/make_depth_textures.py (T_DL_HideGrass, T_DL_HideGrassThin). Run in the editor on Lvl_Forest01."""
import math
import os
import random
import unreal

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
SRC = os.path.join(ROOT, "Saved", "DepthTex")
DST = "/Game/Forest/Depth"
TAG = "HideGrass"
MAXX = 38000.0          # the spots past here are by the factory (concrete floor): they keep the old reeds
PLANE = unreal.load_asset("/Engine/BasicShapes/Plane")
rng = random.Random(77)

tasks = []
for n in ("HideGrass", "HideGrassThin"):
    t = unreal.AssetImportTask()
    t.filename = os.path.join(SRC, "T_DL_%s.png" % n)
    t.destination_path = DST
    t.automated = True
    t.replace_existing = True
    t.save = True
    tasks.append(t)
AT.import_asset_tasks(tasks)
TEX = {}
for n in ("HideGrass", "HideGrassThin"):
    tx = unreal.load_asset(DST + "/T_DL_" + n)
    tx.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP)
    tx.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
    EAL.save_loaded_asset(tx)
    TEX[n] = tx

# ---------------------------------------------------------------- the swaying grass material
MPATH = DST + "/M_GrassCard"
if EAL.does_asset_exist(MPATH):
    mat = unreal.load_asset(MPATH)
    MEL.delete_all_material_expressions(mat)
else:
    mat = AT.create_asset("M_GrassCard", DST, unreal.Material, unreal.MaterialFactoryNew())
mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
mat.set_editor_property("two_sided", True)


def node(cls, x, y, **props):
    e = MEL.create_material_expression(mat, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


tex = node(unreal.MaterialExpressionTextureSampleParameter2D, -700, 0, parameter_name="Tex", texture=TEX["HideGrass"])
tint = node(unreal.MaterialExpressionVectorParameter, -700, 260, parameter_name="Tint", default_value=unreal.LinearColor(0.014, 0.026, 0.024, 1))
mul = node(unreal.MaterialExpressionMultiply, -350, 80)
MEL.connect_material_expressions(tex, "RGB", mul, "A")
MEL.connect_material_expressions(tint, "", mul, "B")
# v2: moonlit tips (TipBoost) so a hiding place reads at a glance against the dark decorative reeds
MEL.connect_material_property(tex, "A", unreal.MaterialProperty.MP_OPACITY_MASK)
# sway = sin(time * speed + worldX * 0.013) * amp * (1 - v)^2   along X
tm = node(unreal.MaterialExpressionTime, -1300, 500)
spd = node(unreal.MaterialExpressionScalarParameter, -1300, 580, parameter_name="SwaySpeed", default_value=1.7)
tms = node(unreal.MaterialExpressionMultiply, -1100, 520)
MEL.connect_material_expressions(tm, "", tms, "A")
MEL.connect_material_expressions(spd, "", tms, "B")
wp = node(unreal.MaterialExpressionWorldPosition, -1300, 680)
wx = node(unreal.MaterialExpressionComponentMask, -1100, 680, r=True, g=False, b=False, a=False)
MEL.connect_material_expressions(wp, "", wx, "")
wxs = node(unreal.MaterialExpressionMultiply, -950, 680, const_b=0.013)
MEL.connect_material_expressions(wx, "", wxs, "A")
ph = node(unreal.MaterialExpressionAdd, -800, 580)
MEL.connect_material_expressions(tms, "", ph, "A")
MEL.connect_material_expressions(wxs, "", ph, "B")
sn = node(unreal.MaterialExpressionSine, -650, 580, period=6.2831853)
MEL.connect_material_expressions(ph, "", sn, "")
uv = node(unreal.MaterialExpressionTextureCoordinate, -1100, 820)
vv = node(unreal.MaterialExpressionComponentMask, -950, 820, r=False, g=True, b=False, a=False)
MEL.connect_material_expressions(uv, "", vv, "")
inv = node(unreal.MaterialExpressionOneMinus, -800, 820)
MEL.connect_material_expressions(vv, "", inv, "")
sq = node(unreal.MaterialExpressionMultiply, -650, 820)
MEL.connect_material_expressions(inv, "", sq, "A")
MEL.connect_material_expressions(inv, "", sq, "B")
amp = node(unreal.MaterialExpressionScalarParameter, -650, 940, parameter_name="SwayAmount", default_value=7.0)
a1 = node(unreal.MaterialExpressionMultiply, -480, 650)
MEL.connect_material_expressions(sn, "", a1, "A")
MEL.connect_material_expressions(sq, "", a1, "B")
a2 = node(unreal.MaterialExpressionMultiply, -330, 650)
MEL.connect_material_expressions(a1, "", a2, "A")
MEL.connect_material_expressions(amp, "", a2, "B")
zero = node(unreal.MaterialExpressionConstant2Vector, -330, 780, r=0.0, g=0.0)
app = node(unreal.MaterialExpressionAppendVector, -180, 700)
MEL.connect_material_expressions(a2, "", app, "A")
MEL.connect_material_expressions(zero, "", app, "B")
MEL.connect_material_property(app, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
tb = node(unreal.MaterialExpressionScalarParameter, -480, 300, parameter_name="TipBoost", default_value=2.2)
tbm = node(unreal.MaterialExpressionMultiply, -330, 300)
MEL.connect_material_expressions(sq, "", tbm, "A")
MEL.connect_material_expressions(tb, "", tbm, "B")
tb1 = node(unreal.MaterialExpressionAdd, -200, 300, const_a=1.0)
MEL.connect_material_expressions(tbm, "", tb1, "B")
glow = node(unreal.MaterialExpressionMultiply, -120, 120)
MEL.connect_material_expressions(mul, "", glow, "A")
MEL.connect_material_expressions(tb1, "", glow, "B")
MEL.connect_material_property(glow, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
MEL.recompile_material(mat)
EAL.save_loaded_asset(mat)


def mi(name, texname, color, amp):
    p = DST + "/MI_HG_" + name
    m = unreal.load_asset(p) if EAL.does_asset_exist(p) else AT.create_asset("MI_HG_" + name, DST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    m.set_editor_property("parent", mat)
    MEL.set_material_instance_texture_parameter_value(m, "Tex", TEX[texname])
    MEL.set_material_instance_vector_parameter_value(m, "Tint", unreal.LinearColor(*color, 1))
    MEL.set_material_instance_scalar_parameter_value(m, "SwayAmount", amp)
    EAL.save_loaded_asset(m)
    return m


# v2: lighter, cooler than the dark decorative reeds - hiding grass is the silver-teal grass
BACK = mi("Back", "HideGrass", (0.02, 0.042, 0.046), 6.0)
BACK2 = mi("Back2", "HideGrass", (0.028, 0.056, 0.062), 5.0)
MID = mi("Mid", "HideGrassThin", (0.012, 0.026, 0.029), 8.0)
FRONT = mi("Front", "HideGrassThin", (0.006, 0.013, 0.015), 9.0)
# decorative grass (set_pieces.py edges) keeps the old dark look and no moonlit tips, so it never reads as cover
DECO = mi("Deco", "HideGrassThin", (0.002, 0.0035, 0.0035), 9.0)
MEL.set_material_instance_scalar_parameter_value(DECO, "TipBoost", 0.0)
EAL.save_loaded_asset(DECO)
for a in EAS.get_all_level_actors():
    if "SetDress" in [str(t) for t in a.tags] and isinstance(a, unreal.StaticMeshActor):
        c = a.static_mesh_component
        if c.get_material(0) and c.get_material(0).get_name() == "MI_HG_Front":
            c.set_material(0, DECO)

# ---------------------------------------------------------------- placing
for a in EAS.get_all_level_actors():
    if TAG in [str(t) for t in a.tags]:
        a.destroy_actor()
spots = [a for a in EAS.get_all_level_actors() if isinstance(a, unreal.HollowHideSpot) and a.get_actor_location().x < MAXX]
spans = [(s.get_actor_location().x, s.get_editor_property("half_width")) for s in spots]
hidden = 0
for a in EAS.get_all_level_actors():
    lab = str(a.get_actor_label())
    if lab.startswith("HideReeds") or lab.startswith("CoverReeds"):
        ax = a.get_actor_location().x
        near = any(abs(ax - x) < h + 260 for x, h in spans)
        a.set_actor_hidden_in_game(near)
        a.static_mesh_component.set_editor_property("visible", not near)
        if not near:
            continue
        a.set_actor_hidden_in_game(True)                 # still there for the stealth checks, just not drawn
        a.set_is_temporarily_hidden_in_editor(False)
        a.static_mesh_component.set_editor_property("visible", False)
        hidden += 1

bp = unreal.load_asset("/Game/Variant_SideScrolling/Blueprints/BP_SideScrollingCharacter")
kid_half = unreal.get_default_object(bp.generated_class()).capsule_component.get_scaled_capsule_half_height()
count = [0]


def card(m, x, y, z_bottom, size, flip, label, w=None):
    a = EAS.spawn_actor_from_object(PLANE, unreal.Vector(x, y, z_bottom + size / 2), unreal.Rotator(roll=90.0, pitch=0.0, yaw=0.0))
    a.set_actor_scale3d(unreal.Vector((-1 if flip else 1) * (w or size) / 100.0, size / 100.0, 1))
    c = a.static_mesh_component
    c.set_material(0, m)
    c.set_collision_profile_name("NoCollision")
    c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    c.set_editor_property("cast_shadow", False)
    a.tags = [TAG]
    a.set_actor_label("%s_%d" % (label, count[0]))
    a.set_folder_path("HideGrass")
    count[0] += 1


for sp in spots:
    loc = sp.get_actor_location()
    half = sp.get_editor_property("half_width")
    feet = loc.z - kid_half
    base = -6.0 if loc.z < 50 else feet - 14     # in the water: start at the surface, not under it
    tall = kid_half * 2 + 50
    # (material, depth Y, height factor, extra width, size jitter)
    for m, y, hf, extra in ((BACK2, -110.0, 1.25, 30.0), (BACK, -60.0, 1.1, 15.0), (MID, 18.0, 0.95, 0.0), (FRONT, 72.0, 0.8, -20.0)):
        if loc.z < 50 and m in (MID, FRONT):
            continue                                    # wading: only his head is above water - no grass in front of it
        size = tall * hf
        width = 2 * half + extra
        cw = min(size, width / 1.6)                          # card width: never wider than the spot allows
        n = max(2, int(math.ceil(width / (cw * 0.7))))
        for k in range(n):
            x = loc.x - width / 2 + cw / 2 + k * (width - cw) / max(n - 1, 1) + rng.uniform(-6, 6)
            edge = abs((k + 0.5) / n - 0.5) * 2              # 0 middle .. ~1 ends: shorter clumps at the ends
            s = size * rng.uniform(0.9, 1.1) * (1.0 - 0.35 * edge * edge)
            card(m, x, y + rng.uniform(-10, 10), base, s, rng.random() < 0.5, "HG", cw * rng.uniform(0.95, 1.05))
        # v2: no trailing clumps past the ends - the grass is exactly as wide as the hiding place

unreal.EditorLoadingAndSavingUtils.save_current_level()
print("HIDEGRASS_DONE spots", len(spots), "cards", count[0], "reeds hidden", hidden, "kid half", kid_half)
