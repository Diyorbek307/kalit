# -*- coding: utf-8 -*-
"""Прихожая Kalit. План: x 0…2.4, z 0…3.6. Вход в торце z=0, проём в гостиную на z=3.6. run.ps1 kalit_hall.py <лог> out=…"""
import os
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kalit_base.py'), encoding='utf-8').read(), 'kalit_base.py', 'exec'))
W, D = 2.4, 3.6
WXR = lambda u, v, h: (W - h, v, u); WZD = lambda u, v, h: (u, v, D - h); MAT['silver'] = plain('silver', '#E8EAEB', .004, .012, 1.5, metal=1); MAT['leather'] = plain('leather', '#6A4A33', .38, .6, .4); MAT['wool_coat'] = fabric('wool_coat', 'wool_boucle' if os.path.exists(s4('wool_boucle', 'diff')) else 'rough_linen', '#7A6A57', .5, .0012, 2.0); MAT['wool_coat2'] = fabric('wool_coat2', 'rough_linen', '#2E3136', .5, .0010, 2.0)
for n, x, y, z in (('W0', (-.2, W + .2), (0, 3), (-.2, 0)), ('WL', (-.2, 0), (0, 3), (0, D)), ('WR', (W, W + .2), (0, 3), (0, D)), ('WDa', (-.2, .55), (0, 3), (D, D + .2)), ('WDb', (1.85, W + .2), (0, 3), (D, D + .2)), ('WDt', (.55, 1.85), (2.4, 3), (D, D + .2)), ('Ceil', (-.2, W + .2), (H, 3), (-.2, D + .2)),
                   ('Back', (-1.2, W + 1.2), (0, 3), (D + 3.4, D + 3.6)), ('BackL', (-1.4, -1.2), (0, 3), (D + .2, D + 3.6)), ('BackR', (W + 1.2, W + 1.4), (0, 3), (D + .2, D + 3.6)), ('BackC', (-1.4, W + 1.4), (H, 3), (D + .2, D + 3.6))):
    box(n, x, y, z, 'ceil_neo' if 'C' in n else 'wall_neo', .0002)
sh0 = bpy.data.meshes.new('Shell'); sh0.from_pydata([(-1.4, .2, 0), (W + 1.4, .2, 0), (W + 1.4, -D - 3.6, 0), (-1.4, -D - 3.6, 0)], [], [(0, 3, 2, 1)]); sh0.uv_layers.new(name='UVMap'); sh0.materials.append(MAT['floor']); sc.collection.objects.link(bpy.data.objects.new('Shell', sh0))
parquet(x1=W + 1.2, z1=D + 3.4) if True else None
# мраморный коврик у входа с чёрной каймой
box('Ent', (.02, W - .02), (-.01, .0165), (.02, 1.25), 'nero', .0006); box('Ent2', (.14, W - .14), (0, .0171), (.14, 1.13), 'cala_floor', .0004); box('Ent3', (.02, W - .02), (0, .0174), (1.25, 1.262), 'brass_brushed', .0004)
door('DoorIn', WZ0, .75, 1.65, 1)
box('DD_back', (.5, 1.9), (0, 2.45), (D - .0005, D + .02), 'oakv_plain', .0002); door('DLiv1', WZD, .55, 1.198, 1); door('DLiv2', WZD, 1.202, 1.85, -1)
for n_ in ('DLiv1_case', 'DLiv2_case'):                                  # у двустворчатой двери один общий наличник
    bpy.data.objects.remove(bpy.data.objects[n_])
sweep('DLiv_case', [(1.85, 0), (1.85, 2.25), (.55, 2.25), (.55, 0)], cas, WZD, 'oakv', closed=False)
for i, (pl, u0, u1) in enumerate(((WZ0, .02, .66), (WZ0, 1.74, W - .02), (WX0, 2.02, D - .01), (WXR, .02, 2.46), (WXR, 3.54, D - .01), (WZD, .01, .46), (WZD, 1.94, W - .01))):
    sweep('Base%d' % i, [(u0, 0), (u1, 0)], base_, pl, 'trim', closed=False)
