"""Stage and render the opening comic pictures ("The Red Scarf") in /Game/Intro/Lvl_IntroStudio.
Each scene is built from the game's own characters (AHollowPosedFigure: the boy's outfit body + head + scarf rig,
the sister = the same body taller with SM_Sister_Hair / SM_Sister_Coat, adults = Manny + hunter outfit parts)
posed from animation frames plus hand-turned bones, simple set pieces and coloured lights, then shot with a
cine camera to Saved/Screenshots/WindowsEditor/intro_NN.png (2400x1350).
Run in the editor: set builtins.HL_SCENES = [5] (or several) then exec this file (Saved/intro_run.py does it)."""
import builtins
import math
import os
import unreal

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
AT = unreal.AssetToolsHelpers.get_asset_tools()
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
TAG = "IntroScene"
LEVEL = "/Game/Intro/Lvl_IntroStudio"
DIR = "/Game/Intro"
SHOTS = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + "Screenshots/WindowsEditor/"
W, H = 2400, 1350
V = unreal.Vector
R = lambda p=0.0, y=0.0, r=0.0: unreal.Rotator(roll=r, pitch=p, yaw=y)


def load(p):
    return unreal.load_asset(p)


# ------------------------------------------------------------------ assets
def ensure_imports():
    src = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + "KidProps/"
    tasks = []
    for name in ("SM_Sister_Hair", "SM_Sister_Coat", "SM_Kid_HeadBald"):
        if EAL.does_asset_exist(DIR + "/Meshes/" + name) and not getattr(builtins, "HL_REIMPORT", False):
            continue
        t = unreal.AssetImportTask()
        t.filename, t.destination_path, t.automated, t.replace_existing, t.save = src + name + ".fbx", DIR + "/Meshes", True, True, True
        o = unreal.FbxImportUI()
        o.import_mesh, o.import_as_skeletal, o.import_materials, o.import_textures = True, False, False, False
        o.static_mesh_import_data.import_uniform_scale = 100.0
        o.static_mesh_import_data.combine_meshes = True
        o.static_mesh_import_data.auto_generate_collision = False
        t.options = o
        tasks.append(t)
    if tasks:
        unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")
        try:
            AT.import_asset_tasks(tasks)
        finally:
            unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 1")
    bald, kidh = load(DIR + "/Meshes/SM_Kid_HeadBald"), load("/Game/Kid/SM_Kid_Head")
    if bald and kidh:
        for i in range(min(bald.get_num_sections(0), 2)):
            bald.set_material(i, kidh.get_material(i))


_MATS = {}


def mat(name, color, rough=0.8, spec=0.3):
    """M_Silhouette instance /Game/Intro/Materials/MI_<name> (lit, flat colour)."""
    key = "MI_" + name
    if key in _MATS:
        return _MATS[key]
    path = DIR + "/Materials/" + key
    mi = load(path) if EAL.does_asset_exist(path) else AT.create_asset(key, DIR + "/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mi.set_editor_property("parent", load("/Game/Forest/Materials/M_Silhouette"))
    MEL.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(*color, 1.0))
    MEL.set_material_instance_scalar_parameter_value(mi, "Roughness", rough)
    MEL.set_material_instance_scalar_parameter_value(mi, "Specular", spec)
    MEL.update_material_instance(mi)
    _MATS[key] = mi
    return mi


def glow(name, color, strength):
    key = "MI_Glow_" + name
    if key in _MATS:
        return _MATS[key]
    path = DIR + "/Materials/" + key
    mi = load(path) if EAL.does_asset_exist(path) else AT.create_asset(key, DIR + "/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mi.set_editor_property("parent", load("/Game/Forest/Materials/M_Glow"))
    MEL.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(*color, 1.0))
    MEL.set_material_instance_scalar_parameter_value(mi, "Strength", strength)
    MEL.update_material_instance(mi)
    _MATS[key] = mi
    return mi


# ------------------------------------------------------------------ level
def open_studio():
    world = unreal.EditorLevelLibrary.get_editor_world()
    if world and world.get_path_name().startswith(LEVEL):
        return
    LES.save_all_dirty_levels()
    if EAL.does_asset_exist(LEVEL):
        LES.load_level(LEVEL)
    else:
        LES.new_level(LEVEL)
        LES.save_current_level()


def clear():
    for a in EAS.get_all_level_actors():
        if TAG in [str(t) for t in a.tags]:
            a.destroy_actor()


def tagged(a, label):
    a.tags = [TAG]
    a.set_actor_label(label)
    return a


def box(label, c, size, m, rot=(0, 0, 0), mesh="/Engine/BasicShapes/Cube"):
    """A box of size (cm) centred at c."""
    a = EAS.spawn_actor_from_object(load(mesh), V(*c), R(*rot))
    a.set_actor_scale3d(V(size[0] / 100, size[1] / 100, size[2] / 100))
    smc = a.static_mesh_component
    smc.set_material(0, m)
    smc.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    return tagged(a, label)


def mesh(label, path, loc, rot=(0, 0, 0), scale=1.0, m=None):
    a = EAS.spawn_actor_from_object(load(path), V(*loc), R(*rot))
    a.set_actor_scale3d(V(scale, scale, scale) if not isinstance(scale, (tuple, list)) else V(*scale))
    smc = a.static_mesh_component
    if m:
        for i in range(smc.get_num_materials()):
            smc.set_material(i, m)
    smc.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    return tagged(a, label)


def point(label, loc, color, intensity, radius, soft=20.0, shadows=True, vol=0.0):
    a = EAS.spawn_actor_from_class(unreal.PointLight, V(*loc))
    c = a.point_light_component
    c.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
    c.set_intensity(intensity)
    c.set_light_color(unreal.LinearColor(*color, 1.0))
    c.set_attenuation_radius(radius)
    c.set_editor_property("source_radius", soft)
    c.set_cast_shadows(shadows)
    c.set_editor_property("volumetric_scattering_intensity", vol)
    return tagged(a, label)


def spot(label, loc, rot, color, intensity, radius, cone=30.0, soft=10.0, vol=1.0, shadows=True):
    a = EAS.spawn_actor_from_class(unreal.SpotLight, V(*loc), R(*rot))
    c = a.spot_light_component
    c.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
    c.set_intensity(intensity)
    c.set_light_color(unreal.LinearColor(*color, 1.0))
    c.set_attenuation_radius(radius)
    c.set_editor_property("outer_cone_angle", cone)
    c.set_editor_property("inner_cone_angle", cone * 0.5)
    c.set_editor_property("source_radius", soft)
    c.set_editor_property("volumetric_scattering_intensity", vol)
    c.set_cast_shadows(shadows)
    return tagged(a, label)


def rect_light(label, loc, rot, color, intensity, radius, w=100.0, h=100.0, vol=0.5, barn=60.0):
    a = EAS.spawn_actor_from_class(unreal.RectLight, V(*loc), R(*rot))
    c = a.rect_light_component
    c.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
    c.set_intensity(intensity)
    c.set_light_color(unreal.LinearColor(*color, 1.0))
    c.set_attenuation_radius(radius)
    c.set_editor_property("source_width", w)
    c.set_editor_property("source_height", h)
    c.set_editor_property("barn_door_angle", barn)
    c.set_editor_property("volumetric_scattering_intensity", vol)
    return tagged(a, label)


