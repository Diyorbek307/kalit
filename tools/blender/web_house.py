# -*- coding: utf-8 -*-
"""Дом Kalit для сайта: те же модули, что в kalit_tower.py, но без Blender и видеокарты.
python tools/blender/web_house.py  ->  web/models/kalit/house.json + house.bin
Один набор модулей на все блоки; на сайте они ставятся копиями (InstancedMesh). Оси: x вправо, y вверх, фасад смотрит на +z."""
import os, re, math, json, random, types
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', '..', 'web', 'models', 'kalit')
SRC = open(os.path.join(HERE, 'kalit_tower.py'), encoding='utf-8').read()
#        цвет, группа материала
MATS = {'lime': ('#BDA98A', 'solid'), 'lime_dark': ('#6F665B', 'solid'), 'roof': ('#6B6862', 'solid'), 'pave': ('#8F8A80', 'solid'), 'slab': ('#A99C86', 'solid'),
        'anod': ('#2A2522', 'metal'), 'bronze': ('#6B5039', 'metal'), 'alu': ('#8D8B87', 'metal'), 'wglass': ('#FFFFFF', 'glass'), 'rglass': ('#FFFFFF', 'rail'),
        'in0': ('#D8D0C4', 'room'), 'in1': ('#B9AFA2', 'room'), 'in2': ('#8D7E70', 'room'), 'in3': ('#3E3A36', 'room'), 'in_wood': ('#A98D6C', 'room'), 'in_curt': ('#E9E2D4', 'room'), 'in_curt2': ('#9B8E7E', 'room'),
        'in_lamp': ('#FFC98C', 'lamp'), 'shop_led': ('#FFE2BC', 'lamp'), 'sign': ('#FFDDAE', 'lamp')}
lin = lambda h: [(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))]
COL = {k: [round(255 * v ** .5) for v in lin(c)] for k, (c, g) in MATS.items()}      # корень: в 8 битах тёмные цвета не рвутся полосами
CODE = {'solid': 255, 'metal': 204, 'room': 153, 'lit': 102, 'lamp': 51, 'glass': 255, 'rail': 255}  # вид поверхности в альфе цвета: всё непрозрачное рисуется одним вызовом
MODS, PLACED = {}, []


class M3:
    """Тот же сборщик, что в Blender, но сразу пишет треугольники с нормалью и цветом."""
    def __init__(s, name): s.name, s.t, s.v = name, [], []         # v — точки: исходный код сдвигает их на месте

    def quad(s, P, mat, N=None):
        P = [np.array(p, float) for p in P]
        n = np.cross(P[1] - P[0], P[2] - P[0]); L = np.linalg.norm(n)
        if L < 1e-9: return
        N = N or [n / L] * len(P)
        k = len(s.v); s.v += P
        for i in range(1, len(P) - 1): s.t.append((mat, (k, k + i, k + i + 1), (N[0], N[i], N[i + 1])))

    def box(s, x0, x1, y0, y1, z0, z1, mat, b=0.0):
        v = [(X, Y, Z) for X in (x0, x1) for Y in (y0, y1) for Z in (z0, z1)]
        for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)): s.quad([v[i] for i in q], mat)

    def strip(s, A_, B_, mat, closed=False):
        A_, B_ = np.array(A_, float), np.array(B_, float); n = len(A_); m = n if closed else n - 1
        q = []
        for j in range(m):
            t = (j + 1) % n; c = np.cross(A_[t] - A_[j], B_[t] - A_[j]); L = np.linalg.norm(c); q.append(c / L if L > 1e-9 else np.zeros(3))
        def nv(j):                                                   # гладко вдоль ленты, но прямой угол остаётся углом
            a, b = q[(j - 1) % m] if closed or j else q[0], q[j % m] if closed or j < m else q[-1]
            return a, b, a + b
        for j in range(m):
            t = (j + 1) % n; e = []
            for k in (j, t):
                a, b, c = nv(k); own = q[j]; c = c if a @ b > .6 else own; L = np.linalg.norm(c); e.append(c / L if L > 1e-9 else own)
            s.quad([A_[j], A_[t], B_[t], B_[j]], mat, [e[0], e[1], e[1], e[0]])

    def mesh(s, smooth=False): return s


def inst(me, x, y, z, rot=0.0, sc_=1.0, name=None, col=None):
    if me.name not in MODS: MODS[me.name] = me
    PLACED.append((me.name, x, y, z, rot))


i0, i1, i2 = SRC.index('# ------------------------------------------------------------------ модули фасада'), SRC.index('# ------------------------------------------------------------------ наш дом'), SRC.index("def text(s_")
parts, house = SRC[i0:i1], SRC[i1:i2]
parts = parts.replace('n = 13\n', 'n = 7\n').replace('n=14):\n        P = [(a_', 'n=6):\n        P = [(a_').replace('n=20)', 'n=8)').replace('n=34)', 'n=12)').replace('dark=False, n=20)', 'dark=False, n=14)').replace('.02, 34)', '.02, 18)')
G = dict(np=np, math=math, random=random, M3=M3, inst=inst, MAT={k: 1 for k in MATS}, a={}, RN=random.Random(7))
exec(compile(parts, 'moduli', 'exec'), G)
ONE = 'Belt_base Belt4 Belt8 Cornice Roof PhCorn PhRoof Pergola RoofRail Canopy'.split()


