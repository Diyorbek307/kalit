# спальня 3, 14 м²: подростковая, сланцево-синие акценты, стол у бокового окна
W, H = 4.95, HC; DK[0] = 20; WOODF('Floor_bd3', ROOMS['bd3']); x0, x1, z0, z1 = ROOMS['bd3'][0]
cornice('bd3', [(x0, z0), (3.65, z0), (3.65, .80), (x1, .80), (x1, z1), (x0, z1)]); skirt('c1', [(x1, .80), (x1, 2.236)]); skirt('c2', [(x1, 3.224), (x1, z1), (x0, z1), (x0, z0), (1.06, z0)])
place(lambda: wardrobe('W3', 1.299, .60, 3, (1,), ends=(1, 0)), 3.65, z0)
def bed3(): channels('Hc3', 2.36, .16, 1.32, 11, 'slate'); box('Hc3_t', (-1.18, 1.18), (1.3205, 1.345), (.0006, .115), 'wal_p', .002); bed('B3', 1.40, 2.10, .11, throw='slate', acc='herr', sd=140)
place(bed3, 2.42, z0, NR)
for i, x in enumerate((1.46, 3.38)): prism('Nb3%d' % i, x, z0 + .34, .0005, .34, .38, .48, 'gst', .06, .018); ball('Ba3%d' % i, x, z0 + .32, 1.22)
if 'desk' not in globals(): exec(compile(part(R_('flat143/bd2.py'), 'def desk(', "place(lambda: desk"), 'desk', 'exec'))
place(lambda: desk('D3', 1.40, .54), x0 + .025, 1.55, WR_); dchair('Dc3', 1.18, 1.62, 6); blinds(WI['W0'], 1.55)
for i, (a0, a1) in enumerate(((.36, .72), (2.62, 3.08))): drape('Dr_3%d' % i, a0, a1, x0 + .255, .010, HC - .002, 'drape6', .115, .042, 135 + i, plane='x')
S3 = ZN(z1); [pan('P3%d' % i, S3, a0, a1, .27, 2.64) for i, (a0, a1) in enumerate(((.80, 1.75), (1.87, 3.17), (3.29, 4.10)))]
box('A3_f', (2.07, 2.97), (1.05, 2.15), (z1 - .036, z1 - .0006), 'black6', .003); box('A3_a', (2.09, 2.95), (1.07, 2.13), (z1 - .0375, z1 - .035), 'ink', .0005)
[pan('Q3%d' % i, ZS(z0), a0, a1, 1.50, 2.64) for i, (a0, a1) in enumerate(((1.30, 1.66), (1.76, 3.08), (3.18, 3.55)))]
rug6(1.45, 3.55, 1.35, 2.95, .0062); [down('b3%d' % i, x, z) for i, (x, z) in enumerate(((1.3, .9), (1.3, 2.5), (3.3, 1.6), (4.3, 1.6)))]
