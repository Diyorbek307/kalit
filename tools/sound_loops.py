# -*- coding: utf-8 -*-
"""Записи улицы (CC0, bigsoundbank.com) → петли для прогулки: web/walk/sound. Начало и конец вплетены друг в друга, поэтому стыка не слышно.
Петля в файле лежит с 0.2 с, длина в sound.json."""
import subprocess, json, os, numpy as np
FF, I, O, SR = 'C:/ffmpeg/bin/ffmpeg', 'assets-inbox/sounds/', 'web/walk/sound/', 44100; os.makedirs(O, exist_ok=True); J = {}
box = lambda v, n: np.convolve(np.add.reduceat(v, np.arange(0, len(v), 100)), np.ones(max(1, n // 100)), 'same')   # огибающая, шаг 100 отсчётов
rd = lambda f, ss=0, t=999, ch=2: np.frombuffer(subprocess.run([FF, '-v', 'error', '-ss', str(ss), '-t', str(t), '-i', I + f + '.mp3', '-f', 'f32le', '-ac', str(ch), '-ar', str(SR), '-'], capture_output=True, check=True).stdout, np.float32).reshape(-1, ch).astype(np.float64)
def wr(n, x, q='112k'): subprocess.run([FF, '-v', 'error', '-y', '-f', 'f32le', '-ac', str(x.shape[1]), '-ar', str(SR), '-i', '-', '-b:a', q, O + n + '.mp3'], input=x.astype(np.float32).tobytes(), check=True)
def soft(x, db): x = x * 10 ** (db / 20) / np.sqrt((x ** 2).mean()); return np.tanh(x * 1.2) / 1.2     # ровная громкость, пики мягко прижаты
for n, f, ss, L, db in (('traffic', '0608', 2, 60, -24), ('birds', '2457', 2, 60, -27), ('wind', '0659', 15, 70, -24), ('room', '2387', 15, 34, -34)):
    x = rd(f, ss, L + 4); k = 4 * SR; N = L * SR; assert len(x) >= N + k - 200, (n, len(x) / SR); x = np.pad(x, ((0, max(0, N + k - len(x))), (0, 0))); w = np.sin(np.linspace(0, np.pi / 2, k))[:, None]
    y = x[:N].copy(); y[:k] = x[:k] * w + x[N:N + k] * w[::-1]; y = soft(y, db); wr(n, np.vstack([y[-int(.2 * SR):], y, y[:int(.4 * SR)]])); J[n] = L
x = rd('0388', 8, 16, 1); e = box(x[:, 0] ** 2, SR // 2); p = int(e.argmax()) * 100; w = np.minimum(1, np.minimum(np.arange(len(x)) / (2 * SR), (len(x) - np.arange(len(x))) / (3 * SR)))[:, None]; wr('car', soft(x * w, -20)); J['car_peak'] = round(p / SR, 2)
x = rd('0514', ch=1); f = np.fft.rfft(x[:, 0]); f[np.fft.rfftfreq(len(x), 1 / SR) < 90] = 0; x = np.fft.irfft(f, len(x))[:, None]; x = soft(x, -28); wr('steps', x)
e = box(np.abs(x[:, 0]), 900); P = []
while len(P) < 13:
    i = int(e.argmax()); P.append(i * 100 / SR); e[max(0, i - 220):i + 220] = 0
J['steps'] = [round(max(0, q - .06), 2) for q in sorted(P) if q < len(x) / SR - .5]; json.dump(J, open(O + 'sound.json', 'w')); print(J); print({f: os.path.getsize(O + f) // 1024 for f in os.listdir(O)})
