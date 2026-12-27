# -*- coding: utf-8 -*-
"""python walk_plants_mask.py <plants keep=1.npz> <папка с NN_d.png> <папка прогулки>: вписывает каждую травинку в глубину с запасом в точку,
чтобы колоски со снимка не печатались на плитке за ними."""
import sys, json, numpy as np, cv2
from concurrent.futures import ProcessPoolExecutor
d = np.load(sys.argv[1]); SRC, D = sys.argv[2:4]; A = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1]], np.float64)
def one(n):
    f = f'{SRC}/{n["i"]:02d}_d.png'; p = cv2.imread(f, -1); z = p[..., 2].astype(np.float32) * 256 + p[..., 1]; H, W = z.shape; c = np.array([n['x'], n['h'], n['z']]); q = np.zeros((H, W), np.float32)
    for k in 'ghl':
        v = d[k + '_v']; e = d[k + '_i'].reshape(-1, 3); v = np.concatenate([v, v[e].mean(1), v[e[:, :2]].mean(1), v[e[:, 1:]].mean(1)])
        for m in d[k + '_m']:
            m = A @ m
            if np.hypot(*(m[[0, 2], 3] - c[[0, 2]])) > 16: continue
            r = v @ m[:3, :3].T + m[:3, 3] - c; l = np.linalg.norm(r, axis=1); r /= l[:, None]; x = ((np.arctan2(r[:, 0], -r[:, 2]) / 2 / np.pi + .5) * W).astype(int) % W; y = np.clip(((.5 - np.arcsin(r[:, 1]) / np.pi) * H).astype(int), 0, H - 1); np.maximum.at(q, (y, x), np.minimum(.25 / l * 65535, 65535))
    q = cv2.dilate(q, np.ones((3, 3), np.uint8)); s = q > z * 1.02; z[s] = q[s]; z = z.astype(np.uint16); cv2.imwrite(f'{D}/{n["i"]:02d}_d.png', np.dstack([np.zeros((H, W), np.uint8), (z & 255).astype(np.uint8), (z >> 8).astype(np.uint8)])); return round(float(s.mean() * 100), 1)
if __name__ == '__main__':
    with ProcessPoolExecutor(5) as ex: print('вписано, % кадра', list(ex.map(one, json.load(open(f'{D}/scene.json', encoding='utf-8'))['nodes'])))
