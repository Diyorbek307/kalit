# -*- coding: utf-8 -*-
"""Живой двор комплекса: детская площадка, тренажёры, перголы с посадками, цветники, скамьи и люди. Выполняется внутри kalit_complex.py (yard=0 — без него).
Координаты: x вдоль домов, y вглубь двора. После пересъёмки облёта контуры новых зон добавить в web/photo/places.json."""
RY = random.Random(11)
def rub(nm, hx, val=1.0): c = tuple((((int(hx[i:i + 2], 16) / 255) + .055) / 1.055) ** 2.4 * val for i in (1, 3, 5)); return flat(nm, tuple(v * .72 for v in c), .88)
YM = {'sand': rub('YSand', '#D9BE94'), 'terra': rub('YTerra', '#B8643F'), 'sage': rub('YSage', '#7E9471'), 'cream': rub('YCream', '#E6D9C0'), 'teal': rub('YTeal', '#3F7078'), 'wood': rub('YWood', '#9A6B43'), 'dark': rub('YDark', '#3A3531'), 'net': rub('YNet', '#C9573A'), 'white': rub('YWhite', '#EDE6DA'), 'mulch': rub('YMulch', '#5A4334'),
      'fl0': rub('YFl0', '#C06A8E'), 'fl1': rub('YFl1', '#E3B34C'), 'fl2': rub('YFl2', '#8D77B5'), 'fl3': rub('YFl3', '#E9E2D2')}
if 'Court' in bpy.data.objects: _c = bpy.data.objects['Court']; _c.data.materials[0] = rub('YCourt', '#A65440')   # насыщенная терракота вместо розового
class Kit:                                                           # копит детали одного предмета, отдаёт одну сетку
    def __init__(s): s.v, s.f, s.m, s.mats = [], [], [], []
    def add(s, v, f_, m):
        k = len(s.v); s.v += [tuple(q) for q in v]; s.f += [[i + k for i in q] for q in f_]
        if m not in s.mats: s.mats.append(m)
        s.m += [s.mats.index(m)] * len(f_)
    def box(s, x0, x1, y0, y1, z0, z1, m): s.add([(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], [[3, 2, 1, 0], [4, 5, 6, 7]] + [[i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i] for i in range(4)], m)
    def rod(s, p, q, r, m, r1=None, n=8):
        p, q = Vector(p), Vector(q); d = (q - p).normalized(); u = d.orthogonal().normalized(); w = d.cross(u); r1 = r if r1 is None else r1
        s.add([c + (u * math.cos(t) + w * math.sin(t)) * k for c, k in ((p, r), (q, r1)) for t in [2 * math.pi * i / n for i in range(n)]], [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)] + [list(range(n))[::-1], list(range(n, 2 * n))], m)
    def curve(s, P, r, m):
        for a_, b_ in zip(P, P[1:]): s.rod(a_, b_, r, m, n=6)
    def done(s, x=0, y=0, ang=0, z=.14):
        me = bpy.data.meshes.new('YardKit'); me.from_pydata(s.v, [], s.f); [me.materials.append(YM[m]) for m in s.mats]; me.polygons.foreach_set('material_index', s.m); return put(me, Matrix.Translation((x, y, z)) @ Matrix.Rotation(ang, 4, 'Z'), 'YardKit')
def blob(cx, cy_, rx, ry, seed, z, mat, n=90, amp=.10):               # мягкое пятно покрытия
    q = random.Random(seed); ph = [q.uniform(0, 6.28) for _ in range(3)]
    P = [];
    for i in range(n): t = 2 * math.pi * i / n; k = 1 + amp * (math.sin(2 * t + ph[0]) + .6 * math.sin(3 * t + ph[1]) + .4 * math.sin(5 * t + ph[2])); c, s_ = math.cos(t), math.sin(t); P.append((cx + rx * k * math.copysign(abs(c) ** .75, c), cy_ + ry * k * math.copysign(abs(s_) ** .75, s_)))
    poly('YBlob', P, z, YM[mat], 0); return P

