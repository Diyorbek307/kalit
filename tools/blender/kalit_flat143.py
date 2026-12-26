# -*- coding: utf-8 -*-
"""Квартира Kalit 143 м² одной сценой по утверждённому плану design/plan143/plan.json. run.ps1 kalit_flat143.py <лог> out=… [rooms=liv,kit]
x — вдоль главного фасада, z — от коридора дома к главному фасаду (y плана), y — вверх. Стены, проёмы и потолок — одна сетка без щелей и наложений."""
import os, sys, json
HERE_ = os.path.dirname(os.path.abspath(__file__)); HC, HT, SILL, HEAD, DOOR = 2.88, 3.08, .32, 2.62, 2.25; SIZE = (6.54, 9.55, HC)
exec(compile(open(os.path.join(HERE_, 'kalit_v6.py'), encoding='utf-8').read(), 'kalit_v6.py', 'exec'))
PL = json.load(open(os.path.join(HERE_, '..', '..', 'design', 'plan143', 'plan.json'), encoding='utf-8')); SX, SZ = PL['size']
ROOMS = {r['id']: [tuple(q) for q in r['rects']] for r in PL['rooms']}; DOORS = {d['to']: tuple(d['rect']) for d in PL['doors']}
WIN = [('S%d' % i, round(q[1], 3), round(q[2], 3)) for i, q in enumerate(w for w in PL['windows'] if w[0] == 'S')] + [('W%d' % i, round(q[1], 3), round(q[2], 3)) for i, q in enumerate(w for w in PL['windows'] if w[0] == 'W')]
wrect = lambda w: (w[1], w[2], 9.55, SZ) if w[0][0] == 'S' else (0, .35, w[1], w[2])
TRAY = [(1.35, 5.35, 4.25, 8.65)]; COVE = .30                         # кессон гостиной (проём), ниша подсветки шире на COVE
only = a.get('rooms', 'hal,liv,kit,mas,bd2,bd3,bath').split(',')
XS = lambda x0: (lambda u, v, h: (x0 + h, v, u)); XN = lambda x0: (lambda u, v, h: (x0 - h, v, u)); ZS = lambda z0: (lambda u, v, h: (u, v, z0 + h)); ZN = lambda z0: (lambda u, v, h: (u, v, z0 - h)); FL = lambda u, v, h: (u, h, v)


def shell():
    """Стены и потолок: пространство режется на ячейки по всем границам плана, грани ставятся только между «твёрдым» и «пустым»."""
    R = [q for v in ROOMS.values() for q in v]; D_ = list(DOORS.values()); Wn = [wrect(w) for w in WIN]; T2 = [(x0 - COVE, x1 + COVE, z0 - COVE, z1 + COVE) for x0, x1, z0, z1 in TRAY]; A_ = R + D_ + Wn + TRAY + T2
    q = lambda s: sorted({round(v, 4) for v in s}); X = q([0, SX] + [v for r in A_ for v in r[:2]]); Z = q([0, SZ] + [v for r in A_ for v in r[2:]]); Y = [0, SILL, DOOR, HEAD, HC, HC + .06, HT, HT + .2]
    inn = lambda L, x, z: any(r[0] < x < r[1] and r[2] < z < r[3] for r in L); S = np.zeros((len(X) + 1, len(Y) + 1, len(Z) + 1), bool)
    for i in range(len(X) - 1):
        for k in range(len(Z) - 1):
            x, z = (X[i] + X[i + 1]) / 2, (Z[k] + Z[k + 1]) / 2; room, dr, wn, t1, t2 = (inn(L, x, z) for L in (R, D_, Wn, TRAY, T2))
            for j in range(len(Y) - 1):
                y = (Y[j] + Y[j + 1]) / 2
                S[i + 1, j + 1, k + 1] = True if y > HT else not t2 if y > HC + .06 else not t1 if y > HC else not (room or (dr and y < DOOR) or (wn and SILL < y < HEAD))
    C = [X, Y, Z]; V_, F_, UV_, MI = [], [], [], []; mats = ['wall6', 'ceil6']
    for ax in range(3):
        o1, o2 = [t for t in range(3) if t != ax]
        for p in range(len(C[ax])):
            if ax == 1 and p == 0: continue
            lo, hi = S.take(p, ax), S.take(p + 1, ax); dif = (lo.astype(int) - hi)[1:-1, 1:-1] if True else None
            for sg in (1, -1):
                M_ = dif == sg; done = np.zeros_like(M_)
                for u in range(M_.shape[0]):
                    for v in range(M_.shape[1]):
                        if not M_[u, v] or done[u, v]: continue
                        v1 = v
                        while v1 + 1 < M_.shape[1] and M_[u, v1 + 1] and not done[u, v1 + 1]: v1 += 1
                        u1 = u
                        while u1 + 1 < M_.shape[0] and M_[u1 + 1, v:v1 + 1].all() and not done[u1 + 1, v:v1 + 1].any(): u1 += 1
                        done[u:u1 + 1, v:v1 + 1] = True; k0 = len(V_); c = [0, 0, 0]; c[ax] = C[ax][p]
                        for a1, a2 in ((u, v), (u1 + 1, v), (u1 + 1, v1 + 1), (u, v1 + 1)): c[o1], c[o2] = C[o1][a1], C[o2][a2]; V_.append((c[0], -c[2], c[1])); UV_.append((c[0], -c[2]) if ax == 1 else (c[0], c[1]) if ax == 2 else (-c[2], c[1]))
                        F_.append((k0, k0 + 1, k0 + 2, k0 + 3) if (sg > 0) == (ax != 1) else (k0 + 3, k0 + 2, k0 + 1, k0)); MI.append(1 if ax == 1 and sg < 0 or C[1][min(p, len(Y) - 1)] >= HC and ax == 1 or (ax != 1 and min(V_[k0][2], V_[k0 + 2][2]) >= HC - 1e-6) else 0)
    me = bpy.data.meshes.new('Shell'); me.from_pydata(V_, [], F_); uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', np.array([UV_[i] for f in F_ for i in f], np.float32).ravel())
    for m in mats: me.materials.append(MAT[m])
    me.polygons.foreach_set('material_index', MI); sc.collection.objects.link(bpy.data.objects.new('Shell', me)); print('коробка: граней', len(F_))


