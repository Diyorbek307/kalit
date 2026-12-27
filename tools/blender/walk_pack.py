# -*- coding: utf-8 -*-
"""python walk_pack.py <папка прогулки> …: mesh.bin → mesh.bin.gz вдвое меньше. Соседние треугольники и точки ставятся рядом, хранится разница между ними.
Браузер (walk.js, unpack) собирает из этого обычный mesh.bin."""
import sys, gzip, struct, os, numpy as np
def morton(q):
    r = np.zeros(len(q), np.uint64)
    for a in range(3):
        x = q[:, a].astype(np.uint64)
        for s, m in ((32, 0x1f00000000ffff), (16, 0x1f0000ff0000ff), (8, 0x100f00f00f00f00f), (4, 0x10c30c30c30c30c3), (2, 0x1249249249249249)): x = (x | x << np.uint64(s)) & np.uint64(m)
        r |= x << np.uint64(a)
    return r
def planes(x): return np.ascontiguousarray(x).view(np.uint8).reshape(len(x), -1).T.tobytes()
for D in sys.argv[1:]:
    b = open(f'{D}/mesh.bin', 'rb').read(); nv, ni = struct.unpack_from('<II', b, 4); o = 28; V = np.frombuffer(b, '<u2', nv * 3, o).reshape(-1, 3); o += nv * 6; o += -o % 4; I = np.frombuffer(b, '<u4', ni, o).reshape(-1, 3); e = o + ni * 4; tail = b[e:]; nl = struct.unpack_from('<I', tail, 4)[0] if tail[:4] == b'LEAF' else 0
    c = V[I].astype(np.uint32).sum(1) // 3; k = (ni - nl) // 3; T = np.concatenate([I[:k][np.argsort(morton(c[:k]), kind='stable')], I[k:][np.argsort(morton(c[k:]), kind='stable')]])
    f = T.ravel(); u, first, inv = np.unique(f, return_index=True, return_inverse=True); order = np.argsort(first); rank = np.empty(len(u), np.int64); rank[order] = np.arange(len(u)); J = rank[inv.ravel()]; W = V[u[order]]   # точки — в порядке первого появления
    hw = np.maximum.accumulate(np.concatenate([[-1], J[:-1]])) + 1; code = (hw - J).astype('<u4')      # 0 — новая точка, иначе сколько точек назад
    # разница по каждой оси по модулю 65536, знак — в младшем бите
    dv = (np.diff(np.concatenate([np.zeros((1, 3), '<u2'), W]).astype(np.int64), axis=0) & 0xffff); s = np.where(dv >= 32768, dv - 65536, dv); zz = (((s << 1) ^ (s >> 63)) & 0xffff).astype('<u2')
    r = b'PACK' + struct.pack('<III', len(W), ni, nl) + b[12:28] + b''.join(planes(zz[:, a:a + 1]) for a in range(3)) + planes(code[:, None])
    gzip.GzipFile(f'{D}/mesh.bin.gz', 'wb', 9, mtime=0).write(r); print(D, 'точек', nv, '→', len(W), 'МБ', round(os.path.getsize(f'{D}/mesh.bin.gz') / 1e6, 1))
