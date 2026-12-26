# гостиная-столовая 38,3 м²: диван спиной к боковым окнам, камин с ТВ на внутренней стене, стол у зеркала
W, H = 6.54, HC; DK[0] = None
skirt('l1', [(6.54, 9.161), (6.54, 9.55), (.35, 9.55), (.35, 3.36), (5.07, 3.36), (5.07, DOORS['bd3'][3] + .094)])
# ---------------- потолок: кессон со скрытым светом
tx0, tx1, tz0, tz1 = TRAY[0]
sweep('Tr1', rect(tx0 - .22, tx1 + .22, tz0 - .22, tz1 + .22), P_BIG, CL(HC), 'ceil6'); sweep('Tr2', rect(tx0, tx1, tz0, tz1), [(-.10, 0), (-.10, .012), (-.085, .02), (-.03, .024)] + arc(-.03, .004, .02, 90, 0, 6) + [(-.005, 0), (-.005, -.055), (-.02, -.0595)], CL(HC), 'ceil6'); sweep('Tr3', rect(tx0 + .32, tx1 - .32, tz0 + .32, tz1 - .32), P_BIG, CL(HT), 'ceil6')
for i, (x0, x1, z0, z1) in enumerate(((tx0 - .06, tx0 - .045, tz0, tz1), (tx1 + .045, tx1 + .06, tz0, tz1), (tx0, tx1, tz0 - .06, tz0 - .045), (tx0, tx1, tz1 + .045, tz1 + .06))): box('LedT%d' % i, (x0, x1), (HC + .075, HC + .085), (z0, z1), 'ledk', .0005)
track(.80, 3.9, 9.0, [(4.6, .35, 0), (6.4, .35, 0), (8.2, .35, 0)], [(5.1, 5.9), (6.9, 7.7)]); track(5.82, 4.3, 9.0, [(5.2, .25, 0), (6.6, .55, 0), (7.6, .55, 0), (8.6, .55, 0)], [(5.5, 6.3)])
# ---------------- шторы и жалюзи
for t, z0, z1, b0, b1 in (('W1', 3.72, 6.18, 1.75, 1.75), ('W2', 7.02, 9.48, 1.75, 1.75)): m = (z0 + z1) / 2; blindx(t + 'a', .235, z0 + .012, m - .006, HEAD - .004, b0); blindx(t + 'b', .235, m + .006, z1 - .012, HEAD - .004, b1)
top = HC - .002
for i, (z0, z1, sd) in enumerate(((3.53, 3.95, 21), (5.98, 6.56, 22), (6.64, 7.22, 23), (9.0, 9.36, 24))): drape('Dr_w%d' % i, z0, z1, .35 + .255, .010, top, 'drape6', .115, .045, sd, plane='x')
for i, (x0, x1, sd) in enumerate(((.62, 1.02, 25), (2.66, 3.26, 26), (3.34, 3.94, 27), (5.94, 6.38, 28))): drape('Dr_s%d' % i, x0, x1, 9.55 - .255, .010, top, 'drape6', .115, .045, sd)
drape('Tu_s0', .72, 2.74, 9.55 - .148, .012, top, 'tulle6', .085, .022, 29); drape('Tu_s1', 3.86, 6.06, 9.55 - .148, .012, top, 'tulle6', .085, .022, 30)
# ---------------- камин и телевизор: грудь из мрамора viola
f0, f1, fz0, fz1 = 6.14, 6.54, 6.10, 9.10
box('Fp_up', (f0, f1 - .0005), (.66, HC - .0005), (fz0, fz1), 'viola6', .003); [box('Fp_j%d' % i, (f0 - .0015, f0 + .002), (.66, 2.74), (z - .003, z + .003), 'brass_brushed', .0003) for i, z in enumerate((6.62, 8.58))]
box('Fp_base', (f0 - .28, f1 - .0005), (.0005, .27), (fz0 - .06, fz1 + .06), 'viola_t', .003); box('Fp_back', (6.505, 6.538), (.2705, .6595), (fz0 + .003, fz1 - .003), 'mir6', .002)
for i in range(30): box('Fp_rib%d' % i, (f0 + .02, f0 + .06), (.2705, .6595), (8.18 + i * .030, 8.18 + i * .030 + .020), 'bronze_dark', .004)
box('Fp_box', (f0 + .06, 6.50), (.2705, .6595), (8.16, fz1 - .012), 'black6', .002); box('Fp_tr', (6.24, 6.42), (.2705, .290), (6.34, 7.98), 'black6', .003)
for i, x in enumerate((6.29, 6.33, 6.37)): gridmesh('Flame%d' % i, np.stack([np.stack([np.full(60, x), np.full(60, y), np.linspace(6.42, 7.90, 60)], -1) for y in np.linspace(.288, .56, 12)]), 'flame6')
for i, z in enumerate(np.linspace(6.50, 7.82, 4)): light('FireL%d' % i, 'POINT', 6.33, z, .40, 5, (1, .48, .17), shadow_soft_size=.06)
gridmesh('Glass_fp', np.array([[(f0 + .012, .272, fz0 + .01), (f0 + .012, .272, 8.15)], [(f0 + .012, .658, fz0 + .01), (f0 + .012, .658, 8.15)]], float), 'pane6', smooth=False); gridmesh('Glass_fs', np.array([[(f0 + .012, .272, fz0 + .01), (6.50, .272, fz0 + .01)], [(f0 + .012, .658, fz0 + .01), (6.50, .658, fz0 + .01)]], float), 'pane6', smooth=False)
MAT['tv6'] = plain('tv6', '#050505', .05, .09, 2.0); box('Tv_a', (f0 - .030, f0 - .0005), (1.25, 1.65), (7.3, 7.9), 'black6', .003); box('Tv_b', (f0 - .058, f0 - .028), (1.00, 1.92), (6.79, 8.41), 'black6', .004); box('Tv_s', (f0 - .0592, f0 - .0575), (1.008, 1.912), (6.798, 8.402), 'tv6', .0005)
# ---------------- стена между кухней и камином: деревянная волна со светильником
wave('Wave', 4.80, 6.095, 1); box('Wave_e', (6.375, 6.5395), (0, HC), (4.782, 4.80), 'trim6', .003)
# ---------------- стена у стола: зеркало в латуни между плитами viola, рамки с лепниной
NW = ZS(3.36); y1 = 2.745
for i, (x0, x1) in enumerate(((1.16, 1.555), (2.645, 3.04))):
    box('Vio%d' % i, (x0, x1), (.0005, y1), (3.3605, 3.400), 'viola6', .003); xc = (x0 + x1) / 2
    for k, (v0, v1, dx) in enumerate(((1.20, 1.78, -.028), (1.66, 2.30, .028))): box('Alab%d%d' % (i, k), (xc + dx - .026, xc + dx + .026), (v0, v1), (3.418, 3.470), 'alab', .008)
    box('AlabP%d' % i, (xc - .03, xc + .03), (1.62, 1.88), (3.400, 3.418), 'brass_brushed', .002); light('AlabL%d' % i, 'POINT', xc, 3.56, 1.75, 5, (1, .74, .46), shadow_soft_size=.10)
