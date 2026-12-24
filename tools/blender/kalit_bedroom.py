# -*- coding: utf-8 -*-
"""Спальня Kalit в Blender. Помощники и материалы берёт из kalit_apartment/detail/mats/neo по меткам, мебель гостиной не грузит.
План: x 0…3.1, z 0…5 (окно на z=5), изголовье у z=0. run.ps1 kalit_bedroom.py <лог> out=<файл.blend>"""
import os
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kalit_base.py'), encoding='utf-8').read(), 'kalit_base.py', 'exec'))
W, D = 3.1, 5.0
WXR = lambda u, v, h: (W - h, v, u); WZD = lambda u, v, h: (u, v, D - h)
# ------------------------------------------------------------------ коробка
for n, x, y, z in (('W0', (-.2, W + .2), (0, 3.0), (-.2, 0)), ('WL', (-.2, 0), (0, 3.0), (0, 5.2)), ('WR', (W, W + .2), (0, 3.0), (0, 5.2)),
                   ('WDl', (0, .30), (0, 3.0), (D, 5.2)), ('WDr', (2.80, W), (0, 3.0), (D, 5.2)), ('WDt', (.30, 2.80), (2.62, 3.0), (D, 5.2))):
    box(n, x, y, z, 'wall_neo', .0002)
box('Ceil', (-.2, W + .2), (H, 3.0), (-.2, 5.2), 'ceil_neo', .0002)
sh0 = bpy.data.meshes.new('Shell'); sh0.from_pydata([(-.2, .2, .0), (W + .2, .2, .0), (W + .2, -5.3, .0), (-.2, -5.3, .0)], [], [(0, 3, 2, 1)]); sh0.uv_layers.new(name='UVMap'); sh0.materials.append(MAT['floor'])
sc.collection.objects.link(bpy.data.objects.new('Shell', sh0))
parquet(x1=W, z1=5.06)
for o in [bpy.data.objects['Parquet']]:                              # в спальне дуб темнее: дымчатый
    for n in o.data.materials[0].node_tree.nodes:
        if n.type == 'MIX' and n.blend_type == 'MULTIPLY':
            n.inputs[7].default_value = (.50, .47, .38, 1)
box('Terrace', (-.6, W + .6), (-.06, -.02), (5.2, 6.8), 'grey_stone', .002)
for i in range(32):
    x = -.5 + i * .13; box('Rail_%d' % i, (x, x + .014), (0, 1.03), (6.74, 6.754), 'black_metal', .001)
box('Rail_top', (-.6, W + .6), (1.03, 1.065), (6.72, 6.775), 'black_metal', .003)
# окно
y0, y1, s = .045, 2.60, .044
for i, (xa, xb) in enumerate(((.33, 1.53), (1.57, 2.77))):
    for k, (x, y) in enumerate((((xa, xa + s), (y0, y1)), ((xb - s, xb), (y0, y1)), ((xa + s, xb - s), (y0, y0 + s)), ((xa + s, xb - s), (y1 - s, y1)))):
        box('Sash_%d%d' % (i, k), x, y, (5.046, 5.110), 'black_metal', .003)
    box('Glass_%d' % i, (xa + s, xb - s), (y0 + s, y1 - s), (5.075, 5.081), 'glass', .0002)
    hx = xb - s / 2 if i == 0 else xa + s / 2
    box('HPlate_%d' % i, (hx - .0135, hx + .0135), (1.00, 1.125), (5.038, 5.047), 'brass_brushed', .003); box('HLever_%d' % i, (hx - .0095, hx + .0095), (.955, 1.098), (5.000, 5.014), 'brass_brushed', .005)
box('WFrame_m', (1.53, 1.57), (.045, 2.60), (5.05, 5.12), 'black_metal', .002); box('Sill', (.30, 2.80), (0, .045), (4.998, 5.2), 'black_metal', .002)

