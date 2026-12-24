# -*- coding: utf-8 -*-
"""Кухня Kalit, версия 6: светлая неоклассика, остров из калакатты, мраморное поле в дубовой ёлочке, янтарный стеллаж, низкое солнце.
План: задняя стена z=0, левая стена x=0, камера у z≈7.3 смотрит на −z. run.ps1 kalit_kitchen.py <лог> out=…"""
import os
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kalit_base.py'), encoding='utf-8').read(), 'kalit_base.py', 'exec'))
sr = open(os.path.join(HERE, 'kalit_living.py'), encoding='utf-8').read(); exec(compile(part(sr, 'def gridmesh(', 'def pillow('), 'lv', 'exec')); exec(compile(part(sr, 'def loops(', "MAT['boucle6'] ="), 'lp', 'exec'))
W, D, H = 6.4, 9.0, 3.6; Rn = np.random.default_rng(3)
MAT['paint'] = plain('paint', '#BDB7AF', .30, .42, 1.2); MAT['wallk'] = plain('wallk', '#B7B0A7', .45, .6, 1.2); MAT['ceilk'] = plain('ceilk', '#DAD5CD', .7, .85, 1.4); MAT['black6'] = plain('black6', '#0D0C0C', .3, .45, .5); MAT['gap'] = plain('gap', '#1B1917', .8, .9)
MAT['gold_m'] = stone('gold_m', 'calacatta', 1.9, rot=118, gamma=2.2, mul=(1.0, .97, .925), sat=.95, r=(.035, .12), smear=.05); MAT['gold_f'] = stone('gold_f', 'calacatta', 1.5, rot=31, gamma=2.6, mul=(.93, .92, .905), sat=.6, r=(.03, .11), smear=.07)
MAT['nerok'] = stone('nerok', 'nero', 1.4, r=(.02, .09), smear=.05); MAT['wal'] = wood('wal', 'white_oak_veneer', 1.2, (.74, .565, .405), rot=90, sat=.85, gamma=1.1, r=(.30, .44), ns=.5); MAT['wal_p'] = wood('wal_p', 'white_oak_veneer', 1.2, (.74, .565, .405), rot=90, sat=.85, gamma=1.1, r=(.30, .44), ns=.5, island=False)
MAT['oven_g'] = plain('oven_g', '#040404', .03, .07, 1.5); MAT['ledk'] = glow('ledk', '#FFB468', 6); MAT['lin_w'] = glow('lin_w', '#FFF0DC', 14, 9); MAT['gl6'] = real_glass('gl6', lin('#FFFFFF')); MAT['cer'] = plain('cer', '#C9BBA7', .35, .55, .4); MAT['stool'] = loops('stool', '#E6DDD0', .0042, .0016); MAT['ribglass'] = opal('ribglass', 1.7)
WXL = lambda x0: (lambda u, v, h: (x0 + h, v, u)); WZF = lambda z0: (lambda u, v, h: (u, v, z0 + h))
# ---------------- коробка
for n, x, y, z, m in (('W0', (-.2, W + .2), (0, H + .3), (-.2, 0), 'wallk'), ('WL', (-.2, 0), (0, H + .3), (0, D), 'wallk'), ('WB', (-.2, W + .2), (0, H + .3), (D, D + .2), 'wallk'), ('Pil', (0, .80), (0, H), (4.62, 5.5), 'wallk'),
                      ('R1', (W, W + .25), (0, H + .3), (-.2, .75), 'wallk'), ('R2', (W, W + .25), (0, H + .3), (2.15, 4.3), 'wallk'), ('R3', (W, W + .25), (0, H + .3), (7.2, D + .2), 'wallk'), ('R4', (W, W + .25), (3.1, H + .3), (0, D), 'wallk')):
    box(n, x, y, z, m, .0005)
for i, (z0, z1) in enumerate(((.75, 2.15), (4.3, 7.2))):
    ms = [z0, z1] + list(np.linspace(z0, z1, 3 if i == 0 else 5)[1:-1])
    for j, z in enumerate(ms): box('Mu%d%d' % (i, j), (W + .08, W + .14), (0, 3.1), (z - .03, z + .03), 'black6', .002)
    for j, y in enumerate((.03, .95, 3.07)): box('Mh%d%d' % (i, j), (W + .08, W + .14), (y - .03, y + .03), (z0, z1), 'black6', .002)
