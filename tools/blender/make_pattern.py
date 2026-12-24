# -*- coding: utf-8 -*-
"""Рисунок ткани изголовья: чернильные линии-контуры на льне. Посчитан с нуля, чужих изображений нет."""
import numpy as np, cv2, os
D = 'assets-inbox/surfaces_v4/inklines/'; os.makedirs(D, exist_ok=True)
R = np.random.default_rng(4); W, H = 3072, 1536
X, Y = np.meshgrid(np.arange(W, dtype=np.float32) / H, np.arange(H, dtype=np.float32) / H)


def sm(s, k=1):
    a = cv2.resize(R.normal(size=(H // 8, W // 8)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC); a = cv2.GaussianBlur(a, (0, 0), s); return a / a.std() * k


wx, wy = sm(60, .012), sm(60, .012); x, y = X + wx, Y + wy
cell = .5; cx = np.floor(x / cell); cy = np.floor((y + .25 * (cx % 2)) / cell)
u, v = (x / cell) % 1 - .5, ((y + .25 * (cx % 2)) / cell) % 1 - .5
p = 3.2; d = (np.abs(u) ** p + np.abs(v * 1.0) ** p) ** (1 / p)      # скруглённые прямоугольники, расходящиеся контурами
ph = d * 19 + sm(34, .10)
q = ((cx + 2 * cy) % 3); ph = np.where(q == 1, y * 34 + .9 * np.sin(x * 9) + sm(40, .12), np.where(q == 2, x * 34 + .8 * np.sin(y * 11) + sm(40, .12), ph))
w = .30 + sm(22, .05) + .10 * np.clip(sm(90), -1, 1)
ln = np.abs((ph % 1) - .5) * 2; g = np.clip((w - ln) / .10 + .5, 0, 1)
g *= np.clip(.86 + sm(3, .12) + sm(14, .05), .35, 1)                 # чернила легли неровно, видна нить
lin_ = cv2.imdecode(np.fromfile('assets-inbox/surfaces_4k/rough_linen/rough_linen_diff_4k.jpg', np.uint8), 0).astype(np.float32) / 255
lin_ = np.tile(cv2.resize(lin_, (1024, 1024), interpolation=cv2.INTER_AREA), (2, 3))[:H, :W]; lin_ /= lin_.mean()
base, ink = np.array([196, 208, 217], np.float32) / 255, np.array([34, 36, 40], np.float32) / 255
im = (base + (ink - base) * g[..., None]) * (lin_ ** .8)[..., None]
cv2.imencode('.jpg', np.clip(im * 255, 0, 255).astype(np.uint8), [1, 94])[1].tofile(D + 'inklines_diff.jpg')
cv2.imencode('.jpg', cv2.resize(np.clip(im * 255, 0, 255).astype(np.uint8), (1024, 512), interpolation=cv2.INTER_AREA))[1].tofile(D + 'prev.jpg')
