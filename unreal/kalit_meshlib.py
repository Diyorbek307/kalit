# Kalit: общие «кирпичики» для генераторов моделей (без Unreal): скруглённые бруски, тела вращения, трубки,
# сглаживание Кэтмулла–Кларка, запись glTF. Единицы — метры, Y вверх, лицом к +Z, UV в метрах.
import base64
import json
import math
import os
import numpy as np


def axis_coords(a, r, n):
    left = [-a + r * (1 - math.cos(i / n * math.pi / 2)) for i in range(n + 1)]
    right = [a - r * (1 - math.cos((n - i) / n * math.pi / 2)) for i in range(n + 1)]
    out = []
    for p in left + right:
        if not out or abs(p - out[-1]) > 1e-6:
            out.append(p)
    return np.array(out)


def orient(V, N, T):
    """Обход треугольников — против часовой стрелки относительно нормалей."""
    c = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    flip = (c * N[T].sum(1)).sum(1) < 0
    T = T.copy()
    T[flip] = T[flip][:, [0, 2, 1]]
    return T


def grid_tris(na, nb, base=0):
    i, j = np.mgrid[0:na - 1, 0:nb - 1]
    q = (base + i * nb + j).ravel()
    return np.concatenate([np.stack([q, q + nb, q + 1], 1), np.stack([q + 1, q + nb, q + nb + 1], 1)])


def rbox(w, h, d, r=0.002, cx=0.0, cy=0.0, cz=0.0, n=3, grain=None, uvo=(0.0, 0.0)):
    """Брусок с фаской-скруглением r. grain — ось волокон дерева ('x', 'y', 'z'): вдоль неё идёт V текстуры."""
    H = np.array([w, h, d]) / 2
    r = min(max(r, 0.0004), *(H - 1e-4))
    C = np.array([cx, cy, cz])
    ax = [axis_coords(a, r, n) for a in H]
    Vs, Ns, Us, Ts, off = [], [], [], [], 0
    for k, ia, ib in ((0, 2, 1), (1, 0, 2), (2, 0, 1)):
        for sg in (1, -1):
            a, b = np.meshgrid(ax[ia], ax[ib], indexing='ij')
            p = np.zeros((a.size, 3))
            p[:, k], p[:, ia], p[:, ib] = sg * H[k], a.ravel(), b.ravel()
            c = np.clip(p, -(H - r), H - r)
            nn = p - c
            nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)
            v = c + nn * r + C
            ga, gb = ia, ib
            if grain is not None:
                g = 'xyz'.index(grain)
                if ia == g:
                    ga, gb = ib, ia
            Vs.append(v)
            Ns.append(nn)
            Us.append(np.stack([v[:, ga] + uvo[0], -v[:, gb] + uvo[1]], 1))
            Ts.append(grid_tris(len(ax[ia]), len(ax[ib]), off))
            off += len(v)
    V, N, U, T = map(np.concatenate, (Vs, Ns, Us, Ts))
    return V, N, U, orient(V, N, T)


def lathe(profile, seg=64, cx=0.0, cy=0.0, cz=0.0, uvk=0.05):
    P = np.array(profile, float)
    d = np.gradient(P, axis=0)
    pn = np.stack([d[:, 1], -d[:, 0]], 1)
    pn /= np.maximum(np.linalg.norm(pn, axis=1, keepdims=True), 1e-9)
    th = np.linspace(0, 2 * math.pi, seg + 1)
    c, s = np.cos(th)[:, None], np.sin(th)[:, None]
    V = np.stack([cx + P[:, 0] * c, np.broadcast_to(cy + P[:, 1], (seg + 1, len(P))), cz + P[:, 0] * s], -1).reshape(-1, 3)
    N = np.stack([pn[:, 0] * c, np.broadcast_to(pn[:, 1], (seg + 1, len(P))), pn[:, 0] * s], -1).reshape(-1, 3)
    arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    U = np.stack(np.broadcast_arrays(th[:, None] * uvk, -arc[None]), -1).reshape(-1, 2)
    return V, N, U, orient(V, N, grid_tris(seg + 1, len(P)))


