"""Ghibli clouds for both chapters (after Kristof Dedene "Simple 2D Stylized Clouds"): big flat cards far behind
the level; a noise texture through a hard ramp cuts the cloud shapes (stretched sideways), a second copy of the noise
shifted a little toward the moon gives the lit rim on one side and the shade on the other. Unlit, translucent with
fog off (so the haze does not wash them out), drifting slowly. Works on the open level (Lvl_Ruins02 or Lvl_Forest01),
actors tagged SkyToon (rerunnable). Exec'd at the end of Tools/ch2_dress.py and Tools/forest_look.py."""
import random
import unreal

M = unreal.MaterialEditingLibrary
A = unreal.EditorAssetLibrary
T = unreal.AssetToolsHelpers.get_asset_tools()
E = unreal.MaterialProperty
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
MATS = "/Game/Forest/Materials"
TAGS = "SkyToon"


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


def noise(m, pos, x, y):
    n = node(m, "Noise", x, y)
    n.set_editor_property("noise_function", unreal.NoiseFunction.NOISEFUNCTION_GRADIENT_ALU)
    n.set_editor_property("scale", 1.0)
    n.set_editor_property("levels", 5)
    n.set_editor_property("turbulence", False)
    n.set_editor_property("output_min", 0.0)
    n.set_editor_property("output_max", 1.0)
    link(pos, n, "World Position")
    return n


def build_toon_cloud(m):
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("two_sided", True)
    m.set_editor_property("use_translucency_vertex_fog", False)          # "Apply Fogging" off
    wp = node(m, "WorldPosition", -2400, 0)
    wx = node(m, "ComponentMask", -2200, -60, r=True, g=False, b=False, a=False); link(wp, wx, "")
    wz = node(m, "ComponentMask", -2200, 60, r=False, g=False, b=True, a=False); link(wp, wz, "")
    t = node(m, "Multiply", -2200, 200); link(node(m, "Time", -2400, 200), t, "A"); link(sp(m, "Drift", 12.0, -2400, 300), t, "B")
    ox = node(m, "ObjectPositionWS", -2400, 420)
    oy = node(m, "ComponentMask", -2200, 420, r=False, g=True, b=False, a=False); link(ox, oy, "")      # each card its own clouds
    sx = node(m, "Add", -2050, -60); link(wx, sx, "A"); link(t, sx, "B")
    fx = node(m, "Divide", -1900, -60); link(sx, fx, "A"); link(sp(m, "SizeX", 5200.0, -2050, -180), fx, "B")    # stretched sideways
    fz = node(m, "Divide", -1900, 60); link(wz, fz, "A"); link(sp(m, "SizeZ", 1700.0, -2050, 160), fz, "B")
    seed = node(m, "Multiply", -1900, 420, const_b=0.0013); link(oy, seed, "A")
    p2 = node(m, "AppendVector", -1750, 0); link(fx, p2, "A"); link(fz, p2, "B")
    p3 = node(m, "AppendVector", -1600, 0); link(p2, p3, "A"); link(seed, p3, "B")
    shape = noise(m, p3, -1400, 0)
    off = vp(m, "LightOffset", (-0.05, 0.07, 0.0), -1750, 250)              # toward the moon (upper left)
    offm = node(m, "ComponentMask", -1600, 250, r=True, g=True, b=True, a=False); link(off, offm, "")
    p3o = node(m, "Add", -1450, 250); link(p3, p3o, "A"); link(offm, p3o, "B")
    shade = noise(m, p3o, -1250, 250)
    # vertical falloff: clouds thin out toward the top and the bottom of the card (no hard card edges)
    tc = node(m, "TextureCoordinate", -1600, 600)
    u = node(m, "ComponentMask", -1450, 560, r=True, g=False, b=False, a=False); link(tc, u, "")
    v = node(m, "ComponentMask", -1450, 660, r=False, g=True, b=False, a=False); link(tc, v, "")
    edges = []
    for i, c in enumerate((u, v)):
        om = node(m, "OneMinus", -1300, 560 + 100 * i); link(c, om, "")
        mn = node(m, "Min", -1150, 560 + 100 * i); link(c, mn, "A"); link(om, mn, "B")
        e = node(m, "Multiply", -1000, 560 + 100 * i, const_b=5.0); link(mn, e, "A")
        es = node(m, "Saturate", -850, 560 + 100 * i); link(e, es, "")
        edges.append(es)
    fade = node(m, "Multiply", -700, 600); link(edges[0], fade, "A"); link(edges[1], fade, "B")
    sh2 = node(m, "Multiply", -1100, 0); link(shape, sh2, "A"); link(fade, sh2, "B")
    lo = sp(m, "Cover", 0.55, -1100, -150)
    hi = node(m, "Add", -950, -100); link(lo, hi, "A"); link(sp(m, "Soft", 0.02, -1100, -60), hi, "B")
    alpha = node(m, "SmoothStep", -800, 0); link(lo, alpha, "Min"); link(hi, alpha, "Max"); link(sh2, alpha, "Value")
    op = node(m, "Multiply", -600, 0); link(alpha, op, "A"); link(sp(m, "Opacity", 0.95, -800, 120), op, "B")
    M.connect_material_property(op, "", E.MP_OPACITY)
    d = node(m, "Subtract", -1050, 250); link(shape, d, "A"); link(shade, d, "B")   # > 0 where the cloud turns to the light
    rs = node(m, "SmoothStep", -850, 250)
    link(sp(m, "RimLo", 0.0, -1050, 360), rs, "Min"); link(sp(m, "RimHi", 0.03, -1050, 440), rs, "Max"); link(d, rs, "Value")
    col = node(m, "LinearInterpolate", -600, 250)
    link(vp(m, "ColorShade", (0.08, 0.11, 0.16), -850, 420), col, "A"); link(vp(m, "ColorLit", (0.3, 0.36, 0.42), -850, 520), col, "B")
    link(rs, col, "Alpha")
    em = node(m, "Multiply", -400, 250); link(col, em, "A"); link(sp(m, "Strength", 1.0, -600, 400), em, "B")
    M.connect_material_property(em, "", E.MP_EMISSIVE_COLOR)


