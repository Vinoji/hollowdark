"""Chapter 2 art pass 1: the Sunken Ruins dressed over the greybox. The grey walk slabs get a world-projected stone
surface (Tools/set_pieces.py's M_SetSurface), the back walls a darker wet stone, the section labels go away in game,
and ruin pieces from the Lost Forest kits stand behind the path (ruined houses, pillars, arches, chimneys, the dam
wall behind the floodgate basin) with a far skyline of ruined towers fading into the fog. Everything placed is look
only (no collision) and tagged Ch2Dress, so re-running replaces it. The floodgate wheel becomes a valve wheel, the
drowned door an iron security door, the bridge planks wood-dark metal.
Run with Lvl_Ruins02 open after the ch2_* gameplay scripts."""
import random
import unreal

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert W.get_name() == 'Lvl_Ruins02', 'open Lvl_Ruins02 first'
TAG = 'Ch2Dress'
F = 140.0
V = unreal.Vector
rng = random.Random(2202)
load = unreal.load_asset

for a in EAS.get_all_level_actors():
    if TAG in [str(t) for t in a.tags]:
        EAS.destroy_actor(a)

# ------------------------------------------------------------------ surfaces
SURF = load('/Game/Forest/SetPieces/M_SetSurface')
DST = '/Game/Ruins/Materials'
EAL.make_directory(DST)


