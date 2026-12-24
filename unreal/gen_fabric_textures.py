# Kalit: процедурные бесшовные текстуры ткани букле (петли пряжи) — без скачивания.
# Пишет <out>/boucle_{nor_gl,rough,var}.png  (нормаль OpenGL, шероховатость, вариация цвета)
# Запуск: python -I gen_fabric_textures.py <папка>
import os
import sys
import numpy as np
from PIL import Image

OUT = sys.argv[1]
S = 1024
rng = np.random.default_rng(7)
h = np.zeros((S, S), np.float32)


def stamp(cy, cx, patch):
    ph, pw = patch.shape
    ys = (np.arange(ph) + cy - ph // 2) % S
    xs = (np.arange(pw) + cx - pw // 2) % S
    h[np.ix_(ys, xs)] += patch


yy, xx = np.mgrid[-24:25, -24:25].astype(np.float32)
for _ in range(3600):                                  # петли: кольца разного радиуса, слегка эллиптичные
    R = rng.uniform(6, 15)
    w = rng.uniform(2.2, 3.6)
    e = rng.uniform(0.7, 1.3)
    a = rng.uniform(0, np.pi)
    xr = xx * np.cos(a) + yy * np.sin(a)
    yr = (-xx * np.sin(a) + yy * np.cos(a)) * e
    d = np.sqrt(xr * xr + yr * yr)
    ring = np.exp(-((d - R) / w) ** 2) * rng.uniform(0.6, 1.0)
    stamp(rng.integers(S), rng.integers(S), ring)
for _ in range(9000):                                  # узелки
    r = rng.uniform(2, 4.5)
    blob = np.exp(-(xx * xx + yy * yy) / (r * r)) * rng.uniform(0.3, 0.7)
    stamp(rng.integers(S), rng.integers(S), blob)
h = np.tanh(h / np.percentile(h, 97))                  # мягкое насыщение — «пушистые» вершины петель
h = (h - h.min()) / (h.max() - h.min())

k = 3.2
dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5 * k
dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5 * k
n = np.stack([-dx, dy, np.ones_like(h)], -1)           # OpenGL: зелёный — вверх по картинке
n /= np.linalg.norm(n, axis=-1, keepdims=True)
Image.fromarray(((n * 0.5 + 0.5) * 255).astype(np.uint8)).save(os.path.join(OUT, 'boucle_nor_gl.png'))
Image.fromarray(((0.78 + 0.2 * (1 - h)) * 255).astype(np.uint8)).save(os.path.join(OUT, 'boucle_rough.png'))
Image.fromarray(((0.72 + 0.28 * h) * 255).astype(np.uint8)).save(os.path.join(OUT, 'boucle_var.png'))
print('ok', h.mean())
