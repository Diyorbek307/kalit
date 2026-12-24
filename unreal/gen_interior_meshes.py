# Kalit: генератор мебели и оболочки квартиры для Unreal (стиль «тёплый минимализм», см. design/DESIGN-BRIEF.md).
# Пишет .gltf (метры, Y вверх, «лицом» к +Z, начало координат — центр низа) со скруглёнными гранями и UV в метрах.
# Запуск: python -I gen_interior_meshes.py <папка вывода>
import base64
import json
import math
import os
import struct
import sys

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)


def axis_coords(a, r, n):
    """Координаты сетки по оси от -a до a: густо на скруглениях радиуса r, одна грань посередине."""
    if r <= 0:
        return [-a, a]
    left = [-a + r * (1 - math.cos(i / n * math.pi / 2)) for i in range(n + 1)]
    right = [a - r * (1 - math.cos((n - i) / n * math.pi / 2)) for i in range(n + 1)]
    pts = left + right
    out = []
    for p in pts:
        if not out or abs(p - out[-1]) > 1e-6:
            out.append(p)
    return out


def rbox(w, h, d, r, cx=0.0, cy=0.0, cz=0.0, n=4):
    """Скруглённый брусок: вершины, нормали, UV (в метрах, проекция по доминирующей оси), индексы."""
    hx, hy, hz = w / 2, h / 2, d / 2
    r = min(max(r, 0.0005), hx - 1e-4, hy - 1e-4, hz - 1e-4)   # совсем без скругления нормали на рёбрах вырождаются
    X, Y, Z = axis_coords(hx, r, n), axis_coords(hy, r, n), axis_coords(hz, r, n)
    V, N, U, I = [], [], [], []

    def emit(p):
        ix = max(-hx + r, min(hx - r, p[0]))
        iy = max(-hy + r, min(hy - r, p[1]))
        iz = max(-hz + r, min(hz - r, p[2]))
        dx, dy, dz = p[0] - ix, p[1] - iy, p[2] - iz
        L = math.sqrt(dx * dx + dy * dy + dz * dz) or 1.0
        nx, ny, nz = dx / L, dy / L, dz / L
        if r > 0:
            v = (ix + nx * r, iy + ny * r, iz + nz * r)
        else:
            v = p
        return v, (nx, ny, nz)

    # шесть граней: (ось-нормаль, знак, оси u и v)
    faces = [((0, 1), Z, Y, 2, 1), ((0, -1), Z, Y, 2, 1), ((1, 1), X, Z, 0, 2),
             ((1, -1), X, Z, 0, 2), ((2, 1), X, Y, 0, 1), ((2, -1), X, Y, 0, 1)]
    half = (hx, hy, hz)
    for (ax, sg), A, B, ia, ib in faces:
        base = len(V)
        for a in A:
            for b in B:
                p = [0.0, 0.0, 0.0]
                p[ax] = sg * half[ax]
                p[ia] = a
                p[ib] = b
                v, nn = emit(p)
                V.append((v[0] + cx, v[1] + cy, v[2] + cz))
                N.append(nn)
                U.append((v[ia] + (cx, cy, cz)[ia], -(v[ib] + (cx, cy, cz)[ib])))
        na, nb = len(A), len(B)
        for i in range(na - 1):
            for j in range(nb - 1):
                q0 = base + i * nb + j
                q1 = q0 + 1
                q2 = q0 + nb
                q3 = q2 + 1
                tri = [(q0, q2, q1), (q1, q2, q3)]
                for t in tri:
                    # порядок обхода против часовой стрелки при взгляде снаружи
                    a_, b_, c_ = (V[k] for k in t)
                    e1 = [b_[k] - a_[k] for k in range(3)]
                    e2 = [c_[k] - a_[k] for k in range(3)]
                    cr = [e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]]
                    nrm = N[t[0]]
                    if cr[0] * nrm[0] + cr[1] * nrm[1] + cr[2] * nrm[2] < 0:
                        t = (t[0], t[2], t[1])
                    I.extend(t)
    return V, N, U, I