door('DBath', WXR, 2.55, 3.45, -1)
for i, (pl, u0, u1, v0, v1) in enumerate(((WXR, .10, .82, .22, 2.5), (WXR, .92, 2.42, .22, 2.5), (WX0, 2.14, 3.48, .22, 2.5), (WZ0, .10, .60, .22, 2.5), (WZ0, 1.80, 2.30, .22, 2.5))):
    panel('WP%d' % i, pl, u0, u1, v0, v1, 'trim')
CPB = [(0, 0), (W, 0), (W, D), (0, D)]; sweep('Cornice', CPB, corn, CEI(2.7995), 'trim_white'); ornament('Corn_ova', CPB, .037, .0605, 2.7995, 'trim_white'); ornament('Corn_bead', CPB, .063, .0465, 2.7995, 'trim_white', .0092, (.0042, .0042, .0042)); sweep('CeilRing', rect(.36, W - .36, .36, D - .36), P_OUT, CEI(2.7995), 'trim_white')
# шкаф: бронзовые зеркала и дуб
box('Wr_core', (.001, .60), (.0, 2.62), (.02, 2.0), 'smoke_oak', .001); box('Wr_side', (.001, .619), (.0, 2.62), (2.0, 2.014), 'oakv', .001); box('Wr_top', (.001, .612), (2.62, 2.66), (.01, 2.012), 'oakv_plain', .003)
for i in range(4):
    z0, z1 = .022 + i * .4945, .022 + (i + 1) * .4945 - .003; w = lambda u, v, h: (.60 + h, v, u)
    box('Wr_d%d' % i, (.600, .620), (.09, 2.612), (z0, z1), 'oakv', .0012)
    if i in (1, 2):
        box('Wr_m%d' % i, (.6195, .6225), (.16, 2.54), (z0 + .055, z1 - .055), 'bronze_mirror', .001); sweep('Wr_f%d' % i, rect(z0 + .05, z1 - .05, .155, 2.545), [(0, 0), (0, .006), (.006, .006), (.006, 0)], lambda u, v, h: (.62 + h, v, u), 'brass_brushed')
    else:
        sweep('Wr_p%d' % i, rect(z0 + .07, z1 - .07, .17, 2.53), P_BIG, lambda u, v, h: (.62 + h, v, u), 'oakv')
    hz = z1 - .028 if i % 2 == 0 else z0 + .028; tube('Wr_h%d' % i, [(.645, 1.0, hz), (.645, 1.2, hz), (.645, 1.42, hz)], .006, 'brass_brushed'); [tube('Wr_hh%d_%d' % (i, k), [(.618, y, hz), (.632, y, hz), (.645, y, hz)], .0045, 'brass_brushed') for k, y in enumerate((1.03, 1.39))]
box('Wr_plinth', (.001, .585), (0, .088), (.02, 2.0), 'bronze_dark', .001)
# консоль с аркой-зеркалом справа
cz = 1.67
box('Con_top', (W - .36, W - .012), (.80, .835), (cz - .60, cz + .60), 'viola', .005)
for i, z in enumerate((cz - .40, cz + .40)):
    for k in range(9):
        t = math.pi * 2 * k / 9; tube('Con_l%d_%d' % (i, k), [(W - .185 + .075 * math.cos(t), .02, z + .075 * math.sin(t)), (W - .185 + .075 * math.cos(t), .4, z + .075 * math.sin(t)), (W - .185 + .075 * math.cos(t), .80, z + .075 * math.sin(t))], .0225, 'oakv_plain')
    lathe('Con_b%d' % i, [(0, 0), (.112, 0), (.112, .018), (.106, .022), (0, .022)], 'brass_brushed', W - .185, z, .0135, 64)
def arch(name, z0, z1, y0, ys, h0, h1, mat):
    r = (z1 - z0) / 2; c = (z0 + z1) / 2; P = [(z0, y0), (z1, y0)] + [(c + r * math.cos(t), ys + r * math.sin(t)) for t in np.linspace(0, math.pi, 49)]; m = len(P); V_ = [(W - h, y, z) for h in (h0, h1) for z, y in P]
    return mesh_obj(name, V_, [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)] + [tuple(range(m)), tuple(range(m, 2 * m))], mat, sharp=40)