box('Mir_n', (1.566, 2.634), (.17, y1 - .008), (3.3605, 3.378), 'mir6', .002)
for i, x in enumerate((1.1555, 1.5605, 2.6395, 3.0445)): box('Br%d' % i, (x - .004, x + .004), (.0005, y1), (3.3605, 3.408), 'brass_brushed', .001)
box('Br_t', (1.565, 2.635), (y1 - .008, y1), (3.3605, 3.408), 'brass_brushed', .001)
for i, (x0, x1) in enumerate(((.44, 1.07), (3.14, 4.00), (4.10, 4.96))): pan('Pan%d' % i, NW, x0, x1, .27, 2.64)
# ---------------- диван
def sofa():
    B = lambda n, x, y, z, **k: pad('Sofa_' + n, x, y, z, **k); q = dict(r=.055, taper=.03, puff=.006); s_ = dict(r=.065, crown=.035, puff=.012, wr=.004)
    BB = dict(b1=(1.45, 2.45, 6.10, 7.61), b2=(1.45, 2.45, 7.63, 9.15), b3=(2.47, 4.05, 8.15, 9.15))
    for i, (n, (x0, x1, z0, z1)) in enumerate(BB.items()):
        B(n, (x0, x1), (.045, .335), (z0, z1), seed=1 + i, **q); d, r = .012, .05; x0, x1, z0, z1 = x0 + d, x1 - d, z0 + d, z1 - d
        tube('Pipe_' + n, [(cx + r * math.cos(math.radians(t)), .322, cz + r * math.sin(math.radians(t))) for cx, cz, a0 in ((x1 - r, z1 - r, 0), (x0 + r, z1 - r, 90), (x0 + r, z0 + r, 180), (x1 - r, z0 + r, 270)) for t in (a0, a0 + 30, a0 + 60, a0 + 90)], .0042, 'weave6', cyclic=True)
    B('s1', (1.68, 2.435), (.325, .485), (6.39, 7.605), seed=4, **s_); B('s2', (1.68, 2.435), (.325, .485), (7.635, 8.90), seed=5, **s_); B('s3', (2.475, 4.035), (.325, .485), (8.165, 8.90), seed=6, **s_)
    TW = lambda z0, z1: [(1.79, .60, z, .022, .055) for z in np.linspace(z0, z1, 3)]; TS = lambda x0, x1: [(x, .60, 8.82, .022, .055) for x in np.linspace(x0, x1, 3)]
    B('k1', (1.47, 1.79), (.30, .76), (6.36, 7.60), r=.115, puff=.01, tuft=TW(6.65, 7.3), lean=(-.10, 0), seed=7, wr=.004); B('k2', (1.47, 1.79), (.30, .76), (7.62, 9.10), r=.115, puff=.01, tuft=TW(7.95, 8.6), lean=(-.10, 0), seed=8, wr=.004)
    B('k3', (1.84, 2.94), (.30, .76), (8.82, 9.13), r=.115, puff=.01, tuft=TS(2.15, 2.65), lean=(0, .10), seed=9, wr=.004); B('k4', (2.96, 4.04), (.30, .76), (8.82, 9.13), r=.115, puff=.01, tuft=TS(3.25, 3.75), lean=(0, .10), seed=10, wr=.004)
    B('k5', (1.49, 2.43), (.31, .72), (6.09, 6.38), r=.115, seed=11, wr=.004)
