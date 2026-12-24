# Kalit v7: диван York (модель из Telegram, только чтение) — сглаживание заготовки 3ds Max, подушки по отдельности, плед.
# Пишет V7_Sofa, V7_Cushions, V7_Throw (.gltf). Без Unreal.
# Запуск: python -I gen_sofa_v7.py <папка вывода SourceModels/interior_v7_york> <York Sofa.obj> [--no-throw]
import math
import os
import sys
import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter, grey_closing, map_coordinates, zoom
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kalit_meshlib import Mesh, catmull_clark, grid_tris, quads_to_geo, tube, vertex_normals   # noqa: E402

OUT, YORK = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
UVM = 0.489                     # метров на единицу развёртки модели (измерено по площади)


def load_obj(path):
    v, vt, parts, g = [], [], {}, None
    with open(path, encoding='latin-1') as fp:
        for ln in fp:
            if ln.startswith('v '):
                v.append([float(q) for q in ln.split()[1:4]])
            elif ln.startswith('vt '):
                vt.append([float(q) for q in ln.split()[1:3]])
            elif ln[:2] in ('g ', 'o '):
                g = ln[2:].strip()
            elif ln.startswith('f '):
                c = [t.split('/') for t in ln.split()[1:]]
                parts.setdefault(g, []).append(([int(t[0]) - 1 for t in c], [int(t[1]) - 1 for t in c]))
    return np.array(v) / 100.0, np.array(vt), parts


def split(polys, nv):
    e = np.array([[f[i - 1], f[i]] for f, _ in polys for i in range(len(f))])
    lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(nv, nv)), directed=False)[1]
    out = {}
    for p in polys:
        out.setdefault(lab[p[0][0]], []).append(p)
    return [out[k] for k in sorted(out)]


def to_quads(V, vt, polys):
    """Точки части + четырёхугольники (если есть треугольники — всё делится через середины рёбер, без щелей)."""
    if any(len(f) != 4 for f, _ in polys):
        Vn, em, F, FU = list(V), {}, [], []

        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in em:
                em[k] = len(Vn)
                Vn.append((V[a] + V[b]) / 2)
            return em[k]
        for f, t in polys:
            n, uv = len(f), vt[t]
            Vn.append(V[f].mean(0))
            c, uc = len(Vn) - 1, uv.mean(0)
            for i in range(n):
                F.append([f[i], mid(f[i], f[(i + 1) % n]), c, mid(f[i - 1], f[i])])
                FU.append([uv[i], (uv[i] + uv[(i + 1) % n]) / 2, uc, (uv[i - 1] + uv[i]) / 2])
        V, F, FU = np.array(Vn), np.array(F), np.array(FU)
    else:
        F, FU = np.array([f for f, _ in polys]), vt[np.array([t for _, t in polys])]
    u, inv = np.unique(F, return_inverse=True)
    return V[u], inv.reshape(-1, 4), FU


def tris(F):
    return np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])


def lumps(V, N, seed, amp, size):
    """Мягкая неровность набивки: смещение вдоль нормали плавным 3D-шумом."""
    f = gaussian_filter(np.random.default_rng(seed).standard_normal((48, 48, 48)), 1.3, mode='wrap')
    f /= f.std()
    return V + N * (map_coordinates(f, (V / size * 3 + 24).T, order=3, mode='grid-wrap') * amp)[:, None]


v, vt, parts = load_obj(YORK)
COMP = {k: split(p, len(v)) for k, p in parts.items()}
body = []
m = Mesh()
for comp in COMP['York_Sofa01']:
    V, F, FU = to_quads(v, vt, comp)
    V, F, FU = catmull_clark(V, F, FU, 3 if len(F) < 700 else 2)
    V = lumps(V, vertex_normals(V, tris(F)), len(body), 0.0016, 0.16)
    body.append((V, tris(F)))
    m.add('boucle_york', quads_to_geo(V, F, FU, UVM))