def wave_panel(w, h, depth, folds, cx=0.0, cz=0.0, seg=48):
    """Штора: полотно с мягкими складками (двустороннее — материал двусторонний)."""
    V, N, U, I = [], [], [], []
    for i in range(seg + 1):
        x = -w / 2 + w * i / seg
        ph = i / seg * math.pi * 2 * folds
        z = math.sin(ph) * depth
        dz = math.cos(ph) * depth * math.pi * 2 * folds / w
        L = math.sqrt(1 + dz * dz)
        for y in (0.0, h):
            V.append((x + cx, y, z + cz))
            N.append((-dz / L, 0.0, 1 / L))
            U.append((x, -y))
    for i in range(seg):
        a, b, c, d = 2 * i, 2 * i + 1, 2 * i + 2, 2 * i + 3
        I.extend([a, c, b, b, c, d])
    return V, N, U, I


class Mesh:
    def __init__(self):
        self.parts = {}   # материал -> [V, N, U, I]

    def add(self, mat, geo):
        V, N, U, I = geo
        p = self.parts.setdefault(mat, [[], [], [], []])
        off = len(p[0])
        p[0].extend(V)
        p[1].extend(N)
        p[2].extend(U)
        p[3].extend(i + off for i in I)
        return self

    def save(self, name):
        buf = bytearray()
        views, accs, prims, mats = [], [], [], []

        def view(data, target):
            while len(buf) % 4:
                buf.append(0)
            off = len(buf)
            buf.extend(data)
            views.append({'buffer': 0, 'byteOffset': off, 'byteLength': len(data), 'target': target})
            return len(views) - 1

        for mi, (mat, (V, N, U, I)) in enumerate(self.parts.items()):
            mats.append({'name': mat, 'pbrMetallicRoughness': {'baseColorFactor': [0.8, 0.8, 0.8, 1], 'metallicFactor': 0, 'roughnessFactor': 0.8},
                         'doubleSided': mat in ('linen_curtain',)})
            pos = b''.join(struct.pack('<3f', *v) for v in V)
            nor = b''.join(struct.pack('<3f', *n) for n in N)
            uv = b''.join(struct.pack('<2f', *u) for u in U)
            idx = b''.join(struct.pack('<I', i) for i in I)
            mn = [min(v[k] for v in V) for k in range(3)]
            mx = [max(v[k] for v in V) for k in range(3)]
            a0 = len(accs)
            accs.append({'bufferView': view(pos, 34962), 'componentType': 5126, 'count': len(V), 'type': 'VEC3', 'min': mn, 'max': mx})
            accs.append({'bufferView': view(nor, 34962), 'componentType': 5126, 'count': len(N), 'type': 'VEC3'})
            accs.append({'bufferView': view(uv, 34962), 'componentType': 5126, 'count': len(U), 'type': 'VEC2'})
            accs.append({'bufferView': view(idx, 34963), 'componentType': 5125, 'count': len(I), 'type': 'SCALAR'})
            prims.append({'attributes': {'POSITION': a0, 'NORMAL': a0 + 1, 'TEXCOORD_0': a0 + 2}, 'indices': a0 + 3, 'material': mi})
        g = {
            'asset': {'version': '2.0', 'generator': 'kalit gen_interior_meshes'},
            'scene': 0, 'scenes': [{'nodes': [0]}],
            'nodes': [{'name': name, 'mesh': 0}],
            'meshes': [{'name': name, 'primitives': prims}],
            'materials': mats, 'accessors': accs, 'bufferViews': views,
            'buffers': [{'byteLength': len(buf), 'uri': 'data:application/octet-stream;base64,' + base64.b64encode(bytes(buf)).decode()}],
        }
        with open(os.path.join(OUT, name + '.gltf'), 'w', encoding='utf-8') as f:
            json.dump(g, f)
        print(name, sum(len(p[3]) // 3 for p in self.parts.values()), 'tris')


# ---------- диван из букле, 2.5 м ----------
m = Mesh()
m.add('metal_black', rbox(2.36, 0.06, 0.84, 0.01, 0, 0.03, 0.02))                 # утопленный цоколь
m.add('boucle', rbox(2.5, 0.24, 1.0, 0.05, 0, 0.18, 0))                          # основание
for x in (-0.6, 0.6):
    m.add('boucle', rbox(1.18, 0.2, 0.8, 0.08, x, 0.39, 0.08))                  # подушки сиденья
    m.add('boucle', rbox(1.12, 0.44, 0.24, 0.1, x, 0.62, -0.3))                 # подушки спинки
m.add('boucle', rbox(2.5, 0.46, 0.2, 0.08, 0, 0.53, -0.4))                       # спинка
for x in (-1.15, 1.15):
    m.add('boucle', rbox(0.2, 0.32, 1.0, 0.09, x, 0.45, 0))                     # подлокотники
m.save('SM_SofaBoucle')

# ---------- кресло из букле ----------
m = Mesh()
m.add('boucle', rbox(0.86, 0.26, 0.86, 0.08, 0, 0.17, 0))
m.add('boucle', rbox(0.62, 0.16, 0.66, 0.07, 0, 0.36, 0.06))
m.add('boucle', rbox(0.86, 0.48, 0.2, 0.09, 0, 0.5, -0.33))
for x in (-0.36, 0.36):
    m.add('boucle', rbox(0.14, 0.3, 0.86, 0.06, x, 0.42, 0))
m.add('metal_black', rbox(0.7, 0.04, 0.7, 0.01, 0, 0.02, 0))
m.save('SM_ArmchairBoucle')

# ---------- журнальный стол из травертина ----------
m = Mesh()
m.add('travertine', rbox(1.2, 0.08, 0.7, 0.03, 0, 0.3, 0))
m.add('travertine', rbox(0.9, 0.26, 0.4, 0.02, 0, 0.13, 0))
m.save('SM_CoffeeTravertine')

# ---------- ковёр ----------
m = Mesh()
m.add('rug', rbox(3.0, 0.014, 2.2, 0.006, 0, 0.007, 0, n=2))
m.save('SM_Rug')

# ---------- кухня вдоль стены 3.6 м: нижние шкафы, столешница, фартук, пенал, полка ----------
m = Mesh()
L = 3.0
m.add('metal_black', rbox(L, 0.1, 0.56, 0.002, 0, 0.05, -0.02, n=1))               # цоколь
m.add('cabinet', rbox(L, 0.78, 0.6, 0.004, 0, 0.49, 0, n=1))                       # фасады
for k in range(1, 5):
    m.add('metal_black', rbox(0.004, 0.76, 0.005, 0.0, -L / 2 + L / 5 * k, 0.49, 0.3, n=1))   # щели
m.add('metal_black', rbox(L, 0.012, 0.01, 0.0, 0, 0.8, 0.302, n=1))               # профиль-ручка
m.add('travertine', rbox(L + 0.02, 0.03, 0.64, 0.004, 0, 0.895, 0.01, n=1))        # столешница
m.add('travertine', rbox(L, 0.62, 0.02, 0.002, 0, 1.22, -0.3, n=1))               # фартук
m.add('oak', rbox(L, 0.04, 0.28, 0.004, 0, 1.75, -0.17, n=1))                     # открытая полка
m.add('metal_black', rbox(0.5, 0.008, 0.42, 0.003, -0.7, 0.914, 0.0, n=1))         # варочная (чёрное стекло)
m.add('steel', rbox(0.56, 0.01, 0.42, 0.01, 0.75, 0.912, 0.0, n=2))               # мойка
m.add('metal_black', rbox(0.025, 0.32, 0.025, 0.01, 0.75, 1.07, -0.22, n=2))       # смеситель
m.add('metal_black', rbox(0.025, 0.025, 0.22, 0.01, 0.75, 1.22, -0.12, n=2))
m.save('SM_KitchenRun')
m = Mesh()
m.add('oak', rbox(0.64, 2.6, 0.62, 0.004, 0, 1.3, 0, n=1))                          # пенал под потолок (дуб)
m.add('metal_black', rbox(0.004, 2.56, 0.005, 0.0, 0, 1.3, 0.31, n=1))
m.save('SM_KitchenTall')

# ---------- остров из травертина ----------
m = Mesh()
m.add('travertine', rbox(2.2, 0.86, 0.9, 0.01, 0, 0.47, 0))
m.add('travertine', rbox(2.3, 0.04, 1.0, 0.008, 0, 0.92, 0.05))
m.add('metal_black', rbox(2.1, 0.06, 0.8, 0.002, 0, 0.03, 0, n=1))
m.save('SM_Island')

# ---------- ТВ-стена: панель из травертина, парящая тумба из дуба, телевизор ----------
m = Mesh()
m.add('travertine', rbox(2.8, 2.8, 0.05, 0.002, 0, 1.4, 0, n=1))
m.add('oak', rbox(2.2, 0.32, 0.42, 0.006, 0, 0.42, 0.24))
m.add('metal_black', rbox(1.42, 0.82, 0.035, 0.006, 0, 1.35, 0.045))
m.add('screen', rbox(1.38, 0.78, 0.004, 0.0, 0, 1.35, 0.064, n=1))
m.save('SM_TVWall')

# ---------- обеденный стол из дуба ----------
m = Mesh()
m.add('oak', rbox(1.8, 0.04, 0.9, 0.012, 0, 0.75, 0))
m.add('oak', rbox(0.1, 0.73, 0.7, 0.01, -0.7, 0.365, 0))
m.add('oak', rbox(0.1, 0.73, 0.7, 0.01, 0.7, 0.365, 0))
m.save('SM_DiningTable')

# ---------- шторы ----------
m = Mesh()
m.add('linen_curtain', wave_panel(0.9, 2.62, 0.045, 5))
m.save('SM_Curtain')

# ---------- LED-линия в потолке ----------
m = Mesh()
m.add('led', rbox(2.4, 0.012, 0.03, 0.0, 0, 0, 0, n=1))
m.save('SM_LedLine')

# ---------- оболочка: кухня-гостиная 6 × 5 м, потолок 2.8 м, окна в пол на стене z = 5 (балкон) ----------
RW, RD, RH, T = 6.0, 5.0, 2.8, 0.2


def wall_x(m, z, x0, x1, openings, mat='plaster'):
    """Стена вдоль X на линии z с проёмами [(x0, x1, низ, верх)]."""
    cur = x0
    for a, b, lo, hi in sorted(openings):
        if a > cur:
            m.add(mat, rbox(a - cur, RH, T, 0.0, (cur + a) / 2, RH / 2, z))
        if lo > 0:
            m.add(mat, rbox(b - a, lo, T, 0.0, (a + b) / 2, lo / 2, z))
        if hi < RH:
            m.add(mat, rbox(b - a, RH - hi, T, 0.0, (a + b) / 2, (hi + RH) / 2, z))
        cur = b
    if cur < x1:
        m.add(mat, rbox(x1 - cur, RH, T, 0.0, (cur + x1) / 2, RH / 2, z))


def wall_z(m, x, z0, z1, openings, mat='plaster'):
    cur = z0
    for a, b, lo, hi in sorted(openings):
        if a > cur:
            m.add(mat, rbox(T, RH, a - cur, 0.0, x, RH / 2, (cur + a) / 2))
        if hi < RH:
            m.add(mat, rbox(T, RH - hi, b - a, 0.0, x, (hi + RH) / 2, (a + b) / 2))
        cur = b
    if cur < z1:
        m.add(mat, rbox(T, RH, z1 - cur, 0.0, x, RH / 2, (cur + z1) / 2))


m = Mesh()
m.add('floor', rbox(RW + 2 * T, 0.02, RD + 2 * T, 0.0, RW / 2, -0.01, RD / 2, n=1))            # пол (дуб)
m.add('ceiling', rbox(RW + 2 * T, 0.12, RD + 2 * T, 0.0, RW / 2, RH + 0.06, RD / 2, n=1))       # потолок
WINS = [(0.5, 2.9, 0.0, 2.6), (3.3, 5.7, 0.0, 2.6)]
wall_x(m, RD + T / 2, -T, RW + T, WINS)                                                        # окна в пол
wall_x(m, -T / 2, -T, RW + T, [(4.5, 5.4, 0.0, 2.25)])                                           # дверь в холл
wall_z(m, -T / 2, 0, RD, [])
wall_z(m, RW + T / 2, 0, RD, [(0.5, 1.4, 0.0, 2.25)])                                           # дверь в спальню
for a, b, lo, hi in WINS:                                                                       # рамы, импосты, стекло
    zf = RD + T / 2
    for x in (a + 0.03, (a + b) / 2, b - 0.03):
        m.add('metal_black', rbox(0.06, hi - lo, 0.08, 0.0, x, (lo + hi) / 2, zf))
    m.add('metal_black', rbox(b - a, 0.06, 0.08, 0.0, (a + b) / 2, hi - 0.03, zf))
    m.add('metal_black', rbox(b - a, 0.04, 0.08, 0.0, (a + b) / 2, lo + 0.02, zf))
    m.add('glass', rbox(b - a, hi - lo, 0.012, 0.0, (a + b) / 2, (lo + hi) / 2, zf, n=1))
# теневой паз вместо плинтуса — тёмная полоска у пола по периметру
for z in (0.004, RD - 0.004):
    m.add('metal_black', rbox(RW, 0.03, 0.006, 0.0, RW / 2, 0.015, z, n=1))
for x in (0.004, RW - 0.004):
    m.add('metal_black', rbox(0.006, 0.03, RD, 0.0, x, 0.015, RD / 2, n=1))
# закрытые двери «скрытого монтажа» в цвет стен + чёрная ручка: в холл (стена z = 0) и в спальню (стена x = 6)
m.add('cabinet', rbox(0.9, 2.25, 0.04, 0.0, 4.95, 1.125, -0.03, n=1))
m.add('metal_black', rbox(0.02, 0.3, 0.025, 0.006, 5.3, 1.05, 0.0, n=2))
m.add('cabinet', rbox(0.04, 2.25, 0.9, 0.0, RW + 0.03, 1.125, 0.95, n=1))
m.add('metal_black', rbox(0.025, 0.3, 0.02, 0.006, RW, 1.05, 0.6, n=2))
# балкон: плита, стеклянное ограждение с чёрным поручнем
m.add('stone_out', rbox(RW - 0.4, 0.2, 1.6, 0.0, RW / 2, -0.1, RD + T + 0.8))
for i in range(int((RW - 0.4) / 0.12) + 1):                                                  # ограждение: тонкие стойки
    m.add('metal_black', rbox(0.016, 1.03, 0.016, 0.0, 0.2 + i * 0.12, 0.515, RD + T + 1.58, n=1))
m.add('metal_black', rbox(RW - 0.4, 0.04, 0.05, 0.0, RW / 2, 1.07, RD + T + 1.58, n=1))
m.add('metal_black', rbox(RW - 0.4, 0.03, 0.03, 0.0, RW / 2, 0.06, RD + T + 1.58, n=1))
m.save('SM_Shell')


# ================= декор и окружение (доводка реализма) =================
def xform(geo, rx=0.0, ry=0.0, t=(0.0, 0.0, 0.0)):
    """Поворот вокруг X, затем вокруг Y (градусы) и сдвиг."""
    V, N, U, I = geo
    ax, ay = math.radians(rx), math.radians(ry)
    cxa, sxa, cya, sya = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay)

    def r(p):
        x, y, z = p
        y, z = y * cxa - z * sxa, y * sxa + z * cxa
        x, z = x * cya + z * sya, -x * sya + z * cya
        return x, y, z
    V2 = [tuple(a + b for a, b in zip(r(v), t)) for v in V]
    N2 = [r(n) for n in N]
    return V2, N2, U, I


def lathe(profile, seg=48, cx=0.0, cy=0.0, cz=0.0):
    """Тело вращения по профилю [(радиус, высота), …] — керамика, чаши, фрукты."""
    pn = []
    for i, (r, y) in enumerate(profile):
        a = profile[max(i - 1, 0)]
        b = profile[min(i + 1, len(profile) - 1)]
        dr, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dr, dy) or 1.0
        pn.append((dy / L, -dr / L))
    V, N, U, I = [], [], [], []
    for s in range(seg + 1):
        th = 2 * math.pi * s / seg
        c, sn = math.cos(th), math.sin(th)
        for (r, y), (nr, ny) in zip(profile, pn):
            V.append((cx + r * c, cy + y, cz + r * sn))
            N.append((nr * c, ny, nr * sn))
            U.append((th * 0.05, -y))
    P = len(profile)
    for s in range(seg):
        for i in range(P - 1):
            q0 = s * P + i
            q1, q2, q3 = q0 + 1, q0 + P, q0 + P + 1
            for t in ((q0, q2, q1), (q1, q2, q3)):
                a_, b_, c_ = (V[k] for k in t)
                e1 = [b_[k] - a_[k] for k in range(3)]
                e2 = [c_[k] - a_[k] for k in range(3)]
                cr = [e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]]
                nn = [N[t[0]][k] + N[t[1]][k] + N[t[2]][k] for k in range(3)]
                if cr[0] * nn[0] + cr[1] * nn[1] + cr[2] * nn[2] < 0:
                    t = (t[0], t[2], t[1])
                I.extend(t)
    return V, N, U, I