sofa()
for i, (s_, x, y, z, yw, tl, m, sy) in enumerate(((.56, 1.96, .775, 6.78, 86, -17, 'weave6', 1), (.48, 2.06, .735, 7.16, 101, -24, 'olive6', 1), (.55, 1.96, .770, 7.98, 94, -18, 'rib6', 1), (.52, 2.10, .760, 8.60, 136, -18, 'weave6', 1), (.54, 2.86, .765, 8.66, 184, -17, 'weave6', 1), (.47, 3.22, .730, 8.57, 168, -25, 'olive6', 1), (.55, 3.70, .770, 8.67, 177, -18, 'rib6', 1))): pillow('Cush%d' % i, s_, x, y, z, yw, tl, m, 30 + i, sy=sy)
rug6(2.05, 5.60, 5.92, 8.98)
# ---------------- столики и вещи на них
box('Tb_m', (2.92, 3.76), (.022, .405), (6.42, 7.58), 'viola_t', .003); box('Tb_w', (3.765, 4.50), (.022, .300), (6.72, 7.86), 'woodt', .003)
exec(compile(part(sr, 'def stand(', "stand('St1'"), 'st', 'exec')); stand('St1', 3.20, 6.80, .405, .150, .20); stand('St2', 3.46, 7.10, .405, .165, .105); exec(compile(part(sr, 'def tumbler(', "tumbler('Jar'"), 'tb', 'exec')); tumbler('Gls1', 3.24, 7.36, .405, .036, .085, .03); tumbler('Gls2', 3.36, 7.43, .405, .036, .085, .03)
bouquet(4.18, 7.52, .300); exec(compile(part(sr, 'def bird(', 'bird(3.48'), 'bird', 'exec')); bird(4.02, 6.98, .300, .10, 62)
# ---------------- кресло
n0 = set(bpy.data.objects); cx, cz = 0, 0
pad('Ch_s', (-.36, .36), (.30, .47), (-.40, .40), r=.075, crown=.02, seed=50); pad('Ch_b', (-.36, .36), (.47, .74), (-.52, -.27), r=.12, seed=52); [box('Ch_l%d' % j, (sx * .385 - .02, sx * .385 + .02), (.022, .50), (-.44, .38), 'black6', .012) for j, sx in enumerate((-1, 1))]; box('Ch_u', (-.362, .362), (.14, .29), (-.38, .36), 'black6', .01)
bpy.context.view_layer.update(); M_ = Matrix.Translation((4.92, -6.42, 0)) @ Matrix.Rotation(math.radians(-58), 4, 'Z')
for o in set(bpy.data.objects) - n0: o.matrix_world = M_ @ o.matrix_world
# ---------------- торшер и растение
exec(compile(part(sr, "lx, lz = 1.42, 1.28", 'PX, PZ =').replace('1.42, 1.28', '1.08, 5.80'), 'lamp', 'exec'))
exec(compile(part(sr, 'PX, PZ =', "pad('N_b'").replace('6.02, 6.62', '4.42, 4.02'), 'plant', 'exec'))
# ---------------- столовая: стол из viola на рифлёных опорах, шесть кресел-чаш
box('Dt_t', (1.0, 3.2), (.715, .750), (3.98, 4.93), 'viola_t', .004); box('Dt_u', (1.12, 3.08), (.690, .7145), (4.10, 4.81), 'black6', .002)
for i, x in enumerate((1.55, 2.65)): fluted6('Dt_l%d' % i, [(x + .20 * math.cos(t), 4.455 + .20 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 25)], .012, .690, 'wal_p', .012); lathe('Dt_b%d' % i, [(0, 0), (.215, 0), (.215, .012), (0, .012)], 'brass_brushed', x, 4.455, 0, 72)
exec(compile(part(kr, "MAT['oven_g']", '\nWXL'), 'km', 'exec')); ch = part(kr, 'def stool(', 'for i, z in enumerate((2.55')
for p, q in (('def stool(', 'def dchair('), ('.665 +', '.475 +'), ('.645, 72', '.455, 72'), ('.632, 72', '.442, 72'), (', .636, cz', ', .446, cz'), (', .33, cz', ', .23, cz'), (', .018, cz', ', .002, cz'), ('.215 + .030', '.225 + .030'), ('.245, r *', '.150, r *')): assert p in ch, p; ch = ch.replace(p, q)
exec(compile(ch, 'dchair', 'exec'))
for i, x in enumerate((1.35, 2.10, 2.85)): dchair('Dc%da' % i, x, 3.80, 90 + (3, -4, 2)[i]); dchair('Dc%db' % i, x, 5.11, -90 + (-3, 4, -2)[i])
for i, x in enumerate((1.45, 2.75)): tube('Pn_r%d' % i, [(x, 1.86, 4.455), (x, 2.4, 4.455), (x, HT - .01, 4.455)], .006, 'brass_brushed')
box('Pn_c', (1.35, 2.85), (HT - .030, HT - .0005), (4.425, 4.485), 'brass_brushed', .004); xx, tt = np.meshgrid(np.linspace(-.90, .90, 340), np.linspace(0, 2 * math.pi, 80)); en = np.clip((.90 - np.abs(xx)) / .035, 0, 1) ** .5; r_ = (.048 + .0045 * np.abs(np.sin(xx * math.pi / .021))) * en; gridmesh('Pn_s', np.stack([2.10 + xx, 1.82 + r_ * np.sin(tt), 4.455 + r_ * np.cos(tt)], -1), 'ribglass')
for i, x in enumerate((1.5, 2.1, 2.7)): light('Pn_l%d' % i, 'POINT', x, 4.455, 1.72, 4, (1, .80, .56), shadow_soft_size=.08)
lathe('Dt_v', [(0, 0), (.09, 0), (.10, .01), (.165, .055), (.162, .058), (.095, .018), (0, .016)], 'blackw', 2.10, 4.455, .750, 90)
