# -*- coding: utf-8 -*-
"""Свои бесшовные мраморы (рисунок посчитан, чужих фото нет): calacatta — белый с золотом, viola — белая брекчия с бордовыми жилами, nero — чёрный.
python make_marble.py calacatta|viola|nero → assets-inbox/surfaces_v4/<имя>"""
import numpy as np, cv2, os, sys
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'make_surfaces.py'), encoding='utf-8').read()
exec(src[:src.index('def verde')])                                   # noise, warp, save
n = 3072; q = n / 2048
which = sys.argv[1]; R = np.random.default_rng({'calacatta': 5, 'viola': 8, 'nero': 3}[which])
col = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (5, 3, 1)], np.float32)
g = np.arange(n, dtype=np.float32) / n; X, Y = np.meshgrid(g, g)
mix = lambda im, c, m: im + (c - im) * np.clip(m, 0, 1)[..., None]
W1, W2 = noise(n, 1, 9, 2.1), noise(n, 1, 9, 2.1); F = noise(n, 9, 160, 1.5); M = noise(n, 1.2, 7, 2)


def veins(kx, ky, amp, w, fine=.012, seed_mask=None, lo=-.2):
    """Жилы вдоль одного направления: линии уровня kx·x+ky·y, изломанные шумом; толщина плавает, местами жила рвётся."""
    m = noise(n, 1.5, 12, 1.8)
    ph = (kx * X + ky * Y + amp * (W1 if seed_mask is None else seed_mask) + fine * F) % 1.0
    d = np.abs(ph - .5) / np.hypot(kx, ky)                           # расстояние до жилы в долях плитки
    ww = w * np.exp(.75 * m)
    return np.exp(-(d / ww) ** 1.5) * np.clip(.55 + m * .6 - lo, 0, 1), d


if which == 'calacatta':
    im = np.ones((n, n, 3), np.float32) * col('#F1EDE6')
    im = mix(im, col('#DAD5CC'), .42 * np.clip(noise(n, 1.5, 18, 2) * .5 + .15, 0, 1))
    im = mix(im, col('#E9DDC8'), .55 * np.clip(noise(n, 1.5, 12, 2) * .5, 0, 1))
    a_, da = veins(2, 3, .16, .0042); b_, db = veins(1, 3, .2, .0024, .02, W2); c_, _ = veins(5, 4, .3, .0011, .03, M); e_, _ = veins(-3, 4, .35, .0009, .035, W2, .15)
    h1, _ = veins(2, 3, .16, .03); h2, _ = veins(1, 3, .2, .02, .02, W2)
    im = mix(im, col('#C9C1B4'), .55 * h1); im = mix(im, col('#D8C6A4'), .4 * h2)
    gd = np.clip(.5 + noise(n, 3, 30, 1.6) * .5, 0, 1)
    vein = col('#8E8A84') + (col('#A9834E') - col('#8E8A84')) * gd[..., None]
    for v, k in ((a_, .82), (b_, .75), (c_, .5), (e_, .42)):
        im = im + (vein - im) * np.clip(v * k * (.75 + .25 * np.clip(F, -1, 1)), 0, 1)[..., None]
    rough = np.clip(.3 + .3 * a_, 0, 1)
elif which == 'nero':
    im = np.ones((n, n, 3), np.float32) * col('#141312')
    im = mix(im, col('#2B2826'), .6 * np.clip(noise(n, 2, 60, 1.6) * .5 + .1, 0, 1))
    a_, _ = veins(3, 2, .3, .0014, .03); b_, _ = veins(-2, 5, .3, .0008, .04, W2, .2)
    im = mix(im, col('#C9B697'), .75 * a_); im = mix(im, col('#A59E95'), .5 * b_); rough = np.clip(.3 + .2 * a_, 0, 1)
else:
    m = 64; P = R.random((m, 2)).astype(np.float32); F3 = noise(n, 14, 420, 1.35); u = X + .045 * W1 + .007 * F + .0022 * F3; v = Y + .055 * W2 + .007 * noise(n, 9, 160, 1.5) + .0022 * noise(n, 14, 420, 1.35)
    d1 = np.full((n, n), 9, np.float32); d2 = d1.copy(); idx = np.zeros((n, n), np.int16)
    ca, sa = np.cos(.6), np.sin(.6)
    for i, (px, py) in enumerate(P):                                 # обломки белого камня: ближайшая и вторая ближайшая точка
        dx = (u - px + .5) % 1 - .5; dy = (v - py + .5) % 1 - .5
        d = np.hypot((dx * ca + dy * sa) * .75, (-dx * sa + dy * ca) * 1.25)
        near = d < d1; d2 = np.where(near, d1, np.minimum(d2, d)); d1 = np.where(near, d, d1); idx[near] = i
    e = d2 - d1; wid = .0068 * np.exp(.85 * noise(n, 1.5, 8, 1.9))
    seam = 1 / (1 + np.exp(np.clip((e / wid - .85) * 7, -30, 30)))      # край жилы резкий, как скол
    im = np.ones((n, n, 3), np.float32) * col('#EEE8E0'); tone_ = R.random(m).astype(np.float32)[idx]
    im = mix(im, col('#D9CEC4'), .5 * tone_); im = mix(im, col('#C9BBB2'), .35 * np.clip(noise(n, 30, 500, .9) * .4, 0, 1)); im = mix(im, col('#CDBFB6'), .5 * np.clip(noise(n, 3, 40, 1.8) * .5, 0, 1))
    t_, _ = veins(4, 3, .5, .0009, .05, W2); t2, _ = veins(-3, 5, .5, .0007, .05, W1)
    im = mix(im, col('#8C6A66'), .45 * np.maximum(t_, t2))
    im = mix(im, col('#A58A84'), .45 * np.exp(-(e / (wid * 2.2)) ** 1.6))
    dk = np.clip(.5 + noise(n, 6, 200, 1.2) * .5, 0, 1)
    im = im + ((col('#33191B') + (col('#6E3F3C') - col('#33191B')) * dk[..., None]) - im) * np.clip(seam * 1.15, 0, 1)[..., None]
    wv = np.exp(-(np.abs(noise(n, 5, 60, 1.6)) / .05) ** 1.4) * seam; im = mix(im, col('#D9CBC0'), .55 * wv)
    rough = np.clip(.28 + .25 * seam, 0, 1)
save(which, 'diff', im); save(which, 'rough', rough)
cv2.imencode('.jpg', cv2.resize((np.clip(im, 0, 1) * 255).astype(np.uint8), (640, 640), interpolation=cv2.INTER_AREA))[1].tofile(D + which + '/prev.jpg')