METEOR = """float k = floor(T / Period);
float f = frac(T / Period);
float h1 = frac(k * 0.618034);
float h2 = frac(k * 0.414214 + 0.3);
float h3 = frac(k * 0.754878 + 0.2);
float h4 = frac(k * 0.569840 + 0.6);
float dur = 1.1 / Period;
if (f > dur || h3 < 0.3) return 0;
float pr = f / dur;
float2 dir = normalize(float2(h2 > 0.5 ? 1.0 : -1.0, -0.4));
float2 head = float2((h1 * 2 - 1) * 24000, lerp(ZMin, ZMax, h4)) + dir * pr * 26000;
float2 p = float2(W.x - C.x, W.z) - head;
float along = dot(p, -dir);
float perp = abs(dot(p, float2(-dir.y, dir.x)));
float tail = saturate(1 - along / 15000) * step(0, along);
float streak = saturate(1 - perp / (150 * (0.3 + 0.7 * tail)));
float fade = sin(pr * 3.14159);
float glow = saturate(1 - length(p) / 380);
return (streak * tail * tail + glow * glow) * fade;"""


def build_toon_stars(m):
    """Stars: 3D Voronoi distance on a far card -> small round dots (the slice through the cells gives each its own
    size, many cells none); a slow gradient noise picks which shine and makes them twinkle; they fade to the horizon."""
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    m.set_editor_property("two_sided", True)
    m.set_editor_property("use_translucency_vertex_fog", False)
    wp = node(m, "WorldPosition", -2400, 0)
    cell = node(m, "Divide", -2200, 0); link(wp, cell, "A"); link(sp(m, "Cell", 2500.0, -2400, 100), cell, "B")
    vor = node(m, "Noise", -2000, 0)
    vor.set_editor_property("noise_function", unreal.NoiseFunction.NOISEFUNCTION_VORONOI_ALU)
    vor.set_editor_property("scale", 1.0); vor.set_editor_property("levels", 1); vor.set_editor_property("turbulence", False)
    vor.set_editor_property("output_min", 0.0); vor.set_editor_property("output_max", 1.0)
    link(cell, vor, "World Position")
    dot = node(m, "SmoothStep", -1800, 0)
    link(sp(m, "Radius", 0.3, -2000, 120), dot, "Min"); link(node(m, "Constant", -2000, 200, r=0.0), dot, "Max"); link(vor, dot, "Value")
    tw = node(m, "Multiply", -2200, 300); link(node(m, "Time", -2400, 300), tw, "A"); link(sp(m, "Twinkle", 0.25, -2400, 400), tw, "B")
    tws = node(m, "AppendVector", -2050, 300); link(tw, tws, "A"); link(node(m, "Constant2Vector", -2200, 420, r=0.0, g=0.0), tws, "B")
    bd = node(m, "Divide", -2050, 200); link(wp, bd, "A"); link(sp(m, "PickSize", 1300.0, -2200, 200), bd, "B")
    bp = node(m, "Add", -1900, 250); link(bd, bp, "A"); link(tws, bp, "B")
    pick = node(m, "Noise", -1750, 250)
    pick.set_editor_property("noise_function", unreal.NoiseFunction.NOISEFUNCTION_GRADIENT_ALU)
    pick.set_editor_property("scale", 1.0); pick.set_editor_property("levels", 1)
    pick.set_editor_property("output_min", 0.0); pick.set_editor_property("output_max", 1.0)
    link(bp, pick, "World Position")
    ps = node(m, "SmoothStep", -1550, 250)
    link(sp(m, "PickLo", 0.45, -1750, 380), ps, "Min"); link(sp(m, "PickHi", 0.75, -1750, 460), ps, "Max"); link(pick, ps, "Value")
    wz = node(m, "ComponentMask", -2200, 600, r=False, g=False, b=True, a=False); link(wp, wz, "")
    hz = node(m, "SmoothStep", -1900, 600)
    link(sp(m, "ZLo", 6000.0, -2100, 700), hz, "Min"); link(sp(m, "ZHi", 16000.0, -2100, 780), hz, "Max"); link(wz, hz, "Value")
    a = node(m, "Multiply", -1400, 0); link(dot, a, "A"); link(ps, a, "B")
    b = node(m, "Multiply", -1250, 0); link(a, b, "A"); link(hz, b, "B")
    c = node(m, "Multiply", -1100, 0); link(b, c, "A"); link(vp(m, "StarColor", (0.85, 0.9, 1.0), -1300, 150), c, "B")
    e = node(m, "Multiply", -950, 0); link(c, e, "A"); link(sp(m, "Strength", 3.0, -1100, 200), e, "B")
    # shooting stars: every Period seconds (some cycles skipped) a streak with a bright head crosses the sky the
    # camera is looking at (placed around the camera's x, on this far card); DebugOn / DebugTime freeze one for shots
    tsel = node(m, "LinearInterpolate", -1500, 900)
    link(node(m, "Time", -1700, 850), tsel, "A"); link(sp(m, "DebugTime", 0.0, -1700, 930), tsel, "B"); link(sp(m, "DebugOn", 0.0, -1700, 1010), tsel, "Alpha")
    cu = node(m, "Custom", -1200, 900)
    cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    cu.set_editor_property("description", "ShootingStar")
    ins = []
    for nm in ("T", "W", "C", "Period", "ZMin", "ZMax"):
        ci = unreal.CustomInput(); ci.set_editor_property("input_name", nm); ins.append(ci)
    cu.set_editor_property("inputs", ins)
    cu.set_editor_property("code", METEOR)
    link(tsel, cu, "T"); link(wp, cu, "W"); link(node(m, "CameraPositionWS", -1500, 1100), cu, "C")
    link(sp(m, "Period", 9.0, -1500, 1180), cu, "Period"); link(sp(m, "ZMin", 12000.0, -1500, 1260), cu, "ZMin")
    link(sp(m, "ZMax", 22000.0, -1500, 1340), cu, "ZMax")
    mc = node(m, "Multiply", -1000, 900); link(cu, mc, "A"); link(vp(m, "MeteorColor", (0.9, 0.95, 1.0), -1200, 1050), mc, "B")
    ms = node(m, "Multiply", -850, 900); link(mc, ms, "A"); link(sp(m, "MeteorStrength", 10.0, -1000, 1050), ms, "B")
    tot = node(m, "Add", -750, 0); link(e, tot, "A"); link(ms, tot, "B")
    M.connect_material_property(tot, "", E.MP_EMISSIVE_COLOR)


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


