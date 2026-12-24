# -*- coding: utf-8 -*-
"""Улица перед домом Kalit: дорога, тротуар, зелень, фонари, соседи, машины, люди. Выполняется из kalit_tower.py.
Дом стоит на y ≥ 6.4; тротуар 0…6.4; дорога −13…0; напротив тротуар −18…−13 и дома дальше."""
YF = Y0 - r                                                         # линия фасада
NOX = a.get('skip', '').split(',')
fz = lambda p: put_lib(p)


def raw(path, only=None):
    """Модель glb целиком: список мешей (трансформы применены), материалы свои."""
    return imp(path, only=only)


def place(meshes, x, y, z=0.0, rot=0.0, scale=1.0, name='o'):
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(rot, 4, 'Z') @ Matrix.Scale(scale, 4); out = []
    for i, me in enumerate(meshes):
        o = bpy.data.objects.new('%s_%d' % (name, i), me); o.matrix_world = M; sc.collection.objects.link(o); out.append(o)
    return out


# ------------------------------------------------------------------ земля
def sheet(name, x0, x1, y0, y1, z, mat, n=2):
    m = M3(name); m.quad([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], mat); return inst(m.mesh(), 0, 0, 0)


XL = 170
sheet('Road', -XL, XL, -13, 0, -.14, 'asphalt'); sheet('Walk', -XL, XL, .16, YF + 60, 0, 'pave'); sheet('WalkFar', -XL, XL, -30, -13.16, 0, 'pave')
sheet('Ground', -900, 900, -900, 900, -.3, 'asphalt')
cb = M3('curb'); [cb.box(i * 1.0 + .003, i * 1.0 + .997, 0, .16, -.3, .012, 'curb', .014) for i in range(10)]; cbm = cb.mesh()
gt = M3('gutter'); [gt.box(i * .5 + .003, i * .5 + .497, -.30, -.003, -.2, -.133, 'curb', .006) for i in range(20)]; gtm = gt.mesh()
for i in range(-XL // 10, XL // 10):
    inst(cbm, i * 10, 0, 0); inst(gtm, i * 10, 0, 0); inst(cbm, i * 10 + 10, -13, 0, math.pi); inst(gtm, i * 10 + 10, -13, 0, math.pi)
mk = M3('marks')                                                     # разметка
for i in range(-28, 28):
    for y in (-3.3, -9.7):
        mk.quad([(i * 6, y - .06, -.1365), (i * 6 + 3, y - .06, -.1365), (i * 6 + 3, y + .06, -.1365), (i * 6, y + .06, -.1365)], 'paint_road')
for y in (-6.42, -6.62):
    mk.quad([(-XL, y - .05, -.1365), (17, y - .05, -.1365), (17, y + .05, -.1365), (-XL, y + .05, -.1365)], 'paint_road'); mk.quad([(24, y - .05, -.1365), (XL, y - .05, -.1365), (XL, y + .05, -.1365), (24, y + .05, -.1365)], 'paint_road')
for i in range(12):
    y = -12.6 + i * 1.06; mk.quad([(18.2, y, -.1360), (22.6, y, -.1360), (22.6, y + .55, -.1360), (18.2, y + .55, -.1360)], 'paint_road')
inst(mk.mesh(), 0, 0, 0)
mh = M3('manhole'); n = 48                                           # люки и решётки
mh.quad([(.36 * math.cos(2 * math.pi * i / n), .36 * math.sin(2 * math.pi * i / n), 0) for i in range(n)], 'anod')
for i in range(-5, 6):
    for j in range(-5, 6):
        if math.hypot(i, j) < 5.3 and (i + j) % 2:
            mh.box(i * .06 - .02, i * .06 + .02, j * .06 - .02, j * .06 + .02, 0, .006, 'anod', .002)
mhm = mh.mesh()
for x, y in ((-12, -4.8), (9, -8.1), (33, -4.6), (-36, -8.4)):
    inst(mhm, x, y, -.1385)

# ------------------------------------------------------------------ зелень в каменных кадках-грядках вдоль тротуара
VEG = lambda k: raw(os.path.join(INBOX, 'blender_v9', 'veg', k + '.glb'))


def leafy(me):
    """Лист просвечивает на солнце: добавляем рассеянное пропускание."""
    for m in me.materials:
        if m and m.name.startswith(('leaf', 'hedge_l')) and 'lf' not in m:
            m['lf'] = 1
            for p in [x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED']:
                c = tuple(p.inputs['Base Color'].default_value); t = m.node_tree.nodes.new('ShaderNodeBsdfTranslucent'); mx = m.node_tree.nodes.new('ShaderNodeMixShader'); o_ = [x for x in m.node_tree.nodes if x.type == 'OUTPUT_MATERIAL'][0]
                p.inputs['Base Color'].default_value = (c[0] * .9 + .015, c[1] * .78, c[2] * .8, 1); t.inputs['Color'].default_value = (min(1, c[0] * 2.4 + .05), min(1, c[1] * 1.9), c[2] * .8, 1); mx.inputs[0].default_value = .42
                m.node_tree.links.new(p.outputs[0], mx.inputs[1]); m.node_tree.links.new(t.outputs[0], mx.inputs[2]); m.node_tree.links.new(mx.outputs[0], o_.inputs[0])


BLD = lambda x0, x1, y0, y1: BEDS.append((x0, x1, y0, y1))
BEDS = []
if 'veg' not in NOX:
    TR = [VEG('tree_linden_8m'), VEG('tree_linden_7m'), VEG('tree_plane_11m')]; HB, BB = VEG('hedge_box_2m'), VEG('boxwood_ball_70'); GA, GB, LV = VEG('grass_reed_a'), VEG('grass_reed_b'), VEG('lavender')
    for L_ in TR + [HB, BB, GA, GB, LV]:
        for me in L_:
            leafy(me)
    pb = M3('bed'); w_, d_ = 5.2, 1.5                                # гряда с каменным бортом
    for x0, x1, y0, y1 in ((0, w_, 0, .16), (0, w_, d_ - .16, d_), (0, .16, .16, d_ - .16), (w_ - .16, w_, .16, d_ - .16)):
        pb.box(x0, x1, y0, y1, -.05, .42, 'lime_dark', .014)
    pb.quad([(.1, .1, .36), (w_ - .1, .1, .36), (w_ - .1, d_ - .1, .36), (.1, d_ - .1, .36)], 'soil'); pbm = pb.mesh()
    for i, x in enumerate((-41, -33.4, -25.8, -18.2, -10.6, 5.4, 13.0, 25.8, 33.4, 41)):
        if 16.5 < x + w_ and x < 23.5:
            continue
        inst(pbm, x, .9, 0); place(TR[i % 2], x + w_ / 2, .9 + d_ / 2, .3, RN.uniform(0, 6.28), RN.uniform(.92, 1.12), 'Tree')
        for k in range(9):
            q = x + .45 + k * .54 + RN.uniform(-.08, .08); y = .9 + RN.uniform(.4, 1.1)
            place(RN.choice((BB, GA, LV, GB, LV)), q, y, .35, RN.uniform(0, 6.28), RN.uniform(.6, .95), 'Pl')
    for i in range(11):                                              # другая сторона улицы
        x = -62 + i * 12.4; place(TR[(i + 1) % 2], x, -14.6, 0, RN.uniform(0, 6.28), RN.uniform(1.0, 1.3), 'TreeF')
    for x in (-17.2, 17.2):                                          # у входа и по углам: стриженые кусты в кадках
        place(BB, x, YF - .7, .5, 1, 1.3, 'Ball')
    for i, (x, y) in enumerate(((X0 + 1, YF + .9), (-8, YF + .7), (4.6, YF + .9), (X0 + NX * B - 1, YF + .8), (X0 + NX * B + r - 1, Y0 + 5), (X0 + NX * B + r - 1.2, Y0 + 10))):
        place(BB if i % 2 else GA, x, y, ztop + .05, i, 1.5, 'RoofG')

# ------------------------------------------------------------------ скамьи, урны, велопарковка, боллардные фонари
YD = lambda k: raw(os.path.join(INBOX, 'blender_v9', k + '.glb'))
for x in (-4.6, 3.2):
    place(YD('yard_bench'), x, 1.6, 0, 0, 1, 'Bench')
place(YD('yard_bin'), -2.6, 1.5, 0, 0, 1, 'Bin'); place(YD('yard_bike_rack'), 24.4, 2.6, 0, 0, 1, 'Bike')
for i in range(12):
    if i not in (8, 9):
        place(YD('yard_bollard_light'), -21 + i * 4.4, .45, 0, 0, 1, 'Boll')
if 'lamps' not in NOX:                                               # уличные фонари из набора
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=os.path.join(INBOX, 'fab', 'street_lamps_90_ztr', 'street_lamp_set.fbx'), use_anim=False); new = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update(); lampm = None
    for o in new:
        if o.type == 'MESH' and '068' in o.name:
            me = o.data; me.transform(o.matrix_world); P = np.array([v.co for v in me.vertices]); lo, hi = P.min(0), P.max(0); me.transform(Matrix.Translation((-(P[P[:, 2] < lo[2] + .05][:, 0].mean()), -(P[P[:, 2] < lo[2] + .05][:, 1].mean()), -lo[2])))
            me.materials.clear(); me.materials.append(MAT['anod']); lampm = me; print('фонарь', o.name, (hi - lo).round(2))
    for o in new:
        bpy.data.objects.remove(o)
    if lampm:
        for i in range(-4, 5):
            place([lampm], i * 15.2 + 2.2, .5, 0, math.pi / 2, 1.25, 'SLamp'); place([lampm], i * 15.2 + 9, -13.5, 0, -math.pi / 2, 1.25, 'SLampF')

# ------------------------------------------------------------------ соседние дома: свои модули другого рисунка
def nmat(k, c, sid, tile, **kw):
    MAT[k] = world_mat(k, s4(sid, 'diff'), tile, rough=s4(sid, 'rough'), mul=c, **kw)


nmat('brick', (.95, .80, .70), 'long_white_tiles', 1.6, sat=.6, vary=.05, dirt=.12); nmat('concr', (.92, .9, .88), 'concrete_wall_008', 3.2, vary=.03, dirt=.14); nmat('tile_f', (1.0, .97, .92), 'rectangular_facade_tiles', 3.0, vary=.03, dirt=.10); nmat('dark_f', (.42, .40, .39), 'concrete_tile_facade', 3.0, vary=.04, dirt=.10)
MAT['stucco_w'] = world_mat('stucco_w', s4('white_stucco', 'diff'), 2.4, r=(.75, .95), rough=s4('white_stucco', 'rough'), mul=(1, .97, .92), vary=.02, dirt=.12)


def nbay(kind, var):
    k = ('n', kind, var)
    if k in BAY:
        return BAY[k]
    m = M3('nb%s%d' % (kind, var)); W_, h = 3.6, 3.1; wall, x0, x1, z0, z1, fr = {'a': ('brick', .55, W_ - .55, .75, 2.7, 'anod'), 'b': ('stucco_w', .35, W_ - .35, .25, 2.75, 'anod'), 'c': ('tile_f', .7, W_ - .7, .55, 2.65, 'in0'), 'd': ('dark_f', .25, W_ - .25, .35, 2.85, 'alu')}[kind]
    for a0, a1, c0, c1 in ((0, x0, 0, h), (x1, W_, 0, h), (x0, x1, 0, z0), (x0, x1, z1, h)):
        m.box(a0, a1, -.0, .32, c0, c1, wall)
    m.box(x0 - .03, x1 + .03, -.05, .2, z0 - .05, z0, 'alu', .004)
    mid = (x0 + x1) / 2; frame(m, x0, mid, .15, z0, z1, fr); frame(m, mid, x1, .15, z0, z1, fr)
    interior(m, x0, x1, z0, z1, var)
    if kind in 'bc' and var % 2 == 0:                                # балкон
        m.box(x0 - .1, x1 + .1, -1.25, 0, z0 - .22, z0 - .05, 'concr', .01); m.quad([(x0 - .1, -1.22, z0), (x1 + .1, -1.22, z0), (x1 + .1, -1.22, z0 + 1.0), (x0 - .1, -1.22, z0 + 1.0)], 'rglass'); m.box(x0 - .1, x1 + .1, -1.25, -1.2, z0 + 1.0, z0 + 1.05, 'anod', .005)
        for xs in (x0 - .1, x1 + .07):
            m.box(xs, xs + .03, -1.2, 0, z0 + 1.0, z0 + 1.05, 'anod'); m.box(xs, xs + .03, -1.22, -1.18, z0 - .05, z0 + 1.0, 'anod')
    if kind == 'a' and var == 3:
        m.box(x1 + .02, x1 + .5, -.32, -.02, .9, 1.5, 'in0', .02)     # кондиционер
    BAY[k] = m.mesh(); return BAY[k]


def neighbour(X, Y, nx, ny, fl, kind, rot=0.0, seed=1):
    """Соседний дом: первый этаж с витринами, пролёты, парапет, техника на крыше. (X, Y) — середина фасада, rot — поворот."""
    Q = random.Random(seed); W_, h, gh = 3.6, 3.1, 4.4; Lx, Ly = nx * W_, ny * W_; R = Matrix.Translation((X, Y, 0)) @ Matrix.Rotation(rot, 4, 'Z')
    def at(me, x, y, z, an):
        o = bpy.data.objects.new(me.name, me); o.matrix_world = R @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(an, 4, 'Z'); sc.collection.objects.link(o)
    wall = {'a': 'brick', 'b': 'stucco_w', 'c': 'tile_f', 'd': 'dark_f'}[kind]; k = ('g', kind)
    for q in range(3):
        if (k, q) not in BAY:
            m = M3('ng%s%d' % (kind, q)); m.box(0, .3, -.05, .3, 0, gh, 'concr', .01); m.box(.3, W_, -.05, .3, gh - .7, gh, 'concr', .01); m.box(.3, W_, .02, .25, 0, .3, 'lime_dark'); frame(m, .3, W_, .12, .3, gh - .7, 'anod', split=2.6); interior(m, .02, W_ - .02, .05, gh - .7, (0, 4, 2)[q], 5); m.box(.8, 2.8, .10, .12, gh - .5, gh - .25, 'sign' if q == 1 else 'anod', .003); BAY[(k, q)] = m.mesh()
    for sx, sy, an, n in ((-Lx / 2, 0, 0, nx), (Lx / 2, 0, math.pi / 2, ny), (Lx / 2, Ly, math.pi, nx), (-Lx / 2, Ly, -math.pi / 2, ny)):
        for i in range(n):
            px, py = sx + math.cos(an) * i * W_, sy + math.sin(an) * i * W_; at(BAY[(k, Q.randrange(3))], px, py, 0, an)
            for f_ in range(fl):
                at(nbay(kind, Q.randrange(6)), px, py, gh + f_ * h, an)
    H_ = gh + fl * h; m = M3('nroof%d' % seed); m.box(-Lx / 2 + .1, Lx / 2 - .1, .1, Ly - .1, H_ - .3, H_ + .02, 'roof')
    for a0, a1, b0_, b1_ in ((-Lx / 2 - .12, Lx / 2 + .12, -.12, .3), (-Lx / 2 - .12, Lx / 2 + .12, Ly - .3, Ly + .12), (-Lx / 2 - .12, -Lx / 2 + .3, .3, Ly - .3), (Lx / 2 - .3, Lx / 2 + .12, .3, Ly - .3)):
        m.box(a0, a1, b0_, b1_, H_ - .25, H_ + .9, wall if kind != 'a' else 'concr', .015)
    m.box(-2.5, 2.5, Ly * .4, Ly * .4 + 4, H_, H_ + 2.6, 'concr', .02)
    for i in range(5):
        x = Q.uniform(-Lx * .4, Lx * .4); y = Q.uniform(2, Ly - 3); m.box(x, x + 1.5, y, y + 1.1, H_ + .02, H_ + 1.2, 'alu', .03)
    o = bpy.data.objects.new('NRoof', m.mesh()); o.matrix_world = R; sc.collection.objects.link(o)


if 'nb' not in NOX:
    neighbour(-37, 9.5, 8, 5, 6, 'b', seed=3); neighbour(-70, 8.5, 8, 5, 8, 'a', seed=4); neighbour(43.5, 9.0, 9, 5, 7, 'c', seed=5); neighbour(80, 10, 9, 5, 5, 'a', seed=6)
    for i, (x, n, fl, k) in enumerate(((-66, 9, 7, 'c'), (-32, 8, 5, 'a'), (1, 9, 6, 'd'), (35, 8, 7, 'b'), (68, 9, 5, 'c'))):   # напротив: смотрят на нас
        neighbour(x, -19.5, n, 4, fl, k, rot=math.pi, seed=20 + i)
    for i, (x, y, n, fl, k) in enumerate(((-24, 62, 8, 14, 'd'), (18, 70, 9, 11, 'b'), (58, 58, 7, 16, 'c'), (-62, 66, 7, 12, 'c'), (96, 72, 8, 13, 'a'), (-100, 60, 8, 10, 'b'))):
        neighbour(x, y, n, 5, fl, k, seed=40 + i)

    for i, (x, y, n, fl, k, ro) in enumerate(((150, 14, 9, 9, 'b', -math.pi / 2), (176, -12, 8, 15, 'd', -math.pi / 2), (150, -40, 8, 8, 'a', -math.pi / 2), (118, 12, 7, 6, 'b', 0), (106, -19.5, 9, 7, 'b', math.pi), (-150, 16, 9, 10, 'c', math.pi / 2), (-172, -10, 8, 14, 'b', math.pi / 2), (-150, -38, 8, 8, 'd', math.pi / 2), (-108, 9, 9, 6, 'c', 0), (-102, -19.5, 9, 6, 'b', math.pi), (30, -75, 9, 13, 'c', math.pi), (-30, -80, 9, 11, 'b', math.pi), (85, -78, 8, 15, 'a', math.pi))):
        neighbour(x, y, n, 5, fl, k, rot=ro, seed=60 + i)
exec(compile(R_('kalit_traffic.py'), 'kalit_traffic.py', 'exec'))
light('Sun', 'SUN', 0, 0, 100, 5, (1, .92, .82), aim=(.3, 1, -.7), angle=math.radians(.53)) if 'light' in globals() else None
if 'light' not in globals():
    ld = bpy.data.lights.new('Sun', 'SUN'); ld.angle = math.radians(.53); ld.color = (1, .93, .84); lo_ = bpy.data.objects.new('Sun', ld); sc.collection.objects.link(lo_)
