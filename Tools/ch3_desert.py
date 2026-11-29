"""Chapter 3 'The Silent Sands': the whole moonlit desert (x 0 - 35500); the puzzles and robots on it are
Tools/ch3_puzzles.py (run after this). The sand pit of the collapsing bridge is GAP0..GAP1 (no floor there).
The boy comes out of the drowned city onto open sand under the moon: silver dunes in layers to the horizon, wind-cut
spires, and the robots - a fallen giant half buried, scattered machine parts, wrecked harvesters, and far away on a
dune, a giant one that is still awake, scanning. At x 10600 the chapter's opening ends ("Chapter three continues").

Run with Lvl_Desert03 open (Tools/ch3_new_level.py makes it). Rerunnable: removes what it placed before (tag Ch3Desert)
and builds again. Walk floor top F = 140, he walks at y 0, the camera looks from +y (like chapters 1 and 2)."""
import math
import random
import unreal

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert W.get_name() == 'Lvl_Desert03', 'open Lvl_Desert03 first (Tools/ch3_new_level.py)'
TAG = 'Ch3Desert'
F = 140.0
X_END = 35500.0
MOON_X = 42000.0                       # v5: the moon stays upper right (art notes: backlight from the upper right)
EXPOSURE = 0.0                         # manual exposure bias (EV); the MI colours are tuned for it
MOON_LUX = 1.0
GAP0, GAP1 = 32600.0, 33600.0          # the sinkhole under the old stone bridge (Tools/ch3_puzzles.py, the chase)
V = unreal.Vector
KIT = '/Game/Desert/Kit/'
DM = '/Game/Desert/Materials/'
LF = '/Game/LostForest/Meshes/'
rng = random.Random(303)


def load(p): return unreal.load_asset(p)


for a in EAS.get_all_level_actors():
    if TAG in [str(t) for t in a.tags]:
        EAS.destroy_actor(a)
n = {}
# the sky of the picture: open, a few faceted clouds (SM_DS_Cloud, below), a big moon. The chapter 2 cloud cards go.
for a in EAS.get_all_level_actors():
    if a.get_actor_label().startswith('SkyCloud'):
        a.set_actor_hidden_in_game(True)
        a.set_is_temporarily_hidden_in_editor(True)
    if a.get_actor_label() == 'At_Moon':
        a.set_actor_scale3d(V(140, 4, 140))           # a large moon, clear of the ruins
        a.set_actor_location(V(MOON_X, -100000, 27500), False, False)   # v5: to the right of the path the whole way


def tag(a, label, folder='Ch3Desert'):
    a.set_actor_label(label)
    a.tags = list(a.tags) + [unreal.Name(TAG)]
    a.set_folder_path(folder)
    return a


def put(mesh, loc, scale=(1, 1, 1), rot=(0, 0, 0), mat=None, label=None, collide=False, shadow=True, folder='Ch3Desert'):
    """rot = (pitch, yaw, roll)"""
    a = EAS.spawn_actor_from_object(load(mesh), V(*loc), unreal.Rotator(pitch=rot[0], yaw=rot[1], roll=rot[2]))
    a.set_actor_scale3d(V(*scale))
    c = a.static_mesh_component
    if mat:
        for i in range(c.get_num_materials()):
            c.set_material(i, load(mat) if isinstance(mat, str) else mat)
    if not collide:
        c.set_collision_profile_name('NoCollision')
    c.set_editor_property('cast_shadow', shadow)
    return tag(a, label or mesh.split('/')[-1].replace('SM_', ''), folder)


CUBE = '/Engine/BasicShapes/Cube'
PLANE = '/Engine/BasicShapes/Plane'


def block(label, x0, x1, y0, y1, z0, z1, hidden=True):
    """invisible collision: what he really walks on (the sand meshes are only the look)"""
    a = put(CUBE, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), ((x1 - x0) / 100, (y1 - y0) / 100, (z1 - z0) / 100),
            label=label, collide=True, shadow=False, folder='Ch3Desert/Collision')
    a.set_actor_hidden_in_game(hidden)
    return a


# ---------------------------------------------------------------- the ground he walks on
block('DS_Floor', -400, GAP0, -450, 250, -700, F)
block('DS_Floor2', GAP1, X_END + 400, -450, 250, -700, F)


def in_gap(x0, x1):
    return x1 > GAP0 + 1 and x0 < GAP1 - 1


block('DS_StartWall', -400, -150, -900, 900, -700, 1600)
block('DS_EndWall', X_END, X_END + 100, -900, 900, -700, 1600)
x = -400.0
while x < X_END + 400:
    flip = rng.random() < 0.5
    if in_gap(x, x + 1000):
        x += 1000.0
        continue
    put(KIT + 'SM_DS_WalkSand', (x + 500, -100, F), (1.03, 1.0, 1.0), (0, 180 if flip else 0, 0), DM + 'MI_DS_SandPath', 'WalkSand')
    x += 1000.0
# the sand behind the path up to the back dunes (else the sky shows through the gap)
x = -400.0
while x < X_END + 400:
    if in_gap(x, x + 1000):
        x += 1000.0
        continue
    put(KIT + 'SM_DS_WalkSand', (x + 500, -1500, F - 12), (1.03, 3.6, 1.0), (0, 180, 0), DM + 'MI_DS_SandBack', 'BackSand', shadow=False)
    x += 1000.0
# the sand in front of the path, down toward the camera: a wide apron a little lower, low swells on it
x = -400.0
while x < X_END + 400:
    if in_gap(x, x + 1000):
        x += 1000.0
        continue
    put(KIT + 'SM_DS_WalkSand', (x + 500, 2250, F - 4), (1.03, 6.0, 1.0), (0, 0, 0), DM + 'MI_DS_SandBack', 'FrontSand', shadow=False)
    x += 1000.0
