# -*- coding: utf-8 -*-
"""Монтаж ролика: python montage.py папка_кадров музыка.wav выход.mp4 [черновик=1]
Порядок ракурсов, мягкие склейки, подписи, лёгкая доводка цвета. Нет кадров ракурса — он пропускается с предупреждением."""
import sys, glob, os, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
D, MUS, OUT = sys.argv[1:4]; DR = len(sys.argv) > 4; W, H = {'1': (960, 540), '720': (1280, 720)}.get(sys.argv[4]) if DR else (1920, 1080); FPS, X = 24, 12
CUT = [('a_drone', ''), ('b_corner', ''), ('g_detail', ''), ('c_rise', ''), ('d_road', ''), ('e_walk', ''), ('f_entry', ''), ('h1_all', 'Прихожая'), ('h2_kons', ''), ('l1_all', 'Гостиная'), ('l2_side', ''), ('l3_close', ''), ('k1_all', 'Кухня'), ('k2_side', ''), ('m1_all', 'Спальня'), ('m2_side', ''), ('b1_all', 'Ванная'), ('b2_tub', ''), ('h_final', '')]
LIM = {'f_entry': 72}                                                      # сколько кадров брать из ракурса
F = 'C:/Windows/Fonts/'; ease = lambda u: (lambda q: q * q * (3 - 2 * q))(min(1, max(0, u)))
def text(s, size, sp, cx=None, x=None, y=0, font='georgia.ttf'):          # подпись с разрядкой: слой прозрачности 0..1
    k = W / 1920; f = ImageFont.truetype(F + font, round(size * k)); ws = [f.getlength(c) + sp * k for c in s]; w = sum(ws) - sp * k; m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m); p = (cx * W - w / 2) if cx is not None else x * k
    for c, q in zip(s, ws): d.text((p, y * k), c, fill=255, font=f); p += q
    return np.asarray(m, np.float32)[..., None] / 255, np.asarray(m.filter(ImageFilter.GaussianBlur(9 * k)), np.float32)[..., None] / 255
yy, xx = np.mgrid[0:H, 0:W]; VG = (1 - .16 * np.clip(((xx / W - .5) ** 2 + (yy / H - .5) ** 2) * 2.2 - .18, 0, 1)).astype(np.float32)[..., None]
def frame(f):
    im = Image.open(f).convert('RGB'); im = im.resize((W, H), 3) if im.size != (W, H) else im; im = im.filter(ImageFilter.UnsharpMask(1.1, 45, 2)); return np.asarray(im, np.float32) / 255 * VG
def over(a, t, al, sh=.55):
    m, g = t; a = a * (1 - g * sh * al); return a * (1 - m * al) + np.array([.98, .96, .92], np.float32) * m * al
T1, T2 = text('KALIT RESIDENCE', 74, 22, cx=.5, y=470), text('Современный жилой дом', 32, 6, cx=.5, y=585)
seq = [(n, t, sorted(glob.glob('%s/%s_*.png' % (D, n)))[:LIM.get(n)]) for n, t in CUT]
for n, t, q in seq:
    if not q: print('НЕТ КАДРОВ', n)
seq = [(n, text(t, 40, 6, x=110, y=950) if t else None, q) for n, t, q in seq if q]; tot = sum(len(q) for _, _, q in seq) - X * (len(seq) - 1); print('кадров', tot, 'секунд', round(tot / FPS, 1))
ff = subprocess.Popen(['C:/ffmpeg/bin/ffmpeg.exe', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-i', MUS, '-t', '%.3f' % (tot / FPS), '-af', 'loudnorm=I=-16:TP=-1.5,afade=t=out:st=%.2f:d=3' % (tot / FPS - 3), '-c:v', 'libx264', '-preset', 'veryfast' if DR else 'slow', '-crf', '17', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
def shot(k, i):
    n, lab, q = seq[k]; a = frame(q[i]); L = len(q)
    if n[1] == '_' and n[0] in 'abgh':                                      # съёмка с высоты: убираем белёсость
        a = np.clip((a - .07) / .93, 0, 1) ** 1.16; y = a.mean(2, keepdims=True); a = np.clip(y + (a - y) * 1.16, 0, 1)
    if lab: a = over(a, lab, ease((i - 14) / 16) * ease((L - 20 - i) / 16))
    if k == 0:
        al = ease((i - 22) / 22) * ease((L - 16 - i) / 18); a = a * (1 - .5 * al); a = over(a, T1, al); a = a if al == 0 else over(a, T2, ease((i - 34) / 22) * ease((L - 16 - i) / 18)); a = a * ease((i + 1) / 20)
    if k == len(seq) - 1:
        al = ease((i - L + 66) / 26); a = a * (1 - .55 * al); a = over(a, T1, al); a = a * ease((L - i) / 14)
    return a
g = 0; pv = []
for k, (n, _, q) in enumerate(seq):
    L = len(q); s = X if k else 0
    for i in range(s, L):
        if k < len(seq) - 1 and i >= L - X: u = ease((i - L + X + .5) / X); a = shot(k, i) * (1 - u) + shot(k + 1, i - L + X) * u
        else: a = shot(k, i)
        ff.stdin.write((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8).tobytes()); g += 1
ff.stdin.close(); assert ff.wait() == 0; print('готово', g, OUT)
