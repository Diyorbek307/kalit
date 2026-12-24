# -*- coding: utf-8 -*-
"""Неоклассика (версия 5): молдинги, карниз с порезкой, кессоны с подсветкой, белый мрамор, дуб, латунь, бронзовые зеркала.
Выполняется внутри kalit_apartment.py после kalit_mats.py. Образцы стиля — пины пользователя, их картинки в сцену не входят."""


# ------------------------------------------------------------------ геометрия
def mesh_obj(name, V_, F_, mat, UV_=None, sharp=32):
    me = bpy.data.meshes.new(name); me.from_pydata([(p[0], -p[2], p[1]) for p in V_], [], F_); me.validate()
    b = bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-6); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free()
    uv = me.uv_layers.new(name='UVMap')
    for f in me.polygons:                                            # развёртка в метрах по главной оси
        n = [abs(c) for c in f.normal]
        for li in f.loop_indices:
            c = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (c.x, c.y) if n[2] > .7 else (c.x, c.z) if n[1] > n[0] else (c.y, c.z)
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(sharp))
    me.materials.append(MAT[mat]); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    return o


def arc(cx, cy, r, a0, a1, n=7):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / (n - 1))), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / (n - 1)))) for i in range(n)]


def sweep(name, poly, prof, plane, mat, closed=True, flip=1):
    """Ведёт профиль [(внутрь контура d, от плоскости h)] вдоль ломаной с углами «на ус». plane(u, v, h) → точка плана (x, y, z)."""
    P = [np.array(p, float) for p in poly]; n = len(P); V_, F_ = [], []; m = len(prof)
    nr = lambda p, q: np.array([-(q - p)[1], (q - p)[0]]) / np.linalg.norm(q - p) * flip
    for i in range(n):
        a_ = nr(P[i - 1], P[i]) if closed or i else None; b_ = nr(P[i], P[(i + 1) % n]) if closed or i < n - 1 else None
        a_ = b_ if a_ is None else a_; b_ = a_ if b_ is None else b_
        k = (a_ + b_) / (1 + a_ @ b_)
        V_ += [plane(*(P[i] + k * d), h) for d, h in prof]
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        F_ += [(i * m + t, i * m + t + 1, j * m + t + 1, j * m + t) for t in range(m - 1)]
    if not closed:
        F_ += [tuple(range(m)), tuple(range((n - 1) * m, n * m))]
    return mesh_obj(name, V_, F_, mat)


