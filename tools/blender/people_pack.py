# -*- coding: utf-8 -*-
"""Снятые ракурсы людей → web/walk/data/people. python people_pack.py <папка sp_имя_курс> …"""
import sys, os, json, glob, shutil, numpy as np, cv2
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
for d in sys.argv[1:]:
    name = os.path.basename(d.rstrip('/')).replace('sp_', ''); out = os.path.join('web', 'walk', 'data', 'people', name); os.makedirs(out, exist_ok=True)
    def one(p):
        q = np.load(p); Image.fromarray(q, 'RGBA').save(os.path.join(out, os.path.basename(p)[:-4] + '.webp'), quality=84, alpha_quality=90, method=4)
    with ThreadPoolExecutor(4) as ex: list(ex.map(one, sorted(glob.glob(d + '/[vs]*.npy'))))
    m = json.load(open(d + '/m.json'))
    if not m.get('step'):                                            # стоит на месте: кадров мало, поэтому рядом кладём карты движения — браузер сдвигает картинку, а не накладывает
        C, G, n = m['cols'], m['rows'], m['n']
        def flow(p):
            q = np.load(p).astype(np.float32); a = q[..., 3:] / 255; g = cv2.cvtColor((q[..., :3] * a + 110 * (1 - a)).astype(np.uint8), cv2.COLOR_RGB2GRAY); h, w = g.shape[0] // G, g.shape[1] // C; at = lambda k: g[k // C * h:(k // C + 1) * h, k % C * w:(k % C + 1) * w]
            F = np.full((G * h // 4, C * w // 4, 3), 128, np.uint8); e = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); mx = 0
            for k in range(n):
                f = cv2.GaussianBlur(e.calc(at(k).copy(), at((k + 1) % n).copy(), None), (0, 0), 2.5); mx = max(mx, float(np.abs(f).max())); f = cv2.resize(f, (w // 4, h // 4), interpolation=cv2.INTER_AREA); F[k // C * (h // 4):(k // C + 1) * (h // 4), k % C * (w // 4):(k % C + 1) * (w // 4), :2] = np.clip(np.round(128 + f * 3.5), 0, 255)
            Image.fromarray(F).save(os.path.join(out, 'f' + os.path.basename(p)[1:-4] + '.webp'), lossless=True, method=4); return mx
        with ThreadPoolExecutor(4) as ex: print('наибольший сдвиг, точек', [round(v) for v in ex.map(flow, sorted(glob.glob(d + '/v*.npy')))])
        m['flow'] = 1
    m['pair'] = int(os.path.exists(d + '/s00.npy')); json.dump(m, open(os.path.join(out, 'm.json'), 'w')); print(name, len(glob.glob(out + '/*.webp')), 'ракурсов,', round(sum(os.path.getsize(f) for f in glob.glob(out + '/*')) / 1e6, 1), 'МБ')
