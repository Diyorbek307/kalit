# -*- coding: utf-8 -*-
"""python walk_plants_bake.py <plants.npz> <папка прогулки> <mesh.bin с листвой в хвосте>: красит каждый куст по панорамам, где он виден, пишет plants.bin.gz
и убирает оболочки этих кустов из формы (mesh.bin и mesh.bin.gz в папке прогулки)."""
import sys, json, gzip, os, struct, numpy as np, cv2
from scipy.spatial import cKDTree
d, D, mesh = np.load(sys.argv[1]), sys.argv[2], sys.argv[3]; nodes = json.load(open(f'{D}/scene.json', encoding='utf-8'))['nodes']; LIM = 34
P = []                                                           # кусты: вид, матрица в осях прогулки, вершины в мире
A = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1]], np.float64)
for k in 'ghl':
    for m in d[k + '_m']:
        m = A @ m
        if abs(m[0, 3]) < LIM: P.append((k, m, d[k + '_v'] @ m[:3, :3].T + m[:3, 3]))
acc = [np.zeros((len(p[2]), 4)) for p in P]
for n in nodes:
    c = np.array([n['x'], n['h'], n['z']]); who = [i for i, p in enumerate(P) if np.hypot(*(p[1][[0, 2], 3] - c[[0, 2]])) < 11]
    if not who: continue
    im = (cv2.imread(f'{D}/{n["i"]:02d}.webp')[..., ::-1] / 255.) ** 2.2; z = cv2.imread(f'{D}/{n["i"]:02d}_d.png', -1); z = z[..., 2].astype(np.float32) * 256 + z[..., 1]; H, W = z.shape; h, w = im.shape[:2]
    for i in who:
        r = P[i][2] - c; l = np.linalg.norm(r, axis=1); r = r / l[:, None]; u = np.arctan2(r[:, 0], -r[:, 2]) / 2 / np.pi + .5; v = .5 - np.arcsin(r[:, 1]) / np.pi
        m = .25 / np.maximum(z[np.clip((v * H).astype(int), 0, H - 1), (u * W).astype(int) % W] / 65535, .25 / 60); ok = np.abs(l - m) < .02 + .008 * l
        col = im[np.clip((v * h).astype(int), 0, h - 1), (u * w).astype(int) % w]; k = ok / l ** 2; acc[i][:, :3] += col * k[:, None]; acc[i][:, 3] += k
buf, head, C, T = [], dict(kinds={}, items=[]), 0, 0
def put(x):
    global C; b = x.tobytes(); b += b'\0' * (-len(b) % 4); o = C; buf.append(b); C += len(b); return o
for k in 'ghl': head['kinds'][k] = dict(n=len(d[k + '_v']), ni=int(d[k + '_i'].size), v=put(d[k + '_v'].astype('<f4')), i=put(d[k + '_i'].astype('<u4').ravel()))
drop, share = [], []
pool = {}
for i, (k, m, w) in enumerate(P):                                # цвет соседних кустов того же вида — запас для тех, кого почти не видно
    s = acc[i][:, 3] > 0; share.append(s.mean())
    if s.mean() > .25: pool.setdefault(k, []).append(i)
for i, (k, m, w) in enumerate(P):
    if share[i] < .06:
        j = min(pool[k], key=lambda q: np.hypot(*(P[q][1][[0, 2], 3] - m[[0, 2], 3]))); q = acc[j]
    else: q = acc[i]
    s = q[:, 3] > 0; c = np.zeros((len(q), 3)); c[s] = q[s, :3] / q[s, 3:]; pt = d[k + '_p']; lv = d[k + '_v']
    for j in np.unique(pt):                                      # не видно с точек съёмки — цвет ближайших видимых вершин той же части
        a, b = (pt == j) & s, (pt == j) & ~s; a = a if a.sum() > 40 else s
        if b.any(): e, ix = cKDTree(lv[a]).query(lv[b], 4); c[b] = c[a][ix].mean(1)
    c8 = np.full((len(q), 4), 255, np.uint8); c8[:, :3] = np.clip(c ** (1 / 2.2) * 255 + .5, 0, 255); head['items'].append(dict(k=k, m=[round(float(x), 5) for x in m.T.ravel()], c=put(c8)))
h = json.dumps(head).encode(); h += b' ' * (-len(h) % 4); gzip.open(f'{D}/plants.bin.gz', 'wb', 9).write(b'PLNT' + struct.pack('<I', len(h)) + h + b''.join(buf))
print('кустов', len(P), 'видимых вершин', np.round(share, 2).tolist(), 'МБ', round(os.path.getsize(f'{D}/plants.bin.gz') / 1e6, 1))
# ---- оболочки этих кустов больше не нужны
b = open(mesh, 'rb').read(); nv, ni = struct.unpack_from('<II', b, 4); st, x0, y0, z0 = struct.unpack_from('<4f', b, 12); o = 28; V = np.frombuffer(b, '<u2', nv * 3, o).reshape(-1, 3); o += nv * 6; o += -o % 4; I = np.frombuffer(b, '<u4', ni, o); e = o + ni * 4
assert b[e:e + 4] == b'LEAF'; nl, = struct.unpack_from('<I', b, e + 4); L = I[ni - nl:].reshape(-1, 3); X = V * st + [x0, y0, z0]
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
g = coo_matrix((np.ones(nl // 3 * 2), (L[:, [0, 1]].ravel(), L[:, [1, 2]].ravel())), shape=(nv, nv)); _, lab = cc(g, directed=False); lt = lab[L[:, 0]]; low = X[L].max(1)[:, 1] < 2.4; kill = np.zeros(len(L), bool); boxes = [(w.min(0) - .15, w.max(0) + .15) for _, _, w in P]; nb = 0
for u in np.unique(lt[low]):
    s = lt == u; q = X[L[s]].reshape(-1, 3); lo, hi = q.min(0), q.max(0)
    if hi[1] > 2.4 or max(hi[[0, 2]] - lo[[0, 2]]) > 3: continue
    if any((lo >= p).all() and (hi <= r).all() for p, r in boxes): kill |= s; nb += 1
I2 = np.concatenate([I[:ni - nl], L[~kill].ravel()]).astype('<u4'); r = b[:8] + struct.pack('<I', len(I2)) + b[12:o] + I2.tobytes() + b'LEAF' + struct.pack('<I', int((~kill).sum()) * 3)
open(f'{D}/mesh.bin', 'wb').write(r); gzip.open(f'{D}/mesh.bin.gz', 'wb', 6).write(r); print('оболочек убрано', nb, 'треугольников', int(kill.sum()), 'осталось листвы', int((~kill).sum()))
