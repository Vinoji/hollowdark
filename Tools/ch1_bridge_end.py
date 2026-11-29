"""Chapter 1 ending: the lab's end wall opens onto a moonlit ledge, a rope bridge with lanterns over water and stone
stairs up to a lit ruin arch. Rerunnable: removes the actors it placed before (tag Ch1Bridge) and builds again.
Old end walls (ChapterEnd, FL_EndWall) are hidden and lose collision (tag Ch1BridgeOff), not deleted."""
import unreal, math

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
TAG = 'Ch1Bridge'
FLOOR = 140.0             # lab floor top; the walk path stays at this height
X0 = 46550.0              # lab end
LEDGE_END = 47250.0       # bridge starts here
BRIDGE_LEN = 3520.0
X1 = LEDGE_END + BRIDGE_LEN   # far side
SAG = 55.0
WATER_Z = -260.0

def load(p): return unreal.load_asset(p)
CUBE = load('/Engine/BasicShapes/Cube')
PLANE = load('/Engine/BasicShapes/Plane')
SPHERE = load('/Engine/BasicShapes/Sphere')

for a in EAS.get_all_level_actors():
    if TAG in [str(t) for t in a.tags]:
        EAS.destroy_actor(a)

def tagit(a, extra=None):
    t = list(a.tags); t.append(TAG)
    if extra: t.append(extra)
    a.tags = t
    a.set_folder_path('Ch1Bridge')
    return a

def mesh(m, loc, rot=(0, 0, 0), scale=(1, 1, 1), mat=None, label=None, collide=True, hidden=False):
    a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*loc), unreal.Rotator(pitch=rot[0], yaw=rot[1], roll=rot[2]))
    c = a.static_mesh_component
    c.set_static_mesh(m)
    a.set_actor_scale3d(unreal.Vector(*scale))
    if mat: c.set_material(0, mat)
    if not collide:
        c.set_collision_profile_name('NoCollision')
        c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    if hidden: a.set_actor_hidden_in_game(True)
    if label: a.set_actor_label(label)
    return tagit(a)

def light(loc, color, intensity, radius, label):
    a = EAS.spawn_actor_from_class(unreal.PointLight, unreal.Vector(*loc))
    c = a.point_light_component
    c.set_editor_property('light_color', unreal.Color(r=color[0], g=color[1], b=color[2], a=255))
    c.set_editor_property('intensity', intensity)
    c.set_editor_property('attenuation_radius', radius)
    c.set_editor_property('cast_shadows', False)
    a.set_actor_label(label)
    return tagit(a)

# ---- open the old end walls
for a in EAS.get_all_level_actors():
    if a.get_actor_label() in ('ChapterEnd', 'FL_EndWall'):
        a.set_actor_hidden_in_game(True)
        a.set_is_temporarily_hidden_in_editor(True)
        a.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        if 'Ch1BridgeOff' not in [str(t) for t in a.tags]:
            t = list(a.tags); t.append('Ch1BridgeOff'); a.tags = t

# ---- materials
rock_mat = load('/Game/Forest/Atmo/SM_AT_Cliff_A').get_material(0)
water_mat = None
for a in EAS.get_all_level_actors():
    if a.get_actor_label() == 'Water':
        water_mat = a.static_mesh_component.get_material(0)

def emissive_mat(path, color, strength):
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        return load(path)
    folder, name = path.rsplit('/', 1)
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
    MEL = unreal.MaterialEditingLibrary
    k = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -400, 0)
    k.set_editor_property('constant', unreal.LinearColor(color[0] * strength, color[1] * strength, color[2] * strength, 1))
    MEL.connect_material_property(k, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m)
    return m

def stone_mat(path, color, rough=0.9):
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        return load(path)
    folder, name = path.rsplit('/', 1)
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew())
    MEL = unreal.MaterialEditingLibrary
    k = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -400, 0)
    k.set_editor_property('constant', unreal.LinearColor(color[0], color[1], color[2], 1))
    MEL.connect_material_property(k, '', unreal.MaterialProperty.MP_BASE_COLOR)
    r = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -400, 200)
    r.set_editor_property('r', rough)
    MEL.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m)
    return m

dark_rock = stone_mat('/Game/Forest/Atmo/M_Ch1DarkRock', (0.018, 0.022, 0.03))
old_stone = stone_mat('/Game/Forest/Atmo/M_Ch1OldStone', (0.06, 0.06, 0.065))

def set_all(a, m):
    c = a.static_mesh_component
    for i in range(c.get_num_materials()):
        c.set_material(i, m)

moon_mat = emissive_mat('/Game/Forest/Atmo/M_Ch1Moon', (0.85, 0.92, 1.0), 6.0)
halo_mat = emissive_mat('/Game/Forest/Atmo/M_Ch1MoonHalo', (0.25, 0.4, 0.8), 0.6)

