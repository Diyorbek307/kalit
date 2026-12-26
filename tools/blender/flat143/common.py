# общее для комнат: перенос готовых вещей на место, двери, шкафы, кровать, тумба с раковиной, кресло
exec(compile(part(mr, "MAT['suede'] = cloth4('suede'", '# ---------------- коробка'), 'mm', 'exec')); br_ = R_('kalit_bedroom.py')
exec(compile(part(br_, 'def screen(', "screen('Head_fabric'"), 'sc', 'exec')); exec(compile(part(br_, 'def prism(', 'NX = '), 'pr', 'exec')); exec(compile(part(br_, 'def bench(', 'bench(BX'), 'be', 'exec')); exec(compile(part(br_, 'def jute(', 'jute(.16').replace('[.62, .50, .34]', '[.74, .65, .50]').replace('[.80, .71, .55]', '[.90, .83, .70]').replace('[.36, .27, .18]', '[.60, .50, .37]'), 'ju', 'exec')); exec(compile(part(mr, 'def cover(', "cover('Duvet'"), 'cv', 'exec'))
MAT['gst'] = stone('gst', 'calacatta', .9, rot=50, gamma=2.4, mul=(.40, .385, .37), sat=.5, r=(.05, .16)); MAT['velvet_graph'] = MAT['slate']; MAT['ceramic_san'] = plain('ceramic_san', '#E9E5DD', .06, .12, .8, coat=.4); MAT['chrome'] = MAT['brass_brushed']; MAT['ceramic_white'] = MAT['ceramic_san']
MAT['seat_white'] = plain('seat_white', '#E9E5DD', .12, .2); MAT['rubber_grey'] = plain('rubber_grey', '#2A2A2A', .6, .7); MAT['cardboard'] = plain('cardboard', '#8A6B4A', .9, 1); MAT['seal_clear'] = MAT['glass_clear']; MAT['tile_insert'] = MAT['nerok']; MAT['doorw'] = MAT['wal_p']; MAT['doork'] = MAT['wal']
MAT['towel_terry'] = fabric('towel_terry', 'terry_cloth', '#D6CBBB', .30, .0009, 21.32); MAT['towel_dark'] = fabric('towel_dark', 'terry_cloth', '#6E6252', .30, .0012, 21.32); MAT['towel_white'] = MAT['towel_terry']; MAT['tub'] = plain('tub', '#E2DCD2', .20, .32, .7); MAT['wax'] = plain('wax', '#EFE6D6', .4, .5, .4); MAT['tv6'] = plain('tv6', '#050505', .05, .09, 2.0)
bv = lambda k: imp(os.path.join(INBOX, 'blender_v9', k + '.glb'), own=True)
NR, WR_, SR, ER = 0, 90, 180, -90                                    # у какой стены стоит вещь: север, запад, юг, восток


def place(fn, x, z, rot=0, ox=0, oz=0):
    """Вещь собирается у стены z=0 лицом в +z, затем ставится в точку плана: (ox, oz) → (x, z)."""
    n0 = set(bpy.data.objects); m0 = dict(MAT); fn(); bpy.context.view_layer.update(); M = Matrix.Translation((x, -z, 0)) @ Matrix.Rotation(math.radians(rot), 4, 'Z') @ Matrix.Translation((-ox, oz, 0))
    for o in set(bpy.data.objects) - n0:
        if not o.parent: o.matrix_world = M @ o.matrix_world
    MAT.update(m0)


CASE = [(d, h) for d, h in cas]
def portal(tag, axis, u0, u1, a_, b_, mat='doorw'):
    """Обрамление проёма: доборы внутри и наличники с двух сторон. axis='x' — проём в стене z=a_…b_, axis='z' — в стене x=a_…b_."""
    P0, P1 = (ZN(a_), ZS(b_)) if axis == 'x' else (XN(a_), XS(b_)); t = .018
    for n, u, v in (('a', (u0 + .0003, u0 + t), (.0005, DOOR - .0003)), ('b', (u1 - t, u1 - .0003), (.0005, DOOR - .0003)), ('t', (u0 + t, u1 - t), (DOOR - t, DOOR - .0003))): box(tag + '_j' + n, *((u, v, (a_ - .001, b_ + .001)) if axis == 'x' else ((a_ - .001, b_ + .001), v, u)), mat, .001)
    for i, P in enumerate((P0, P1)): sweep(tag + '_case%d' % i, [(u1 - .004, 0), (u1 - .004, DOOR - .004), (u0 + .004, DOOR - .004), (u0 + .004, 0)], CASE, P, mat, closed=False)