WX0 = lambda u, v, h: (h, v, u)                                      # стена x=0: u — z, v — высота
WX6 = lambda u, v, h: (6 - h, v, u)
WZ0 = lambda u, v, h: (u, v, h)
WZ5 = lambda u, v, h: (u, v, 5 - h)
CEI = lambda y: (lambda u, v, h: (u, y - h, v))
AT = lambda z: (lambda u, v, h: (u, v, z + h))
rect = lambda u0, u1, v0, v1: [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
# молдинг рамки 34 мм: полочка, гусёк, валик
P_BIG = [(0, 0), (0, .006), (.002, .008), (.005, .008)] + arc(.012, .008, .006, 180, 0, 8) + [(.0195, .0085)] + arc(.0285, .0165, .008, 180, 270, 6) + [(.031, .0085), (.0318, .0065), (.034, .0062), (.034, 0)]
P_THIN = [(0, 0), (0, .003)] + arc(.0055, .003, .0045, 180, 0, 7) + [(.011, .003), (.011, 0)]
P_DOOR = [(0, 0), (0, .0045)] + arc(.006, .0045, .0045, 180, 20, 6) + arc(.0165, .009, .0062, 200, 262, 5) + [(.020, .0025), (.022, .002), (.022, 0)]


def panel(name, plane, u0, u1, v0, v1, mat, big=True):
    sweep(name + '_a', rect(u0, u1, v0, v1), P_BIG if big else P_DOOR, plane, mat)
    if big and min(u1 - u0, v1 - v0) > .3:
        sweep(name + '_b', rect(u0 + .062, u1 - .062, v0 + .062, v1 - .062), P_THIN, plane, mat)


# ------------------------------------------------------------------ материалы
MAT['wall_neo'] = lime('wall_neo', '#B3A99B', '#BFB5A7', tile=2.6, bump=.00022, grain=.10, amp=.8)
MAT['trim'] = plain('trim', '#BDB3A6', .36, .5, 1.2)
MAT['ceil_neo'] = lime('ceil_neo', '#DDD6CB', '#E5DFD5', tile=2.4, bump=.00018, grain=.08, amp=.8)
MAT['trim_white'] = plain('trim_white', '#E2DBD0', .42, .56, 1.2)
MAT['lacquer'] = plain('lacquer', '#D3CBBF', .26, .38, 1.1, coat=.15)
MAT['calacatta'] = stone('calacatta', 'calacatta', 1.7, gamma=1.25, mul=(.94, .93, .91), r=(.04, .15), smear=.05)
MAT['viola'] = stone('viola', 'viola', 2.3, sat=.42, mul=(.93, .92, .90), r=(.04, .16), smear=.05)
MAT['nero'] = stone('nero', 'nero', 1.4, r=(.03, .14), smear=.06)
MAT['cala_floor'] = stone('cala_floor', 'calacatta', 1.55, rot=31, mul=(.93, .92, .90), r=(.05, .17), smear=.09)
MAT['oakv'] = wood('oakv', 'white_oak_veneer', 1.1, (.90, .80, .68), sat=.72, gamma=1.25, r=(.34, .5), vary=.08)
MAT['oakv_plain'] = wood('oakv_plain', 'white_oak_veneer', 1.1, (.90, .80, .68), sat=.72, gamma=1.25, r=(.34, .5), island=False)
MAT['smoke_oak'] = wood('smoke_oak', 'black_walnut_veneer_02', 1.0, (.56, .47, .40), sat=.72, gamma=1.25, r=(.18, .34), box_=True, island=False, coat=.3)
MAT['velvet_olive'] = cloth4('velvet_olive', 'velour_velvet', .5, '#4E4F33', bump=.0004, sheen=.8, sr=.28, rough=.75, nap=.17, gray=.13)
MAT['tweed'] = cloth4('tweed', 'wool_boucle', .5, '#CFC4B2', bump=.0018, gray=.2)
MAT['bronze_mirror'] = plain('bronze_mirror', '#8E7763', .012, .03, 1.5, metal=1)
MAT['amber_shelf'] = thin_glass('amber_shelf', (.86, .60, .33, 1))
MAT['glass_amber'] = real_glass('glass_amber', (.93, .66, .36, 1))
MAT['bar_light'] = glow('bar_light', '#FFE9CF', 11, 9)
MAT['shadow_gap'] = plain('shadow_gap', '#0B0A09', .8, .9)

# ------------------------------------------------------------------ замена отделки
sh_ = bpy.data.objects['Shell'].data
for i, m in enumerate(sh_.materials):
    if m.name.startswith('plaster'):
        sh_.materials[i] = MAT['wall_neo']
    elif m.name.startswith('cabinet'):
        sh_.materials[i] = MAT['trim']
swap('Ceiling', {'ceiling': MAT['ceil_neo']})
for q in ('Island', 'KitchenRun', 'Splash_', 'Fill_', 'KitchenTall'):
    swap(q, {'travertine': MAT['calacatta'], 'smoked': MAT['lacquer'], 'oak': MAT['lacquer'], 'gunmetal': MAT['brass_brushed'], 'steel': MAT['brass_brushed']}) 
swap('TVWall', {'travertine': MAT['viola'], 'smoked': MAT['oakv_plain']})
swap('dining_table', {'*': MAT['smoke_oak']})
for o in [o for o in bpy.data.objects if o.name.startswith('armchair') and o.type == 'MESH']:
    me = o.data; me.materials.append(MAT['velvet_olive']); j = len(me.materials) - 1
    for f in me.polygons:
        if (o.matrix_world @ f.center).z > .062:
            f.material_index = j
for o in bpy.data.objects:
    if o.name.startswith('extra_') and 'abo_pillow_texture' in o.name:
        for i in range(len(o.data.materials)):
            o.data.materials[i] = MAT['tweed']
# столик: столешница из той же брекчии
for o in [o for o in bpy.data.objects if o.name.startswith('coffee_table') and o.type == 'MESH']:
    print('столик:', [m.name for m in o.data.materials])
    for i, m in enumerate(o.data.materials):
        o.data.materials[i] = MAT['viola'] if 'Stone' in m.name else MAT['smoke_oak']

# ------------------------------------------------------------------ кухня
for n in [o.name for o in bpy.data.objects if o.name.startswith(('Cookbook', 'Fill_shelf'))]:
    bpy.data.objects.remove(bpy.data.objects[n])


def drop_parts(prefix, test):
    """Убирает отдельные детали слитной модели по габаритам (x0,x1,z0,z1,y0,y1)."""
    for o in [o for o in bpy.data.objects if o.name.startswith(prefix) and o.type == 'MESH']:
        o.data = o.data.copy(); b = bmesh.new(); b.from_mesh(o.data); seen, kill = set(), []
        for v in b.verts:
            if v in seen:
                continue
            st, vs = [v], []; seen.add(v)
            while st:
                q = st.pop(); vs.append(q)
                for e in q.link_edges:
                    w = e.other_vert(q)
                    if w not in seen:
                        seen.add(w); st.append(w)
            c = [o.matrix_world @ q.co for q in vs]; X_, Y_, Z_ = [p.x for p in c], [p.z for p in c], [-p.y for p in c]
            if test(min(X_), max(X_), min(Z_), max(Z_), min(Y_), max(Y_)):
                kill += vs
        bmesh.ops.delete(b, geom=kill, context='VERTS'); b.to_mesh(o.data); b.free(); print('убрано вершин', prefix, len(kill))


drop_parts('KitchenDecor', lambda x0, x1, z0, z1, y0, y1: y0 > 1.7)
drop_parts('KitchenRun', lambda x0, x1, z0, z1, y0, y1: y0 > 1.7)
KF = AT(.6125)                                                       # фасады низа: рамка-молдинг и латунные ручки
FR = [(.004, .2985, .1015, .4785), (.004, .2985, .4815, .85)]
for x0, x1, split in ((.3015, .8985, 1), (.9015, 1.4985, 1), (1.5015, 2.0985, 0), (2.1015, 2.6985, 0), (2.7015, 3.2985, 1)):
    FR += [(x0, x1, .1015, .4785), (x0, x1, .4815, .8485)] if split else [(x0, x1, .1015, .8485)]
for i, (x0, x1, y0, y1) in enumerate(FR):
    panel('KFr%d' % i, KF, x0 + .045, x1 - .045, y0 + .045, y1 - .045, 'lacquer', False)


def handle(name, x, y, z, w, vert=False, r=.0045):
    d = (0, w / 2) if vert else (w / 2, 0); s = .024
    a_, b_ = (x - d[0], y - d[1]), (x + d[0], y + d[1])
    tube(name, [(a_[0], a_[1], z + s), (x, y, z + s), (b_[0], b_[1], z + s)], r, 'brass_brushed')
    for k, q in enumerate((a_, b_)):
        c = (q[0] + (x - q[0]) * .16, q[1] + (y - q[1]) * .16)
        tube('%s_p%d' % (name, k), [(c[0], c[1], z - .001), (c[0], c[1], z + s / 2), (c[0], c[1], z + s)], r * .8, 'brass_brushed')
        tube('%s_c%d' % (name, k), [(q[0], q[1], z + s), (q[0] + (q[0] - x) * .03, q[1] + (q[1] - y) * .03, z + s)], r * 1.5, 'brass_brushed')


for i, (x0, x1, y0, y1) in enumerate(FR):
    if x1 - x0 > .4:
        handle('KH%d' % i, (x0 + x1) / 2, y1 - .023, .6125, .16)
TF = AT(.6132)
panel('TFr0', TF, 3.385, 3.895, .147, .813, 'lacquer', False); panel('TFr1', TF, 3.385, 3.895, 1.512, 2.10, 'lacquer', False); panel('TFr2', TF, 3.385, 3.895, 2.15, 2.60, 'lacquer', False)
handle('TH0', 3.64, .836, .6132, .16); handle('TH1', 3.418, 1.66, .6132, .16, True)
# верхние шкафы: дуб снизу, над ним светлые с рамкой; полка-подсветка снизу
U0, U1 = .001, 3.319
box('Up_bottom', (U0, U1), (1.732, 1.750), (.001, .345), 'oakv', .0008)
box('Up_body', (U0, U1), (1.7505, 2.50), (.001, .322), 'shadow_gap', .0005)
nU = 6
for i in range(nU):
    x0, x1 = U0 + (U1 - U0) * i / nU + .0012, U0 + (U1 - U0) * (i + 1) / nU - .0012
    box('Up_oak%d' % i, (x0, x1), (1.7525, 2.0985), (.323, .345), 'oakv', .0012)
    box('Up_lac%d' % i, (x0, x1), (2.1015, 2.4985), (.323, .398), 'lacquer', .0014)
    panel('UFr%d' % i, AT(.398), x0 + .04, x1 - .04, 2.1415, 2.4585, 'lacquer', False)
box('Up_soffit', (U0, U1), (2.0995, 2.1010), (.323, .397), 'shadow_gap', .0002)


def fluted(name, x0, x1, y0, y1, z, mat, pitch=.034, d=.016):
    """Каннелюры: полукруглые выпуклые рейки сплошной волной."""
    n = int((x1 - x0) / pitch); p = (x1 - x0) / n; V_, F_ = [], []; pts = []
    for i in range(n):
        for k in range(9):
            t = math.pi * k / 8; pts.append((x0 + p * (i + .5) - math.cos(t) * p * .47, z + d * math.sin(t)))
    for x, zz in pts:
        V_ += [(x, y0, zz), (x, y1, zz)]
    F_ = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(pts) - 1)]
    return mesh_obj(name, V_, F_, mat, sharp=40)


