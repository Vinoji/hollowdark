"""Chapter 2 'The Sunken Ruins' greybox: plain blocks for the whole route, so the path can be played before any art.
Rerunnable: removes what it placed before (tag Ch2Grey) and builds again. Run with Lvl_Ruins02 open
(Tools/ch2_new_level.py opens it).

Sections (x, cm):  1 arch 0-6000 | 2 hounds 6000-14000 | 3 drones 14000-22000 | 4 floodgate 22000-30000 |
5 chase 30000-38000 | 6 ending 38000-41000.  Walk floor top 140, he walks at y 0, the camera looks from +y.
Climbable ledges are 40-95 cm; his jump is about 160 cm high and 300 cm long."""
import unreal

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert W.get_name() == 'Lvl_Ruins02', 'open Lvl_Ruins02 first (Tools/ch2_new_level.py)'
TAG = 'Ch2Grey'
F = 140.0
Y0, Y1 = -450.0, 250.0        # walk slabs reach from the back (-y) to the front (+y)


def load(p): return unreal.load_asset(p)


CUBE = load('/Engine/BasicShapes/Cube')
SPHERE = load('/Engine/BasicShapes/Sphere')
CYL = load('/Engine/BasicShapes/Cylinder')

for a in EAS.get_all_level_actors():
    if TAG in [str(t) for t in a.tags]:
        EAS.destroy_actor(a)


def mat(name, color, unlit=False):
    path = '/Game/Ruins/Grey/' + name
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        return load(path)
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, '/Game/Ruins/Grey', unreal.Material, unreal.MaterialFactoryNew())
    MEL = unreal.MaterialEditingLibrary
    k = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -400, 0)
    k.set_editor_property('constant', unreal.LinearColor(color[0], color[1], color[2], 1))
    if unlit:
        m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
        MEL.connect_material_property(k, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    else:
        MEL.connect_material_property(k, '', unreal.MaterialProperty.MP_BASE_COLOR)
        r = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -400, 200)
        r.set_editor_property('r', 0.9)
        MEL.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.recompile_material(m)
    unreal.EditorAssetLibrary.save_loaded_asset(m)
    return m


M_FLOOR = mat('M_Grey_Floor', (0.16, 0.16, 0.17))
M_STEP = mat('M_Grey_Step', (0.26, 0.22, 0.17))
M_WALL = mat('M_Grey_Wall', (0.07, 0.07, 0.08))
M_ROOF = mat('M_Grey_Roof', (0.12, 0.2, 0.14))
M_TEMP = mat('M_Grey_Temp2', (0.35, 0.14, 0.02), unlit=True)
M_ENEMY = mat('M_Grey_Enemy', (2.0, 0.1, 0.05), unlit=True)
M_PROP = mat('M_Grey_Prop', (0.15, 0.5, 1.2), unlit=True)
OLD_STONE = load('/Game/Forest/Atmo/M_Ch1OldStone')
water_mat = load('/Game/Forest/Materials/MI_Water')


def tagit(a, label, extra=()):
    a.set_actor_label(label)
    a.tags = list(a.tags) + [unreal.Name(TAG)] + [unreal.Name(e) for e in extra]
    a.set_folder_path('Ch2Grey')
    return a


def box(x0, x1, z0, z1, label, m=M_FLOOR, y0=Y0, y1=Y1, collide=True, hidden=False, extra=()):
    a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    c = a.static_mesh_component
    c.set_static_mesh(CUBE)
    a.set_actor_scale3d(unreal.Vector((x1 - x0) / 100, (y1 - y0) / 100, (z1 - z0) / 100))
    c.set_material(0, m)
    if not collide:
        c.set_collision_profile_name('NoCollision')
        c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    if hidden:
        a.set_actor_hidden_in_game(True)
    return tagit(a, label, extra)


def floor(x0, x1, top, label, m=M_FLOOR, bottom=-700.0):
    return box(x0, x1, bottom, top, label, m)