# ---- детская площадка: песочный фон, терракотовая дорожка, шалфейные острова
PX, PY = -41.0, 48.5; blob(PX, PY, 15.6, 7.2, 3, .175, 'cream', amp=.035); blob(PX, PY, 15.0, 6.7, 3, .190, 'sand', amp=.035); blob(PX - 7.6, PY + .6, 5.2, 4.3, 5, .200, 'sage'); blob(PX + 7.4, PY - .5, 5.4, 4.4, 8, .200, 'terra'); blob(PX - .2, PY + .4, 3.0, 4.6, 9, .205, 'cream'); blob(PX - 7.8, PY + .4, 2.9, 2.4, 12, .212, 'teal'); blob(PX + 7.6, PY - .8, 3.0, 2.4, 13, .212, 'sand')
k = Kit()                                                            # купол из каната
G_ = [[(2.3 * math.cos(math.radians(e)) * math.cos(t), 2.3 * math.cos(math.radians(e)) * math.sin(t), 2.5 * math.sin(math.radians(e))) for t in [2 * math.pi * i / 12 for i in range(13)]] for e in (0, 22, 44, 66, 84)]
[k.curve(r_, .045 if i in (0, 4) else .03, 'net') for i, r_ in enumerate(G_)]; [k.curve([r_[j] for r_ in G_], .05, 'white') for j in range(12)]; k.done(PX - 7.8, PY + .4)
k = Kit()                                                            # игровая башня с крышей, горкой и мостиком
for bx in (0, 3.6):
    for x, y in ((-.8, -.8), (.8, -.8), (.8, .8), (-.8, .8)): k.rod((bx + x, y, 0), (bx + x, y, 3.3), .07, 'wood')
    k.box(bx - .9, bx + .9, -.9, .9, 1.45, 1.55, 'wood'); [k.box(bx - .85, bx + .85, y - .03, y + .03, 1.6, 2.2, 'cream') for y in (-.82, .82)]; v = [(bx - 1.15, -1.15, 3.2), (bx + 1.15, -1.15, 3.2), (bx + 1.15, 1.15, 3.2), (bx - 1.15, 1.15, 3.2), (bx, 0, 4.2)]; k.add(v, [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4], [3, 2, 1, 0]], 'terra' if bx == 0 else 'teal')
[k.box(.95 + i * .24, 1.13 + i * .24, -.45, .45, 1.44, 1.52, 'wood') for i in range(8)]; [k.curve([(.9, y, 2.1), (1.8, y, 1.95), (2.7, y, 2.1)], .025, 'dark') for y in (-.45, .45)]
P = [(-.9 - t * 3.0, 1.5 * (1 - t) ** 1.25 + .12) for t in [i / 10 for i in range(11)]]; k.add([(x, y, z + dz) for x, z in P for y, dz in ((-.36, .22), (-.32, 0), (.32, 0), (.36, .22))], [[i * 4 + j, i * 4 + j + 1, i * 4 + j + 5, i * 4 + j + 4] for i in range(10) for j in range(3)], 'net'); k.done(PX + 6.2, PY - .6, .25)
k = Kit()                                                            # качели на четверых
for x in (-2.6, 0, 2.6): k.rod((x, -1.0, 0), (x, 0, 2.5), .055, 'white'); k.rod((x, 1.0, 0), (x, 0, 2.5), .055, 'white')
k.rod((-2.7, 0, 2.5), (2.7, 0, 2.5), .06, 'terra')
for x, s_ in ((-1.8, .5), (-.8, -.2), (.8, .35), (1.8, -.6)): [k.rod((x + d, 0, 2.5), (x + d, s_, .62), .014, 'dark', n=4) for d in (-.2, .2)]; k.box(x - .25, x + .25, s_ - .13, s_ + .13, .56, .61, 'dark')
k.done(PX - .2, PY + 4.0, .08)
k = Kit()                                                            # песочница под навесом-листом
[k.rod((2.0 * math.cos(t), 2.0 * math.sin(t), .18), (2.0 * math.cos(t + .53), 2.0 * math.sin(t + .53), .18), .16, 'wood') for t in [2 * math.pi * i / 12 for i in range(12)]]; k.add([(1.9 * math.cos(2 * math.pi * i / 24), 1.9 * math.sin(2 * math.pi * i / 24), .1) for i in range(24)], [list(range(24))], 'cream'); k.rod((0, 1.9, 0), (0, 1.5, 3.0), .08, 'white'); k.rod((0, 1.5, 3.0), (0, -.2, 3.25), .05, 'white')
k.add([(2.3 * math.cos(t) * (1 + .12 * math.cos(3 * t)), 2.3 * math.sin(t) * (1 + .12 * math.cos(3 * t)), 3.05) for t in [2 * math.pi * i / 36 for i in range(36)]] + [(0, 0, 3.5)], [[i, (i + 1) % 36, 36] for i in range(36)], 'white'); k.done(PX + .2, PY - 3.4)
k = Kit(); [k.rod((x, y, 0), (x, y, h), .22, 'wood') for x, y, h in ((0, 0, .3), (.7, .3, .45), (1.4, .1, .6), (2.1, .4, .42), (2.7, 0, .3))]; [k.rod((4 + i * 1.3, .2, 0), (4 + i * 1.3, .2, .06), .5, 'dark', n=18) for i in range(3)]; k.done(PX + 9.0, PY + 3.2, -.3)