box('Frieze_body', (U0, U1), (2.503, 2.798), (.001, .398), 'lacquer', .001)
fluted('Frieze', U0 + .002, U1 - .002, 2.512, 2.70, .398, 'lacquer')
sweep('Frieze_low', [(U0, 2.500), (U1, 2.500)], [(0, 0), (0, .012), (.004, .016), (.010, .016), (.013, .012), (.013, 0)], AT(.398), 'lacquer', closed=False)
box('Grille_back', (1.12, 2.32), (2.575, 2.645), (.399, .4115), 'shadow_gap', .0005)               # щелевая решётка вентиляции
for k in range(6):
    box('Grille_%d' % k, (1.122, 2.318), (2.579 + k * .0112, 2.5835 + k * .0112), (.4110, .4165), 'black_metal', .0008)
sweep('Grille_rim', rect(1.112, 2.328, 2.567, 2.653), [(0, 0), (0, .019), (.008, .019), (.008, 0)], AT(.398), 'lacquer')
# остров: торец к столовой из цельной плиты, рамки на ящиках
box('Isl_slab', (.0005, 1.7995), (.0005, .8995), (2.411, 2.4695), 'calacatta', .0012)
for i, (x0, x1) in enumerate(((.0435, .6125), (.6155, 1.1845), (1.1875, 1.7565))):
    for j, (y0, y1) in enumerate(((.1015, .4785), (.4815, .8535))):
        panel('IFr%d%d' % (i, j), lambda u, v, h: (u, v, 1.548 - h), x0 + .045, x1 - .045, y0 + .045, y1 - .045, 'lacquer', False)