for i in range(28):
    xx = rng.uniform(0, X_END)
    put(KIT + 'SM_DS_DuneLow', (xx, rng.uniform(1700, 2600), F - 45), (rng.uniform(0.6, 1.0), rng.uniform(0.6, 0.9), rng.uniform(0.5, 0.9)),
        (0, rng.uniform(-15, 15), 0), DM + 'MI_DS_Sand', 'FrontDune', shadow=False)

# ---------------------------------------------------------------- the dune layers behind him, toward the horizon
# v3c (the picture): rolling ridges right behind the path, two overlapping rows, steep slip faces toward the camera
# (dark navy) under lit crests and tops - the flat slabs read as snow
for i in range(int((X_END + 800) / 1100) + 1):        # near the path: they rise just behind it
    xx = -800 + i * 1100 + rng.uniform(-300, 300)
    put(KIT + rng.choice(('SM_DS_DuneA', 'SM_DS_DuneB', 'SM_DS_DuneA')), (xx, rng.uniform(-1300, -1000), F - 60),
        (rng.uniform(0.8, 1.2), rng.uniform(0.6, 0.85), rng.uniform(0.75, 1.0)), (0, rng.choice((0, 0, 180)) + rng.uniform(-18, 18), 0), DM + 'MI_DS_SandBack', 'BackDune')
for i in range(int((X_END + 1600) / 1300) + 1):       # a second, taller row behind
    xx = -1500 + i * 1300 + rng.uniform(-400, 400)
    put(KIT + rng.choice(('SM_DS_DuneA', 'SM_DS_DuneB')), (xx, rng.uniform(-2900, -2500), F - 120),
        (rng.uniform(1.0, 1.4), rng.uniform(0.7, 1.0), rng.uniform(1.0, 1.4)), (0, rng.choice((0, 0, 180)) + rng.uniform(-22, 22), 0), DM + 'MI_DS_SandBack', 'BackDune2', shadow=False)
for i in range(int((X_END + 2000) / 1800) + 2):       # the middle distance
    xx = -2000 + i * 1800 + rng.uniform(-400, 400)
    put(KIT + rng.choice(('SM_DS_DuneA', 'SM_DS_DuneB', 'SM_DS_DuneA')), (xx, rng.uniform(-4200, -3000), F - 160),
        (rng.uniform(1.3, 1.9), rng.uniform(1.0, 1.4), rng.uniform(1.4, 2.0)), (0, rng.uniform(-20, 20), 0), DM + 'MI_DS_SandMid', 'MidDune', shadow=False)
for i, (yy, sc) in enumerate(((-9000, 1.2), (-15000, 1.8), (-23000, 2.6))):   # the far ranges, palest last
    for k in range(8 if i < 2 else 5):
        xx = -6000 + k * (8000 if i < 2 else 11000) + rng.uniform(-1000, 1000) + i * 1500
        put(KIT + 'SM_DS_DuneFar', (xx, yy + rng.uniform(-800, 800), F - 300 - i * 200), (sc, sc * 0.6, sc * rng.uniform(0.6, 0.9)),
            (0, rng.uniform(-6, 6), 0), DM + 'MI_DS_SandFar', 'FarDune', shadow=False)
# wind-cut rock spires standing out of the sand
for xx, yy, s in ():  # spires replaced by the ruin pillars  ((1700, -2200, 1.0), (4600, -1700, 1.3), (5200, -2600, 0.8), (8300, -2100, 1.15), (10300, -1600, 0.9), (-300, -2600, 1.2)):
    put(KIT + 'SM_DS_Spire', (xx, yy, F - 60), (s, s, s * rng.uniform(0.9, 1.2)), (rng.uniform(-6, 6), rng.uniform(0, 360), 0), DM + 'MI_DS_Rock', 'Spire')

# ---------------------------------------------------------------- the robots: wrecks in the sand
ROBOT = DM + 'MI_DS_Rock'                            # a weathered dark metal, the same facet light as the rocks


def wreck(mesh, loc, scale, rot, label, collide_box=None):
    a = put(LF + mesh, loc, scale, rot, None, label)
    if collide_box:
        block(label + '_Block', *collide_box)
    return a


wreck('SM_LF_SatelliteDish', (900, -760, F - 60), (1.6, 1.6, 1.6), (28, 35, 12), 'Wreck_Dish')
wreck('SM_LF_GuardianMech', (3000, -2700, F - 200), (2.6, 2.6, 2.6), (0, 70, 82), 'Wreck_FallenGiant')   # lies on its side
wreck('SM_LF_Bot_Head', (2250, -40, F - 25), (1.6, 1.6, 1.6), (18, 200, -10), 'Wreck_BotHead', (2170, 2330, -200, 120, F, F + 70))
wreck('SM_LF_Bot_Torso', (3700, -330, F - 40), (1.5, 1.5, 1.5), (0, 120, 70), 'Wreck_BotTorso')
wreck('SM_LF_Bot_UpperArm', (4300, 90, F - 10), (1.4, 1.4, 1.4), (5, 75, 88), 'Wreck_BotArm')   # almost buried: no step box (he floated on it)
wreck('SM_LF_Harvester', (6900, -1250, F - 260), (2.2, 2.2, 2.2), (-14, 160, 9), 'Wreck_Harvester')
wreck('SM_LF_DrillBot', (7800, -560, F - 70), (1.6, 1.6, 1.6), (34, 20, 0), 'Wreck_DrillBot')
# wreck('SM_LF_TransportBot', (9300, -900, F - 90), (1.8, 1.8, 1.8), (0, 250, -24), 'Wreck_Transport')
wreck('SM_LF_Bot_Shin', (8650, 60, F - 15), (1.4, 1.4, 1.4), (0, 10, 90), 'Wreck_BotLeg')   # almost buried: no step box
# wreck('SM_LF_Walker', (5600, -2600, F - 200), (2.6, 2.6, 2.6), (12, 300, 30), 'Wreck_Walker')

