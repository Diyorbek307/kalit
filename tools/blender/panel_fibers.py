# -*- coding: utf-8 -*-
"""Плетёное панно: в модели карта цвета с крупными пикселями. Сглаживает её и рисует волокна вдоль прядей (LIC).
python -I panel_fibers.py <y3d_arched_panel.glb> <папка для карт>"""
import sys, json, struct, cv2, numpy as np
f = open(sys.argv[1], 'rb'); f.read(12); n, _ = struct.unpack('<II', f.read(8)); j = json.loads(f.read(n)); f.read(8); b = f.read()
v = j['bufferViews'][j['images'][3]['bufferView']]; o = v.get('byteOffset', 0)
im = cv2.imdecode(np.frombuffer(b[o:o + v['byteLength']], np.uint8), cv2.IMREAD_COLOR).astype(np.float32) / 255
N = 4096
low = cv2.resize(cv2.GaussianBlur(im, (0, 0), 3.2), (N, N), interpolation=cv2.INTER_CUBIC)
g = cv2.cvtColor(cv2.resize(cv2.GaussianBlur(im, (0, 0), 5), (1024, 1024), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=5), cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=5)
B = lambda x: cv2.GaussianBlur(x, (0, 0), 9)
jxx, jyy, jxy = B(gx * gx), B(gy * gy), B(gx * gy)
th = .5 * np.arctan2(2 * jxy, jxx - jyy) + np.pi / 2                 # направление пряди: поперёк перепада тона
weak = (jxx + jyy) < 1e-4
th[weak] = np.pi / 2
vx, vy = np.cos(th), np.sin(th)
s = np.sign(vy); s[s == 0] = 1
vx, vy = (cv2.resize(c * s, (N, N), interpolation=cv2.INTER_LINEAR) for c in (vx, vy))
rng = np.random.default_rng(3)
noise = cv2.GaussianBlur(rng.normal(0, 1, (N, N)).astype(np.float32), (0, 0), 1.3)
y0, x0 = np.mgrid[0:N, 0:N].astype(np.float32)
acc = noise.copy(); k = 1
for d in (1, -1):
    x, y = x0.copy(), y0.copy()
    for i in range(22):
        ax, ay = cv2.remap(vx, x, y, cv2.INTER_NEAREST, borderMode=cv2.BORDER_REFLECT), cv2.remap(vy, x, y, cv2.INTER_NEAREST, borderMode=cv2.BORDER_REFLECT)
        x += ax * 3 * d; y += ay * 3 * d
        acc += cv2.remap(noise, x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); k += 1
fib = acc / k; fib /= fib.std() + 1e-6
fib = np.clip(fib, -2.5, 2.5)
col = np.clip(low * (1 + .13 * fib[..., None]), 0, 1)
cv2.imencode('.jpg', (col * 255).astype(np.uint8), [1, 94])[1].tofile(sys.argv[2] + '/panel_color.jpg')
cv2.imencode('.jpg', ((fib / 5 + .5) * 255).astype(np.uint8), [1, 94])[1].tofile(sys.argv[2] + '/panel_height.jpg')
print('ok')
