# -*- coding: utf-8 -*-
"""Вид за окном для прогулки: одна чистая панорама far.jpg. Тон берётся с самих снимков квартиры: по точкам, где в окно видно то же самое.
python walk_far.py <вид.exr> <папка глубин NN_d.png> <папка снимков NN.png> <куда far.jpg> [backsat=.78] [w=6144]"""
import os, sys, glob
os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
import cv2, numpy as np
A = dict(x.split('=', 1) for x in sys.argv[5:]); exr, dep, pic, out = sys.argv[1:5]; BW = int(A.get('w', 6144)); W, H = 2048, 1024
E = np.maximum(cv2.imread(exr, -1)[..., :3], 0); g = (E @ np.array([.07, .72, .21], np.float32))[..., None]; E = np.maximum(g + (E - g) * float(A.get('backsat', .78)), 0)
big = cv2.resize(E, (BW, BW // 2), interpolation=cv2.INTER_AREA); e = np.log(cv2.resize(E, (W, H), interpolation=cv2.INTER_AREA) + 1e-3)
S = []
for q in sorted(glob.glob(os.path.join(dep, '*_d.png'))):
    d = cv2.imread(q, -1); d = d if d.ndim == 2 else d[..., 0]; m = cv2.erode((d < 65535 * .25 / 60).astype(np.uint8), np.ones((5, 5)))
    if m.sum() > 3000: S.append((m > 0, cv2.resize(cv2.imread(os.path.join(pic, os.path.basename(q).replace('_d', ''))), (W, H), interpolation=cv2.INTER_AREA).astype(np.float32)))
hp = lambda v: v - cv2.GaussianBlur(v, (0, 0), 8)                     # поворот: где мелкие детали совпадают лучше всего
eh = hp(e[..., 1]); best = []
T = [(m, hp(np.log(p[..., 1] + 4))) for m, p in S]
for s in range(0, W):
    r = np.roll(eh, s, 1); best.append(sum(float((r[m][::7] * p[m][::7]).sum()) for m, p in T))
s = int(np.argmax(best)); o = np.sort(best); print('снимков', len(S), 'сдвиг', s, 'уверенность', round(o[-1] / max(o[-40], 1e-9), 2))
e = np.roll(e, s, 1); big = np.log(np.roll(big, round(s * BW / W), 1) + 1e-3); res = np.zeros(big.shape, np.uint8)
for c in range(3):
    x = np.concatenate([e[..., c][m] for m, _ in S]); y = np.concatenate([p[..., c][m] for m, p in S]); bn = np.linspace(np.percentile(x, .5), np.percentile(x, 99.5), 40); k = np.digitize(x, bn); X, Y = [], []
    for i in range(1, 40):
        v = y[k == i]
        if len(v) > 80: X.append((bn[i - 1] + bn[i]) / 2); Y.append(np.percentile(v, 35))       # отражения в стекле только добавляют света
    Y = np.maximum.accumulate(cv2.GaussianBlur(np.array(Y, np.float32)[:, None], (1, 5), 1.2, borderType=cv2.BORDER_REPLICATE)[:, 0]); print('BGR'[c], [int(v) for v in Y[::5]])
    X = np.r_[X[0] - 3, X, X[-1] + 1.5]; Y = np.r_[Y[0] * .4, Y, 255]; res[..., c] = np.clip(np.interp(big[..., c], X, Y), 0, 255)
cv2.imencode('.jpg', res, [1, 90, 2, 1])[1].tofile(out)
