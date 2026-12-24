# -*- coding: utf-8 -*-
"""Музыка для ролика, целиком собрана здесь (чужих записей нет): мягкое пианино, струнный фон, бас. python music.py выход.wav секунд"""
import sys, wave, numpy as np
R = 48000; T = float(sys.argv[2]); N = int(R * (T + 4)); L = np.zeros((N, 2)); rg = np.random.default_rng(7); BPM = 72; B = 60 / BPM
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def add(t, s, pan=0., g=1.):
    i = max(0, int(t * R)); s = s[:max(0, N - i)]; L[i:i + len(s), 0] += s * g * np.sqrt((1 - pan) / 2); L[i:i + len(s), 1] += s * g * np.sqrt((1 + pan) / 2)
def piano(m, d, v):
    f = hz(m); n = int(R * (d + 2.5)); t = np.arange(n) / R; s = 0
    for k in range(1, 9):
        fk = f * k * np.sqrt(1 + .0004 * k * k); s = s + (v ** (k * .35)) / k ** 1.5 * np.sin(6.2832 * fk * t + rg.uniform(0, 6)) * np.exp(-t * (.55 + .32 * k) * (f / 262) ** .4)
    s *= 1 - np.exp(-t * 260); r = np.clip((d + 2.5 - t) / 1.2, 0, 1); return s * r * v
def pad(m, d, v):
    n = int(R * (d + 3)); t = np.arange(n) / R; s = 0
    for c in (-7, -2, 3, 8):
        f = hz(m + c / 100); s = s + sum(np.sin(6.2832 * f * k * t + rg.uniform(0, 6)) / k ** 2.1 for k in range(1, 6))
    e = np.clip(t / 2.2, 0, 1) ** 1.5 * np.clip((d + 3 - t) / 3, 0, 1) ** 1.5; return s * e * v / 4
CH = [(50, (62, 66, 69, 73)), (47, (62, 66, 69, 71)), (43, (62, 67, 71, 74)), (45, (61, 64, 69, 76))]          # Dmaj7 — Hm7 — G — A
MEL = [78, None, 76, 74, None, 73, 74, None, 81, None, 78, 76, None, 74, 76, None]
bar = 4 * B; k = 0; t = 0.
while t < T:
    b, c = CH[k % 4]; lvl = min(1, .45 + k * .09)
    for i, m in enumerate(c[:3]): add(t, pad(m - (12 if i == 0 else 0), bar, .11 * lvl), (-.5, .1, .5)[i])
    add(t, piano(b, bar, .62 * lvl), -.1, .5); add(t, pad(b - 12, bar, .16 * lvl if k > 1 else 0))
    for i, j in enumerate((0, 2, 1, 3, 2, 1, 3, 2)):
        if k > 0 or i % 2 == 0: add(t + i * B / 2 + rg.normal(0, .006), piano(c[j], B, (.34 + .06 * (i == 0) + rg.uniform(-.03, .03)) * lvl), -.25 + .12 * j, .42)
    if k >= 3:
        for i in range(4):
            m = MEL[(k * 4 + i) % 16]
            if m: add(t + i * B + rg.normal(0, .006), piano(m, B * 1.5, .5), .2, .42)
    t += bar; k += 1
n = int(R * 2.6); ir = rg.normal(0, 1, (n, 2)) * np.exp(-np.arange(n) / R * 2.6)[:, None]; ir = np.apply_along_axis(lambda q: np.convolve(q, np.ones(9) / 9, 'same'), 0, ir)   # зал
M = 1 << int(np.ceil(np.log2(N + n))); W = np.stack([np.fft.irfft(np.fft.rfft(L[:, c], M) * np.fft.rfft(ir[:, c], M), M)[:N] for c in (0, 1)], 1); W *= np.abs(L).max() / np.abs(W).max()
L = (L * .8 + W * .42)[:int(R * T)]; e = np.minimum(np.arange(len(L)) / R / .8, 1) * np.minimum((len(L) - np.arange(len(L))) / R / 3.5, 1); L = L * e[:, None]; L = np.tanh(L / np.abs(L).max() * 1.15) * .82
with wave.open(sys.argv[1], 'wb') as f: f.setnchannels(2); f.setsampwidth(2); f.setframerate(R); f.writeframes((L * 32767).astype('<i2').tobytes())
print('музыка', round(len(L) / R, 1), 'с, ядро', round(float(np.sqrt((L ** 2).mean())), 3))