def atmosphere(fog_color, density=0.03, vol=True, albedo=(1, 1, 1), extinction=1.0, ev=0.0, sat=1.0, contrast=1.0, bloom=0.8,
               vignette=0.5, grain=0.15, temp=6500.0, tint_shadows=(0, 0, 0)):
    """Height fog (volumetric) + an unbound post-process volume with a fixed exposure."""
    f = EAS.spawn_actor_from_class(unreal.ExponentialHeightFog, V(0, 0, 0))
    c = f.component
    c.set_editor_property("fog_density", density)
    c.set_editor_property("fog_height_falloff", 0.05)
    c.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(*fog_color, 1.0))
    c.set_editor_property("enable_volumetric_fog", vol)
    c.set_editor_property("volumetric_fog_albedo", unreal.Color(int(albedo[0] * 255), int(albedo[1] * 255), int(albedo[2] * 255), 255))
    c.set_editor_property("volumetric_fog_extinction_scale", extinction)
    c.set_editor_property("volumetric_fog_distance", 6000.0)
    tagged(f, "Fog")
    p = EAS.spawn_actor_from_class(unreal.PostProcessVolume, V(0, 0, 0))
    p.set_editor_property("unbound", True)
    s = p.settings
    for k, v in (("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL), ("auto_exposure_bias", ev),
                 ("auto_exposure_apply_physical_camera_exposure", False),
                 ("bloom_intensity", bloom), ("vignette_intensity", vignette), ("film_grain_intensity", grain),
                 ("white_temp", temp), ("color_saturation", unreal.Vector4(sat, sat, sat, 1.0)),
                 ("color_contrast", unreal.Vector4(contrast, contrast, contrast, 1.0)),
                 ("color_gain_shadows", unreal.Vector4(1.0 + tint_shadows[0], 1.0 + tint_shadows[1], 1.0 + tint_shadows[2], 1.0))):
        s.set_editor_property(k, v)
        try:
            s.set_editor_property("override_" + k, True)
        except Exception:
            pass
    p.set_editor_property("settings", s)
    tagged(p, "Post")


# ------------------------------------------------------------------ characters
_KID = None


def kid_cfg():
    global _KID
    if _KID is None:
        bp = load("/Game/Variant_SideScrolling/Blueprints/BP_SideScrollingCharacter")
        cdo = unreal.get_default_object(bp.generated_class())
        _KID = {n: cdo.get_editor_property(n) for n in ("head_mesh", "head_offset", "head_socket", "scarf_rig_mesh", "scarf_socket",
                                                        "scarf_offset", "outfit_mesh", "kid_scale")}
    return _KID


ANIM = {
    "idle": "/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle",
    "walk": "/Game/Characters/Mannequins/Anims/Unarmed/Walk/MF_Unarmed_Walk_Fwd",
    "jog": "/Game/Characters/Mannequins/Anims/Unarmed/Jog/MF_Unarmed_Jog_Fwd",
    "run": "/Game/Kid/Anims/A_Kid_ScaredRun",
    "kneel": "/Game/Kid/Anims/A_MX_Kneel",
    "push": "/Game/Kid/Anims/A_MX_Push",
    "pull": "/Game/Kid/Anims/A_MX_Pull",
    "look": "/Game/Kid/Anims/A_MX_LookAround",
    "nervous": "/Game/Kid/Anims/A_MX_NervousIdle",
    "sneak": "/Game/Kid/Anims/A_Kid_SneakWalk",
    "hurt": "/Game/Kid/Anims/A_MX_HurtWalk",
    "climb": "/Game/Kid/Anims/A_MX_Climb",
    "rifle": "/Game/Characters/Mannequins/Anims/Rifle/MF_Rifle_Idle_ADS",
    "riflewalk": "/Game/Characters/Mannequins/Anims/Rifle/Walk/MF_Rifle_Walk_Fwd",
    "death": "/Game/Characters/Mannequins/Anims/Death/MM_Death_Front_01",
    "fall": "/Game/Characters/Mannequins/Anims/Unarmed/Jump/MM_Fall_Loop",
}


def figure(label, body, loc, face_yaw, scale, anim=None, t=0.0, bones=None, mat_override=None):
    """A posed figure facing face_yaw (degrees, 0 = +X). bones: [(name, (pitch, yaw, roll), parent_space)]"""
    a = EAS.spawn_actor_from_class(unreal.HollowPosedFigure, V(*loc), R(0, face_yaw - 90.0, 0))
    a.set_actor_scale3d(V(scale, scale, scale))
    a.set_body(load(body) if isinstance(body, str) else body, mat_override)
    if anim:
        a.pose_from_anim(load(ANIM.get(anim, anim)), t)
    for b in bones or []:
        name, rot = b[0], b[1]
        r = R(rot[0], rot[1], rot[2])
        (a.rotate_bone_parent if (len(b) > 2 and b[2]) else a.rotate_bone)(name, r)
    return tagged(a, label)


def scarf_on(fig, color_mi, pose="hang", mat_scarf=None):
    k = kid_cfg()
    part = fig.add_posed_part(k["scarf_rig_mesh"], k["scarf_socket"], k["scarf_offset"], color_mi)
    tails = {"hang": [(0, 0, 0)], "fly": [(0, 0, 0)]}
    builtins.HL_LAST_SCARF = part
    return part


def boy(label, loc, face_yaw, anim="idle", t=0.0, bones=None, scarf=True, scale=1.0):
    k = kid_cfg()
    f = figure(label, k["outfit_mesh"], loc, face_yaw, k["kid_scale"] * scale, anim, t, bones)
    f.add_part(k["head_mesh"], k["head_socket"], k["head_offset"], None)
    if scarf:
        f.add_posed_part(k["scarf_rig_mesh"], k["scarf_socket"], k["scarf_offset"], None)
    return f


def sister(label, loc, face_yaw, anim="idle", t=0.0, bones=None, scarf=False, scale=1.17, coat_scale=1.0):
    k = kid_cfg()
    f = figure(label, k["outfit_mesh"], loc, face_yaw, k["kid_scale"] * scale, anim, t, bones)
    f.add_part(load(DIR + "/Meshes/SM_Kid_HeadBald"), k["head_socket"], k["head_offset"], None)
    f.add_part(load(DIR + "/Meshes/SM_Sister_Hair"), k["head_socket"], k["head_offset"], mat("Hair", (0.012, 0.014, 0.018), 0.6, 0.4))
    coat = unreal.Transform(V(-2.0, 0.0, 0.0), R(0, 0, 0), V(1.0, 1.0, 1.0))
    sc = sister_coat_xform()
    sc = unreal.Transform(sc.translation, sc.rotation.rotator(), V(sc.scale3d.x * coat_scale, sc.scale3d.y * coat_scale, sc.scale3d.z * coat_scale))
    f.add_part(load(DIR + "/Meshes/SM_Sister_Coat"), "pelvis", sc, mat("SisterCoat", (0.09, 0.095, 0.105), 0.75, 0.3))
    if scarf:
        f.add_posed_part(k["scarf_rig_mesh"], k["scarf_socket"], k["scarf_offset"], None)
    return f


def sister_coat_xform():
    # pelvis bone: X up the spine, Y forward-ish, Z sideways (mannequin); coat modelled Z up, X forward
    o = getattr(builtins, "HL_COAT", (0.0, 0.0, 0.0, -90.0, 0.0, 0.0, 1.7))
    return unreal.Transform(V(o[0], o[1], o[2]), R(o[3], o[4], o[5]), V(o[6], o[6], o[6]))


_HUNTER = None


def adult(label, loc, face_yaw, anim="idle", t=0.0, bones=None, hat=True, coat=True, goggles=False, body_mat=None, female=False):
    global _HUNTER
    import json
    if _HUNTER is None:
        _HUNTER = json.load(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + "hunter_outfit.json"))
    m = body_mat or mat("Adult", (0.02, 0.022, 0.026), 0.7, 0.3)
    body = "/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple" if female else "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple"
    f = figure(label, body, loc, face_yaw, 1.0, anim, t, bones, m)
    for p in _HUNTER:
        n = p["mesh"]
        if (n == "SM_Hunter_Hat" and not hat) or (n in ("SM_Hunter_Coat", "SM_Hunter_Skirt") and not coat):
            continue
        xf = unreal.Transform(V(*p["loc"]), unreal.Quat(*p["quat"]).rotator(), V(*p["scale"]))
        f.add_part(load("/Game/Forest/Hunter/" + n), p["socket"], xf, body_mat)
    if goggles:
        gm = load("/Game/Forest/Hunter/SM_HunterGoggles")
        g = f.add_part(gm, "head", goggle_xform(), glow("Visor", (0.4, 0.9, 1.0), 25.0))
    return f


def goggle_xform():
    o = getattr(builtins, "HL_GOG", (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0))
    return unreal.Transform(V(o[0], o[1], o[2]), R(o[3], o[4], o[5]), V(o[6], o[6], o[6]))


# ------------------------------------------------------------------ posing helpers
def axes(fig):
    """World forward / right / up of a figure (it faces face_yaw; the actor is turned -90)."""
    y = math.radians(fig.get_actor_rotation().yaw + 90.0)
    return V(math.cos(y), math.sin(y), 0), V(-math.sin(y), math.cos(y), 0), V(0, 0, 1)


def vadd(*vs):
    out = V(0, 0, 0)
    for k, v in vs:
        out = V(out.x + v.x * k, out.y + v.y * k, out.z + v.z * k)
    return out


def norm(v):
    l = math.sqrt(v.x * v.x + v.y * v.y + v.z * v.z) or 1.0
    return V(v.x / l, v.y / l, v.z / l)


