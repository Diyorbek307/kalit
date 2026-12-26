# -*- coding: utf-8 -*-
"""Планировка Kalit около 143 м²: чертёж, площади и проверка проходов. python design/plan143/plan.py → plan.json, plan.svg
Метры; x вправо вдоль главного фасада, y вниз. Наружные стены слева и снизу, сверху общий коридор, справа сосед. Шаг фасада 3,3 м."""
import json, os, numpy as np
from collections import deque
HERE = os.path.dirname(os.path.abspath(__file__)); W, D, B = 16.5, 9.9, 3.3
R = [  # ключ, имя, прямоугольники x0,x1,y0,y1, где подпись
 ('liv', 'Гостиная-столовая', [(.35, 6.54, 3.36, 9.55)], (4.45, 5.55)), ('kit', 'Кухня', [(6.54, 9.84, 2.22, 4.78)], (8.10, 3.50)),
 ('mas', 'Спальня хозяев', [(9.96, 16.30, 5.96, 9.55), (11.22, 13.90, 4.98, 5.96)], (12.30, 6.75)), ('gar', 'Гардеробная', [(14.02, 16.30, 3.20, 5.84)], (15.16, 4.50)), ('ens', 'Ванная хозяев', [(14.02, 16.30, .20, 3.08)], (15.42, 1.55)),
 ('bd2', 'Спальня 2', [(6.66, 9.84, 4.90, 9.55)], (8.95, 8.20)), ('bd3', 'Спальня 3', [(.35, 4.95, .20, 3.24)], (2.60, 2.78)),
 ('bth', 'Ванная', [(11.22, 13.90, 2.22, 4.86)], (12.25, 3.40)), ('wc', 'Санузел, стирка', [(11.22, 13.90, .20, 2.10)], (12.92, 1.75)),
 ('hal', 'Прихожая и холл', [(5.07, 11.10, .20, 2.10), (5.07, 6.54, 2.10, 3.36), (9.96, 11.10, 2.10, 5.84)], (9.55, 1.15))]
DOORS = [  # что с чем, прямоугольник в стене, петля (x,y), куда смотрит открытое полотно
 ('вход', 7.90, 8.90, .0, .20, (7.90, .20), (0, 1)), ('bd3', 4.95, 5.07, 2.33, 3.13, (4.95, 3.13), (-1, 0)), ('bd2', 9.84, 9.96, 4.98, 5.73, (9.84, 4.98), (-1, 0)), ('mas', 10.13, 10.93, 5.84, 5.96, (10.13, 5.96), (0, 1)),
 ('gar', 14.76, 15.56, 5.84, 5.96, None, None), ('ens', 14.76, 15.56, 3.08, 3.20, (15.56, 3.08), (0, -1)), ('bth', 11.10, 11.22, 3.95, 4.70, (11.22, 4.70), (1, 0)), ('wc', 11.10, 11.22, 1.22, 1.97, (11.22, 1.97), (1, 0))]
WIN = [('S', i * B + .42, (i + 1) * B - .42) for i in range(5)] + [('W', i * B + .42, (i + 1) * B - .42) for i in range(3)]
F = [  # мебель: вид, x0,x1,y0,y1, сторона спинки/изголовья
 ('rug', 2.55, 5.55, 6.15, 8.95, ''), ('sofa', 1.45, 2.45, 6.10, 9.15, 'W'), ('sofa', 2.45, 4.05, 8.15, 9.15, 'S'), ('low', 3.15, 4.25, 6.75, 7.60, ''), ('fire', 6.14, 6.54, 6.10, 9.10, ''), ('arm', 4.55, 5.35, 6.0, 6.8, ''),
 ('table', 1.00, 3.20, 3.98, 4.93, ''), *[('chair', x, x + .46, y, y + .46, '') for x in (1.12, 1.87, 2.62) for y in (3.50, 4.95)],
 ('cab', 6.90, 9.84, 2.22, 2.82, ''), ('cab', 9.24, 9.84, 2.82, 4.78, ''), ('cab', 7.30, 9.24, 4.18, 4.78, ''), ('hob', 7.75, 8.35, 2.28, 2.76, ''), ('sink', 7.80, 8.50, 4.28, 4.68, ''), ('stool', 6.92, 7.27, 4.28, 4.63, ''),
 ('bed', 14.20, 16.30, 6.85, 8.65, 'E'), ('side', 15.80, 16.30, 6.30, 6.80, ''), ('side', 15.80, 16.30, 8.70, 9.20, ''), ('low', 13.68, 14.12, 7.05, 8.45, ''), ('low', 9.96, 10.32, 7.00, 8.90, ''), ('arm', 11.70, 12.55, 8.45, 9.30, ''), ('ward', 11.22, 13.90, 4.98, 5.60, ''),
 ('ward', 14.02, 14.62, 3.30, 5.74, ''), ('ward', 15.70, 16.30, 3.30, 5.74, ''),
 ('shower', 14.02, 15.32, .20, 1.15, ''), ('wc', 15.62, 16.30, .42, .82, 'E'), ('van', 14.02, 14.54, 1.45, 2.90, ''),
 ('bed', 6.66, 8.72, 6.15, 7.75, 'W'), ('side', 6.66, 7.06, 5.68, 6.10, ''), ('side', 6.66, 7.06, 7.80, 8.22, ''), ('ward', 6.66, 8.95, 4.90, 5.50, ''), ('desk', 7.10, 8.60, 8.98, 9.52, ''),
 ('bed', 1.75, 3.15, .20, 2.28, 'N'), ('side', 1.30, 1.70, .20, .60, ''), ('desk', .38, .95, .75, 2.15, ''), ('ward', 3.65, 4.95, .20, .80, ''),
 ('tub', 13.10, 13.90, 2.90, 4.70, ''), ('van', 11.50, 13.00, 2.22, 2.72, ''), ('wc', 12.10, 12.50, 4.18, 4.86, 'S'),
 ('wash', 13.24, 13.90, .20, .84, ''), ('wash', 13.24, 13.90, .88, 1.52, ''), ('wc', 12.35, 12.75, .20, .88, 'N'), ('van', 11.35, 12.05, .20, .62, ''),
 ('ward', 5.07, 7.50, .20, .80, ''), ('low', 7.55, 9.05, 1.80, 2.10, '')]