# ------------------------------------------------------------------ стены, карниз с подсветкой
for i, (pl, u0, u1) in enumerate(((WX0, .02, .405), (WX0, 1.495, 4.99), (WXR, .02, 4.99), (WZD, .001, .29), (WZD, 2.81, W - .001))):
    sweep('Base%d' % i, [(u0, 0), (u1, 0)], base_, pl, 'trim', closed=False)
for i, (pl, u0, u1, v0, v1) in enumerate(((WXR, .10, .95, .22, 2.50), (WXR, 1.03, 1.50, .22, 2.50), (WXR, 1.58, 2.75, .22, 2.50), (WX0, 3.95, 4.62, .22, 2.50), (WXR, 4.10, 4.62, .22, 2.50))):
    panel('WP%d' % i, pl, u0, u1, v0, v1, 'trim')
door('DoorHall', WX0, .50, 1.40, 1)
CPB = [(0, .10), (W, .10), (W, 4.62), (0, 4.62)]                      # у изголовья карниз отступает от стены: за ним лента
box('Cove_shelf', (.001, W - .001), (2.690, 2.7995), (.085, .10), 'trim_white', .001); box('Pelmet', (.001, W - .001), (2.665, 2.7995), (4.62, 4.64), 'trim_white', .002)
sweep('Cornice', CPB, corn, CEI(2.7995), 'trim_white')
ornament('Corn_ova', CPB, .037, .0605, 2.7995, 'trim_white'); ornament('Corn_bead', CPB, .063, .0465, 2.7995, 'trim_white', .0092, (.0042, .0042, .0042))
o = light('HeadCove', 'AREA', W / 2, .042, 2.79, 13, (1, .74, .48), shape='RECTANGLE', size=W - .1, size_y=.03); o.visible_camera = False
sweep('CeilRing', rect(.42, W - .42, .55, 4.20), P_OUT, CEI(2.7995), 'trim_white')
for i, x in enumerate((.62, W - .62)):                               # встроенный магнитный трек
    box('Trk_%d' % i, (x - .0125, x + .0125), (2.7965, 2.7998), (.9, 3.9), 'baffle_black', .0003)
    for k, z in enumerate((1.25, 2.3, 3.4)):
        lathe('TrkS_%d%d' % (i, k), [(0, .046), (.017, .046), (.018, .045), (.018, .001), (.0165, 0), (.0155, .003), (.009, .016), (0, .016)], 'black_metal', x, z, 2.751, 40)
        lathe('TrkL_%d%d' % (i, k), [(0, 0), (.0088, 0)], 'led_down', x, z, 2.7665, 24)
        light('Spot_b%d%d' % (i, k), 'SPOT', x, z, 2.748, 9, warm, aim=(0, .18 if k == 0 else 0, -1), spot_size=math.radians(56), spot_blend=.8, shadow_soft_size=.012)

# ------------------------------------------------------------------ изголовье-ширма
hy0, hy1, th = .98, 2.02, .07
pts = [(.035, .62), (.035, .40)] + [(.035 + .20 - .20 * math.cos(t), .40 - .20 * math.sin(t) - .10 * (t / (math.pi / 2))) for t in np.linspace(0, math.pi / 2, 10)[1:]]
pts = [(.04, .60), (.04, .42)] + [(.04 + .28 * (1 - math.cos(t)), .42 - .30 * math.sin(t)) for t in np.linspace(0, math.pi / 2, 14)[1:]]
pts = pts + [(W - x, z) for x, z in reversed(pts)]


