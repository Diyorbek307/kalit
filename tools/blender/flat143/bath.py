# общая ванная 7,1 м² и санузел с постирочной 5,1 м²
DK[0] = 34; fill('t0', 11.6, 13.4, 2.6, 4.4, 24); fill('w0', 11.6, 13.0, .5, 1.8, 18); tiles('Floor_bth', ROOMS['bth'] + ROOMS['wc'], 'trav6'); yv = 2.745
x0, x1, z0, z1 = ROOMS['bth'][0]; W, H = x1, HC; cornice('bth', [(x0, z0), (x1, z0), (x1, z1), (x0, z1)])
box('Bv_e', (x1 - .014, x1 - .0006), (.0005, yv), (z0 + .0006, z1 - .0006), 'viola6', .001); place(lambda: vanity('Vb', 1.50, .50), 12.25, z0)
box('Bv_s', (12.0, 12.62), (.0005, 1.30), (z1 - .035, z1 - .0006), 'viola6', .002); box('Bv_sb', (11.996, 12.624), (1.3005, 1.308), (z1 - .040, z1 - .0006), 'brass_brushed', .001); put('Toi_b', bv('toilet_wallhung'), 12.31, z1 - .0355, face=(0, -1))
def tub():
    b6 = R_('kalit_bath6.py'); G = dict(globals()); exec(compile(part(b6, '# ---------------- ванна', "# табурет").replace("lathe('TubO'", "lathe('TubO'"), 'tub', 'exec'), G)
    exec(compile(part(b6, '# табурет', '# коврик'), 'tabu', 'exec'), G)
place(tub, x1 - .47, 3.86, SR, 1.02, 2.46)
rug6(11.70, 12.42, 2.90, 3.80, .0045); pan('Pb0', ZN(z1), 12.74, 13.80, .27, 2.64); pan('Pb1', XS(x0), 2.34, 3.74, .27, 2.64); skirt('t1', [(x0, 3.856), (x0, z0), (11.49, z0)]); skirt('t2', [(13.01, z0), (x1 - .0145, z0)]); skirt('t3', [(x1 - .0145, z1), (12.63, z1)]); skirt('t4', [(11.99, z1), (x0, z1), (x0, 4.796)])
[down('t%d' % i, x, z) for i, (x, z) in enumerate(((11.9, 2.95), (12.6, 2.95), (13.42, 3.3), (13.42, 4.3), (12.3, 4.2)))]
hid(light('BathCove', 'AREA', x1 - .06, 3.55, 2.70, 9, (1, .76, .50), aim=(.25, 0, -1), shape='RECTANGLE', size=.02, size_y=2.3))
# ---------------- санузел и стирка
x0, x1, z0, z1 = ROOMS['wc'][0]; W = x1; cornice('wc', [(x0, z0), (13.24, z0), (13.24, z1), (x0, z1)])
box('Wv_n', (x0 + .0006, 13.2394), (.0005, yv), (z0 + .0006, z0 + .014), 'viola6', .001); place(lambda: vanity('Vw', .74, .42, sconce=False, towels=False), 11.72, z0 + .0136); put('Toi_w', bv('toilet_wallhung'), 12.62, z0 + .0145, face=(0, 1))
box('Wal_w', (11.69, 11.75), (1.66, 2.26), (z0 + .074, z0 + .117), 'alab', .008); box('Wal_p', (11.70, 11.74), (1.87, 2.05), (z0 + .0325, z0 + .075), 'brass_brushed', .002); hid(light('WcL', 'POINT', 11.72, z0 + .24, 1.96, 5, (1, .74, .46), shadow_soft_size=.10))
def wash():                                                          # стена z=0 — восточная; x 0…1.90 с севера на юг
    F = ZS(.638); a = (.0006, .66, 1.32, 1.8994); box('Lw_c', (a[0], a[3]), (.92, yv), (.0006, .636), 'gap', .001) if False else None
    box('Lw_t', (a[0], a[2] - .0005), (.88, .92), (.0006, .66), 'gold_m', .002); box('Lw_f', (a[0], a[3]), (yv + .0005, HC - .0006), (.0006, .66), 'paint', .001)
    for i in range(2):
        c = (a[i] + a[i + 1]) / 2; box('Lm%d_b' % i, (a[i] + .025, a[i + 1] - .025), (.012, .862), (.03, .625), 'ceramic_san', .010); box('Lm%d_p' % i, (a[i] + .045, a[i + 1] - .045), (.755, .840), (.6252, .628), 'tv6', .001); T_ = lambda o, y=.42, z=.625, c=c: setattr(o, 'matrix_world', Matrix.Translation((c, -z, y)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
        T_(lathe('Lm%d_r' % i, [(.178, 0), (.232, 0), (.232, .010), (.220, .026), (.185, .030), (.178, .020)], 'black6', 0, 0, 0, 96)); T_(lathe('Lm%d_g' % i, [(0, .010), (.10, .014), (.179, .012)], 'oven_g', 0, 0, 0, 96)); T_(lathe('Lm%d_k' % i, [(0, 0), (.026, 0), (.025, .018), (0, .019)], 'brass_brushed', 0, 0, 0, 48), .797, .6283); [box('Lm%d_f%d' % (i, j), (x - .02, x + .02), (.0005, .0118), (.10, .14), 'black6', .001) for j, x in enumerate((a[i] + .08, a[i + 1] - .08))]
    box('Lw_uc', (a[0], a[2] - .001), (1.50, yv), (.0006, .338), 'gap', .001); U = ZS(.340); [front('Lw_u%d' % i, U, a[0] + i * .4398, a[0] + (i + 1) * .4398, 1.50, yv) for i in range(3)]; box('Lw_s', (a[0], a[2] - .001), (.9205, 1.4995), (.0006, .013), 'gold_m', .001); hid(light('LwL', 'AREA', .66, .28, 1.49, 7, (1, .74, .46), aim=(0, .1, -1), shape='RECTANGLE', size=1.2, size_y=.03)); box('Lw_l', (.04, 1.28), (1.4945, 1.4995), (.05, .058), 'ledk', .0003)
    box('Lw_hc', (a[2] + .0185, a[3] - .001), (.09, yv), (.0006, .636), 'gap', .001); box('Lw_he', (a[2], a[2] + .018), (.0005, yv), (.0006, .66), 'paint', .0015); box('Lw_hp', (a[2] + .0185, a[3]), (.0005, .089), (.0006, .60), 'paint', .001); front('Lw_h', F, a[2] + .0185, a[3], .092, yv); tstack('LwT', .30, .34, .9205, 3, .34, .26); lathe('LwJ', [(0, 0), (.055, 0), (.06, .005), (.06, .17), (.05, .19), (0, .19)], 'cer', .95, .30, .9205, 56); lathe('LwK', [(0, 0), (.04, 0), (.044, .005), (.044, .12), (.036, .14), (0, .14)], 'blackw', 1.10, .28, .9205, 56)
if 'gold_m' not in MAT: exec(compile(part(kr, "MAT['gold_m']", "MAT['nerok']"), 'gm', 'exec')); exec(compile(part(kr, "MAT['oven_g']", '\nWXL'), 'km', 'exec'))
place(wash, x1, z0 + .0005, ER)
pan('Pw0', ZN(z1), 12.10, 13.10, .27, 2.64); skirt('w1', [(13.24, z1), (x0, z1), (x0, 2.066)]); skirt('w2', [(x0, 1.124), (x0, z0 + .0145)]); [down('w%d' % i, x, z) for i, (x, z) in enumerate(((11.75, .75), (12.6, .85), (12.4, 1.6)))]