# rock ledges to climb on (low-poly rocks with a hidden step under each)
for xx, h in ((5100, 75), (5350, 140)):
    put('/Game/Ruins/Kit/SM_LP2_RockB', (xx, -80, F - 15), (1.6, 2.6, h / 60.0), (0, 90, 0), DM + 'MI_DS_Rock', 'LedgeRock')
    block('Ledge_%d' % xx, xx - 130, xx + 130, -300, 140, F, F + h - 10)
block('Ledge_down', 5480, 5760, -300, 140, F, F + 60)
put('/Game/Ruins/Kit/SM_LP2_RockA', (5620, -80, F - 10), (1.4, 2.2, 1.0), (0, 30, 0), DM + 'MI_DS_Rock', 'LedgeRock')

# ---------------------------------------------------------------- the ruins of the picture: arches, pillars, banners
RU = DM + 'MI_DS_Ruin'
RF = DM + 'MI_DS_RuinFar'
for xx, yy, sc, yaw in ((-1500, -5600, 1.6, 4), (6000, -6000, 1.7, -6), (12500, -5700, 1.6, 8),
                        (19000, -5900, 1.7, 5), (25500, -5600, 1.6, -4), (32000, -5900, 1.7, -2)):   # v4: fewer, further - gaps like the picture
    put(KIT + 'SM_DS_ArchRow', (xx, yy, F - 200), (sc, sc, sc), (0, yaw, 0), RU, 'RuinArchRow')
for xx, yy, sc, yaw in ((-5000, -11000, 2.4, 0), (3000, -12500, 2.7, 5), (11000, -11500, 2.5, -4), (19000, -12800, 2.7, 2),
                        (27000, -11300, 2.5, -3), (35000, -12400, 2.7, 4), (43000, -11800, 2.5, 0)):
    put(KIT + 'SM_DS_ArchRow', (xx, yy, F - 150), (sc, sc, sc), (0, yaw, 0), RF, 'RuinArchFar', shadow=False)
# v3d (the picture): the big arch gates stand close behind the first dunes, about two in every view (left and right),
# their feet buried in the sand so the tall piers and the broken attic fill the upper frame
x = -900.0
k = 0
while x < X_END + 1500:
    sc = rng.uniform(0.78, 0.88)                   # v4: closer (y -1600) so they are bigger on screen, tops still in frame
    put(KIT + 'SM_DS_ArchBig', (x + rng.uniform(-300, 300), rng.uniform(-1750, -1500), F - rng.uniform(320, 380)),
        (sc, sc, sc * 1.4), (0, (180 if k % 2 else 0) + rng.uniform(-6, 6), 0), RU, 'RuinArchBig')
    x += rng.uniform(2300, 3100)
    k += 1
PILLARS = ((300, -2300, 1.0), (2900, -2100, 1.2), (4900, -2700, 0.95), (5900, -2000, 1.15), (8000, -2400, 1.1), (9700, -2200, 1.0),
           (12600, -2200, 1.1), (15800, -2500, 1.0), (22800, -2100, 1.2), (25600, -2400, 1.0), (28200, -2200, 1.15), (31000, -2500, 1.05),
           (34600, -2100, 1.1))
for xx, yy, sc in PILLARS:
    put(KIT + 'SM_DS_Pillar', (xx, yy, F - 40), (sc, sc, sc * rng.uniform(0.85, 1.15)), (rng.uniform(-4, 4), rng.uniform(0, 90), rng.uniform(-4, 4)),
        RU, 'RuinPillar')
for xx, yy, sc, yaw in ((2650, -2150, 1.4, 0), (6150, -2050, 1.3, 10), (9450, -2250, 1.4, -8), (12850, -2050, 1.4, 6),
                        (23050, -2000, 1.4, -6), (28450, -2100, 1.35, 8), (34850, -2000, 1.4, 0)):
    put(KIT + 'SM_DS_Banner', (xx, yy, F - 40), (sc, sc, sc), (0, yaw, 4), None, 'RuinBanner')
# path rocks and the dark grass and stakes of the foreground
for xx in [x for x in range(450, int(X_END), 1400) if not in_gap(x - 300, x + 300)]:
    put('/Game/Ruins/Kit/SM_LP2_RockC', (xx + rng.uniform(-150, 150), rng.uniform(-420, -300), F - 20),
        (rng.uniform(1.0, 1.6), rng.uniform(1.0, 1.4), rng.uniform(0.6, 1.0)), (0, rng.uniform(0, 360), 0), DM + 'MI_DS_Rock', 'PathRock')
for i in range(30):
    put('/Game/Ruins/Kit/SM_LP2_RockD', (rng.uniform(0, X_END), rng.uniform(170, 260), F - 25),
        (rng.uniform(0.4, 0.7), rng.uniform(0.4, 0.6), rng.uniform(0.3, 0.45)), (0, rng.uniform(0, 360), 0), DM + 'MI_DS_Rock', 'FrontRock')
for i in range(100):
    put(KIT + 'SM_DS_Grass', (rng.uniform(-200, X_END), rng.choice((rng.uniform(170, 280), rng.uniform(-700, -300))), F - 10),
        (rng.uniform(0.5, 0.9),) * 3, (0, rng.uniform(0, 360), 0), None, 'Grass', shadow=False)
