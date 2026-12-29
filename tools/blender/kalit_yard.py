# -*- coding: utf-8 -*-
"""Живой двор комплекса: детская площадка, тренажёры, перголы с посадками, цветники, скамьи и люди. Выполняется внутри kalit_complex.py (yard=0 — без него).
Координаты: x вдоль домов, y вглубь двора. После пересъёмки облёта контуры новых зон добавить в web/photo/places.json."""
RY = random.Random(11)
NAT = os.path.join(HERE, '..', '..', 'assets-inbox', 'polyhaven_nature')
def lin(hx): return tuple((((int(hx[i:i + 2], 16) / 255) + .055) / 1.055) ** 2.4 for i in (1, 3, 5))
def scan(nm, tex, tile, col=None, sat=1.0, val=1.0, bump=1.0, box=False, fleck=0.0, spots=.18):
    """Материал из настоящего скана (цвет, рельеф, блеск), лежит по мировым координатам. col — перекраска с сохранением рисунка, fleck — цветная крошка."""
    m = bpy.data.materials.new(nm); m.use_nodes = True; t = m.node_tree; N_ = lambda k: t.nodes.new('ShaderNode' + k); L_ = t.links.new; b = t.nodes['Principled BSDF']; b.inputs['Specular IOR Level'].default_value = .3
    g, mp = N_('TexCoord' if box else 'NewGeometry'), N_('Mapping'); mp.inputs['Scale'].default_value = (1 / tile,) * 3; L_(g.outputs['Object' if box else 'Position'], mp.inputs[0])
    def img(k, cs):
        im = N_('TexImage'); im.image = bpy.data.images.load(os.path.join(NAT, 'tex', f'{tex}_{k}.jpg'), check_existing=True); im.image.colorspace_settings.name = cs; L_(mp.outputs[0], im.inputs[0])
        if box: im.projection = 'BOX'; im.projection_blend = .2
        return im
    d, r, n = img('diffuse', 'sRGB'), img('rough', 'Non-Color'), img('nor_gl', 'Non-Color'); out_ = d.outputs[0]
    if col:                                                          # рисунок в серый вокруг единицы, цвет свой
        px = np.empty(len(d.image.pixels), np.float32); d.image.pixels.foreach_get(px); mean = float((px.reshape(-1, 4)[::97, :3] @ np.array((.2126, .7152, .0722))).mean()) ** 2.2
        bw, k_, mx = N_('RGBToBW'), N_('Math'), N_('MixRGB'); k_.operation = 'DIVIDE'; k_.inputs[1].default_value = max(mean, .003); mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; mx.inputs[2].default_value = (*lin(col), 1); L_(out_, bw.inputs[0]); L_(bw.outputs[0], k_.inputs[0]); L_(k_.outputs[0], mx.inputs[1]); out_ = mx.outputs[0]
    if fleck:                                                        # крошка: зёрна светлее и темнее
        vo, cr, mx = N_('TexVoronoi'), N_('MapRange'), N_('HueSaturation'); vo.inputs['Scale'].default_value = 130; L_(g.outputs['Object' if box else 'Position'], vo.inputs['Vector']); sp = N_('SeparateColor'); L_(vo.outputs['Color'], sp.inputs[0]); L_(sp.outputs[0], cr.inputs[0]); cr.inputs[3].default_value, cr.inputs[4].default_value = 1 - fleck, 1 + fleck; L_(out_, mx.inputs['Color']); L_(cr.outputs[0], mx.inputs['Value']); out_ = mx.outputs[0]
    nz, mr, hs = N_('TexNoise'), N_('MapRange'), N_('HueSaturation'); nz.inputs['Scale'].default_value, nz.inputs['Detail'].default_value = .55, 6; L_(g.outputs['Object' if box else 'Position'], nz.inputs['Vector']); L_(nz.outputs[0], mr.inputs[0]); mr.inputs[1].default_value, mr.inputs[2].default_value, mr.inputs[3].default_value, mr.inputs[4].default_value = .3, .7, val * (1 - spots), val * (1 + spots)
    hs.inputs['Saturation'].default_value = sat; L_(out_, hs.inputs['Color']); L_(mr.outputs[0], hs.inputs['Value']); L_(hs.outputs[0], b.inputs['Base Color']); L_(r.outputs[0], b.inputs['Roughness'])
    if box: bm, bw = N_('Bump'), N_('RGBToBW'); bm.inputs['Distance'].default_value = .004; bm.inputs['Strength'].default_value = .6 * bump; L_(d.outputs[0], bw.inputs[0]); L_(bw.outputs[0], bm.inputs['Height']); L_(bm.outputs[0], b.inputs['Normal'])
    else: nm_ = N_('NormalMap'); nm_.space = 'WORLD'; nm_.inputs[0].default_value = bump; L_(n.outputs[0], nm_.inputs[1]); L_(nm_.outputs[0], b.inputs['Normal'])
    return m