# ---- тренажёры
blob(41, 48.5, 14.5, 6.6, 21, .180, 'cream', amp=.03); blob(41, 48.5, 14.0, 6.2, 21, .195, 'sage', amp=.03); blob(37, 48.8, 4.5, 3.2, 23, .205, 'teal'); k = Kit()
for i in range(5): k.rod((i * 1.5, 0, 0), (i * 1.5, 0, 2.3 + .25 * (i % 3)), .055, 'dark')
[k.rod((i * 1.5, 0, 2.2), (i * 1.5 + 1.5, 0, 2.2), .03, 'white') for i in range(4)]; [k.rod((x, y, 0), (x, y, 2.4), .055, 'dark') for x in (0, 3.6) for y in (2.0, 3.2)]; [k.rod((0, y, 2.4), (3.6, y, 2.4), .04, 'dark') for y in (2.0, 3.2)]; [k.rod((i * .45, 2.0, 2.4), (i * .45, 3.2, 2.4), .025, 'net') for i in range(9)]; [k.rod((8, y, 0), (8, y, 1.2), .05, 'dark') for y in (0, .6)]; [k.rod((8, y, 1.2), (10, y, 1.2), .03, 'white') for y in (0, .6)]; k.done(34.5, 46.6)
k = Kit(); k.box(-1.35, 1.35, -.75, .75, .72, .78, 'teal'); k.box(-.01, .01, -.85, .85, .78, .93, 'white'); [k.box(x - .05, x + .05, -.5, .5, 0, .72, 'dark') for x in (-.9, .9)]; [k.done(46 + 4.2 * i, 48.5, .2) for i in range(2)]

# ---- отдых: перголы со скамьями, цветники вокруг
def pergola(x, y, ang=0):
    k = Kit(); [k.box(px - .08, px + .08, py - .08, py + .08, 0, 2.7, 'white') for px in (-3.4, 0, 3.4) for py in (-1.5, 1.5)]; [k.box(-3.7, 3.7, py - .05, py + .05, 2.7, 2.85, 'white') for py in (-1.5, 1.5)]; [k.box(px - .03, px + .03, -1.9, 1.9, 2.85, 2.97, 'wood') for px in [-3.6 + .3 * i for i in range(25)]]
    k.box(-3.2, 3.2, .85, 1.3, .38, .46, 'wood'); k.box(-3.2, 3.2, 1.22, 1.3, .5, .95, 'wood'); k.box(-3.0, 3.0, .95, 1.2, 0, .38, 'dark'); [k.rod((tx, -.35, 0), (tx, -.35, .45), .28, 'cream', n=20) for tx in (-1.7, 1.7)]; k.done(x, y, ang)