def bone(fig, name):
    return fig.bone_location(name)


def reach(fig, side, target, pole):
    """Hand 'r' or 'l' to a world point, elbow toward pole."""
    return fig.reach_ik("upperarm_" + side, "lowerarm_" + side, "hand_" + side, target, pole)


def scarf_part(fig):
    body = fig.get_editor_property("body")
    for c in fig.get_components_by_class(unreal.PoseableMeshComponent):
        if c != body:
            return c
    return None


def drape(fig, mode="hang", wind=None, spread=1.0, seed=0.0, lift=0.0):
    """Lay the two scarf tails: 'hang' down the back, 'front' down the chest, 'fly' streaming along wind (world)."""
    part = scarf_part(fig)
    if not part:
        return
    fwd, right, up = axes(fig)
    for side, tail in ((1, "a"), (-1, "b")):
        names = ["tail_%s_%d" % (tail, i) for i in range(6)]
        locs = [part.get_bone_location_by_name(n, unreal.BoneSpaces.WORLD_SPACE) for n in names]
        lens = [math.sqrt((locs[i + 1].x - locs[i].x) ** 2 + (locs[i + 1].y - locs[i].y) ** 2 + (locs[i + 1].z - locs[i].z) ** 2) for i in range(5)]
        p = locs[0]
        pts = []
        for i in range(5):
            t = i / 4.0
            if mode == "hang":
                d = vadd((-0.45 + 0.25 * t, fwd), (side * 0.12 * spread, right), (-1.0, up))
            elif mode == "front":
                d = vadd((0.55 - 0.45 * t, fwd), (side * 0.18 * spread, right), (-1.0, up))
            else:
                w = wind or vadd((-1.0, fwd))
                d = vadd((1.0, w), (side * 0.15 * spread, right), (0.25 * math.sin(t * 3.5 + seed + side) + lift - 0.2 * t, up))
            d = norm(d)
            p = vadd((1.0, p), (lens[i], d))
            pts.append(p)
        fig.aim_part_chain(part, names, pts)


# ------------------------------------------------------------------ camera + shot
def camera(loc, look_at, fov=40.0, focus=None, fstop=2.8):
    d = V(look_at[0] - loc[0], look_at[1] - loc[1], look_at[2] - loc[2])
    yaw = math.degrees(math.atan2(d.y, d.x))
    pitch = math.degrees(math.atan2(d.z, math.hypot(d.x, d.y)))
    a = EAS.spawn_actor_from_class(unreal.CineCameraActor, V(*loc), R(pitch, yaw, 0))
    c = a.get_cine_camera_component()
    fb = c.get_editor_property("filmback")
    fb.set_editor_property("sensor_width", 36.0)
    fb.set_editor_property("sensor_height", 20.25)
    c.set_editor_property("filmback", fb)
    c.set_field_of_view(fov)
    fs = c.get_editor_property("focus_settings")
    fs.set_editor_property("focus_method", unreal.CameraFocusMethod.MANUAL if focus else unreal.CameraFocusMethod.DISABLE)
    if focus:
        fs.set_editor_property("manual_focus_distance", focus)
    c.set_editor_property("focus_settings", fs)
    c.set_editor_property("current_aperture", fstop)
    return tagged(a, "Cam")


def shoot(cam, name):
    p = SHOTS + name + ".png"
    if os.path.exists(p):
        os.remove(p)
    EAS.select_nothing()
    try:
        LES.editor_set_game_view(True)
    except Exception:
        pass
    unreal.AutomationLibrary.take_high_res_screenshot(W, H, name + ".png", cam, False, False, unreal.ComparisonTolerance.LOW, "", 0.0)
    unreal.log_warning("INTRO_SHOT_QUEUED " + name)


# ------------------------------------------------------------------ scenes
def floor(m, size=4000, z=0.0):
    return box("Floor", (0, 0, z - 5), (size, size, 10), m)


def scene5():
    """The freezing cell: the sister kneels and wraps her red scarf around the trembling boy."""
    atmosphere((0.01, 0.02, 0.04), density=0.08, ev=-1.6, sat=0.85, contrast=1.15, bloom=1.2, vignette=0.7, temp=8500)
    ice = mat("IceFloor", (0.035, 0.05, 0.075), 0.22, 0.6)
    frost = mat("Frost2", (0.1, 0.13, 0.17), 0.45, 0.5)
    wall = mat("CellWall", (0.025, 0.03, 0.04), 0.85, 0.3)
    floor(ice)
    box("BackWall", (0, -260, 300), (1600, 20, 700), wall)
    # a big barred window behind them, bright and cold
    box("WinGlow", (120, -248, 230), (420, 6, 300), glow("Window2", (0.45, 0.65, 1.0), 2.2))
    for i in range(7):
        box("BarV", (-90 + i * 70, -240, 230), (10, 10, 310), wall)
    for z in (130, 230, 330):
        box("BarH", (120, -240, z), (430, 10, 10), wall)
    rect_light("WinLight", (120, -230, 230), (0, 90, 0), (0.55, 0.75, 1.0), 900, 1600, 400, 300, vol=1.5, barn=80)
    spot("Rim", (380, -200, 320), (-30, 150, 0), (0.6, 0.8, 1.0), 2500, 1200, 25, 20, vol=1.0)
    rect_light("Fluor", (-200, -60, 420), (-90, 0, 0), (0.7, 0.85, 1.0), 80, 900, 160, 15, vol=0.4)
    box("FluorTube", (-200, -60, 440), (170, 16, 6), glow("Fluor", (0.8, 0.92, 1.0), 10.0))
    # icicles along a ledge across the top of the picture
    box("Ledge", (0, 160, 190), (1600, 60, 30), wall)
    import random
    rng = random.Random(5)
    for i in range(60):
        x = -500 + i * 17 + rng.uniform(-6, 6)
        ln = rng.uniform(15, 75)
        ln = ln * 0.6
        mesh("Icicle", "/Engine/BasicShapes/Cone", (x, rng.uniform(140, 175), 176 - ln / 2), (180, 0, 0), (rng.uniform(0.03, 0.07), rng.uniform(0.03, 0.07), ln / 100), frost)
    for i in range(40):                                     # frost crust on the floor
        x, y = rng.uniform(-450, 450), rng.uniform(-220, 160)
        sc = rng.uniform(0.12, 0.45)
        mesh("Frost", "/Engine/BasicShapes/Sphere", (x, y, -6), (0, rng.uniform(0, 360), 0), (sc * 1.4, sc * 0.9, sc * 0.25), frost)
    b = boy("Boy", (30, 0, 0), 180, "kneel", 2.0, bones=[("head", (0, 0, 10)), ("spine_03", (0, 0, 8))])
    s = sister("Sister", (-44, 0, 0), 0, "kneel", 2.0, bones=[("head", (0, 0, 14)), ("spine_03", (0, 0, 6))])
    nk = bone(b, "neck_01")
    fwd, right, up = axes(s)
    reach(s, "r", vadd((1, nk), (-6, V(1, 0, 0)), (9, V(0, 1, 0)), (2, up)), vadd((1, bone(s, "lowerarm_r")), (-30, up), (25, V(0, 1, 0))))
    reach(s, "l", vadd((1, nk), (-6, V(1, 0, 0)), (-9, V(0, 1, 0)), (2, up)), vadd((1, bone(s, "lowerarm_l")), (-30, up), (-25, V(0, 1, 0))))
    reach(b, "r", vadd((1, nk), (6, V(1, 0, 0)), (3, V(0, 1, 0)), (-12, up)), vadd((1, bone(b, "lowerarm_r")), (-30, up)))
    reach(b, "l", vadd((1, nk), (6, V(1, 0, 0)), (-3, V(0, 1, 0)), (-14, up)), vadd((1, bone(b, "lowerarm_l")), (-30, up)))
    drape(b, "front")
    cam = camera((-5, 520, 125), (-5, 0, 85), fov=36, focus=520, fstop=2.4)
    return cam


def house(label, c, w, d, h, wall_m, roof_m, win_m, yaw=0.0, windows=((0.0, 0.5),)):
    """A simple cottage: box body, pitched roof, chimney, lit windows on the +Y face (toward the camera)."""
    x, y, z = c
    box(label + "Body", (x, y, z + h / 2), (w, d, h), wall_m, (0, yaw, 0))
    for s in (1, -1):                                          # two roof slabs
        box(label + "Roof", (x, y + s * d * 0.25, z + h + d * 0.22), (w * 1.12, d * 0.62, 12), roof_m, (0, yaw, s * 38))
    box(label + "Chimney", (x + w * 0.28, y - d * 0.1, z + h + d * 0.45), (w * 0.09, w * 0.09, d * 0.5), roof_m, (0, yaw, 0))
    for fx, fz in windows:
        box(label + "Win", (x + fx * w, y + d / 2 + 1, z + h * fz), (w * 0.16, 2, h * 0.24), win_m, (0, yaw, 0))


