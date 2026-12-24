# -*- coding: utf-8 -*-
"""Ванная Kalit, версия 6: отдельная рифлёная ванна у окна, тумба с мрамором viola, бронзовое зеркало во всю стену, душ за стеклом.
План: x 0…4.8, z 0…5.4, окно на стене x=0, камера у z≈5 смотрит на −z. run.ps1 kalit_bath6.py <лог> out=…"""
import os
HERE_ = os.path.dirname(os.path.abspath(__file__)); SIZE = (4.8, 5.4, 3.1)
exec(compile(open(os.path.join(HERE_, 'kalit_v6.py'), encoding='utf-8').read(), 'kalit_v6.py', 'exec'))
MAT['chrome'] = MAT['brass_brushed']; MAT['ceramic_san'] = plain('ceramic_san', '#E9E5DD', .06, .12, .8, coat=.4); MAT['ceramic_white'] = MAT['ceramic_san']; MAT['seat_white'] = plain('seat_white', '#E9E5DD', .12, .2); MAT['rubber_grey'] = plain('rubber_grey', '#2A2A2A', .6, .7); MAT['cardboard'] = plain('cardboard', '#8A6B4A', .9, 1); MAT['seal_clear'] = MAT['glass_clear']; MAT['tile_insert'] = MAT['nerok']
MAT['towel_terry'] = fabric('towel_terry', 'terry_cloth', '#D6CBBB', .30, .0009, 21.32); MAT['towel_dark'] = fabric('towel_dark', 'terry_cloth', '#6E6252', .30, .0012, 21.32); MAT['towel_white'] = MAT['towel_terry']; MAT['tub'] = plain('tub', '#E2DCD2', .20, .32, .7); MAT['wax'] = plain('wax', '#EFE6D6', .4, .5, .4)
# ---------------- коробка, пол, потолок
wz0, wz1, wy0, wy1 = 1.15, 3.75, .55, 2.72
for n, x, y, z in (('W0', (-.2, W + .2), (0, H + .3), (-.2, 0)), ('WL1', (-.28, 0), (0, H + .3), (0, wz0)), ('WL2', (-.28, 0), (0, H + .3), (wz1, D)), ('WL3', (-.28, 0), (wy1, H + .3), (wz0, wz1)), ('WL4', (-.28, 0), (0, wy0), (wz0, wz1)), ('WR', (W, W + .2), (0, H + .3), (0, D)), ('WB', (-.2, W + .2), (0, H + .3), (D, D + .2))): box(n, x, y, z, 'wall6', .0005)
floor6(0, W, 0, D); box('Sub', (0, W), (-.2, -.0012), (0, D), 'soil6', .0005); ceiling(.95, 3.85, .95, 4.6)
windowx('A', -.13, wz0, wz1, wy0, wy1, (2.45,)); box('Sill', (-.10, .05), (wy0 - .03, wy0 + .002), (wz0 - .03, wz1 + .03), 'viola_t', .004)
blindx('L', -.045, wz0 + .065, 2.41, wy1 - .06, 1.10); blindx('R', -.045, 2.49, wz1 - .065, wy1 - .06, 1.55)
drape('Tul', 2.75, 3.85, .13, .012, H - .10, 'tulle6', .085, .034, 21, plane='x'); drape('Dr1', 3.55, 4.25, .20, .010, H - .10, 'drape6', .115, .05, 22, plane='x'); drape('Dr0', .72, 1.28, .17, .010, H - .10, 'drape6', .115, .045, 23, plane='x'); box('DrR', (.10, .22), (H - .115, H - .085), (.6, 4.4), 'black6', .002)
# ---------------- задняя стена: полированный viola, бронзовое зеркало, душ
SX = 3.42; vx0, vx1 = .98, 3.24; ym0, ym1 = 1.20, 2.955
box('V_bs', (.92, SX), (0, ym0 - .004), (.0, .030), 'viola6', .002); box('V_up', (.92, SX), (ym1 + .004, H), (.0, .030), 'trim6', .002)
for i, (x0, x1) in enumerate(((.92, 1.70), (1.706, 2.62), (2.626, SX))): box('Mir%d' % i, (x0, x1), (ym0, ym1), (.001, .022), 'mirw', .0012)
for i, x in enumerate((.918, 1.703, 2.623)): box('MirB%d' % i, (x - .004, x + .004), (ym0 - .006, ym1 + .006), (.0, .032), 'brass_brushed', .001)
for i, y in enumerate((ym0 - .002, ym1 + .002)): box('MirH%d' % i, (.914, SX), (y - .004, y + .004), (.0, .034), 'brass_brushed', .001)
pan('PnL', WZ0, .09, .84, .32, 2.86)
box('S_b', (SX, W), (0, H), (0, .034), 'viola6', .002); box('S_r', (W - .034, W), (0, H), (.034, 1.62), 'viola6', .002); box('S_e', (W - .040, W), (0, H), (1.62, 1.628), 'brass_brushed', .001)
box('S_fl', (SX, W - .034), (-.004, .0035), (.034, 1.60), 'viola_t', .0008)
bv = lambda k: imp(os.path.join(INBOX, 'blender_v9', k + '.glb'), own=True)
put('SDrain', bv('shower_drain_700'), (SX + W) / 2, .16, y=.004); put('SCol', bv('shower_column'), (SX + W) / 2 + .04, .034)
box('SGl', (SX, SX + .010), (.012, 2.36), (.036, 1.60), 'glass_clear', .001); box('SGl2', (SX + .012, SX + .46), (.012, 2.36), (1.590, 1.600), 'glass_clear', .001)
for i, (x, y, z) in enumerate((((SX - .006, SX + .016), (0, .014), (.034, 1.61)), ((SX - .006, SX + .016), (2.36, 2.38), (.034, 1.61)), ((SX - .006, SX + .016), (0, 2.38), (.034, .046)), ((SX - .006, SX + .016), (0, 2.38), (1.588, 1.612)), ((SX + .45, SX + .465), (0, 2.38), (1.588, 1.602)), ((SX, W - .034), (2.36, 2.38), (1.588, 1.602)))): box('SGf%d' % i, x, y, z, 'brass_brushed', .001)
box('Ni_b', (W - .037, W - .0335), (1.06, 1.46), (.42, 1.10), 'nerok', .0004); [box('Ni_f%d' % i, (W - .046, W - .033), y, z, 'brass_brushed', .001) for i, (y, z) in enumerate((((1.05, 1.06), (.41, 1.11)), ((1.46, 1.47), (.41, 1.11)), ((1.05, 1.47), (.41, .42)), ((1.05, 1.47), (1.10, 1.11))))]; box('Ni_s', (W - .13, W - .034), (1.044, 1.060), (.40, 1.12), 'viola6', .002); box('Ni_l', (W - .046, W - .040), (1.450, 1.458), (.43, 1.09), 'led6', .0003)
for i, z in enumerate((.56, .68, .90)): lathe('NB%d' % i, [(0, 0), (.028, 0), (.030, .003), (.030, .13), (.023, .148), (.011, .154), (.011, .180), (0, .182)], ('blackw', 'glass_amber', 'cer')[i], W - .085, z, 1.060, 48)
# ---------------- тумба
box('Van_core', (vx0 + .012, vx1 - .012), (.36, .80), (.032, .53), 'gap', .001); fluted6('Van_fl', [(vx1 - .012, .034), (vx1 - .012, .53), (vx0 + .012, .53), (vx0 + .012, .034)], .35, .805, 'wal_p', .0125)
for i, x in enumerate(((vx0 + vx1) / 2 - .545, (vx0 + vx1) / 2, (vx0 + vx1) / 2 + .545)): box('Van_g%d' % i, (x - .0018, x + .0018), (.35, .805), (.50, .545), 'gap', .0002)
box('Van_top', (vx0 - .012, vx1 + .012), (.815, .875), (.030, .575), 'viola6', .003); box('Van_br', (vx0, vx1), (.805, .816), (.032, .560), 'brass_brushed', .001)
box('Van_sh', (vx0 + .02, vx1 - .02), (.125, .155), (.030, .50), 'wal_p', .002); [box('Van_l%d' % i, (x - .008, x + .008), (.0, .36), (.44, .456), 'brass_brushed', .001) for i, x in enumerate((vx0 + .10, vx1 - .10))]
box('Van_led', (vx0 + .05, vx1 - .05), (.345, .350), (.10, .106), 'ledk', .0003); o = light('VanLED', 'AREA', (vx0 + vx1) / 2, .12, .343, 9, (1, .74, .46), aim=(0, .3, -1), shape='RECTANGLE', size=2.0, size_y=.02); hid(o)
bz = .315
for k, bx in enumerate((1.56, 2.66)):
    n_ = 128; T = np.linspace(0, 2 * np.pi, n_); prof = [(.10, 0), (.125, .002), (.150, .018), (.186, .070), (.205, .122), (.206, .128), (.203, .131), (.199, .128), (.180, .075), (.140, .028), (.085, .016), (.022, .013), (.0005, .013)]
    gridmesh('Bas%d' % k, np.stack([np.stack([bx + r_ * 1.16 * np.cos(T), np.full(n_, .8755 + y_), bz + r_ * .92 * np.sin(T)], -1) for r_, y_ in prof]), 'ceramic_san'); lathe('Drn%d' % k, [(0, .005), (.019, .004), (.022, .001), (.022, 0)], 'brass_brushed', bx, bz, .8885, 48); yT = 1.115
    tube('Tap_r%d' % k, [(bx, yT, .030), (bx, yT, .036), (bx, yT, .044)], .027, 'brass_brushed'); tube('Tap%d' % k, [(bx, yT, .034), (bx, yT, .13), (bx, yT - .002, .205), (bx, yT - .016, .228), (bx, yT - .036, .231)], .0105, 'brass_brushed', [1, 1, 1, 1, .98])
    for s_ in (-1, 1): x_ = bx + s_ * .11; tube('Tap_q%d%d' % (k, s_), [(x_, yT, .030), (x_, yT, .036), (x_, yT, .044)], .024, 'brass_brushed'); tube('Tap_s%d%d' % (k, s_), [(x_, yT, .034), (x_, yT, .062), (x_, yT, .086)], .0125, 'brass_brushed'); tube('Tap_h%d%d' % (k, s_), [(x_ - .030, yT, .076), (x_, yT, .076), (x_ + .030, yT, .076)], .0052, 'brass_brushed')
