# -*- coding: utf-8 -*-
"""Спальня Kalit, версия 6: просторная, ширма с графичной тканью, бронза, своя кровать, плед «ёлочкой», каменный блок с ТВ и огнём.
План: изголовье у z=0, окно в пол на левой стене x=0, камера у z≈6. run.ps1 kalit_master.py <лог> out=…"""
import os
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kalit_base.py'), encoding='utf-8').read(), 'kalit_base.py', 'exec'))
sr = R_('kalit_living.py'); br = R_('kalit_bedroom.py'); W, D, H = 6.6, 7.4, 3.6; Rn = np.random.default_rng(8)
exec(compile(part(sr, 'def flame(', "MAT['alab']"), 'fl', 'exec')); exec(compile(part(sr, 'def knit(', "MAT['weave6'], MAT"), 'kn', 'exec')); exec(compile(part(sr, 'def gridmesh(', '# ------------------------------------------------------------------ коробка'), 'lv', 'exec'))
b0_ = R_('kalit_base.py'); exec(compile(part(b0_, "g = N('ink')", "MAT['velvet_graph']").replace('g.uv(1.5)', 'g.uv(1.35)'), 'ink', 'exec'))
exec(compile(part(br, 'def screen(', "screen('Head_fabric'"), 'sc', 'exec')); exec(compile(part(br, 'def prism(', 'NX = '), 'pr', 'exec')); exec(compile(part(br, 'def bench(', 'bench(BX'), 'be', 'exec')); exec(compile(part(br, 'def jute(', 'jute(.16').replace('[.62, .50, .34]', '[.74, .65, .50]').replace('[.80, .71, .55]', '[.90, .83, .70]').replace('[.36, .27, .18]', '[.60, .50, .37]'), 'ju', 'exec'))
WL_ = lambda u, v, h: (h, v, u); WRR = lambda u, v, h: (W - h, v, u); CL = lambda y: (lambda u, v, h: (u, y - h, v))
MAT['wallm'] = lime('wallm', '#CFC8BE', '#D7D0C6', tile=2.8, bump=.00012, grain=.06, amp=.5); MAT['trimm'] = plain('trimm', '#D2CBC1', .4, .55, 1.2); MAT['ceilm'] = plain('ceilm', '#DAD3C9', .7, .85, 1.4); MAT['black6'] = plain('black6', '#0E0D0C', .35, .5, .5); MAT['pane6'] = thin_glass('pane6')
MAT['mirb'] = plain('mirb', '#877A6F', .015, .03, 2.0, metal=1); MAT['bronze6'] = plain('bronze6', '#6B5747', .26, .42, 1.6, metal=1); MAT['tulle6'] = curtain('tulle6', '#F2ECE2', .55, .40); MAT['drape6'] = curtain('drape6', '#7D6E60', .14)
MAT['suede'] = cloth4('suede', 'velour_velvet', .6, '#A79D92', bump=.0003, sheen=.35, rough=.9, nap=.12, gray=.13); MAT['creamv'] = cloth4('creamv', 'velour_velvet', .5, '#D9CBB6', bump=.0003, sheen=.3, rough=.85, nap=.08, gray=.13); MAT['slate'] = cloth4('slate', 'velour_velvet', .4, '#434B52', bump=.0004, sheen=.8, sr=.3, rough=.8, nap=.2, gray=.13)
MAT['cot'] = fabric('cot', 'rough_linen', '#EFEBE4', .30, .0004, 1.6); MAT['graph'] = cloth4('graph', 'velour_velvet', .5, '#1F2326', bump=.0004, sheen=.6, rough=.8, nap=.18, gray=.13); MAT['herr'] = knit('herr', '#C9C3B9', .021, True, .0016, lo=.018, hard=.80); MAT['flame6'] = flame()
MAT['floorw'] = wood('floorw', 'white_oak_veneer', 1.25, (.40, .285, .205), rot=0, sat=.75, gamma=1.3, r=(.30, .50), ns=1.0, island=False); MAT['walp'] = wood('walp', 'black_walnut_veneer_02', 1.2, (.74, .56, .43), rot=0, sat=.8, gamma=1.1, r=(.3, .46), ns=.5, island=False); MAT['gl6'] = real_glass('gl6', lin('#FFFFFF')); MAT['smokeg'] = real_glass('smokeg', lin('#FBF0DC')); MAT['ledc'] = glow('ledc', '#FFD6A0', 5)
# ---------------- коробка: пол-доска, окно в пол
V_, F_, U_ = [], [], []; pw, pl = .21, 2.2; me = None
for i in range(int(W / pw) + 1):
    zz = -(i * 1.37) % pl - pl
    while zz < D:
        k = len(V_); xa, xb = i * pw + .0009, (i + 1) * pw - .0009; V_ += [(xa, 0, zz + .0009), (xb, 0, zz + .0009), (xb, 0, zz + pl - .0009), (xa, 0, zz + pl - .0009)]; F_.append((k, k + 3, k + 2, k + 1)); u0, v0 = Rn.uniform(0, 1.2, 2); U_ += [(u0, v0), (u0, v0 + pl), (u0 + pw, v0 + pl), (u0 + pw, v0)]; zz += pl