def rub(nm, hx, val=1.0): c = tuple((((int(hx[i:i + 2], 16) / 255) + .055) / 1.055) ** 2.4 * val for i in (1, 3, 5)); return flat(nm, tuple(v * .72 for v in c), .88)
EP = lambda nm, c: scan(nm, 'rubberized_track', 2.0, c, fleck=.32)
YM = {'edge': rub('YEdge', '#B4AC9E'), 'post': rub('YPost', '#8F6E4A'), 'panel': scan('YPanel', 'wood_floor_deck', 1.2, '#C2A274', box=True), 'sand': scan('YSand', 'playground_sand', 2.1, sat=.92, val=1.75, bump=1.3), 'terra': EP('YTerra', '#9A5138'), 'sage': EP('YSage', '#66775A'), 'cream': EP('YCream', '#B9AA8E'), 'teal': EP('YTeal', '#35616A'), 'stone': scan('YStone', 'precast_stone_paving', 2.2, sat=.45, val=1.25), 'wood': scan('YWood', 'wood_floor_deck', 1.8, '#8A6A4A', box=True), 'dark': rub('YDark', '#3A3531'), 'net': rub('YNet', '#A84A33'), 'white': rub('YWhite', '#D8D0C2'), 'mulch': scan('YMulch', 'yellow_flower_mulch', 2.0, sat=.8, val=.6),
      'roof_t': scan('YRoofT', 'wood_floor_deck', 1.8, '#8E4A33', box=True), 'roof_b': scan('YRoofB', 'wood_floor_deck', 1.8, '#3E5A5E', box=True), 'fl0': rub('YFl0', '#C06A8E'), 'fl1': rub('YFl1', '#E3B34C'), 'fl2': rub('YFl2', '#8D77B5'), 'fl3': rub('YFl3', '#E9E2D2')}
for k_ in ('roof_t', 'roof_b'): YM[k_].node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .04     # крашеное дерево не бликует добела
if 'Court' in bpy.data.objects: _c = bpy.data.objects['Court']; _c.data.materials[0] = EP('YCourt', '#8F4A38')   # насыщенная терракота вместо розового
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
OBST = [[(-14.2, 41.8), (14.2, 41.8), (14.2, 57.2), (-14.2, 57.2)]]
def blob(cx, cy_, rx, ry, seed, z, mat, n=90, amp=.10):               # мягкое пятно покрытия
    q = random.Random(seed); ph = [q.uniform(0, 6.28) for _ in range(3)]
    P = [];
    for i in range(n): t = 2 * math.pi * i / n; k = 1 + amp * (math.sin(2 * t + ph[0]) + .6 * math.sin(3 * t + ph[1]) + .4 * math.sin(5 * t + ph[2])); c, s_ = math.cos(t), math.sin(t); P.append((cx + rx * k * math.copysign(abs(c) ** .75, c), cy_ + ry * k * math.copysign(abs(s_) ** .75, s_)))
    o = poly('YBlob', P, z, YM[mat], 0); o.data.materials.append(YM['edge']); o.data.polygons.foreach_set('material_index', [0] + [1] * n); OBST.append(P); return P

