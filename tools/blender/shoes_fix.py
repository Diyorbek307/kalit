# -*- coding: utf-8 -*-
"""Обувь Стива: сиреневая мягкая → тёмная кожа. python shoes_fix.py <папка спрайтов> <куда> [номера через запятую]
Маску ищем на ровном свете (vNN): внизу клетки красный выше зелёного — это ботинок. Ту же маску кладём на солнечный кадр sNN. Светлая подошва остаётся светлой."""
import sys, os, glob, json, numpy as np, cv2
from PIL import Image
src, out = sys.argv[1:3]; only = sys.argv[3].split(',') if len(sys.argv) > 3 else None; os.makedirs(out, exist_ok=True); PH = json.load(open(os.path.join(src, 'm.json')))['ph']
for p in sorted(glob.glob(os.path.join(src, 'v*.webp'))):
    i = os.path.basename(p)[1:3]
    if only and i not in only: continue
    V, X = (np.array(Image.open(os.path.join(src, c + i + '.webp')).convert('RGBA')).astype(np.float32) for c in 'vs'); r, g, b, al = (V[..., q] for q in range(4)); y = (np.arange(V.shape[0]) % PH) / PH
    k = np.clip(((r - g) / np.maximum(g, 12) + .03) / .04, 0, 1) * np.clip((y[:, None] - .855) / .02, 0, 1) * (al > 8); k = cv2.morphologyEx(k, cv2.MORPH_CLOSE, np.ones((13, 13), np.uint8)) * (al > 8); k = cv2.GaussianBlur(k, (0, 0), 1.2)[..., None]
    w = np.clip(((r * .3 + g * .59 + b * .11) / 255 - .70) / .10, 0, 1)
    for x, c in ((V, 'v'), (X, 's')):
        l = (x[..., 0] * .3 + x[..., 1] * .59 + x[..., 2] * .11) / 255; d = l - cv2.GaussianBlur(l, (0, 0), 6); n = np.clip((l ** 1.35 * .42 + d * .6) * (1 - w) + l * .86 * w, .02, 1)[..., None] * 255 * np.array([1.05, .99, .94], np.float32)
        x[..., :3] = x[..., :3] * (1 - k) + n * k; Image.fromarray(np.clip(x, 0, 255).astype(np.uint8)).save(os.path.join(out, c + i + '.webp'), quality=90, method=4)