me = bpy.data.meshes.new('FloorW'); me.from_pydata([(p[0], -p[2], p[1]) for p in V_], [], F_); uv = me.uv_layers.new(name='UVMap'); [setattr(uv.data[i], 'uv', q) for i, q in enumerate(U_)]; me.materials.append(MAT['floorw']); sc.collection.objects.link(bpy.data.objects.new('FloorW', me)); box('Sub', (-.2, W), (-.2, -.0015), (-.2, D), 'black6', .0005)
wz0, wz1 = .95, 4.6
for n, x, y, z in (('W0', (-.2, W + .2), (0, H + .3), (-.2, 0)), ('WL1', (-.25, 0), (0, H + .3), (0, wz0)), ('WL2', (-.25, 0), (0, H + .3), (wz1, D)), ('WL3', (-.25, 0), (2.95, H + .3), (wz0, wz1)), ('WL4', (-.25, 0), (0, .22), (wz0, wz1)), ('WR', (W, W + .2), (0, H + .3), (0, D)), ('WB', (-.2, W + .2), (0, H + .3), (D, D + .2))): box(n, x, y, z, 'wallm', .0005)
box('Ceil', (-.2, W + .2), (H, H + .2), (-.2, D + .2), 'ceilm', .0005)
for n, y, z in (('a', (.22, 2.95), (wz0, wz0 + .06)), ('b', (.22, 2.95), (wz1 - .06, wz1)), ('c', (.22, .28), (wz0, wz1)), ('d', (2.89, 2.95), (wz0, wz1)), ('e', (.22, 2.95), (2.74, 2.82))): box('Wf' + n, (-.16, -.09), y, z, 'black6', .003)
gridmesh('Glass_w', np.array([[(-.12, .22, wz0), (-.12, .22, wz1)], [(-.12, 2.95, wz0), (-.12, 2.95, wz1)]], float), 'pane6', smooth=False)
drape('Tul1', .95, 2.05, .14, .012, H - .16, 'tulle6', .09, .036, 13, plane='x'); drape('Tul2', 3.95, 4.75, .14, .012, H - .16, 'tulle6', .09, .036, 14, plane='x'); drape('Dra1', .18, 1.05, .27, .010, H - .16, 'drape6', .115, .052, 15, plane='x'); drape('Dra2', 4.5, 5.35, .27, .010, H - .16, 'drape6', .115, .052, 16, plane='x')
box('Pelm', (.385, .40), (H - .30, H), (.0, D), 'ceilm', .001)
# карниз с лепниной
CP = [(.40, 0), (W, 0), (W, D), (.40, D)]; K_ = 1.9; sweep('Cornice', CP, [(d * K_, h * K_) for d, h in corn], CL(H - .0005), 'trimm'); ornament('Orn1', CP, .037 * K_, .0605 * K_, H, 'trimm', .070, (.030, .026, .036)); ornament('Orn2', CP, .063 * K_, .0465 * K_, H, 'trimm', .019, (.0085, .0085, .0085)); ornament('Orn3', CP, .037 * K_, .0605 * K_ + .034, H, 'trimm', .044, (.006, .010, .012))
for i, x in enumerate((1.75, 4.95)): box('Slot%d' % i, (x - .014, x + .014), (H - .001, H + .004), (1.2, 5.6), 'black6', .0003)
for i, (x, z) in enumerate(((1.75, 1.6), (1.75, 3.0), (4.95, 1.6), (4.95, 3.0), (4.95, 4.6))): lathe('Sp%d' % i, [(0, 0), (.018, 0), (.019, .002), (.019, .075), (0, .078)], 'black6', x, z, H - .078, 32); light('Spot_m%d' % i, 'SPOT', x, z, H - .09, 20, (1, .84, .66), aim=(0, -.05, -1), spot_size=math.radians(56), spot_blend=.9, shadow_soft_size=.02)
# стена изголовья: белые пилястры слева, бронзовое зеркало справа
for i, x in enumerate((.50, 1.05, 1.60)):
    for j in range(3): sweep('Pil%d%d' % (i, j), rect(x + j * .055, x + .40 - j * .055, .25 + j * .055, 3.28 - j * .055), P_BIG if j < 2 else P_THIN, WZ0, 'trimm')