# алебастровые бра на зеркале
for i, x in enumerate((1.12, 2.11, 3.10)):
    box('Al%d' % i, (x - .030, x + .030), (1.66, 2.26), (.075, .118), 'alab', .008); box('AlP%d' % i, (x - .022, x + .022), (1.87, 2.05), (.022, .076), 'brass_brushed', .002); hid(light('AlL%d' % i, 'POINT', x, .22, 1.96, 4.5, (1, .74, .46), shadow_soft_size=.10))
# на столешнице и под ней
lathe('Tray', [(0, 0), (.115, 0), (.12, .004), (.12, .014), (.116, .014), (.114, .006), (0, .006)], 'nerok', 2.11, .24, .8752, 72); put('Soap', imp(find('abo_soap_pump')), 2.06, .24, y=.882, fit=True)
lathe('Dif', [(0, 0), (.032, 0), (.034, .003), (.034, .070), (.016, .084), (.013, .098), (.011, .098), (.013, .083), (.031, .069), (.031, .006), (0, .006)], 'amber6', 2.165, .26, .882, 56); [tube('DifS%d' % i, [(2.165, .892, .26), (2.165 + .02 * math.cos(t), .98, .26 + .02 * math.sin(t)), (2.165 + .055 * math.cos(t), 1.10, .26 + .045 * math.sin(t))], .0014, 'twig6') for i, t in enumerate((.3, 1.6, 2.9, 4.1, 5.3))]
bouquet(1.14, .22, .8752, 9, (.32, .5), 'Bv'); tstack('TsA', 1.50, .28, .155, 3, .40, .28); tstack('TsB', 2.05, .28, .155, 2, .40, .28, ('towel_dark', 'towel_terry')); lathe('Jr', [(0, 0), (.09, 0), (.115, .03), (.120, .09), (.095, .15), (.070, .165), (.070, .175), (.064, .175), (.064, .16), (0, .02)], 'blackw', 2.78, .28, .155, 72)
# ---------------- ванна: рифлёный овал
TX, TZ, th_ = 1.02, 2.46, .60; n_ = 1521; T = np.linspace(0, 2 * np.pi, n_); se = lambda c, e: np.sign(c) * np.abs(c) ** e
xx_, zz_ = .36 * se(np.cos(T), .86), .78 * se(np.sin(T), .80); AR = np.r_[0, np.cumsum(np.hypot(np.diff(xx_), np.diff(zz_)))]; T = np.interp(np.linspace(0, AR[-1], n_), AR, T); FL = np.abs(np.sin(np.linspace(0, 1, n_) * np.pi * 76)) ** .8
def ring(a_, b_, y, fl=0.0): k = 1 + fl * (FL - 1) / a_; return np.stack([TX + a_ * k * se(np.cos(T), .86), np.full(n_, y), TZ + b_ * k * se(np.sin(T), .80)], -1)
R = [ring(.300, .700, .0, 0), ring(.306, .706, .006, .004)] + [ring(.306 + .092 * v ** 1.25, .706 + .124 * v ** 1.25, .006 + v * (th_ - .055), .011 * min(1, (1 - v) * 14)) for v in np.linspace(.02, 1, 34)] + [ring(.406, .838, th_ - .044), ring(.414, .846, th_ - .034), ring(.417, .849, th_ - .018), ring(.413, .845, th_ - .005), ring(.405, .837, th_), ring(.388, .820, th_), ring(.380, .812, th_ - .005), ring(.375, .806, th_ - .018)] + [ring(.375 - .10 * v ** 2.4 - .02 * v, .806 - .19 * v ** 2.0 - .03 * v, th_ - .018 - (th_ - .16) * v) for v in np.linspace(.05, 1, 26)] + [ring(.20, .52, .125), ring(.12, .36, .117), ring(.03, .10, .113), ring(.0005, .002, .112)]
gridmesh('Tub', np.stack(R), 'tub'); lathe('TubD', [(0, .004), (.026, .003), (.030, 0)], 'brass_brushed', TX, TZ + .05, .1135, 48); lathe('TubO', [(0, 0), (.028, 0), (.028, .006), (0, .008)], 'brass_brushed', 0, 0, 0, 48).matrix_world = Matrix.Translation((TX, -(TZ - .762), .47)) @ Matrix.Rotation(math.radians(82), 4, 'X')
# напольный смеситель
FX, FZ = 1.60, 1.74
lathe('FsB', [(0, 0), (.045, 0), (.046, .003), (.044, .010), (.018, .014), (0, .014)], 'brass_brushed', FX, FZ, 0, 64); tube('FsP', [(FX, .01, FZ), (FX, .5, FZ), (FX, .92, FZ), (FX - .02, .985, FZ + .012), (FX - .08, 1.005, FZ + .05), (FX - .20, .995, FZ + .13), (FX - .245, .965, FZ + .16)], .0145, 'brass_brushed'); tube('FsC', [(FX - .055, .78, FZ + .035), (FX, .78, FZ), (FX + .055, .78, FZ - .035)], .020, 'brass_brushed'); tube('FsL', [(FX + .055, .78, FZ - .035), (FX + .075, .80, FZ - .048), (FX + .082, .85, FZ - .052)], .0055, 'brass_brushed')
tube('FsH', [(FX - .06, .775, FZ + .04), (FX - .06, .60, FZ + .06), (FX - .02, .38, FZ + .07), (FX + .055, .30, FZ + .02), (FX + .075, .45, FZ - .03), (FX + .062, .68, FZ - .045), (FX + .060, .86, FZ - .046)], .0062, 'brass_brushed'); tube('FsHh', [(FX + .060, .84, FZ - .046), (FX + .060, .95, FZ - .046), (FX + .060, 1.04, FZ - .046)], .0115, 'brass_brushed', [1, 1, 1.25])
# полотенце через борт
def over(tag, z0, z1, d_out, d_in, mat, seed):
    nz = 90; zz = np.linspace(z0, z1, nz); q = np.random.default_rng(seed); xo = .417 * np.abs(1 - np.abs((zz - TZ) / .849) ** (2 / .80)) ** (.86 / 2) + .006; P, U = [], []; s = np.linspace(-d_in, d_out, 120)
    fold = .006 * np.sin(zz * 38 + q.uniform(0, 6)) + .004 * np.sin(zz * 71 + 1)
    for v in s:
        if v > .05: d = v - .05; x = TX + xo - .05 * np.minimum(1, d / .45) * .55 + fold * min(1, d * 6) + .008; y = th_ - .012 - d + .006 * np.sin(zz * 9 + seed)
        elif v < -.01: d = -v - .01; x = TX + xo - .050 - .02 * d - fold * min(1, d * 6); y = th_ - .010 - d
        else: t = (v + .01) / .06; x = TX + xo - .050 + .058 * t; y = th_ + .010 * np.sin(np.pi * t) ** .6 - .010 * np.abs(2 * t - 1) + 0 * zz
        P.append(np.stack([x, y + 0 * zz, zz], -1)); U.append(np.stack([zz, np.full(nz, v)], -1))
    o = gridmesh(tag, np.stack(P), mat, uv=np.stack(U)); m = o.modifiers.new('S', 'SOLIDIFY'); m.thickness = .007; m.offset = 1; return o