# ---- near ledge (lab exit) and far ledge: solid dark ground at floor height, rocky cliff faces below
mesh(CUBE, ((X0 + LEDGE_END) / 2, -150, FLOOR - 300), scale=((LEDGE_END - X0) / 100 + 0.4, 9, 6), mat=dark_rock, label='CB_LedgeNear')
mesh(CUBE, (X1 + 1300, -150, FLOOR - 300), scale=(26, 9, 6), mat=dark_rock, label='CB_LedgeFar')
rocks = [load('/Game/Forest/Meshes/SM_LP_Rock_%s' % k) for k in 'ABCD']
import random
rng = random.Random(11)
for side, x0, x1, face in (('Near', X0 - 100, LEDGE_END, LEDGE_END), ('Far', X1, X1 + 2600, X1)):
    # a jagged face where the ledge drops to the water, and a few boulders along the top edge
    for j in range(7):
        z = WATER_Z + 20 + j * 40
        x = face + (-1 if side == 'Near' else 1) * rng.uniform(0, 80)
        a = mesh(rocks[j % 4], (x, rng.uniform(-250, 60), z), rot=(rng.uniform(-10, 10), rng.uniform(0, 360), 0),
                 scale=(rng.uniform(1.8, 2.6),) * 3, label='CB_Rock' + side, collide=False)
        set_all(a, dark_rock)
        o, e = a.get_actor_bounds(False)
        if o.z + e.z > FLOOR - 25:          # keep the cliff rocks below the walking surface (his feet went into them)
            l = a.get_actor_location(); a.set_actor_location(unreal.Vector(l.x, l.y, l.z - (o.z + e.z - (FLOOR - 25))), False, False)
    for j in range(5):
        a = mesh(rocks[j % 4], (rng.uniform(x0, x1), rng.choice((-380, -330, 330, 380)), FLOOR - 20), rot=(0, rng.uniform(0, 360), 0),
                 scale=(rng.uniform(0.8, 1.5),) * 3, label='CB_Boulder' + side, collide=False)
        set_all(a, dark_rock)

# ---- the rope bridge (visual) and a walkable sagging deck under it (invisible boxes)
mesh(load('/Game/Forest/Atmo/SM_AT_RopeBridge'), (LEDGE_END + BRIDGE_LEN / 2, 0, FLOOR), label='CB_RopeBridge', collide=False)
DECK = [(0, 150), (176, 150), (300, 118), (704, 32), (880, -13), (1056, -50), (1232, -79), (1408, -100), (1584, -112), (1760, -115)]
DECK = DECK + [(BRIDGE_LEN - x, z) for x, z in reversed(DECK[:-1])]
for i in range(len(DECK) - 1):
    (ua, za), (ub, zb) = DECK[i], DECK[i + 1]
    xa, xb = LEDGE_END + ua, LEDGE_END + ub
    pitch = math.degrees(math.atan2(zb - za, xb - xa))
    seg = math.hypot(xb - xa, zb - za)
    d = mesh(CUBE, ((xa + xb) / 2, 0, (za + zb) / 2 - 12), rot=(pitch, 0, 0), scale=(seg / 100 + 0.08, 2.4, 0.2),
         label='CB_Deck_%02d' % i, hidden=True)
    d.tags = list(d.tags) + [unreal.Name('Dry')]   # the swamp wading ripples stay off on the bridge

mesh(CUBE, (X1 + 2500, 0, FLOOR + 300), scale=(1, 6, 8), label='CB_EndBlock', hidden=True)

# ---- water below
if water_mat:
    mesh(PLANE, ((X0 + X1) / 2 + 600, -1200, WATER_Z), scale=(160, 90, 1), mat=water_mat, label='CB_Water', collide=False)

# ---- lantern posts with warm lights (both ends and the middle)
post = load('/Game/Forest/Meshes/SM_LP_LanternPost')
for k, x in enumerate((LEDGE_END - 60, X1 + 60)):
    z = FLOOR
    for y, yaw in ((-130, 0), (130, 0)):
        mesh(post, (x, y, z), rot=(0, yaw, 0), label='CB_LanternPost', collide=False)
    light((x + 100, 0, z + 270), (255, 176, 96), 2200, 520, 'CB_LanternLight')

# ---- far side: stairs up to a lit ruin arch
set_all(mesh(load('/Game/LostForest/Env/SM_LF_Stairs'), (X1 + 500, -260, FLOOR), scale=(1.2, 1.6, 1.0), label='CB_Stairs', collide=False), old_stone)
set_all(mesh(load('/Game/LostForest/Meshes/SM_LF_Arch'), (X1 + 1150, -300, FLOOR + 340), rot=(0, 90, 0), scale=(1.3, 1.3, 1.3), label='CB_Arch', collide=False), old_stone)
set_all(mesh(load('/Game/Forest/Meshes/SM_LP_Ruin'), (X1 + 1300, -520, FLOOR), scale=(1.0, 1.0, 1.2), label='CB_Ruin', collide=False), old_stone)
light((X1 + 1150, -420, FLOOR + 380), (255, 150, 70), 5000, 650, 'CB_ArchGlow')

# ---- the moon: a bright disc high in the sky behind the bridge, with a soft halo
mesh(SPHERE, (49900, -9000, 3700), scale=(18, 18, 18), mat=moon_mat, label='CB_Moon', collide=False)

for a in EAS.get_all_level_actors():
    if a.get_actor_label() in ('DL_Trees_10',):
        a.set_actor_hidden_in_game(True)
        a.set_is_temporarily_hidden_in_editor(True)
        if 'Ch1BridgeOff' not in [str(t) for t in a.tags]:
            t = list(a.tags); t.append('Ch1BridgeOff'); a.tags = t

# ---- the chapter ends half way across the bridge
for a in EAS.get_all_level_actors():
    if isinstance(a, unreal.HollowDemoEnd):
        a.set_editor_property('trigger_x', LEDGE_END + 100)
        a.set_editor_property('walk_out_time', 14.0)
        a.set_actor_location(unreal.Vector(LEDGE_END + 100, 0, 300), False, False)

unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print('CH1 BRIDGE BUILT', LEDGE_END, X1)