def mi(name, tex, color, scale, wetdark, rough, spec, moss=None, wetz=None):
    p = DST + '/' + name
    m = load(p) if EAL.does_asset_exist(p) else AT.create_asset(name, DST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    m.set_editor_property('parent', SURF)
    MEL.set_material_instance_texture_parameter_value(m, 'Tex', load('/Game/Forest/SetPieces/T_SP_' + tex))
    MEL.set_material_instance_vector_parameter_value(m, 'Color', unreal.LinearColor(*color, 1))
    if moss:
        MEL.set_material_instance_vector_parameter_value(m, 'Moss', unreal.LinearColor(*moss, 1))
    for k, v in (('TexScale', scale), ('WetDark', wetdark), ('Roughness', rough), ('Specular', spec)):
        MEL.set_material_instance_scalar_parameter_value(m, k, v)
    if wetz is not None:
        MEL.set_material_instance_scalar_parameter_value(m, 'WetZ', wetz)
    EAL.save_loaded_asset(m)
    return m


STONE = mi('MI_RU_Stone', 'Concrete', (0.13, 0.135, 0.15), 520.0, 0.45, 0.85, 0.25, moss=(0.04, 0.06, 0.045), wetz=-240.0)
STEP = mi('MI_RU_Step', 'Concrete', (0.15, 0.14, 0.13), 380.0, 0.45, 0.85, 0.25, moss=(0.04, 0.06, 0.045), wetz=-240.0)
ROOF = mi('MI_RU_Roof', 'Rock', (0.10, 0.105, 0.125), 600.0, 0.3, 0.8, 0.25, moss=(0.035, 0.05, 0.04))
BACK = mi('MI_RU_Back', 'Rock', (0.045, 0.05, 0.065), 900.0, 0.45, 0.9, 0.15, moss=(0.025, 0.035, 0.03))
BASIN = mi('MI_RU_Basin', 'Mud', (0.07, 0.075, 0.07), 420.0, 0.5, 0.95, 0.1, moss=(0.04, 0.055, 0.04), wetz=60.0)

grey = {'M_Grey_Floor': STONE, 'M_Grey_Step': STEP, 'M_Grey_Roof': ROOF, 'M_Grey_Wall': BACK}
for _m in (STONE, STEP, ROOF, BACK):
    grey[_m.get_name()] = _m          # re-running: already dressed
grey[BASIN.get_name()] = STONE
ground = []        # (x0, x1, top, label) of walkable slabs for prop placement
FRONT = {}         # label -> y of the slab's front face
for a in EAS.get_all_level_actors():
    tags = [str(t) for t in a.tags]
    if 'Ch2Label' in tags:
        a.set_actor_hidden_in_game(True)          # the greybox section signs are for building only
        continue
    if not isinstance(a, unreal.StaticMeshActor) or 'Ch2Grey' not in tags:
        continue
    c = a.static_mesh_component
    m = c.get_material(0)
    if not m:
        continue
    lab = a.get_actor_label()
    new = grey.get(m.get_name())
    if lab.startswith('S4_Basin') and new is STONE:
        new = BASIN
    if new is BACK and 'BackWall' in lab:
        o, e = a.get_actor_bounds(False)        # only a dark foundation: the ruins stand against the fog above it
        z0, z1 = -700.0, F + 40.0
        a.set_actor_location(V(o.x, o.y, (z0 + z1) / 2), False, False)
        sc = a.get_actor_scale3d()
        a.set_actor_scale3d(V(sc.x, sc.y, (z1 - z0) / 100.0))
    if new:
        c.set_material(0, new)
        o, e = a.get_actor_bounds(False)
        if new is not BACK and e.y > 200 and o.z + e.z < 900:
            ground.append((o.x - e.x, o.x + e.x, o.z + e.z, lab))
            FRONT[lab] = o.y + e.y


def ground_at(x):
    tops = [t for x0, x1, t, _ in ground if x0 <= x <= x1]
    return max(tops) if tops else None


FLOOD = F - 18.0                    # the drowned street level in front of the walkways
NO_FLOOD = ()                                   # (every stretch has water now)
GORGE_X = (35000, 38000)                        # far below the rope bridge: a deep river
BASIN_X = (21800, 30200)                        # in front of the floodgate basin the water lies lower
BASIN_FLOOD = -230.0


POOLS = []                                      # (x0, x1, z) of the pool water: the street flood meets them level
for _a in EAS.get_all_level_actors():
    if _a.get_actor_label().startswith('S2_Pool') and _a.get_actor_label().endswith('_Water'):
        _o, _e = _a.get_actor_bounds(False)
        POOLS.append((_o.x - _e.x, _o.x + _e.x, _o.z))


def water_z(x):
    for x0, x1, z in POOLS:
        if x0 <= x <= x1:
            return z
    if GORGE_X[0] <= x <= GORGE_X[1]:
        return -650.0
    return BASIN_FLOOD if BASIN_X[0] <= x <= BASIN_X[1] else FLOOD



# ------------------------------------------------------------------ props (Tools/blender_sunken_ruins.py kit)
KIT = '/Game/Ruins/Kit/SM_RU_'
WARM = unreal.LinearColor(1.0, 0.55, 0.22, 1)


def mesh(p):
    if not p.startswith('/'):
        p = KIT + p
    return load(p)


def put(m, x, y, z, s=1.0, yaw=0.0, label='Dress', shadow=None):
    if isinstance(m, str):
        m = mesh(m)
    if not m:
        return None
    a = EAS.spawn_actor_from_object(m, V(x, y, z), unreal.Rotator(pitch=0, yaw=yaw, roll=0))
    a.set_actor_scale3d(V(s, s, s) if not isinstance(s, tuple) else V(*s))
    c = a.static_mesh_component
    c.set_collision_profile_name('NoCollision')                 # look only (set_collision_enabled alone does not stick)
    c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    c.set_editor_property('cast_shadow', (y > -1500) if shadow is None else shadow)
    a.set_actor_label('%s_%d' % (label, int(x)))
    a.tags = [unreal.Name(TAG)]
    a.set_folder_path('Ch2Dress')
    return a


def light(x, y, z, intensity=6.0, radius=650.0, color=WARM, label='Lamp'):
    a = EAS.spawn_actor_from_class(unreal.PointLight, V(x, y, z))
    c = a.point_light_component
    c.set_intensity(intensity)
    c.set_attenuation_radius(radius)
    c.set_light_color(color)
    c.set_editor_property('volumetric_scattering_intensity', 0.4)
    c.set_cast_shadows(False)
    a.set_actor_label('%sLight_%d' % (label, int(x)))
    a.tags = [unreal.Name(TAG)]
    a.set_folder_path('Ch2Dress')
    return a


BACKROW = -640.0
MID = -500.0
Y1_FRONT = 262.0
HOUSES = ['House', 'HouseCracked', 'TowerRuined', 'HouseB', 'WallBanner', 'HouseCracked', 'WallRuined', 'TowerRuinedB', 'House', 'Tower']
HEIGHT = {'House': 550.0, 'HouseB': 420.0, 'Wall': 320.0, 'WallBanner': 320.0, 'WallRuined': 200.0, 'Tower': 1000.0,
          'HouseCracked': 440.0, 'TowerRuined': 950.0, 'TowerRuinedB': 750.0}
DEPTH = {'House': 175.0, 'HouseB': 150.0, 'Tower': 160.0, 'Wall': 40.0, 'WallBanner': 40.0, 'WallRuined': 40.0,
         'HouseCracked': 175.0, 'TowerRuined': 150.0, 'TowerRuinedB': 140.0}      # half the depth: the front face
SMALL = ['Barrel', 'Pots', 'Rubble', 'WoodDebris', 'MossyBlock', 'Crate', 'CartWheel', 'CrateStack', 'Barrel']


def street_row(x0, x1, step=(650, 1000), kinds=HOUSES, base=None, torches=True):
    x = x0 + rng.uniform(0, 300)
    while x < x1:
        g = ground_at(x)
        z = (g if g is not None else F) if base is None else base
        k = rng.choice(kinds)
        s = rng.uniform(0.9, 1.15)
        put(k, x, BACKROW - rng.uniform(0, 50), z - 15, s, 0, 'House')
        fy = BACKROW + DEPTH.get(k, 175.0) * s                 # the house's front face
        if rng.random() < 0.6 and k not in ('WallRuined', 'HouseCracked', 'TowerRuined', 'TowerRuinedB'):   # vines over the front (not on broken tops)
            put(rng.choice(('VineCurtain', 'VineCurtainB')), x + rng.uniform(-80, 80), fy + 12, z - 15 + HEIGHT.get(k, 400) * s * 0.92,
                s, 0, 'HouseVines')
        top = z - 15 + HEIGHT.get(k, 400) * s
        if k in ('Wall', 'WallBanner', 'HouseB') and rng.random() < 0.6:          # leaves on a flat wall top, inside its width
            put('LeafClump', x + rng.uniform(-50, 50), fy - 20, top + (16 if k != 'HouseB' else -5) * s, rng.uniform(0.9, 1.1), 0, 'LeafTop', shadow=False)
        if k in ('House', 'HouseB', 'Wall') and rng.random() < 0.4:
            put('BannerTorn', x + rng.uniform(-100, 100), fy + 8, top - 120 * s, 1.0, 0, 'BannerTorn')
        if k in ('House', 'HouseCracked') and rng.random() < 0.3 and base is None:
            put('Stairs', x + 180 * s, fy + 70, z - 5, 0.9, 0, 'Stairs')
        if torches and k in ('WallBanner', 'Wall', 'House', 'HouseCracked') and rng.random() < 0.6:
            # on the front face, on wall that is standing (the cracked house's right side has fallen in)
            tx = x + (-45 * s if k == 'HouseCracked' else rng.choice((-1, 1)) * 140 * s)
            put('Torch', tx, fy + 3, z + 190, 1.0, 0, 'Torch')
            light(tx, fy + 70, z + 250, 4.0, 520.0, label='Torch')
        x += rng.uniform(*step)


def mid(x0, x1, n, kinds=('Pillar', 'PillarBroken', 'LanternPost', 'Banner', 'Banner', 'MossyBlock', 'Brazier')):
    for i in range(n):
        x = rng.uniform(x0, x1)
        g = ground_at(x)
        if g is None:
            continue
        k = rng.choice(kinds)
        put(k, x, MID + rng.uniform(-40, 40), g - 5, rng.uniform(0.85, 1.05), 0, k)
        if k == 'LanternPost':
            light(x + 62, MID + 40, g + 200, 6.0, 650.0, label='Lantern')
        elif k == 'Brazier':
            light(x, MID + 60, g + 130, 8.0, 700.0, label='Brazier')


def small(x0, x1, n, y=(-440, -380)):
    for i in range(n):
        x = rng.uniform(x0, x1)
        g = ground_at(x)
        if g is None:
            continue
        k = rng.choice(SMALL)
        put(k, x, rng.uniform(*y), g - (5 if k != 'Rubble' else 15), rng.uniform(0.8, 1.1),
            rng.uniform(-25, 25) if k == 'CartWheel' else rng.uniform(0, 360), k)


def front(x0, x1, n):
    """low dark shapes close to the camera: they never hide him"""
    for i in range(n):
        x = rng.uniform(x0, x1)
        g = ground_at(x)
        if g is None:
            continue
        put(rng.choice(('Rubble', 'WoodDebris', '/Game/Forest/Meshes/SM_LP_Reeds')), x, rng.uniform(280, 340), min(g - 35, water_z(x) - 10),
            rng.uniform(0.7, 1.0), rng.uniform(0, 360), 'Front')


def ledges(prefix):
    """cornice stones along the front edge of each roof slab"""
    for x0, x1, top, lab in ground:
        if not lab.startswith(prefix) or x1 - x0 < 300:
            continue
        x = x0 + 100
        while x < x1 - 99:
            put('Ledge', x, Y1_FRONT, top, 1.0, 0, 'Ledge')
            x += 200


SKIP_TILES = ('_In', '_Out', '_Bed', '_Fill', 'Basin', 'S3_Roof_', 'Ramp', 'BackWall', 'Placeholder', 'Rail', 'Wall')


def tiles_and_edges():
    """flagstones over every flat walkway; vines over some of the front edges"""
    n = 0
    for a in list(EAS.get_all_level_actors()):
        if 'Ch2Grey' not in [str(t) for t in a.tags] or not isinstance(a, unreal.StaticMeshActor):
            continue
        lab = a.get_actor_label()
        m = a.static_mesh_component.get_material(0)
        if not m or m.get_name() not in ('MI_RU_Stone', 'MI_RU_Step', 'MI_RU_Roof') or any(k in lab for k in SKIP_TILES):
            continue
        o, e = a.get_actor_bounds(False)
        if e.y < 200 or o.z + e.z > 900:
            continue
        x0, x1, top = o.x - e.x, o.x + e.x, o.z + e.z
        if top < water_z((x0 + x1) / 2) + 5:
            continue                                  # under the basin water: plain wet stone, no tiles
        k = int(max(1, round((x1 - x0) / 200.0)))
        step = (x1 - x0) / k
        for i in range(k):
            put('FloorTiles' if (i + n) % 2 else 'FloorTilesB', x0 + step * (i + 0.5), o.y, top + 0.5,
                (step / 200.0, e.y * 2 / 700.0, 1.0), 0, 'Tiles', shadow=False)
        n += 1
        x = x0 + rng.uniform(100, 400)
        while x < x1 - 150:
            if rng.random() < 0.45:
                put(rng.choice(('VineCurtain', 'VineCurtainB', 'LeafVine')), x, o.y + e.y + 4, top - 2, rng.uniform(0.8, 1.1), 0, 'EdgeVines')
            x += rng.uniform(450, 900)
    return n


def banner_gate(x, y=MID):
    g = ground_at(x)
    if g is None:
        return
    for dx in (-160, 160):
        put('Pillar', x + dx, y, g - 5, 0.95, 0, 'GatePillar')
    put('BannerHang', x, y, g + 430, 1.0, 0, 'BannerHang')


tiles_and_edges()
for x in (3300, 7300, 13200, 27200, 29300, 39200):
    banner_gate(x)
put('BannerHang', 1500, -330, F + 470, 1.0, 0, 'ArchBanner')   # under the big arch

# 1. through the arch (0-6000)
put('ArchLarge', 1500, -380, F - 5, 1.15, 0, 'Arch')
street_row(300, 6000)
mid(500, 5800, 6)
small(400, 5800, 9)
front(600, 5800, 4)
# 2. hound streets and pools (6000-14000)
street_row(6000, 14000)
mid(6000, 14000, 8, ('Pillar', 'PillarBroken', 'LanternPost', 'LanternPost', 'Banner', 'Brazier'))
small(6000, 14000, 10)
front(6000, 14000, 5)
for a in list(EAS.get_all_level_actors()):          # lily pads on the pools
    lab = a.get_actor_label()
    if lab.startswith('S2_Pool') and lab.endswith('_Water'):
        o, e = a.get_actor_bounds(False)
        for i in range(4):
            put('/Game/Forest/Atmo/SM_AT_LilyPads_A' if i % 2 else '/Game/Forest/Atmo/SM_AT_LilyPads_B',
                rng.uniform(o.x - e.x + 300, o.x + e.x - 300), rng.uniform(-380, -150), o.z + 1, rng.uniform(0.5, 0.8),
                rng.uniform(0, 360), 'Lily', shadow=False)
# 3. drone rooftops (14000-22000)
ledges('S3_Roof_')
street_row(14000, 22000, (800, 1200), ['Tower', 'House', 'HouseB', 'Tower'], base=F - 30, torches=False)
# 4. the floodgate basin (22000-30000)
put('/Game/LostForest/Meshes/SM_LF_DamWall', 24600, -900, -280, (6.0, 0.6, 0.6), 90, 'DamWall')
GATE_X = 24900.0
SLUICE = -20.0                                            # the opening's sill: the river falls 2.4 m into the basin
put('Wall', GATE_X, -640, -265, (1.4, 1.6, (SLUICE + 265) / 320.0), 0, 'SluiceWall')
put('GateFrame', GATE_X, -640, SLUICE, 1.3, 0, 'GateFrame')
grate = put('Grate', GATE_X, -560, SLUICE + 2, (1.3, 1.0, 1.25), 0, 'Grate')
pour = put('PourUV', GATE_X, -522, SLUICE + 8, (1.3, 1.0, 0.8), 180, 'Pour', shadow=False)
foam = put('Foam', GATE_X - 70, -470, -230, (1.4, 1.4, 1.6), 0, 'Foam', shadow=False)
_wf = unreal.load_asset('/Game/Ruins/Materials/MI_RU_Pour') if EAL.does_asset_exist('/Game/Ruins/Materials/MI_RU_Pour') else     AT.create_asset('MI_RU_Pour', '/Game/Ruins/Materials', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
MEL.set_material_instance_parent(_wf, unreal.load_asset('/Game/Forest/Materials/M_Glow'))     # a clear sheet of moonlit water
MEL.set_material_instance_vector_parameter_value(_wf, 'Color', unreal.LinearColor(0.32, 0.72, 0.78, 1))
MEL.set_material_instance_scalar_parameter_value(_wf, 'Strength', 1.4)
EAL.save_loaded_asset(_wf)
def toon_mi(name, parent, vec, sca):
    """anime-style water (stretched cell streaks, white foam on deep teal), a ch2 copy of the forest toon water"""
    p = '/Game/Ruins/Materials/' + name
    m = load(p) if EAL.does_asset_exist(p) else AT.create_asset(name, '/Game/Ruins/Materials', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(m, load('/Game/Forest/Materials/' + parent))
    for k, v in vec.items():
        MEL.set_material_instance_vector_parameter_value(m, k, unreal.LinearColor(*v, 1))
    for k, v in sca.items():
        MEL.set_material_instance_scalar_parameter_value(m, k, v)
    EAL.save_loaded_asset(m)
    return m


_fall = toon_mi('MI_RU_ToonFall', 'M_ToonWater', {'ColorDeep': (0.015, 0.07, 0.15), 'ColorFoam': (0.8, 0.97, 1.0)},
                {'CellAcross': 11.0, 'CellAlong': 120.0, 'Speed': 1.5, 'RampLo': 0.42, 'RampHi': 0.47, 'Strength': 0.75,
                 'Horizontal': 0.0, 'MaskOut': 0.0})
_splash = toon_mi('MI_RU_ToonSplash', 'M_ToonSplash', {'ColorFoam': (0.75, 0.95, 1.0)},
                  {'Cell': 24.0, 'Speed': 1.6, 'Puff': 30.0, 'Strength': 0.85, 'RampLo': 0.5, 'RampHi': 0.6})
for i in range(pour.static_mesh_component.get_num_materials()):
    pour.static_mesh_component.set_material(i, load('/Game/Ruins/Materials/MI_RU_FallUV') or _fall or _wf)
for i in range(foam.static_mesh_component.get_num_materials()):
    foam.static_mesh_component.set_material(i, _splash)
put('Wall', GATE_X, -800, SLUICE - 10, (1.3, 1.2, 1.7), 0, 'SluiceTunnel')     # the river's channel behind the gate: dark stone, not sky
light(GATE_X, -300, 40, 4.0, 700.0, color=unreal.LinearColor(0.5, 0.9, 0.95, 1), label='Sluice')
for _m in (grate, pour, foam):
    _m.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)      # the floodgate moves / scales them in game
put('WheelStand', 23250, -150, F - 2, 1.0, 0, 'WheelStand')
put('Brazier', 22700, -420, F, 1.0, 0, 'Brazier')
light(22700, -360, F + 130, 8.0, 800.0, label='Brazier')
for x in (23350, 25850):                                   # lantern posts on the ledges either side of the basin
    put('LanternPost', x, -420, F - 3, 1.0, 0 if x < 25000 else 180, 'LanternPost')
    light(x + (62 if x < 25000 else -62), -380, F + 200, 6.0, 800.0, label='Lantern')
street_row(26000, 30000)
mid(26000, 29800, 4)
small(26000, 29800, 6)
front(26000, 29800, 3)
# 5. chase rooftops (30000-38000) and the rope bridge
ledges('S5_Roof')
street_row(30000, 38000, (800, 1200), ['Tower', 'House', 'HouseB', 'WallBanner'], base=F - 30, torches=False)
for y in (-135, 135):
    for x in (36000, 37300):
        put('BridgePost', x + (-25 if x == 36000 else 25), y, F, 1.0, 0 if x == 36000 else 180, 'BridgePost')
    put('Rope', 36000, y, F + 105, 1.0, 0, 'Rope')
light(36035, 135, F + 100, 5.0, 600.0, label='BridgeLamp')
light(37265, 135, F + 100, 5.0, 600.0, label='BridgeLamp')
put('/Game/LostForest/Env/SM_LF_TrussSupport', 36000, 0, -700, (1.0, 1.0, 2.0), 0, 'BridgeLeg')
put('/Game/LostForest/Env/SM_LF_TrussSupport', 37300, 0, -700, (1.0, 1.0, 2.0), 0, 'BridgeLeg')
# 6. the overlook (38000-41000): low pieces only, so he stays in view at the end
for x, k in ((38300, 'PillarBroken'), (38900, 'Banner'), (39600, 'LanternPost'), (40380, 'PillarBroken')):
    put(k, x, MID, F - 5, 1.0, 0, k)
light(39662, MID + 40, F + 200, 6.0, 650.0, label='Lantern')
put('WallRuined', 38600, BACKROW, F - 15, 1.0, 0, 'House')
small(38000, 40400, 4)

# far vista: aqueducts, towers and houses fading into the fog, a few lit windows
for x in list(range(-1000, 39000, 3400)) + [47500, 51000]:
    put('Aqueduct', x + rng.uniform(-500, 500), rng.uniform(-3600, -3000), -700, rng.uniform(1.4, 1.9), 0, 'Vista')
for x in range(500, 38500, 2300):           # none in front of the Guardian at the end
    put(rng.choice(('Tower', 'House', 'HouseB', 'Tower')), x + rng.uniform(-600, 600), rng.uniform(-2400, -1800), -400,
        rng.uniform(1.6, 2.4), rng.choice((0, 180)), 'VistaHouse')

# ------------------------------------------------------------------ v4: sunken streets, readability, depth
def emi(name, color, strength):
    p = DST + '/' + name
    m = load(p) if EAL.does_asset_exist(p) else AT.create_asset(name, DST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(m, load('/Game/Forest/Materials/M_Glow'))
    MEL.set_material_instance_vector_parameter_value(m, 'Color', unreal.LinearColor(*color, 1))
    MEL.set_material_instance_scalar_parameter_value(m, 'Strength', strength)
    EAL.save_loaded_asset(m)
    return m


EDGE = emi('MI_RU_EdgeLit', (0.4, 0.55, 0.62), 0.2)      # moonlit lip on every walkable edge
CUBE = load('/Engine/BasicShapes/Cube')
PLANE = load('/Engine/BasicShapes/Plane')
WATER = load('/Game/Ruins/Materials/MI_RU_Water') or load('/Game/Forest/Materials/MI_Water')


def card(m, x, y, z, sx, sy, mat, label, rot=None, sz=1.0):
    a = put(m, x, y, z, (sx, sy, sz), 0, label, shadow=False)
    if rot:
        a.set_actor_rotation(rot, False)
    for i in range(a.static_mesh_component.get_num_materials()):
        a.static_mesh_component.set_material(i, mat)
    return a


def edges():
    """a thin moonlit lip along the front of every platform, so the player reads at a glance where he can stand
    and grab"""
    n = 0
    for x0, x1, top, lab in ground:
        if any(k in lab for k in ('Ramp', '_In', '_Out', '_Bed', '_Fill', 'Basin', 'Placeholder', 'Rail')) or lab not in FRONT:
            continue
        if top < water_z((x0 + x1) / 2) + 5:
            continue
        card(CUBE, (x0 + x1) / 2, FRONT[lab] + 2, top - 1.5, (x1 - x0) / 100.0, 0.05, EDGE, 'EdgeLit', sz=0.035)
        n += 1
    return n


def flooded(x0, x1):
    return not any(a < x1 and x0 < b for a, b in NO_FLOOD)


FOLLOW = []                                     # basin flood planes + their floating planks: they rise with the floodgate


def flood_streets():
    cuts = [-1500.0] + [v for v in range(500, 41501, 2000) if not GORGE_X[0] < v < GORGE_X[1]] + list(GORGE_X)
    cuts = [v for v in cuts if not any(x0 < v < x1 for x0, x1, _ in POOLS)] + [v for x0, x1, _ in POOLS for v in (x0, x1)]
    cuts = sorted(set(cuts))
    for x, x1 in zip(cuts, cuts[1:]):
        if flooded(x, x1):
            wz = water_z((x + x1) / 2)
            gorge = wz < -600
            fp = card(PLANE, (x + x1) / 2, 400 if gorge else 1250, wz, (x1 - x) / 100.0, 37.0 if gorge else 20.0, WATER, 'Flood')   # the gorge also runs under the path
            if wz == BASIN_FLOOD:
                fp.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
                FOLLOW.append(fp)
            for i in range(3 if x1 < 38000 else 0):                   # reeds along the drowned street (none in the closing shot)
                _r = rng.uniform(0.7, 1.0)
                put('Reeds', rng.uniform(x, x1), rng.uniform(290, 420), wz - 5, (_r, _r, 0.45), rng.uniform(-20, 20), 'Reeds', shadow=False)   # low: never over him
            if rng.random() < 0.7:
                fd = put('FloatDebris', rng.uniform(x, x1), rng.uniform(450, 1000), wz, rng.uniform(0.8, 1.1), rng.uniform(0, 360), 'Floating', shadow=False)
                if wz == BASIN_FLOOD:
                    fd.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
                    FOLLOW.append(fd)


def puddles():
    for x0, x1, top, lab in ground:
        if lab not in FRONT or any(k in lab for k in ('Ramp', '_Bed', '_Fill', 'Basin', 'Placeholder', 'S3_Roof', 'S5_Roof')):
            continue
        x = x0 + rng.uniform(150, 600)
        while x < x1 - 200:
            if rng.random() < 0.5:
                put(rng.choice(('Puddle', 'PuddleB')), x, rng.uniform(40, 190), top + 1.2, rng.uniform(0.8, 1.3), rng.uniform(-15, 15), 'Puddle', shadow=False)
            x += rng.uniform(700, 1400)


def lamp_pairs():
    """warm hanging lanterns over the walk: small pools of light to separate him from the blue background"""
    for x in range(900, 40500, 2100):
        g = ground_at(x)
        if g is None or 35700 < x < 37600 or 23450 < x < 25750 or g < F - 20:
            continue
        put('LanternPost', x, -400, g - 3, 1.0, 0, 'LanternPost')        # a post holds it (no lamps hanging from the air)
        light(x + 62, -360, g + 200, 5.0, 700.0, label='Lantern')


def shafts():
    """soft moon rays falling between the street and the far ruins"""
    mat = load('/Game/Forest/Materials/MI_LightShaft_Soft')
    for x in range(1200, 39000, 2900):
        z = 900 + rng.uniform(-100, 200)
        a = card(PLANE, x + rng.uniform(-400, 400), rng.uniform(-1100, -950), z, rng.uniform(2.5, 4.0), rng.uniform(18, 24), mat, 'Shaft',
                 unreal.Rotator(roll=90, pitch=0, yaw=0))
        a.add_actor_world_rotation(unreal.Rotator(roll=0, pitch=-28 + rng.uniform(-6, 6), yaw=0), False, False)


def fog_layers():
    """two soft fog banks: in front of the far towers and in front of the skyline"""
    for y, h, base, op, step, x_end in ((-1350, 450, F - 60, '055', 3600, 41000), (-2700, 900, -350, '065', 4200, 46000)):
        mat = load('/Game/Forest/Materials/MI_Mist_' + op)
        x = -2000.0
        while x < x_end:
            card(PLANE, x, y, base + h / 2, step * 1.4 / 100.0, h / 100.0, mat, 'FogBank', unreal.Rotator(roll=90, pitch=0, yaw=0))
            x += step


def far_ruins():
    """broken towers and a fallen footbridge behind the houses; a pale skyline far behind (fog washes it out)"""
    for x in range(1500, 38500, 2700):
        put(rng.choice(('TowerRuined', 'TowerRuinedB')), x + rng.uniform(-500, 500), rng.uniform(-3200, -2800), -400,
            rng.uniform(2.2, 2.9), rng.choice((0, 180)), 'FarTower', shadow=False)
    for x in (5200, 17800, 31200):
        put('BridgeBroken', x, -1600, 330, 1.6, 0, 'FarBridge', shadow=False)
    for x in list(range(-3000, 39500, 3300)) + [46000, 50000]:
        put(rng.choice(('TowerRuined', 'TowerRuinedB', 'Tower')), x + rng.uniform(-800, 800), rng.uniform(-6500, -5500), -900,
            rng.uniform(4.0, 5.5), rng.choice((0, 180)), 'Skyline', shadow=False)


def hide_spots():
    """the places he can hide get thick reeds and a faint cool glow, so they read as safe"""
    for a in EAS.get_all_level_actors():
        if isinstance(a, unreal.HollowHideSpot):
            p = a.get_actor_location()
            g = ground_at(p.x) or F
            for dx, dy, s in ((-120, -160, 1.2), (60, -190, 1.3), (160, -120, 1.0), (-60, 180, 0.6)):
                put('Reeds', p.x + dx, dy, g - 5, s, rng.uniform(-15, 15), 'HideReeds', shadow=False)
            put('LeafClump', p.x - 230, -220, g, 1.1, 0, 'HideLeaves', shadow=False)
            light(p.x, 120, g + 120, 2.0, 380.0, color=unreal.LinearColor(0.45, 0.85, 0.75, 1), label='Hide')


def story():
    """people lived here: carts, crates, stairs up to doors, torn town banners"""
    for x in (2600, 5100, 9200, 13800, 27900, 38800):
        g = ground_at(x)
        if g is not None:
            put('Cart', x, rng.uniform(-430, -380), g - 3, 1.0, rng.uniform(-20, 20) + rng.choice((0, 180)), 'Cart')
    for x in (1900, 6600, 10900, 26600, 29000, 39900):
        g = ground_at(x)
        if g is not None:
            put(rng.choice(('CrateStack', 'Crate', 'CrateStack')), x, rng.uniform(-460, -400), g - 3, 1.0, rng.uniform(-15, 15), 'Crates')


def front_lamps():
    """warm lamps on the tall platform fronts that face the camera: they would read as black slabs otherwise"""
    n = 0
    for x0, x1, top, lab in ground:
        if lab not in FRONT or top - water_z((x0 + x1) / 2) < 200 or any(k in lab for k in ('Ramp', '_In', '_Out', 'Placeholder', 'Rail')):
            continue
        x = x0 + rng.uniform(250, 450)
        while x < x1 - 200:
            y = FRONT[lab]
            zt = top - min(230.0, (top - water_z(x)) * 0.55)
            put('Torch', x, y + 2, zt, 1.0, 0, 'FrontTorch')
            light(x, y + 90, zt + 60, 6.0, 650.0, label='FrontTorch')
            if rng.random() < 0.5:
                put(rng.choice(('LeafVine', 'VineCurtainB')), x + rng.uniform(150, 300), y + 4, top - 2, 1.0, 0, 'FrontVines')
            n += 1
            x += rng.uniform(1100, 1600)
    return n


print('EDGES', edges(), 'FRONT LAMPS', front_lamps())
for _x, _y in ((36250, 350), (37050, -150)):                   # moonlit river deep in the gorge under the rope bridge
    light(_x, _y, -480, 10.0, 1100.0, color=unreal.LinearColor(0.55, 0.75, 1.0, 1), label='Gorge')
put('Torch', 23050, 252, -20, 1.0, 0, 'FrontTorch')            # on the ledge front by the steps into the basin
light(23050, 340, 40, 8.0, 800.0, label='FrontTorch')
light(23800, 360, -90, 6.0, 700.0, label='Steps')               # the steps: light only (a torch there poked out of a step)
flood_streets()
puddles()
lamp_pairs()
shafts()
fog_layers()
far_ruins()
hide_spots()
story()
# ------------------------------------------------------------------ v5: Ghibli rocks and toon water (Tools/ch2_toon.py)
SHEEN = load('/Game/Ruins/Materials/MI_RU_ToonSheen')
RINGS = load('/Game/Ruins/Materials/MI_RU_ToonRings')
ROCK_H = {'RockA': 130.0, 'RockB': 210.0, 'RockC': 80.0, 'RockTall': 330.0, 'RockCluster': 150.0}


def follow(a, wz):
    if wz == BASIN_FLOOD:
        a.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        FOLLOW.append(a)
    return a


def wet_rock(k, x, y, wz, s, above=0.45, rings=True):
    """a boulder standing in the water, a ring of foam drifting out from it"""
    put(k, x, y, wz - ROCK_H[k] * s * (1 - above), s, rng.uniform(0, 360), 'Rock', shadow=False)
    if rings:
        follow(card(PLANE, x, y, wz + 0.8, 4.5 * s + 1.5, 4.5 * s + 1.5, RINGS, 'Rings'), wz)


def ghibli():
    if not SHEEN:
        return 0
    n = 0
    for a in list(EAS.get_all_level_actors()):            # soft foam streaks drifting over every water surface
        lab = a.get_actor_label()
        if lab.startswith('Flood_') or lab in ('S2_Pool1_Water', 'S2_Pool2_Water', 'S4_BasinWater'):
            o, e = a.get_actor_bounds(False)
            sh = card(PLANE, o.x, o.y, o.z + e.z + 0.5, e.x / 50.0, e.y / 50.0, SHEEN, 'Sheen')
            if lab == 'S4_BasinWater' or abs(o.z + e.z - BASIN_FLOOD) < 2:
                follow(sh, BASIN_FLOOD)
            n += 1
    x = 600.0
    while x < 38500:                                        # boulders in the drowned street
        wz = water_z(x)
        if wz > -600 and not any(x0 - 150 < x < x1 + 150 for x0, x1, _ in POOLS):
            k = rng.choice(('RockA', 'RockC', 'RockCluster', 'RockA', 'RockC'))
            wet_rock(k, x + rng.uniform(-300, 300), rng.uniform(380, 700), wz, rng.uniform(0.4, 0.7))
            if rng.random() < 0.4:
                wet_rock('RockC', x + rng.uniform(300, 600), rng.uniform(320, 420), wz, rng.uniform(0.25, 0.4), 0.4)
        x += rng.uniform(1300, 2100)
    for gx in (35950, 36500, 37150):                        # the gorge: big mossy boulders in the river
        wet_rock(rng.choice(('RockB', 'RockTall', 'RockB')), gx + rng.uniform(-150, 150), rng.uniform(200, 700), -650.0, rng.uniform(1.2, 1.7), 0.6)
    for x in range(1800, 38000, 3100):                      # mossy stones at the foot of the houses
        g = ground_at(x)
        if g is not None and not 35700 < x < 37600:
            put(rng.choice(('RockC', 'RockA', 'RockCluster')), x + rng.uniform(-200, 200), rng.uniform(-360, -300), g - 8,
                rng.uniform(0.35, 0.55), rng.uniform(0, 360), 'Rock')
    gorge_falls()
    return n


def gorge_falls():
    """the drowned street spills over both sides of the gorge: anime waterfalls (white streaks) into a flowing river,
    churning foam and a veil of mist at the bottom"""
    fall_m, splash_m = load('/Game/Ruins/Materials/MI_RU_FallUV'), load('/Game/Ruins/Materials/MI_RU_ToonSplash')
    lip_m = load('/Game/Ruins/Materials/MI_RU_FallLipUV')
    river = load('/Game/Ruins/Materials/MI_RU_ToonRiver')
    h = FLOOD + 650.0
    for ex, dirn in ((GORGE_X[0], 1), (GORGE_X[1], -1)):
        pf = put('PourUV', ex - dirn * 5, 1250, FLOOD + 3, (9.2, 1.0, h / 320.0), -90 * dirn, 'GorgeFall', shadow=False)
        lp = put('PourLipUV', ex - dirn * 5, 1250, FLOOD + 3, (9.2, 1.0, 1.0), -90 * dirn, 'GorgeLip', shadow=False)
        lp.static_mesh_component.set_material(0, lip_m)
        for i in range(pf.static_mesh_component.get_num_materials()):
            pf.static_mesh_component.set_material(i, fall_m)
        fo = put('Foam', ex + dirn * 110, 1250, -650, (7.5, 1.6, 1.6), 90, 'GorgeFoam', shadow=False)
        for i in range(fo.static_mesh_component.get_num_materials()):
            fo.static_mesh_component.set_material(i, splash_m)
        card(PLANE, ex + dirn * 200, 1250, -649, 6.0, 20.0, RINGS, 'GorgeRings')
    # the cliff ends themselves: water spills out from under the walkway stones down the whole cliff face
    lefts = [g for g in ground if 34500 < g[1] < 36000 and g[2] > FLOOD]
    rights = [g for g in ground if 37300 < g[0] < 39000 and g[2] > FLOOD]
    for g, dirn in ((max(lefts, key=lambda g: g[1]) if lefts else None, 1), (min(rights, key=lambda g: g[0]) if rights else None, -1)):
        if g is None:
            continue
        ex = g[1] if dirn == 1 else g[0]
        fy = FRONT.get(g[3], 250.0)
        y0 = -350.0
        top = g[2] - 25
        pf = put('PourUV', ex + dirn * 2, (y0 + fy) / 2, top, ((fy - y0) / 220.0, 1.0, (top + 650) / 320.0), -90 * dirn, 'CliffFall', shadow=False)
        lp = put('PourLipUV', ex + dirn * 2, (y0 + fy) / 2, top, ((fy - y0) / 220.0, 1.0, 1.0), -90 * dirn, 'CliffLip', shadow=False)
        lp.static_mesh_component.set_material(0, lip_m)
        for i in range(pf.static_mesh_component.get_num_materials()):
            pf.static_mesh_component.set_material(i, fall_m)
        fo = put('Foam', ex + dirn * 110, (y0 + fy) / 2, -650, ((fy - y0) / 280.0, 1.6, 1.6), 90, 'CliffFoam', shadow=False)
        for i in range(fo.static_mesh_component.get_num_materials()):
            fo.static_mesh_component.set_material(i, splash_m)
        print('CLIFF FALL', g[3], int(ex), int(top), int(fy))
    mx = (GORGE_X[0] + GORGE_X[1]) / 2
    if river:
        card(PLANE, mx, 400, -649.5, (GORGE_X[1] - GORGE_X[0]) / 100.0, 37.0, river, 'GorgeRiver')
    mist = load('/Game/Forest/Materials/MI_Mist_055')
    for y in (300, 900, 1600):
        card(PLANE, mx, y, -520, (GORGE_X[1] - GORGE_X[0]) / 100.0 + 2, 3.0, mist, 'GorgeMist', unreal.Rotator(roll=90, pitch=0, yaw=0))


def ghibli_trees():
    """soft Ghibli trees (Tools/blender_sunken_ruins.py v7) growing behind the houses, their canopies over the
    roofs; a few bushes at the house fronts; a darker pine-coloured row further back in the fog"""
    sets = [load('/Game/Ruins/Materials/' + n) for n in ('MI_RU_LeafGreen', 'MI_RU_LeafPine', 'MI_RU_LeafGold')]
    if not sets[0]:
        return 0
    n = 0

    def tree(k, x, y, z, s, mat):
        a = put(k, x, y, z, (s, s * rng.uniform(0.9, 1.1), s), rng.uniform(-15, 15), 'GTree', shadow=y > -1500)
        a.static_mesh_component.set_material(0, mat)
        return a
    x = 300.0
    while x < 40800:
        g = ground_at(x)
        if g is not None and not GORGE_X[0] - 300 < x < GORGE_X[1] + 300:
            tree(rng.choice(('GTreeA', 'GTreeB', 'GTreeA', 'GTreeC')), x, rng.uniform(-1250, -1000), g - 10, rng.uniform(0.9, 1.25),
                 sets[0] if rng.random() < 0.6 else sets[2])
            n += 1
        x += rng.uniform(1100, 1900)
    for x in range(-1500, 41000, 1500):                       # the far row: pines in the fog
        tree(rng.choice(('GTreeB', 'GTreeA')), x + rng.uniform(-400, 400), rng.uniform(-2300, -1900), -150, rng.uniform(1.3, 1.7), sets[1])
        n += 1
    x = 1200.0
    while x < 39500:
        g = ground_at(x)
        if g is not None and g > F - 40 and not GORGE_X[0] - 300 < x < GORGE_X[1] + 300:
            tree('GBush', x, rng.uniform(-560, -520), g - 5, rng.uniform(0.7, 1.0), sets[0] if rng.random() < 0.7 else sets[2])
            n += 1
        x += rng.uniform(2500, 4200)
    return n


def ghibli_grass():
    """the chapter 1 Ghibli grass (Tools/forest_grass.py: painted root-to-tip ramp, wind, parts around his feet) in
    moonlit teal-greens: thick behind the path, at the house fronts, a few tufts on the walk itself"""
    gm = load('/Game/Forest/Materials/M_ToonGrass')
    if not gm:
        return 0
    def gmi(name, vec, sca):
        p = DST + '/' + name
        m = load(p) if EAL.does_asset_exist(p) else AT.create_asset(name, DST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(m, gm)
        for k, v in vec.items():
            MEL.set_material_instance_vector_parameter_value(m, k, unreal.LinearColor(*v, 1))
        for k, v in sca.items():
            MEL.set_material_instance_scalar_parameter_value(m, k, v)
        EAL.save_loaded_asset(m)
        return m
    wind = {'SwayAmount': 5.0, 'SwayHeight': 70.0, 'SwaySpeed': 0.4, 'Bend': 36.0, 'BendRadius': 105.0}
    grass = gmi('MI_RU_ToonGrass', {'ColorRoot': (0.012, 0.03, 0.03), 'ColorMid': (0.04, 0.1, 0.075), 'ColorTip': (0.13, 0.27, 0.15)},
                dict(wind, Strength=0.9, Band1=0.4, Band2=0.8, ShadowMul=0.6))
    flower = gmi('MI_RU_ToonFlower', {'ColorRoot': (0.4, 0.3, 0.38), 'ColorMid': (0.4, 0.3, 0.38), 'ColorTip': (0.55, 0.45, 0.55)},
                 dict(wind, Strength=0.7, ShadowMul=0.85))
    n = 0

    def tuft(x, y, z, s, kinds=('GGrassA', 'GGrassB', 'GGrassA', 'GGrassC')):
        a = put(rng.choice(kinds), x, y, z - 1, s, rng.uniform(0, 360), 'GGrass', shadow=False)
        c = a.static_mesh_component
        c.set_material(0, grass)
        if c.get_num_materials() > 1:
            c.set_material(1, flower)
    for x0, x1, top, lab in ground:
        if any(k in lab for k in ('Ramp', '_Bed', '_Fill', 'Basin', 'Placeholder', 'Rail', '_In', '_Out')) or top < water_z((x0 + x1) / 2) + 5:
            continue
        fy = FRONT.get(lab, 200.0)
        x = x0 + rng.uniform(40, 160)
        while x < x1 - 60:
            for _ in range(rng.randint(1, 3)):                    # behind the path, up to the house fronts
                tuft(x + rng.uniform(-60, 60), rng.uniform(-420, -150), top, rng.uniform(0.8, 1.4))
                n += 1
            if rng.random() < 0.35:                               # on the walk: he brushes through them
                tuft(x + rng.uniform(-40, 40), rng.uniform(-60, 60), top, rng.uniform(0.55, 0.85), ('GGrassC', 'GGrassA'))
                n += 1
            if rng.random() < 0.3 and fy > 120:                   # along the front lip, small
                tuft(x + rng.uniform(-40, 40), fy - rng.uniform(25, 50), top, rng.uniform(0.5, 0.8), ('GGrassC',))
                n += 1
            x += rng.uniform(160, 300)
    return n


print('GHIBLI sheens', ghibli(), 'trees', ghibli_trees(), 'grass', ghibli_grass())
_kg = EAS.spawn_actor_from_class(unreal.HollowKidGlow, V(0, 0, 400))
_kg.set_actor_label('KidGlow')
_kg.tags = [unreal.Name(TAG)]
_kg.set_folder_path('Ch2Dress')

# ------------------------------------------------------------------ gameplay pieces get their real look
for a in EAS.get_all_level_actors():                  # the water he can wade in (ripples, hiding from hounds)
    if a.get_actor_label() in ('S2_Pool1_Water', 'S2_Pool2_Water', 'S4_BasinWater'):
        tg = [t for t in a.tags if str(t) != 'HollowWater']
        a.tags = tg + [unreal.Name('HollowWater')]
for a in EAS.get_all_level_actors():
    lab = a.get_actor_label()
    if isinstance(a, unreal.HollowFloodgate):
        w = a.get_editor_property('wheel')
        w.set_static_mesh(mesh('GateWheel'))
        w.set_relative_scale3d(V(1.0, 1.0, 1.0))
        w.set_relative_location(V(0, -110, 110), False, False)
        for i in range(w.get_num_materials()):
            w.set_material(i, None)
        if grate:
            a.set_editor_property('door', grate)            # the sluice grate in the dam lifts now
            a.set_editor_property('door_lift', 330.0)
            a.set_editor_property('pour', pour)
            a.set_editor_property('foam', foam)
            a.set_editor_property('follow_water', FOLLOW)
    elif lab == 'S6_Rail':
        a.set_actor_hidden_in_game(True)                    # it hid him in the closing shot
    elif lab == 'Door_Placeholder':
        a.set_actor_hidden_in_game(True)
        a.set_is_temporarily_hidden_in_editor(True)
    elif isinstance(a, unreal.HollowChase):
        a.set_editor_property('plank_mesh', mesh('BridgePlank'))
        a.set_editor_property('plank_material', None)

print('CH2 DRESS', len([a for a in EAS.get_all_level_actors() if TAG in [str(t) for t in a.tags]]), 'props; ground slabs',
      len(ground), 'saved', LES.save_current_level())

# Ghibli clouds and the anime night sky (Tools/sky_toon.py): runs last so the sky dome keeps its anime gradient
import os as _os
exec(open(_os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "sky_toon." + "p" + "y"), encoding="utf-8").read())
