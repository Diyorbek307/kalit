# -*- coding: utf-8 -*-
"""Общее для ванной и прихожей версии 6: материалы и приёмы из новых гостиной, кухни и спальни. До подключения заданы W, D, H."""
exec(compile(open(os.path.join(HERE_, 'kalit_base.py'), encoding='utf-8').read(), 'kalit_base.py', 'exec'))
BK = lambda d, f: glob.glob(os.path.join(INBOX, 'blenderkit', d + '*', 'tex', f))[0]
sr = R_('kalit_living.py'); kr = R_('kalit_kitchen.py'); mr = R_('kalit_master.py'); W, D, H = SIZE; Rn = np.random.default_rng(11)
for a_, b_ in (("MAT['viola6'] =", "def knit("), ("def knit(", "# ------------------------------------------------------------------ помощники формы"), ('def gridmesh(', '# ------------------------------------------------------------------ коробка'), ('def rug6(', 'rug6(1.55'), ("MAT['twig6']", 'for i in range(15)')):
    exec(compile(part(sr, a_, b_), 'living', 'exec'))
exec(compile(part(kr, 'def front(', 'yT, yM'), 'kitchen', 'exec'))
b0_ = R_('kalit_base.py'); exec(compile(part(b0_, "g = N('ink')", "MAT['velvet_graph']").replace('g.uv(1.5)', 'g.uv(1.35)'), 'ink', 'exec'))
WZF = lambda z0: (lambda u, v, h: (u, v, z0 + h)); WXL = lambda x0: (lambda u, v, h: (x0 + h, v, u)); WXR = lambda u, v, h: (W - h, v, u); WZD = lambda u, v, h: (u, v, D - h); CL = lambda y: (lambda u, v, h: (u, y - h, v))
MAT['pane6'] = thin_glass('pane6'); MAT['gl6'] = real_glass('gl6', lin('#FFFFFF')); MAT['amber6'] = real_glass('amber6', lin('#E9B871')); MAT['bronze6'] = plain('bronze6', '#6B5747', .26, .42, 1.6, metal=1); MAT['mirw'] = plain('mirw', '#BDAFA1', .010, .025, 2.0, metal=1)
MAT['wal'] = wood('wal', 'white_oak_veneer', 1.2, (.60, .455, .345), rot=0, sat=.85, gamma=1.15, r=(.30, .44), ns=.5); MAT['wal_p'] = wood('wal_p', 'white_oak_veneer', 1.2, (.60, .455, .345), rot=0, sat=.85, gamma=1.15, r=(.30, .44), ns=.5, island=False)
MAT['paint'] = plain('paint', '#B9B0A5', .34, .46, 1.2); MAT['gap'] = plain('gap', '#1B1917', .8, .9); MAT['nerok'] = stone('nerok', 'nero', 1.4, r=(.03, .10), smear=.05); MAT['cer'] = plain('cer', '#C9BBA7', .35, .55, .4)
MAT['led6'] = glow('led6', '#FFD9A8', 7); MAT['ledk'] = glow('ledk', '#FFB468', 6); MAT['lin_w'] = glow('lin_w', '#FFF0DC', 14, 9)
MAT['suede'] = cloth4('suede', 'velour_velvet', .6, '#A79D92', bump=.0003, sheen=.35, rough=.9, nap=.12, gray=.13)
BS = [(0, 0), (0, .020), (.115, .020), (.120, .016), (.132, .014), (.146, .006), (.150, 0)]
MAT['brass_brushed'] = plain('brass6', '#A88E6C', .20, .30, 1.2, metal=1)
hid = lambda o: (setattr(o, 'visible_camera', False), setattr(o, 'visible_glossy', False))
RUST = part(kr, '# ---------------- высокая дверь', 'BSK =')