# --- витрина из дуба с янтарным стеклом
VX0, VX1, VD = 3.963, 4.243, .40
for i, (x, y, z) in enumerate((((VX0, VX0 + .020), (.0, 2.785), (.001, VD)), ((VX1 - .020, VX1), (0, 2.785), (.001, VD)), ((VX0 + .02, VX1 - .02), (0, .10), (.001, VD)),
                               ((VX0 + .02, VX1 - .02), (2.62, 2.785), (.001, VD)), ((VX0 + .02, VX1 - .02), (.10, 2.62), (.001, .012)))):
    box('Vit_%d' % i, x, y, z, 'oakv', .001)
VY = [.10, .60, 1.02, 1.42, 1.80, 2.20]
for i, y in enumerate(VY):
    if i:
        box('Vit_gl%d' % i, (VX0 + .021, VX1 - .021), (y - .008, y), (.014, VD - .02), 'glass_amber', .0008)
        box('Vit_rail%d' % i, (VX0 + .0205, VX1 - .0205), (y - .014, y - .0085), (VD - .030, VD - .020), 'brass_brushed', .0005)
wine = [(0, 0), (.031, 0), (.032, .0012), (.026, .003), (.006, .008), (.0036, .018), (.0036, .078), (.008, .088), (.026, .104), (.036, .128), (.037, .150), (.031, .195), (.0298, .195), (.0356, .150), (.0345, .129), (.024, .106), (0, .092)]
tumb = [(0, 0), (.033, 0), (.036, .003), (.037, .010), (.039, .092), (.0378, .092), (.0355, .013), (0, .010)]
for i, y in enumerate(VY[:-1] + [VY[-1]]):
    zc, cx = .19, (VX0 + VX1) / 2
    if i in (1, 4):
        for k, (dx, dz) in enumerate(((-.062, .09), (.022, .07), (.076, .11), (-.02, -.03))):
            lathe('Vg%d%d' % (i, k), wine, 'glass_clear', cx + dx, zc + dz, y + .0004, 48)
    elif i in (2, 5):
        for k, (dx, dz) in enumerate(((-.065, .08), (.02, .10), (.075, .02), (-.03, -.02))):
            lathe('Vg%d%d' % (i, k), tumb, 'glass_amber' if (i + k) % 2 else 'glass_clear', cx + dx, zc + dz, y + .0004, 48)
    elif i == 3:
        lathe('Vplate', [(0, 0), (.055, 0), (.058, .004), (.092, .018), (.093, .020), (.090, .0205), (.055, .0075), (0, .006)], 'ceramic_white', cx, zc, y + .0004)
        lathe('Vbowl', [(0, .0205), (.03, .0205), (.034, .024), (.062, .06), (.071, .10), (.0695, .10), (.06, .062), (.03, .029), (0, .027)], 'glass_amber', cx, zc, y + .0004)
for i, y in enumerate(VY[1:] + [2.62]):                              # лента сзади под каждой полкой
    o = light('VitLED%d' % i, 'AREA', (VX0 + VX1) / 2, .035, y - .02, 1.5, (1, .66, .36), aim=(0, .35, -1), shape='RECTANGLE', size=.22, size_y=.012); o.visible_camera = False

