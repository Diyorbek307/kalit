# -*- coding: utf-8 -*-
"""Проявка: то, что делает с картинкой настоящая камера. Свечение вокруг окон и ламп, плёночный контраст, тёплые света и прохладные тени, чёткость фактур.
python photo_look.py <куда> файл… [k=1]; pano=1 — края панорамы сходятся."""
import sys, os, numpy as np, cv2
from concurrent.futures import ThreadPoolExecutor
A = dict(x.split('=', 1) for x in sys.argv[1:] if '=' in x and not os.path.exists(x)); F = [x for x in sys.argv[1:] if '=' not in x]; out, F = F[0], F[1:]; K = float(A.get('k', 1)); PANO = A.get('pano') == '1'; os.makedirs(out, exist_ok=True)
cv2.setNumThreads(2)


def blur(im, s):
    q = max(1, int(s / 4)); h, w = im.shape[:2]; m = cv2.resize(im, (w // q, h // q), interpolation=cv2.INTER_AREA); s /= q; p = int(s * 3) + 1
    m = cv2.copyMakeBorder(m, p, p, p, p, cv2.BORDER_REPLICATE)
    if PANO: m[:, :p] = m[:, -2 * p:-p]; m[:, -p:] = m[:, p:2 * p]
    return cv2.resize(cv2.GaussianBlur(m, (0, 0), s)[p:-p, p:-p], (w, h), interpolation=cv2.INTER_LINEAR)


def look(im):
    x = im.astype(np.float32) / 255; h, w = x.shape[:2]; u = w / (5120 if PANO else 5120 / 3.6)
    lin = np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4); lum = lin @ np.array([.07, .72, .21], np.float32)
    hot = lin * (np.clip((lum - .55) / .35, 0, 1) ** 1.5)[..., None] * 1.6          # что ярче бумаги, светится вокруг себя
    gl = .5 * blur(hot, 7 * u) + .32 * blur(hot, 26 * u) + .18 * blur(hot, 90 * u); lin = lin + K * .20 * gl * np.array([.86, .97, 1.12], np.float32)
    y = np.clip(lin, 0, 1.4); y = np.where(y <= .0031308, y * 12.92, 1.055 * np.maximum(y, 1e-6) ** (1 / 2.4) - .055)
    L = y @ np.array([.114, .587, .299], np.float32); m = blur(L[..., None].repeat(3, 2), 34 * u)[..., 0]; mid = np.clip(1 - np.abs(L - .5) * 1.7, 0, 1)
    d1 = L - m; d2 = L - cv2.GaussianBlur(L, (0, 0), 1.6 * u); D = K * (.16 * d1 * mid + .30 * d2)   # объём предметов и фактура ткани
    L2 = np.clip(L + D, 0, 1.2); t = np.clip(L2, 0, 1); c = t + K * .10 * np.sin(2 * np.pi * (t - .5)) * -(-1) * .5 * (t * (1 - t) * 4)  # мягкая S-кривая
    c = np.where(L2 > 1, L2, c); r = (c / np.maximum(L, 1e-4))[..., None]; y = y * np.clip(r, 0, 3)
    g = c[..., None]; y = g + (y - g) * (1 - .10 * K * np.clip(g * 1.6 - .9, 0, 1)); warm = np.array([-.020, .002, .016], np.float32) * K; cool = np.array([.012, .002, -.008], np.float32) * K; y = y + warm * np.clip(g * 2 - 1, 0, 1) * (1 - g) * 3 + cool * np.clip(1 - g * 2.4, 0, 1)
    y = 1 - np.log1p(np.exp((1 - y) * 14)) / 14 + np.log1p(np.exp(-14.)) / 14                       # света уходят в белое плавно
    return (np.clip(y, 0, 1) * 255 + .5).astype(np.uint8)


def one(p):
    im = cv2.imdecode(np.fromfile(p, np.uint8), 1); o = os.path.join(out, os.path.basename(p)); cv2.imencode(os.path.splitext(p)[1], look(im), [1, 88, 2, 1])[1].tofile(o)


with ThreadPoolExecutor(3) as ex: list(ex.map(one, F))
print('проявлено', len(F))
