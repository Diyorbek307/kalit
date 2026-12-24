# -*- coding: utf-8 -*-
"""Свои бесшовные текстуры: зелёный мрамор с прожилками (основа — Marble009, ambientCG, CC0) и штукатурка мазками.
python make_surfaces.py → assets-inbox/surfaces_v4/verde, …/limewash"""
import numpy as np, cv2, os
D = 'assets-inbox/surfaces_v4/'
R = np.random.default_rng(11)


def noise(n, lo, hi, p=1.8, aniso=None, ang=0.0):
    """Бесшовный шум: частоты lo…hi волн на тайл, спад p; aniso — вытянутость, ang — угол штриха."""
    f = np.fft.fftfreq(n) * n
    x, y = np.meshgrid(f, f[:n], indexing='xy'); x = x[:, :n // 2 + 1]; y = y[:, :n // 2 + 1]
    if aniso:
        c, s = np.cos(ang), np.sin(ang); x, y = (x * c + y * s) * aniso, -x * s + y * c
    r = np.sqrt(x * x + y * y).astype(np.float32); r[0, 0] = 1
    amp = r ** -p * (1 / (1 + (lo / r) ** 6)) * np.exp(-(r / hi) ** 2); amp[0, 0] = 0
    z = np.fft.irfft2(amp * np.exp(2j * np.pi * R.random(r.shape, np.float32)), s=(n, n)).astype(np.float32)
    return (z - z.mean()) / z.std()


def warp(a, dx, dy):
    n = a.shape[0]; g = np.arange(n, dtype=np.float32); X, Y = np.meshgrid(g, g)
    return cv2.remap(a, np.mod(X + dx, n), np.mod(Y + dy, n), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)


def save(d, k, a):
    os.makedirs(D + d, exist_ok=True)
    cv2.imencode('.jpg', np.clip(a * 255 + .5, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 95])[1].tofile(D + d + '/%s_%s.jpg' % (d, k))


def verde(n=3072):
    b = cv2.resize(cv2.imdecode(np.fromfile(D + 'Marble009/Marble009_diff.jpg', np.uint8), 1), (n, n), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    l = b.mean(-1); l = np.clip(l / np.percentile(l, 97), 0, 1.3) ** .8
    q = n / 2048
    w1, w2 = noise(n, 1.5, 14, 2.0), noise(n, 1.5, 14, 2.0); f1, f2 = noise(n, 8, 90, 1.6), noise(n, 8, 90, 1.6)
    dx, dy = (w1 * 120 + f1 * 9) * q, (w2 * 90 + f2 * 9) * q
    cloud = warp(noise(n, 2, 60, 1.7, 2.4, .5), dx, dy)               # тёмные и светлые «облака» камня вдоль одной диагонали
    c = np.clip(.5 + cloud * .23, 0, 1)
    col = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (5, 3, 1)], np.float32)
    A, B, C = col('#12261F'), col('#2E5142'), col('#6E8C7A')
    im = A + (B - A) * c[..., None]; im = im + (C - im) * (np.clip((c - .62) / .38, 0, 1) ** 1.6 * .75)[..., None]
    im *= (.72 + .5 * l)[..., None]
    v = np.zeros((n, n), np.float32)
    for lo, hi, an, ang, wd, k in ((1.5, 9, 2.6, .55, .0095, .9), (3, 20, 2.0, .35, .011, .7), (5, 34, 1.8, .8, .013, .5), (9, 70, 1.3, .6, .018, .32)):      # прожилки: гребни искажённого шума
        z = warp(noise(n, lo, hi, 1.7, an, ang), dx * 1.15 + f2 * 5 * q, dy * 1.15 + f1 * 5 * q)
        m = np.clip(.5 + noise(n, 1.5, 10, 1.8) * .55, 0, 1.4)       # где-то жила толще, где-то пропадает
        v = np.maximum(v, np.exp(-(np.abs(z) / (wd * (.35 + 1.4 * m))) ** 2.2) * k * np.clip(m * 1.5 - .3, 0, 1))
    halo = cv2.GaussianBlur(np.tile(v, (1, 1)), (0, 0), 9 * q)
    im = im + (col('#8FAE9C') - im) * np.clip(halo * .3, 0, .16)[..., None]
    sp = np.clip(.62 + .22 * noise(n, 40, 500, .8) + .16 * noise(n, 6, 40, 1.5), .2, 1)      # жила не ровно белая: кальцит местами мутный
    im = im + (col('#C9D0BF') - im) * np.clip(v * sp, 0, 1)[..., None]
    save('verde', 'diff', im); save('verde', 'rough', np.clip(.35 + v * .35 + (l - .5) * .25, 0, 1))
    print('мрамор', im.mean((0, 1))[::-1].round(3))


def limewash(n=2048):
    z = np.zeros((n, n), np.float32); W = np.zeros((n, n), np.float32) + 1e-3
    for k in range(9):                                               # мазки широкой кистью крест-накрест
        ang = k * np.pi / 9 + R.uniform(-.15, .15)
        m = np.clip(noise(n, 4, 13, 1.5) - .15, 0, 3) ** 1.5
        z += noise(n, 30, 420, 1.0, 9, ang) * m; W += m
    st = z / W; st /= st.std()
    cl = noise(n, 1.2, 10, 2.1); md = noise(n, 5, 70, 1.6); fn = noise(n, 120, 900, .6)
    c = .5 + .105 * cl + .055 * md + .05 * st + .012 * fn
    h = .5 + .075 * st + .06 * fn + .05 * md
    save('limewash', 'mask', c); save('limewash', 'height', h); print('штукатурка', c.std(), h.std())


verde(); limewash()
a = [cv2.resize(cv2.imdecode(np.fromfile(D + p, np.uint8), 1), (900, 900), interpolation=cv2.INTER_AREA) for p in ('verde/verde_diff.jpg', 'limewash/limewash_mask.jpg')]
cv2.imencode('.jpg', np.hstack(a))[1].tofile(D + 'preview_own.jpg')