def scene1():
    """Sunset over the village: the boy and his sister run through the meadow; the guardian watches from home."""
    atmosphere((0.9, 0.38, 0.12), density=0.035, vol=False, ev=-0.4, sat=1.15, contrast=1.1, bloom=1.4, vignette=0.75, temp=5200,
               albedo=(1.0, 0.75, 0.55), extinction=0.6)
    sil = mat("Sil", (0.006, 0.005, 0.006), 0.9, 0.2)
    ground = mat("Meadow2", (0.16, 0.08, 0.035), 0.7, 0.5)
    far = mat("FarHill", (0.12, 0.05, 0.035), 0.95, 0.1)
    warm = glow("HomeWin", (1.0, 0.6, 0.2), 12.0)
    floor(glow("Meadow", (0.55, 0.24, 0.08), 0.22), 12000)
    # sky: a huge gradient-ish wall of glow bands behind everything, and a low sun
    lo, mid, hi = (1.0, 0.6, 0.22), (0.95, 0.36, 0.18), (0.4, 0.14, 0.24)
    for i in range(48):
        t = i / 47.0
        a, b2, u = (lo, mid, t / 0.45) if t < 0.45 else (mid, hi, (t - 0.45) / 0.55)
        col = tuple(a[k] + (b2[k] - a[k]) * u for k in range(3))
        box("Sky%d" % i, (0, -6000, -200 + i * 67), (20000, 10, 68), glow("SkyC%d" % i, col, 3.0 - 1.9 * t))
    mesh("Sun", "/Engine/BasicShapes/Sphere", (250, -5900, 520), (0, 0, 0), 7.0, glow("Sun", (1.0, 0.8, 0.45), 30.0))
    # rolling hills and a pine line on the horizon
    import random
    rng = random.Random(1)
    for i in range(9):
        mesh("Hill", "/Engine/BasicShapes/Sphere", (-4000 + i * 1000, -4400 + rng.uniform(-300, 300), -520), (0, 0, 0),
             (rng.uniform(16, 24), 10, rng.uniform(10, 14)), far)
    for i in range(46):
        p = rng.choice(["/Game/LostForest/Meshes/SM_LF_Pine_A", "/Game/LostForest/Meshes/SM_LF_Pine_B"])
        mesh("Pine", p, (-3200 + i * 140 + rng.uniform(-50, 50), -3800 + rng.uniform(-300, 200), 0), (0, rng.uniform(0, 360), 0), rng.uniform(0.2, 0.42), mat("PineFar", (0.06, 0.025, 0.02), 0.95, 0.1))
    # houses: one left, one right (the guardian's), lit windows
    house("HouseL", (-820, -1400, 0), 420, 320, 240, sil, sil, warm, windows=((-0.25, 0.45), (0.22, 0.45)))
    house("HouseR", (700, -1500, 0), 460, 340, 260, sil, sil, warm, windows=((-0.3, 0.45), (0.18, 0.45)))
    point("HomeGlowL", (-820, -1200, 120), (1.0, 0.55, 0.2), 120, 500)
    point("HomeGlowR", (700, -1300, 120), (1.0, 0.55, 0.2), 120, 500)
    # windmill behind the right house
    wx, wy = 1250, -2600
    mesh("MillTower", "/Engine/BasicShapes/Cone", (wx, wy, 380), (0, 0, 0), (0.9, 0.9, 7.6), sil)
    for k in range(4):
        box("MillBlade", (wx, wy + 60, 760), (34, 6, 520), sil, (k * 45.0 + 10, 0, 0))
    mesh("MillHub", "/Engine/BasicShapes/Cylinder", (wx, wy + 60, 760), (90, 0, 0), (0.4, 0.4, 0.2), sil)
    # fences
    for i in range(9):
        box("FencePost", (-1100 + i * 90, 120 + i * 18, 45), (12, 12, 90 + rng.uniform(-10, 10)), sil, (0, 0, rng.uniform(-6, 6)))
    for z in (35, 70):
        box("FenceRail", (-740, 190, z), (820, 6, 8), sil, (0, 11, 0))
    for i in range(8):
        box("FencePostR", (420 + i * 85, -420 - i * 30, 45), (12, 12, 90), sil, (0, 0, rng.uniform(-8, 8)))
    for z in (35, 70):
        box("FenceRailR", (718, -525, z), (620, 6, 8), sil, (0, -19, 3))
    # foreground: a big dark tree hanging over the top left, grass tufts along the bottom
    mesh("TreeFG", "/Game/Forest/Meshes/SM_LP_Tree_B", (-300, 200, -20), (0, 40, 0), 0.36, sil)
    for i in range(30):
        gx = -420 + i * 25 + rng.uniform(-10, 10)
        if -200 < gx < 260:
            continue
        mesh("Grass", "/Game/LostForest/Env/SM_LF_Grass", (gx, 230 + rng.uniform(-30, 60), 0), (0, rng.uniform(0, 360), 0), rng.uniform(0.4, 0.9), sil)
    # the guardian in the doorway of the right house, watching
    adult("Guardian", (520, -1250, 0), 150, "idle", 0.5, hat=False, coat=True, body_mat=sil)
    # the kids running to the right through the meadow
    b = boy("Boy", (-120, 40, 0), 0, "jog", 0.1, scarf=False, bones=[("spine_03", (0, 0, -12)), ("head", (0, 0, -14))])
    s = sister("Sister", (55, -20, 0), 0, "jog", 0.42, scarf=True, coat_scale=0.8, bones=[("head", (0, 0, 4))])
    drape(s, "fly", wind=V(-1, 0.15, 0.1), lift=0.15)
    # warm sun back-light + rim on the kids
    spot("SunRim", (700, -1200, 260), (-8, 112, 0), (1.0, 0.6, 0.3), 9000, 3000, 30, 50, vol=1.5)
    point("Fill", (-200, 500, 200), (0.6, 0.35, 0.3), 25, 900, shadows=False)
    sun = EAS.spawn_actor_from_class(unreal.DirectionalLight, V(0, 0, 500), R(-6, 95, 0))
    sc = sun.get_component_by_class(unreal.DirectionalLightComponent)
    sc.set_intensity(4.0)
    sc.set_light_color(unreal.LinearColor(1.0, 0.55, 0.25, 1.0))
    tagged(sun, "SunDir")
    return camera((0, 470, 14), (0, 0, 80), fov=50, focus=470, fstop=4.0)


def rain(n, x0, x1, y0, y1, z0, z1, seed=2, strength=0.8, tilt=8.0, length=55.0):
    import random
    rng = random.Random(seed)
    m = glow("Rain", (0.55, 0.65, 0.85), strength)
    for i in range(n):
        box("Rain", (rng.uniform(x0, x1), rng.uniform(y0, y1), rng.uniform(z0, z1)), (0.5, 0.5, length * rng.uniform(0.6, 1.2)), m, (tilt, 0, 0))


def wall_with_hole(label, cx, y, w, h, hole_x, hole_z, hw, hh, m, depth=20):
    """A wall in the XZ plane (facing +Y) from z 0 to h, with a rectangular window hole."""
    left, right = cx - w / 2, cx + w / 2
    box(label + "L", ((left + hole_x - hw / 2) / 2, y, h / 2), (hole_x - hw / 2 - left, depth, h), m)
    box(label + "R", ((right + hole_x + hw / 2) / 2, y, h / 2), (right - hole_x - hw / 2, depth, h), m)
    box(label + "B", (hole_x, y, (hole_z - hh / 2) / 2), (hw, depth, hole_z - hh / 2), m)
    box(label + "T", (hole_x, y, (h + hole_z + hh / 2) / 2), (hw, depth, h - hole_z - hh / 2), m)


