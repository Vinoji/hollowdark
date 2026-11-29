"""Chapter 3 'The Silent Sands': the puzzles and robots, after the opening walk (Tools/ch3_desert.py builds the sand,
the ruins and the floor; run that first). Rerunnable: removes what it placed before (tag Ch3Puzzles).

  A  11500-17000  THE SENTRIES   two robot sentries (SecurityBot, Enforcer: AHollowHunter) patrol the ruins; hide in
                                 the dark of a wrecked hull / a fallen pillar (AHollowHideSpot) while one walks past
  B  17000-22500  THE WATCHTOWER two searchlights on a robot watchtower sweep the sand (AHollowSearchlight); wait
                                 behind the broken walls (they block the light's view) until the beam passes, then run
  C  22500-27500  THE SEALED GATE push the crate (AHollowPushBox) to the ledge, climb, pull the lever (AHollowGateLever)
                                 and get through the gate before it slams down
  D  27500-35500  THE CHASE      the spider robots (Walkers) burst out of the sand (AHollowChase); run, jump the rubble,
                                 cross the old stone bridge over the sinkhole as it falls apart behind you
Floor top F = 140, he walks at y 0, the camera looks from +y."""
import unreal

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert W.get_name() == 'Lvl_Desert03', 'open Lvl_Desert03 first'
exec(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + 'Tools/lf_enemies.' + 'py').read())
TAG = 'Ch3Puzzles'
F = 140.0
GAP0, GAP1 = 32600.0, 33600.0                   # must match Tools/ch3_desert.py
V = unreal.Vector
KIT = '/Game/Desert/Kit/'
DM = '/Game/Desert/Materials/'
LF = '/Game/LostForest/Meshes/'
FM = '/Game/Forest/Meshes/'
AUD = '/Game/Audio/'
RUIN = DM + 'MI_DS_Ruin'


def load(p): return unreal.load_asset(p)


for a in EAS.get_all_level_actors():
    if TAG in [str(t) for t in a.tags]:
        EAS.destroy_actor(a)


def tag(a, label, folder='Ch3Puzzles'):
    a.set_actor_label(label)
    a.tags = list(a.tags) + [unreal.Name(TAG)]
    a.set_folder_path(folder)
    return a


def put(mesh, loc, scale=(1, 1, 1), rot=(0, 0, 0), mat=None, label=None, collide=False, shadow=True):
    a = EAS.spawn_actor_from_object(load(mesh), V(*loc), unreal.Rotator(pitch=rot[0], yaw=rot[1], roll=rot[2]))
    a.set_actor_scale3d(V(*scale))
    c = a.static_mesh_component
    if mat:
        for i in range(c.get_num_materials()):
            c.set_material(i, load(mat))
    if not collide:
        c.set_collision_profile_name('NoCollision')
    c.set_editor_property('cast_shadow', shadow)
    return tag(a, label or mesh.split('/')[-1])


CUBE = '/Engine/BasicShapes/Cube'


def block(label, x0, x1, y0, y1, z0, z1, mat=None, collide=True):
    """a box: hidden collision when mat is None, else a visible stone block"""
    a = put(CUBE, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), ((x1 - x0) / 100, (y1 - y0) / 100, (z1 - z0) / 100),
            (0, 0, 0), mat, label, collide, shadow=mat is not None)
    if mat is None:
        a.set_actor_hidden_in_game(True)
    return a


def sight_only(a):
    """blocks only sight (Visibility traces: searchlights, sentries), never the boy"""
    c = a.static_mesh_component
    c.set_collision_enabled(unreal.CollisionEnabled.QUERY_ONLY)
    c.set_collision_response_to_all_channels(unreal.CollisionResponseType.ECR_IGNORE)
    c.set_collision_response_to_channel(unreal.CollisionChannel.ECC_VISIBILITY, unreal.CollisionResponseType.ECR_BLOCK)
    return a


def hint(x, text, show=6.0):
    h = tag(EAS.spawn_actor_from_class(unreal.HollowHint, V(x, 0, 300)), 'Hint_%d' % x)
    h.set_editor_property('trigger_x', float(x))
    h.set_editor_property('message', unreal.Text(text))
    h.set_editor_property('show_time', show)
    return h


def checkpoint(x):
    return tag(EAS.spawn_actor_from_class(unreal.HollowCheckpoint, V(x, 0, F + 100)), 'Checkpoint_%d' % x)


