"""Chapter 2 polish (Lvl_Ruins02), run LAST after the ch2 chain (greybox -> hounds -> floodgate -> chase -> toon -> dress
-> look -> ending). Keeps the soft Ghibli look and:
  * fixes the 'broken' walls: the walkway fronts showed bare concrete panels with bolt holes (ch2_dress resets the
    stone MIs to T_SP_Concrete after ch2_look), now stone blocks again;
  * softer, greener Ghibli trees (the leaves read as navy blobs with white, snow-like tips);
  * fireflies with soft halos over the walkways and a low mist on the drowned street in front;
  * two new puzzles:
      CRATE WALL (x 5600, section 1): a fallen wall 230 cm high across the street - too high to jump; push the crate
        to it, climb the crate, jump up.
      BRIDGE WINCH (x 27500-28250, after the floodgate): the walkway is broken over deep water; hold Interact at the
        winch to lower the log bridge, then cross before it slides back up.
Everything it makes is tagged Ch2Polish and rebuilt on every run; the S4_Exit split is done once."""
import unreal, random

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
V = unreal.Vector
TAG = 'Ch2Polish'
F = 140.0
rng = random.Random(2290)
load = unreal.load_asset
MATS = '/Game/Ruins/Materials'
n = {}

for a in EAS.get_all_level_actors():
    if TAG in [str(t) for t in a.tags]:
        EAS.destroy_actor(a)


def tag(a, label):
    a.set_actor_label(label)
    a.tags = list(a.tags) + [unreal.Name(TAG)]
    a.set_folder_path('Ch2Polish')
    return a


def setv(m, k, c):
    MEL.set_material_instance_vector_parameter_value(m, k, unreal.LinearColor(*c, 1))


def sets(m, k, v):
    MEL.set_material_instance_scalar_parameter_value(m, k, v)


# ------------------------------------------------------------------ 1. stone blocks instead of concrete panels
blocks = load(MATS + '/T_RU_Blocks')
for nm, sc, col in (('MI_RU_Stone', 420.0, (0.15, 0.15, 0.16)), ('MI_RU_Step', 380.0, (0.16, 0.15, 0.14)), ('MI_RU_Roof', 420.0, None)):
    m = load(MATS + '/' + nm)
    MEL.set_material_instance_texture_parameter_value(m, 'Tex', blocks)
    sets(m, 'TexScale', sc)
    if col:
        setv(m, 'Color', col)
        setv(m, 'Moss', (0.05, 0.085, 0.045))          # a little greener moss low on the wet stone
    EAL.save_loaded_asset(m)

# ------------------------------------------------------------------ 2. softer Ghibli leaves (no white 'snow' tips)
leaf = load(MATS + '/MI_RU_LeafGreen')
for k, c in (('ColorDark', (0.016, 0.055, 0.05)), ('ColorMid', (0.045, 0.16, 0.075)), ('ColorLight', (0.15, 0.34, 0.11)),
             ('ColorRim', (0.2, 0.36, 0.2))):
    setv(leaf, k, c)
sets(leaf, 'Glow', 0.14)
sets(leaf, 'RimLo', 0.9)
EAL.save_loaded_asset(leaf)

# ------------------------------------------------------------------ shared helpers
CUBE = load('/Engine/BasicShapes/Cube')
SPHERE = load('/Engine/BasicShapes/Sphere')
PLANE = load('/Engine/BasicShapes/Plane')
STONE = load(MATS + '/MI_RU_Stone')