box('Mir_h', (2.12, W - .35), (.0, 3.30), (.001, .012), 'mirb', .001)
for i, y in enumerate((2.86,)): box('Mir_l%d' % i, (2.12, W - .35), (y, y + .010), (.012, .022), 'bronze_dark', .001)
for i, x in enumerate((2.115, 3.55, 5.0, W - .355)): box('Mir_v%d' % i, (x, x + .010), (.0, 3.30), (.012, .022), 'bronze_dark', .001)
o = light('HeadCove', 'AREA', 1.3, .06, 3.33, 14, (1, .76, .50), aim=(0, 0, 1), shape='RECTANGLE', size=1.7, size_y=.04); o.visible_camera = o.visible_glossy = False
sweep('Base0', [(.02, 0), (.95, 0)], base_, WZ0, 'trimm', closed=False); sweep('Base1', [(.02, 0), (wz0, 0)], base_, WL_, 'trimm', closed=False)
# ширма
sx0, sx1, SC_ = .98, 5.62, (.98 + 5.62) / 2; pts = [(sx0, .95), (sx0, .62)] + [(sx0 + .42 * (1 - math.cos(t)), .62 - .42 * math.sin(t)) for t in np.linspace(0, math.pi / 2, 16)[1:]]; pts = pts + [(2 * SC_ - x, z) for x, z in reversed(pts)]
hy0, hy1 = 1.30, 2.62; screen('Head_fabric', hy0, hy1, .085, 'ink', .026, .018); screen('Head_bronze', .10, hy0 - .004, .055, 'bronze6', .004); screen('Head_plinth', 0, .10, .04, 'bronze_dark', .002); screen('Head_trim', hy0 - .010, hy0 + .004, .092, 'bronze_dark', .003)
o = light('HeadLED', 'AREA', SC_, .30, 1.285, 16, (1, .74, .46), aim=(0, .3, -1), shape='RECTANGLE', size=4.0, size_y=.012); o.visible_camera = o.visible_glossy = False
# ---------------- кровать
BX = SC_; bw = 1.90; bx0, bx1, bz0, bz1 = BX - bw / 2, BX + bw / 2, .42, 2.62
pad('Bed_base', (bx0 - .05, bx1 + .05), (.05, .33), (bz0, bz1 + .05), r=.045, mat='suede', seed=60, wr=.0012); pad('Bed_mat', (bx0, bx1), (.325, .60), (bz0 + .02, bz1), r=.07, crown=.012, mat='creamv', seed=61, wr=.002, n=110, tuft=[(bx0 + .10 + i * (bw - .2) / 8, y, bz1, .011, .022) for i in range(9) for y in np.linspace(.35, .57, 8)]); pad('Bed_head', (bx0 - .16, bx1 + .16), (.05, 1.06), (.25, .43), r=.055, mat='suede', seed=62, wr=.0015); box('Bed_ft', (bx0 + .05, bx1 - .05), (0, .06), (bz0 + .1, bz1 - .06), 'black6', .002)
for i in range(0): x = 0; tube('Bed_sm%d' % i, [(x, .345, bz1 + .0015), (x, .46, bz1 + .003), (x, .575, bz1 - .012)], .0028, 'creamv')
def cover(name, x0, x1, z0, z1, y, drop, mat, wr, seed, r=.07, step=.0125, lift=.012, dirz=1.0, foot=0.0):
    """Ткань на кровати: лежит сверху, свисает по бокам, складки тянутся поперёк и по диагонали."""
    hw = (x1 - x0) / 2; cx = (x0 + x1) / 2; S_ = np.linspace(-hw - drop, hw + drop, int(2 * (hw + drop) / step)); Z = np.linspace(z0, z1, int((z1 - z0) / step)); S, Zz = np.meshgrid(S_, Z); a_ = np.abs(S); L1 = hw - r; q = np.clip((a_ - L1) / (r * math.pi / 2), 0, 1) * math.pi / 2; X = np.minimum(a_, L1) + r * np.sin(q); Y = y - r * (1 - np.cos(q)) - np.maximum(a_ - L1 - r * math.pi / 2, 0)
    f1 = fbm(S * .9, Zz * dirz, seed, 5, 1.3); rd = 1 - np.abs(fbm(S * .7 + .25 * Zz, Zz * 1.1, seed + 1, 4, 1.7)); w = wr * (.55 * f1 + .9 * np.clip(rd, 0, 1) ** 3); hang = np.clip((a_ - hw) / max(drop, 1e-3), 0, 1); X = X + lift + hang * (.022 + .020 * np.sin(Zz * 17 + 2 * f1 + seed)) + np.where(q > 1.2, w * .8, 0); Y = Y + lift + np.where(q < 1.2, np.maximum(w, -.004), 0); e = np.minimum(Zz - z0, z1 - Zz); Y = Y - .010 * np.exp(-(e / .012) ** 2) * (hang <= 0)
    P = np.stack([cx + np.sign(S) * X, Y, Zz + .010 * fbm(S, Zz, seed + 3, 3, .8)], -1); o = gridmesh(name, P, mat, uv=np.stack([S, Zz], -1)); m = o.modifiers.new('s', 'SOLIDIFY'); m.thickness, m.offset = .006, 0; return P