over('TwT', 2.62, 3.02, .40, .22, 'towel_terry', 4)
# табурет с мелочами
box('Tb_l', (1.66, 1.70), (.0, .40), (2.82, 3.16), 'wal_p', .004); box('Tb_r', (1.94, 1.98), (.0, .40), (2.82, 3.16), 'wal_p', .004); box('Tb_t', (1.64, 2.00), (.40, .438), (2.80, 3.18), 'viola_t', .004); box('Tb_s', (1.70, 1.94), (.12, .15), (2.84, 3.14), 'wal_p', .003)
tstack('TsC', 1.80, 3.02, .438, 2, .26, .20, ('towel_dark', 'towel_terry')); lathe('Cnd', [(0, 0), (.036, 0), (.038, .003), (.038, .085), (.035, .085), (.035, .006), (0, .006)], 'amber6', 1.78, 2.86, .438, 56); lathe('CndW', [(0, 0), (.0342, 0), (.0342, .052), (0, .050)], 'wax', 1.78, 2.86, .4445, 48); tube('CndF', [(1.78, .492, 2.86), (1.78, .498, 2.86), (1.781, .504, 2.86)], .0009, 'black6')
# коврик у ванны
rug6(1.62, 2.62, 1.98, 2.66)
for o_ in [o for o in bpy.data.objects if o.name.startswith('Rug')]: o_.location.z += .0005
# ---------------- правая стена: волна, зона унитаза; левая и дверь
wave('Wave', 1.63, 3.02, 1); box('Wv_e', (W - .16, W), (0, H), (3.02, 3.040), 'trim6', .003); o = light('WvL', 'AREA', W - .20, 2.3, H - .15, 10, (1, .76, .50), aim=(.35, 0, -1), shape='RECTANGLE', size=.02, size_y=1.3); hid(o)
box('Tz', (W - .034, W), (0, 1.30), (3.04, 4.62), 'viola6', .002); box('Tz_b', (W - .040, W), (1.30, 1.308), (3.04, 4.62), 'brass_brushed', .001); pan('PnR', WXR, 3.12, 4.54, 1.42, 2.86); put('Toilet', bv('toilet_wallhung'), W - .034, 3.85, face=(-1, 0))
pan('PnL2', WX0, 4.36, 5.28, .32, 2.86); put('TRail', bv('towel_rail'), .02, 4.80, y=0, face=(1, 0)) if a.get('rail', '1') == '1' else None
door('DoorBath', WZD, 2.95, 3.85, -1); pan('PnD', WZD, .30, 1.45, .32, 2.86); pan('PnD2', WZD, 1.60, 2.75, .32, 2.86); pan('PnD3', WZD, 4.05, 4.70, .32, 2.86)
for i, (pl, u0, u1) in enumerate(((WZ0, 0, .91), (WX0, 0, D), (WXR, 4.63, D), (WZD, 0, 2.85), (WZD, 3.95, W))): sweep('Bs%d' % i, [(u0, 0), (u1, 0)], BS, pl, 'trim6', closed=False)
# ваза с ветками в углу
lathe('Jug', [(0, 0), (.10, 0), (.14, .03), (.165, .16), (.150, .30), (.085, .40), (.066, .45), (.078, .50), (.072, .50), (.060, .45), (.08, .39), (0, .30)], 'pot6', .46, .46, 0, 96)
for i in range(15): t = Rn.uniform(0, 6.28); twig(np.array([.46 + .03 * math.cos(t), .40, .46 + .03 * math.sin(t)]), np.array([.24 * math.cos(t) + .05, 1, .24 * math.sin(t) + .05]), Rn.uniform(.8, 1.35), .0036, 2, 'Jt%d' % i)
track(.78, .9, 4.6, ((1.4, .25, -.35), (2.5, .1, .0), (3.6, .1, .0)), ((1.7, 2.2),)); track(4.02, .5, 4.6, ((.75, .05, -.1), (2.1, .35, 0), (3.6, .3, 0)), ((2.5, 3.1),))
for i, x in enumerate((1.56, 2.66)): lathe('Dn%d' % i, [(.030, 0), (.042, 0), (.044, -.002), (.044, -.004), (.032, -.004), (.030, 0)], 'black6', x, .60, H - .0003, 48); lathe('DnL%d' % i, [(0, 0), (.029, 0)], 'led_down', x, .60, H - .001, 32); light('Spot_d%d' % i, 'SPOT', x, .60, H - .02, 22, (1, .84, .66), aim=(0, .25, -1), spot_size=math.radians(56), spot_blend=.9, shadow_soft_size=.03)
light('Sun', 'SUN', 0, 0, 5, 8, (1, .80, .56), angle=math.radians(.7)); o = light('Fillw', 'AREA', -.02, 2.45, 1.65, 18, (1, .95, .88), aim=(1, 0, 0), shape='RECTANGLE', size=2.4, size_y=2.0); hid(o)
bpy.ops.wm.save_as_mainfile(filepath=a['out'], compress=False); print('объектов', len(bpy.data.objects)); print('ГОТОВО', round(time.time() - T0, 1), 'с')
