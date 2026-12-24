# -*- coding: utf-8 -*-
"""Упрощение mesh.bin по расстоянию от места прогулки: чем дальше, тем крупнее сетка вершин. python walk_lod.py вход выход x0 x1 z0 z1 [доля=.0025]"""
import sys, struct, numpy as np
b = open(sys.argv[1], 'rb').read(); nv, ni = struct.unpack_from('<II', b, 4); st, *lo = struct.unpack_from('<4f', b, 12); V = np.frombuffer(b, '<u2', nv * 3, 28).reshape(-1, 3); I = np.frombuffer(b, '<u4', ni, (28 + nv * 6 + 3) // 4 * 4).reshape(-1, 3)
x0, x1, z0, z1 = map(float, sys.argv[3:7]); k = float(sys.argv[7]) if len(sys.argv) > 7 else .0025; P = V * st + np.array(lo)
d = np.sqrt(np.maximum(0, np.maximum(x0 - P[:, 0], P[:, 0] - x1)) ** 2 + np.maximum(0, np.maximum(z0 - P[:, 2], P[:, 2] - z1)) ** 2 + np.maximum(0, P[:, 1] - 2) ** 2)
n = 2 ** np.clip(np.floor(np.log2(np.maximum(d * k / st, 1))), 0, 7).astype(int); q = np.minimum((np.round(V / n[:, None]) * n[:, None]).astype(np.int64), 65535)
u, inv = np.unique(q[:, 0] << 34 | q[:, 1] << 17 | q[:, 2], return_inverse=True); I = inv.reshape(-1)[I]; I = I[(I[:, 0] != I[:, 1]) & (I[:, 1] != I[:, 2]) & (I[:, 0] != I[:, 2])]
I = I[np.unique(np.sort(I, 1), axis=0, return_index=True)[1]]; us, inv = np.unique(I, return_inverse=True); u = u[us]; I = inv.reshape(-1, 3); Q = np.stack([u >> 34, (u >> 17) & 131071, u & 131071], 1)
with open(sys.argv[2], 'wb') as f:
    f.write(b'KWM1' + struct.pack('<II4f', len(Q), I.size, st, *lo) + Q.astype('<u2').tobytes()); f.write(b'\0' * (-f.tell() % 4)); f.write(I.astype('<u4').tobytes())
print('%.2f -> %.2f млн треугольников, вершин %d' % (ni / 3e6, len(I) / 1e6, len(Q)))