def screen(name, y0_, y1_, thick, mat, soft=.02, ripple=0.0):
    """Вертикальная ширма вдоль линии pts: толщина, мягкие кромки, верх чуть волной."""
    P = [np.array(p) for p in pts]; Q = [P[0]]
    for a_, b_ in zip(P, P[1:]):
        n = max(1, int(np.linalg.norm(b_ - a_) / .03)); Q += [a_ + (b_ - a_) * (k + 1) / n for k in range(n)]
    Q = np.array(Q); T = np.gradient(Q, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; Nn = np.stack([-T[:, 1], T[:, 0]], 1); L_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))])
    sec = [(0, y0_ + soft)] + [(soft * (1 - math.cos(t)), y0_ + soft * (1 - math.sin(t))) for t in np.linspace(0, math.pi / 2, 5)[1:]] + [(thick - soft * (1 - math.cos(t)), y0_ + soft * (1 - math.sin(t))) for t in np.linspace(math.pi / 2, 0, 5)]
    ys = np.linspace(y0_ + soft, y1_ - soft, 14)
    sec = [(0, y) for y in ys] + [(soft * (1 - math.cos(t)), y1_ - soft * (1 - math.sin(t))) for t in np.linspace(0, math.pi / 2, 5)[1:]] + [(thick - soft * (1 - math.cos(t)), y1_ - soft * (1 - math.sin(t))) for t in np.linspace(math.pi / 2, 0, 5)] + [(thick, y) for y in ys[::-1][1:]] \
        + [(thick - soft * (1 - math.cos(t)), y0_ + soft * (1 - math.sin(t))) for t in np.linspace(0, math.pi / 2, 5)[1:]] + [(soft * (1 - math.cos(t)), y0_ + soft * (1 - math.sin(t))) for t in np.linspace(math.pi / 2, 0, 5)][:-1]
    m = len(sec); V_, F_, UV_ = [], [], []; al = np.concatenate([[0], np.cumsum([math.dist(a_, b_) for a_, b_ in zip(sec, sec[1:])])])
    for i in range(len(Q)):
        for k, (d, y) in enumerate(sec):
            yy = y + (ripple * math.sin(L_[i] * 5.2) * (y - y0_) / (y1_ - y0_)); q_ = Q[i] - Nn[i] * (d - thick / 2) * -1
            V_.append((q_[0], -q_[1], yy)); UV_.append((L_[i], al[k] if d < thick / 2 else yy + 3))
    for i in range(len(Q) - 1):
        F_ += [(i * m + k, i * m + (k + 1) % m, (i + 1) * m + (k + 1) % m, (i + 1) * m + k) for k in range(m)]
    F_ += [tuple(range(m)), tuple(range((len(Q) - 1) * m, len(Q) * m))]
    me = bpy.data.meshes.new(name); me.from_pydata(V_, [], F_); uv = me.uv_layers.new(name='UVMap')
    for l in me.loops:
        uv.data[l.index].uv = UV_[l.vertex_index]
    b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free()
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(50)); me.materials.append(MAT[mat]); sc.collection.objects.link(bpy.data.objects.new(name, me))


screen('Head_fabric', hy0, hy1, .075, 'ink', .024)
screen('Head_bronze', .10, hy0 - .004, .05, 'bronze', .004); screen('Head_plinth', 0, .10, .035, 'bronze_dark', .002); screen('Head_trim', hy0 - .010, hy0 + .004, .082, 'brass_brushed', .003)
o = light('HeadLED', 'AREA', W / 2, .20, .955, 5, (1, .72, .45), aim=(0, -.25, -1), shape='RECTANGLE', size=2.2, size_y=.012); o.visible_camera = False
# узкое бронзовое зеркало над ширмой
box('HeadMirror', (.30, W - .30), (2.10, 2.60), (.001, .010), 'bronze_mirror', .002)
for k, x in enumerate((.294, .92, 1.547, 2.174, W - .30)):
    box('HeadMir_b%d' % k, (x, x + .006), (2.10, 2.60), (.001, .014), 'brass_brushed', .0006)
for k, y in enumerate((2.094, 2.60)):
    box('HeadMir_h%d' % k, (.294, W - .294), (y, y + .006), (.001, .014), 'brass_brushed', .0006)