def floor6(x0, x1, z0, z1, pw=.80, pl=1.6, mat='trav6', y=0.0, name='Floor6', shift=.5):
    """Плиты со своим рисунком у каждой, шов 1.2 мм."""
    V_, F_, U_ = [], [], []
    for i in range(int(math.ceil((x1 - x0) / pw))):
        zz = z0 - (i * pl * shift) % pl
        while zz < z1:
            xa, xb, za, zb = x0 + i * pw + .0006, min(x0 + (i + 1) * pw, x1) - .0006, max(zz, z0) + .0006, min(zz + pl, z1) - .0006; zz += pl
            if zb - za < .01: continue
            k = len(V_); V_ += [(xa, y, za), (xb, y, za), (xb, y, zb), (xa, y, zb)]; F_.append((k, k + 3, k + 2, k + 1)); u0, v0 = Rn.uniform(0, 2.4, 2); U_ += [(u0, v0), (u0, v0 + zb - za), (u0 + xb - xa, v0 + zb - za), (u0 + xb - xa, v0)]
    U_ = [U_[4 * f + j] for f in range(len(F_)) for j in (0, 1, 2, 3)]; me = bpy.data.meshes.new(name); me.from_pydata([(p[0], -p[2], p[1]) for p in V_], [], F_); uv = me.uv_layers.new(name='UVMap'); [setattr(uv.data[i], 'uv', q) for i, q in enumerate(U_)]; me.materials.append(MAT[mat]); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o


def ceiling(tx0, tx1, tz0, tz1):
    """Кессон с тёплой скрытой подсветкой, как на кухне."""
    for n, x, z in (('C1', (-.2, tx0), (-.2, D + .2)), ('C2', (tx1, W + .2), (-.2, D + .2)), ('C3', (tx0, tx1), (-.2, tz0)), ('C4', (tx0, tx1), (tz1, D + .2))): box(n, x, (H, H + .06), z, 'ceil6', .0005)
    box('C5', (tx0 - .3, tx1 + .3), (H + .20, H + .3), (tz0 - .3, tz1 + .3), 'ceil6', .0005); [box('C6%d' % i, x, (H + .05, H + .25), z, 'ceil6', .0005) for i, (x, z) in enumerate((((tx0 - .31, tx0 - .29), (tz0 - .3, tz1 + .3)), ((tx1 + .29, tx1 + .31), (tz0 - .3, tz1 + .3)), ((tx0 - .3, tx1 + .3), (tz0 - .31, tz0 - .29)), ((tx0 - .3, tx1 + .3), (tz1 + .29, tz1 + .31))))]
    sweep('Tr1', rect(tx0 - .22, tx1 + .22, tz0 - .22, tz1 + .22), P_BIG, CL(H), 'ceil6'); sweep('Tr2', [(tx0, tz0), (tx1, tz0), (tx1, tz1), (tx0, tz1)], [(-.10, 0), (-.10, .012), (-.085, .02), (-.03, .024)] + arc(-.03, .004, .02, 90, 0, 6) + [(-.005, 0), (-.005, -.055), (-.02, -.06)], CL(H), 'ceil6'); sweep('Tr3', rect(tx0 + .32, tx1 - .32, tz0 + .32, tz1 - .32), P_BIG, CL(H + .20), 'ceil6')
    for i, (x0, x1, z0, z1) in enumerate(((tx0 - .06, tx0 - .045, tz0, tz1), (tx1 + .045, tx1 + .06, tz0, tz1), (tx0, tx1, tz0 - .06, tz0 - .045), (tx0, tx1, tz1 + .045, tz1 + .06))): box('LedT%d' % i, (x0, x1), (H + .075, H + .085), (z0, z1), 'ledk', .0005)
    K_ = 1.15; CP = [(0, 0), (W, 0), (W, D), (0, D)]; sweep('Cornice', CP, [(d * K_, h * K_) for d, h in corn], CL(H - .0005), 'trim6'); ornament('Orn1', CP, .063 * K_, .0465 * K_, H, 'trim6', .013, (.0058, .0058, .0058))