# --- линейные подвесы над островом: рифлёное молочное стекло, латунные штанги
for i, (x, z) in enumerate(((.98, 1.90), (1.32, 2.10))):
    yb = 1.72; seg = 11; L_ = .52
    pr = []
    for k in range(seg):
        zc = z - L_ / 2 + L_ * (k + .5) / seg; w = L_ / seg / 2
        pr += [(zc + w * math.sin(t), .032 + .013 * math.cos(t)) for t in np.linspace(-math.pi / 2 + .12, math.pi / 2 - .12, 9)]
    V_, F_ = [], []
    ys = [0, .006, .02, .09, .115, .125]; ks = [.82, .95, 1, 1, .8, .45]
    for (yy, kk) in zip(ys, ks):
        V_ += [(x + r * kk, yb + yy, zz) for zz, r in pr] + [(x - r * kk, yb + yy, zz) for zz, r in reversed(pr)]
    m_ = len(pr) * 2
    for a_ in range(len(ys) - 1):
        F_ += [(a_ * m_ + t, a_ * m_ + (t + 1) % m_, (a_ + 1) * m_ + (t + 1) % m_, (a_ + 1) * m_ + t) for t in range(m_)]
    F_ += [tuple(range(m_)), tuple(range((len(ys) - 1) * m_, len(ys) * m_))]
    mesh_obj('IslLamp%d' % i, V_, F_, 'opal_glass', sharp=60)
    box('IslBar%d' % i, (x - .008, x + .008), (yb + .1235, yb + .137), (z - .20, z + .20), 'brass_brushed', .003)
    tube('IslRod%d' % i, [(x, yb + .13, z), (x, 2.4, z), (x, 2.999, z)], .0042, 'brass_brushed')
    lathe('IslCup%d' % i, [(0, 0), (.012, 0), (.030, .016), (.034, .030), (.034, .062), (0, .062)], 'brass_brushed', x, z, 2.937)
    light('IslL%d' % i, 'AREA', x, z, yb - .004, 5, warm, shape='RECTANGLE', size=.05, size_y=.5).visible_camera = False

# ------------------------------------------------------------------ каменный ковёр на полу кухни
FX1, FX2, FZ1, FZ2, FZ3 = 2.60, 4.243, .532, 1.40, 2.86
Lp = lambda d: [(0 + d, FZ1 + d), (FX2 - d, FZ1 + d), (FX2 - d, FZ2 - d), (FX1 - d, FZ2 - d), (FX1 - d, FZ3 - d), (0 + d, FZ3 - d)]


def flat_ring(name, d0, d1, mat, y=.0016):
    A_, B_ = Lp(d0), Lp(d1); n = len(A_)
    V_ = [(p[0], y, p[1]) for p in A_ + B_]
    mesh_obj(name, V_, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], mat)


mesh_obj('Fl_grout', [(p[0], .0010, p[1]) for p in Lp(0)], [(0, 1, 2, 3), (0, 3, 4, 5)], 'mark')
sweep('Fl_edge', Lp(0), [(0, -.002), (0, .0012), (.0006, .0016)], lambda u, v, h: (u, h, v), 'brass_brushed')
flat_ring('Fl_b1', .0010, .1190, 'nero'); flat_ring('Fl_w', .1200, .1890, 'cala_floor'); flat_ring('Fl_b2', .1900, .2240, 'nero')
D_ = .2250; T_ = .60; k = 0
for (ax0, ax1, az0, az1) in ((D_, FX2 - D_, FZ1 + D_, FZ2 - D_), (D_, FX1 - D_, FZ2 - D_, FZ3 - D_)):
    nx_, nz_ = max(1, round((ax1 - ax0) / T_)), max(1, round((az1 - az0) / T_))
    for i in range(nx_):
        for j in range(nz_):
            xa, xb = ax0 + (ax1 - ax0) * i / nx_ + .0005, ax0 + (ax1 - ax0) * (i + 1) / nx_ - .0005
            za, zb = az0 + (az1 - az0) * j / nz_ + .0005, az0 + (az1 - az0) * (j + 1) / nz_ - .0005
            o = mesh_obj('Fl_t%d' % k, [(xa, .0016, za), (xb, .0016, za), (xb, .0016, zb), (xa, .0016, zb)], [(0, 1, 2, 3)], 'cala_floor'); k += 1
            du, dv = RNG.uniform(0, 1.5, 2); s_ = (-1) ** (i + j)
            for l in o.data.uv_layers[0].data:
                l.uv = (l.uv[0] * s_ + du, l.uv[1] + dv)