arch('Mir_f', cz - .43, cz + .43, .97, 1.86, .012, .034, 'brass_brushed'); arch('Mir_g', cz - .418, cz + .418, .982, 1.86, .0342, .0355, 'silver')
for i, z in enumerate((cz - .58, cz + .58)):
    tube('Sc_r%d' % i, [(W - .010, 1.72, z), (W - .018, 1.72, z), (W - .026, 1.72, z)], .034, 'brass_brushed'); tube('Sc_a%d' % i, [(W - .02, 1.72, z), (W - .07, 1.72, z), (W - .095, 1.72, z)], .006, 'brass_brushed'); lathe('Sc_s%d' % i, [(.052, 0), (.0515, 0), (.0515, .20), (.052, .20)], 'shade', W - .095, z, 1.68, 72); lathe('Sc_b%d' % i, [(0, .05), (.012, .05), (.016, .08), (.014, .12), (0, .13)], 'led_down', W - .095, z, 1.68, 32)
    light('ScL%d' % i, 'POINT', W - .095, z, 1.79, 5, (1, .74, .47), shadow_soft_size=.03)
put('C_vase', imp(find('abo_vases_totem')), W - .19, cz + .36, y=.835, scale=.6, fit=True); put('C_book', imp(find('y3d_book_art')), W - .19, cz - .26, y=.835, yaw=84, scale=.8, fit=True)
lathe('C_bowl', [(0, 0), (.04, 0), (.044, .004), (.085, .036), (.105, .058), (.103, .060), (.082, .040), (.04, .010), (0, .009)], 'nero', W - .19, cz - .02, .8355, 80); tube('Key_ring', [(W - .19 + .02 * math.cos(t), .850, cz - .02 + .02 * math.sin(t)) for t in np.linspace(0, 6.28, 13)[:-1]], .0012, 'steel', cyclic=True)
# банкетка и пальто
put('Bench', imp(find('abo_bench_hall')), .26, 2.80, face=(1, 0), fit=True)
put('Art', imp(find('abo_art_sand')), .012, 2.80, y=1.25, face=(1, 0), scale=.9, fit=True) if a.get('art') else None
for i, z in enumerate((2.44, 2.68, 2.92, 3.16)):
    tube('Hk%d' % i, [(.006, 1.72, z), (.012, 1.72, z), (.018, 1.72, z)], .020, 'brass_brushed'); tube('Hka%d' % i, [(.012, 1.72, z), (.05, 1.715, z), (.066, 1.735, z)], .006, 'brass_brushed', [1, 1, 1.4])
box('Rug_bind', (.80, 1.62), (.0165, .0215), (1.62, 3.32), 'rug_bind', .002); box('Rug_h', (.83, 1.59), (.02, .026), (1.65, 3.29), 'ink', .002)
for i, (x, z) in enumerate(((1.2, .62), (1.2, 1.75), (1.2, 2.85))):
    lathe('Dl%d' % i, [(0, 0), (.038, 0), (.040, -.002), (.040, -.090), (.036, -.092), (.034, -.086), (.024, -.05), (0, -.05)], 'black_metal', x, z, 2.7995, 64); lathe('DlL%d' % i, [(0, 0), (.022, 0)], 'led_down', x, z, 2.746, 32); light('Spot_h%d' % i, 'SPOT', x, z, 2.70, 22, warm, aim=(0, 0, -1), spot_size=math.radians(84), spot_blend=.8, shadow_soft_size=.02)
o = light('Fill', 'AREA', W / 2, 1.6, 2.74, 26, (1, .90, .78), shape='RECTANGLE', size=1.4, size_y=2.6); o.visible_camera = o.visible_glossy = False
switch(1.74, .0, .98, (0, 1), 2) if False else None
bpy.ops.wm.save_as_mainfile(filepath=a['out'], compress=False); print('объектов', len(bpy.data.objects)); print('ГОТОВО', round(time.time() - T0, 1), 'с')
