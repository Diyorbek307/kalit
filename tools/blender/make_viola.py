# -*- coding: utf-8 -*-
"""Крупный рисунок Calacatta Viola из фото мрамора (BlenderKit 3ecfdd76): жилы толще и коричневее. python make_viola.py вход выход"""
import sys, cv2, numpy as np
im = cv2.imdecode(np.fromfile(sys.argv[1], np.uint8), 1).astype(np.float32) / 255; im = cv2.resize(im, (8192, 8192))[1500:5596, 300:4396]; h = 4096
g = np.random.default_rng(4); n = lambda s, k: cv2.resize(g.normal(0, 1, (k, k)).astype(np.float32), (h, h), interpolation=cv2.INTER_CUBIC) * s
y, x = np.mgrid[0:h, 0:h].astype(np.float32); im = cv2.remap(im, x + n(46, 9) + n(14, 34), y + n(46, 9) + n(14, 34), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
L = im.mean(2); base = cv2.GaussianBlur(L, (0, 0), 90); d = np.clip((base - L) * 2.6, 0, 1)                      # жилы
zone = np.clip(n(.55, 6) + n(.25, 14) - .05, 0, 1)                                                            # где жилы сливаются в пятна
fat = cv2.GaussianBlur(cv2.dilate(d, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))), (0, 0), 7); v = np.clip(d * .62 + fat * zone * 1.25, 0, 1); v = np.clip((v - .16) / .55, 0, 1)
fine = np.clip(.5 + (L - cv2.GaussianBlur(L, (0, 0), 6)) * 5 + n(.10, 300) + n(.12, 60), 0, 1)
dark = np.array([.115, .135, .20])[None, None] * (.55 + 1.1 * fine[..., None]); lite = np.array([.86, .895, .92])[None, None] * (1 - .10 * np.clip(fat, 0, 1)[..., None]) * (.97 + .05 * n(.5, 40)[..., None])
o = lite * (1 - v[..., None]) + dark * v[..., None]; cv2.imencode('.jpg', (np.clip(o, 0, 1) * 255).astype(np.uint8), [1, 93])[1].tofile(sys.argv[2])
cv2.imencode('.jpg', cv2.resize((np.clip(o, 0, 1) * 255).astype(np.uint8), (700, 700)))[1].tofile(sys.argv[3])