# ---- детская площадка: песочный фон, терракотовая дорожка, шалфейные острова
PX, PY = -41.0, 48.5
from mathutils import noise as NS
def sandpit(P, z, amp, nm='YSandpit'):                              # песок сеткой: бугры, ямки у снарядов, край утоплен
    c = np.mean(P, 0); K, n = 46, len(P); v = [(c[0], c[1], z)]; f_ = []
    for k_ in range(1, K + 1):
        q = k_ / K
        for i in range(n):
            x, y = c[0] + (P[i][0] - c[0]) * q, c[1] + (P[i][1] - c[1]) * q; e = min(1, (1 - q) * 9)
            v.append((x, y, z + e * .06 + e * amp * (NS.noise((x * .55, y * .55, 1)) + .55 * NS.noise((x * 1.7, y * 1.7, 5)) + .3 * NS.noise((x * 4.5, y * 4.5, 9)))))
    for i in range(n): f_.append([0, 1 + i, 1 + (i + 1) % n])
    for k_ in range(K - 1):
        for i in range(n): a0, b0 = 1 + k_ * n, 1 + (k_ + 1) * n; f_.append([a0 + i, b0 + i, b0 + (i + 1) % n, a0 + (i + 1) % n])
    me = bpy.data.meshes.new(nm); me.from_pydata(v, [], f_); me.materials.append(YM['sand']); me.polygons.foreach_set('use_smooth', [True] * len(f_)); put(me, Matrix(), nm)
blob(PX, PY, 15.6, 7.2, 3, .185, 'cream', n=260, amp=.035); sandpit(blob(PX, PY, 14.7, 6.4, 3, .12, 'mulch', n=260, amp=.035), .178, .034)
blob(PX - 7.8, PY + .4, 3.6, 3.1, 12, .292, 'teal'); blob(PX + 8.4, PY - 1.0, 4.6, 3.0, 8, .292, 'terra'); blob(PX - .2, PY + 4.3, 3.6, 1.7, 9, .292, 'sage')
k = Kit()                                                            # купол из каната
G_ = [[(2.3 * math.cos(math.radians(e)) * math.cos(t), 2.3 * math.cos(math.radians(e)) * math.sin(t), 2.5 * math.sin(math.radians(e))) for t in [2 * math.pi * i / 12 for i in range(13)]] for e in (0, 22, 44, 66, 84)]
[k.curve(r_, .045 if i in (0, 4) else .03, 'net') for i, r_ in enumerate(G_)]; [k.curve([r_[j] for r_ in G_], .05, 'white') for j in range(12)]; k.done(PX - 7.8, PY + .4)
k = Kit()                                                            # игровая башня с крышей, горкой и мостиком
for bx in (0, 3.6):
    for x, y in ((-.8, -.8), (.8, -.8), (.8, .8), (-.8, .8)): k.rod((bx + x, y, 0), (bx + x, y, 3.3), .07, 'post')
    k.box(bx - .9, bx + .9, -.9, .9, 1.45, 1.55, 'wood'); [k.box(bx - .85, bx + .85, y - .03, y + .03, 1.6, 2.2, 'panel') for y in (-.82, .82)]; v = [(bx - 1.15, -1.15, 3.2), (bx + 1.15, -1.15, 3.2), (bx + 1.15, 1.15, 3.2), (bx - 1.15, 1.15, 3.2), (bx, 0, 4.2)]; k.add(v, [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4], [3, 2, 1, 0]], 'roof_t' if bx == 0 else 'roof_b')