def bench(x, y, ang=0): k = Kit(); k.box(-1.1, 1.1, -.24, .24, .38, .45, 'wood'); k.box(-1.1, 1.1, .2, .27, .5, .88, 'wood'); [k.box(q - .05, q + .05, -.2, .2, 0, .38, 'dark') for q in (-.85, .85)]; k.done(x, y, ang)
slab('YRest', -13, 13, 62, 75, .165, YM['cream'], 4); pergola(-6.5, 69.5); pergola(6.5, 69.5)
for x, y, t in ((-24.6, 48, math.pi / 2), (-41, 57.4, math.pi), (-33, 57.4, math.pi), (24.8, 48, -math.pi / 2), (40, 57.4, math.pi), (-17, 52, -math.pi / 2), (17, 46, math.pi / 2), (0, 58.6, math.pi), (-9, 63.6, 0), (9, 63.6, 0)): bench(x, y, t)
BL = []
for i in range(4):
    me = bpy.data.meshes.new('YTuft'); v, f_ = [], []
    for q in range(150): r_ = .32 * RY.random() ** .5; t = RY.uniform(0, 6.28); h = RY.uniform(.25, .6); x, y = r_ * math.cos(t), r_ * math.sin(t); d = RY.uniform(0, 6.28); w = .035; k0 = len(v); v += [(x - w * math.cos(d), y - w * math.sin(d), 0), (x + w * math.cos(d), y + w * math.sin(d), 0), (x * 1.5, y * 1.5, h)]; f_.append([k0, k0 + 1, k0 + 2])
    n0 = len(f_)
    for q in range(60): r_ = .42 * RY.random() ** .5; t = RY.uniform(0, 6.28); c = Vector((r_ * math.cos(t), r_ * math.sin(t), RY.uniform(.38, .62))); k0 = len(v); s_ = .045; v += [tuple(c + Vector(d) * s_) for d in ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, .8))]; f_ += [[k0, k0 + 1, k0 + 4], [k0 + 1, k0 + 2, k0 + 4], [k0 + 2, k0 + 3, k0 + 4], [k0 + 3, k0, k0 + 4]]
    me.from_pydata(v, [], f_); me.materials.append(YM['sage']); me.materials.append(YM['fl%d' % i]); me.polygons.foreach_set('material_index', [int(q >= n0) for q in range(len(f_))]); BL.append(me)
def bed(x0, x1, y0, y1, kinds, step=.62):
    slab('YBed', x0, x1, y0, y1, .17, YM['mulch'], min(x1 - x0, y1 - y0) * .45)
    for i in range(int((x1 - x0) / step)):
        for j in range(max(1, int((y1 - y0) / step))): s_ = RY.uniform(.8, 1.35); put(BL[RY.choice(kinds)], Matrix.Translation((x0 + (i + .5) * step + RY.uniform(-.15, .15), y0 + (j + .5) * step + RY.uniform(-.15, .15), .16)) @ Matrix.Rotation(RY.uniform(0, 6.28), 4, 'Z') @ Matrix.Scale(s_, 4), 'YTuft')
