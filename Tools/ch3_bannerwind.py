"""Chapter 3 banners in the wind (2026-11-28): M_DS_ClothFacet = the M_LPFacet look + a World Position Offset that
flaps the red cloth of SM_DS_Banner with the SAME gust as the sand / sound / scarf / grass:
gust = 0.575 + 0.425 * sin(2pi * (0.35 t + X / 2600)), X = the banner's position.
In the mesh's local space the cloth streams along +X from the pole (x 8..330 cm), so: weight = (local x / 300)^1.3
(the pole edge stays put), a wave runs down the cloth (local Y, faster and bigger in a gust) and a gust lifts the
drooping tails (local Z). MI_DS_Cloth is re-parented to it. The facet part of the graph is taken from
Tools/ch3_grasswind.py (same nodes), only the wind part differs.
Exec'd at the end of Tools/ch3_sandstream.py, after ch3_grasswind.py."""
import unreal

_src = open(r'C:/vinoji/Unreal/Hollowlight/Tools/ch3_grasswind.py', encoding='utf-8').read()
_head = _src.split('# ---- wind bend')[0]
_head = _head.replace("M_DS_GrassFacet", "M_DS_ClothFacet").replace("m.set_editor_property('two_sided', True)\n", "")
exec(_head)                                   # helpers + the facet look into material m (path _PATH)

wp = _n(m, 'WorldPosition', -2400, 900)
loc = _n(m, 'TransformPosition', -2200, 900,
         transform_source_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD,
         transform_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL)
_l(wp, loc)
lx = _mask(m, loc, True, False, False, -2000, 900)
sat_in = _op(m, 'Divide', lx, _sp(m, 'ClothLength', 300.0, -2000, 980), -1900, 950)
satn = _n(m, 'Saturate', -1760, 950)
_l(sat_in, satn)
wgt = _n(m, 'Power', -1620, 950)
_l(satn, wgt, 'Base'); _l(_c(m, 1.3, -1760, 1030), wgt, 'Exp')
op = _n(m, 'ObjectPositionWS', -2400, 1250)
ox = _mask(m, op, True, False, False, -2200, 1250)
tm = _n(m, 'Time', -2200, 1350)
gp = _op(m, 'Add', _op(m, 'Multiply', tm, _sp(m, 'GustRate', 0.35, -2200, 1430), -2050, 1350),
         _op(m, 'Divide', ox, _sp(m, 'GustScaleX', 2600.0, -2200, 1510), -2050, 1450), -1900, 1400)
gs = _n(m, 'Sine', -1750, 1400, period=1.0)
_l(gp, gs)
gust = _op(m, 'Add', _op(m, 'Multiply', gs, _c(m, 0.425, -1750, 1480), -1600, 1400), _c(m, 0.575, -1600, 1480), -1450, 1400)
# the flap: a wave travelling from the pole to the tips, sin(2pi*(t*rate - x/wavelength)), rate 1.1..2.6 with the gust
rate = _op(m, 'Add', _c(m, 1.1, -1600, 1600), _op(m, 'Multiply', gust, _c(m, 1.5, -1750, 1650), -1600, 1650), -1450, 1600)
ph = _op(m, 'Subtract', _op(m, 'Multiply', tm, rate, -1300, 1600), _op(m, 'Divide', lx, _sp(m, 'Wavelength', 115.0, -1450, 1750), -1300, 1700), -1150, 1650)
wave = _n(m, 'Sine', -1000, 1650, period=1.0)
_l(ph, wave)
amp = _op(m, 'Multiply', _op(m, 'Add', _c(m, 0.35, -1150, 1800), gust, -1000, 1800), _sp(m, 'Flap', 48.0, -1150, 1880), -850, 1800)
dy = _op(m, 'Multiply', _op(m, 'Multiply', wave, amp, -700, 1700), wgt, -550, 1600)
# lift: in a gust the tails rise toward horizontal (they droop ~55 cm at the tip when calm)
lift = _op(m, 'Multiply', _op(m, 'Multiply', gust, _sp(m, 'Lift', 60.0, -850, 2000), -700, 2000), wgt, -550, 1950)
dz = _op(m, 'Add', lift, _op(m, 'Multiply', dy, _c(m, 0.25, -700, 2100), -550, 2100), -400, 2000)
v = _n(m, 'AppendVector', -400, 1700)
_l(_c(m, 0.0, -550, 1500), v, 'A'); _l(dy, v, 'B')
v3 = _n(m, 'AppendVector', -250, 1750)
_l(v, v3, 'A'); _l(dz, v3, 'B')
tw = _n(m, 'Transform', -100, 1750,
        transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL,
        transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
_l(v3, tw)
_M.connect_material_property(tw, '', _E.MP_WORLD_POSITION_OFFSET)
_M.recompile_material(m)
_A.save_loaded_asset(m)

cmi = unreal.load_asset('/Game/Desert/Materials/MI_DS_Cloth')
_M.set_material_instance_parent(cmi, m)
_A.save_loaded_asset(cmi)
print('BANNER WIND ok')