def track(x, z0, z1, spots, lines=()):
    """Тонкий чёрный трек: споты (z, наклон x, наклон z) и световые вставки."""
    box('Tk%.2f' % x, (x - .0125, x + .0125), (H - .012, H + .002), (z0, z1), 'black6', .001)
    for i, (a0, a1) in enumerate(lines): box('Tl%.2f%d' % (x, i), (x - .009, x + .009), (H - .016, H - .010), (a0, a1), 'lin_w', .0005)
    for i, (z, dx, dz) in enumerate(spots):
        t = '%.2f_%d' % (x, i); v = Vector((dx, -dz, -1)).normalized(); o = lathe('Sp' + t, [(0, 0), (.026, 0), (.028, .002), (.028, .095), (.026, .098), (.022, .09), (0, .08)], 'black6', 0, 0, 0, 40); o.matrix_world = Matrix.Translation((x, -z, H - .055)) @ v.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        tube('Spa' + t, [(x, H - .005, z), (x, H - .03, z), (x, H - .06, z)], .006, 'black6'); light('Spot_k' + t, 'SPOT', x + v.x * .11, z - v.y * .11, H - .055 - .11, 22, (1, .84, .66), aim=tuple(v), spot_size=math.radians(58), spot_blend=.85, shadow_soft_size=.02)


def blindx(tag, x, z0, z1, top, bot, tilt=28):
    """Жалюзи на стене x=const."""
    n = int((top - .06 - bot) / .043); c_, s_ = math.cos(math.radians(tilt)), math.sin(math.radians(tilt)); w = .025; V_, F_ = [], []
    for i in range(n):
        y = top - .07 - i * .043 + Rn.normal(0, .0006); dt = Rn.normal(0, .02)
        for j in range(5): t = -1 + j / 2; cu = .0035 * (1 - t * t); V_ += [(x + w * t * c_, y + w * t * (s_ + dt) + cu, z0), (x + w * t * c_, y + w * t * (s_ + dt) + cu, z1)]
        k = len(V_) - 10; F_ += [(k + 2 * j, k + 2 * j + 1, k + 2 * j + 3, k + 2 * j + 2) for j in range(4)]
    mesh_obj('Slat_' + tag, V_, F_, 'slat6'); box('SlatT_' + tag, (x - .03, x + .03), (top - .05, top), (z0, z1), 'black6', .003); box('SlatB_' + tag, (x - .026, x + .026), (bot - .012, bot + .008), (z0, z1), 'slat6', .004)
    for z in (z0 + .18, (z0 + z1) / 2, z1 - .18):
        for dx in (-.024, .024): tube('SlatC_%s%.2f%.3f' % (tag, z, dx), [(x + dx, bot, z), (x + dx, (top + bot) / 2, z), (x + dx, top, z)], .0008, 'slat6')


def windowx(tag, x, z0, z1, y0, y1, mull=()):
    for n, z, y in (('l', (z0, z0 + .06), (y0, y1)), ('r', (z1 - .06, z1), (y0, y1)), ('b', (z0, z1), (y0, y0 + .06)), ('t', (z0, z1), (y1 - .06, y1))) + tuple(('m%d' % i, (m - .035, m + .035), (y0, y1)) for i, m in enumerate(mull)): box('Fr%s_%s' % (tag, n), (x - .04, x + .035), y, z, 'black6', .003)
    gridmesh('Glass_' + tag, np.array([[(x, y0, z0), (x, y0, z1)], [(x, y1, z0), (x, y1, z1)]], float), 'pane6', smooth=False)


def wave(tag, z0, z1, side, mat='wood6', y1=None, seed=0.0):
    """Волнистая деревянная стена (как в гостиной): side=+1 у стены x=W, −1 у x=0."""
    y1 = y1 or H - .135; box(tag + '_cap', (W - .165, W) if side > 0 else (0, .165), (y1 - .004, H), (z0, z1), 'trim6', .004); s = np.linspace(z0, z1, int((z1 - z0) / .0043)); q = s - z0 + seed; off = .075 + .050 * np.sin(2 * np.pi * (q / .30 + .22 * np.sin(2 * np.pi * q / 1.35))) + .022 * np.sin(2 * np.pi * q / .155 + 1.3); ar = np.cumsum(np.r_[0, np.hypot(np.diff(s), np.diff(off))]); x = W - off if side > 0 else off
    return gridmesh(tag, np.stack([np.stack([x, np.full_like(s, y), s], -1) for y in (0, y1)]), mat, uv=np.stack([np.stack([ar, np.full_like(ar, y)], -1) for y in (0, y1)]))