def scene2():
    """Night, rain: through the warm window the guardian takes an envelope of money for the children."""
    atmosphere((0.02, 0.035, 0.07), density=0.05, ev=-1.2, sat=0.9, contrast=1.15, bloom=1.3, vignette=0.75, temp=7800,
               albedo=(0.7, 0.8, 1.0), extinction=0.8)
    sil = mat("Sil", (0.006, 0.005, 0.006), 0.9, 0.2)
    wet = mat("WetGround", (0.01, 0.012, 0.016), 0.15, 0.8)
    floor(wet, 8000)
    # the house front with a big window; behind it the lit room
    wall_with_hole("Front", -360, 0, 1200, 300, -60, 165, 300, 180, sil)
    box("Corner", (245, -150, 150), (20, 300, 300), sil)
    box("Sill", (-60, 25, 70), (330, 40, 12), sil)
    box("MullionV", (-60, 2, 170), (10, 8, 190), sil)
    box("MullionH", (-60, 2, 175), (300, 8, 8), sil)
    box("Roof", (-330, -120, 380), (1260, 520, 16), sil, (0, 0, -24))
    box("RoofEdge", (-330, 120, 278), (1270, 14, 30), sil)
    # night sky: deep blue with a pale band low down, a distant roofline
    for i in range(30):
        t = i / 29.0
        col = (0.05 + 0.12 * (1 - t), 0.08 + 0.15 * (1 - t), 0.16 + 0.22 * (1 - t))
        box("NightSky%d" % i, (0, -3000, -100 + i * 60), (12000, 10, 61), glow("Night%d" % i, col, 1.2))
    box("FarRoof", (-1400, -1800, 250), (900, 500, 14), sil, (0, 0, 25))
    box("FarRoof2", (-1000, -1800, 250), (900, 500, 14), sil, (0, 0, -25))
    box("FarHouse", (-1200, -1800, 120), (800, 400, 240), sil)
    box("FarWin", (-1100, -1595, 120), (60, 4, 70), glow("HomeWinFar", (1.0, 0.55, 0.2), 6.0))
    box("RoomBack", (-80, -420, 150), (560, 10, 300), glow("RoomWarm", (1.0, 0.55, 0.18), 3.5))
    box("RoomFloor", (-60, -200, -2), (900, 420, 4), mat("RoomFloor", (0.1, 0.05, 0.02)))
    point("RoomLamp", (-60, -250, 260), (1.0, 0.6, 0.25), 600, 900)
    rect_light("WinSpill", (-60, 10, 170), (0, 90, 0), (1.0, 0.6, 0.25), 300, 1200, 300, 190, vol=2.0, barn=50)
    # inside: the guardian (left) and the buyer in a hat (right), the envelope between them
    g = adult("Guardian", (-140, -170, 0), 0, "idle", 0.5, hat=False, coat=False, body_mat=sil)
    a = adult("Buyer", (25, -170, 0), 180, "idle", 1.2, hat=True, coat=False, body_mat=sil)
    mid = V(-55, -170, 125)
    reach(g, "r", vadd((1, mid), (-6, V(1, 0, 0))), vadd((1, bone(g, "lowerarm_r")), (-30, V(0, 0, 1)), (20, V(0, 1, 0))))
    reach(a, "l", vadd((1, mid), (6, V(1, 0, 0))), vadd((1, bone(a, "lowerarm_l")), (-30, V(0, 0, 1)), (20, V(0, 1, 0))))
    box("Envelope", (-55, -170, 128), (24, 2, 15), mat("Paper", (0.5, 0.42, 0.3), 0.8), (0, 0, 10))
    # outside: fence in front, power pole on the right, a second roof in the distance
    import random
    rng = random.Random(3)
    for i in range(10):
        box("Picket", (-700 + i * 75, 380, 60), (14, 10, 120 + rng.uniform(-15, 15)), sil, (0, 0, rng.uniform(-6, 6)))
    for z in (40, 95):
        box("Rail", (-360, 380, z), (720, 8, 10), sil)
    mesh("Pole", "/Engine/BasicShapes/Cylinder", (560, -700, 400), (0, 0, 0), (0.25, 0.25, 8.0), sil)
    box("PoleBar", (560, -700, 700), (220, 12, 14), sil)
    box("PoleBar2", (560, -700, 640), (160, 12, 12), sil)
    mesh("TreeR", "/Game/LostForest/Meshes/SM_LF_Pine_A", (900, -1500, 0), (0, 0, 0), 0.9, sil)
    mesh("TreeR2", "/Game/LostForest/Meshes/SM_LF_Pine_B", (1150, -1900, 0), (0, 50, 0), 1.0, sil)
    for k in (-1, 1):
        box("Wire", (300, -400, 690 + 20 * k), (900, 2, 2), sil, (0, 35, 4 * k))
    rain(900, -800, 900, 60, 650, -20, 700, strength=1.0)
    # cold moonlight from behind-right for rim
    spot("Moon", (700, -300, 800), (-35, 150, 0), (0.45, 0.6, 1.0), 3000, 2500, 40, 80, vol=1.5)
    return camera((40, 760, 150), (40, 0, 185), fov=50, focus=760, fstop=5.6)


def gear(fig, mesh_path, socket, fwd_off, up_off, size, m, side_off=0.0, rot=(0, 0, 0)):
    """Attach a static mesh to a figure's bone, placed in WORLD terms (forward/up of the figure) from the current pose.
    size = (forward, side, up) extent in cm of the basic shape (100-unit cube / sphere)."""
    body = fig.get_editor_property("body")
    st = body.get_socket_transform(socket, unreal.RelativeTransformSpace.RTS_WORLD)
    f, r, u = axes(fig)
    loc = vadd((1, st.translation), (fwd_off, f), (up_off, u), (side_off, r))
    yaw = fig.get_actor_rotation().yaw + 90.0
    want = unreal.Transform(loc, R(rot[0], yaw + rot[1], rot[2]), V(size[0] / 100, size[1] / 100, size[2] / 100))
    rel = want.make_relative(st)
    return fig.add_part(load(mesh_path), socket, rel, m)


def guard(label, loc, face_yaw, anim="idle", t=0.0, bones=None):
    """Lab guard: mannequin + round helmet with a glowing cyan visor slit, armoured vest and shoulder pads."""
    sil = mat("Sil", (0.006, 0.005, 0.006), 0.9, 0.2)
    armour = mat("Armour", (0.02, 0.022, 0.026), 0.45, 0.6)
    g = adult(label, loc, face_yaw, anim, t, bones, hat=False, coat=False, body_mat=sil)
    sph, cube = "/Engine/BasicShapes/Sphere", "/Engine/BasicShapes/Cube"
    gear(g, sph, "head", 1, 11, (30, 28, 27), armour)
    gear(g, cube, "head", 1, 18, (32, 30, 4), armour, rot=(-6, 0, 0))              # brim ridge
    gear(g, cube, "head", 13, 9, (5, 22, 4.5), glow("GuardVisor", (0.3, 0.95, 1.0), 40.0))
    gear(g, cube, "spine_04", 4, -2, (30, 44, 40), armour)
    for sd in (-1, 1):
        gear(g, sph, "upperarm_" + ("r" if sd > 0 else "l"), 0, 4, (20, 20, 16), armour)
    return g


