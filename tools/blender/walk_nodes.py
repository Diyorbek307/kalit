# -*- coding: utf-8 -*-
"""Где ставить точки съёмки: жадно, чтобы любая доступная клетка была не дальше R от точки. python walk_nodes.py карта.json R out.json [sx,sz]"""
import sys, json, math, numpy as np
from collections import deque
M = json.load(open(sys.argv[1])); R = float(sys.argv[2]); s = M['step']; g = np.array([[c == '0' for c in r] for r in M['rows']])
lab = np.zeros(g.shape, int); n = 0; best = (0, 0)                    # самая большая связная область
for st in zip(*np.nonzero(g)):
    if lab[st]: continue
    n += 1; q = deque([st]); lab[st] = n; c = 0
    while q:
        j, i = q.popleft(); c += 1
        for a, b in ((j + 1, i), (j - 1, i), (j, i + 1), (j, i - 1)):
            if 0 <= a < g.shape[0] and 0 <= b < g.shape[1] and g[a, b] and not lab[a, b]: lab[a, b] = n; q.append((a, b))
    best = max(best, (c, n))
ok = lab == best[1]; M['rows'] = [''.join('0' if v else '1' for v in r) for r in ok]; json.dump(M, open(sys.argv[1], 'w'))
J, I = np.nonzero(ok); P = np.stack([M['x0'] + (I + .5) * s, M['z0'] + (J + .5) * s], 1)
if M.get('solid'):                                                  # квартира со стенами: расстояние считаем по дороге, а не сквозь стену
    import heapq
    ix = -np.ones(ok.shape, int); ix[J, I] = np.arange(len(P)); NB = [(a, b, math.hypot(a, b) * s) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b]
    def way(src):
        d = np.full(len(P), 1e9); w = np.zeros(len(P), int); h = []
        for t, k in enumerate(src): d[k] = 0; w[k] = t; h.append((0, k))
        while h:
            e, k = heapq.heappop(h)
            if e > d[k]: continue
            for a, b, c in NB:
                y, x = J[k] + a, I[k] + b
                if 0 <= y < ok.shape[0] and 0 <= x < ok.shape[1] and ok[y, x] and e + c < d[ix[y, x]] - 1e-9: q = ix[y, x]; d[q] = e + c; w[q] = w[k]; heapq.heappush(h, (e + c, q))
        return d, w
    C = [int(np.argmin(((P - P.mean(0)) ** 2).sum(1)))]; d, w = way(C)
    while d.max() > R: C.append(int(d.argmax())); d = np.minimum(d, way([C[-1]])[0])
    for _ in range(4): w = way(C)[1]; C = [int(np.nonzero(w == t)[0][np.argmin(((P[w == t] - P[w == t].mean(0)) ** 2).sum(1))]) for t in range(len(C)) if (w == t).any()]
    N = [P[k] for k in C]; print('дальше всего от точки %.2f м' % way(C)[0].max())
else:
    N = [P[np.argmin(((P - P.mean(0)) ** 2).sum(1))]]; d = np.hypot(*(P - N[0]).T)
    while d.max() > R:
        N.append(P[d.argmax()]); d = np.minimum(d, np.hypot(*(P - N[-1]).T))
    for _ in range(6):                                                    # сдвигаем каждую точку в середину своего участка
        k = np.argmin(((P[:, None] - np.array(N)[None]) ** 2).sum(-1), 1); N = [P[k == t][np.argmin(((P[k == t] - P[k == t].mean(0)) ** 2).sum(1))] for t in range(len(N)) if (k == t).any()]
json.dump([[round(float(x), 3), round(float(z), 3), 1.6] for x, z in N], open(sys.argv[3], 'w')); print(len(N), 'точек, площадь %.1f кв.м, связных областей %d' % (best[0] * s * s, n))