tx0, tx1, tz0, tz1 = 1.95, 5.6, 1.25, 7.6                               # потолок с кессоном и тёплой нишей
for n, x, z in (('C1', (-.2, tx0), (-.2, D)), ('C2', (tx1, W + .2), (-.2, D)), ('C3', (tx0, tx1), (-.2, tz0)), ('C4', (tx0, tx1), (tz1, D))): box(n, x, (H, H + .06), z, 'ceilk', .0005)
box('C5', (tx0 - .3, tx1 + .3), (H + .20, H + .3), (tz0 - .3, tz1 + .3), 'ceilk', .0005)
hole = [(tx0, tz0), (tx1, tz0), (tx1, tz1), (tx0, tz1)]; CL = lambda y: (lambda u, v, h: (u, y - h, v))
sweep('Tr1', [(tx0 - .30, tz0 - .30), (tx1 + .30, tz0 - .30), (tx1 + .30, tz1 + .30), (tx0 - .30, tz1 + .30)], P_BIG, CL(H), 'ceilk'); sweep('Tr2', hole, [(-.10, 0), (-.10, .012), (-.085, .02), (-.03, .024)] + arc(-.03, .004, .02, 90, 0, 6) + [(-.005, 0), (-.005, -.055), (-.02, -.06)], CL(H), 'ceilk')
sweep('Tr3', [(tx0 + .42, tz0 + .42), (tx1 - .42, tz0 + .42), (tx1 - .42, tz1 - .42), (tx0 + .42, tz1 - .42)], P_BIG, CL(H + .20), 'ceilk')
for i, (x0, x1, z0, z1) in enumerate(((tx0 - .06, tx0 - .045, tz0, tz1), (tx1 + .045, tx1 + .06, tz0, tz1), (tx0, tx1, tz0 - .06, tz0 - .045), (tx0, tx1, tz1 + .045, tz1 + .06))): box('LedT%d' % i, (x0, x1), (H + .075, H + .085), (z0, z1), 'ledk', .0005)
lathe('Spk', [(0, 0), (.11, 0), (.118, .002), (.118, .006), (0, .006)], 'trim_white', 3.05, 2.75, H + .192, 72)
# ---------------- пол: ёлочка + мраморное поле с чёрной каймой
sh0 = bpy.data.meshes.new('Shell'); sh0.from_pydata([(0, 0, 0), (W, 0, 0), (W, -D, 0), (0, -D, 0)], [], [(0, 3, 2, 1)]); sh0.uv_layers.new(name='UVMap'); sh0.materials.append(MAT['floor']); sc.collection.objects.link(bpy.data.objects.new('Shell', sh0))
parquet(x1=W, z1=D - .6)
g_ = [o for o in bpy.data.objects if 'arquet' in o.name]; print('паркет', [o.name for o in g_])
for o in g_:
    for n in o.data.materials[0].node_tree.nodes:
        if n.type == 'MIX' and n.blend_type == 'MULTIPLY': n.inputs[7].default_value = (.92, .73, .43, 1)
fx0, fx1, fz0, fz1 = .10, 3.25, .10, 4.62
box('F_black', (fx0, fx1), (.0, .0172), (fz0, fz1), 'nerok', .0004); box('F_white', (fx0, fx1 - .17), (.0, .0176), (fz0, fz1 - .16), 'gold_f', .0003); box('F_line', (fx0, fx1 - .31), (0, .0180), (fz0, fz1 - .30), 'nerok', .0003)
for i in range(4):
    for j in range(6):
        xa, za = 2.88 - (i + 1) * .70, fz1 - .36 - (j + 1) * .74; box('F_t%d%d' % (i, j), (xa + .0006, xa + .6994), (0, .0184), (za + .0006, za + .7394), 'gold_f', .0002)
# ---------------- фасады
def front(tag, pl, u0, u1, v0, v1, mat='paint', fr=.055, th=.022):
    A_, B_ = pl(u0 + .0015, v0 + .0015, 0), pl(u1 - .0015, v1 - .0015, th); r_ = [tuple(sorted((A_[i], B_[i]))) for i in range(3)]; box(tag, r_[0], r_[1], r_[2], mat, .0012)
    if fr:
        q = lambda u, v, h: pl(u, v, th + h); sweep(tag + 'a', rect(u0 + fr, u1 - fr, v0 + fr, v1 - fr), P_BIG, q, mat)
        if min(u1 - u0, v1 - v0) > .36: sweep(tag + 'b', rect(u0 + fr + .058, u1 - fr - .058, v0 + fr + .058, v1 - fr - .058), P_THIN, q, mat)