for part, mat in (('York_Sofa00', 'boucle_york'), ('York_Sofa03', 'brass')):
    for comp in COMP[part]:
        m.add(mat, quads_to_geo(*to_quads(v, vt, comp), UVM))
m.save(OUT, 'V7_Sofa')

# подушки: 4 из 6, разного размера и ткани (номер — порядок в модели)
m = Mesh()
for idx, mat, sc, mv, ry in ((4, 'cushion_linen', 1.06, (0.0, 0.006, 0.0), 2), (2, 'cushion_rust', 0.84, (0.045, -0.018, 0.085), -9),
                             (5, 'cushion_graphite', 1.04, (-0.015, 0.006, 0.0), -3), (3, 'cushion_linen', 0.84, (0.0, -0.016, 0.085), 7)):
    V, F, FU = to_quads(v, vt, COMP['York_Sofa02'][idx])
    c = np.array([(V[:, 0].min() + V[:, 0].max()) / 2, V[:, 1].min(), (V[:, 2].min() + V[:, 2].max()) / 2])
    q = math.radians(ry)
    V = (V - c) * sc @ np.array([[math.cos(q), 0, math.sin(q)], [0, 1, 0], [-math.sin(q), 0, math.cos(q)]]).T + c + np.array(mv)
    m.add(mat, quads_to_geo(*catmull_clark(V, F, FU, 1), UVM * sc))
m.save(OUT, 'V7_Cushions')


