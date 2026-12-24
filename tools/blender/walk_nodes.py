# -*- coding: utf-8 -*-
"""Где ставить точки съёмки: жадно, чтобы любая доступная клетка была не дальше R от точки. python walk_nodes.py карта.json R out.json [sx,sz]"""
import sys, json, numpy as np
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
J, I = np.nonzero(ok); P = np.stack([M['x0'] + (I + .5) * s, M['z0'] + (J + .5) * s], 1); N = [P[np.argmin(((P - P.mean(0)) ** 2).sum(1))]]; d = np.hypot(*(P - N[0]).T)
while d.max() > R:
    N.append(P[d.argmax()]); d = np.minimum(d, np.hypot(*(P - N[-1]).T))
for _ in range(6):                                                    # сдвигаем каждую точку в середину своего участка
    k = np.argmin(((P[:, None] - np.array(N)[None]) ** 2).sum(-1), 1); N = [P[k == t][np.argmin(((P[k == t] - P[k == t].mean(0)) ** 2).sum(1))] for t in range(len(N)) if (k == t).any()]
json.dump([[round(float(x), 3), round(float(z), 3), 1.6] for x, z in N], open(sys.argv[3], 'w')); print(len(N), 'точек, площадь %.1f кв.м, связных областей %d' % (best[0] * s * s, n))