yT, yM, yC = 3.24, 2.57, .92; zf, xf = .628, .640
box('Bk_core', (.852, 3.34), (.09, yT), (.002, zf - .002), 'gap', .001); box('Bk_side', (3.152, 3.36), (.09, yT), (.002, zf + .02), 'paint', .002); box('Bk_fil', (.846, .8525), (.10, yT), (.002, zf + .018), 'paint', .001)
Zf = WZF(zf); cols = [.85, 1.485, 2.12, 2.755]
for i in range(3):
    a0, a1 = cols[i], cols[i + 1]; front('T%d' % i, Zf, a0, a1, yM, yT)
    if i == 0: front('T0m', Zf, a0, a1, 1.62, yM); front('T0b', Zf, a0, a1, .10, .575)
    else: front('T%dm' % i, Zf, a0, a1, .90, yM); front('T%db' % i, Zf, a0, a1, .10, .90)
box('Plinth_b', (.66, 3.34), (0, .10), (.1, zf - .03), 'paint', .001)
for k, (y0, y1) in enumerate(((.580, 1.165), (1.172, 1.615))):          # духовка и микроволновка
    box('Ov%d' % k, (cols[0] + .004, cols[1] - .004), (y0, y1), (zf - .3, zf + .020), 'oven_g', .003); w = lambda z: zf + .020 + z; yh = y1 - .115
    tube('Ovh%d' % k, [(cols[0] + .07, yh, w(.038)), ((cols[0] + cols[1]) / 2, yh, w(.038)), (cols[1] - .07, yh, w(.038))], .0075, 'black6'); [tube('Ovs%d%.2f' % (k, x), [(x, yh, w(0)), (x, yh, w(.018)), (x, yh, w(.038))], .005, 'black6') for x in (cols[0] + .10, cols[1] - .10)]
    [lathe('Ovk%d%d' % (k, j), [(0, 0), (.017, 0), (.0165, .018), (0, .019)], 'steel', 0, 0, 0, 40).__setattr__('matrix_world', Matrix.Translation((x, -w(0), y1 - .048)) @ Matrix.Rotation(math.pi / 2, 4, 'X')) for j, x in enumerate((cols[0] + .12, cols[1] - .12))]; box('Ovd%d' % k, ((cols[0] + cols[1]) / 2 - .06, (cols[0] + cols[1]) / 2 + .06), (y1 - .062, y1 - .034), (w(0), w(.0006)), 'gap', .0002)
# янтарный стеллаж
sx0, sx1 = 2.762, 3.148
for o_ in [o for o in bpy.data.objects if o.name == 'Bk_core']: o_.data.vertices.foreach_get('co', np.empty(24))
bpy.data.objects.remove(bpy.data.objects['Bk_core']); box('Bk_core', (.852, 2.752), (.09, yT), (.002, zf - .002), 'gap', .001)
box('Sh_b', (sx0, sx1), (.1, yT - .02), (.24, .25), 'wal_p', .001); box('Sh_l', (sx0 - .008, sx0 + .012), (.1, yT), (.25, zf + .018), 'wal_p', .001); box('Sh_r', (sx1 - .012, sx1 + .006), (.1, yT), (.25, zf + .018), 'wal_p', .001); box('Sh_t', (sx0, sx1), (yT - .04, yT), (.25, zf + .018), 'wal_p', .001); box('Sh_bt', (sx0, sx1), (.09, .12), (.25, zf + .018), 'wal_p', .001)
MAT['ledv'] = glow('ledv', '#FFB765', 16)
for i, x in enumerate((sx0 + .016, sx1 - .020)): box('Sh_led%d' % i, (x, x + .004), (.13, yT - .05), (.30, .306), 'ledv', .0003)
ys = [.12, .62, 1.10, 1.58, 2.06, 2.60]
for i, y in enumerate(ys):
    if i: box('Sh_g%d' % i, (sx0 + .012, sx1 - .012), (y - .012, y), (.255, zf - .01), 'amber_shelf', .001)
    light('ShP%d' % i, 'POINT', (sx0 + sx1) / 2, .50, y + .40, 1.6, (1, .62, .30), shadow_soft_size=.05); xm = (sx0 + sx1) / 2
    if i in (1, 4): [lathe('ShJ%d%d' % (i, j), [(0, 0), (.045, 0), (.052, .01), (.055, .09), (.046, .15), (.030, .17), (.030, .19), (0, .19)], ('cer', 'wal_p', 'glass_amber')[j], xm + dx, zz, y, 48) for j, (dx, zz) in enumerate(((-.09, .44), (.05, .40), (.10, .52)))]
    elif i in (2, 5): [lathe('ShG%d%d' % (i, j), [(0, 0), (.032, 0), (.032, .004), (.004, .008), (.004, .08), (.03, .10), (.038, .14), (.034, .19), (.0325, .19), (.036, .14), (.028, .102), (0, .085)], 'glass_amber', xm + dx, zz, y, 40) for j, (dx, zz) in enumerate(((-.12, .50), (-.04, .50), (.04, .50), (.12, .50), (-.08, .40), (.0, .40), (.08, .40)))]
    else: [lathe('ShB%d%d' % (i, j), [(0, .0 + j * .022), (.05, 0 + j * .022), (.10, .045 + j * .022), (.098, .047 + j * .022), (.048, .006 + j * .022), (0, .006 + j * .022)], 'cer', xm, .46, y, 64) for j in range(4)]