# ================================================================ A. THE SENTRIES (11500 - 17000)
def sentry(kind, x, pmin, pmax, cmin, cmax, respawn, label, **props):
    h = tag(EAS.spawn_actor_from_class(unreal.HollowHunter, V(x, 0, F + 110), unreal.Rotator(pitch=0, yaw=180, roll=0)), label)
    for k, v in (('patrol_min_x', pmin), ('patrol_max_x', pmax), ('chase_min_x', cmin), ('chase_max_x', cmax)):
        h.set_editor_property(k, float(v))
    base = dict(view_distance=850.0, hear_walk=550.0, hear_run=950.0, patrol_speed=120.0, search_speed=200.0,
                chase_speed=340.0,          # slower than his run (500): a spotted child who runs back to cover gets away
                suspicion_rise=1.4, catch_distance=95.0, pause_time=2.2,
                spot_sound=load(AUD + 'S_Spotted'), step_sounds=[load(AUD + 'S_LandStep')], step_pitch=0.75,
                respawn_location=V(respawn, 0, F + 100))
    base.update(props)
    for k, v in base.items():
        h.set_editor_property(k, v)
    robotize(h, kind)
    for c in h.get_components_by_class(unreal.PointLightComponent):
        if isinstance(c, unreal.SpotLightComponent):        # the eye beam shows where it looks
            c.set_intensity(180000.0)
            c.set_editor_property('outer_cone_angle', 14.0)
            c.set_editor_property('inner_cone_angle', 5.0)
            c.set_editor_property('volumetric_scattering_intensity', 10.0)
            c.set_editor_property('attenuation_radius', 1000.0)
        else:
            c.set_intensity(30.0)
    return h


def hide_spot(x, half, label):
    s = tag(EAS.spawn_actor_from_class(unreal.HollowHideSpot, V(x, 0, F + 60)), label)
    s.set_editor_property('half_width', float(half))
    return s


checkpoint(11600)
hint(11800, "Sentry robots guard the ruins.\nSneak - and hide in the dark of a wreck when one comes your way.", 7.0)
sentry('SecurityBot', 13900, 12600, 14500, 11900, 15000, 11700, 'Sentry_A')
# hiding place 1: a wrecked robot hull lying on its side across the back of the path, a bent plate in front
hide_spot(13250, 110, 'HideSpot_Hull')
put(LF + 'SM_LF_Bot_Torso', (13250, -170, F - 30), (2.6, 2.6, 2.6), (0, 100, 75), None, 'Hide_Hull')
put(LF + 'SM_LF_Bot_Pelvis', (13130, 160, F - 20), (1.7, 1.7, 1.7), (10, 30, 80), None, 'Hide_HullPlate', shadow=False)
put('/Game/Ruins/Kit/SM_LP2_RockD', (13400, 200, F - 25), (0.7, 0.6, 0.45), (0, 40, 0), DM + 'MI_DS_Rock', 'Hide_Rock')
checkpoint(14700)
sentry('Enforcer', 16200, 15300, 16900, 14800, 17300, 14700, 'Sentry_B', pause_time=1.6)
# hiding place 2: a fallen pillar drum and its broken top, the boy crouches in the gap between them
hide_spot(15800, 100, 'HideSpot_Pillar')
put(KIT + 'SM_DS_Pillar', (15800, -230, F - 20), (1.1, 1.1, 0.55), (0, 20, 0), RUIN, 'Hide_PillarStump')
put(KIT + 'SM_DS_Pillar', (15650, 170, F + 10), (0.6, 0.6, 0.42), (90, 70, 0), RUIN, 'Hide_PillarFallen', shadow=False)
hint(15000, "Hide, and wait for it to turn its back.", 4.0)

# ================================================================ B. THE WATCHTOWER (17000 - 22500)
checkpoint(17300)
hint(17500, "A robot watchtower sweeps the sand with its lights.\nWait behind the broken walls until the beam has passed - then run.", 7.0)
put(FM + 'SM_LP_Watchtower', (19700, -3300, F - 200), (1.35, 1.35, 1.35), (0, 12, 0), RUIN, 'Watchtower')
for loc in ((19300, -3950, F + 880), (20200, -3700, F + 2150)):
    put(FM + 'SM_LP_RedLamp', loc, (1.4, 1.4, 1.4), (0, 0, 0), None, 'TowerRedLamp', shadow=False)
