# Kalit v7: составные предметы из CC0-моделей Poly Haven (assets-inbox/polyhaven) — без Unreal.
#   V7_LemonBowl — наша чаша + пять настоящих лимонов, уложенных физикой (материал lemon_scan);
#   V7_Pillows   — четыре подушки throw_pillows_01 на диване: форма и рельеф оттуда, ткань своя (pillow_*);
#   V7_Planter   — кашпо с грунтом под pachira_aquatica_01 (начало — центр дна, грунт на высоте 0.33).
# Запуск: python -I gen_ph_props.py <папка SourceModels/interior_v7> <assets-inbox/polyhaven>
import json
import math
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kalit_meshlib import Mesh, lathe, smooth_profile   # noqa: E402

OUT, PH = sys.argv[1], sys.argv[2]


def quat(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def load_ph(pid):
    """glTF Poly Haven → {имя узла: (точки, нормали, UV, треугольники)} в координатах сцены."""
    d = os.path.join(PH, pid)
    with open(os.path.join(d, next(f for f in sorted(os.listdir(d)) if f.endswith('.gltf'))), encoding='utf-8') as fp:
        g = json.load(fp)
    blobs = [open(os.path.join(d, b['uri']), 'rb').read() for b in g['buffers']]

    def acc(i):
        a = g['accessors'][i]
        v = g['bufferViews'][a['bufferView']]
        n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        dt = np.dtype({5126: '<f4', 5125: '<u4', 5123: '<u2', 5121: 'u1'}[a['componentType']])
        assert v.get('byteStride', dt.itemsize * n) == dt.itemsize * n
        return np.frombuffer(blobs[v['buffer']], dt, a['count'] * n, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(a['count'], n)
    out = {}
    for nd in g['nodes']:
        if 'mesh' not in nd:
            continue
        R = quat(nd.get('rotation', [0, 0, 0, 1]))
        S, t = np.array(nd.get('scale', [1, 1, 1])), np.array(nd.get('translation', [0, 0, 0]))
        for p in g['meshes'][nd['mesh']]['primitives']:
            at = p['attributes']
            out[nd['name']] = ((acc(at['POSITION']) * S) @ R.T + t, acc(at['NORMAL']).astype(float) @ R.T,
                               acc(at['TEXCOORD_0']).astype(float), acc(p['indices']).reshape(-1, 3).astype(int))
    return out


def rot(ax, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array({'x': [[1, 0, 0], [0, c, -s], [0, s, c]], 'y': [[c, 0, s], [0, 1, 0], [-s, 0, c]], 'z': [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax])


def move(geo, R, t, s=1.0):
    V, N, U, T = geo
    return (V * s) @ R.T + np.array(t), N @ R.T, U, T


# ---------------------------------------------------------------- чаша с лимонами
BOWL = smooth_profile([(0.0, 0.0), (0.055, 0.0), (0.062, 0.004), (0.066, 0.010), (0.10, 0.026), (0.150, 0.062), (0.172, 0.094), (0.1735, 0.0985),
                       (0.170, 0.0995), (0.1665, 0.096), (0.145, 0.066), (0.098, 0.033), (0.05, 0.018), (0.0, 0.016)], 7)
IR, IH = np.array([0, 0.05, 0.098, 0.145, 0.1665, 0.175]), np.array([0.016, 0.018, 0.033, 0.066, 0.096, 0.13])      # внутренняя сторона


def settle(n=5, seed=3):
    """Лимон = три шара на жёстком стержне; падают в чашу и расталкиваются, пока не улягутся."""
    g = np.random.default_rng(seed)
    off, rad = np.array([-0.026, 0.0, 0.026]), np.array([0.0235, 0.0335, 0.0235])
    c = np.array([[0.055 * math.cos(a), 0.10, 0.055 * math.sin(a)] for a in np.linspace(0, 2 * math.pi, n, endpoint=False)[:n]])
    c[-1] = [0.005, 0.20, 0.0]
    d = g.normal(size=(n, 3)) * [1, 0.15, 1]
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    P = c[:, None] + d[:, None] * off[None, :, None]
    Q = P.copy()
    R = np.repeat(rad[None], n, 0)
    for _ in range(2500):
        vel = (P - Q) * 0.97
        Q = P.copy()
        P = P + vel + [0, -9.81 / 240 ** 2, 0]
        for _ in range(8):
            for i in range(n):
                for j in range(i + 1, n):
                    dv = P[j][None] - P[i][:, None]
                    ln = np.linalg.norm(dv, axis=2)
                    pen = R[i][:, None] + R[j][None] - ln
                    for a, b in zip(*np.where(pen > 0)):
                        s = dv[a, b] / ln[a, b] * pen[a, b] * 0.5
                        P[i, a] -= s
                        P[j, b] += s
            r = np.hypot(P[..., 0], P[..., 2])
            k = np.clip(np.searchsorted(IR, r) - 1, 0, len(IR) - 2)
            sl = (IH[k + 1] - IH[k]) / (IR[k + 1] - IR[k])
            nrm = np.stack([-sl * P[..., 0] / np.maximum(r, 1e-6), np.ones_like(r), -sl * P[..., 2] / np.maximum(r, 1e-6)], -1)
            nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
            gap = (P[..., 1] - IH[k] - sl * (r - IR[k])) * nrm[..., 1] - R
            hit = gap < 0
            P[hit] -= (nrm * gap[..., None])[hit]
            Q[hit] += (P[hit] - Q[hit]) * 0.3
            m = P.mean(1)                                   # вернуть жёсткость стержня
            ax = P[:, 2] - P[:, 0]
            ax /= np.linalg.norm(ax, axis=1, keepdims=True)
            P = m[:, None] + ax[:, None] * off[None, :, None]
    print('лимоны: остаточная скорость %.5f м/с' % (np.abs(P - Q).max() * 240))
    return P.mean(1), P[:, 2] - P[:, 0]


lem = load_ph('lemon')['lemon']
m = Mesh()
m.add('ceramic_dark', lathe(BOWL, 96))
g = np.random.default_rng(1)
for c, ax in zip(*settle()):
    y = ax / np.linalg.norm(ax)
    x = np.cross(y, [0.3, 1, 0.2])
    x /= np.linalg.norm(x)
    B = np.stack([x, y, np.cross(x, y)], 1) @ rot('y', g.uniform(0, 360))
    m.add('lemon_scan', move(lem, B, c + B @ np.array([0.0015, 0.0045, 0.0005])))
m.save(OUT, 'V7_LemonBowl')

# ---------------------------------------------------------------- подушки на диване (локальные координаты дивана: +z — вперёд)
pil = load_ph('throw_pillows_01')
m = Mesh()
for name, mat, s, tilt, ry, pos in (('throw_pillows_01_pillow01', 'pillow_linen', 1.0, 0, 52, (-0.70, 0.425, -0.06)),
                                    ('throw_pillows_01_pillow02', 'pillow_rust', 0.86, 0, 34, (-0.36, 0.425, 0.07)),
                                    ('throw_pillows_01_pillow02', 'pillow_graphite', 1.0, 0, -4, (0.66, 0.425, -0.06)),
                                    ('throw_pillows_01_pillow01', 'pillow_linen', 0.84, 0, 16, (0.34, 0.425, 0.08))):
    V, N, U, T = pil[name]
    c = np.array([(V[:, 0].min() + V[:, 0].max()) / 2, V[:, 1].min(), (V[:, 2].min() + V[:, 2].max()) / 2])
    m.add(mat, move((V - c, N, U, T), rot('y', ry) @ rot('x', tilt), pos, s))
    print(name, 'размер', np.round((V.max(0) - V.min(0)) * s, 2))
m.save(OUT, 'V7_Pillows')

# ---------------------------------------------------------------- кашпо
m = Mesh()
m.add('ceramic_dark', lathe(smooth_profile([(0.0, 0.0), (0.125, 0.0), (0.133, 0.004), (0.150, 0.06), (0.172, 0.20), (0.183, 0.35), (0.1825, 0.358),
                                            (0.178, 0.361), (0.173, 0.357), (0.170, 0.33), (0.165, 0.30)], 6), 96))
gr = np.random.default_rng(4)
V, N, U, T = lathe([(r, 0.333 + 0.006 * math.cos(r * 18)) for r in np.linspace(0.171, 0, 24)][::-1], 72)
if N[:, 1].mean() < 0:
    N, T = -N, T[:, [0, 2, 1]]
m.add('soil', (V, N, U, T))
m.save(OUT, 'V7_Planter')

# ---------------------------------------------------------------- числа для furniture_slots.json
for nd, geo in load_ph('pachira_aquatica_01').items():
    if 'bark' in nd:
        V = geo[0]
        b = V[V[:, 1] < V[:, 1].min() + 0.06]
        print(nd, 'ствол у земли (см, x z):', np.round((b.min(0) + b.max(0))[[0, 2]] * 50, 1), 'ширина', np.round((b.max(0) - b.min(0))[[0, 2]] * 100, 1))
V, N = load_ph('carved_wooden_plate')['carved_wooden_plate'][:2]
q = (np.hypot(V[:, 0], V[:, 2]) < 0.07) & (N[:, 1] > 0.8)
print('тарелка: дно внутри на %.4f м' % np.median(V[q, 1]))
a = np.concatenate([x[0] for x in load_ph('food_pears_asian_01').values()])
print('груши:', np.round(a.min(0), 3), np.round(a.max(0), 3))