[k.box(.95 + i * .24, 1.13 + i * .24, -.45, .45, 1.44, 1.52, 'wood') for i in range(8)]; [k.curve([(.9, y, 2.1), (1.8, y, 1.95), (2.7, y, 2.1)], .025, 'dark') for y in (-.45, .45)]
P = [(-.9 - t * 3.0, 1.5 * (1 - t) ** 1.25 + .12) for t in [i / 10 for i in range(11)]]; k.add([(x, y, z + dz) for x, z in P for y, dz in ((-.36, .22), (-.32, 0), (.32, 0), (.36, .22))], [[i * 4 + j, i * 4 + j + 1, i * 4 + j + 5, i * 4 + j + 4] for i in range(10) for j in range(3)], 'net'); k.done(PX + 6.2, PY - .6, .25)
k = Kit()                                                            # качели на четверых
for x in (-2.6, 0, 2.6): k.rod((x, -1.0, 0), (x, 0, 2.5), .055, 'white'); k.rod((x, 1.0, 0), (x, 0, 2.5), .055, 'white')
k.rod((-2.7, 0, 2.5), (2.7, 0, 2.5), .06, 'terra')
for x, s_ in ((-1.8, .5), (-.8, -.2), (.8, .35), (1.8, -.6)): [k.rod((x + d, 0, 2.5), (x + d, s_, .62), .014, 'dark', n=4) for d in (-.2, .2)]; k.box(x - .25, x + .25, s_ - .13, s_ + .13, .56, .61, 'dark')
k.done(PX - .2, PY + 4.0, .08)
k = Kit()                                                            # песочница под навесом-листом
[k.rod((2.0 * math.cos(t), 2.0 * math.sin(t), .18), (2.0 * math.cos(t + .53), 2.0 * math.sin(t + .53), .18), .13, 'wood') for t in [2 * math.pi * i / 12 for i in range(12)]];  k.rod((0, 1.9, 0), (0, 1.5, 3.0), .08, 'white'); k.rod((0, 1.5, 3.0), (0, -.2, 3.25), .05, 'white')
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
def ground_z(x, y): return .135 if any(x0 < x < x1 and y0 < y < y1 for x0, x1, y0, y1, _ in LAWNS) else .015     # газон выше дорожки
def bench(x, y, ang=0): k = Kit(); k.box(-1.1, 1.1, -.24, .24, .38, .45, 'wood'); k.box(-1.1, 1.1, .2, .27, .5, .88, 'wood'); [k.box(q - .05, q + .05, -.2, .2, 0, .38, 'dark') for q in (-.85, .85)]; k.done(x, y, ang, .165 if 62 < y < 75 and abs(x) < 13 else ground_z(x, y))
OBST.append([(-13, 62), (13, 62), (13, 75), (-13, 75)]); slab('YRest', -13, 13, 62, 75, .165, YM['stone'], 4); pergola(-6.5, 69.5); pergola(6.5, 69.5)
for x, y, t in ((-24.6, 48, math.pi / 2), (-41, 57.4, math.pi), (-33, 57.4, math.pi), (24.8, 48, -math.pi / 2), (40, 57.4, math.pi), (-17, 52, -math.pi / 2), (17, 46, math.pi / 2), (0, 58.6, math.pi), (-9, 63.6, 0), (9, 63.6, 0)): bench(x, y, t)
# ---- земля под ногами: асфальт с заплатами и трещинами местами, плитка со швами, бетонный бордюр
def swap(old, new): bpy.data.materials[old].user_remap(new); return new
def asphalt():
    A_, B_ = scan('YAsphalt', 'road_damaged_clean', 2.2, '#5B5B5C', bump=1.3, fleck=.22, spots=.16), scan('YAsphaltB', 'asphalt_02', 3.0, '#5E5E5F', bump=1.2, spots=.12)
    t = A_.node_tree; N_ = lambda k: t.nodes.new('ShaderNode' + k); L_ = t.links.new; b = t.nodes['Principled BSDF']; g = N_('NewGeometry'); mp = N_('Mapping'); mp.inputs['Scale'].default_value = (1 / 3.0,) * 3; mp.inputs['Rotation'].default_value = (0, 0, .35); L_(g.outputs['Position'], mp.inputs[0])
    im = N_('TexImage'); im.image = bpy.data.images['asphalt_02_diffuse.jpg']; L_(mp.outputs[0], im.inputs[0]); bw, cr = N_('RGBToBW'), N_('MapRange'); L_(im.outputs[0], bw.inputs[0]); L_(bw.outputs[0], cr.inputs[0]); cr.inputs[1].default_value, cr.inputs[2].default_value, cr.inputs[3].default_value, cr.inputs[4].default_value = .02, .10, .28, 1   # тёмные трещины скана
    def noise(sc_, lo, hi, a0, a1, det=4):
        nz, mr = N_('TexNoise'), N_('MapRange'); nz.inputs['Scale'].default_value, nz.inputs['Detail'].default_value = sc_, det; L_(g.outputs['Position'], nz.inputs['Vector']); L_(nz.outputs[0], mr.inputs[0]); mr.inputs[1].default_value, mr.inputs[2].default_value, mr.inputs[3].default_value, mr.inputs[4].default_value = lo, hi, a0, a1; return mr.outputs[0]
    mask = noise(.09, .50, .60, 0, 1); mx = N_('MixRGB'); L_(mask, mx.inputs[0]); mx.inputs[1].default_value = (1, 1, 1, 1); L_(cr.outputs[0], mx.inputs[2])          # трещины только местами
    m1 = N_('MixRGB'); m1.blend_type = 'MULTIPLY'; m1.inputs[0].default_value = 1; L_(b.inputs['Base Color'].links[0].from_socket, m1.inputs[1]); L_(mx.outputs[0], m1.inputs[2])
    oil = N_('MixRGB'); L_(noise(.8, .66, .76, 0, .55, 6), oil.inputs[0]); L_(m1.outputs[0], oil.inputs[1]); oil.inputs[2].default_value = (.018, .018, .019, 1)       # пятна масла
    L_(oil.outputs[0], b.inputs['Base Color']); bpy.data.materials.remove(B_); return A_