def sphere(rad, cx, cy, cz, sx=1.0, seg=24):
    prof = [(rad * sx * math.sin(math.pi * i / 12), rad - rad * math.cos(math.pi * i / 12)) for i in range(13)]
    return lathe(prof, seg, cx, cy, cz)


BOWL = [(0.0, 0.0), (0.06, 0.0), (0.09, 0.012), (0.125, 0.05), (0.14, 0.085), (0.135, 0.088),
        (0.122, 0.055), (0.09, 0.022), (0.0, 0.016)]
VASE_TALL = [(0.0, 0.0), (0.06, 0.0), (0.075, 0.06), (0.08, 0.14), (0.06, 0.24), (0.035, 0.29), (0.03, 0.32),
             (0.036, 0.335), (0.03, 0.335), (0.024, 0.3), (0.0, 0.3)]
JAR = [(0.0, 0.0), (0.055, 0.0), (0.065, 0.02), (0.068, 0.12), (0.06, 0.14), (0.04, 0.15), (0.0, 0.15)]
CUP = [(0.0, 0.0), (0.03, 0.0), (0.042, 0.01), (0.045, 0.08), (0.04, 0.082), (0.038, 0.012), (0.0, 0.008)]


def book(m, w, t, d, x, y, z, mat, ry=0.0):
    """Книга лёжа: обложка (верх, низ, корешок) и блок страниц, утопленный на 3 мм."""
    parts = [(mat, rbox(w, 0.003, d, 0.0008, 0, 0.0015, 0)), (mat, rbox(w, 0.003, d, 0.0008, 0, t - 0.0015, 0)),
             (mat, rbox(0.004, t, d, 0.0015, -w / 2 + 0.002, t / 2, 0)),
             ('paper', rbox(w - 0.006, t - 0.006, d - 0.006, 0.0005, 0.001, t / 2, 0, n=1))]
    for mt, g in parts:
        m.add(mt, xform(g, ry=ry, t=(x, y, z)))