# ------------------------------------------------------------------ кровать
bed = imp(os.path.join(INBOX, 'fab', 'bed_modern_real3darts', 'double_bed_modern_contemporary.glb'))
P = np.concatenate([np.array([v.co for v in me.vertices]) for me in bed]); lo, hi = P.min(0), P.max(0); print('кровать: габарит', (hi - lo).round(2))
sx, sy = hi[0] - lo[0], hi[1] - lo[1]; k_ = 2.12 / max(sx, sy)
for me in bed:
    for m in me.materials:
        if 'soft' not in m:
            m['soft'] = 1
            for p in principled(m):
                for q in ('Metallic', 'Roughness'):
                    for l in list(p.inputs[q].links):
                        m.node_tree.links.remove(l)
                p.inputs['Metallic'].default_value, p.inputs['Roughness'].default_value, p.inputs['Specular IOR Level'].default_value = 0, .85, .2
                p.inputs['Sheen Weight'].default_value = .25
                h = m.node_tree.nodes.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value = float(a.get('bedsat', .8)); h.inputs['Value'].default_value = float(a.get('bedval', 1.22)); i = p.inputs['Base Color']
                i.links[0].from_node.image = img(os.path.join(INBOX, 'surfaces_v4', 'bed_own', 'bed.jpg')) if i.links[0].from_node.type == 'TEX_IMAGE' else i.links[0].from_node.image
                m.node_tree.links.new(i.links[0].from_socket, h.inputs['Color']); m.node_tree.links.new(h.outputs[0], i)
BX, BZ = W / 2, .235 + 1.06
fc = (0, 1) if a.get('bedface') is None else tuple(json.loads(a['bedface']))
put('Bed', bed, BX, BZ, face=fc, scale=k_, fit=True)

# ------------------------------------------------------------------ тумбы из камня, лампы, ваза
def prism(name, x, z, y, w0, w1, h, mat, r=.045, ry=.016, seg=8):
    """Каменный блок со скруглёнными углами, к низу уже."""
    V_, F_ = [], []; ring = []
    for q in range(4):
        for t in np.linspace(0, math.pi / 2, seg):
            ring.append((q, t))
    lv = [(0, -ry * 1.0)] + [(ry * (1 - math.cos(t)), -ry * (1 - math.sin(t))) for t in np.linspace(0, math.pi / 2, 4)] + [(h - ry * (1 - math.cos(t)), -ry * (1 - math.sin(t))) for t in np.linspace(math.pi / 2, 0, 4)] + [(h, -ry)]
    for hh, ins in lv:
        w = w0 + (w1 - w0) * hh / h; s_ = w / 2 + ins - r
        for q, t in ring:
            sx_, sz_ = ((1, 1), (-1, 1), (-1, -1), (1, -1))[q]; A_ = t + q * math.pi / 2
            V_.append((x + sx_ * s_ + r * math.cos(A_), y + hh, z + sz_ * s_ + r * math.sin(A_)))
    m = len(ring)
    for i in range(len(lv) - 1):
        F_ += [(i * m + k, i * m + (k + 1) % m, (i + 1) * m + (k + 1) % m, (i + 1) * m + k) for k in range(m)]
    F_ += [tuple(range(m)), tuple(range((len(lv) - 1) * m, len(lv) * m))]
    return mesh_obj(name, V_, F_, mat, sharp=55)


NX = (.345, W - .345); NZ = .475
for i, x in enumerate(NX):
    prism('Night%d' % i, x, NZ, 0, .40, .455, .52, 'grey_stone' if i else 'white_stone')
    prism('Night_top%d' % i, x, NZ, .5205, .46, .465, .018, 'bronze', .05, .004)
T = .5388
x = NX[1]
prof = [(0, 0), (.062, 0), (.065, .003), (.065, .010), (.052, .016)]
lathe('Lamp_foot', prof + [(.046, .03)], 'bronze_dark', x + .02, NZ - .02, T)
V_, F_ = [], []; n = 96                                             # рифлёная металлическая ножка
hs = [.028, .06, .12, .18, .235, .25]; rs = [.052, .049, .045, .042, .040, .034]
for hh, rr in zip(hs, rs):
    for k in range(n):
        t = 2 * math.pi * k / n; q = rr * (1 + .045 * math.cos(12 * t)); V_.append((x + .02 + q * math.cos(t), T + hh, NZ - .02 + q * math.sin(t)))