for xx in (-50, 3900, 8400, 14200, 21900, 27100, 31400, 34300):
    put(KIT + 'SM_DS_Stake', (xx, rng.uniform(-420, -320), F - 20), (1.2, 1.2, rng.uniform(0.9, 1.3)), (rng.uniform(-8, 8), rng.uniform(0, 360), rng.uniform(-12, 12)),
        None, 'Stake')
# the navy silhouette dunes framing the bottom of the picture, right in front of the camera
for i in range(int((X_END + 1500) / 900) + 1):
    xx = -1500 + i * 900 + rng.uniform(-200, 200)
    put(KIT + 'SM_DS_DuneLow', (xx, rng.uniform(250, 320), F - 30), (rng.uniform(0.7, 1.0), rng.uniform(0.12, 0.16), rng.uniform(0.25, 0.4)),
        (0, rng.uniform(-10, 10), 0), DM + 'MI_DS_SandNear', 'FrontSilhouette', shadow=False)
# a few faceted clouds, high and far
# wide, irregular faceted clouds (SM_DS_CloudWideA/B/C), few and high
for xx, zz, sc, kind in ((-6000, 7400, 1.9, 'A'), (2500, 8600, 1.4, 'B'), (9500, 6900, 1.6, 'C'), (16500, 8200, 1.8, 'A'),
                         (24000, 7200, 1.5, 'B'), (31000, 8500, 1.7, 'C'), (38500, 7300, 1.6, 'A')):
    kind = rng.choice('ABC')                       # v5: irregular, not repeated - any shape, mirrored, stretched, tilted
    put(KIT + 'SM_DS_CloudWide' + kind, (xx + rng.uniform(-1500, 1500), -20000 - rng.uniform(0, 4000), zz + rng.uniform(-600, 600)),
        (sc * rng.uniform(0.55, 1.25), sc, sc * rng.uniform(0.45, 0.9)), (rng.uniform(-3, 3), rng.choice((0, 180)) + rng.uniform(-6, 6), 0),
        None, 'SandCloud', shadow=False)

# the sky of the picture: dark navy zenith to a bright blue horizon glow (its own MI: chapter 2's sky is not changed)
SKYP = DM + 'MI_DS_Sky'
if not unreal.EditorAssetLibrary.does_asset_exist(SKYP):
    unreal.EditorAssetLibrary.duplicate_asset('/Game/Forest/Materials/MI_RU_AnimeSky', SKYP)
sky = load(SKYP)
MELS = unreal.MaterialEditingLibrary
MELS.set_material_instance_vector_parameter_value(sky, 'Zenith', unreal.LinearColor(0.0052, 0.012, 0.044, 1))   # art notes: sky top #101D3B      # the picture's sky averages #234176
MELS.set_material_instance_vector_parameter_value(sky, 'Horizon', unreal.LinearColor(0.053, 0.147, 0.341, 1))      # art notes: sky horizon #416B9E (smooth gradient)
MELS.set_material_instance_scalar_parameter_value(sky, 'Falloff', 0.5)
unreal.EditorAssetLibrary.save_loaded_asset(sky)
for a in EAS.get_all_level_actors():
    if a.get_actor_label() == 'SkyDome':
        a.static_mesh_component.set_material(0, sky)
# the camera of the picture: further back and a little higher, so the ruins stand against a big sky
cz = EAS.spawn_actor_from_class(unreal.HollowCameraZone, V(5500, 0, 400))
for k2, v in (('min_x', -500.0), ('max_x', X_END + 500), ('zoom', 500.0), ('z_offset', 40.0), ('pitch', 0.0), ('blend_time', 0.5)):
    cz.set_editor_property(k2, v)
tag(cz, 'CameraZone_Sands')
# the air of the picture: clear and saturated blue (chapter 2's misty city fog is too thick for the open desert)
for a in EAS.get_all_level_actors():
    if isinstance(a, unreal.ExponentialHeightFog):
        # v4 (analysis 2026-11-28): the picture's depth is blue haze - layers get LIGHTER with distance (rows of the
        # picture brighten toward the horizon, #2A487F -> #455C8D). Thick, low-falloff fog toward that blue
        a.component.set_editor_property('fog_density', 0.015)   # art notes (much higher paints the whole sky the fog colour in this renderer)
        a.component.set_editor_property('fog_height_falloff', 0.2)      # low-lying haze like the picture: thick on the sand, thin up in the sky
        a.component.set_editor_property('fog_max_opacity', 1.0)   # the forward renderer fogs the far sky dome at FULL max opacity (cutoff / Is Sky don't help): capped, and the sky colours below are solved so sky + haze = the picture
        a.component.set_editor_property('fog_cutoff_distance', 55000.0)  # the sky dome, the star plane (66000) and the moon stay clear of the haze
        a.component.set_editor_property('start_distance', 900.0)
        a.component.set_editor_property('fog_inscattering_luminance', unreal.LinearColor(0.053, 0.147, 0.341, 1))   # distance fades into the horizon #416B9E
    if isinstance(a, unreal.PostProcessVolume):
        st = a.settings
        st.set_editor_property('override_color_saturation', True)
        st.set_editor_property('color_saturation', unreal.Vector4(0.8, 0.8, 0.8, 1.0))   # art notes: global saturation 0.8
        # v4 (analysis): chapter 2's copied post had a heavy vignette (0.55) and contrast 1.2 - they darkened the sky's
        # top, the bottom and every dark colour below the values set here. The picture has neither
        st.set_editor_property('override_vignette_intensity', True)
        st.set_editor_property('vignette_intensity', 0.15)
        st.set_editor_property('override_color_contrast', True)
        st.set_editor_property('color_contrast', unreal.Vector4(1.0, 1.0, 1.0, 1.0))
        st.set_editor_property('override_bloom_intensity', True)
        st.set_editor_property('bloom_intensity', 0.2)
        # fixed manual exposure (no eye adaptation pumping the night up and down)
        st.set_editor_property('override_auto_exposure_method', True)
        st.set_editor_property('auto_exposure_method', unreal.AutoExposureMethod.AEM_MANUAL)
        st.set_editor_property('override_auto_exposure_apply_physical_camera_exposure', True)
        st.set_editor_property('auto_exposure_apply_physical_camera_exposure', False)
        st.set_editor_property('override_auto_exposure_bias', True)
        st.set_editor_property('auto_exposure_bias', EXPOSURE)
        a.set_editor_property('settings', st)