# ---------- обеденный стул: дубовые ножки, сиденье и спинка в букле ----------
m = Mesh()
for x in (-0.2, 0.2):
    for z in (-0.18, 0.19):
        m.add('oak', rbox(0.034, 0.43, 0.034, 0.006, x, 0.215, z))
m.add('oak', rbox(0.46, 0.035, 0.42, 0.006, 0, 0.43, 0))
m.add('boucle', rbox(0.48, 0.075, 0.46, 0.03, 0, 0.485, 0.01))
m.add('oak', rbox(0.034, 0.34, 0.03, 0.006, -0.2, 0.62, -0.19))
m.add('oak', rbox(0.034, 0.34, 0.03, 0.006, 0.2, 0.62, -0.19))
m.add('boucle', xform(rbox(0.47, 0.27, 0.065, 0.028, 0, 0, 0), rx=8, t=(0, 0.7, -0.21)))
m.save('SM_DiningChairBoucle')

# ---------- декор дивана (координаты дивана): подушки и плед ----------
m = Mesh()
for x, mat, rz in ((-0.95, 'cushion_terra', 0), (-0.55, 'cushion_sand', 0), (0.85, 'cushion_sand', 0)):
    m.add(mat, xform(rbox(0.46, 0.46, 0.15, 0.07, 0, 0, 0), rx=-14, ry=(6 if x > 0 else -6), t=(x, 0.7, -0.1)))