area = {k: sum((x1 - x0) * (y1 - y0) for x0, x1, y0, y1 in q) for k, _, q, _ in R}; total = sum(area.values())

# ---- проверка на сетке 2 см
S = 50; H_ = lambda v: int(round(v * S)); G = np.zeros((H_(D), H_(W)), np.int16)
for i, (k, _, q, _) in enumerate(R):
    for x0, x1, y0, y1 in q:
        c = G[H_(y0):H_(y1), H_(x0):H_(x1)]; bad = set(np.unique(c)) - {0, i + 1}; assert not bad, ('комнаты налезают', k, bad); c[:] = i + 1
free = G > 0
for d in DOORS: free[H_(d[3]):H_(d[4]), H_(d[1]):H_(d[2])] = True
for x0, x1, y0, y1 in [f[1:5] for f in F if f[0] != 'rug']:
    assert (G[H_(y0) + 1:H_(y1) - 1, H_(x0) + 1:H_(x1) - 1] > 0).all(), ('мебель в стене', x0, y0)
    free[H_(y0):H_(y1), H_(x0):H_(x1)] = False
bodies = [f for f in F if f[0] not in ('rug', 'hob', 'sink', 'shower')]
for i, f in enumerate(bodies):
    for g in bodies[i + 1:]:
        assert min(f[2], g[2]) - max(f[1], g[1]) < .005 or min(f[4], g[4]) - max(f[3], g[3]) < .005, ('мебель пересекается', f, g)
for n, x0, x1, y0, y1, hp, dr in DOORS:                                       # открытая дверь не бьётся о мебель
    if not hp: continue
    w = max(x1 - x0, y1 - y0); hx, hy = hp
    if x1 - x0 > y1 - y0: s = 1 if hx <= x0 + .01 else -1; bx = sorted((hx, hx + s * w)) + sorted((hy, hy + dr[1] * w))
    else: s = 1 if hy <= y0 + .01 else -1; bx = sorted((hx, hx + dr[0] * w)) + sorted((hy, hy + s * w))
    for f in bodies:
        ax, ay = max(bx[0], f[1]), max(bx[2], f[3]); ex, ey = min(bx[1], f[2]), min(bx[3], f[4])
        if ex - ax > .01 and ey - ay > .01:
            near = np.hypot(np.clip(hx, ax, ex) - hx, np.clip(hy, ay, ey) - hy); assert near > w - .01, ('дверь бьётся', n, f)
def reach(width):
    r = int(width / 2 * S); yy, xx = np.mgrid[-r:r + 1, -r:r + 1]; disk = yy ** 2 + xx ** 2 <= r * r; blk = ~np.pad(free, r + 1); ok = np.ones_like(free)
    for dy, dx in zip(yy[disk], xx[disk]): ok &= ~blk[r + 1 + dy:r + 1 + dy + free.shape[0], r + 1 + dx:r + 1 + dx + free.shape[1]]
    st = (H_(1.0), H_(8.4)); seen = np.zeros_like(ok); seen[st] = ok[st]; Q = deque([st] if ok[st] else [])
    while Q:
        y, x = Q.popleft()
        for v, u in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
            if 0 <= v < ok.shape[0] and 0 <= u < ok.shape[1] and ok[v, u] and not seen[v, u]: seen[v, u] = True; Q.append((v, u))
    return {k: bool((seen & (G == i + 1)).any()) for i, (k, *_) in enumerate(R)}
way = {}
for w in (.60, .64, .70, .74, .80, .90):
    for k, v in reach(w).items():
        if v: way[k] = w
if __name__ == '__main__':
    miss = [k for k, *_ in R if k not in way]; print('не дойти:', miss or 'нет таких')
    for k, n, *_ in R: print('%-18s %5.1f м²  проход от входа не уже %.2f м' % (n, area[k], way.get(k, 0)))
    print('ИТОГО %.1f м²' % total)
    json.dump(dict(size=[W, D], rooms=[dict(id=k, name=n, rects=q, area=round(area[k], 1)) for k, n, q, _ in R], doors=[dict(to=d[0], rect=d[1:5]) for d in DOORS], windows=WIN, furniture=F), open(HERE + '/plan.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    import draw; draw.go()
