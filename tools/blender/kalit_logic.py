# -*- coding: utf-8 -*-
"""Здравый смысл сцены: приствольные лунки в плитке и поиск нелепостей (дерево на дороге, куст в плитке, машина в машине, человек в воздухе).
Выполняется внутри kalit_complex.py после расстановки (yard=0 — без него); audit=1 — только проверка, без съёмки."""
RL = random.Random(3)
SOIL = scan('YSoil', 'brown_mud_03', 1.3, '#4B3A2C', bump=1.4, spots=.25); LX = [-60.5, 60.5]
ONROAD = lambda x, y, p=0: -13 - p < y < p or any(abs(y - q) < 5 + p for q in YS) or any(abs(x - q) < 4.6 + p for q in XS) and abs(y) < EDGE or 31.5 - p < y < 37 + p and abs(x) < 61 + p
INLAWN = lambda x, y, p=0: any(x0 + p < x < x1 - p and y0 + p < y < y1 - p for x0, x1, y0, y1, _ in LAWNS)
def paved(x, y): return not INLAWN(x, y) and (abs(x) < 62.4 and (-77.8 < y < 5 or 31 < y < 79.8) or -18 < y < 5 or any(abs(y - q) < 8.5 for q in YS) or any(abs(x - q) < 8 for q in XS))


def pit_mesh(j, h=.72, w=.09):                                       # гранитная рамка из четырёх брусков, внутри земля ниже кромки, у ствола бугор
    v, f_, mi = [], [], []
    def box(x0, x1, y0, y1, z0, z1):
        n = len(v); c = .012; v.extend([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1 - c), (x1, y0, z1 - c), (x1, y1, z1 - c), (x0, y1, z1 - c), (x0 + c, y0 + c, z1), (x1 - c, y0 + c, z1), (x1 - c, y1 - c, z1), (x0 + c, y1 - c, z1)])
        for a_ in (0, 4): f_.extend([[n + a_ + i, n + a_ + (i + 1) % 4, n + a_ + 4 + (i + 1) % 4, n + a_ + 4 + i] for i in range(4)])
        f_.append([n + 8, n + 9, n + 10, n + 11]); mi.extend([0] * 9)
    g_ = .004; box(-h - w, h + w, -h - w, -h, -.1, .115); box(-h - w, h + w, h, h + w, -.1, .115); box(-h - w, -h, -h + g_, h - g_, -.1, .115); box(h, h + w, -h + g_, h - g_, -.1, .115)
    n, G = len(v), 26
    for a_ in range(G + 1):
        for b_ in range(G + 1): x, y = -h + 2 * h * a_ / G, -h + 2 * h * b_ / G; r_ = math.hypot(x, y); v.append((x, y, .058 + .075 * math.exp(-(r_ / .3) ** 2) + .030 * NS.noise((x * 4, y * 4, j * 7.0)) + .014 * NS.noise((x * 13, y * 13, j * 5.0))))
    f_ += [[n + a_ * (G + 1) + b_, n + (a_ + 1) * (G + 1) + b_, n + (a_ + 1) * (G + 1) + b_ + 1, n + a_ * (G + 1) + b_ + 1] for a_ in range(G) for b_ in range(G)]; mi += [1] * (G * G)
    me = bpy.data.meshes.new('Pit%d' % j); me.from_pydata(v, [], f_); me.materials.append(CU); me.materials.append(SOIL); me.polygons.foreach_set('material_index', mi); me.polygons.foreach_set('use_smooth', [bool(i) for i in mi]); me.update(); return me


PITS = [pit_mesh(j) for j in range(4)]; TREES_ = [o for o in bpy.data.objects if o.name.startswith(('OrbTree', 'Tree6_'))]; np_ = 0; ERR = {}
def err(k, o): ERR.setdefault(k, []).append((o.name, tuple(round(v, 1) for v in o.matrix_world.translation[:2])))
LAMPS = [o.matrix_world.translation for o in bpy.data.objects if o.name.startswith('SLamp')]
for o in TREES_:
    x, y, z = o.matrix_world.translation
    if math.hypot(x, y) > 420: continue
    if any(math.hypot(q.x - x, q.y - y) < 2.4 for q in LAMPS) and z < .1: x += 3.2; o.location.x += 3.2      # дерево не впритык к фонарю
    if ONROAD(x, y, .2): err('дерево на дороге', o); bpy.data.objects.remove(o); continue
    if any(x0 - .7 < x < x1 + .7 and y0 - .7 < y < y1 + .7 for x0, x1, y0, y1, _ in OURS): err('дерево в стене', o); bpy.data.objects.remove(o); continue
    if paved(x, y) and z < .1: put(PITS[RL.randrange(4)], Matrix.Translation((x, y, .0 if abs(x) < 62.4 and -77.8 < y < 80 else .03)) @ Matrix.Rotation(RL.randrange(4) * math.pi / 2, 4, 'Z'), 'YPit'); np_ += 1
bpy.context.view_layer.update(); PXY = [o.matrix_world.translation[:2] for o in bpy.data.objects if o.name.startswith('YPit')]; TXY = np.array([o.matrix_world.translation[:2] for o in bpy.data.objects if o.name.startswith(('OrbTree', 'Tree6_'))])
for o in bpy.data.objects:
    n = o.name.split('.')[0]; x, y, z = o.matrix_world.translation
    if n == 'YShrub' and not INLAWN(x, y, .3): err('куст вне газона', o)
    if n == 'YMan':
        if np.hypot(TXY[:, 0] - x, TXY[:, 1] - y).min() < .7: err('человек в дереве', o)
        if any(q.name.startswith('YShrub') and math.hypot(q.matrix_world.translation.x - x, q.matrix_world.translation.y - y) < .6 for q in LAY.objects): err('человек в кусте', o)
    if n == 'OrbCar':
        if INLAWN(x, y): err('машина на газоне', o)
        if np.hypot(TXY[:, 0] - x, TXY[:, 1] - y).min() < 1.6: err('машина в дереве', o)
    if n == 'YPit' and any(x0 - .85 < x < x1 + .85 and y0 - .85 < y < y1 + .85 for x0, x1, y0, y1, _ in LAWNS): err('лунка на бордюре газона', o)
print('ЛУНОК', np_, 'НЕЛЕПОСТИ', {k: (len(v), v[:5]) for k, v in ERR.items()} or 'нет', flush=True)
if a.get('audit') == '1':
    for o in [o for o in bpy.data.objects if o.name.startswith('Tree6_')]:
        p = o.matrix_world.translation; print('УЛИЦА', o.name, [round(v, 2) for v in p], sorted({q.name for q in bpy.data.objects if q != o and q.type == 'MESH' and (q.matrix_world.translation - p).length < 1.3})[:8], flush=True)
    for me, w in CARS: print('МАШИНА', me.name, w, {m.name: round(float(np.mean([q.center.x for q in me.polygons if q.material_index == i] or [0])), 2) for i, m in enumerate(me.materials) if m and any(k in m.name.lower() for k in ('tail', 'red', 'head', 'light', 'lamp', 'plate'))}, flush=True)
    sys.exit(0)