# ---------------- левая линия
Xf = WXL(xf); box('L_core', (.002, xf - .002), (.10, .875), (.02, 4.60), 'gap', .001); box('L_pl', (.05, xf - .04), (0, .10), (.02, 4.60), 'paint', .001); zc = [.67, 1.10, 1.62, 2.14, 2.88, 3.62, 4.12, 4.61]
for i in range(7): front('L%d' % i, Xf, zc[i], zc[i + 1], .10, .872, fr=.045)
box('L_top', (.0, xf + .035), (.88, .92), (.0, 4.618), 'gold_m', .003); box('L_spl', (.0, .014), (.92, 1.60), (.0, 4.618), 'gold_m', .001); box('L_splb', (.014, .85), (.92, 1.60), (.0, .014), 'gold_m', .001); box('L_back', (.0, .85), (.875, .92), (.0, .66), 'gold_m', .002); box('L_cor', (xf - .01, .85), (.0, .872), (.0, zf + .016), 'paint', .001)
box('Wd_core', (.002, .345), (1.60, 2.36), (.02, 4.60), 'gap', .001); box('Wd_bot', (.0, .368), (1.592, 1.606), (.0, 4.60), 'wal_p', .001); box('Wd_ret', (.366, .85), (1.60, 2.36), (.0, .365), 'wal', .001)
for i in range(6): front('W%d' % i, WXL(.346), .37 + i * .705, .37 + (i + 1) * .705, 1.975, 2.355, 'wal', 0); front('Wb%d' % i, WXL(.346), .37 + i * .705, .37 + (i + 1) * .705, 1.608, 1.972, 'wal', 0)
box('Led_k', (.03, .04), (1.586, 1.592), (.35, 4.55), 'ledk', .0004); o = light('KitchenLED', 'AREA', .10, 2.4, 1.585, 30, (1, .74, .46), aim=(-.1, 0, -1), shape='RECTANGLE', size=.05, size_y=4.2); o.visible_camera = o.visible_glossy = False
box('U_core', (.002, xf - .002), (2.36, yT), (.02, 4.60), 'paint', .001)
for i in range(6): front('U%d' % i, Xf, .67 + i * .656, .67 + (i + 1) * .656, 2.375, yT, fr=.05)
CR = [(0, 0), (0, .012), (.012, .016)] + arc(.012, .042, .026, 270, 360, 6) + [(.045, .042), (.052, .05), (.052, .062), (.060, .070), (.060, .085), (0, .085)]      # карниз (высота, вынос)
CR = [(p[0], p[1]) for p in CR]; P_ = [(xf + .02, 4.62), (xf + .02, zf + .02), (3.36, zf + .02)]
sweep('CrA', [(0, yT), (0, yT)], CR, WZ0, 'paint', closed=False) if False else None
def crown(tag, path, y, mat):                                        # карниз вдоль ломаной в плане
    n = len(path); V_, F_ = [], []; P = [np.array(p, float) for p in path]; m = len(CR)
    for i in range(n):
        t0 = (P[i] - P[i - 1]) if i else P[1] - P[0]; t1 = (P[i + 1] - P[i]) if i < n - 1 else t0; t0 = t0 / np.linalg.norm(t0); t1 = t1 / np.linalg.norm(t1); a_, b_ = np.array([-t0[1], t0[0]]), np.array([-t1[1], t1[0]]); k = (a_ + b_) / (1 + a_ @ b_)
        V_ += [(P[i][0] - k[0] * d, y + e, P[i][1] - k[1] * d) for d, e in CR]
    for i in range(n - 1): F_ += [(i * m + t, i * m + t + 1, (i + 1) * m + t + 1, (i + 1) * m + t) for t in range(m - 1)]
    mesh_obj(tag, V_, F_ + [tuple(range(m)), tuple(range((n - 1) * m, n * m))], mat)