def smooth_profile(pts, n=8):
    """Плавный профиль через опорные точки (Катмулл–Ром) — керамика без гранёных переломов."""
    p = np.array(pts, float)
    q = np.vstack([p[0], p, p[-1]])
    out = []
    for i in range(1, len(q) - 2):
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        a, b, c, d = q[i - 1], q[i], q[i + 1], q[i + 2]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out = np.vstack(out + [p[-1:]])
    out[:, 0] = np.maximum(out[:, 0], 0)
    return out


def tube(path, r, seg=20):
    """Круглая трубка вдоль ломаной/кривой path (смеситель, ручки, тросы)."""
    P = np.array(path, float)
    t = np.gradient(P, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    u = np.cross(t[0], [0.0, 0, 1.0] if abs(t[0][2]) < 0.9 else [1.0, 0, 0])
    u /= np.linalg.norm(u)
    Vs, Ns = [], []
    th = np.linspace(0, 2 * math.pi, seg + 1)
    for k in range(len(P)):
        u = u - t[k] * (u @ t[k])
        u /= np.linalg.norm(u)
        w = np.cross(t[k], u)
        n = np.cos(th)[:, None] * u + np.sin(th)[:, None] * w
        Vs.append(P[k] + n * r)
        Ns.append(n)
    V, N = np.concatenate(Vs), np.concatenate(Ns)
    arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    U = np.stack([np.tile(th * r, len(P)), np.repeat(arc, seg + 1)], 1)
    T = [orient(V, N, grid_tris(len(P), seg + 1))]
    for k, sg in ((0, -1), (len(P) - 1, 1)):                                    # крышки торцов
        b = len(V)
        ring = V[k * (seg + 1):(k + 1) * (seg + 1)]
        V = np.vstack([V, ring, P[k:k + 1]])
        N = np.vstack([N, np.repeat((sg * t[k])[None], seg + 2, 0)])
        U = np.vstack([U, np.zeros((seg + 2, 2))])
        T.append(orient(V, N, np.array([[b + i, b + i + 1, b + seg + 1] for i in range(seg)])))
    return V, N, U, np.concatenate(T)


def xform(geo, rx=0.0, ry=0.0, rz=0.0, t=(0, 0, 0), s=1.0):
    V, N, U, T = geo
    a, b, c = (math.radians(q) for q in (rx, ry, rz))
    X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    R = Y @ X @ Z
    return (V * s) @ R.T + np.array(t), N @ R.T, U, T


def vertex_normals(V, T):
    c = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    N = np.stack([np.bincount(T.ravel(), np.repeat(c[:, k], 3), len(V)) for k in range(3)], 1)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)


def catmull_clark(V, F, FU, levels=2):
    """Сглаживание: V — точки, F — четырёхугольники (n×4, треугольник = повтор последней точки разбит заранее),
    FU — UV по углам (n×4×2). Возвращает V, F, FU."""
    for _ in range(levels):
        nv, nf = len(V), len(F)
        fp = V[F].mean(1)
        e = np.stack([F, np.roll(F, -1, 1)], -1).reshape(-1, 2)
        es = np.sort(e, 1)
        uq, inv, cnt = np.unique(es, axis=0, return_inverse=True, return_counts=True)
        inv = inv.ravel()
        fsum = np.stack([np.bincount(inv, np.repeat(fp[:, k], 4), len(uq)) for k in range(3)], 1)
        mid = V[uq].mean(1)
        bnd = cnt != 2
        ep = np.where(bnd[:, None], mid, (V[uq].sum(1) + fsum) / 4)
        val = np.maximum(np.bincount(F.ravel(), minlength=nv), 1)
        Q = np.stack([np.bincount(F.ravel(), np.repeat(fp[:, k], 4), nv) for k in range(3)], 1) / val[:, None]
        ve = np.bincount(uq.ravel(), minlength=nv)
        R = np.stack([np.bincount(uq.ravel(), np.repeat(mid[:, k], 2), nv) for k in range(3)], 1) / np.maximum(ve, 1)[:, None]
        n = val[:, None]
        nvp = (Q + 2 * R + (n - 3) * V) / n
        bv = uq[bnd]
        if len(bv):                                                              # край полотна
            c = np.bincount(bv.ravel(), minlength=nv)
            S = np.stack([np.bincount(bv.ravel(), np.repeat(mid[bnd][:, k], 2), nv) for k in range(3)], 1)
            on = c > 0
            nvp[on] = (S[on] / c[on][:, None] + V[on]) / 2
        ei = nv + nf + inv.reshape(-1, 4)
        fi = nv + np.arange(nf)
        um = (FU + np.roll(FU, -1, 1)) / 2
        uc = FU.mean(1)
        nF, nU = [], []
        for k in range(4):
            nF.append(np.stack([F[:, k], ei[:, k], fi, ei[:, k - 1]], 1))
            nU.append(np.stack([FU[:, k], um[:, k], uc, um[:, k - 1]], 1))
        V, F, FU = np.vstack([nvp, fp, ep]), np.concatenate(nF), np.concatenate(nU)
    return V, F, FU