for i in range(len(hs) - 1):
    F_ += [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for k in range(n)]
F_ += [tuple(range((len(hs) - 1) * n, len(hs) * n))]
mesh_obj('Lamp_rib', V_, F_, 'bronze_dark', sharp=70)
tube('Lamp_stem', [(x + .02, T + .25, NZ - .02), (x + .02, T + .30, NZ - .02), (x + .02, T + .34, NZ - .02)], .006, 'brass_brushed')
lathe('Lamp_shade', [(.205, .262), (.2045, .262), (.095, .458), (.0955, .458)], 'shade', x + .02, NZ - .02, T, 96)
for hh, rr in ((.262, .2052), (.458, .0955)):
    tube('Lamp_rim%d' % (hh * 1000), [(x + .02 + rr * math.cos(t), T + hh, NZ - .02 + rr * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 17)[:-1]], .0014, 'brass_brushed', cyclic=True)
lathe('Lamp_bulb', [(0, .325), (.012, .328), (.026, .345), (.030, .362), (.026, .380), (.012, .394), (0, .396)], 'led_down', x + .02, NZ - .02, T, 40)
light('LampShade', 'POINT', x + .02, NZ - .02, T + .36, 9, (1, .72, .45), shadow_soft_size=.03)
# слева: ваза с сухоцветом, книги, свеча
x = NX[0]
put('NBook0', imp(find('y3d_book_art')), x + .06, NZ + .06, y=T, yaw=12, scale=.7, fit=True); put('NBook1', imp(find('y3d_book_a')), x + .055, NZ + .065, y=T + .028, yaw=-6, scale=.62, fit=True)
lathe('Vase', [(0, 0), (.036, 0), (.040, .003), (.058, .05), (.063, .085), (.055, .125), (.030, .155), (.022, .172), (.024, .186), (.0275, .190), (.0245, .189), (.019, .172), (.026, .152), (.050, .124), (.057, .085), (0, .02)], 'ceramic_dark', x - .10, NZ - .06, T)
RB = np.random.default_rng(12); bv, bf = [], []
ico = [(0, 0, 1), (.89, 0, .45), (.28, .85, .45), (-.72, .53, .45), (-.72, -.53, .45), (.28, -.85, .45), (.72, .53, -.45), (-.28, .85, -.45), (-.89, 0, -.45), (-.28, -.85, -.45), (.72, -.53, -.45), (0, 0, -1)]
icf = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5), (0, 5, 1), (1, 6, 2), (2, 7, 3), (3, 8, 4), (4, 9, 5), (5, 10, 1), (2, 6, 7), (3, 7, 8), (4, 8, 9), (5, 9, 10), (1, 10, 6), (11, 7, 6), (11, 8, 7), (11, 9, 8), (11, 10, 9), (11, 6, 10)]
for i in range(9):                                                   # ветки гипсофилы
    t = RB.uniform(0, 6.28); sp_ = RB.uniform(.05, .17); hh = RB.uniform(.38, .56); b0 = np.array([x - .10, T + .15, NZ - .06]); e_ = b0 + [sp_ * math.cos(t), hh - .1, sp_ * .8 * math.sin(t)]; mid = (b0 + e_) / 2 + RB.normal(0, .012, 3)
    e_[2] = max(e_[2], .34); tube('Br_%d' % i, [tuple(b0), tuple(mid), tuple(e_)], .0013, 'branch', [1.2, 1, .5])
    for j in range(16):
        q = mid + (e_ - mid) * RB.uniform(.1, 1); w_ = q + RB.normal(0, .032, 3) + [0, .02, 0]; w_[2] = max(w_[2], .31)
        if j % 2 == 0:
            tube('Bs_%d_%d' % (i, j), [tuple(q), tuple((q + w_) / 2 + [0, -.004, 0]), tuple(w_)], .0006, 'branch')
        for c in range(3):
            c0 = w_ + RB.normal(0, .006, 3); r_ = RB.uniform(.0028, .0052); b1 = len(bv); bv += [(c0[0] + v[0] * r_, c0[1] + v[2] * r_ * .8, c0[2] + v[1] * r_) for v in ico]; bf += [tuple(b1 + u for u in f) for f in icf]