crown('Crown', P_[::-1] if False else P_, yT - .01, 'paint')
box('Fz_b', (.0, 3.36), (yT + .05, H), (.0, zf - .01), 'paint', .001); box('Fz_l', (.0, xf - .01), (yT + .05, H), (.0, 4.62), 'paint', .001); st = .034
for i in range(int((3.34 - xf) / st)): box('Rb%d' % i, (xf + i * st, xf + i * st + .022), (yT + .075, H), (zf - .012, zf + .012), 'paint', .006)
for i in range(int((4.60 - zf) / st)): box('Rl%d' % i, (xf - .012, xf + .012), (yT + .075, H), (zf + i * st, zf + i * st + .022), 'paint', .006)
for i, r in enumerate((((1.25, 2.55), (3.42, 3.50), (zf - .012, zf + .016)), ((xf - .012, xf + .016), (3.42, 3.50), (1.3, 2.3)), ((xf - .012, xf + .016), (3.42, 3.50), (2.9, 3.9)))): box('Gr%d' % i, *r, 'black6', .001); [box('Gs%d%d' % (i, k), (r[0][0], r[0][1] + (.004 if i else 0)), (3.428 + k * .017, 3.434 + k * .017), (r[2][0], r[2][1] + (0 if i else .004)), 'paint', .001) for k in range(4)]
# мойка, смеситель, варочная, мелочи
box('Snk', (.16, .54), (.9195, .9212), (1.35, 1.95), 'black6', .0004); box('Snk_in', (.18, .52), (.9205, .9216), (1.37, 1.93), 'gap', .0002); FX, FZ = .115, 1.65
tube('Fa', [(FX, .92, FZ), (FX, 1.12, FZ), (FX, 1.235, FZ), (FX + .06, 1.315, FZ), (FX + .15, 1.325, FZ), (FX + .215, 1.27, FZ), (FX + .222, 1.19, FZ)], .0135, 'brass_brushed'); lathe('Fa_b', [(0, 0), (.028, 0), (.028, .006), (.019, .012), (.019, .06), (0, .06)], 'brass_brushed', FX, FZ, .92, 48); tube('Fa_l', [(FX, .965, FZ + .015), (FX, .97, FZ + .05), (FX, .985, FZ + .10)], .005, 'brass_brushed')
box('Hob', (.09, .58), (.9198, .927), (3.05, 3.85), 'oven_g', .003)
for i, (x, z) in enumerate(((.21, 3.24), (.21, 3.66), (.45, 3.24), (.45, 3.66))):
    lathe('Brn%d' % i, [(0, 0), (.045, 0), (.045, .010), (.034, .012), (.034, .020), (0, .021)], 'black6', x, z, .927, 48); [tube('Brg%d%d' % (i, k), [(x + .10 * math.cos(t), .953, z + .10 * math.sin(t)), (x + .06 * math.cos(t), .955, z + .06 * math.sin(t)), (x + .022 * math.cos(t), .953, z + .022 * math.sin(t))], .0045, 'black6') for k, t in enumerate(np.arange(4) * math.pi / 2)]; [tube('Brq%d%d' % (i, k), [(x + a0, .945, z + b0), (x + (a0 + a1) / 2, .945, z + (b0 + b1) / 2), (x + a1, .945, z + b1)], .0045, 'black6') for k, (a0, b0, a1, b1) in enumerate(((-.1, -.1, .1, -.1), (.1, -.1, .1, .1), (.1, .1, -.1, .1), (-.1, .1, -.1, -.1)))]