def scene3():
    """Taken: night, rain, a black van with red lights; a guard carries the sister in; the boy runs after her;
    the guardian stands in his lit doorway and turns away."""
    atmosphere((0.02, 0.03, 0.06), density=0.05, ev=-1.2, sat=0.95, contrast=1.15, bloom=1.4, vignette=0.75, temp=7800,
               albedo=(0.7, 0.8, 1.0), extinction=0.8)
    sil = mat("Sil", (0.006, 0.005, 0.006), 0.9, 0.2)
    van = mat("Van", (0.012, 0.013, 0.016), 0.35, 0.6)
    floor(mat("WetGround", (0.01, 0.012, 0.016), 0.15, 0.8), 8000)
    for i in range(30):
        tt = i / 29.0
        col = (0.05 + 0.1 * (1 - tt), 0.07 + 0.13 * (1 - tt), 0.14 + 0.2 * (1 - tt))
        box("NightSky%d" % i, (0, -3000, -100 + i * 60), (12000, 10, 61), glow("Night%d" % i, col, 1.2))
    # the van: box truck, rear open toward the left, ramp down
    vx0, vx1, vy = 300, 900, -480
    box("VanBody", ((vx0 + vx1) / 2 + 20, vy, 160), (vx1 - vx0, 260, 250), van)
    box("VanInside", (vx0 + 12, vy, 160), (6, 230, 225), mat("VanDark", (0.0, 0.0, 0.0), 1.0, 0.0))
    box("VanDoor", (vx0 + 10, vy - 190, 160), (8, 120, 250), van, (0, -30, 0))
    box("VanFloorLip", (vx0, vy, 32), (30, 250, 12), van)
    box("Ramp", (vx0 - 95, vy, 18), (200, 150, 6), van, (9, 0, 0))
    rect_light("VanInLight", (vx0 + 300, vy, 230), (-30, 180, 0), (0.5, 0.65, 1.0), 120, 900, 120, 60, vol=1.0)
    for z in (60, 255):
        for sy in (-1, 1):
            box("TailLight", (vx0 - 2, vy + sy * 118, z), (4, 14, 10), glow("TailRed", (1.0, 0.04, 0.03), 60.0))
    point("RedL", (vx0 - 30, vy + 120, 70), (1.0, 0.05, 0.03), 50, 600)
    point("RedR", (vx0 - 30, vy - 120, 250), (1.0, 0.05, 0.03), 40, 500)
    for w in (vx0 + 120, vx1 - 100):
        mesh("Wheel", "/Engine/BasicShapes/Cylinder", (w, vy + 135, 40), (90, 0, 0), (0.8, 0.8, 0.3), sil)
    # the guardian's house back left: lit doorway, the guardian turning away
    box("House", (-850, -1400, 160), (700, 400, 320), sil)
    box("HouseRoof", (-850, -1400, 360), (760, 460, 14), sil, (0, 0, 22))
    box("Door", (-710, -1198, 110), (110, 4, 220), glow("DoorWarm", (1.0, 0.55, 0.18), 5.0))
    box("HWin", (-980, -1198, 170), (110, 4, 90), glow("HomeWin", (1.0, 0.6, 0.2), 12.0))
    point("DoorSpill", (-710, -1140, 150), (1.0, 0.55, 0.2), 150, 600)
    adult("Guardian", (-710, -1175, 0), -60, "idle", 0.3, hat=False, coat=False, body_mat=sil)
    # guard carrying the sister up the ramp; she reaches back for her brother
    g1 = guard("Guard1", (215, -450, 14), 0, "walk", 0.4)
    s = sister("Sister", (120, -400, 6), 180, "pull", 0.6, bones=[("spine_01", (0, 0, 15)), ("spine_03", (0, 0, 15)), ("head", (0, 0, 10))], scarf=True, coat_scale=0.85)
    hand = vadd((1, bone(g1, "pelvis")), (-45, V(1, 0, 0)), (10, V(0, 1, 0)), (0, V(0, 0, 1)))
    reach(g1, "l", hand, vadd((1, bone(g1, "lowerarm_l")), (-30, V(0, 0, 1))))
    reach(s, "r", hand, vadd((1, bone(s, "lowerarm_r")), (-25, V(0, 0, 1))))
    reach(s, "l", vadd((1, bone(s, "clavicle_l")), (-45, V(1, 0, 0)), (12, V(0, 0, 1)), (15, V(0, 1, 0))), vadd((1, bone(s, "lowerarm_l")), (-25, V(0, 0, 1))))
    drape(s, "fly", wind=V(1, 0.2, 0), lift=0.1)
    # a second guard right foreground, a third by the doors
    guard("Guard2", (470, -120, 0), 170, "rifle", 0.5)
    guard("Guard3", (-420, -650, 0), 20, "idle", 0.8)
    # the boy running in from the left, arm out
    b = boy("Boy", (-70, 30, 0), 5, "run", 0.35, scarf=False)
    reach(b, "r", vadd((1, bone(b, "neck_01")), (45, V(1, 0, 0)), (10, V(0, 0, 1)), (-10, V(0, 1, 0))), vadd((1, bone(b, "lowerarm_r")), (-20, V(0, 0, 1))))
    import random
    rng = random.Random(4)
    for i in range(8):
        box("Puddle", (rng.uniform(-500, 600), rng.uniform(-100, 300), 0.5), (rng.uniform(80, 220), rng.uniform(40, 90), 1), mat("Puddle", (0.0, 0.0, 0.0), 0.02, 1.0))
    rain(900, -800, 900, -400, 600, -20, 700, strength=0.9)
    spot("Moon", (300, -1400, 600), (-20, 90, 0), (0.45, 0.6, 1.0), 9000, 3500, 40, 80, vol=1.5)
    spot("RimL", (-500, -900, 400), (-15, 60, 0), (0.45, 0.6, 1.0), 5000, 2500, 35, 50, vol=0.8)
    return camera((-10, 520, 45), (90, -250, 120), fov=52, focus=700, fstop=5.6)


def lab_logo(c, size, m):
    """The lab's mark on a wall facing +Y: a hexagon outline with a double helix inside."""
    x, y, z = c
    for k in range(6):
        a = math.radians(k * 60 + 30)
        px, pz = x + math.cos(a) * size * 0.866, z + math.sin(a) * size * 0.866
        box("LogoHex", (px, y, pz), (size * 1.04, 2, size * 0.07), m, (k * 60 + 30 + 90, 0, 0))
    for i in range(13):
        tt = i / 12.0
        zz = z - size * 0.6 + tt * size * 1.2
        for ph in (0, math.pi):
            xx = x + math.sin(tt * 2 * math.pi + ph) * size * 0.25
            mesh("LogoDNA", "/Engine/BasicShapes/Sphere", (xx, y, zz), (0, 0, 0), size * 0.0011, m)
        if i % 2 == 0:
            box("LogoRung", (x, y, zz), (abs(math.sin(tt * 2 * math.pi)) * size * 0.5 + 1, 1.5, size * 0.03), m)


def tank(label, c, specimen="/Game/LostForest/Lab/SM_Specimen_A", h=330, r=70):
    x, y, z = c
    dark = mat("LabMetal", (0.015, 0.018, 0.022), 0.4, 0.6)
    mesh(label + "Liquid", "/Engine/BasicShapes/Cylinder", (x, y, z + 40 + h / 2), (0, 0, 0), (r * 2 / 100, r * 2 / 100, h / 100), glow("TankCyan", (0.25, 0.85, 1.0), 2.4))
    mesh(label + "Base", "/Engine/BasicShapes/Cylinder", (x, y, z + 20), (0, 0, 0), ((r + 18) * 2 / 100, (r + 18) * 2 / 100, 0.4), dark)
    mesh(label + "Cap", "/Engine/BasicShapes/Cylinder", (x, y, z + 60 + h), (0, 0, 0), ((r + 14) * 2 / 100, (r + 14) * 2 / 100, 0.4), dark)
    mesh(label + "Spec", specimen, (x, y + r - 34, z + 80), (0, 90, 0), 1.1, mat("Sil", (0.006, 0.005, 0.006), 0.9, 0.2))
    point(label + "Light", (x, y - r - 40, z + 200), (0.3, 0.85, 1.0), 300, 700, shadows=False)


def scene4():
    """The lab: guards march the children past glowing tanks; a scientist watches from the walkway above."""
    atmosphere((0.01, 0.03, 0.05), density=0.06, ev=-1.0, sat=0.95, contrast=1.15, bloom=1.4, vignette=0.75, temp=8500,
               albedo=(0.7, 0.9, 1.0), extinction=0.7)
    sil = mat("Sil", (0.006, 0.005, 0.006), 0.9, 0.2)
    wall = mat("LabWall", (0.02, 0.028, 0.035), 0.6, 0.4)
    floor(mat("LabWet", (0.012, 0.016, 0.02), 0.12, 0.8), 6000)
    box("BackWall", (300, -700, 400), (3000, 20, 800), wall)
    for i in range(7):
        box("Pillar", (-600 + i * 330, -680, 400), (50, 40, 800), sil)
    lab_logo((225, -688, 500), 105, glow("Logo", (0.6, 0.85, 1.0), 4.0))
    # tanks along the right
    for i, (tx, sp) in enumerate(((560, "A"), (820, "B"), (1080, "A"))):
        tank("Tank%d" % i, (tx, -420, 0), "/Game/LostForest/Lab/SM_Specimen_" + sp)
    # walkway above with railing and the scientist
    box("Walkway", (400, -560, 330), (1900, 160, 14), sil)
    for i in range(20):
        box("RailPost", (-500 + i * 95, -485, 375), (5, 5, 90), sil)
    box("Rail", (400, -485, 420), (1900, 5, 5), sil)
    box("Rail2", (400, -485, 380), (1900, 4, 4), sil)
    adult("Scientist", (330, -570, 337), 230, "idle", 0.4, hat=False, coat=True, body_mat=sil)
    # ceiling lights
    for i in range(4):
        x = -400 + i * 500
        box("CeilTube", (x, -250, 700), (220, 18, 8), glow("Fluor", (0.8, 0.92, 1.0), 10.0))
        rect_light("Ceil%d" % i, (x, -250, 690), (-90, 0, 0), (0.7, 0.85, 1.0), 120, 1200, 220, 20, vol=1.2)
    # the escort, walking right
    guard("GuardA", (-210, -30, 0), 0, "walk", 0.1)
    b = boy("Boy", (-30, 10, 0), 0, "walk", 0.5, scarf=False)
    s = sister("Sister", (95, -60, 0), 0, "walk", 0.0, scarf=True, coat_scale=0.9)
    drape(s, "hang")
    guard("GuardB", (280, -100, 0), 0, "walk", 0.6)
    guard("GuardC", (-400, -230, 0), 0, "walk", 0.3)
    spot("BackRim", (900, -400, 300), (-10, 175, 0), (0.4, 0.8, 1.0), 4000, 2500, 40, 60, vol=1.5)
    spot("RimGA", (-150, -600, 250), (-10, 120, 0), (0.4, 0.8, 1.0), 2500, 1200, 30, 40, vol=0.6)
    return camera((-260, 500, 130), (140, -300, 210), fov=55, focus=560, fstop=5.6)