def fluted6(name, pts, y0, y1, mat, r=.0145):
    P = [np.array(p, float) for p in pts]; V_, F_ = [], []
    for a_, b_ in zip(P, P[1:]):
        L_ = np.linalg.norm(b_ - a_); k = max(1, int(round(L_ / (2 * r)))); t = (b_ - a_) / k; nr = np.array([-(b_ - a_)[1], (b_ - a_)[0]]) / L_ * -1
        for i in range(k):
            c = a_ + t * (i + .5); b0 = len(V_)
            for q in np.linspace(0, math.pi, 9): p = c - t / 2 * math.cos(q) * .985 + nr * (r * .75 * math.sin(q)); V_ += [(p[0], y0, p[1]), (p[0], y1, p[1])]
            F_ += [(b0 + 2 * j, b0 + 2 * j + 1, b0 + 2 * j + 3, b0 + 2 * j + 2) for j in range(8)] + [tuple(b0 + 2 * j for j in range(9)), tuple(b0 + 2 * j + 1 for j in range(9))]
    return mesh_obj(name, V_, F_, mat, sharp=50)


def pan(tag, pl, u0, u1, v0, v1, mat='trim6'): sweep(tag, rect(u0, u1, v0, v1), P_BIG, pl, mat); sweep(tag + 'i', rect(u0 + .05, u1 - .05, v0 + .05, v1 - .05), P_BIG, pl, mat); sweep(tag + 'j', rect(u0 + .14, u1 - .14, v0 + .14, v1 - .14), P_THIN, pl, mat)


def bouquet(x, z, y, n=13, hh=(.45, .75), tag='Bq'):
    """Стеклянная ваза с сухими ветками."""
    lathe(tag + 'v', [(0, 0), (.058, 0), (.066, .008), (.070, .05), (.062, .14), (.052, .20), (.058, .232), (.0555, .232), (.049, .20), (.059, .14), (.066, .05), (.060, .014), (0, .012)], 'gl6', x, z, y, 80)
    for i in range(n): t = Rn.uniform(0, 6.28); twig(np.array([x + .02 * math.cos(t), y + .025, z + .02 * math.sin(t)]), np.array([.40 * math.cos(t), 1, .40 * math.sin(t)]) / 1.08, Rn.uniform(*hh), .0021, 1, tag + 't%d' % i)


def tstack(tag, x, z, y, n=4, w=.34, d=.24, mats=('towel_terry',)):
    """Стопка сложенных полотенец: каждое сложено вчетверо, спереди видны сгибы."""
    p, nx = .0145, 60
    for i in range(n):
        q = np.random.default_rng(700 + i + len(tag) * 7); L = []; r = p / 2; w_, d_ = w + q.normal(0, .006), d + q.normal(0, .005)
        for k in range(4):
            f = 1 if k % 2 == 0 else -1; za, zb = -f * (d_ / 2 - .02), f * (d_ / 2 - .02 - .004 * k); t = np.linspace(0, 1, 26); L += [(za + (zb - za) * u, k * p) for u in t]
            if k < 3: L += [(zb + f * r * 1.5 * math.sin(v), k * p + r - r * math.cos(v)) for v in np.linspace(0, math.pi, 9)[1:-1]]
        L = np.array(L); xs = np.linspace(-1, 1, nx); X, V = np.meshgrid(xs * w_ / 2, np.arange(len(L))); Zc, Yc = L[V.astype(int), 0], L[V.astype(int), 1]
        lay = Yc / (4 * p); sag = .0022 * fbm(X * 6, Zc * 6, 31 + i, 3, 1.0) * (1 + lay); wob = .0035 * fbm(X * 3 + lay * 2, lay * 3, 57 + i, 3, 1.0)
        yb = y + .008 + i * 4 * p; P = np.stack([x + X * (1 - .012 * lay) + .003 * np.sin(Zc * 30 + i), yb + Yc * (1 - .05 * np.abs(X / w_) ** 2) + sag, z + Zc + wob], -1); ar = np.cumsum(np.r_[0, np.hypot(*np.diff(L, axis=0).T)])
        o = gridmesh(tag + str(i), P, mats[i % len(mats)], uv=np.stack([X, ar[V.astype(int)]], -1)); m = o.modifiers.new('S', 'SOLIDIFY'); m.thickness = .0118; m.offset = 0; b = o.modifiers.new('B', 'BEVEL'); b.width = .004; b.segments = 3; b.angle_limit = math.radians(50)
