"""Сумеречное небо на вечерних кадрах облёта: python dusk_sky.py <папка out> <вертикальный 0|1> кадры…
Дома отделяем по известным габаритам башен (web/photo/orbit.json) и GrabCut, небо приводим к одной яркости по всему кругу."""
import sys, os, json, math, re
import numpy as np, cv2
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); O = json.load(open(HERE + '/../web/photo/orbit.json', encoding='utf-8'))
FL = dict(A=15, B=20, C=8)                                       # этажность с запасом: лишнее отсечёт GrabCut
def cam(i, W, H, lens, th):
    an = 2 * math.pi * i / 48; p = np.array([O['cx'] + O['r'] * math.sin(an), O['cy'] - O['r'] * math.cos(an), O['h']])
    f = np.array([O['cx'], O['cy'], th]) - p; f /= np.linalg.norm(f); r = np.cross(f, [0, 0, 1]); r /= np.linalg.norm(r); u = np.cross(r, f); k = lens / 36 * max(W, H)
    hz = H / 2 + k * f[2] / u[2]
    return hz, lambda q: (W / 2 + (q - p) @ r / ((q - p) @ f) * k, H / 2 - (q - p) @ u / ((q - p) @ f) * k)
def one(a):
    src, out, tall = a; im = cv2.imdecode(np.fromfile(src, np.uint8), 1); H, W = im.shape[:2]; i = int(re.findall(r'(\d+)\.png$', src)[0])
    hz, at = cam(i, W, H, O['p']['lens'] if tall else O['lens'], O['p']['th'] if tall else O['th']); hz = int(hz + .012 * W)
    m = np.full((hz, W), cv2.GC_BGD, np.uint8); pr = np.zeros((hz, W), np.uint8)
    for n, T in O['towers'].items():
        P = np.array([at(np.array([T['cx'] + sx * T['bw'] / 2, T['cy'] + sy * T['bd'] / 2, z])) for sx in (-1, 1) for sy in (-1, 1) for z in (0, 1.1 * (T['base'] + FL[n] * T['fh']) + 13)], np.float32)
        cv2.fillConvexPoly(pr, cv2.convexHull(P).astype(np.int32), 1)
    pr = cv2.dilate(pr, np.ones((9, 9), np.uint8)); m[pr > 0] = cv2.GC_PR_BGD
    top = im[:hz]; soft = cv2.GaussianBlur(top, (0, 0), 1.2); hsv = cv2.cvtColor(soft, cv2.COLOR_BGR2HSV); b, r = soft[..., 0].astype(int), soft[..., 2].astype(int)
    m[(pr > 0) & ((hsv[..., 2] < 70) | (r > b + 6))] = cv2.GC_PR_FGD                      # тёмное или тёплое — это дом
    bh = int(.07 * W); band = soft[hz - bh:, :, 2]; ridge = np.zeros((hz, W), np.uint8)                      # горы: тёмная полоса, растущая от горизонта; в красном они отделены от неба
    lo, hi = np.median(band[-4:][pr[hz - 4:] == 0]), np.median(band[:4][pr[hz - bh:hz - bh + 4] == 0]); ridge[hz - bh:] = band < lo + .3 * (hi - lo)
    n, lab, _, _ = cv2.connectedComponentsWithStats(ridge, connectivity=4); hill = np.isin(lab, [v for v in np.unique(lab[-1]) if v]) & (pr == 0); m[hill] = cv2.GC_FGD
    if (m == cv2.GC_PR_FGD).any(): cv2.grabCut(top, m, None, np.zeros((1, 65)), np.zeros((1, 65)), 3, cv2.GC_INIT_WITH_MASK)
    sky = ((m == 0) | (m == 2)).astype(np.uint8); n, lab, st, _ = cv2.connectedComponentsWithStats(sky, connectivity=4); keep = np.unique(lab[0]); sky = (np.isin(lab, keep) & (sky > 0)).astype(np.float32)
    # просвет у горизонта сводим к нулю: горы и дальние дома остаются как были
    y = np.arange(hz, dtype=np.float32); t = np.clip((hz - y) / (.62 * W if tall else .45 * W * .56), 0, 1)[:, None]
    A = cv2.GaussianBlur(sky, (0, 0), .8)
    f = (top.astype(np.float32) / 255) ** 2.2; L = f @ np.array([.07, .72, .21], np.float32); M = np.exp(np.log(L[sky > 0] + 1e-4).mean()) if (sky > 0).any() else .1
    want = .150 * (1 - t) ** 1.5 + .028                                                       # светлая полоса у горизонта, густая синева вверху
    Lk = want * np.clip(L / M, .2, 5) ** .62; w = np.clip(1 - t / .4, 0, 1) ** 1.4; tint = np.stack([2.05 - .95 * w, .92 + 0 * t, .58 + .82 * w], -1); tint = tint / (tint @ np.array([.07, .72, .21], np.float32))[..., None]
    g = Lk[..., None] * (.80 * tint + .20 * f / np.maximum(L, 1e-4)[..., None]); o = f * (1 - A[..., None]) + g * A[..., None]
    im[:hz] = np.clip(o, 0, 1) ** (1 / 2.2) * 255 + .5 + (np.random.default_rng(i).random(o.shape) - .5) * .9
    cv2.imencode('.png', im)[1].tofile(os.path.join(out, os.path.basename(src))); return i
if __name__ == '__main__':
    os.makedirs(sys.argv[1], exist_ok=True)
    with ProcessPoolExecutor(4) as ex: print(len(list(ex.map(one, [(s, sys.argv[1], sys.argv[2] == '1') for s in sys.argv[3:]]))), 'кадров')