# one moon: the only directional light (the chapter 2 front fill competed with it for forward shading)
for a in EAS.get_all_level_actors():
    for c in a.get_components_by_class(unreal.DirectionalLightComponent):
        if a.get_actor_label() == 'MoonLight':
            c.set_editor_property('forward_shading_priority', 1)
            c.set_editor_property('light_color', unreal.Color(r=212, g=231, b=255, a=255))    # #D4E7FF
            c.set_editor_property('light_source_angle', 1.5)
            a.set_actor_rotation(unreal.Rotator(roll=0, pitch=-53, yaw=156), False)   # from the upper right, behind
            c.set_editor_property('intensity', MOON_LUX)
        else:
            c.set_editor_property('intensity', 0.0)
            c.set_visibility(False)
            c.set_editor_property('forward_shading_priority', 0)
            print('DIRECTIONAL LIGHT OFF', a.get_actor_label())
    for c in a.get_components_by_class(unreal.SkyLightComponent):
        c.set_editor_property('intensity', 0.5)     # art notes: sky light 0.5
    if isinstance(a, unreal.HollowKidGlow):             # a soft silver moon rim on the boy
        a.set_editor_property('light_color', unreal.LinearColor(0.72, 0.84, 1.0, 1.0))
        a.set_editor_property('light_intensity', 3.0)
        a.set_editor_property('light_radius', 230.0)
h = EAS.spawn_actor_from_class(unreal.HollowHint, V(700, 0, 300))
h.set_editor_property('trigger_x', 700.0)
h.set_editor_property('message', unreal.Text('The city is behind you now.\nFollow the moon across the sands.'))
h.set_editor_property('show_time', 6.0)
tag(h, 'Hint_Sands')

# ---------------------------------------------------------------- moon halo, mountains, drifting sand, scatter
EAL = unreal.EditorAssetLibrary


def mi_from(name, parent, vecs, scalars):
    pth = DM + name
    if not EAL.does_asset_exist(pth):
        EAL.duplicate_asset(parent, pth)
    m = load(pth)
    for k2, v in vecs.items():
        MELS.set_material_instance_vector_parameter_value(m, k2, unreal.LinearColor(*v, 1))
    for k2, v in scalars.items():
        MELS.set_material_instance_scalar_parameter_value(m, k2, v)
    EAL.save_loaded_asset(m)
    return m


halo = mi_from('MI_DS_MoonHalo', '/Game/Forest/Materials/MI_FO_MoonHalo', {'Color': (0.42, 0.55, 0.8)}, {'Strength': 0.6, 'Ring': 0.0})   # controlled glow
put(PLANE, (MOON_X, -99000, 27500), (420, 420, 1), (0, 0, 90), halo, 'MoonHalo', shadow=False)
# the picture's moon: a pale disc (own MI - chapter 1/2's MI_Glow_Moon stays) with faceted blue-grey crater patches
# (SM_DS_MoonCraters, Tools/blender_desert_moon.py) laid on its face; not so hot that bloom washes them out
moon_mi = mi_from('MI_DS_Moon', '/Game/Forest/Materials/MI_Glow_Moon', {'Color': (0.86, 0.93, 1.0)}, {'Strength': 1.25})
crater2_mi = mi_from('MI_DS_MoonCrater2', '/Game/Forest/Materials/MI_Glow_Moon', {'Color': (0.4, 0.57, 0.9)}, {'Strength': 1.0})
crater_mi = mi_from('MI_DS_MoonCrater', '/Game/Forest/Materials/MI_Glow_Moon', {'Color': (0.22, 0.38, 0.76)}, {'Strength': 1.0})
for a in EAS.get_all_level_actors():
    if a.get_actor_label() == 'At_Moon':
        a.static_mesh_component.set_material(0, moon_mi)
        ml = a.get_actor_location()
        cr = put(KIT + 'SM_DS_MoonCraters', (ml.x, ml.y + 260, ml.z), (68, 68, 68), (0, 0, 0), crater_mi, 'MoonCraters', shadow=False)
        if cr.static_mesh_component.get_num_materials() > 1:
            cr.static_mesh_component.set_material(1, crater2_mi)
for i in range(9):                                   # the far mountain range, low on the horizon behind the dunes
    sc = rng.uniform(5.5, 6.5)
    put(KIT + 'SM_DS_Mountains', (-30000 + i * 15000 + rng.uniform(-2000, 2000), -60000 - rng.uniform(0, 6000), F - 2600),
        (sc, 2.0, rng.uniform(0.75, 1.0)), (0, rng.uniform(-3, 3), 0), None, 'Mountains', shadow=False)
drift = mi_from('MI_DS_SandDrift', '/Game/Ruins/Materials/MI_RU_WaterMist', {'Color': (0.09, 0.15, 0.32)},
                {'HalfH': 70.0, 'FadeDist': 140.0, 'Strength': 0.55})