# плед, перекинутый через подлокотник (подлокотник: x = 1.15, верх 0.61)
m.add('throw', rbox(0.26, 0.035, 0.52, 0.016, 1.15, 0.628, 0.05))
m.add('throw', xform(rbox(0.03, 0.24, 0.52, 0.014, 0, 0, 0), t=(1.262, 0.52, 0.05)))
m.add('throw', xform(rbox(0.035, 0.16, 0.5, 0.016, 0, 0, 0), t=(1.03, 0.56, 0.05)))
m.save('SM_SofaDecor')

# ---------- декор журнального стола (верх стола на высоте 0.34) ----------
m = Mesh()
book(m, 0.3, 0.032, 0.23, -0.28, 0.34, -0.06, 'book_a', ry=8)
book(m, 0.27, 0.026, 0.2, -0.27, 0.372, -0.06, 'book_b', ry=-4)
book(m, 0.24, 0.02, 0.17, -0.27, 0.398, -0.05, 'book_c', ry=14)
m.add('ceramic_dark', lathe(BOWL, 48, 0.25, 0.34, 0.05))
m.add('ceramic_white', lathe(CUP, 32, -0.25, 0.418, -0.04))
m.save('SM_CoffeeDecor')

# ---------- декор кухни (координаты кухонного ряда: столешница 0.91, полка 1.77) ----------
m = Mesh()
m.add('ceramic_white', lathe(VASE_TALL, 48, -1.15, 1.77, -0.17))
m.add('ceramic_sand', lathe(JAR, 40, -0.95, 1.77, -0.17))
m.add('ceramic_dark', lathe(BOWL, 40, -0.62, 1.77, -0.17))
book(m, 0.24, 0.03, 0.17, 0.95, 1.77, -0.17, 'book_b', ry=90)
book(m, 0.22, 0.025, 0.16, 0.95, 1.8, -0.17, 'book_c', ry=94)
m.add('ceramic_sand', lathe(JAR, 40, 1.25, 1.77, -0.17))
m.add('oak', rbox(0.45, 0.022, 0.3, 0.008, -0.05, 0.921, -0.12))     # разделочная доска
m.add('oak', rbox(0.3, 0.018, 0.22, 0.006, 0.1, 0.94, -0.17))
m.add('ceramic_white', lathe(JAR, 40, 0.32, 0.91, -0.2))
m.add('ceramic_white', lathe(CUP, 32, 0.48, 0.91, -0.18))
m.save('SM_KitchenDecor')