def stairs(x0, z0, z1, n, run=150.0, label='Stairs', m=M_STEP):
    """n steps from height z0 (at x0) to z1, each run cm long, going +x; returns the x where they end"""
    for i in range(n):
        top = z0 + (z1 - z0) * (i + 1) / n
        floor(x0 + i * run, x0 + (i + 1) * run, top, '%s_%d' % (label, i), m)
    return x0 + n * run


def water(x0, x1, z, label):
    a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector((x0 + x1) / 2, (Y0 + Y1) / 2, z))
    c = a.static_mesh_component
    c.set_static_mesh(load('/Engine/BasicShapes/Plane'))
    a.set_actor_scale3d(unreal.Vector((x1 - x0) / 100, (Y1 - Y0) / 100, 1))
    c.set_material(0, water_mat)
    c.set_collision_profile_name('NoCollision')
    c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    return tagit(a, label)


def marker(shape, loc, scale, label, m=M_ENEMY):
    a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*loc))
    c = a.static_mesh_component
    c.set_static_mesh(shape)
    a.set_actor_scale3d(unreal.Vector(*scale))
    c.set_material(0, m)
    c.set_collision_profile_name('NoCollision')
    c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    return tagit(a, label)


def label(x, text, z=F + 330, size=45, color=(255, 220, 140)):
    a = EAS.spawn_actor_from_class(unreal.TextRenderActor, unreal.Vector(x, -300, z), unreal.Rotator(pitch=0, yaw=90, roll=0))
    t = a.text_render
    t.set_editor_property('text', text)
    t.set_editor_property('world_size', size)
    t.set_editor_property('horizontal_alignment', unreal.HorizTextAligment.EHTA_CENTER)
    t.set_editor_property('text_render_color', unreal.Color(r=color[0], g=color[1], b=color[2], a=255))
    return tagit(a, 'Label_' + text.split('\n')[0][:24].replace(' ', '_'), ('Ch2Label',))


def checkpoint(x, z=F + 100):
    a = EAS.spawn_actor_from_class(unreal.HollowCheckpoint, unreal.Vector(x, 0, z))
    return tagit(a, 'Checkpoint_%d' % x)


def fall_zone(x0, x1, z0, z1):
    a = EAS.spawn_actor_from_class(unreal.HollowFallZone, unreal.Vector((x0 + x1) / 2, 0, (z0 + z1) / 2))
    a.get_editor_property('box').set_box_extent(unreal.Vector((x1 - x0) / 2, 800, (z1 - z0) / 2), False)
    return tagit(a, 'FallZone_%d' % x0)


def back_wall(x0, x1, top, label_):
    box(x0, x1, -700, top, label_, M_WALL, y0=-900, y1=-700, collide=False)


# ---------------------------------------------------------------- 1. through the arch (0 - 6000)
box(-400, -150, -700, 1400, 'StartWall', M_WALL, y0=-900, y1=900, hidden=True)        # he can't walk back
a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(-60, -260, F + 340), unreal.Rotator(pitch=0, yaw=90, roll=0))
a.static_mesh_component.set_static_mesh(load('/Game/LostForest/Meshes/SM_LF_Arch'))
a.set_actor_scale3d(unreal.Vector(1.3, 1.3, 1.3))
for i in range(a.static_mesh_component.get_num_materials()):
    a.static_mesh_component.set_material(i, OLD_STONE)
a.static_mesh_component.set_collision_profile_name('NoCollision')
tagit(a, 'Arch_Entry')
checkpoint(200)
label(900, '1  THROUGH THE ARCH\ncalm, climb the broken walls')
floor(-400, 1800, F, 'S1_Ledge')
floor(1800, 2500, F + 80, 'S1_Wall1', M_STEP)            # climb 80
floor(2500, 3200, F + 170, 'S1_Wall2', M_STEP)           # climb 90
floor(3200, 3700, F + 260, 'S1_Wall3', M_STEP)           # climb 90
floor(3700, 4300, F + 120, 'S1_Down')                    # drop
floor(4300, 4700, F + 210, 'S1_Pillar', M_STEP)          # climb 90
floor(4700, 6000, F, 'S1_Street')                        # drop to the street
back_wall(-400, 6000, F + 700, 'S1_BackWall')