put('Soap', imp(find('abo_soap_pump')), .13, 2.10, y=.92, fit=True); lathe('Bwl', [(0, 0), (.05, 0), (.055, .005), (.105, .06), (.103, .062), (.05, .010), (0, .009)], 'cer', .30, .95, .92, 72)
for i in range(3): lathe('Jr%d' % i, [(0, 0), (.035, 0), (.038, .004), (.038, .10 + i * .03), (.0365, .10 + i * .03), (.036, .01), (0, .009)], 'gl6', .12, 2.36 + i * .10, .92, 48); lathe('Jc%d' % i, [(0, 0), (.038, 0), (.038, .018), (0, .020)], 'wal_p', .12, 2.36 + i * .10, 1.02 + i * .03, 48); lathe('Jf%d' % i, [(0, 0), (.0355, 0), (.0355, .07), (0, .072)], 'cer', .12, 2.36 + i * .10, .929, 40)
box('Sock', (.013, .018), (1.14, 1.225), (1.00, 1.24), 'black6', .002)
# ---------------- остров
ix0, ix1, iz0, iz1 = 1.80, 2.75, 2.15, 4.20
box('Is_f', (ix0, ix1), (.0175, .92), (iz1 - .05, iz1), 'gold_m', .0015); box('Is_bk', (ix0, ix1), (.0175, .92), (iz0, iz0 + .05), 'gold_m', .0015); box('Is_t', (ix0, ix1), (.87, .9205), (iz0 + .0505, iz1 - .0505), 'gold_m', .0015); box('Is_b', (ix0 + .02, ix1 - .30), (.0175, .87), (iz0 + .05, iz1 - .05), 'paint', .001)
for i in range(3): front('Is%d' % i, lambda u, v, h: (ix0 + .02 - h, v, u), iz0 + .06 + i * .643, iz0 + .06 + (i + 1) * .643, .08, .86, fr=.05, th=.018)
# барные стулья: чаша на латунных ножках
def stool(tag, x, z, yaw):
    M = Matrix.Translation((x, -z, 0)) @ Matrix.Rotation(math.radians(yaw), 4, 'Z'); ob = []; n, m = 56, 26; TH, V__ = np.meshgrid(np.linspace(-1, 1, n) * 2.15, np.linspace(0, 1, m)); hgt = .10 + .27 * np.clip(np.cos(TH / 2.15 * 1.45), 0, 1) ** .8
    for k, off in enumerate((0, .024)):
        R_a = (.215 + .030 * V__ ** 1.4) - off; P = np.stack([R_a * np.cos(TH), .665 + V__ * hgt, R_a * np.sin(TH)], -1); ob.append(gridmesh(tag + 's%d' % k, P, 'stool'))
    rim = [(P[-1, i, 0] + .012 * math.cos(TH[0, i]), P[-1, i, 1], P[-1, i, 2] + .012 * math.sin(TH[0, i])) for i in range(0, n, 3)]; ob.append(tube(tag + 'rim', rim, .0125, 'stool')); e = [[(P[j, i, 0] + .012 * math.cos(TH[0, i]), P[j, i, 1], P[j, i, 2] + .012 * math.sin(TH[0, i])) for j in range(0, m, 5)] for i in (0, n - 1)]; ob += [tube(tag + 'e%d' % i, q, .0125, 'stool') for i, q in enumerate(e)]
    ob.append(lathe(tag + 'c', [(0, 0), (.19, 0), (.212, .012), (.215, .035), (.200, .060), (.12, .072), (0, .074)], 'stool', 0, 0, .645, 72)); ob.append(lathe(tag + 'pl', [(0, 0), (.205, 0), (.205, .012), (0, .012)], 'brass_brushed', 0, 0, .632, 72))
    for i, (cx, cz) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))): ob.append(tube(tag + 'l%d' % i, [(cx * .13, .636, cz * .13), (cx * .165, .33, cz * .165), (cx * .20, .018, cz * .20)], .0105, 'brass_brushed'))
    r = .176 * 1.414; ob.append(tube(tag + 'ring', [(r * math.cos(t), .245, r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 25)[:-1]], .009, 'brass_brushed', cyclic=True))
    bpy.context.view_layer.update()
    for o in ob: o.matrix_world = M @ o.matrix_world
for i, z in enumerate((2.55, 3.18, 3.82)): stool('St%d' % i, 2.99, z, (4, -5, 7)[i])
# кофейные мелочи и зелень
lathe('Pt', [(0, 0), (.045, 0), (.052, .005), (.060, .08), (.058, .082), (.050, .07), (0, .068)], 'wal_p', 2.22, 2.62, .9205, 60); lathe('Pt2', [(0, 0), (.026, 0), (.030, .004), (.033, .075), (.031, .075), (.028, .006), (0, .006)], 'cer', 2.36, 2.70, .9205, 48); lathe('Pt3', [(0, 0), (.036, 0), (.040, .004), (.042, .05), (.040, .05), (.037, .006), (0, .006)], 'cer', 2.12, 2.70, .9205, 48)
g = N('herb'); p, ge, mx, tl, ad = (g.add('ShaderNode' + k) for k in ('BsdfPrincipled', 'NewGeometry', 'Mix', 'BsdfTranslucent', 'MixShader')); mx.data_type = 'RGBA'; mx.inputs[6].default_value, mx.inputs[7].default_value = lin('#2F4A22'), lin('#6C8A47'); g.link(ge.outputs['Random Per Island'], mx.inputs[0]); g.link(mx.outputs[2], p.inputs['Base Color']); g.link(mx.outputs[2], tl.inputs[0]); p.inputs['Roughness'].default_value = .45; ad.inputs[0].default_value = .3; g.link(p.outputs[0], ad.inputs[1]); g.link(tl.outputs[0], ad.inputs[2]); g.link(ad.outputs[0], g.out.inputs[0]); MAT['herb'] = g.m; TV, TF = [], []
for i in range(26):
    t, r = Rn.uniform(0, 6.28), Rn.uniform(.05, .17); b0 = np.array([2.22, .985, 2.62]); e0 = b0 + np.array([r * math.cos(t), Rn.uniform(.06, .20), r * math.sin(t)]); md = (b0 + e0) / 2 + np.array([0, .035, 0]); tube('Hs%d' % i, [tuple(b0), tuple(md), tuple(e0)], .0011, 'branch')
    for k in range(16):
        s_ = Rn.uniform(.35, 1.05); c = (1 - s_) ** 2 * b0 + 2 * s_ * (1 - s_) * md + s_ ** 2 * e0; u = Rn.normal(0, 1, 3) + (0, .5, 0); u /= np.linalg.norm(u); w_ = np.cross(u, Rn.normal(0, 1, 3)); w_ /= np.linalg.norm(w_); nn = np.cross(u, w_); L_, b_ = Rn.uniform(.018, .030), Rn.uniform(.007, .010); k0 = len(TV)
        TV += [tuple(c), tuple(c + u * L_ * .3 + w_ * b_ * .8 + nn * .002), tuple(c + u * L_ * .65 + w_ * b_ + nn * .003), tuple(c + u * L_), tuple(c + u * L_ * .65 - w_ * b_ + nn * .003), tuple(c + u * L_ * .3 - w_ * b_ * .8 + nn * .002)]; TF.append((k0, k0 + 1, k0 + 2, k0 + 3, k0 + 4, k0 + 5))