# ------------------------------------------------------------------ стены: рамки, цоколь, поясок
base_ = [(0, 0), (0, .0)] and [(0, .016), (.085, .016), (.090, .014)] + arc(.103, .014, .008, 190, 90, 5)[1:] + [(.112, .010), (.118, .006), (.120, 0)]
rail_ = [(-.022, 0), (-.022, .006)] + arc(-.012, .008, .008, 200, 20, 7) + [(0, .012), (.004, .020), (.012, .022), (.016, .020), (.018, 0)]


def run(name, plane, u0, u1, v, prof, mat='trim'):
    sweep(name, [(u0, v), (u1, v)], prof, plane, mat, closed=False)


for i, (pl, u0, u1) in enumerate(((WX0, 2.475, 4.99), (WX0, .645, 1.535), (WZ0, 4.245, 4.40), (WZ0, 5.50, 5.999), (WX6, .001, .405), (WX6, 1.495, 1.597), (WX6, 4.402, 4.99), (WZ5, .001, .49), (WZ5, 2.91, 3.29), (WZ5, 5.71, 5.999))):
    run('Base%d' % i, pl, u0, u1, 0, base_)
for i, (pl, u0, u1) in enumerate(((WX0, 2.475, 4.66), (WZ0, 5.50, 5.999), (WX6, .001, .405))):
    run('Rail%d' % i, pl, u0, u1, .92, rail_)
top_ = 2.60
for i, (pl, u0, u1, v0, v1) in enumerate(((WX0, .72, 1.40, 1.02, top_), (WX0, 1.46, 2.44, 1.04, top_), (WX0, 2.53, 4.58, 1.02, top_), (WX0, 2.53, 3.52, .20, .82), (WX0, 3.60, 4.58, .20, .82),
                                          (WZ0, 5.56, 5.93, 1.02, top_), (WZ0, 5.56, 5.93, .20, .82), (WX6, .06, .35, 1.02, top_), (WX6, .06, .35, .20, .82))):
    panel('WP%d' % i, pl, u0, u1, v0, v1, 'trim')
# дверь: дуб с филёнками, наличник, латунная ручка
DZ = .012
cas = [(0, 0), (0, .014), (-.010, .017), (-.016, .017), (-.020, .013), (-.066, .015), (-.072, .021), (-.084, .024), (-.090, .021), (-.092, 0)]
drop_parts('Shell', lambda x0, x1, z0, z1, y0, y1: max(x1 - x0, z1 - z0, y1 - y0) < .45 and y0 > .6 and y1 < 1.6 and ((z1 < .12 and 4.4 < x0 < 5.5) or (x0 > 5.88 and x1 < 6.12 and .4 < z0 < 1.5)))


def door(tag, plane, u0, u1, side):
    """Дверь с двумя филёнками; side: +1 — ручка у края u1, −1 — у края u0."""
    q = lambda h: (lambda u, v, k: plane(u, v, h + k))
    A_, B_ = plane(u0 + .003, .004, 0), plane(u1 - .003, 2.247, DZ); r_ = [tuple(sorted((A_[i], B_[i]))) for i in range(3)]
    box(tag + '_leaf', r_[0], r_[1], r_[2], 'oakv', .001)
    for i, (v0, v1) in enumerate(((.16, .86), (.98, 2.12))):
        sweep(tag + '_p%d' % i, rect(u0 + .12, u1 - .12, v0, v1), P_BIG, q(DZ), 'oakv'); sweep(tag + '_q%d' % i, rect(u0 + .175, u1 - .175, v0 + .055, v1 - .055), P_THIN, q(DZ), 'oakv')
    sweep(tag + '_case', [(u1, 0), (u1, 2.25), (u0, 2.25), (u0, 0)], cas, plane, 'oakv', closed=False)
    ux = u1 - .065 if side > 0 else u0 + .065; w = lambda du, v, h: plane(ux - side * du, v, DZ + h)
    tube(tag + '_rose', [w(0, 1.0, -.002), w(0, 1.0, .004), w(0, 1.0, .009)], .026, 'brass_brushed'); tube(tag + '_key', [w(0, .90, -.002), w(0, .90, .002), w(0, .90, .005)], .016, 'brass_brushed')
    tube(tag + '_lever', [w(0, 1.0, .006), w(0, 1.0, .036), w(.010, 1.0, .047), w(.045, 1.0, .050), w(.12, .998, .049)], .0075, 'brass_brushed', [1, 1, 1.05, 1, .8])