# ---------------------------------------------------------------- 2. the hounds (6000 - 14000)
checkpoint(6200)
label(6900, '2  THE HOUNDS\nrobot dogs follow sound: sneak, or wade to lose them')
floor(6000, 8000, F, 'S2_Street1')


def ramp(x0, x1, z0, z1, label_, m=M_FLOOR):
    """a walkable slope from (x0, z0) to (x1, z1) - hounds can't climb steps, so the pools have ramps - with solid
    fill underneath"""
    import math
    L = math.hypot(x1 - x0, z1 - z0)
    pitch = math.degrees(math.atan2(z1 - z0, x1 - x0))
    T = 40.0
    nz = math.cos(math.radians(pitch))           # push the slab down so its TOP surface runs along the line
    nx = -math.sin(math.radians(pitch))
    a = EAS.spawn_actor_from_class(unreal.StaticMeshActor,
                                   unreal.Vector((x0 + x1) / 2 - nx * T / 2, (Y0 + Y1) / 2, (z0 + z1) / 2 - nz * T / 2),
                                   unreal.Rotator(pitch=pitch, yaw=0, roll=0))
    a.static_mesh_component.set_static_mesh(CUBE)
    a.set_actor_scale3d(unreal.Vector(L / 100 + 0.02, (Y1 - Y0) / 100, T / 100))
    a.static_mesh_component.set_material(0, m)
    tagit(a, label_)
    box(x0, x1, -700, min(z0, z1) - 2, label_ + '_Fill', m)


POOL_BED = -40.0      # 40 cm of water: knee-deep for him, belly-deep for a hound


def pool(x0, length, name, slope=400.0):
    """a ramp down into knee-deep water (surface 0), a flat wade and a ramp back up"""
    ramp(x0, x0 + slope, F, POOL_BED, name + '_In')
    floor(x0 + slope, x0 + slope + length, POOL_BED, name + '_Bed')
    x = x0 + slope + length
    ramp(x, x + slope, POOL_BED, F, name + '_Out')
    water(x0, x + slope, 0, name + '_Water')
    return x + slope


x = pool(8000, 900, 'S2_Pool1')                          # ends at 9700
floor(x, 11000, F, 'S2_Street2')
marker(CUBE, (10300, 0, F + 40), (1.3, 0.5, 0.8), 'Hound_Placeholder_1')
label(10300, 'HOUND (step 3)', z=F + 220, size=40, color=(255, 80, 60))
x = pool(11000, 1100, 'S2_Pool2')                        # ends at 12900
floor(x, 14000, F, 'S2_Street3')
marker(CUBE, (13400, 0, F + 40), (1.3, 0.5, 0.8), 'Hound_Placeholder_2')
back_wall(6000, 14000, F + 600, 'S2_BackWall')

# ---------------------------------------------------------------- 3. the drones (14000 - 22000)
checkpoint(14200)
label(14900, '3  THE DRONES\nhide under roofs from the spotlight')
floor(14000, 17600, F, 'S3_Plaza1')
floor(17600, 18300, F + 90, 'S3_Rise', M_STEP)
floor(18300, 22000, F, 'S3_Plaza2')
for i, rx in enumerate((15000, 16700, 19000, 20700)):
    box(rx, rx + 600, F + 300, F + 340, 'S3_Roof_%d' % i, M_ROOF, y0=-500, y1=200, collide=True)       # roofs block the drones' light (Visibility)
    box(rx, rx + 60, F, F + 300, 'S3_RoofPost_%d' % i, M_ROOF, y0=-500, y1=-440, collide=False)
    box(rx + 540, rx + 600, F, F + 300, 'S3_RoofPost_%db' % i, M_ROOF, y0=-500, y1=-440, collide=False)
for i, dx in enumerate((16000, 18000, 19900)):
    marker(SPHERE, (dx, 0, F + 650), (0.8, 0.8, 0.5), 'Drone_Placeholder_%d' % i)