lm = bpy.data.meshes.new('Herb'); lm.from_pydata([(q[0], -q[2], q[1]) for q in TV], [], TF); lm.materials.append(MAT['herb']); sc.collection.objects.link(bpy.data.objects.new('Herb', lm))
# ---------------- подвесы: рифлёные белые капсулы вдоль острова
for i, (x, zc_, top) in enumerate(((2.19, 2.95, H), (2.40, 3.35, H + .20))):
    tube('Pn_r%d' % i, [(x, 2.05, zc_), (x, 2.8, zc_), (x, top - .05, zc_)], .0085, 'brass_brushed'); lathe('Pn_c%d' % i, [(0, 0), (.036, 0), (.038, .004), (.038, .085), (0, .088)], 'brass_brushed', x, zc_, top - .088, 56); lathe('Pn_h%d' % i, [(0, 0), (.022, 0), (.022, .06), (0, .06)], 'brass_brushed', x, zc_, 2.0, 40)
    nz_, nt = 160, 80; zz, tt = np.meshgrid(np.linspace(-.42, .42, nz_), np.linspace(0, 2 * math.pi, nt)); en = np.clip((.42 - np.abs(zz)) / .035, 0, 1) ** .5; r_ = (.052 + .0045 * np.abs(np.sin(zz * math.pi / .021))) * en; gridmesh('Pn_s%d' % i, np.stack([x + r_ * np.cos(tt), 1.955 + r_ * 1.25 * np.sin(tt), zc_ + zz], -1), 'ribglass'); light('Pn_l%d' % i, 'POINT', x, zc_, 1.83, 5, (1, .80, .56), shadow_soft_size=.08)
# трек
for n, x, z in (('a', (1.36, 1.385), (1.05, 6.6)), ('b', (1.36, 4.9), (1.05, 1.075))): box('Tk' + n, x, (H - .012, H + .002), z, 'black6', .001)
for i, (x, z) in enumerate((((1.363, 1.382), (2.0, 2.7)), ((1.363, 1.382), (3.6, 4.3)), ((2.5, 3.05), (1.053, 1.072)), ((3.9, 4.45), (1.053, 1.072)))): box('Tl%d' % i, x, (H - .016, H - .010), z, 'lin_w', .0005)
for i, (x, z, d) in enumerate(((1.372, 1.62, (-.5, .1)), (1.372, 3.15, (-.5, .1)), (1.372, 4.7, (.2, .2)), (1.95, 1.062, (0, -.45)), (3.55, 1.062, (0, -.45)))):
    v = Vector((d[0], d[1], -1)).normalized(); o = lathe('Sp%d' % i, [(0, 0), (.026, 0), (.028, .002), (.028, .095), (.026, .098), (.022, .09), (0, .08)], 'black6', 0, 0, 0, 40); o.matrix_world = Matrix.Translation((x, -z, H - .055)) @ v.to_track_quat('Z', 'Y').to_matrix().to_4x4(); tube('Spa%d' % i, [(x, H - .005, z), (x, H - .03, z), (x, H - .06, z)], .006, 'black6'); light('Spot_k%d' % i, 'SPOT', x + v.x * .11, z - v.y * .11, H - .055 - .11, 22, (1, .84, .66), aim=tuple(v), spot_size=math.radians(58), spot_blend=.85, shadow_soft_size=.02)
