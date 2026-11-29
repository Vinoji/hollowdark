"""Chapter 3 grass in the wind (2026-11-28): M_DS_GrassFacet = the M_LPFacet look (unlit, per-face baked light bands,
see Tools/forest_lowpoly.py build_facet) plus a World Position Offset that bends the blades along +X with the SAME gust
as the blowing sand / wind sound / scarf: gust = 0.575 + 0.425 * sin(2pi * (0.35 t + X / 2600)). Roots stay put
(bend = height above the actor origin ^1.6), tips also flutter. MI_DS_Grass is re-parented to it.
Exec'd at the end of Tools/ch3_sandstream.py (so after Tools/ch3_import.py, which parents every MI to M_LPFacet)."""
import unreal

_M = unreal.MaterialEditingLibrary
_A = unreal.EditorAssetLibrary
_T = unreal.AssetToolsHelpers.get_asset_tools()
_E = unreal.MaterialProperty
_PATH = '/Game/Desert/Materials/M_DS_GrassFacet'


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


def _sp(m, name, v, x, y):
    return _n(m, 'ScalarParameter', x, y, parameter_name=name, default_value=v)


def _vp(m, name, c, x, y):
    return _n(m, 'VectorParameter', x, y, parameter_name=name, default_value=unreal.LinearColor(*c, 1))


def _mask(m, src, r, g, b, x, y):
    e = _n(m, 'ComponentMask', x, y, r=r, g=g, b=b, a=False)
    _l(src, e)
    return e


m = unreal.load_asset(_PATH) if _A.does_asset_exist(_PATH) else None
if m:
    _M.delete_all_material_expressions(m)
else:
    m = _T.create_asset('M_DS_GrassFacet', '/Game/Desert/Materials', unreal.Material, unreal.MaterialFactoryNew())
m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
m.set_editor_property('two_sided', True)
# ---- the facet look (same graph as M_LPFacet)
vc = _n(m, 'VertexColor', -2200, 0)
r, g, b = _mask(m, vc, True, False, False, -2000, -100), _mask(m, vc, False, True, False, -2000, 0), _mask(m, vc, False, False, True, -2000, 100)
lt = _n(m, 'LinearInterpolate', -1800, -50)
_l(r, lt, 'A'); _l(g, lt, 'B'); _l(_sp(m, 'UpMix', 0.35, -2000, 200), lt, 'Alpha')


def _step(name, v, y):
    p = _sp(m, name, v, -1700, y)
    lo = _op(m, 'Subtract', p, _c(m, 0.025, -1650, y + 40), -1550, y)
    hi = _op(m, 'Add', p, _c(m, 0.025, -1650, y + 100), -1550, y + 60)
    s = _n(m, 'SmoothStep', -1400, y)
    _l(lo, s, 'Min'); _l(hi, s, 'Max'); _l(lt, s, 'Value')
    return s


s1, s2 = _step('Band1', 0.5, 150), _step('Band2', 0.8, 300)
c1 = _n(m, 'LinearInterpolate', -1150, -300)
_l(_mask(m, _vp(m, 'ColorDark', (0.006, 0.022, 0.035), -1500, -450), True, True, True, -1300, -450), c1, 'A')
_l(_mask(m, _vp(m, 'ColorMid', (0.025, 0.12, 0.045), -1500, -350), True, True, True, -1300, -350), c1, 'B')
_l(s1, c1, 'Alpha')
c2 = _n(m, 'LinearInterpolate', -1000, -200)
_l(c1, c2, 'A'); _l(_mask(m, _vp(m, 'ColorLight', (0.23, 0.33, 0.02), -1300, -250), True, True, True, -1150, -250), c2, 'B')
_l(s2, c2, 'Alpha')
var = _op(m, 'Subtract', b, _c(m, 0.5, -1900, 500), -1800, 450)
vk = _op(m, 'Multiply', var, _sp(m, 'Var', 0.25, -1800, 550), -1650, 450)
v1 = _op(m, 'Add', _c(m, 1.0, -1650, 400), vk, -1500, 450)
cv = _op(m, 'Multiply', c2, v1, -850, -150)
em = _op(m, 'Multiply', cv, _sp(m, 'Strength', 1.0, -850, 0), -700, -150)
_M.connect_material_property(em, '', _E.MP_EMISSIVE_COLOR)
# ---- wind bend
wp = _n(m, 'WorldPosition', -2200, 900)
op = _n(m, 'ObjectPositionWS', -2200, 1100)
wx = _mask(m, wp, True, False, False, -2000, 850)
hz = _op(m, 'Subtract', _mask(m, wp, False, False, True, -2000, 950), _mask(m, op, False, False, True, -2000, 1100), -1850, 1000)
h = _n(m, 'Saturate', -1550, 1000)
_l(_op(m, 'Divide', hz, _sp(m, 'BladeHeight', 120.0, -1850, 1100), -1700, 1000), h)
bend = _n(m, 'Power', -1400, 1000)
_l(h, bend, 'Base'); _l(_c(m, 1.6, -1550, 1080), bend, 'Exp')
tm = _n(m, 'Time', -2000, 1300)
gp = _op(m, 'Add', _op(m, 'Multiply', tm, _sp(m, 'GustRate', 0.35, -2000, 1380), -1850, 1300),
         _op(m, 'Divide', wx, _sp(m, 'GustScaleX', 2600.0, -2000, 1460), -1850, 1400), -1700, 1350)
gs = _n(m, 'Sine', -1550, 1350, period=1.0)
_l(gp, gs)
gust = _op(m, 'Add', _op(m, 'Multiply', gs, _c(m, 0.425, -1550, 1430), -1400, 1350), _c(m, 0.575, -1400, 1430), -1250, 1350)
# flutter: a quick small shiver that changes along X so neighbouring tufts are out of step
fl = _n(m, 'Sine', -1550, 1550, period=1.0)
_l(_op(m, 'Add', _op(m, 'Multiply', tm, _c(m, 1.3, -1850, 1600), -1700, 1550), _op(m, 'Divide', wx, _c(m, 90.0, -1850, 1680), -1700, 1650), -1600, 1600), fl)
push = _op(m, 'Add', _op(m, 'Multiply', gust, _sp(m, 'Bend', 66.0, -1400, 1450), -1250, 1450),
           _op(m, 'Multiply', fl, _op(m, 'Multiply', gust, _sp(m, 'Flutter', 12.0, -1400, 1650), -1250, 1650), -1100, 1550), -1000, 1450)
dx = _op(m, 'Multiply', push, bend, -850, 1300)
dz = _op(m, 'Multiply', dx, _c(m, -0.35, -850, 1400), -700, 1400)      # tips dip a little as they lean
app = _n(m, 'AppendVector', -700, 1250)
_l(dx, app, 'A'); _l(_c(m, 0.0, -850, 1250), app, 'B')
wpo = _n(m, 'AppendVector', -550, 1300)
_l(app, wpo, 'A'); _l(dz, wpo, 'B')
_M.connect_material_property(wpo, '', _E.MP_WORLD_POSITION_OFFSET)
_M.recompile_material(m)
_A.save_loaded_asset(m)

gmi = unreal.load_asset('/Game/Desert/Materials/MI_DS_Grass')
_M.set_material_instance_parent(gmi, m)
_A.save_loaded_asset(gmi)
print('GRASS WIND ok')