def mi(name, parent, vecs, scalars):
    path = MATS + "/" + name
    inst = unreal.load_asset(path) if A.does_asset_exist(path) else \
        T.create_asset(name, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    M.set_material_instance_parent(inst, parent)
    for k, v in vecs.items():
        M.set_material_instance_vector_parameter_value(inst, k, unreal.LinearColor(*v, 1))
    for k, v in scalars.items():
        M.set_material_instance_scalar_parameter_value(inst, k, v)
    A.save_loaded_asset(inst)
    return inst


base = material("M_ToonCloud", build_toon_cloud)
starbase = material("M_ToonStars", build_toon_stars)
level = LES.get_current_level().get_path_name()
ruins = "Lvl_Ruins02" in level
if ruins:
    look = mi("MI_RU_ToonCloud", base, {"ColorShade": (0.06, 0.1, 0.15), "ColorLit": (0.26, 0.33, 0.4)}, {"Strength": 1.0, "Cover": 0.55, "RimLo": -0.02, "RimHi": 0.01})
    skymi = mi("MI_RU_AnimeSky", unreal.load_asset(MATS + "/M_SkyDome"), {"Zenith": (0.006, 0.02, 0.06), "Horizon": (0.07, 0.16, 0.22)}, {"Falloff": 0.18, "Strength": 1.0})
    layers = ((-12000.0, 2600.0, 1800.0, 14000.0, 4200.0, 9.0), (-9500.0, 1500.0, 1100.0, 9000.0, 2600.0, 16.0))
    x0, x1 = -8000.0, 52000.0
    stars = mi("MI_RU_ToonStars", starbase, {}, {"Strength": 8.0, "Radius": 0.3, "ZLo": 4000.0, "ZHi": 14000.0, "DebugOn": 0.0, "ZMin": 18000.0, "ZMax": 30000.0})
else:
    look = mi("MI_FO_ToonCloud", base, {"ColorShade": (0.055, 0.08, 0.125), "ColorLit": (0.13, 0.17, 0.23)}, {"Strength": 1.0, "Cover": 0.58, "SizeX": 9000.0, "SizeZ": 2800.0, "RimLo": -0.02, "RimHi": 0.01})
    skymi = mi("MI_FO_AnimeSky", unreal.load_asset(MATS + "/M_SkyDome"), {"Zenith": (0.005, 0.012, 0.03), "Horizon": (0.05, 0.085, 0.12)}, {"Falloff": 0.18, "Strength": 1.0})
    layers = ((-11500.0, 5600.0, 900.0, 16000.0, 4400.0, 9.0), (-10500.0, 4500.0, 600.0, 12000.0, 3000.0, 16.0))
    x0, x1 = -12000.0, 56000.0
    stars = mi("MI_FO_ToonStars", starbase, {}, {"Strength": 6.0, "Radius": 0.3, "ZLo": 8000.0, "ZHi": 18000.0, "DebugOn": 0.0, "ZMin": 20000.0, "ZMax": 30000.0})
for a in EAS.get_all_level_actors():
    if TAGS in [str(t) for t in a.tags]:
        a.destroy_actor()
    elif a.get_actor_label() == "SkyDome":                 # the anime night gradient
        a.static_mesh_component.set_material(0, skymi)
    elif isinstance(a, unreal.ExponentialHeightFog):        # the haze stops short of the sky dome (it has its own gradient)
        a.get_component_by_class(unreal.ExponentialHeightFogComponent).set_editor_property("fog_cutoff_distance", 50000.0)
plane = unreal.load_asset("/Engine/BasicShapes/Plane")
rng = random.Random(509)
n = 0
for y, z, zj, w, h, drift in layers:
    x = x0
    while x < x1:
        a = EAS.spawn_actor_from_object(plane, unreal.Vector(x, y + rng.uniform(-400, 400), z + rng.uniform(-zj, zj) * 0.4),
                                        unreal.Rotator(roll=90, pitch=0, yaw=0))
        a.set_actor_scale3d(unreal.Vector(w / 100.0, h / 100.0, 1.0))
        c = a.static_mesh_component
        c.set_material(0, look)
        c.set_collision_profile_name("NoCollision")
        c.set_editor_property("cast_shadow", False)
        a.set_actor_label("SkyCloud")
        a.set_folder_path("SkyToon")
        a.tags = [unreal.Name(TAGS)]
        n += 1
        x += w * rng.uniform(0.55, 0.8)
sky = None
for a in EAS.get_all_level_actors():
    if a.get_actor_label() == "SkyDome":
        sky = a
sc = sky.get_actor_location() if sky else unreal.Vector(3000, 0, 0)
rad = (sky.get_actor_scale3d().x * 50.0) if sky else 120000.0     # the engine sphere is 100 across
sy = -0.55 * rad                                                  # a star card well inside the dome, far behind the clouds
half = (rad * rad - sy * sy) ** 0.5 * 0.95
a = EAS.spawn_actor_from_object(plane, unreal.Vector(sc.x, sc.y + sy, half * 0.45), unreal.Rotator(roll=90, pitch=0, yaw=0))
a.set_actor_scale3d(unreal.Vector(2 * half / 100.0, half * 1.0 / 100.0, 1.0))
a.static_mesh_component.set_material(0, stars)
a.static_mesh_component.set_collision_profile_name("NoCollision")
a.static_mesh_component.set_editor_property("cast_shadow", False)
a.set_actor_label("SkyStars")
a.set_folder_path("SkyToon")
a.tags = [unreal.Name(TAGS)]
# the wish chime: Tools/make_wish_chime.py -> Saved/Audio/S_WishChime.wav; HollowSkyChime plays it with each shooting star
if not A.does_asset_exist("/Game/Audio/S_WishChime"):
    import os
    t = unreal.AssetImportTask()
    t.filename = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), "Audio", "S_WishChime.wav")
    t.destination_path = "/Game/Audio"
    t.destination_name = "S_WishChime"
    t.replace_existing = True
    t.automated = True
    t.save = True
    T.import_asset_tasks([t])
ch = EAS.spawn_actor_from_class(unreal.load_class(None, "/Script/Hollowlight.HollowSkyChime"), unreal.Vector(0, 0, 0))
ch.set_editor_property("sound", unreal.load_asset("/Game/Audio/S_WishChime"))
ch.set_actor_label("SkyWishChime")
ch.set_folder_path("SkyToon")
ch.tags = [unreal.Name(TAGS)]
LES.save_current_level()
unreal.log_warning("SKY TOON clouds %d stars at %d %s" % (n, sc.y + sy, "ruins" if ruins else "forest"))
print("SKY TOON clouds", n, "stars at", int(sc.y + sy), "ruins" if ruins else "forest")