def tiles(name, rects, mat, pw=.80, pl=1.6, g=.0006, shift=None):
    """Единая раскладка плит на всю квартиру: рисунок и швы не сбиваются на границах комнат."""
    V_, F_, U_ = [], [], []; q = np.random.default_rng(77); O = q.uniform(0, 2.4, (120, 60, 2))
    for x0, x1, z0, z1 in rects:
        for i in range(int(x0 / pw), int(math.ceil(x1 / pw))):
            sh = (i * shift) % pl if shift else (i % 2) * pl / 2
            for j in range(int((z0 + sh) / pl), int(math.ceil((z1 + sh) / pl))):
                xa, xb, za, zb = max(i * pw + g, x0), min((i + 1) * pw - g, x1), max(j * pl - sh + g, z0), min((j + 1) * pl - sh - g, z1)
                if xb - xa < .001 or zb - za < .001: continue
                k = len(V_); u, v = O[i, j]; P = [(xa, za), (xa, zb), (xb, zb), (xb, za)]; V_ += [(x, -z, 0) for x, z in P]; F_.append((k, k + 1, k + 2, k + 3)); U_ += [(u + x - i * pw, v + z - j * pl + sh) for x, z in P]
    me = bpy.data.meshes.new(name); me.from_pydata(V_, [], F_); uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', np.array(U_, np.float32).ravel()); me.materials.append(MAT[mat]); sc.collection.objects.link(bpy.data.objects.new(name, me))


BSP = [(d, h) for h, d in BS]
def fill(tag, x0, x1, z0, z1, e): o = light('Soft_' + tag, 'AREA', (x0 + x1) / 2, (z0 + z1) / 2, HC - .16, e, (1, .92, .82), shape='RECTANGLE', size=x1 - x0, size_y=z1 - z0); o.visible_camera = o.visible_glossy = False
def skirt(tag, pts): sweep('Base_' + tag, pts, BSP, FL, 'trim6', closed=False)
DK = [None]                                                          # свет комнат без окон: свои светильники, общая настройка spots их не трогает
def down(tag, x, z, y=HC, e=22):
    lathe('Dn' + tag, [(.030, 0), (.042, 0), (.044, -.002), (.044, -.004), (.032, -.004), (.030, .0)], 'ceil6', x, z, y, 48); lathe('DnL' + tag, [(0, 0), (.029, 0)], 'led_down', x, z, y - .001, 32); light(('Lamp_d' if DK[0] else 'Spot_d') + tag, 'SPOT', x, z, y - .02, DK[0] or e, (1, .90, .77) if DK[0] else (1, .84, .66), aim=(0, 0, -1), spot_size=math.radians(80), spot_blend=.9, shadow_soft_size=.03)


shell()
tiles('Floor_main', ROOMS['liv'] + ROOMS['kit'] + ROOMS['hal'] + [DOORS[k] for k in ('bd3', 'bd2', 'mas', 'bth', 'wc')], 'trav6'); box('Sub', (0, SX), (-.2, -.0012), (0, SZ), 'soil6', .0005)
exec(compile(part(sr, 'def window(', "window('A'"), 'win', 'exec')); exec(compile(part(sr, 'def blind(', "blind('L'"), 'bl', 'exec'))
for w in WIN:                                                        # рамы, стёкла и подоконники всех восьми окон
    m = (w[1] + w[2]) / 2
    if w[0][0] == 'S': window(w[0], w[1] + .001, w[2] - .001, SILL + .001, HEAD - .001, [m], z=9.78); box('Sill_' + w[0], (w[1] + .001, w[2] - .001), (SILL + .0005, SILL + .020), (9.53, 9.735), 'trav6', .003)
    else: windowx(w[0], .12, w[1] + .001, w[2] - .001, SILL + .001, HEAD - .001, (m,)); box('Sill_' + w[0], (.165, .37), (SILL + .0005, SILL + .020), (w[1] + .001, w[2] - .001), 'trav6', .003)
exec(compile(R_('flat143/common.py'), 'flat143/common.py', 'exec'))
WOODF = lambda n, q: tiles(n, q, 'floorw', .21, 2.2, .0008, 1.37)
for r in only: exec(compile(R_('flat143/%s.py' % r), 'flat143/%s.py' % r, 'exec'))
light('Sun', 'SUN', 0, 0, 5, 8, (1, .87, .70), angle=math.radians(.8))
bpy.ops.wm.save_as_mainfile(filepath=a['out'], compress=False); print('объектов', len(bpy.data.objects)); print('ГОТОВО', round(time.time() - T0, 1), 'с')