for q in ((-12, -1.5, 75.2, 76.8, (0, 3)), (1.5, 12, 75.2, 76.8, (2, 3)), (-12.5, -10.6, 63.5, 74, (1, 3)), (10.6, 12.5, 63.5, 74, (0, 2)), (-59, -46, 37.6, 39.0, (1, 0)), (-36, -23, 37.6, 39.0, (0, 3)), (23, 36, 37.6, 39.0, (2, 3)), (46, 59, 37.6, 39.0, (1, 2)), (-16, -4, 57.4, 58.4, (3, 2)), (4, 16, 57.4, 58.4, (0, 1))): bed(*q)
def shrub(x, y, h): me = TR[RY.randrange(len(TR))]; s_ = h / TH_[me.name] * 1.35; put(me, Matrix.Translation((x, y, -.45 * h)) @ Matrix.Rotation(RY.uniform(0, 6.28), 4, 'Z') @ Matrix.Diagonal((s_ * 1.5, s_ * 1.5, s_, 1)), 'YShrub', True)
for x0 in (-60, 22):
    for i in range(36): shrub(x0 + .8 + i, 39.6 if False else 55.7 + RY.uniform(-.25, .25), RY.uniform(1.0, 1.5))
for i in range(30): shrub(-60.4 + RY.uniform(-.2, .2), 41 + i * 1.2, RY.uniform(1.0, 1.6)); shrub(60.2 + RY.uniform(-.2, .2), 41 + i * 1.2, RY.uniform(1.0, 1.6))

# ---- люди: те же, что на улице; во дворе живут группами
PPL = {}
for o in list(bpy.data.objects):
    if o.type == 'MESH' and o.data.name.startswith('P_'): PPL.setdefault(o.data.name, o)
print('люди-образцы', [(n, tuple(round(v, 1) for v in o.dimensions)) for n, o in PPL.items()], flush=True)
def man(kind, x, y, ang, s_=1.0, z=.19):
    q = [o for n, o in PPL.items() if kind in n]
    if not q: return
    o = q[0]; w = o.matrix_world; loc, rot, sc_ = w.decompose(); put(o.data, Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(ang), 4, 'Z') @ Matrix.Diagonal((*(v * s_ for v in sc_), 1)), 'YMan')
K_ = .66                                                             # дети: рост около 1,15 м
for q in (('Steve_Walking', PX - 4, PY - 1, 40, K_), ('Tereza', PX + 1.8, PY + 1.6, 200, K_), ('Katrin', PX - 5.2, PY + 2.2, 120, 1), ('Miguel', PX - 4.4, PY + 2.6, 250, 1), ('Steve_Walking', PX + 3.6, PY - 3.2, 150, K_), ('Tereza', PX + 10.2, PY + 2.4, 300, K_), ('Arnaud', PX + 11.6, PY + 1.4, 100, 1), ('Bettina', -41, 57.2, 0, 1), ('Philip_Sitting', -33, 57.2, 0, 1), ('Steve_Walking', PX - 9.8, PY - 2.4, 300, K_), ('Tereza', PX - 10.8, PY + 3, 60, K_),
          ('Steve_Walking', -6, 47, 80, 1.05), ('Arnaud', 5, 51, 260, 1), ('Tereza', 1.5, 46, 10, .95), ('Miguel', -2, 53, 200, 1), ('Steve_Walking', 38, 45.4, 30, 1), ('Peter', 36.6, 48.2, 180, 1), ('Tereza', 44.6, 49.6, 90, 1), ('Arnaud', 49.0, 47.6, 270, 1),
          ('Philip_Sitting', -7.5, 70.3, 0, 1), ('Bettina', -5.2, 70.3, 0, 1), ('Katrin', 4.4, 67.4, 30, 1), ('Peter', 5.4, 67.0, 240, 1), ('Bettina', 7.6, 70.3, 0, 1), ('Steve_Walking', -20.6, 60, 90, 1), ('Tereza', -20.1, 61.4, 90, 1), ('Tereza', 20.4, 52, 0, 1), ('Steve_Walking', 20, 41, 180, 1), ('Katrin', -21, 43, 10, 1), ('Steve_Walking', -20.4, 43.6, 10, K_), ('Miguel', 27, 58.4, 270, 1), ('Tereza', -48, 58.6, 90, 1), ('Steve_Walking', -46.8, 58.2, 90, 1), ('Arnaud', 12, 38.6, 200, 1), ('Katrin', -12, 38.4, 160, 1)): man(q[0], *q[1:4], q[4])