# ---------------- высокая дверь и панели
dx0, dx1, dh = 3.50, 4.30, 2.62
box('Dr', (dx0, dx1), (.005, dh), (.0, .03), 'wal', .002); box('Dr_t', (dx0, dx1), (dh + .02, 3.36), (.0, .03), 'wal', .002); Zd = WZF(.030)
for i, (v0, v1) in enumerate(((.13, .62), (.76, dh - .12))): sweep('DrP%d' % i, rect(dx0 + .10, dx1 - .10, v0, v1), P_BIG, Zd, 'wal_p'); sweep('DrQ%d' % i, rect(dx0 + .155, dx1 - .155, v0 + .055, v1 - .055), P_BIG, Zd, 'wal_p')
sweep('DrT', rect(dx0 + .10, dx1 - .10, dh + .13, 3.25), P_BIG, Zd, 'wal_p'); sweep('DrT2', rect(dx0 + .155, dx1 - .155, dh + .185, 3.195), P_THIN, Zd, 'wal_p')
for n, x, y in (('l', (dx0 - .13, dx0 - .004), (0, 3.52)), ('r', (dx1 + .004, dx1 + .13), (0, 3.52)), ('t', (dx0 - .004, dx1 + .004), (3.37, 3.52))): box('Dc' + n, x, y, (0, .055), 'wal', .004)
sweep('Dcm', [(dx1 + .10, 0), (dx1 + .10, 3.49), (dx0 - .10, 3.49), (dx0 - .10, 0)], [(0, 0), (0, .012), (.012, .016), (.03, .010), (.045, .012), (.05, 0)], WZF(.054), 'wal_p', closed=False)
tube('Dh', [(dx0 + .06, 1.02, .03), (dx0 + .06, 1.02, .075), (dx0 + .075, 1.02, .085), (dx0 + .13, 1.02, .087), (dx0 + .185, 1.02, .087)], .008, 'black6'); lathe('Dhr', [(0, 0), (.025, 0), (.025, .006), (0, .006)], 'black6', 0, 0, 0, 40).matrix_world = Matrix.Translation((dx0 + .06, -.030, 1.02)) @ Matrix.Rotation(math.pi / 2, 4, 'X')
BSK = [(0, 0), (0, .024), (.15, .024), (.158, .018), (.17, .018), (.185, .008), (.19, 0)]
for i, (pl, u0, u1) in enumerate(((WZ0, 4.44, W), (WZF(5.5), 0, .80), (WXL(.80), 4.62, 5.5), (WZF(4.62), 9, 9.1), (lambda u, v, h: (W - h, v, u), 2.15, 4.3))): sweep('Bsk%d' % i, [(u0, 0), (u1, 0)], BSK, pl, 'wallk', closed=False)
def pan(tag, pl, u0, u1, v0, v1): sweep(tag, rect(u0, u1, v0, v1), P_BIG, pl, 'wallk'); sweep(tag + 'i', rect(u0 + .05, u1 - .05, v0 + .05, v1 - .05), P_BIG, pl, 'wallk'); sweep(tag + 'j', rect(u0 + .14, u1 - .14, v0 + .14, v1 - .14), P_THIN, pl, 'wallk')
pan('Pw1', WZ0, 4.56, 5.40, .32, 3.40); pan('Pw2', WZ0, 5.52, 6.30, .32, 3.40); pan('Pp1', WZF(5.5), .06, .74, .32, 2.95); crown('CrP', [(.0, 5.5), (.80, 5.5), (.80, 4.62)][::-1], yT - .01, 'wallk')
for i in range(int(.80 / st)): box('RbP%d' % i, (i * st, i * st + .022), (yT + .075, H), (5.488, 5.512), 'wallk', .006)
put('Plant', imp(find('abo_planter_stand')), 5.6, 1.2, fit=True) if False else None
light('Sun', 'SUN', 0, 0, 5, 8, (1, .80, .56), angle=math.radians(.7)); o = light('Fillk', 'AREA', W - .1, 4.5, 1.8, 30, (1, .95, .88), aim=(-1, 0, 0), shape='RECTANGLE', size=5, size_y=2.4); o.visible_camera = o.visible_glossy = False
bpy.ops.wm.save_as_mainfile(filepath=a['out'], compress=False); print('объектов', len(bpy.data.objects)); print('ГОТОВО', round(time.time() - T0, 1), 'с')