def scene6():
    """Separation: red alarm light; two guards drag the sister through a door; the boy reaches after her."""
    atmosphere((0.04, 0.01, 0.01), density=0.06, ev=-1.2, sat=1.0, contrast=1.2, bloom=1.5, vignette=0.8, temp=6500,
               albedo=(1.0, 0.7, 0.7), extinction=0.7)
    sil = mat("Sil", (0.006, 0.005, 0.006), 0.9, 0.2)
    wall = mat("CellWall", (0.025, 0.03, 0.04), 0.85, 0.3)
    floor(mat("LabWet", (0.012, 0.016, 0.02), 0.12, 0.8), 5000)
    # the cell's front wall with the open door; beyond it a red corridor
    wall_with_hole("DoorWall", 100, -420, 1600, 520, 90, 160, 300, 320, wall, depth=30)
    for sx in (-1, 1):
        box("DoorFrame", (90 + sx * 158, -400, 165), (16, 40, 330), sil)
    box("DoorLintel", (90, -400, 330), (330, 40, 16), sil)
    box("SlidingDoor", (330, -400, 160), (290, 12, 320), mat("DoorMetal", (0.02, 0.02, 0.025), 0.4, 0.6))
    box("CorridorBack", (90, -1000, 250), (1400, 10, 500), glow("AlarmRed", (1.0, 0.06, 0.04), 1.6))
    box("CorridorL", (-200, -700, 250), (10, 600, 500), mat("RedWall", (0.05, 0.01, 0.01), 0.6, 0.3))
    box("CorridorR", (380, -700, 250), (10, 600, 500), mat("RedWall", (0.05, 0.01, 0.01), 0.6, 0.3))
    for i in range(5):
        box("Panel", (-195, -500 - i * 110, 230), (6, 90, 340), sil)
    box("AlarmLamp", (90, -440, 470), (120, 20, 14), glow("AlarmLamp", (1.0, 0.1, 0.06), 40.0))
    spot("AlarmSpot", (90, -460, 460), (-70, 90, 0), (1.0, 0.08, 0.05), 3000, 1400, 40, 30, vol=2.0)
    point("CorridorRed", (90, -800, 250), (1.0, 0.06, 0.04), 800, 1200)
    rect_light("DoorSpill", (90, -450, 160), (0, 90, 0), (1.0, 0.08, 0.05), 400, 1500, 280, 300, vol=2.0, barn=60)
    # two guards dragging the sister into the corridor; she twists back, reaching for her brother
    gl = guard("GuardL", (115, -640, 0), -95, "walk", 0.2)
    gr = guard("GuardR", (245, -660, 0), -85, "walk", 0.7)
    s = sister("Sister", (175, -540, 0), 90, "pull", 0.6, scarf=False, coat_scale=0.9)
    reach(gl, "r", vadd((1, bone(s, "upperarm_l")), (-4, V(1, 0, 0))), vadd((1, bone(gl, "lowerarm_r")), (-30, V(0, 0, 1))))
    reach(gr, "l", vadd((1, bone(s, "upperarm_r")), (4, V(1, 0, 0))), vadd((1, bone(gr, "lowerarm_l")), (-30, V(0, 0, 1))))
    reach(s, "r", vadd((1, bone(s, "clavicle_r")), (40, V(0, 1, 0)), (25, V(0, 0, 1)), (-15, V(1, 0, 0))), vadd((1, bone(s, "lowerarm_r")), (-25, V(0, 0, 1))))
    # the boy, close to camera at the left, back to us, arm stretched toward her - the red scarf on him now
    b = boy("Boy", (-345, 190, 0), -50, "run", 0.2, scarf=True, scale=1.0)
    reach(b, "r", vadd((1, bone(b, "clavicle_r")), (25, V(0, -1, 0)), (50, V(0, 0, 1)), (30, V(1, 0, 0))), vadd((1, bone(b, "lowerarm_r")), (-25, V(0, 0, 1))))
    drape(b, "fly", wind=V(-0.6, 1, 0.1), lift=0.1)
    point("WallRed", (-350, -150, 300), (1.0, 0.08, 0.05), 120, 900, shadows=False)
    point("WallRed2", (550, -150, 300), (1.0, 0.08, 0.05), 80, 900, shadows=False)
    import random
    rng = random.Random(6)
    return camera((-500, 520, 48), (20, -350, 160), fov=42, focus=800, fstop=4.0)


def scene7():
    """Escape: the boy has cried himself to sleep against the cell wall; beyond the bars, alarms - a security robot
    chases another child down the corridor."""
    atmosphere((0.03, 0.02, 0.03), density=0.07, ev=-1.2, sat=1.0, contrast=1.2, bloom=1.4, vignette=0.8, temp=7500,
               albedo=(0.9, 0.8, 0.9), extinction=0.7)
    sil = mat("Sil", (0.006, 0.005, 0.006), 0.9, 0.2)
    wall = mat("CellWall", (0.025, 0.03, 0.04), 0.85, 0.3)
    floor(mat("LabWet", (0.012, 0.016, 0.02), 0.12, 0.8), 5000)
    # the cell: side wall on the left where the boy sleeps, a barred front opening onto the corridor
    box("SideWall", (-420, -100, 300), (20, 900, 600), wall)
    box("FrontL", (-330, -450, 300), (200, 30, 600), wall)
    box("FrontTop", (200, -450, 520), (900, 30, 160), wall)
    for i in range(9):
        box("Bar", (-180 + i * 75, -450, 220), (9, 9, 440), sil)
    box("BarRail", (200, -450, 50), (900, 12, 12), sil)
    # corridor beyond: red alarm lamps, a far bright exit, pipes
    box("CorrBack", (200, -1200, 250), (2400, 10, 500), glow("CorrGlow", (0.7, 0.18, 0.16), 0.35))
    box("CorrExit", (650, -1190, 150), (220, 6, 300), glow("ExitWhite", (0.8, 0.9, 1.0), 4.0))
    for i in range(3):
        x = -100 + i * 400
        box("AlarmLamp%d" % i, (x, -900, 470), (60, 20, 14), glow("AlarmLamp", (1.0, 0.1, 0.06), 40.0))
        spot("Alarm%d" % i, (x, -900, 460), (-80, 90, 0), (1.0, 0.08, 0.05), 2500, 1200, 45, 30, vol=2.0)
    box("Pipe", (200, -1150, 420), (2400, 20, 20), sil)
    box("Pipe2", (200, -1150, 390), (2400, 12, 12), sil)
    # a child running for the exit, the security robot after him
    kid = boy("Runner", (600, -1020, 0), 0, "run", 0.5, scarf=False)
    mesh("Robot", "/Game/LostForest/Meshes/SM_LF_SecurityBot_Alert", (330, -1000, 0), (0, 0, 0), 1.15, sil)
    box("RobotEye", (392, -1000, 190), (6, 40, 8), glow("RobotEye", (1.0, 0.15, 0.1), 60.0))
    rect_light("CorrFill", (200, -1180, 250), (0, 90, 0), (0.8, 0.85, 1.0), 120, 1500, 1000, 400, vol=1.0)
    # the boy asleep, sitting against the side wall, head on his knees, scarf around him
    b = boy("Boy", (-135, 170, 0), 20, "kneel", 2.0, scarf=True, bones=[("spine_03", (0, 0, 25)), ("neck_01", (0, 0, 20)), ("head", (0, 0, 15))])
    drape(b, "front")
    rect_light("CellCold", (100, 300, 400), (-50, -110, 0), (0.5, 0.65, 1.0), 40, 900, 200, 50, vol=0.3)
    spot("BoyRim", (40, -380, 230), (-25, 112, 0), (1.0, 0.35, 0.3), 2500, 900, 18, 20, vol=0.3)
    spot("FloorPool", (-160, 20, 450), (-90, 0, 0), (0.6, 0.7, 1.0), 900, 700, 25, 30, vol=0.6)
    return camera((-30, 440, 55), (-30, -500, 175), fov=55, focus=900, fstop=4.0)


