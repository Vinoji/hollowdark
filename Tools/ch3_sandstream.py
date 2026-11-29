"""Chapter 3 blowing sand (2026-11-28): thin streams of sand racing along the ground near the path, coming and going
in gusts. M_DS_SandStream = translucent unlit; world-space streaks (stretched noise, two layers panning fast along +X),
thick at the bottom, soft ends, faded near the camera, gusts by a slow sine over time and X.
Exec'd by Tools/ch3_desert.py (needs its put / F / X_END / in_gap / KIT); also builds the material."""
import random
import unreal

_A = unreal.EditorAssetLibrary
_M = unreal.MaterialEditingLibrary
_T = unreal.AssetToolsHelpers.get_asset_tools()
_PATH = '/Game/Desert/Materials/M_DS_SandStream'
_NOISE = unreal.load_asset('/Game/Forest/Textures/T_MistNoise')


def _n(m, cls, x, y, **props):
    e = _M.create_material_expression(m, getattr(unreal, 'MaterialExpression' + cls), x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


def _l(a, b, pin='', out=''):
    _M.connect_material_expressions(a, out, b, pin)


def _op(m, cls, a, b, x, y):
    e = _n(m, cls, x, y)
    _l(a, e, 'A')
    _l(b, e, 'B')
    return e


def _c(m, v, x, y):
    return _n(m, 'Constant', x, y, r=v)


def _layer(m, xz, sx, sz, speed, y):
    d = _op(m, 'Divide', xz, _n(m, 'Constant2Vector', -1700, y + 80, r=sx, g=sz), -1500, y)
    tm = _n(m, 'Time', -1700, y + 160)
    sp = _n(m, 'Constant2Vector', -1700, y + 240, r=speed, g=0.0)
    uv = _op(m, 'Add', d, _op(m, 'Multiply', tm, sp, -1500, y + 180), -1300, y)
    t = _n(m, 'TextureSample', -1100, y, texture=_NOISE, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE)
    _l(uv, t, 'UVs')
    return t


m = unreal.load_asset(_PATH) if _A.does_asset_exist(_PATH) else None
if m:
    _M.delete_all_material_expressions(m)
else:
    m = _T.create_asset('M_DS_SandStream', '/Game/Desert/Materials', unreal.Material, unreal.MaterialFactoryNew())
m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
m.set_editor_property('two_sided', True)
wp = _n(m, 'WorldPosition', -1900, 300)
xz = _n(m, 'ComponentMask', -1750, 300, r=True, g=False, b=True, a=False)
_l(wp, xz)
ta = _layer(m, xz, 700.0, 45.0, -0.55, 0)          # long streaks (UV moves -X = pattern runs +X)
tb = _layer(m, xz, 260.0, 20.0, -1.4, 400)         # faster fine wisps
streak = _op(m, 'Multiply', ta, tb, -850, 200)
pw = _n(m, 'Power', -700, 200)
_l(streak, pw, 'Base')
_l(_c(m, 1.0, -850, 300), pw, 'Exp')
streak = _op(m, 'Multiply', pw, _c(m, 2.8, -700, 300), -550, 200)
# gusts: 0.15 .. 1 by a slow sine of time and world X, so the wind comes in waves along the path
wx = _n(m, 'ComponentMask', -1750, 800, r=True, g=False, b=False, a=False)
_l(wp, wx)
gp = _op(m, 'Add', _op(m, 'Multiply', _n(m, 'Time', -1600, 900), _c(m, 0.35, -1600, 980), -1450, 900),
         _op(m, 'Divide', wx, _c(m, 2600.0, -1600, 820), -1450, 800), -1300, 850)
gs = _n(m, 'Sine', -1150, 850, period=1.0)
_l(gp, gs)
gust = _op(m, 'Add', _op(m, 'Multiply', gs, _c(m, 0.425, -1150, 950), -1000, 850), _c(m, 0.575, -1000, 950), -850, 850)
# card shape: thick at the bottom, fading up; soft ends
tc = _n(m, 'TextureCoordinate', -1500, 1200)
u = _n(m, 'ComponentMask', -1350, 1150, r=True, g=False, b=False, a=False)
_l(tc, u)
v = _n(m, 'ComponentMask', -1350, 1300, r=False, g=True, b=False, a=False)
_l(tc, v)
su = _n(m, 'Sine', -1200, 1150, period=2.0)
_l(u, su)
vb = _n(m, 'Power', -1200, 1300)
_l(v, vb, 'Base')
_l(_c(m, 2.0, -1350, 1380), vb, 'Exp')
shape = _op(m, 'Multiply', su, vb, -1050, 1200)
pd = _n(m, 'PixelDepth', -1200, 1500)
near = _n(m, 'Saturate', -900, 1500)
_l(_op(m, 'Multiply', _op(m, 'Add', pd, _c(m, -150.0, -1200, 1580), -1050, 1500), _c(m, 1.0 / 300.0, -1050, 1580), -950, 1500), near)
import builtins
op = _op(m, 'Multiply', streak, gust, -400, 400)
if getattr(builtins, 'HL_STREAM_DEBUG', False):     # test: solid cards, to see where they are
    op = _c(m, 1.0, -400, 400)
op = _op(m, 'Multiply', op, shape, -300, 600)
op = _op(m, 'Multiply', op, near, -200, 700)
op = _op(m, 'Multiply', op, _n(m, 'ScalarParameter', -350, 850, parameter_name='Opacity', default_value=0.7), -100, 750)
sat = _n(m, 'Saturate', 50, 750)
_l(op, sat)
_M.connect_material_property(sat, '', unreal.MaterialProperty.MP_OPACITY)
col = _n(m, 'VectorParameter', -350, 0, parameter_name='Color', default_value=unreal.LinearColor(1.3, 1.08, 0.8, 1))   # paler than the sand, so it reads
_M.connect_material_property(col, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
_M.recompile_material(m)
_A.save_loaded_asset(m)

# ---------------------------------------------------------------- the streams: long low cards near the path
sr = random.Random(505)
n_streams = 0
for yy, h0, h1, base in ((-70, 70, 110, -25), (-250, 100, 160, 15), (-700, 120, 200, 60), (-1500, 150, 250, 150)):   # back rows sit higher: the sand rises
    xx = -800.0
    while xx < X_END + 1500:
        ln = sr.uniform(1800, 3600)
        if not in_gap(xx, xx + ln) or yy < -600:          # front rows skip the pits; the back rows run on
            hgt = sr.uniform(h0, h1)
            put(PLANE, (xx + ln / 2, yy + sr.uniform(-60, 60), F + base + hgt / 2), (ln / 100, hgt / 100, 1), (0, 0, 90),
                _PATH, 'SandStream', shadow=False)
            n_streams += 1
        xx += ln + sr.uniform(400, 2200)
print('SAND STREAMS', n_streams)

# wind gusts you can hear, in step with the streams (AHollowWindGusts, sound from Tools/make_wind_gust.py)
wg = EAS.spawn_actor_from_class(unreal.HollowWindGusts, V(17000, 0, 400))
wg.set_editor_property('sound', load('/Game/Audio/S_WindGust'))
tag(wg, 'WindGusts')
for a in EAS.get_all_level_actors():                    # the steady desert wind a bit lower under the gusts
    if a.get_actor_label() == 'Amb_DesertWind':
        a.get_component_by_class(unreal.AudioComponent).set_editor_property('volume_multiplier', 0.3)

exec(open(r'C:/vinoji/Unreal/Hollowlight/Tools/ch3_grasswind.py', encoding='utf-8').read())   # grass bends in the same gusts
exec(open(r'C:/vinoji/Unreal/Hollowlight/Tools/ch3_bannerwind.py', encoding='utf-8').read())   # banners flap in the same gusts