AS = swap('asphalt', asphalt()); PV = swap('pave', scan('YPave', 'concrete_pavers_02', 2.0, '#918879', bump=1.35, spots=.14)); CU = swap('curb', scan('YCurb', 'road_damaged_clean', 1.6, '#A8A39A', box=True, fleck=.10, spots=.10)); GR = swap('OrbGrass', scan('YTurf', 'grass_ground', 2.2, '#566634' if a.get('grass', '1') == '1' else '#62783A', bump=1.0, spots=.26))
for l_ in list(TP.values()):                                         # приствольные круги у деревьев на газоне
    for x, y in l_:
        if abs(x) < 62 and -78 < y < 80 and ground_z(x, y) > .1:
            P = [(x + (.62 + .06 * math.sin(3 * t + x)) * math.cos(t), y + (.62 + .06 * math.sin(2 * t + y)) * math.sin(t)) for t in [2 * math.pi * i / 14 for i in range(14)]]; OBST.append(P); o = poly('YRing', P, .150, YM['mulch'], .1)
BL = [NT['NT_fl_gaz'], NT['NT_fl_peri'], NT['NT_fl_cel']]
def bed(x0, x1, y0, y1, kinds, step=.56):
    kinds = [k_ % 3 for k_ in kinds]; OBST.append([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
    r_ = min(x1 - x0, y1 - y0) * .45; slab('YBedEdge', x0 - .1, x1 + .1, y0 - .1, y1 + .1, .155, CU, r_ + .1); slab('YBed', x0, x1, y0, y1, .17, YM['mulch'], r_)
    for i in range(int((x1 - x0) / step)):
        for j in range(max(1, int((y1 - y0) / step))): s_ = RY.uniform(.95, 1.35); put(BL[RY.choice(kinds)], Matrix.Translation((x0 + (i + .5) * step + RY.uniform(-.15, .15), y0 + (j + .5) * step + RY.uniform(-.15, .15), .16)) @ Matrix.Rotation(RY.uniform(0, 6.28), 4, 'Z') @ Matrix.Scale(s_, 4), 'YTuft')
for q in ((-12, -1.5, 75.2, 76.8, (0, 3)), (1.5, 12, 75.2, 76.8, (2, 3)), (-12.5, -10.6, 63.5, 74, (1, 3)), (10.6, 12.5, 63.5, 74, (0, 2)), (-59, -46, 37.6, 39.0, (1, 0)), (-36, -23, 37.6, 39.0, (0, 3)), (23, 36, 37.6, 39.0, (2, 3)), (46, 59, 37.6, 39.0, (1, 2)), (-16, -4, 57.4, 58.4, (3, 2)), (4, 16, 57.4, 58.4, (0, 1))): bed(*q)
SH = [m for n, m in NT.items() if 'shrub' in n]
def shrub(x, y, h):
    if RY.random() < .07 or not any(x0 + .45 < x < x1 - .45 and y0 + .45 < y < y1 - .45 for x0, x1, y0, y1, _ in LAWNS): return                                     # живая изгородь не бывает ровной
    h *= RY.uniform(.8, 1.2); me = SH[RY.randrange(len(SH))]; s_ = h / TH_[me.name]; put(me, Matrix.Translation((x, y, .1)) @ Matrix.Rotation(RY.uniform(0, 6.28), 4, 'Z') @ Matrix.Diagonal((s_ * 1.25, s_ * 1.25, s_, 1)), 'YShrub', True)
for x0 in (-60, 22):
    for i in range(43): shrub(x0 + 4.0 + i * .68, 55.3 + RY.uniform(-.25, .25), RY.uniform(1.0, 1.5))
for i in range(48): shrub(-59.2 + RY.uniform(-.2, .2), 41 + i * .75, RY.uniform(1.0, 1.6)); shrub(58.2 + RY.uniform(-.2, .2), 41 + i * .75, RY.uniform(1.0, 1.6))

# ---- люди: те же, что на улице; во дворе живут группами
PPL = {}
for o in list(bpy.data.objects):
    if o.type == 'MESH' and o.data.name.startswith('P_'): PPL.setdefault(o.data.name, o)
print('люди-образцы', [(n, tuple(round(v, 1) for v in o.dimensions)) for n, o in PPL.items()], flush=True)
def man(kind, x, y, ang, s_=1.0):
    e = ((x - PX) / 14.4) ** 2 + ((y - PY) / 6.3) ** 2; z = .265 if e < 1 else .165 if abs(x) < 14 and 42 < y < 57 or abs(x) < 13 and 62 < y < 75 else .195 if ((x - 41) / 14) ** 2 + ((y - 48.5) / 6.2) ** 2 < 1 else ground_z(x, y)   # на чём стоит
    q = [o for n, o in PPL.items() if kind in n]
    if not q: return
    o = q[0]; w = o.matrix_world; loc, rot, sc_ = w.decompose(); put(o.data, Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(ang), 4, 'Z') @ Matrix.Diagonal((*(v * s_ for v in sc_), 1)), 'YMan')
K_ = .66                                                             # дети: рост около 1,15 м
for q in (('Steve_Walking', PX - 4, PY - 1, 40, K_), ('Tereza', PX + 1.8, PY + 1.6, 200, K_), ('Katrin', PX - 5.2, PY + 2.2, 120, 1), ('Miguel', PX - 4.4, PY + 2.6, 250, 1), ('Steve_Walking', PX + 3.6, PY - 3.2, 150, K_), ('Tereza', PX + 10.2, PY + 2.4, 300, K_), ('Arnaud', PX + 11.6, PY + 1.4, 100, 1), ('Bettina', -41, 57.6, 180, 1), ('Philip_Sitting', -33, 57.6, 180, 1), ('Steve_Walking', PX - 9.8, PY - 2.4, 300, K_), ('Tereza', PX - 10.8, PY + 3, 60, K_),
          ('Steve_Walking', -6, 47, 80, 1.05), ('Arnaud', 5, 51, 260, 1), ('Tereza', 1.5, 46, 10, .95), ('Miguel', -2, 53, 200, 1), ('Steve_Walking', 38, 45.4, 30, 1), ('Peter', 36.6, 48.2, 180, 1), ('Tereza', 44.6, 49.6, 90, 1), ('Arnaud', 49.0, 47.6, 270, 1),
          ('Philip_Sitting', -7.5, 70.3, 0, 1), ('Bettina', -5.2, 70.3, 0, 1), ('Katrin', 4.4, 67.4, 30, 1), ('Peter', 5.4, 67.0, 240, 1), ('Bettina', 7.6, 70.3, 0, 1), ('Steve_Walking', -20.6, 60, 90, 1), ('Tereza', -20.1, 61.4, 90, 1), ('Tereza', 20.4, 52, 0, 1), ('Steve_Walking', 20, 41, 180, 1), ('Katrin', -21, 43, 10, 1), ('Steve_Walking', -20.4, 43.6, 10, K_), ('Miguel', 27, 58.4, 270, 1), ('Tereza', -48, 58.6, 90, 1), ('Steve_Walking', -46.8, 58.2, 90, 1), ('Arnaud', 12, 38.6, 200, 1), ('Katrin', -12, 38.4, 160, 1)): man(q[0], *q[1:4], q[4])

# ---- трава: плитки скошенного газона 1x1 м, у краёв мельче
def inside(P, X, Y):
    r_ = np.zeros(len(X), bool); P = np.array(P); x1, y1 = P[-1]
    for x2, y2 in P:
        q = (y1 > Y) != (y2 > Y); r_ ^= q & (X < (x2 - x1) * (Y - y1) / ((y2 - y1) or 1e-9) + x1); x1, y1 = x2, y2
    return r_
TILES = [m for n, m in NT.items() if 'grass' in n]; ng = 0
for x0, x1, y0, y1, r in LAWNS if a.get('grass', '1') == '1' else []:      # grass=0 — с высоты хватает скана газона, травинки только затеняют друг друга
    C_ = [(cx + r * math.cos(t), cy_ + r * math.sin(t)) for cx, cy_, t0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)) for t in [math.radians(t0 + 90 * q / 8) for q in range(9)]]; O_ = [p for p in OBST if max(q[0] for q in p) > x0 and min(q[0] for q in p) < x1 and max(q[1] for q in p) > y0 and min(q[1] for q in p) < y1]
    def ok(X, Y, h):
        r_ = np.ones(len(X), bool)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                r_ &= inside(C_, X + dx * h, Y + dy * h)
                for p in O_: r_ &= ~inside(p, X + dx * h, Y + dy * h)
        return r_
    X, Y = [q.ravel() for q in np.meshgrid(np.arange(x0 + .5, x1, 1.0), np.arange(y0 + .5, y1, 1.0))]
    for k_, st in ((1.0, .5), (.5, .25), (.25, .125)):
        if not len(X): break
        g_ = ok(X, Y, st * (.9 if k_ > .3 else .2))
        for x, y in zip(X[g_], Y[g_]): put(TILES[RY.randrange(len(TILES))], Matrix.Translation((x, y, .128)) @ Matrix.Rotation(RY.randrange(4) * math.pi / 2, 4, 'Z') @ Matrix.Diagonal((k_, k_, RY.uniform(.75, 1.05) * (.7 + .3 * k_), 1)), 'YGrass'); ng += 1
        X, Y = X[~g_], Y[~g_]; X, Y = np.concatenate([X + d * st / 2 for d in (-1, 1) for e in (-1, 1)]), np.concatenate([Y + e * st / 2 for d in (-1, 1) for e in (-1, 1)])
print('плиток травы', ng, flush=True)