for x, phase, period in ((19200, 0.0, 6.5), (20200, 0.5, 8.0)):
    sl = tag(EAS.spawn_actor_from_class(unreal.HollowSearchlight, V(x, -3800, F + 700)), 'Searchlight')
    lamp = sl.get_component_by_class(unreal.StaticMeshComponent)
    lamp.set_static_mesh(load(FM + 'SM_LP_Searchlight'))
    lamp.set_relative_scale3d(V(1.5, 1.5, 1.5))
    for k, v in (('sweep_min_x', 17900.0), ('sweep_max_x', 21900.0), ('sweep_phase', phase), ('sweep_period', period),
                 ('aim_y', 0.0), ('aim_z', F), ('respawn_location', V(17300, 0, F + 100)),
                 ('alarm_sound', load(AUD + 'S_Siren')), ('alarm_lamp_boost', 45.0), ('detect_angle', 4.5)):
        sl.set_editor_property(k, v)
# the broken walls behind the path: stand at one and the tower can't see you
for i, x in enumerate((18300, 19350, 20450, 21450)):
    put(KIT + 'SM_DS_Pillar', (x, -260, F - 30), (1.15, 0.75, 0.5), (0, 0, 0), RUIN, 'CoverWall')
    sight_only(block('CoverWallSight_%d' % i, x - 115, x + 115, -330, -140, F - 20, F + 290))
checkpoint(22000)

# ================================================================ C. THE SEALED GATE (22500 - 27500)
LEDGE0, LEDGE1, LTOP = 24600.0, 25300.0, F + 215.0
GX = 26600.0
hint(23000, "A sealed robot gate - its lever is up on the ledge.\nHold F by the crate and push it to the ledge, then climb.", 7.0)
block('Gate_Ledge', LEDGE0, LEDGE1, -460, 250, -200, LTOP)          # hidden: the faceted rocks below are the look
for i, (dx, sy, sz, yaw) in enumerate(((120, 3.4, 1.0, 90), (360, 3.6, 1.05, 80), (590, 3.3, 0.98, 100))):
    put('/Game/Ruins/Kit/SM_LP2_RockB', (LEDGE0 + dx, -100, F - 25), (2.2, sy, (LTOP - F + 30) / 60.0 * sz), (0, yaw, 0),
        DM + 'MI_DS_Rock', 'Gate_LedgeRock')
HALF = 45.0
crate = tag(EAS.spawn_actor_from_class(unreal.HollowPushBox, V(23700, 0, F + HALF)), 'GateCrate')
crate.set_editor_property('half_size', HALF)
crate.set_editor_property('min_x', 23200.0)
crate.set_editor_property('max_x', LEDGE0 - HALF - 2)
gl = tag(EAS.spawn_actor_from_class(unreal.HollowGateLever, V(25150, -170, LTOP)), 'Ch3GateLever')
for k, v in (('gate_at', V(GX, -100, F)), ('gate_half', V(25, 360, 230)), ('gate_mesh_yaw', 90.0),
             ('gate_mesh_scale', V(2.95, 1.0, 1.65)), ('raise_height', 430.0), ('raise_time', 1.0), ('open_time', 4.0),
             ('lower_time', 2.5), ('use_range', 150.0)):
    gl.set_editor_property(k, v)
gm = gl.get_editor_property('gate_mesh')
for k in range(gm.get_num_materials()):
    gm.set_material(k, load(DM + 'MI_DS_Gate'))
gl.get_editor_property('handle_mesh').set_material(0, load(DM + 'MI_DS_Wood'))
hint(25000, "Pull the lever (F) - then run before the gate falls.", 5.0)
# the gateway: two dark stone towers with red robot eyes, a lintel over the path
put(KIT + 'SM_DS_Pillar', (GX, -560, F - 30), (1.3, 1.3, 1.25), (0, 0, 0), RUIN, 'GateTower')
put(KIT + 'SM_DS_Pillar', (GX, 330, F - 30), (0.55, 0.45, 1.25), (0, 0, 0), RUIN, 'GateTowerFront', shadow=False)
block('GateLintel', GX - 90, GX + 90, -620, 360, F + 480, F + 580, RUIN, collide=False)
for y in (-470, 300):
    put(FM + 'SM_LP_RedLamp', (GX + 70, y, F + 430), (1.2, 1.2, 1.2), (0, 0, 0), None, 'GateEye', shadow=False)