def scene8():
    """The boy wakes, touches the scarf and stands at the open cell door: white light beyond, the scarf stirring."""
    atmosphere((0.015, 0.025, 0.04), density=0.08, ev=-1.0, sat=0.9, contrast=1.2, bloom=1.6, vignette=0.8, temp=8000,
               albedo=(0.85, 0.92, 1.0), extinction=0.7)
    sil = mat("Sil", (0.006, 0.005, 0.006), 0.9, 0.2)
    wall = mat("CellWall", (0.025, 0.03, 0.04), 0.85, 0.3)
    floor(mat("LabWet", (0.012, 0.016, 0.02), 0.12, 0.8), 5000)
    wall_with_hole("DoorWall", 0, -300, 1800, 600, 60, 160, 220, 320, wall, depth=40)
    box("DoorSlab", (230, -270, 160), (130, 14, 320), mat("DoorMetal", (0.02, 0.02, 0.025), 0.4, 0.6), (0, -55, 0))
    box("LockPanel", (-80, -278, 140), (24, 6, 36), sil)
    box("LockLed", (-80, -274, 150), (8, 2, 5), glow("LockGreen", (0.1, 1.0, 0.3), 60.0))
    box("Beyond", (60, -700, 250), (800, 10, 500), glow("ExitWhite", (0.8, 0.9, 1.0), 6.0))
    box("CorrFloorLine", (60, -500, 1), (400, 300, 2), mat("LabWet", (0.012, 0.016, 0.02), 0.12, 0.8))
    rect_light("DoorSpill", (60, -330, 160), (0, 90, 0), (0.75, 0.88, 1.0), 900, 2000, 210, 310, vol=2.5, barn=40)
    box("CeilTube", (-300, -100, 560), (240, 18, 8), glow("Fluor", (0.8, 0.92, 1.0), 10.0))
    rect_light("Ceil", (-300, -100, 550), (-90, 0, 0), (0.7, 0.85, 1.0), 60, 900, 240, 20, vol=0.6)
    for i in range(4):
        box("WallRib", (-800 + i * 220, -275, 300), (30, 20, 600), sil)
    b = boy("Boy", (30, -80, 0), -90, "idle", 1.0, scarf=True, scale=1.0, bones=[("head", (0, 0, -4))])
    reach(b, "r", vadd((1, bone(b, "neck_01")), (6, V(0, -1, 0)), (6, V(1, 0, 0)), (-10, V(0, 0, 1))), vadd((1, bone(b, "lowerarm_r")), (-30, V(0, 0, 1)), (10, V(1, 0, 0))))
    drape(b, "fly", wind=V(-1, 0.6, 0.05), lift=0.25, spread=1.5)
    return camera((-110, 400, 75), (30, -300, 140), fov=48, focus=480, fstop=4.0)


def scene71():
    """Inset for 7: the cell lock clicks open - green light, the door ajar on a slit of white light."""
    atmosphere((0.01, 0.015, 0.02), density=0.04, ev=-0.8, sat=1.0, contrast=1.2, bloom=1.6, vignette=0.6, temp=8000)
    door = mat("DoorMetal", (0.02, 0.02, 0.025), 0.4, 0.6)
    wall = mat("CellWall", (0.025, 0.03, 0.04), 0.85, 0.3)
    floor(mat("LabWet", (0.012, 0.016, 0.02), 0.12, 0.8), 2000)
    box("Wall", (-120, 0, 200), (200, 30, 400), wall)
    box("Frame", (-15, 10, 200), (12, 40, 400), mat("Sil", (0.006, 0.005, 0.006), 0.9, 0.2))
    box("Slit", (12, -30, 200), (30, 10, 400), glow("ExitWhite", (0.8, 0.9, 1.0), 6.0))
    box("Door", (135, 6, 200), (180, 24, 400), door, (0, 12, 0))
    box("Lock", (-60, 18, 150), (40, 10, 70), door)
    box("LockScreen", (-60, 24, 165), (24, 2, 16), glow("LockScreenG", (0.1, 0.9, 0.3), 2.0))
    box("LockLed", (-60, 24, 135), (6, 2, 6), glow("LockGreen", (0.1, 1.0, 0.3), 60.0))
    point("Green", (-60, 50, 150), (0.1, 1.0, 0.3), 2, 120)
    rect_light("SlitLight", (12, 0, 200), (0, 90, 0), (0.8, 0.9, 1.0), 400, 800, 20, 380, vol=2.0)
    return camera((-170, 330, 150), (-10, 0, 165), fov=42, focus=350, fstop=2.8)


def scene21():
    """Inset for 2: the document with the lab's mark, the envelope of money beside it."""
    atmosphere((0.02, 0.01, 0.005), density=0.01, ev=-0.6, sat=1.0, contrast=1.15, bloom=0.8, vignette=0.7, temp=4500)
    floor(mat("Table", (0.05, 0.025, 0.012), 0.6, 0.3), 1000)
    paper = mat("Paper", (0.5, 0.42, 0.3), 0.8)
    box("Doc", (0, 0, 0.6), (210, 297, 1), paper, (0, 8, 0))
    ink = mat("Ink", (0.02, 0.02, 0.025), 0.7)
    for i in range(9):
        box("Line", (-10 + (i % 2) * 8, -40 - i * 22, 1.3), (140 - (i % 3) * 25, 4, 0.3), ink, (0, 8, 0))
    # the lab mark printed at the top (hexagon + helix), laid flat
    for k in range(6):
        a = math.radians(k * 60 + 30)
        box("Hex", (math.cos(a) * 34, 80 + math.sin(a) * 34, 1.3), (40, 4, 0.3), ink, (0, k * 60 + 30 + 90, 0))
    for i in range(11):
        tt = i / 10.0
        for ph in (0, math.pi):
            mesh("Dot", "/Engine/BasicShapes/Sphere", (math.sin(tt * 6.283 + ph) * 10, 80 - 24 + tt * 48, 1.3), (0, 0, 0), (0.05, 0.05, 0.01), ink)
    box("Envelope", (150, 150, 3), (190, 110, 5), mat("Envelope", (0.35, 0.25, 0.14), 0.8), (0, -20, 0))
    point("Lamp", (-200, -150, 250), (1.0, 0.6, 0.3), 400, 900, soft=40)
    return camera((60, -260, 330), (10, 20, 0), fov=45, focus=380, fstop=4.0)


def scene99():
    """Test: sister coat orientations."""
    atmosphere((0.05, 0.05, 0.06), density=0.01, ev=-1.0)
    floor(mat("TestFloor", (0.2, 0.2, 0.2)))
    point("Key", (0, 300, 300), (1, 1, 1), 3000, 2000)
    opts = getattr(builtins, "HL_COATS", [(0, 0, 0, 0, 90, -90, 1.7), (0, 0, 0, 90, 0, 0, 1.7), (0, 0, 0, 0, 0, 90, 1.7), (0, 0, 0, -90, 0, 0, 1.7)])
    for i, o in enumerate(opts):
        builtins.HL_COAT = o
        sister("Sis%d" % i, (-180 + i * 120, 0, 0), -90 + 0.0, "idle", 0.5)
    return camera((0, 420, 60), (0, 0, 45), fov=40)


SCENES = {1: scene1, 2: scene2, 3: scene3, 4: scene4, 5: scene5, 6: scene6, 7: scene7, 8: scene8, 21: scene21, 71: scene71, 99: scene99}


def run(nums):
    ensure_imports()
    open_studio()
    try:
        unreal.get_default_object(unreal.EditorPerformanceSettings).set_editor_property("throttle_cpu_when_not_foreground", False)
    except AttributeError:
        pass
    for n in nums:
        clear()
        cam = SCENES[n]()
        shoot(cam, "intro_%02d" % n)


run(getattr(builtins, "HL_SCENES", [5]))
print("INTRO_SCENES_STARTED")