# ---------- декор острова (верх на 0.94): чаша с лимонами ----------
m = Mesh()
m.add('ceramic_white', lathe([(r * 1.4, y * 1.2) for r, y in BOWL], 56, 0.35, 0.94, 0.0))
for i, (dx, dz) in enumerate(((0.0, 0.0), (0.07, 0.05), (-0.06, 0.06), (0.05, -0.07), (-0.07, -0.04))):
    m.add('lemon', sphere(0.037, 0.35 + dx, 0.962 + (0.02 if i == 0 else 0), dz, sx=0.82))
book(m, 0.33, 0.03, 0.25, -0.55, 0.94, 0.05, 'book_a', ry=-10)
m.save('SM_IslandDecor')


# ---------- соседние дома для вида из окна: светлый камень, тёмные окна, балконы ----------
def city_block(name, L, D, floors, bay=2.2, fh=3.1, stone='city_stone', balcony_every=2):
    m = Mesh()
    H = floors * fh + 1.2
    m.add(stone, rbox(L, H, D, 0.0, 0, H / 2, 0, n=1))
    nb = int(L // bay)
    x0 = -nb * bay / 2 + bay / 2
    for side in (1, -1):
        zf = side * (D / 2 + 0.02)
        m.add('city_glass', rbox(L - 0.6, 3.4, 0.06, 0.0, 0, 1.9, zf, n=1))           # витрины первого этажа
        for f in range(1, floors):
            y = f * fh + 1.2
            for i in range(nb):
                x = x0 + i * bay
                m.add('city_glass', rbox(bay * 0.62, fh * 0.6, 0.06, 0.0, x, y + fh * 0.42, zf, n=1))
                m.add('city_frame', rbox(0.05, fh * 0.6, 0.08, 0.0, x, y + fh * 0.42, zf, n=1))
            if f % balcony_every == 0:
                for i in range(0, nb, 3):
                    x = x0 + i * bay + bay
                    m.add(stone, rbox(bay * 1.6, 0.16, 1.3, 0.0, x, y, zf + side * 0.65, n=1))
                    m.add('city_frame', rbox(bay * 1.6, 0.04, 0.05, 0.0, x, y + 1.05, zf + side * 1.28, n=1))
    m.add('city_frame', rbox(L + 0.2, 0.25, D + 0.2, 0.0, 0, H + 0.12, 0, n=1))     # парапет
    m.save(name)


city_block('SM_CityBlockA', 46, 14, 9)
city_block('SM_CityBlockB', 30, 16, 14, stone='city_stone2', balcony_every=3)
city_block('SM_CityBlockC', 60, 13, 7, bay=2.4)