far_haze = mi_from('MI_DS_HazeFar', '/Game/Ruins/Materials/MI_RU_FogFar', {'Color': (0.053, 0.147, 0.341)},   # the horizon #416B9E
                   {'HalfH': 450.0, 'FadeDist': 200.0, 'Strength': 1.3})
for yy, z, w in ((-700, F + 40, 30), (-1900, F + 60, 45), (-3600, F + 90, 60)):   # thin sand drifting low over the dunes
    x = -1500.0
    while x < X_END + 2000:
        ln = w * 100 * rng.uniform(0.6, 1.0)
        put(PLANE, (x + ln / 2, yy + rng.uniform(-150, 150), z + rng.uniform(-20, 30)), (ln / 100, 1.6, 1), (0, 0, 90), drift, 'SandDrift', shadow=False)
        x += ln + rng.uniform(800, 2500)
for i in range(70):                                  # desert rocks scattered on the sand behind the path
    xx = rng.uniform(-300, X_END)
    if in_gap(xx - 200, xx + 200):
        continue
    sc = rng.uniform(0.4, 1.3)
    put('/Game/Ruins/Kit/SM_LP2_Rock' + rng.choice('ACDE'), (xx, rng.uniform(-1400, -480), F - 25),
        (sc, sc * rng.uniform(0.7, 1.1), sc * rng.uniform(0.5, 0.9)), (0, rng.uniform(0, 360), 0), DM + 'MI_DS_Rock', 'SandRock')
for i in range(120):                                 # dry grass in the sand
    xx = rng.uniform(-300, X_END)
    if in_gap(xx - 100, xx + 100):
        continue
    put(KIT + 'SM_DS_Grass', (xx, rng.uniform(-1500, -450), F - 12), (rng.uniform(0.6, 1.2),) * 3, (0, rng.uniform(0, 360), 0),
        None, 'DryGrass', shadow=False)

# ---------------------------------------------------------------- low ridges just behind the path (v4): the picture's ground rises in
# swells behind him, not a flat plateau
x = -500.0
while x < X_END + 500:
    if not in_gap(x - 900, x + 900):
        put(KIT + 'SM_DS_DuneLow', (x, rng.uniform(-850, -600), F - 15), (rng.uniform(0.8, 1.2), rng.uniform(0.5, 0.7), rng.uniform(0.8, 1.3)),
            (0, rng.choice((0, 180)) + rng.uniform(-15, 15), 0), DM + 'MI_DS_SandBack', 'BackSwell', shadow=False)
    x += rng.uniform(700, 1100)

# ---------------------------------------------------------------- the picture's dark lip in front of the path (v4): the ground
# falls away toward the camera, so the bottom of the frame is a dark navy slope, not more lit path. Top about F+35 at
# y 150-230: below the line from the camera to his feet
x = -600.0
while x < X_END + 600:
    if not in_gap(x - 900, x + 900):
        put(KIT + 'SM_DS_DuneLow', (x, rng.uniform(160, 230), F - 10), (rng.uniform(0.9, 1.3), 0.45, rng.uniform(0.22, 0.3)),
            (0, rng.uniform(-8, 8), 0), DM + 'MI_DS_SandNear', 'FrontLip', shadow=False)
    x += rng.uniform(900, 1400)

# ---------------------------------------------------------------- the picture's frame: big dark rocks and grass in the bottom corners
for i in range(26):
    xx = -200 + i * 1400 + rng.uniform(-300, 300)
    if in_gap(xx - 400, xx + 400):
        continue
    sc = rng.uniform(0.8, 1.2)        # v4 camera is closer (zoom 500): keep them small and off the line to his feet
    put('/Game/Ruins/Kit/SM_LP2_Rock' + rng.choice('ACDE'), (xx + 500, rng.uniform(120, 160), F - 30),
        (sc, sc * 0.8, sc * rng.uniform(0.6, 0.9)), (0, rng.uniform(0, 360), 0), DM + 'MI_DS_Rock', 'FrameRock', shadow=False)
    for k in range(2):
        g = rng.uniform(0.6, 0.9)
        put(KIT + 'SM_DS_Grass', (xx + 500 + rng.uniform(-350, 350), rng.uniform(110, 160), F - 20), (g, g, g * 1.1), (0, rng.uniform(0, 360), 0),
            None, 'FrameGrass', shadow=False)

# ---------------------------------------------------------------- the giant that is still awake, far on a dune
giant = EAS.spawn_actor_from_class(unreal.SkeletalMeshActor, V(7800, -17000, F - 200), unreal.Rotator(pitch=0, yaw=-110, roll=0))
sk = giant.skeletal_mesh_component
skm = load('/Game/LostForest/Characters/GuardianMech/SK_LF_GuardianMech')
if hasattr(sk, 'set_skinned_asset_and_update'):
    sk.set_skinned_asset_and_update(skm)
else:
    sk.set_skeletal_mesh(skm)
sk.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
pd = unreal.SingleAnimationPlayData()
pd.set_editor_property('anim_to_play', load('/Game/LostForest/Characters/GuardianMech/A_GuardianMech_Scan'))
pd.set_editor_property('saved_looping', True)
pd.set_editor_property('saved_playing', True)
pd.set_editor_property('saved_play_rate', 0.6)
sk.set_editor_property('animation_data', pd)
sk.set_collision_profile_name('NoCollision')
giant.set_actor_scale3d(V(10.0, 10.0, 10.0))
tag(giant, 'GiantAwake')
eye = EAS.spawn_actor_from_class(unreal.PointLight, V(7800, -16000, F + 3000))
eye.point_light_component.set_editor_property('intensity', 900.0)
eye.point_light_component.set_editor_property('attenuation_radius', 2600.0)
eye.point_light_component.set_editor_property('light_color', unreal.Color(255, 40, 30))
eye.point_light_component.set_editor_property('cast_shadows', False)
tag(eye, 'GiantEyeLight')