def quads_to_geo(V, F, FU, uv_scale=1.0):
    T = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])
    good = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])
    N = vertex_normals(V, T[good])
    key = np.concatenate([F.reshape(-1, 1).astype(np.float64), np.round(FU.reshape(-1, 2), 6)], 1)
    uq, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.reshape(-1, 4)
    vi = uq[:, 0].astype(int)
    T = np.concatenate([inv[:, [0, 1, 2]], inv[:, [0, 2, 3]]])[good]
    return V[vi], N[vi], uq[:, 1:] * uv_scale, T


class Mesh:
    def __init__(self):
        self.parts = {}

    def add(self, mat, geo):
        self.parts.setdefault(mat, []).append(geo)
        return self

    def merged(self):
        out = {}
        for mat, gs in self.parts.items():
            off, T = 0, []
            for g in gs:
                T.append(g[3] + off)
                off += len(g[0])
            out[mat] = tuple(np.concatenate([g[k] for g in gs]) for k in range(3)) + (np.concatenate(T),)
        return out

    def save(self, folder, name):
        buf, views, accs, prims, mats = bytearray(), [], [], [], []

        def acc(arr, ct, ty, target, **kw):
            while len(buf) % 4:
                buf.append(0)
            b = arr.tobytes()
            views.append({'buffer': 0, 'byteOffset': len(buf), 'byteLength': len(b), 'target': target})
            buf.extend(b)
            accs.append(dict({'bufferView': len(views) - 1, 'componentType': ct, 'count': len(arr) if ty != 'SCALAR' else arr.size, 'type': ty}, **kw))
            return len(accs) - 1

        tris, lo, hi = 0, np.full(3, 9e9), np.full(3, -9e9)
        for i, (mat, (V, N, U, T)) in enumerate(self.merged().items()):
            assert np.isfinite(V).all() and np.isfinite(N).all() and np.isfinite(U).all(), (name, mat)
            assert T.min() >= 0 and T.max() < len(V), (name, mat)
            V32 = V.astype('<f4')
            mats.append({'name': mat, 'doubleSided': mat in ('linen_curtain', 'sheer'),
                         'pbrMetallicRoughness': {'baseColorFactor': [0.8, 0.8, 0.8, 1], 'metallicFactor': 0, 'roughnessFactor': 0.8}})
            at = {'POSITION': acc(V32, 5126, 'VEC3', 34962, min=V32.min(0).tolist(), max=V32.max(0).tolist()),
                  'NORMAL': acc(N.astype('<f4'), 5126, 'VEC3', 34962), 'TEXCOORD_0': acc(U.astype('<f4'), 5126, 'VEC2', 34962)}
            prims.append({'attributes': at, 'indices': acc(T.astype('<u4').ravel(), 5125, 'SCALAR', 34963), 'material': i})
            tris += len(T)
            lo, hi = np.minimum(lo, V.min(0)), np.maximum(hi, V.max(0))
        g = {'asset': {'version': '2.0', 'generator': 'kalit_meshlib'}, 'scene': 0, 'scenes': [{'nodes': [0]}],
             'nodes': [{'name': name, 'mesh': 0}], 'meshes': [{'name': name, 'primitives': prims}], 'materials': mats,
             'accessors': accs, 'bufferViews': views,
             'buffers': [{'byteLength': len(buf), 'uri': 'data:application/octet-stream;base64,' + base64.b64encode(bytes(buf)).decode()}]}
        with open(os.path.join(folder, name + '.gltf'), 'w', encoding='utf-8') as f:
            json.dump(g, f)
        print('%-20s %8d tris  %s … %s  %s' % (name, tris, lo.round(2), hi.round(2), ' '.join(self.parts)))