mesh_obj('Blooms', bv, bf, 'bloom', sharp=180)
lathe('Candle_gl', [(0, 0), (.034, 0), (.036, .002), (.036, .080), (.0342, .080), (.0342, .004), (0, .004)], 'glass_amber', x + .13, NZ - .12, T); lathe('Candle_wx', [(0, .0045), (.0338, .0045), (.0338, .050), (.030, .049), (0, .048)], 'candle', x + .13, NZ - .12, T)
# подвесы-цилиндры слева от кровати: стекло, латунные кольца, светящийся стержень
for i, (cx, cz, cy) in enumerate(((.62, .56, 1.42), (.50, .70, 1.62))):
    L_ = .36
    def tb(nm, r0, r1, x0, x1, mat):
        o = lathe(nm, [(r0, x0), (r1, x0), (r1, x1), (r0, x1), (r0, x0)] if r0 else [(0, x0), (r1, x0), (r1, x1), (0, x1)], mat, 0, 0, 0, 64); o.location = (cx - L_ / 2, -cz, cy); o.rotation_euler = (0, math.pi / 2, 0)
    tb('Cyl%d_g' % i, .0405, .043, .01, L_ - .01, 'glass_amber'); tb('Cyl%d_r' % i, 0, .009, .012, L_ - .012, 'led_down')
    for k, (u0, u1) in enumerate(((0, .014), (L_ * .5 - .003, L_ * .5 + .003), (L_ - .014, L_))):
        tb('Cyl%d_b%d' % (i, k), 0 if k != 1 else .0432, .046, u0, u1, 'brass_brushed' if k == 1 else 'bronze_dark')
    for dx in (-.12, .12):
        tube('Cyl%d_w%d' % (i, dx > 0), [(cx + dx, cy + .044, cz), (cx + dx, 2.2, cz), (cx + dx, 2.797, cz)], .0009, 'cable_black')
    light('CylL%d' % i, 'POINT', cx, cz, cy - .09, 2.2, (1, .74, .46), shadow_soft_size=.05).visible_camera = False

# ------------------------------------------------------------------ пуф у изножья
def bench(cx, cz, L_=1.50, w=.46, h=.40):
    n, m = 150, 40; V_, F_, U_ = [], [], []
    for i in range(n + 1):
        u = i / n; e = min(u, 1 - u) * L_; k = min(1, math.sqrt(max(0, 1 - (1 - min(e / .10, 1)) ** 2)))     # торец скруглён
        seam = min(abs(u - 1 / 3), abs(u - 2 / 3)) * L_; pin = 1 - .035 * math.exp(-(seam / .012) ** 2) - .02 * math.exp(-(seam / .05) ** 2)
        c = cz + .085 * math.cos(2 * math.pi * u) ; x_ = cx + (u - .5) * L_
        for j in range(m):
            t = 2 * math.pi * j / m; q = lambda v, p: math.copysign(abs(v) ** p, v)
            zz = q(math.cos(t), .38) * w / 2 * (.35 + .65 * k) * pin; yy = .035 + (q(math.sin(t), .38) * .5 + .5) * (h - .035) * (.72 + .28 * k) * (pin if math.sin(t) > 0 else 1)
            yy += .008 * math.exp(-(zz / .16) ** 2) * (math.sin(t) > .5) * k
            V_.append((x_, yy, c + zz))
    for i in range(n):
        F_ += [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for j in range(m)]
    F_ += [tuple(range(m)), tuple(range(n * m, (n + 1) * m))]
    mesh_obj('Bench', V_, F_, 'velvet_graph', sharp=80)
    for i, (dx, dz) in enumerate(((-.62, .1), (.62, .1), (-.62, -.02), (.62, -.02), (0, -.16), (0, .0))):
        lathe('BenchLeg%d' % i, [(0, 0), (.02, 0), (.02, .05), (0, .05)], 'bronze_dark', cx + dx, cz + dz, .013, 24)
    # строчка вдоль швов
    for s_ in (1 / 3, 2 / 3):
        x_ = cx + (s_ - .5) * L_; c = cz + .085 * math.cos(2 * math.pi * s_)
        tube('BenchSeam%d' % (s_ * 10), [(x_, .20, c + w / 2 * .985), (x_, h * .985, c + w / 2 * .72), (x_, h * .985, c), (x_, h * .985, c - w / 2 * .72), (x_, .20, c - w / 2 * .985)], .0022, 'velvet_graph')