def leaf(tag, hinge, c, o, w, ang=86, mat='doorw'):
    """Полотно: петля в углу проёма со стороны комнаты, c — вдоль проёма, o — в комнату. Распахнуто на ang градусов."""
    c, o, H_ = (np.array(q, float) for q in (c, o, hinge)); t = math.radians(ang); U = c * math.cos(t) + o * math.sin(t); T_ = -o * math.cos(t) + c * math.sin(t); H_ = H_ + c * .021; w = w - .042; th = .040
    def pl(side): return lambda u, v, h: (lambda q: (q[0], v, q[1]))(H_ + U * u + T_ * ((th + h) if side else -h))
    A_, B_ = pl(0), pl(1); y0, y1 = .007, DOOR - .022; mesh_obj(tag + '_leaf', [A_(0, y0, 0), A_(w, y0, 0), A_(w, y1, 0), A_(0, y1, 0), B_(0, y0, 0), B_(w, y0, 0), B_(w, y1, 0), B_(0, y1, 0)], [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat)
    for s, P in enumerate((A_, B_)):
        for i, (v0, v1) in enumerate(((.16, .86), (.98, 2.11))): sweep('%s_p%d%d' % (tag, s, i), rect(.11, w - .11, v0, v1), P_BIG, P, mat); sweep('%s_q%d%d' % (tag, s, i), rect(.165, w - .165, v0 + .055, v1 - .055), P_THIN, P, mat)
        x = w - .062; tube('%s_r%d' % (tag, s), [P(x, 1.0, -.002), P(x, 1.0, .004), P(x, 1.0, .009)], .026, 'brass_brushed'); tube('%s_l%d' % (tag, s), [P(x, 1.0, .006), P(x, 1.0, .036), P(x - .010, 1.0, .047), P(x - .045, 1.0, .050), P(x - .12, .998, .049)], .0075, 'brass_brushed', [1, 1, 1.05, 1, .8])
    for i, y in enumerate((.25, 1.12, 1.98)): p = H_ - c * .010 + o * .006; lathe('%s_h%d' % (tag, i), [(0, 0), (.0065, 0), (.0065, .10), (0, .10)], 'brass_brushed', p[0], p[1], y, 20)


def wardrobe(tag, w, dep, n, mir=(), yT=2.745, ends=(1, 1), split=None):
    """Шкаф у стены z=0, x от 0 до w: крашеные створки с рамками или бронзовое зеркало, до потолка."""
    zf = dep - .022; F = ZS(zf); a0, a1 = (.018 if ends[0] else .001), w - (.018 if ends[1] else .001); k = (a1 - a0) / n
    box(tag + '_c', (a0 + .001, a1 - .001), (.09, yT), (.0006, zf - .002), 'gap', .001); box(tag + '_p', (a0, a1), (.0005, .089), (.0006, zf - .04), 'paint', .001); box(tag + '_f', (.0006, w - .0006), (yT + .0005, HC - .0006), (.0006, dep), 'paint', .001)
    for i, e_ in enumerate(ends):
        if e_: box(tag + '_e%d' % i, (0.0006, .0175) if i == 0 else (w - .0175, w - .0006), (.0005, yT), (.0006, dep), 'paint', .0015)
    for i in range(n):
        u0, u1 = a0 + i * k, a0 + (i + 1) * k
        if i in mir:
            box(tag + '_m%d' % i, (u0 + .0015, u1 - .0015), (.092, yT), (zf, dep - .002), 'mir6', .0015); [box(tag + '_b%d%d' % (i, j), (x - .003, x + .003), (.092, yT), (zf, dep + .002), 'brass_brushed', .0008) for j, x in enumerate((u0 + .0045, u1 - .0045))]; [box(tag + '_t%d%d' % (i, j), (u0 + .008, u1 - .008), (y - .003, y + .003), (zf, dep + .002), 'brass_brushed', .0008) for j, y in enumerate((.096, yT - .004))]
        elif split: front(tag + '_d%dt' % i, F, u0, u1, split, yT); front(tag + '_d%db' % i, F, u0, u1, .092, split - .003)
        else: front(tag + '_d%d' % i, F, u0, u1, .092, yT)
        hx = u1 - .035 if i % 2 == 0 else u0 + .035; hz = dep + .032; tube(tag + '_h%d' % i, [(hx, 1.02, hz), (hx, 1.25, hz), (hx, 1.50, hz)], .0062, 'bronze6'); [tube(tag + '_k%d%d' % (i, j), [(hx, y, dep - .003), (hx, y, dep + .015), (hx, y, hz)], .0048, 'bronze6') for j, y in enumerate((1.06, 1.46))]


def bed(tag, w, L, z0=.12, base='suede', throw='herr', acc='graph', sd=70, fringe=False, mat='creamv'):
    """Кровать изголовьем к стене z=0, середина x=0, матрас от z0 до L."""
    h = w / 2; k = (L - z0 - .04) / 2.2; Z = lambda z: z0 + .01 + (z - .42) * k
    pad(tag + '_base', (-h - .04, h + .04), (.05, .33), (z0, L), r=.045, mat=base, seed=sd, wr=.0012); pad(tag + '_mat', (-h, h), (.325, .60), (z0 + .01, L - .04), r=.07, crown=.012, mat=mat, seed=sd + 1, wr=.002, n=90); box(tag + '_ft', (-h + .05, h - .05), (.0005, .06), (z0 + .08, L - .10), 'black6', .002)
    cover(tag + '_duv', -h, h, Z(.66), Z(2.10), .612, .20, 'cot', .028, sd + 2, lift=.022); cover(tag + '_fold', -h, h, Z(1.0), Z(1.32), .650, .17, 'cot', .020, sd + 5, lift=.022); P = cover(tag + '_thr', -h, h, Z(1.66), Z(2.30), .640, .36, throw, .012, sd + 10, lift=.034); cover(tag + '_thr2', -h, h, Z(1.74), Z(1.98), .652, .345, throw, .012, sd + 14, lift=.040)
    if fringe:
        for s in (0, -1):
            for j in range(P.shape[0]): p = P[j, s]; tube('%s_fr%d_%d' % (tag, s, j), [tuple(p), (p[0] + Rn.normal(0, .004), p[1] - .022, p[2] + Rn.normal(0, .003)), (p[0] + Rn.normal(0, .006), p[1] - .046, p[2] + Rn.normal(0, .005))], .0016, 'cot')
    ps = min(.70, w * .44); d = w * .245
    for i, (s_, x, y, z, yw, tl, m, sy, th_) in enumerate(((ps, -d, .845, .15, 3, -16, acc, .68, .17), (ps, d, .845, .15, -3, -16, acc, .68, .17), (ps, -d + .02, .820, .34, 5, -30, 'cot', .66, .18), (ps, d - .01, .820, .34, -4, -30, 'cot', .66, .18), (.30, .02, .780, .52, 8, -34, acc, 1, .11))): pillow(tag + '_pl%d' % i, s_, x, y, z0 + z, yw, tl, m, sd + 20 + i, th=th_, sy=sy)


def channels(tag, w, y0, y1, n, mat):
    """Мягкая стеновая панель из вертикальных валиков."""
    k = w / n; [pad('%s_%d' % (tag, i), (-w / 2 + i * k + .001, -w / 2 + (i + 1) * k - .001), (y0, y1), (.010, .110), r=.045, puff=.004, mat=mat, n=30, seed=200 + i, wr=.0012) for i in range(n)]


def ball(tag, x, z, y):
    """Подвесной шар из опала у кровати."""
    lathe(tag + '_s', [(.075 * math.sin(t), -.075 * math.cos(t)) for t in np.linspace(.02, math.pi - .02, 40)], 'shade6', x, z, y, 64); lathe(tag + '_c', [(0, 0), (.018, 0), (.018, .045), (0, .045)], 'brass_brushed', x, z, y + .070, 40); tube(tag + '_w', [(x, y + .11, z), (x, 2.2, z), (x, HC, z)], .0016, 'black6'); lathe(tag + '_r', [(0, 0), (.030, 0), (.030, .022), (0, .022)], 'brass_brushed', x, z, HC - .0225, 40); hid(light(tag + 'L', 'POINT', x, z, y, 5, (1, .78, .52), shadow_soft_size=.075))


def armchair(tag):
    pad(tag + '_s', (-.36, .36), (.30, .47), (-.40, .40), r=.075, crown=.02, seed=50); pad(tag + '_b', (-.36, .36), (.47, .74), (-.52, -.27), r=.12, seed=52); [box(tag + '_l%d' % j, (sx * .385 - .02, sx * .385 + .02), (.0005, .50), (-.44, .38), 'black6', .012) for j, sx in enumerate((-1, 1))]; box(tag + '_u', (-.362, .362), (.14, .29), (-.38, .36), 'black6', .01)


def vanity(tag, w, dep, sconce=True, ym=2.60, towels=True):
    """Тумба: viola на рифлёном орехе, накладная чаша, настенный смеситель, бронзовое зеркало. Середина x=0, стена z=0."""
    h = w / 2; box(tag + '_core', (-h + .012, h - .012), (.36, .80), (.004, dep - .02), 'gap', .001); fluted6(tag + '_fl', [(h - .012, .004), (h - .012, dep - .02), (-h + .012, dep - .02), (-h + .012, .004)], .35, .805, 'wal_p', .0125); box(tag + '_top', (-h, h), (.8165, .875), (.0145, dep), 'viola6', .003); box(tag + '_br', (-h + .008, h - .008), (.8055, .816), (.004, dep - .010), 'brass_brushed', .001)
    box(tag + '_bs', (-h, h), (.8165, 1.196), (.0006, .014), 'viola6', .001); box(tag + '_mir', (-h, h), (1.204, ym), (.0006, .018), 'mirw', .0012); [box(tag + '_mh%d' % i, (-h - .004, h + .004), (y - .004, y + .004), (.0006, .028), 'brass_brushed', .001) for i, y in enumerate((1.200, ym + .004))]; [box(tag + '_mv%d' % i, (x - .004, x + .004), (1.2045, ym), (.0006, .028), 'brass_brushed', .001) for i, x in enumerate((-h, h))]
    if towels: box(tag + '_sh', (-h + .02, h - .02), (.125, .155), (.004, dep - .05), 'wal_p', .002); [box(tag + '_l%d' % i, (x - .008, x + .008), (.0005, .36), (dep - .11, dep - .094), 'brass_brushed', .001) for i, x in enumerate((-h + .08, h - .08))]; tstack(tag + 'Ta', -h * .45, dep * .48, .155, 3, .36, .26); tstack(tag + 'Tb', h * .40, dep * .48, .155, 2, .36, .26, ('towel_dark', 'towel_terry'))
    box(tag + '_led', (-h + .05, h - .05), (.345, .350), (.10, .106), 'ledk', .0003); hid(light(tag + 'LED', 'AREA', 0, .12, .343, 6 * w, (1, .74, .46), aim=(0, .3, -1), shape='RECTANGLE', size=w * .85, size_y=.02))
    bz, s = dep * .53, min(1, dep / .54); T = np.linspace(0, 2 * np.pi, 128); prof = [(.10, 0), (.125, .002), (.150, .018), (.186, .070), (.205, .122), (.206, .128), (.203, .131), (.199, .128), (.180, .075), (.140, .028), (.085, .016), (.022, .013), (.0005, .013)]
    gridmesh(tag + '_bas', np.stack([np.stack([r_ * 1.16 * s * np.cos(T), np.full(128, .8755 + y_), bz + r_ * .92 * s * np.sin(T)], -1) for r_, y_ in prof]), 'ceramic_san'); lathe(tag + '_drn', [(0, .005), (.019, .004), (.022, .001), (.022, 0)], 'brass_brushed', 0, bz, .8887, 48)
    y = 1.115; tube(tag + '_tr', [(0, y, .013), (0, y, .020), (0, y, .028)], .027, 'brass_brushed'); tube(tag + '_tp', [(0, y, .016), (0, y, .10), (0, y - .002, bz - .085), (0, y - .016, bz - .062), (0, y - .036, bz - .059)], .0105, 'brass_brushed')
    for i in (-1, 1): x = i * .11; tube(tag + '_q%d' % i, [(x, y, .013), (x, y, .020), (x, y, .028)], .024, 'brass_brushed'); tube(tag + '_s%d' % i, [(x, y, .018), (x, y, .046), (x, y, .070)], .0125, 'brass_brushed'); tube(tag + '_h%d' % i, [(x - .030, y, .060), (x, y, .060), (x + .030, y, .060)], .0052, 'brass_brushed')
    if sconce:
        for i, x in enumerate((-h + .13, h - .13)): box(tag + '_al%d' % i, (x - .030, x + .030), (1.60, 2.20), (.060, .103), 'alab', .008); box(tag + '_ap%d' % i, (x - .022, x + .022), (1.81, 1.99), (.0185, .061), 'brass_brushed', .002); hid(light(tag + 'AL%d' % i, 'POINT', x, .20, 1.90, 4.5, (1, .74, .46), shadow_soft_size=.10))
        put(tag + 'Soap', imp(find('abo_soap_pump')), h - .20, dep * .45, y=.876, fit=True); lathe(tag + '_jr', [(0, 0), (.045, 0), (.052, .01), (.055, .09), (.046, .15), (.030, .17), (.030, .19), (0, .19)], 'blackw', -h + .16, dep * .5, .8755, 48)


def coat(tag, x, z, y, L, w, mat, sd, hem=1.12):
    """Одежда на плечиках: рукава-складки намечены, низ волнистый. Плечики вдоль z."""
    q = np.random.default_rng(sd); m, n = 72, 34; t = np.linspace(0, 2 * np.pi, m); P = []
    for v in np.linspace(0, 1, n):
        sh = np.interp(v, [0, .03, .07, .13, .5, 1], [.13, .22, .62, .92, .90, hem]); hw = w / 2 * sh; th = np.interp(v, [0, .06, .25, 1], [.018, .032, .046, .040]); f = .007 * v * np.sin(6 * t + q.uniform(0, 6)) + .003 * v * np.sin(9 * t + q.uniform(0, 6)); P.append(np.stack([x + (th + f) * np.sin(t) + .006 * np.sin(5 * v + sd), np.full(m, y - v * L), z + (hw + f) * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** .8], -1))
    o = gridmesh(tag, np.stack(P), mat); tube(tag + '_h', [(x, y + .012, z - .02), (x, y + .045, z), (x, y + .085, z + .012), (x, y + .092, z - .006), (x, y + .078, z - .014)], .0018, 'bronze6'); return o


def cornice(tag, pts): sweep('Cornice_' + tag, pts, [(d * 1.15, h * 1.15) for d, h in corn], CL(HC - .0005), 'trim6')
def blinds(w, bot):
    n, z0, z1 = w; m = (z0 + z1) / 2; f = blindx if n[0] == 'W' else None
    for t, a0, a1 in (('a', z0 + .012, m - .006), ('b', m + .006, z1 - .012)): blindx(n + t, .235, a0, a1, HEAD - .004, bot) if f else blind(n + t, a0, a1, HEAD - .004, bot, z=9.665)
WI = {w[0]: w for w in WIN}
