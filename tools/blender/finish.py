# -*- coding: utf-8 -*-
"""Доводка кадра как у фотографа: мягкое свечение окон и ламп, лёгкая виньетка, резкость. python finish.py вход.png выход.jpg"""
import sys, cv2, numpy as np
src, dst = sys.argv[1:3]
im = cv2.imdecode(np.fromfile(src, np.uint8), cv2.IMREAD_COLOR).astype(np.float32) / 255
h, w = im.shape[:2]
hot = np.clip((im - .86) / .14, 0, 1) ** 2 * im
gl = sum(cv2.GaussianBlur(hot, (0, 0), w * s) * k for s, k in ((.004, .10), (.014, .07), (.04, .05)))
im = 1 - (1 - im) * (1 - np.clip(gl, 0, 1))
y, x = np.mgrid[0:h, 0:w].astype(np.float32)
r2 = ((x / w - .5) ** 2 + (y / h - .5) ** 2) / .5
im *= (1 - .10 * r2 ** 1.3)[..., None]
im = np.clip(im + (im - cv2.GaussianBlur(im, (0, 0), 1.1)) * .35, 0, 1)
im += np.random.default_rng(1).normal(0, .0045, (h, w, 1)).astype(np.float32)       # едва заметное зерно снимает «пластик»
cv2.imencode('.jpg', (np.clip(im, 0, 1) * 255 + .5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 94])[1].tofile(dst)