label(18000, 'DRONE (step 4)', z=F + 820, size=40, color=(255, 80, 60))
back_wall(14000, 22000, F + 800, 'S3_BackWall')

# ---------------------------------------------------------------- 4. the floodgate (22000 - 30000)
# a dry basin 23500-25700 under the ledge, the far wall 400 high (its top is the exit floor). The floodgate, the
# floating crate and the drowned door are placed by Tools/ch2_floodgate.py
checkpoint(22200)
label(22800, '4  THE FLOODGATE\npush the crate, open the gate, ride the water up')
floor(22000, 23500, F, 'S4_Ledge')
x = stairs(23500, F, -260, 5, run=120, label='S4_StepsDown')     # 80 per step: he can climb back up
floor(x, 25700, -260, 'S4_BasinFloor')
water(23500, 25700, -230, 'S4_BasinWater')                        # moved up and down by the floodgate
floor(25700, 30000, F, 'S4_Exit')
box(25700, 25760, -260, -40, 'Door_Placeholder', M_PROP, y0=-460, y1=-300, collide=False)
back_wall(22000, 30000, F + 600, 'S4_BackWall')

# ---------------------------------------------------------------- 5. the chase (30000 - 38000)
checkpoint(30200)
label(30800, '5  THE CHASE\nthe hounds found you: run across the rooftops')
floor(30000, 31600, F, 'S5_Roof1', bottom=-200)
floor(31600, 32600, F + 90, 'S5_Roof2', M_STEP, bottom=-200)
floor(32760, 33900, F + 90, 'S5_Roof3', M_STEP, bottom=-200)      # 160 gap
floor(33900, 35000, F, 'S5_Roof4', bottom=-200)
floor(35160, 36000, F, 'S5_Roof5', bottom=-200)                    # 160 gap
box(36000, 37300, F - 30, F, 'Bridge_Placeholder', M_TEMP, y0=-120, y1=120)   # the breaking bridge, step 6
label(36650, 'BREAKING BRIDGE (step 6)', z=F + 300, size=40, color=(255, 150, 60))
floor(37300, 38000, F, 'S5_Roof6', bottom=-200)
fall_zone(30000, 38000, -700, -150)
floor(30000, 38000, -760, 'S5_StreetFar', M_WALL, bottom=-800)    # far below; falling there restarts at the checkpoint
for i, hx in enumerate((30400, 30700)):
    marker(CUBE, (hx, 0, F + 40), (1.3, 0.5, 0.8), 'ChaseHound_Placeholder_%d' % i)
back_wall(30000, 38000, F + 500, 'S5_BackWall')

# ---------------------------------------------------------------- 6. ending (38000 - 41000)
checkpoint(38200)
label(38800, '6  THE GUARDIAN\nits red eye opens under the ruins')
floor(38000, 40600, F, 'S6_Overlook')
box(40600, 40700, -700, 1400, 'EndWall', M_WALL, y0=-900, y1=900, hidden=True)
box(40500, 40600, F, F + 90, 'S6_Rail', M_STEP, y0=-300, y1=200, collide=False)
marker(SPHERE, (42600, -1800, -900), (22, 22, 22), 'Guardian_Placeholder', M_WALL)
marker(SPHERE, (42300, -650, -600), (2.2, 0.6, 2.2), 'Guardian_Eye', M_ENEMY)
for a in EAS.get_all_level_actors():
    if isinstance(a, unreal.HollowDemoEnd):
        EAS.destroy_actor(a)
end = EAS.spawn_actor_from_class(unreal.HollowDemoEnd, unreal.Vector(39400, 0, 300))
end.set_editor_property('trigger_x', 39400.0)
end.set_editor_property('walk_out_time', 6.0)
end.set_editor_property('camera_max_x', 44000.0)
end.set_editor_property('end_zoom', 1800.0)
end.set_editor_property('end_z_offset', -150.0)
tagit(end, 'DemoEnd')

# chapter 1's ending sound for the end card too
print('CH2 GREYBOX', len([a for a in EAS.get_all_level_actors() if TAG in [str(t) for t in a.tags]]), 'actors',
      'saved', LES.save_current_level())