def block(label, x0, x1, y0, y1, z0, z1, mat=STONE, collide=True):
    a = EAS.spawn_actor_from_object(CUBE, V((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    a.set_actor_scale3d(V((x1 - x0) / 100.0, (y1 - y0) / 100.0, (z1 - z0) / 100.0))
    c = a.static_mesh_component
    c.set_material(0, mat)
    if not collide:
        c.set_collision_profile_name('NoCollision')
    return tag(a, label)


def card(label, mat, loc, scale, roll=90.0):
    g = EAS.spawn_actor_from_object(PLANE, V(*loc), unreal.Rotator(pitch=0, yaw=0, roll=roll))
    g.set_actor_scale3d(V(*scale))
    g.static_mesh_component.set_material(0, mat)
    g.static_mesh_component.set_collision_profile_name('NoCollision')
    g.static_mesh_component.set_editor_property('cast_shadow', False)
    return tag(g, label)


def hide_in(x0, x1, y0, y1, ztop, keep=()):
    """hide the dressing that stands where a new piece is (grass, tiles, props) - never gameplay or slabs"""
    k = 0
    for a in EAS.get_all_level_actors():
        if not isinstance(a, unreal.StaticMeshActor) or a.is_hidden_ed():
            continue
        lab = a.get_actor_label()
        tg = [str(t) for t in a.tags]
        if 'Ch2Grey' in tg or TAG in tg or lab.startswith(keep):
            continue
        o, e = a.get_actor_bounds(False)
        if x0 < o.x < x1 and y0 < o.y < y1 and o.z - e.z < ztop and e.x < 700:
            a.set_actor_hidden_in_game(True)
            a.static_mesh_component.set_collision_profile_name('NoCollision')
            a.tags = list(a.tags) + [unreal.Name('Ch2PolishHid')]
            k += 1
    return k


def hint(x, text, show=8.0):
    h = tag(EAS.spawn_actor_from_class(unreal.HollowHint, V(x, 0, 300)), 'Hint_%d' % x)
    h.set_editor_property('trigger_x', float(x))
    h.set_editor_property('message', unreal.Text(text))
    h.set_editor_property('show_time', show)


# ------------------------------------------------------------------ 3. puzzle: the crate and the fallen wall (section 1)
WX0, WX1, WTOP = 5620.0, 5900.0, F + 230.0
n['wallhid'] = hide_in(WX0 - 20, WX1 + 20, -470, 260, WTOP)
block('S1_FallenWall', WX0, WX1, -460, 250, -200, WTOP)
block('S1_FallenWallCap', WX0 - 15, WX1 + 15, -470, 262, WTOP - 18, WTOP + 6, load(MATS + '/MI_RU_Step'), collide=False)
HALF = 45.0
crate = tag(EAS.spawn_actor_from_class(unreal.HollowPushBox, V(5080, 0, F + HALF)), 'WallCrate')
mesh = crate.get_component_by_class(unreal.StaticMeshComponent)
mesh.set_static_mesh(load('/Game/Forest/Meshes/SM_LP_Crate'))
mesh.set_relative_scale3d(V(HALF / 60.0, HALF / 60.0, HALF / 60.0))
crate.get_component_by_class(unreal.AudioComponent).set_sound(load('/Game/Audio/S_Scrape'))
crate.set_editor_property('half_size', HALF)
crate.set_editor_property('min_x', 4760.0)
crate.set_editor_property('max_x', WX0 - HALF - 2)
hint(4800, "A fallen wall blocks the street.\nHold F by the crate and push it to the wall, then climb.")

# ------------------------------------------------------------------ 4. puzzle: the bridge winch over a broken walkway
GAP0, GAP1 = 27500.0, 28250.0
by = {a.get_actor_label(): a for a in EAS.get_all_level_actors()}


def split(a, label_b):
    """cut a long slab at the gap: it keeps its west part, a copy takes the east part"""
    o, e = a.get_actor_bounds(False)
    x0, x1 = o.x - e.x, o.x + e.x
    if x1 <= GAP0 + 5 or x0 >= GAP1:
        return None
    b = EAS.duplicate_actor(a, None, V(0, 0, 0))
    for act, lo, hi in ((a, x0, GAP0), (b, GAP1, x1)):
        s = act.get_actor_scale3d()
        k = (hi - lo) / (x1 - x0)
        act.set_actor_scale3d(V(s.x * k, s.y, s.z))
        o2, e2 = act.get_actor_bounds(False)
        act.set_actor_location(act.get_actor_location() + V((lo + hi) / 2 - o2.x, 0, 0), False, False)
    b.set_actor_label(label_b)
    return b


if 'S4_ExitB' not in by:
    split(by['S4_Exit'], 'S4_ExitB')
    for lab, a in list(by.items()):
        if lab.startswith('EdgeLit') and isinstance(a, unreal.StaticMeshActor):
            split(a, lab + 'B')
n['gaphid'] = hide_in(GAP0 - 40, GAP1 + 40, -470, 300, F + 400, keep=('Reeds', 'Rings', 'Rock_', 'Front_'))
# the deep water down in the gap, level with the basin flood in front, and a dark bed under it
wat = load(MATS + '/MI_RU_Water')
g = EAS.spawn_actor_from_object(PLANE, V((GAP0 + GAP1) / 2, -100, -230))
g.set_actor_scale3d(V((GAP1 - GAP0) / 100.0 + 0.4, 7.4, 1))
g.static_mesh_component.set_material(0, wat)
g.static_mesh_component.set_collision_profile_name('NoCollision')
tag(g, 'S4_GapWater')
block('S4_GapBed', GAP0, GAP1, -470, 260, -720, -600, load(MATS + '/MI_RU_Basin'))
# two broken stub ends so the cut reads as a collapsed walkway, not a missing box
for x, sx in ((GAP0 + 22, 1), (GAP1 - 22, -1)):
    for i in range(3):
        y = -380 + i * 230 + rng.uniform(-30, 30)
        block('S4_GapStub', x - 22, x + 22 + sx * rng.uniform(0, 30), y - 60, y + 60, F - rng.uniform(150, 260), F - rng.uniform(20, 70),
              collide=False)
w = tag(EAS.spawn_actor_from_class(unreal.HollowBridgeWinch, V(GAP0 - 190, -40, F)), 'Ch2BridgeWinch')
for k, v in (('bridge_down', V((GAP0 + GAP1) / 2, 0, F)), ('bridge_length', GAP1 - GAP0 + 60), ('raise_height', 360.0),
             ('rope_top_z', 1300.0), ('lower_time', 5.0), ('slip_back', 0.15), ('hear_range', 800.0),
             ('gap_min_x', GAP0), ('gap_max_x', GAP1), ('deep_z', -60.0)):
    w.set_editor_property(k, v)
hint(GAP0 - 900, "The walkway has fallen into the water.\nHold F at the winch to lower the old bridge.")
cp = tag(EAS.spawn_actor_from_class(unreal.HollowCheckpoint, V(GAP0 - 700, 0, F + 100)), 'Checkpoint_Winch')
cp.set_editor_property('show_note', False)

# ------------------------------------------------------------------ 5. fireflies with soft halos (soft Ghibli night)
FLY = load('/Game/Forest/Materials/MI_Firefly')
HALO = load('/Game/Forest/Materials/MI_FO_FlyHalo')
nf = 0
x = 900.0
while x < 40000:
    if not (30000 < x < 38000):                       # the chase stays clean
        cx, cy = x, rng.uniform(-380, -40)
        for _ in range(rng.randint(4, 7)):
            p = (cx + rng.uniform(-260, 260), cy + rng.uniform(-140, 140), F + rng.uniform(70, 320))
            s = EAS.spawn_actor_from_object(SPHERE, V(*p))
            s.set_actor_scale3d(V(*([rng.uniform(0.035, 0.055)] * 3)))
            s.static_mesh_component.set_material(0, FLY)
            s.static_mesh_component.set_collision_profile_name('NoCollision')
            s.static_mesh_component.set_editor_property('cast_shadow', False)
            tag(s, 'Ch2Firefly')
            if HALO:
                card('Ch2FlyHalo', HALO, (p[0], p[1] + 2, p[2]), (0.3, 0.3, 1))
            nf += 1
    x += rng.uniform(1500, 2400)
n['flies'] = nf

# ------------------------------------------------------------------ 6. asset fixes (user shots)
def mi_haze(name, color, halfh, strength):
    p = MATS + '/' + name
    m = load(p) if EAL.does_asset_exist(p) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        name, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    m.set_editor_property('parent', HAZEM)
    setv(m, 'Color', color)
    sets(m, 'HalfH', halfh)
    sets(m, 'Strength', strength)
    sets(m, 'FadeDist', 200.0)
    EAL.save_loaded_asset(m)
    return m


HAZEM = load('/Game/Forest/Materials/M_LPHaze')
# (a) the fog banks behind the ruins were the blotchy noise mist (and a hard top edge): soft height haze instead
fogn = mi_haze('MI_RU_FogNear', (0.07, 0.12, 0.16), 225.0, 1.1)
fogf = mi_haze('MI_RU_FogFar', (0.08, 0.14, 0.19), 450.0, 1.1)
fogg = mi_haze('MI_RU_GorgeHaze', (0.1, 0.17, 0.22), 150.0, 1.3)
nfog = 0
for a in EAS.get_all_level_actors():
    lab = a.get_actor_label()
    if not isinstance(a, unreal.StaticMeshActor) or not lab.startswith(('FogBank', 'GorgeMist')):
        continue
    y = a.get_actor_location().y
    a.static_mesh_component.set_material(0, fogg if lab.startswith('GorgeMist') else (fogf if y < -2000 else fogn))
    nfog += 1
n['fog'] = nfog
# (b) the start: a chapter-1 stone arch hung 3.4 m in the air (the two dark floating blocks): stand it on the street
for a in EAS.get_all_level_actors():
    if a.get_actor_label() == 'Arch_Entry':
        o, e = a.get_actor_bounds(False)
        a.set_actor_location(a.get_actor_location() + V(0, 0, (F - 5) - (o.z - e.z)), False, False)
        c = a.static_mesh_component
        for k in range(c.get_num_materials()):
            c.set_material(k, load(MATS + '/MI_RU_KitStone'))
        c.set_collision_profile_name('NoCollision')
        n['arch'] = int(a.get_actor_bounds(False)[0].z)
# (c) the kit buildings / walls still showed the bolt-hole concrete panels
kit = load(MATS + '/MI_RU_KitStone')
MEL.set_material_instance_texture_parameter_value(kit, 'Tex', blocks)
sets(kit, 'TexScale', 360.0)
EAL.save_loaded_asset(kit)
# (d) the waterfalls ran UP: the FBX import flips V, so the streaks must scroll the other way
for nm in ('MI_RU_FallUV', 'MI_RU_FallLipUV'):
    m = load(MATS + '/' + nm)
    for v in m.get_editor_property('scalar_parameter_values'):
        if str(v.parameter_info.name) == 'Speed':
            sets(m, 'Speed', -abs(v.parameter_value))
    EAL.save_loaded_asset(m)
# (e) the far pines read as navy with white 'snow' tips
pine = load(MATS + '/MI_RU_LeafPine')
for k, c in (('ColorDark', (0.012, 0.04, 0.045)), ('ColorMid', (0.03, 0.11, 0.08)), ('ColorLight', (0.1, 0.25, 0.12)),
             ('ColorRim', (0.14, 0.27, 0.18))):
    setv(pine, k, c)
sets(pine, 'RimLo', 0.9)
EAL.save_loaded_asset(pine)


# ------------------------------------------------------------------ 7. puzzle: the timed gate at the overlook
# the lever at x 38300; two low fallen blocks to jump on the way; the portcullis in the banner gate at x 39200 stays up
# 2.5 s and sinks in 3 s (AHollowGateLever) - pull it and run. The ending (AHollowDemoEnd) starts at x 39400.
LX, GX = 38300.0, 39200.0
n['gatehid'] = hide_in(GX - 60, GX + 60, -470, 300, F + 450, keep=('GatePillar', 'BannerHang'))
for i, rx in enumerate((38600.0, 38880.0)):
    n['gatehid'] += hide_in(rx - 70, rx + 70, -470, 260, F + 100)
    block('S6_Rubble%d' % i, rx - 55, rx + 55, -460, 250, F - 40, F + 85)
    block('S6_RubbleCap%d' % i, rx - 65, rx + 62, -470, 258, F + 70, F + 92, load(MATS + '/MI_RU_Step'), collide=False)
gl = tag(EAS.spawn_actor_from_class(unreal.HollowGateLever, V(LX, -170, F)), 'Ch2GateLever')
for k, v in (('gate_at', V(GX, -100, F)), ('gate_half', V(25, 360, 200)), ('gate_mesh_yaw', 90.0),
             ('gate_mesh_scale', V(2.95, 1.0, 1.45)), ('raise_height', 380.0), ('raise_time', 1.0), ('open_time', 2.5),
             ('lower_time', 3.0), ('use_range', 150.0)):
    gl.set_editor_property(k, v)
gm = gl.get_editor_property('gate_mesh')
for k in range(gm.get_num_materials()):
    gm.set_material(k, load(MATS + '/MI_RU_Metal'))
gl.get_editor_property('handle_mesh').set_material(0, load(MATS + '/MI_RU_Wood'))
pl = EAS.spawn_actor_from_object(load('/Game/Ruins/Kit/SM_RU_Pillar'), V(GX, -500.0, F - 5))   # the post the grate runs in
pl.static_mesh_component.set_collision_profile_name('NoCollision')
tag(pl, 'S6_GatePost')
block('S6_GatePostFront', GX - 22, GX + 22, 258, 300, -200, F + 560, load(MATS + '/MI_RU_KitStone'), collide=False)   # slim: near the camera
hint(LX - 400, "An old portcullis bars the way.\nPull the lever (F) - then run before it falls.")

# ------------------------------------------------------------------ 8. the Guardian ending: a dark lake for it to sink in
gwat = EAS.spawn_actor_from_object(PLANE, V(52000, -4000, -420))
gwat.set_actor_scale3d(V(230, 140, 1))
gwat.static_mesh_component.set_material(0, load(MATS + '/MI_RU_Water'))
gwat.static_mesh_component.set_collision_profile_name('NoCollision')
tag(gwat, 'GuardianLake')
# the cliff end over the lake: the drowned street and the walkway both spill over it (as at the gorge) - no hard edge
# of floating water, no flat black wall
KIT = '/Game/Ruins/Kit/'
for (ex, cy, wid, top) in ((40500.0, 1250.0, 9.2, F - 15.0),):     # only the river pours off the cliff (a second fall over the walkway's end read as a stray stream)
    h = top + 420.0
    for nm, mt, sz in (('SM_RU_PourUV', 'MI_RU_FallUV', h / 320.0), ('SM_RU_PourLipUV', 'MI_RU_FallLipUV', 1.0)):
        pf = EAS.spawn_actor_from_object(load(KIT + nm), V(ex, cy, top), unreal.Rotator(pitch=0, yaw=90, roll=0))
        pf.set_actor_scale3d(V(wid, 1.0, sz))
        c = pf.static_mesh_component
        for k in range(c.get_num_materials()):
            c.set_material(k, load(MATS + '/' + mt))
        c.set_collision_profile_name('NoCollision')
        c.set_editor_property('cast_shadow', False)
        tag(pf, 'EndFall')
    fo = EAS.spawn_actor_from_object(load(KIT + 'SM_RU_Foam'), V(ex + 110, cy, -420), unreal.Rotator(pitch=0, yaw=90, roll=0))
    fo.set_actor_scale3d(V(wid * 0.8, 0.9, 0.55))
    for k in range(fo.static_mesh_component.get_num_materials()):
        fo.static_mesh_component.set_material(k, load(MATS + '/MI_RU_ToonSplash'))
    fo.static_mesh_component.set_collision_profile_name('NoCollision')
    tag(fo, 'EndFoam')
lake = mi_haze('MI_RU_LakeHaze', (0.07, 0.12, 0.17), 260.0, 1.2)
for i, (hy, hw) in enumerate(((-1300, 36), (-2300, 44), (-3600, 52))):
    card('GuardianMist', lake, (43500 + 900 * i, hy, -420 + 200), (hw, 5.4, 1))
for a in EAS.get_all_level_actors():
    lab = a.get_actor_label()
    if lab == 'Guardian_EyeLight':
        lc = a.point_light_component
        lc.set_intensity(650.0)                     # was 3000: it flooded the whole face pink
        lc.set_attenuation_radius(850.0)
        lc.set_light_color(unreal.LinearColor(1.0, 0.05, 0.02, 1))

# ------------------------------------------------------------------ 9. glowing lilies + water glints (like chapter 1)
_lp = MATS + '/MI_RU_LilyFacet'
LILYF = load(_lp) if EAL.does_asset_exist(_lp) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
    'MI_RU_LilyFacet', MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
LILYF.set_editor_property('parent', load('/Game/Forest/Materials/MI_FO_LPLilyPad').get_editor_property('parent'))
for k, c in (('ColorDark', (0.004, 0.018, 0.016)), ('ColorMid', (0.012, 0.05, 0.03)), ('ColorLight', (0.03, 0.1, 0.05))):
    setv(LILYF, k, c)
sets(LILYF, 'UpMix', 0.0)
EAL.save_loaded_asset(LILYF)
TGLOW = load('/Game/Forest/Materials/MI_FO_TulipGlow')
LILYG = load('/Game/Forest/Materials/MI_FO_LilyGlint')
FLYG = load('/Game/Forest/Materials/MI_FO_FlyGlint')


WATER_STEPS = [(-3000, 8000, F - 18.0), (8000, 9700, 0.0), (9700, 11000, F - 18.0), (11000, 12900, 0.0),
               (12900, 22500, F - 18.0), (22500, 30500, -230.0), (30500, 35000, F - 18.0), (35000, 38000, None),
               (38000, 40500, F - 18.0), (40500, 64000, -420.0)]


def water_at(x):
    """The front water's height at x (None: the gorge, or too near a fall to lay a card flat)"""
    for x0, x1, z in WATER_STEPS:
        if x0 <= x < x1:
            if z is not None and (x - x0 < 160 or x1 - x < 160) and x0 > -3000 and x1 < 64000:
                return None
            return z
    return None


nl = 0
x = 1200.0
while x < 40000:
    wz = water_at(x)
    if wz is not None and not (WX0 - 300 < x < WX1 + 300) and not (GAP0 - 200 < x < GAP1 + 200):
        y = rng.uniform(290, 380)
        ly = EAS.spawn_actor_from_object(load('/Game/Ruins/Kit/SM_LP2_Lily' + rng.choice('AB')), V(x, y, wz + 0.5),
                                         unreal.Rotator(pitch=0, yaw=rng.uniform(0, 360), roll=0))
        sc_ = rng.uniform(1.3, 1.6)
        ly.set_actor_scale3d(V(sc_, sc_, sc_))
        c = ly.static_mesh_component
        for k, sl in enumerate(c.get_material_slot_names()):
            c.set_material(k, TGLOW if str(sl).startswith('Bloom') else LILYF)
        c.set_collision_profile_name('NoCollision')
        c.set_editor_property('cast_shadow', False)
        tag(ly, 'Ch2GlowLily')
        if LILYG:
            card('Ch2LilyGlint', LILYG, (x, y + 200, wz + 1.3), (0.8, 5.0, 1), roll=0.0)
        nl += 1
    x += rng.uniform(1700, 2600)
n['lilies'] = nl
ng = 0
for a in list(EAS.get_all_level_actors()):
    lab = a.get_actor_label()
    if not isinstance(a, unreal.PointLight) or not lab.startswith(('FrontTorch', 'LanternLight', 'TorchLight')):
        continue
    l = a.get_actor_location()
    wz = water_at(l.x)
    if wz is None or (GAP0 < l.x < GAP1) or not FLYG:
        continue
    card('Ch2LampGlint', FLYG, (l.x, max(l.y, 300) + 200, wz + 1.2), (0.9, 6.0, 1), roll=0.0)
    ng += 1
n['glints'] = ng

# ------------------------------------------------------------------ 10. the water flows the right way everywhere
# M_ToonWater can only scroll along Z (falls) or Y (Horizontal = 1) - the drowned streets were drifting into the ruin
# walls. M_ToonWaterX is the same shader (Tools/forest_atmo_import.py build_toon_water) flowing along X; each stretch
# of street water runs downhill to its nearest fall, the pools and the basin lie still, and every step between two
# water levels gets a fall + foam instead of a hard edge over nothing.
import ast as _ast
_src = open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + 'Tools/forest_atmo_import.py', encoding='utf-8').read()
_ns = {'MATS': '/Game/Forest/Materials', 'unreal': unreal, 'A': EAL, 'M': MEL, 'E': unreal.MaterialProperty, 'T': unreal.AssetToolsHelpers.get_asset_tools()}
for _d in _ast.parse(_src).body:
    if isinstance(_d, _ast.FunctionDef) and _d.name in ('node', 'link', 'material', '_voronoi', 'build_toon_water'):
        _code = _ast.get_source_segment(_src, _d)
        if _d.name == 'build_toon_water':
            _code = _code.replace('def build_toon_water(m):', 'def build_toon_water_x(m):')
            _code = _code.replace('link(wz, flow, "A"); link(wy, flow, "B")', 'link(wz, flow, "A"); link(wx, flow, "B")')
            _code = _code.replace('link(wx, fx, "A")', 'link(wy, fx, "A")')
            assert 'link(wx, flow, "B")' in _code and 'link(wy, fx, "A")' in _code
        exec(_code, _ns)
_wx = '/Game/Forest/Materials/M_ToonWaterX'
WATERX = load(_wx) if EAL.does_asset_exist(_wx) else _ns['material']('M_ToonWaterX', _ns['build_toon_water_x'])


def sheen(name, speed, parent=WATERX):
    p = MATS + '/' + name
    m = load(p) if EAL.does_asset_exist(p) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        name, MATS, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    m.set_editor_property('parent', parent)
    setv(m, 'ColorDeep', (0.02, 0.07, 0.1))
    setv(m, 'ColorFoam', (0.55, 0.78, 0.82))
    for k, v in (('CellAcross', 70.0), ('CellAlong', 160.0), ('Speed', speed), ('RampLo', 0.16), ('RampHi', 0.2),
                 ('Strength', 0.4), ('Horizontal', 1.0), ('MaskOut', 1.0)):
        sets(m, k, v)
    EAL.save_loaded_asset(m)
    return m


FLOW_PX = sheen('MI_RU_SheenFlowPX', -0.35)     # the pattern moves against the sign of Speed: - = toward +x
FLOW_NX = sheen('MI_RU_SheenFlowNX', 0.35)
STILL = sheen('MI_RU_SheenStill', 0.03)
# (x0, x1, flow) by the sheen's centre: + toward +x, - toward -x, 0 still
FLOWS = [(-2000, 8000, 1), (8000, 9700, 0), (9700, 10500, -1), (10500, 11000, 1), (11000, 12900, 0), (12900, 14500, -1),
         (14500, 22500, 1), (22500, 30500, 0), (30500, 32500, -1), (32500, 35000, 1), (38000, 38500, -1), (38500, 40600, 1)]
nfl = 0
for a in EAS.get_all_level_actors():
    if not isinstance(a, unreal.StaticMeshActor) or not a.get_actor_label().startswith('Sheen_'):
        continue
    cx = a.get_actor_location().x
    for x0, x1, d in FLOWS:
        if x0 <= cx < x1:
            a.static_mesh_component.set_material(0, FLOW_PX if d > 0 else FLOW_NX if d < 0 else STILL)
            nfl += 1
            break
n['flow'] = nfl
# falls at every step between two water levels (the street at 122 / the pools at 0 / the basin at -230)
FW = F - 18.0
STEPS = [(8000.0, 1, 0.0), (9700.0, -1, 0.0), (11000.0, 1, 0.0), (12900.0, -1, 0.0), (22500.0, 1, -230.0), (30500.0, -1, -230.0)]
for ex, dirn, low in STEPS:
    top = FW + 3.0
    h = top - low
    for nm, mt, sz in (('SM_RU_PourUV', 'MI_RU_FallUV', h / 320.0), ('SM_RU_PourLipUV', 'MI_RU_FallLipUV', min(1.0, h / 200.0))):
        pf = EAS.spawn_actor_from_object(load(KIT + nm), V(ex - dirn * 5, 1250, top), unreal.Rotator(pitch=0, yaw=90 * dirn, roll=0))
        pf.set_actor_scale3d(V(9.2, 1.0, sz))
        c = pf.static_mesh_component
        for k in range(c.get_num_materials()):
            c.set_material(k, load(MATS + '/' + mt))
        c.set_collision_profile_name('NoCollision')
        c.set_editor_property('cast_shadow', False)
        tag(pf, 'StepFall')
    fo = EAS.spawn_actor_from_object(load(KIT + 'SM_RU_Foam'), V(ex + dirn * 90, 1250, low), unreal.Rotator(pitch=0, yaw=90, roll=0))
    fo.set_actor_scale3d(V(7.5, 0.7, 0.3) if h < 200 else V(7.5, 1.3, 1.4))
    for k in range(fo.static_mesh_component.get_num_materials()):
        fo.static_mesh_component.set_material(k, load(MATS + '/MI_RU_ToonSplash'))
    fo.static_mesh_component.set_collision_profile_name('NoCollision')
    tag(fo, 'StepFoam')
n['stepfalls'] = len(STEPS)
# the pour mesh hangs toward its local -X: the gorge falls from ch2_dress curled back over the high water. Turn each
# so it drops into the gorge (absolute yaws, so rerunning does not toggle them)
for a in EAS.get_all_level_actors():
    lb = a.get_actor_label()
    for pre, yaw in (('GorgeFall_34995', 90), ('CliffFall_35002', 90), ('GorgeLip_34995', 90), ('CliffLip_35002', 90),
                     ('GorgeFall_38005', -90), ('CliffFall_38005', -90), ('CliffFall_37998', -90), ('GorgeLip_38005', -90), ('CliffLip_37998', -90)):
        if lb == pre:
            a.set_actor_rotation(unreal.Rotator(pitch=0, yaw=yaw, roll=0), False)
            n['gorgeflip'] = n.get('gorgeflip', 0) + 1
# ------------------------------------------------------------------ 11. the back trees stand on something
# the GTree / GBush rows behind the walkway had nothing under their trunks (they hung over the fog): each gets a
# mossy stone pillar from deep in the mist up to its roots, like the drowned towers around it
_boxes = []
for a in EAS.get_all_level_actors():
    if isinstance(a, unreal.StaticMeshActor) and a.static_mesh_component.static_mesh:
        o, e = a.get_actor_bounds(False)
        _boxes.append((a, a.static_mesh_component.static_mesh.get_name(), o, e))
_kit = load(MATS + '/MI_RU_KitStone')
npl = 0
for a, nm, o, e in _boxes:
    if not a.get_actor_label().startswith('GTree_'):
        continue
    l = a.get_actor_location()
    base = o.z - e.z
    held = False
    for b, nm2, o2, e2 in _boxes:
        if b is a or 'Tree' in nm2 or 'Leaf' in nm2 or 'Bush' in nm2 or e2.x > 30000:
            continue
        if abs(o2.x - l.x) < e2.x - 40 and abs(o2.y - l.y) < e2.y - 40 and base - 60 < o2.z + e2.z <= base + 60:
            held = True
            break
    if held:
        continue
    r = 90.0 if 'Bush' in nm else 140.0
    block('TreePlinth', l.x - r, l.x + r, l.y - r, l.y + r, -1400.0, base + 12.0, _kit, collide=False)
    cap = block('TreePlinthCap', l.x - r - 18, l.x + r + 18, l.y - r - 18, l.y + r + 18, base - 10.0, base + 16.0, load(MATS + '/MI_RU_Step'), collide=False)
    npl += 1
n['plinths'] = npl
# ------------------------------------------------------------------ 12. grounding pass + quicker drones
_world = unreal.EditorLevelLibrary.get_editor_world()


def ground_below(x, y, z):
    hit = unreal.SystemLibrary.line_trace_single(_world, V(x, y, z), V(x, y, z - 3000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
                                                 False, [], unreal.DrawDebugTrace.NONE, True)
    t = hit.to_tuple() if hit else None
    return t[4].z if t and t[0] else None


ntp = nrk = 0
for a in list(EAS.get_all_level_actors()):
    if not isinstance(a, unreal.StaticMeshActor) or not a.static_mesh_component.static_mesh:
        continue
    lb = a.get_actor_label()
    o, e = a.get_actor_bounds(False)
    base = o.z - e.z
    if lb.startswith('FrontTorch_') or (lb.startswith('Torch_') and o.y > -470):
        g = ground_below(o.x, o.y, base + 5)
        if g is None or base - g > 15:
            low = g if g is not None else -1400.0
            wat = water_at(o.x) if o.y > 245 else None
            if wat is not None and wat > low:
                low = wat - 300.0
            block('TorchPost', o.x - 16, o.x + 16, o.y - 16, o.y + 16, low, base + 6, load(MATS + '/MI_RU_Wood'), collide=False)
            block('TorchPostFoot', o.x - 30, o.x + 30, o.y - 30, o.y + 30, low, (g if g is not None and g > low else low) + 18,
                  load(MATS + '/MI_RU_KitStone'), collide=False)
            ntp += 1
    elif lb.startswith('Rock_') and o.y < 250:
        g = ground_below(o.x, o.y, base + 5)
        if g is not None and base - g > 12:
            a.set_actor_location(a.get_actor_location() - V(0, 0, base - g + 8), False, False)
            nrk += 1
n['torchposts'], n['rocksdropped'] = ntp, nrk
# the drones: a moment in the light is enough (it used to need a third of a second of a still target, so walking
# through the beam only tinted it pink), and the alarm does not drain away between two passes
for d in unreal.GameplayStatics.get_all_actors_of_class(_world, unreal.HollowDrone):
    d.set_editor_property('suspicion_rise', 7.0)
    d.set_editor_property('suspicion_fall', 0.5)
# ------------------------------------------------------------------ 13. the falls are the same water as the river
# the pours are unlit (they glowed a bright saturated blue beside the dark navy river): same deep colour as
# MI_RU_Water / the sheen, softer moon-grey streaks, and the splash and foam toned to match
for nm, deep, foam, stren in (('MI_RU_FallUV', (0.008, 0.038, 0.062), (0.5, 0.68, 0.76), 0.5),
                              ('MI_RU_FallLipUV', (0.008, 0.038, 0.062), (0.55, 0.72, 0.8), 0.55)):
    m = load(MATS + '/' + nm)
    setv(m, 'ColorDeep', deep)
    setv(m, 'ColorFoam', foam)
    sets(m, 'Strength', stren)
    EAL.save_loaded_asset(m)
_spl = load(MATS + '/MI_RU_ToonSplash')
setv(_spl, 'ColorFoam', (0.5, 0.66, 0.74))
sets(_spl, 'Strength', 0.55)
EAL.save_loaded_asset(_spl)
# the back walls are a flat fill (MI_RU_Back) that the walkway normally hides - but from down in the flood basin
# and over the gorge their whole face shows as a bare grey slab: stone blocks there; the grey bridge stand-in -> wood
for a in EAS.get_all_level_actors():
    lb = a.get_actor_label()
    if lb in ('S4_BackWall', 'S5_BackWall', 'S5_StreetFar', 'S4_BasinFloor', 'S4_GapBed'):
        a.static_mesh_component.set_material(0, load(MATS + ('/MI_RU_KitStone' if 'Wall' in lb else '/MI_RU_Stone')))
    elif lb == 'DamWall_24600':                                  # still wore the chapter 1 ground (flat grey)
        a.static_mesh_component.set_material(0, load(MATS + '/MI_RU_KitStone'))
    elif lb == 'Bridge_Placeholder':
        a.static_mesh_component.set_material(0, load(MATS + '/MI_RU_Wood'))
# ------------------------------------------------------------------ 14. the sluice sits above the flood
# the basin fills to HighLevel 60 but the river came in through a sill at -20: full, the basin stood higher than the
# river feeding it. The whole sluice (wall, frame, grate, the pour, the tunnel, its light) goes up to just above the
# full water, so the river always falls down into the basin (absolute heights: rerunning does not stack them)
SILL = 85.0
nsl = 0
for a in EAS.get_all_level_actors():
    lb = a.get_actor_label()
    l = a.get_actor_location()
    if not (24500 < l.x < 25300):
        continue
    if lb.startswith('SluiceWall'):
        a.set_actor_location(V(l.x, l.y, -265.0), False, False)
        sc = a.get_actor_scale3d(); a.set_actor_scale3d(V(sc.x, sc.y, (SILL + 265.0) / 320.0)); nsl += 1
    elif lb.startswith('GateFrame'):
        a.set_actor_location(V(l.x, l.y, SILL), False, False); nsl += 1
    elif lb.startswith('Grate'):
        a.set_actor_location(V(l.x, l.y, SILL + 2.0), False, False); nsl += 1
    elif lb.startswith('Pour') and not lb.startswith('PourLip'):
        a.set_actor_location(V(l.x, l.y, SILL + 8.0), False, False)
        sc = a.get_actor_scale3d(); a.set_actor_scale3d(V(sc.x, sc.y, (SILL + 8.0 + 235.0) / 320.0)); nsl += 1
    elif lb.startswith('SluiceTunnel'):
        a.set_actor_location(V(l.x, l.y, SILL - 10.0), False, False); nsl += 1
    elif lb.startswith('SluiceLight') or lb.startswith('Sluice_'):
        a.set_actor_location(V(l.x, l.y, SILL + 60.0), False, False); nsl += 1
n['sluice'] = nsl
# the drone checkpoint stood inside Drone_B's patrol (18200-21600): he came back straight into the light, over and
# over. It sits under the roof at 19000-19600 now (the drones can't see through it)
for a in EAS.get_all_level_actors():
    if a.get_actor_label() == 'Checkpoint_18400':
        a.set_actor_location(V(19300, 0, F + 100), False, False)
        n['dronecp'] = 1
# (15. pool ripples were tried and taken out again - the player wanted the pools left as they were)
_still = load(MATS + '/MI_RU_SheenStill')
sets(_still, 'Speed', 0.03)
sets(_still, 'CellAlong', 160.0)
sets(_still, 'Strength', 0.4)
EAL.save_loaded_asset(_still)
# the ending camera sank 150 below the child, under the river's surface and down inside the cliff fall (the water
# looked like it hung in the air over it): it stays a little above him now, looking over the edge at the falls
for d in unreal.GameplayStatics.get_all_actors_of_class(unreal.EditorLevelLibrary.get_editor_world(), unreal.HollowDemoEnd):
    d.set_editor_property('end_z_offset', 40.0)
    # chapter 2 goes on into chapter 3, the moonlit desert of the robots (Tools/ch3_desert.py)
    d.set_editor_property('next_level', '/Game/Desert/Lvl_Desert03')
    d.set_editor_property('chapter_done_text', unreal.Text('End of chapter two.'))
    n['endcam'] = 1
# what floats on the flood basin rises with the floodgate (lilies, glints, step foam): Tools/ch2_flood_follow.py
exec(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + 'Tools/ch2_flood_follow.' + 'py').read())
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print('CH2 POLISH', n)