# ---------------------------------------------------------------- haze between the layers, wind, the opening's end
haze = far_haze
for yy, z, w, hgt in ((-3000, F + 120, 60, 7), (-4800, F + 200, 80, 10), (-7500, F + 280, 110, 14), (-12000, F + 350, 160, 18)):   # v4: the picture's low blue haze between the layers
    for k in range(int(40000 / (w * 95)) + 1):
        g = put(PLANE, (-2000 + k * w * 100 * 0.95 + w * 50, yy, z + hgt * 50 - 200), (w, hgt, 1), (0, 0, 90), haze, 'SandHaze', shadow=False)
amb = EAS.spawn_actor_from_class(unreal.AmbientSound, V(17000, 0, 400))
c = amb.get_component_by_class(unreal.AudioComponent)
c.set_sound(load('/Game/Audio/S_Wind'))
c.set_editor_property('volume_multiplier', 0.45)
c.set_editor_property('pitch_multiplier', 0.8)
tag(amb, 'Amb_DesertWind')
for xx in (200, 5000):
    cp = EAS.spawn_actor_from_class(unreal.HollowCheckpoint, V(xx, 0, F + 100))
    tag(cp, 'Checkpoint_%d' % xx)
end = EAS.spawn_actor_from_class(unreal.HollowDemoEnd, V(34700, 0, 300))
for k, v in (('trigger_x', 34700.0), ('walk_out_time', 5.0), ('camera_max_x', 37000.0), ('end_zoom', 1900.0),
             ('end_z_offset', 120.0)):
    end.set_editor_property(k, v)
end.set_editor_property('chapter_done_text', unreal.Text('End of chapter three.'))
tag(end, 'DemoEnd')
for a in EAS.get_all_level_actors():
    if isinstance(a, unreal.PlayerStart):
        a.set_actor_location(V(200, 0, F + 100), False, False)
print('CH3 DESERT', len([a for a in EAS.get_all_level_actors() if TAG in [str(t) for t in a.tags]]), 'actors',
      'saved', LES.save_current_level())

# ---------------------------------------------------------------- 2026-11-28 day layers (user's art notes): giant machines,
# megastructure rings, mesas, dust. Layer 1 sky + rings, 2 giant walkers, 3 dunes + mesas, 4 the path, 5 foreground.
import random as _r
mr = _r.Random(2811)
for xx, yy, sc in ((1500, -12500, 3.8), (17000, -15500, 4.4), (33500, -13500, 4.0),
                   (9000, -24000, 5.0), (30000, -25000, 5.2)):   # 60-85 m tall, far behind the path (layer 2)
    wk = EAS.spawn_actor_from_class(unreal.HollowWalker, V(xx + mr.uniform(-800, 800), yy, F - 120),
                                    unreal.Rotator(pitch=0, yaw=180 + mr.uniform(-35, 35), roll=0))
    wk.set_actor_scale3d(V(sc, sc, sc))                 # alive: body breathes and turns, legs lift in turn (C++)
    for c in wk.get_components_by_class(unreal.StaticMeshComponent):
        c.set_static_mesh(load(KIT + ('SM_DS_WalkerBody' if c.get_name() == 'Body' else 'SM_DS_WalkerLeg')))
    wk.set_editor_property('step_period', mr.uniform(11.0, 17.0))
    wk.set_editor_property('hum_sound', load('/Game/Audio/S_WalkerHum'))          # Tools/make_walker_sounds.py
    wk.set_editor_property('creak_sounds', [load('/Game/Audio/S_WalkerCreak1'), load('/Game/Audio/S_WalkerCreak2')])
    wk.set_editor_property('glow_period', mr.uniform(2.8, 4.5))                   # the cyan lights pulse slowly
    tag(wk, 'GiantWalker')
    for j in range(6):                                   # dust kicked up round its feet (v2: thicker)
        ds = mr.uniform(2.0, 3.4)
        put(KIT + 'SM_DS_Dust', (xx + mr.uniform(-3500, 3500), yy + 1500 + mr.uniform(-500, 500), F - 60), (ds * 2.2, ds * 2, ds * mr.uniform(1.4, 2.0)),
            (0, mr.uniform(0, 360), 0), None, 'DustCloud', shadow=False)
    for j in range(3):                                   # v3: billows in front of it, just over the dunes
        ds = mr.uniform(4.5, 6.0)
        put(KIT + 'SM_DS_Dust', (xx + mr.uniform(-5000, 5000), yy + 4500 + mr.uniform(-800, 800), F - 100), (ds * 1.4, ds, ds * mr.uniform(0.95, 1.2)),
            (0, mr.uniform(0, 360), 0), None, 'DustCloud', shadow=False)
for xx, pitch, sc in ((-4000, 18, 5.5), (17000, -22, 6.5), (36000, 12, 5.0)):   # vast broken rings far away
    put(KIT + 'SM_DS_Ring', (xx, -42000, F - 600), (sc, sc, sc), (pitch, mr.uniform(-10, 10), 0), None, 'MegaRing', shadow=False)
for yy, n, s0, s1 in ((-22000, 9, 3.0, 4.2), (-34000, 8, 5.0, 7.0)):         # two layers of desert mesas
    for i in range(n):
        sc = mr.uniform(s0, s1)
        put(KIT + 'SM_DS_Mesa', (-12000 + i * 60000 / n + mr.uniform(-2500, 2500), yy + mr.uniform(-2000, 2000), F - 300),
            (sc, sc, sc * mr.uniform(0.7, 1.1)), (0, mr.uniform(-15, 15), 0), None, 'Mesa', shadow=False)