bench(BX, 2.80)

# ------------------------------------------------------------------ плетёный ковёр: толстые скрученные жгуты
def jute(x0, x1, z0, z1, pitch=.023):
    nz = int((z1 - z0) / pitch) * 6; nx = int((x1 - x0) / .0065); X_, Z_ = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(z0, z1, nz)); r = np.floor((Z_ - z0) / pitch); f = ((Z_ - z0) / pitch) % 1
    J_ = np.random.default_rng(3); off = J_.uniform(0, 1, int(r.max()) + 2)[r.astype(int)]; ton = J_.uniform(0, 1, int(r.max()) + 2)[r.astype(int)]
    prof_ = np.sqrt(np.clip(1 - (2 * f - 1) ** 2, 0, 1)); tw = ((X_ / .021 + f * 1.1 + off) % 1); st = np.abs(np.sin(math.pi * tw)) ** .6
    y = .004 + .0125 * prof_ * (.72 + .28 * st) + J_.normal(0, .0005, X_.shape)
    Z_ = Z_ + .0016 * np.sin(X_ * 31 + off * 6) ; co = np.stack([X_, -Z_, y], -1).reshape(-1, 3).astype(np.float32)
    A_, B_ = np.array([.62, .50, .34]), np.array([.80, .71, .55]); C_ = np.array([.36, .27, .18]); mixv = (np.clip(ton * .7 + J_.random(X_.shape) * .3, 0, 1))[..., None]; col_ = (A_ + (B_ - A_) * mixv); col_ = np.where((ton > .90)[..., None], C_, col_) * (.55 + .45 * st)[..., None] * (.5 + .5 * prof_)[..., None]
    i0 = (np.arange(nz - 1)[:, None] * nx + np.arange(nx - 1)[None]).ravel(); q = np.stack([i0, i0 + nx, i0 + nx + 1, i0 + 1], 1).astype(np.int32)
    me = bpy.data.meshes.new('Jute'); me.vertices.add(len(co)); me.vertices.foreach_set('co', co.ravel()); me.loops.add(q.size); me.loops.foreach_set('vertex_index', q.ravel()); me.polygons.add(len(q)); me.polygons.foreach_set('loop_start', np.arange(0, q.size, 4, dtype=np.int32)); me.update(calc_edges=True); me.validate()
    me.polygons.foreach_set('use_smooth', np.ones(len(q), bool)); ca = np.ones((len(co), 4), np.float32); ca[:, :3] = col_.reshape(-1, 3) ** 2.2; me.color_attributes.new('pile', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', ca.ravel())
    g = N('jute'); p = g.add('ShaderNodeBsdfPrincipled'); v = g.add('ShaderNodeVertexColor'); v.layer_name = 'pile'; g.link(v.outputs[0], p.inputs['Base Color']); p.inputs['Roughness'].default_value, p.inputs['Specular IOR Level'].default_value, p.inputs['Sheen Weight'].default_value = .92, .15, .2; g.link(p.outputs[0], g.out.inputs[0])
    me.materials.append(g.m); sc.collection.objects.link(bpy.data.objects.new('Jute', me)); print('ковёр: точек', len(co))


jute(.16, W - .16, 1.55, 3.62)

# ------------------------------------------------------------------ каменная панель с ТВ и биокамином на левой стене
box('TV_slab', (.075, .115), (.62, 2.02), (1.85, 3.75), 'white_stone', .002)
box('TV_shadow', (.001, .075), (.75, 1.90), (2.0, 3.6), 'baffle_black', .001)
box('TV_set', (.116, .140), (.93, 1.76), (2.06, 3.54), 'screen', .003)
for k, z in enumerate((2.02, 3.58)):
    tube('TV_rod%d' % k, [(.095, .002, z), (.095, 1.4, z), (.095, 2.797, z)], .009, 'bronze')
box('TV_cons', (.02, .33), (.24, .44), (1.95, 3.65), 'bronze_dark', .004); box('TV_consT', (.018, .332), (.4405, .456), (1.945, 3.655), 'white_stone', .002)
light('TVglow', 'AREA', .04, 2.8, 1.32, 5, (1, .76, .50), aim=(1, 0, 0), shape='RECTANGLE', size=1.7, size_y=1.2).visible_camera = False
put('TVase', imp(find('abo_vase_geo')), .17, 2.10, y=.4565, scale=float(a.get('vs', .5)), fit=True)
# туалетный столик у окна справа
box('Van_top', (W - .42, W - .002), (.70, .745), (3.05, 4.00), 'smoke_oak', .006); box('Van_dr', (W - .405, W - .004), (.60, .6985), (3.06, 3.99), 'bronze', .004)
sweep('Mir_fr', rect(3.20, 3.86, .98, 2.12), [(0, 0), (0, .022), (.012, .022), (.012, 0)], WXR, 'brass_brushed'); box('Mir', (W - .012, W - .002), (.985, 2.115), (3.205, 3.855), 'steel_mirror' if 'steel_mirror' in MAT else 'bronze_mirror', .002)
put('Pouf', imp(find('abo_pouf_round')), W - .62, 3.52, scale=1, fit=True)
# шторы
sh = imp(find('y3d_curtain'))
for me in sh:
    for i in range(len(me.materials)):
        me.materials[i] = MAT['sheer']
for i, x in enumerate((.52, 2.42)):
    put('Sheer_%d' % i, sh, x, 4.90, y=.008, face=(0, -1), fit=True)
MAT['linen_curtain'] = curtain('linen_b', '#B7AA97', .36, tile=.34, ns=1.2)
for i, x in enumerate((.27, W - .27)):
    ln = [me.copy() for me in sh]
    for me in ln:
        me.transform(Matrix.Diagonal((.55, 1.35, 1, 1))); me.materials.clear(); me.materials.append(MAT['linen_curtain'])
    put('Curtain_%d' % i, ln, x, 4.77, y=.008, face=(0, -1), fit=True)
box('CRail', (.02, W - .02), (2.785, 2.7995), (4.76, 4.79), 'black_metal', .001); box('CRail2', (.02, W - .02), (2.785, 2.7995), (4.885, 4.915), 'black_metal', .001)
switch(.0, 1.545, .98, (1, 0), 2)
put('Sock', mine('socket_double'), W - .002, .85, face=(-1, 0))
light('Sun', 'SUN', 0, 0, 10, 8.5, (1, .90, .77), aim=(0, .8, -.5), angle=math.radians(.6))
tri = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH')
print('объектов', len(bpy.data.objects), 'треугольников %.1f млн' % (tri / 1e6))
bpy.ops.wm.save_as_mainfile(filepath=a['out'], compress=False)
print('ГОТОВО', round(time.time() - T0, 1), 'с')