cover('Duvet', bx0, bx1, .62, 2.02, .612, .20, 'cot', .030, 70, lift=.022); cover('DuvFold', bx0, bx1, .98, 1.30, .650, .17, 'cot', .020, 75, lift=.022); Pt = cover('Throw', bx0, bx1, 1.62, 2.30, .640, .40, 'herr', .012, 80, lift=.034); cover('Throw2', bx0, bx1, 1.70, 1.96, .652, .385, 'herr', .012, 84, lift=.040)
for side in (0, -1):                                                 # бахрома пледа
    for j in range(0, Pt.shape[0], 1):
        p = Pt[j, side]; tube('Fr%d_%d' % (side, j), [tuple(p), (p[0] + Rn.normal(0, .004), p[1] - .025, p[2] + Rn.normal(0, .003)), (p[0] + Rn.normal(0, .007), p[1] - .055, p[2] + Rn.normal(0, .006))], .0016, 'graph' if j % 2 else 'cot')
for i, (s_, x, y, z, yw, tl, m, sy, th_) in enumerate(((.70, BX - .47, .845, .56, 3, -16, 'graph', .68, .17), (.70, BX + .47, .845, .56, -3, -16, 'graph', .68, .17), (.70, BX - .44, .820, .76, 5, -30, 'cot', .66, .19), (.70, BX + .46, .820, .76, -4, -30, 'cot', .66, .19), (.30, BX + .02, .780, .95, 8, -34, 'graph', 1, .11))): pillow('Pl%d' % i, s_, x, y, z, yw, tl, m, 90 + i, th=th_, sy=sy)
# ---------------- слева полка с вазой, справа камень и лампа
box('Nl', (1.10, bx0 - .20), (.44, .52), (.30, .86), 'white_stone', .006); box('Nlb', (1.16, bx0 - .26), (.10, .16), (.30, .82), 'bronze_dark', .003)
nx = 1.52; put('NB0', imp(find('y3d_book_art')), nx - .10, .62, y=.52, yaw=12, scale=.8, fit=True); put('NB1', imp(find('y3d_book_a')), nx - .10, .62, y=.552, yaw=-6, scale=.72, fit=True); vx, vz = nx + .32, .58
lathe('Vase', [(0, 0), (.045, 0), (.075, .03), (.090, .075), (.080, .125), (.045, .16), (.030, .185), (.034, .205), (.031, .205), (.027, .185), (.042, .158), (.076, .124), (.086, .075), (.072, .033), (0, .010)], 'smokeg', vx, vz, .52, 72)
bl = part(br, 'ico = [', "mesh_obj('Blooms'"); T = .52; NZ = vz + .06; x = vx + .10; RB = np.random.default_rng(12); bv, bf = [], []; bl = bl.replace('range(9)', 'range(15)').replace('RB.uniform(.05, .17)', 'RB.uniform(.06, .24)').replace('RB.uniform(.38, .56)', 'RB.uniform(.42, .70)').replace('.0028, .0052', '.006, .0125').replace('NZ - .06', 'NZ - .06').replace('max(e_[2], .34)', 'max(e_[2], .40)').replace('max(w_[2], .31)', 'max(w_[2], .36)'); exec(compile(bl, 'bl', 'exec')); mesh_obj('Blooms', bv, bf, 'bloom', sharp=180)
for i, (dx, dz, h) in enumerate(((-.16, .0, .16), (-.05, .06, .12))): lathe('Cn%d' % i, [(0, 0), (.032, 0), (.034, .004), (.012, .02), (.012, .05), (.030, .062), (.030, .068), (0, .068)], 'smokeg', nx + dx, .60 + dz, .582, 48); lathe('Cw%d' % i, [(0, 0), (.022, 0), (.022, h * .55), (.018, h * .56), (0, h * .55)], 'candle', nx + dx, .60 + dz, .650, 40)
rx = bx1 + .56; prism('Nr', rx, .72, 0, .50, .56, .54, 'grey_stone', .07, .02); T = .5405; NZ = .74; NX = (0, rx - .02); la = part(br, "prof = [(0, 0), (.062, 0)", "light('LampShade'").replace('.205, .262), (.2045, .262), (.095, .458), (.0955, .458)', '.255, .262), (.2545, .262), (.085, .500), (.0855, .500)').replace('(.262, .2052), (.458, .0955)', '(.262, .2552), (.500, .0855)'); x = rx - .02; exec(compile(la, 'la', 'exec')); light('LampShade', 'POINT', x + .02, NZ - .02, T + .36, 16, (1, .72, .45), shadow_soft_size=.03)
# ---------------- подвесы-цилиндры
def cyl(nm, r0, r1, x0, x1, mat, cx, cz, cy):
    o = lathe(nm, [(r0, x0), (r1, x0), (r1, x1), (r0, x1), (r0, x0)] if r0 else [(0, x0), (r1, x0), (r1, x1), (0, x1)], mat, 0, 0, 0, 72); o.matrix_world = Matrix.Translation((cx, -cz, cy)) @ Matrix.Rotation(math.pi / 2, 4, 'Y')