xx = -500.0
while xx < X_END + 2000:                                # a thin dust band drifting low behind the path
    if not in_gap(xx - 600, xx + 600):
        ds = mr.uniform(0.8, 1.6)
        put(KIT + 'SM_DS_Dust', (xx, mr.uniform(-2600, -2000), F - 40), (ds * 1.4, ds, ds * 0.6), (0, mr.uniform(0, 360), 0),
            None, 'DustCloud', shadow=False)
    xx += mr.uniform(2500, 4500)
# next ideas (2026-11-28): soft dust haze, a pale band at the horizon, wrecked machine parts, floating cage robots
dust_haze = mi_from('MI_DS_DustHaze', '/Game/Ruins/Materials/MI_RU_FogFar', {'Color': (0.83, 0.6, 0.35)},
                    {'HalfH': 1200.0, 'FadeDist': 300.0, 'Strength': 0.9})
for yy, z, w, hgt in ((-11000, F + 1000, 120, 26), (-7500, F + 500, 100, 12), (-3600, F + 250, 60, 8)):   # v3: thicker dust rising round the machines' feet
    for kk in range(int(42000 / (w * 95)) + 1):
        put(PLANE, (-3000 + kk * w * 100 * 0.95 + w * 50, yy, z), (w, hgt, 1), (0, 0, 90), dust_haze, 'DustHaze', shadow=False)
hz = mi_from('MI_DS_HazeHorizon', '/Game/Ruins/Materials/MI_RU_FogFar', {'Color': (0.5, 0.7, 0.62)},     # #C4D9C3-ish, only low
             {'HalfH': 1500.0, 'FadeDist': 400.0, 'Strength': 0.8})
for kk in range(5):
    put(PLANE, (-20000 + kk * 19000, -38000, F + 1200), (200, 40, 1), (0, 0, 90), hz, 'HorizonGlow', shadow=False)
for i in range(16):                                    # wrecked machine parts half buried behind the path
    xx = 600 + i * (X_END - 1200) / 16 + mr.uniform(-600, 600)
    if in_gap(xx - 500, xx + 500):
        continue
    kind = mr.choice(('WreckLeg', 'WreckShell', 'WreckShell'))      # no flat panels: they poked out of the dune faces and looked afloat
    sc = {'WreckLeg': mr.uniform(0.22, 0.3), 'WreckShell': mr.uniform(0.45, 0.7), 'WreckPanel': mr.uniform(0.5, 0.8)}[kind]
    put(KIT + 'SM_DS_' + kind, (xx, mr.uniform(-1200, -650), F - 35), (sc, sc, sc), (mr.uniform(-6, 6), mr.uniform(0, 360), mr.uniform(-6, 6)),
        None, 'Wreck' + kind[5:], shadow=False)
for xx, yy, zz, sc in ((2600, -4200, 1600, 1.4), (21000, -4800, 1900, 1.5), (30500, -3900, 1500, 1.25)):   # floating cage robots
    fl = EAS.spawn_actor_from_class(unreal.HollowFloater, V(xx, yy, zz), unreal.Rotator(pitch=0, yaw=180 + mr.uniform(-25, 25), roll=0))
    fl.mesh.set_static_mesh(load(KIT + 'SM_DS_Drone'))
    fl.set_actor_scale3d(V(sc, sc, sc))
    fl.set_editor_property('bob_height', 90.0 * sc)
    fl.set_editor_property('drift_x', 500.0 * sc)
    tag(fl, 'FloatingRobot')
# moving dust (2026-11-28): every DustCloud puff becomes an AHollowFloater that drifts with the wind and swells
wr = _r.Random(77)
for a in [a for a in EAS.get_all_level_actors() if a.get_actor_label() == 'DustCloud']:
    sc = a.get_actor_scale3d()
    fl = EAS.spawn_actor_from_class(unreal.HollowFloater, a.get_actor_location(), a.get_actor_rotation())
    fl.mesh.set_static_mesh(load(KIT + 'SM_DS_Dust'))
    fl.set_actor_scale3d(sc)
    for kk, v in (('bob_height', 15.0 * sc.z), ('bob_period', wr.uniform(6, 10)), ('drift_x', wr.uniform(180, 320) * sc.x),
                  ('drift_period', wr.uniform(22, 38)), ('sway', wr.uniform(6, 14)), ('swell', wr.uniform(0.07, 0.12)),
                  ('swell_period', wr.uniform(7, 12)), ('glow_max', 0.0)):
        fl.set_editor_property(kk, v)
    tag(fl, 'DustCloud')
    EAS.destroy_actor(a)
exec(open(r'C:/vinoji/Unreal/Hollowlight/Tools/ch3_sandstream.py', encoding='utf-8').read())   # blowing sand near the path
# replace half of the old stone arches with the machines (the desert should not read as the Sunken Ruins chapter)
arches = sorted([a for a in EAS.get_all_level_actors() if a.get_actor_label().startswith('RuinArchBig')],
                key=lambda a: a.get_actor_location().x)
for i, a in enumerate(arches):
    if i % 2:
        EAS.destroy_actor(a)
LES.save_current_level()

# 2026-11-28: chapter 3 is a DAY scene now (user's picture Docs/LookRef/ch3_ref_day.webp). Delete this line for the night look.
exec(open(r'C:/vinoji/Unreal/Hollowlight/Tools/ch3_day.py', encoding='utf-8').read())
