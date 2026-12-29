# -*- coding: utf-8 -*-
"""Карта и точки съёмки улицы с магазинами. python walk_shops.py старая_улица.json новая_улица.json внутри.json старые_точки.json карта.json точки.json [R=1.35]
Улица: свободно там, где свободно и раньше, и теперь. Внутри: отдельная карта (порог в полу не мешает). Перегородки и витрины — стены: снимок из-за стены почти не берём."""
import sys, json, math, numpy as np
from collections import deque
old, new, ins, nd = (json.load(open(p)) for p in sys.argv[1:5]); R = float(sys.argv[7]) if len(sys.argv) > 7 else 1.35; s = old['step']
G = lambda M: np.array([[c == '0' for c in r] for r in M['rows']])
g = G(ins).copy(); k = round((old['z0'] - ins['z0']) / s); assert ins['nx'] == old['nx'] and abs(ins['x0'] - old['x0']) < 1e-6 and k > 0, (k, ins['nx'], old['nx'])
o, n = G(old), G(new); g = g[:k]; g = np.concatenate([g, o & n]); nz, nx = g.shape; x0, z0 = ins['x0'], ins['z0']; X = x0 + (np.arange(nx) + .5) * s; Z = z0 + (np.arange(nz) + .5) * s
DOORS = [-9.9, -3.3, 0, 3.3, 9.9]
fr = (Z < -5.9) & (Z > -6.9)                                          # фасад: проход только в двери
for j in np.nonzero(fr)[0]:
    for i in range(nx):
        d = min(abs(X[i] - c) for c in DOORS)
        if Z[j] < -6.2: g[j, i] = d < .62 if Z[j] > -6.75 else g[j, i] and d < .62
        elif d < .62: g[j, i] = True
g[np.ix_(Z < -9.95, (X > -8.25) & (X < -1.65))] = False              # за стойку кофейни посетителей не пускаем
lab = np.zeros(g.shape, int); m = 0; best = (0, 0)
for st in zip(*np.nonzero(g)):
    if lab[st]: continue
    m += 1; q = deque([st]); lab[st] = m; c = 0
    while q:
        j, i = q.popleft(); c += 1
        for a, b in ((j + 1, i), (j - 1, i), (j, i + 1), (j, i - 1)):
            if 0 <= a < nz and 0 <= b < nx and g[a, b] and not lab[a, b]: lab[a, b] = m; q.append((a, b))
    best = max(best, (c, m))
g = lab == best[1]; XB = [-12.1, -8.25, -1.65, 1.65, 4.95, 12.1]; N = [list(q) for q in nd]; print('улица: точек', len(N))
for a, b in zip(XB, XB[1:]):
    P = np.array([(X[i], Z[j]) for j, i in zip(*np.nonzero(g)) if a < X[i] < b and Z[j] < -6.2])
    if not len(P): print('НЕТ ПРОХОДА', a, b); continue
    c = [np.array([min(DOORS, key=lambda q: abs(q - (a + b) / 2) if a < q < b else 99), -7.2])]; c[0] = P[np.argmin(((P - c[0]) ** 2).sum(1))]; d = np.hypot(*(P - c[0]).T)
    while d.max() > R: c.append(P[d.argmax()]); d = np.minimum(d, np.hypot(*(P - c[-1]).T))
    for _ in range(6): w = np.argmin(((P[:, None] - np.array(c)[None]) ** 2).sum(-1), 1); c = [P[w == t][np.argmin(((P[w == t] - P[w == t].mean(0)) ** 2).sum(1))] for t in range(len(c)) if (w == t).any()]
    print('магазин %.2f…%.2f: %.1f м², точек %d' % (a, b, len(P) * s * s, len(c))); N += [[round(float(q[0]), 3), round(float(q[1]), 3), 1.6] for q in c]
walls = [[x - .06, x + .06, -12.3, -6.4] for x in XB[1:-1]]; e = [-12.6] + [v for c in DOORS for v in (c - .95, c + .95)] + [12.6]; walls += [[e[i], e[i + 1], -6.62, -6.42] for i in range(0, len(e), 2)]
json.dump(dict(x0=x0, z0=z0, step=s, nx=nx, nz=nz, rows=[''.join('0' if v else '1' for v in r) for r in g], walls=[[round(v, 3) for v in w] for w in walls]), open(sys.argv[5], 'w')); json.dump(N, open(sys.argv[6], 'w'))
print('всего точек', len(N), 'площадь %.1f м²' % (g.sum() * s * s)); T = {(int((q[1] - z0) / s) // 2, int((q[0] - x0) / s) // 2) for q in N}
for j in range(0, nz, 2): print(''.join('*' if (j // 2, i // 2) in T else ' ' if g[j, i] else '#' for i in range(0, nx, 2)))