for i, (cx, cz, cy, L_) in enumerate(((1.28, 1.05, 1.52, .86), (1.72, .82, 1.80, .80))):
    cyl('Pc%d_g' % i, .058, .062, .012, L_ - .012, 'smokeg', cx - L_ / 2, cz, cy); cyl('Pc%d_r' % i, 0, .013, .014, L_ - .014, 'led_down', cx - L_ / 2, cz, cy)
    for k, (u0, u1) in enumerate(((0, .022), (L_ / 3 - .004, L_ / 3 + .004), (2 * L_ / 3 - .004, 2 * L_ / 3 + .004), (L_ - .022, L_))): cyl('Pc%d_b%d' % (i, k), 0 if k in (0, 3) else .0622, .066, u0, u1, 'black6', cx - L_ / 2, cz, cy)
    for dx in (-.25, .25): tube('Pc%d_w%.1f' % (i, dx), [(cx + dx, cy + .062, cz), (cx + dx, 2.7, cz), (cx + dx, H, cz)], .0016, 'black6'); lathe('Pc%d_c%.1f' % (i, dx), [(0, 0), (.022, 0), (.022, .035), (0, .035)], 'black6', cx + dx, cz, H - .035, 32)
    light('Pc%dL' % i, 'POINT', cx, cz + .1, cy - .12, 6, (1, .76, .48), shadow_soft_size=.08)