def drape():
    """Плед на правом подлокотнике: ткань падает и облегает диван (связи между узлами + поле расстояний до дивана)."""
    h, lo = 0.01, np.array([0.45, 0.0, -0.55])
    nx, ny, nz = ((np.array([1.45, 0.95, 0.75]) - lo) / h).round().astype(int)
    top = np.full((nx, nz), -1.0)
    for V, T in body:
        for w in ((1, 0, 0), (0, 1, 0), (0, 0, 1), (1 / 3, 1 / 3, 1 / 3), (0.5, 0.5, 0), (0, 0.5, 0.5), (0.5, 0, 0.5)):
            p = (V[T] * np.array(w)[None, :, None]).sum(1)
            i, k = ((p[:, 0] - lo[0]) / h).astype(int), ((p[:, 2] - lo[2]) / h).astype(int)
            ok = (p[:, 0] >= lo[0]) & (i < nx) & (p[:, 2] >= lo[2]) & (k < nz)
            np.maximum.at(top, (i[ok], k[ok]), p[ok, 1])
    top = grey_closing(top, 3)
    solid = ((np.arange(ny) + 0.5) * h)[None, :, None] < top[:, None, :]
    sdf = gaussian_filter((distance_transform_edt(~solid) - distance_transform_edt(solid)) * h, 0.7)
    grad = np.stack(np.gradient(sdf, h), -1)

    def sample(p):
        q = ((p - lo) / h - 0.5).T
        return (map_coordinates(sdf, q, order=1, mode='nearest'),
                np.stack([map_coordinates(grad[..., c], q, order=1, mode='nearest') for c in range(3)], -1))

    LEN, WID, d = 1.22, 0.62, 0.0175
    na, nb = int(LEN / d) + 1, int(WID / d) + 1
    g = np.random.default_rng(5)
    a, b = np.meshgrid((np.arange(na) - (na - 1) / 2) * d, (np.arange(nb) - (nb - 1) / 2) * d, indexing='ij')
    ang = math.radians(7)
    # плед собран складками по ширине: полотно 0.62 м брошено на полосу ~0.42 м
    fold = np.sin(b / WID * 2 * math.pi * 3.5 + 0.9 * np.sin(a * 3.1) + 0.6) * 0.034
    sq = 0.66 + 0.10 * np.sin(a * 2.3 + 1)
    P = np.stack([0.875 + a * math.cos(ang) - b * sq * math.sin(ang), 0.82 + fold + gaussian_filter(g.standard_normal(a.shape), 3) * 0.06,
                  0.14 + a * math.sin(ang) + b * sq * math.cos(ang)], -1).reshape(-1, 3)
    Q = P.copy()
    pairs, cnt = [], np.zeros(na * nb)
    ii, jj = np.mgrid[0:na, 0:nb]
    for di, dj, kf in ((1, 0, 1.0), (0, 1, 1.0), (1, 1, 0.6), (1, -1, 0.6), (2, 0, 0.18), (0, 2, 0.18)):
        ok = (ii + di < na) & (jj + dj >= 0) & (jj + dj < nb)
        A, B = (ii * nb + jj)[ok], ((ii + di) * nb + jj + dj)[ok]
        pairs.append((A, B, d * math.hypot(di, dj), kf))
        cnt += np.bincount(A, minlength=na * nb) + np.bincount(B, minlength=na * nb)
    thick = 0.009
    for _ in range(420):
        vel = (P - Q) * 0.965
        Q = P.copy()
        P = P + vel + np.array([0, -9.81 / 90 ** 2, 0])
        for _ in range(14):
            acc = np.zeros_like(P)
            for A, B, rest, kf in pairs:
                dl = P[B] - P[A]
                ln = np.maximum(np.linalg.norm(dl, axis=1, keepdims=True), 1e-9)
                c = dl * (ln - rest) / ln * 0.5 * kf
                for k in range(3):
                    acc[:, k] += np.bincount(A, c[:, k], len(P)) - np.bincount(B, c[:, k], len(P))
            P = P + acc / cnt[:, None] * 2.6
            s, n = sample(P)
            hit = s < thick
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
            P[hit] += (n * (thick - s)[:, None])[hit]
            P[:, 1] = np.maximum(P[:, 1], 0.012)
        hit = sample(P)[0] < thick + 0.002
        Q[hit] = P[hit] - (P[hit] - Q[hit]) * 0.02                          # трение о ткань дивана
    P = P.reshape(na, nb, 3)
    P = np.stack([zoom(P[..., c], 4, order=3, mode='nearest') for c in range(3)], -1)
    r, c = P.shape[:2]
    V, T = P.reshape(-1, 3), grid_tris(r, c)
    N = vertex_normals(V, T)
    if N[:, 1].mean() < 0:
        T, N = T[:, [0, 2, 1]], -N
    ua, ub = np.meshgrid(np.linspace(0, LEN, r), np.linspace(0, WID, c), indexing='ij')
    U = np.stack([ub.ravel(), ua.ravel()], 1)
    ed = np.minimum(np.minimum(ua, LEN - ua), np.minimum(ub, WID - ub)).ravel()
    th = 0.0042 * np.sqrt(np.clip(1 - (1 - np.clip(ed / 0.006, 0, 1)) ** 2, 0.0, 1))[:, None]      # толщина, к краю сходит на нет
    out = []
    for sg, t in ((1, T), (-1, T[:, [0, 2, 1]])):
        W = V + sg * N * th
        out.append((W, vertex_normals(W, t), U, t))
    for row, inn in ((0, 5), (r - 1, r - 6)):                               # бахрома по коротким краям
        dirv = P[row] - P[inn]
        dirv /= np.linalg.norm(dirv, axis=1, keepdims=True)
        for j in range(1, c - 1, 2):
            dv = dirv[j] * 0.6 + np.array([0, -0.75, 0]) + g.normal(0, 0.14, 3)
            dv /= np.linalg.norm(dv)
            out.append(tube([P[row, j] + dv * 0.042 * q for q in np.linspace(0, 1, 5)], 0.0012, 6))
    return out


if '--no-throw' not in sys.argv:
    m = Mesh()
    for geo in drape():
        m.add('throw', geo)
    m.save(OUT, 'V7_Throw')