door('DoorHall', WZ0, 4.50, 5.40, 1); door('DoorBed', WX6, .50, 1.40, 1)
# бронзовые зеркальные полосы на стене с ТВ, как в образце: камень — зеркало — камень
for i, (z0, z1) in enumerate(((1.612, 1.845), (4.155, 4.388))):
    box('Mirror%d' % i, (5.938, 5.951), (.004, 2.688), (z0, z1), 'bronze_mirror', .003)
    for k, zz in enumerate((z0 - .006, z1)):
        box('Mirror_br%d%d' % (i, k), (5.932, 5.951), (.004, 2.688), (zz, zz + .006), 'brass_brushed', .0008)
for n in [o.name for o in bpy.data.objects if o.name.startswith(('Switch', 'Socket_TV'))]:
    if bpy.data.objects[n].matrix_world.translation.x > 5.9:
        bpy.data.objects.remove(bpy.data.objects[n])
switch(6.0, 1.546, .98, (-1, 0), 1)

# ------------------------------------------------------------------ потолок: карниз с порезкой, кессоны, рамки
box('Pelmet', (.001, 5.999), (2.665, 2.7995), (4.655, 4.675), 'trim_white', .002)
CP = [(0, .398), (3.320, .398), (3.320, .6135), (3.960, .6135), (3.960, .40), (4.243, .40), (4.243, 0), (6, 0), (6, 1.601), (5.952, 1.601), (5.952, 4.399), (6, 4.399), (6, 4.655), (0, 4.655)]
corn = [(0, .112), (.006, .112), (.008, .106), (.008, .100)] + arc(.020, .100, .012, 180, 90, 5)[1:] + [(.022, .086)] + arc(.058, .086, .036, 180, 90, 9)[1:] + [(.060, .046), (.066, .044), (.066, .034), (.070, .030)] \
    + arc(.082, .030, .010, 180, 90, 5)[1:] + [(.084, .018), (.092, .016), (.096, .010), (.096, 0)]
corn = [(d, min(h, .112)) for d, h in corn]
sweep('Cornice', CP, corn, CEI(2.7995), 'trim_white')


