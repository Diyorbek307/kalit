# -*- coding: utf-8 -*-
"""Другая одежда на том же человеке. spec: «режим x0,y0,x1,y1 степень r,g,b;…» — режим: b — только синее, g — только серое и белое, n — всё, кроме кожи. y сверху вниз."""
import numpy as np


def recolor(x, spec):
    h, w = x.shape[:2]; y = x.copy(); r, g, b = (x[..., i] for i in range(3)); st = lambda v, a, c: np.clip((v - a) / (c - a), 0, 1); mx, mn = x.max(-1), x.min(-1)
    M = dict(n=1 - st(r - b * 1.3, .03, .10) * (r > .2), b=st(b - r * 1.12, .0, .04), g=1 - st((mx - mn) / np.maximum(mx, .02), .22, .32) * (mx > .12))
    for it in spec.split(';'):
        md, q, p, c = it.split(); q = [float(v) for v in q.split(',')]; m = np.zeros((h, w), np.float32); m[int(q[1] * h):int(q[3] * h), int(q[0] * w):int(q[2] * w)] = 1; m = (m * M[md])[..., None]
        y = y * (1 - m) + np.clip((x @ np.array([.3, .59, .11], np.float32))[..., None] ** float(p) * np.array([float(v) for v in c.split(',')], np.float32), 0, 1) * m
    return y.astype(np.float32)