checkpoint(26900)

# ================================================================ D. THE CHASE (27500 - 35500)
checkpoint(27700)
hint(28000, "The sand is shaking...", 3.0)
c = tag(EAS.spawn_actor_from_class(unreal.HollowChase, V(28600, 0, F)), 'Chase')
WR = '/Game/LostForest/Characters/Walker/'
skm = load(WR + 'SK_LF_Walker')
body = load('/Game/Kid/Materials/MI_Kid_Body')
glow = load('/Game/Forest/Materials/MI_Glow_Search')
for nme in ('hound_a', 'hound_b'):
    m = c.get_editor_property(nme)
    m.set_skinned_asset_and_update(skm) if hasattr(m, 'set_skinned_asset_and_update') else m.set_skeletal_mesh(skm)
    m.set_relative_scale3d(V(0.85, 0.85, 0.85))
    for i, sn in enumerate(m.get_material_slot_names()):
        m.set_material(i, glow if str(sn).startswith('Glow') else body)
for k, v in (('run_anim', load(WR + 'A_Walker_Chase')), ('bite_anim', load(WR + 'A_Walker_Investigate')),
             ('snarl_anim', load(WR + 'A_Walker_Scan')), ('run_anim_speed', 300.0),
             ('bark_sounds', [load(AUD + 'S_Spotted'), load(AUD + 'S_Hum')]), ('bite_sound', load(AUD + 'S_Caught')),
             ('crack_sound', load(AUD + 'S_LandThud')), ('fall_sound', load(AUD + 'S_Scrape')),
             ('trigger_x', 28600.0), ('path_min_x', 27600.0), ('start_gap', 800.0), ('ease_gap', 350.0),
             ('bridge_min_x', GAP0), ('bridge_max_x', GAP1), ('bridge_top_z', F), ('plank_count', 11),
             ('plank_mesh', load(CUBE)), ('plank_material', load(RUIN)), ('plank_depth', 240.0), ('plank_thickness', 30.0),
             ('fallback', V(27700, 0, F + 100))):
    c.set_editor_property(k, v)
hint(28650, "RUN!", 2.5)
# rubble to jump on the run
for i, rx in enumerate((30100.0, 31400.0)):
    block('Chase_Rubble%d' % i, rx - 60, rx + 60, -460, 250, F - 40, F + 70)
    put('/Game/Ruins/Kit/SM_LP2_RockB', (rx, -90, F - 20), (1.0, 3.2, 1.1), (0, 90, 0), RUIN, 'Chase_RubbleRock')
# the sinkhole under the old bridge: dark sand walls, a deep dark floor, the bridge piers, a fall catches him
for x0, x1 in ((GAP0 - 30, GAP0), (GAP1, GAP1 + 30)):
    block('Pit_Wall', x0, x1, -1600, 600, -900, F - 2, DM + 'MI_DS_SandNear')
block('Pit_Floor', GAP0 - 30, GAP1 + 30, -1600, 600, -960, -900, DM + 'MI_DS_SandNear', collide=False)
block('Pit_Back', GAP0 - 30, GAP1 + 30, -1640, -1600, -900, F - 12, DM + 'MI_DS_SandNear', collide=False)
for x in (GAP0 - 60, GAP1 + 60):
    put(KIT + 'SM_DS_Pillar', (x, -420, -700), (0.8, 0.8, 1.45), (0, 0, 0), RUIN, 'BridgePier')
fz = tag(EAS.spawn_actor_from_class(unreal.HollowFallZone, V((GAP0 + GAP1) / 2, 0, -500)), 'Pit_FallZone')
box = fz.get_component_by_class(unreal.BoxComponent)
box.set_box_extent(V((GAP1 - GAP0) / 2 + 100, 900, 250))
fz.set_editor_property('fallback', V(27700, 0, F + 100))
checkpoint(34000)

exec(open(r'C:/vinoji/Unreal/Hollowlight/Tools/ch3_groundfit.py', encoding='utf-8').read())   # visible rocks reach the box tops
print('CH3 PUZZLES', len([a for a in EAS.get_all_level_actors() if TAG in [str(t) for t in a.tags]]), 'actors',
      'saved', LES.save_current_level())