def ornament(name, poly, d, h, y, mat, pitch=.022, r=(.0085, .0080, .0100), closed=True):
    """Порезка карниза: ряд мелких «ов» вдоль контура, каждая — отдельная выпуклая форма."""
    P = [np.array(p, float) for p in poly]; V_, F_ = [], []; nu, nv = 8, 5
    for i in range(len(P)):
        p, q = P[i], P[(i + 1) % len(P)]; L_ = np.linalg.norm(q - p); t = (q - p) / L_; nn = np.array([-t[1], t[0]])
        k = int((L_ - .10) / pitch)
        for j in range(max(0, k)):
            c = p + t * (L_ / 2 + (j - (k - 1) / 2) * pitch) + nn * d; b0 = len(V_)
            for a_ in range(nv + 1):
                f = math.pi * a_ / nv
                for b_ in range(nu):
                    g_ = 2 * math.pi * b_ / nu; e_ = 1 - .28 * math.cos(f)              # капля: сверху шире
                    x_ = c + t * r[0] * e_ * math.sin(f) * math.cos(g_) + nn * r[1] * math.sin(f) * math.sin(g_)
                    V_.append((x_[0], y - h + r[2] * math.cos(f), x_[1]))
            F_ += [(b0 + a_ * nu + b_, b0 + a_ * nu + (b_ + 1) % nu, b0 + (a_ + 1) * nu + (b_ + 1) % nu, b0 + (a_ + 1) * nu + b_) for a_ in range(nv) for b_ in range(nu)]
    me = bpy.data.meshes.new(name); me.from_pydata([(p[0], -p[2], p[1]) for p in V_], [], F_); me.polygons.foreach_set('use_smooth', [True] * len(F_))
    me.uv_layers.new(name='UVMap'); me.materials.append(MAT[mat]); sc.collection.objects.link(bpy.data.objects.new(name, me)); print(name, len(F_) // (nu * nv))


ornament('Corn_ova', CP, .037, .0605, 2.7995, 'trim_white')
ornament('Corn_bead', CP, .063, .0465, 2.7995, 'trim_white', .0092, (.0042, .0042, .0042))
O_ = .13; cove = AF('cove', 3.6)
P_OUT = [(0, 0), (0, .010)] + arc(.010, .010, .010, 180, 60, 6)[1:] + [(.020, .012), (.034, .008), (.036, .005), (.050, .004), (.050, 0)]
P_IN = [(0, 0), (0, .030)] + arc(.012, .030, .009, 180, 0, 6) + [(.024, .024)] + arc(.052, .030, .024, 180, 270, 7) + [(.056, .004), (.070, .003), (.070, 0)]
P_LIP = [(-.055, 0), (-.055, .008), (-.048, .013), (-.038, .013), (-.032, .008), (-.012, .010), (-.004, .016), (.004, .016), (.006, .010), (.006, -.030), (.002, -.034), (-.004, -.034)]
for j, (X0, X1, Z0, Z1) in enumerate(TRAYS):
    t = 'Tr%d_' % j
    box(t + 'top', (X0 - O_, X1 + O_), (3.0, 3.03), (Z0 - O_, Z1 + O_), 'ceil_neo', .0005)
    for i, (x, z) in enumerate((((X0 - O_ - .03, X0 - O_), (Z0 - O_ - .03, Z1 + O_ + .03)), ((X1 + O_, X1 + O_ + .03), (Z0 - O_ - .03, Z1 + O_ + .03)),
                                ((X0 - O_, X1 + O_), (Z0 - O_ - .03, Z0 - O_)), ((X0 - O_, X1 + O_), (Z1 + O_, Z1 + O_ + .03)))):
        box(t + 'side%d' % i, x, (2.90, 3.03), z, 'ceil_neo', .0005)
    sweep(t + 'lip', rect(X0, X1, Z0, Z1), P_LIP, CEI(2.7995), 'trim_white')
    sweep(t + 'ring', rect(X0 - .16, X1 + .16, Z0 - .16, Z1 + .16), P_OUT, CEI(2.7995), 'trim_white')
    sweep(t + 'in1', rect(X0 + .06, X1 - .06, Z0 + .06, Z1 - .06), P_IN, CEI(3.0), 'trim_white')
    sweep(t + 'in2', rect(X0 + .22, X1 - .22, Z0 + .22, Z1 - .22), P_THIN, CEI(3.0), 'trim_white')
    for i, (x, z, w, d_) in enumerate(((X0 - .06, (Z0 + Z1) / 2, .02, Z1 - Z0 + .1), (X1 + .06, (Z0 + Z1) / 2, .02, Z1 - Z0 + .1), ((X0 + X1) / 2, Z0 - .06, X1 - X0 + .1, .02), ((X0 + X1) / 2, Z1 + .06, X1 - X0 + .1, .02))):
        o = light(t + 'cove%d' % i, 'AREA', x, z, 2.932, cove * max(w, d_), (1, .74, .48), shape='RECTANGLE', size=w, size_y=d_); o.rotation_euler = (math.pi, 0, 0); o.visible_camera = False
sweep('Din_ring', rect(.34, 2.82, 3.02, 4.42), P_OUT, CEI(2.7995), 'trim_white'); sweep('Din_ring2', rect(.46, 2.70, 3.14, 4.30), P_THIN, CEI(2.7995), 'trim_white')
# розетка под люстрой
lathe('Rosette', [(0, -.012), (.10, -.012), (.115, -.016), (.13, -.012), (.15, -.006), (.17, -.014), (.185, -.014), (.195, -.006), (.215, -.004), (.22, 0)], 'trim_white', tx, tz, 2.7995, 96)
for i in range(24):
    t = 2 * math.pi * i / 24
    o = lathe('Ros_%d' % i, [(0, -.006), (.004, -.0055), (.0075, -.003), (.009, 0)], 'trim_white', tx + .141 * math.cos(t), tz + .141 * math.sin(t), 2.7925, 14); o.scale = (1.5, .85, 1); o.rotation_euler = (0, 0, -t)
# накладные споты и световые вставки на трек
X0, X1, Z0, Z1 = TRAYS[0]
for i, (x, z) in enumerate(((X0 + .55, Z0 + .6), (X1 - .55, Z0 + .6), (X0 + .55, Z1 - .6), (X1 - .55, Z1 - .6))):
    lathe('Cyl_body%d' % i, [(0, .096), (.0372, .096), (.0385, .0947), (.0385, .0012), (.0375, 0), (.0350, 0), (.0342, .0008), (.0335, .004)], 'black_metal', x, z, 2.904)
    lathe('Cyl_ref%d' % i, [(.0338, .003), (.030, .012), (.024, .026), (.019, .030)], 'baffle_black', x, z, 2.904)
    lathe('Cyl_led%d' % i, [(0, .0295), (.0195, .0295)], 'led_down', x, z, 2.904)
    light('Spot_c%d' % i, 'SPOT', x, z, 2.900, 12, warm, spot_size=math.radians(58), spot_blend=.75, shadow_soft_size=.02)
o = light('ConsoleLED', 'AREA', 5.72, 3.0, .243, AF('console', 5), (1, .80, .60), aim=(0, 0, -1), shape='RECTANGLE', size=.03, size_y=2.1); o.visible_camera = False
for i, x in enumerate((1.15, 1.9, 2.55)):                            # подсветка под верхними шкафами шире и мягче
    lathe('Up_dot%d' % i, [(0, 0), (.018, 0), (.018, .0015), (0, .0015)], 'led_down', x - .4, .18, 1.7302, 32)
print('неоклассика готова')