# ---------------- пуф, ковёр, ТВ-блок, уголок
MAT['velvet_graph'] = MAT['slate']; MAT['gst'] = stone('gst', 'calacatta', .9, rot=50, gamma=2.4, mul=(.40, .385, .37), sat=.5, r=(.05, .16)); bpy.data.objects['Nr'].data.materials[0] = MAT['gst']; bench(BX - .05, 3.36, 2.05, .62, .44); jute(.95, 5.75, 1.65, 4.75, .034)
box('Tv_s', (1.9, 4.7), (.85, 2.45), (6.55, 6.61), 'white_stone', .003); box('Tv_t', (2.35, 4.25), (1.12, 2.18), (6.515, 6.549), 'screen', .003); box('Tv_c', (1.9, 4.7), (.18, .44), (6.35, 6.85), 'bronze_dark', .004); box('Tv_w', (.41, W), (.0, H - .2), (D - .03, D - .001), 'walp', .001); [tube('Tv_r%d' % i, [(x, 0, 6.64), (x, 1.8, 6.64), (x, H, 6.64)], .014, 'bronze6') for i, x in enumerate((2.0, 4.6))]
for i, z in enumerate((6.52, 6.60, 6.68)): gridmesh('Flame%d' % i, np.stack([np.stack([np.linspace(2.3, 4.3, 70), np.full(70, y), np.full(70, z)], -1) for y in np.linspace(.445, .70, 12)]), 'flame6')
[light('FireL%d' % i, 'POINT', x, 6.5, .58, 4, (1, .5, .2), shadow_soft_size=.06) for i, x in enumerate((2.6, 3.3, 4.0))]
box('Van', (W - .50, W - .02), (.68, .86), (.75, 2.15), 'creamv', .03); prism('Vpf', W - .75, 1.45, 0, .46, .40, .42, 'slate', .09, .05); sweep('Vm', rect(1.05, 1.85, 1.02, 2.75), [(0, 0), (0, .03), (.014, .03), (.014, 0)], WRR, 'bronze6'); box('Vmg', (W - .018, W - .008), (1.03, 2.74), (1.06, 1.84), 'steel_mirror' if 'steel_mirror' in MAT else 'bronze_mirror', .002)
door('DoorM', WRR, 4.90, 5.80, 1)
light('Sun', 'SUN', 0, 0, 5, 8, (1, .86, .68), angle=math.radians(.8)); o = light('Fillm', 'AREA', 3.4, 6.2, 2.6, 14, (1, .94, .86), aim=(0, 1, -.25), shape='RECTANGLE', size=4.5, size_y=1.6); o.visible_camera = o.visible_glossy = False
bpy.ops.wm.save_as_mainfile(filepath=a['out'], compress=False); print('объектов', len(bpy.data.objects)); print('ГОТОВО', round(time.time() - T0, 1), 'с')