def build(tid, nx, ny, fl, ph):
    PLACED.clear(); t = house
    def sub(p, r, cnt=1):
        nonlocal t
        assert t.count(p) >= 1, p
        t = t.replace(p, r)
    sub('NX, NY, FL = 7, 5, 11', f'NX, NY, FL = {nx}, {ny}, {fl}'); sub('tower(0, 9.0, NX, NY, FL, 0,', f'tower(0, 9.0, NX, NY, FL, 0, seed={fl},')
    sub('for f in (4, 8):', f'for f in {tuple(f for f in (4, 8, 12) if f < fl - 1)}:'); sub('i == 3 else', f'i == {nx // 2} else'); sub('if i in (1, 2, 5):', 'if i in (1, 4):')
    sub('NXp, NYp = 5, 3', f'NXp, NYp = {nx - 2}, {ny - 2}'); sub('for f in range(2):', f'for f in range({ph}):'); sub('zr = ztop + .05 + 2 * PH', f'zr = ztop + .05 + {ph} * PH')
    sub("m.box(-4, 2, Yp + 3, Yp + 7, zr, zr + 2.4, 'lime_dark', .02); m.box(3.5, 5.5, Yp + 3, Yp + 5, zr, zr + 1.4, 'alu', .02)", "m.box(-3, 0, Yp + .4, Yp + 2.8, zr, zr + 2.0, 'lime_dark'); m.box(2, 3.6, Yp + .6, Yp + 2.2, zr, zr + 1.2, 'alu')")
    exec(compile(t, 'dom', 'exec'), G)
    if not ph: PLACED[:] = [p for p in PLACED if p[0] not in ('PhCorn', 'PhRoof')]
    b0, z0, FH = G['b0'], G['BASE'], G['FH']
    lid = M3('slab%d%d' % (nx, ny)); lid.box(b0[0] + .7, b0[1] - .7, b0[2] + .7, b0[3] - .7, -.10, -.02, 'slab')
    for f in range(fl): inst(lid, 0, 0, z0 + f * FH)
    cy = (b0[2] + b0[3]) / 2; res = []
    shell = M3('shell' + tid)                                        # единичные детали блока одним куском, но срез по этажам режет их плоскостью
    for n, x, y, z, r in PLACED:
        if n in ONE:
            k = len(shell.v); shell.v += [np.array(p, float) - (0, cy, 0) for p in MODS[n].v]; shell.t += [(mt, tuple(k + i for i in I), N) for mt, I, N in MODS[n].t]
        else: res.append([n, round(x, 3), round(z, 3), round(-(y - cy), 3), round(r, 5)])
    for n in ONE: MODS.pop(n, None)
    MODS[shell.name] = shell; res.append([shell.name, 0, 0, 0, 0])
    return {'place': res, 'w': round(b0[1] - b0[0], 2), 'd': round(b0[3] - b0[2], 2), 'base': z0, 'fh': FH, 'floors': fl}


T = {'A': build('A', 7, 5, 11, 2), 'B': build('B', 6, 3, 14, 2), 'C': build('C', 6, 3, 7, 0)}
pos, nor, col, mods, off, tris = [], [], [], {}, 0, {}
for name, m in MODS.items():
    v = re.match(r'(bay|corner_balc|ph|shop)(\d?)', name); k = int(v[2]) if v and v[2] else 0
    lit = bool(v) and (v[1] == 'shop' or (v[1] == 'bay' and k in (0, 1, 3)) or (v[1] == 'corner_balc' and k % 2 == 0) or (v[1] == 'ph' and k != 2)) or name in ('shopcorner', 'phc')
    by = {}
    for mt, I, N in m.t:
        P = [m.v[i] for i in I]
        g = MATS[mt][1]; g = 'lit' if g == 'room' and lit else g; by.setdefault(g if g in ('glass', 'rail') else 'body', []).append((g, mt, P, N))
    mods[name] = []
    for g, L in by.items():
        for k_, mt, P, N in L: pos += P; nor += N; col += [COL[mt] + [CODE[k_]]] * 3
        mods[name].append([g, off, len(L) * 3]); off += len(L) * 3
    tris[name] = len(m.t)
sw = lambda A: np.stack([A[:, 0], A[:, 2], -A[:, 1]], 1)
P, N, C = sw(np.array(pos)).astype('<f4'), sw(np.array(nor)), np.array(col, np.uint8)
N8 = np.zeros((len(N), 4), np.int8); N8[:, :3] = np.round(N * 127); C4 = C
os.makedirs(OUT, exist_ok=True); open(os.path.join(OUT, 'house.bin'), 'wb').write(P.tobytes() + N8.tobytes() + C4.tobytes())
json.dump({'count': off, 'modules': mods, 'towers': T}, open(os.path.join(OUT, 'house.json'), 'w'), separators=(',', ':'))
print('модулей', len(mods), 'вершин', off, 'МБ', round(off * 20 / 1e6, 1), {t: (len(d['place']), round(sum(tris[p[0]] for p in d['place']) / 1e3), 'тыс', d['w'], d['d']) for t, d in T.items()})
