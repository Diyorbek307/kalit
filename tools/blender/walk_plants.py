# -*- coding: utf-8 -*-
"""Прогулка: лаванда и злаки настоящей геометрией. Оболочки для них не годятся: травинки тоньше точки глубины.
blend=сцена out=plants.npz [keep=.45 доля мелких частей, остальное чуть крупнее]. Дальше tools/blender/walk_plants_bake.py красит кусты по снятым панорамам."""
import bpy, sys, re, numpy as np
a = dict(q.split('=', 1) for q in sys.argv[sys.argv.index('--') + 1:]); keep = float(a.get('keep', .45)); rng = np.random.default_rng(3)
bpy.ops.wm.open_mainfile(filepath=a['blend'], load_ui=False)
KIND = {'blades': 'g', 'plumes': 'g', 'stems': 'g', 'blades.001': 'h', 'plumes.001': 'h', 'stems.001': 'h', 'flowers': 'l', 'leaves.003': 'l', 'stems.002': 'l'}; THIN = ('plumes', 'plumes.001', 'flowers')


def light(me):
    v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', t); t = t.reshape(-1, 3)
    if me.name in THIN:                                          # отдельные лепестки и колоски: часть убираем, оставшиеся увеличиваем
        p = np.arange(len(v))
        while True:
            q = p.copy(); m = p[t].min(1); [np.minimum.at(q, t[:, i], m) for i in range(3)]; q = q[q]
            if (q == p).all(): break
            p = q
        u, ix = np.unique(p, return_inverse=True); n = np.bincount(ix); c = np.stack([np.bincount(ix, v[:, i]) / n for i in range(3)], 1); on = rng.random(len(u)) < keep; v = c[ix] + (v - c[ix]) * keep ** -.33; t = t[on[ix[t[:, 0]]]]
    u, ix = np.unique(t, return_inverse=True); return v[u], ix.reshape(-1, 3)


G, out = {}, {}
for ob in bpy.context.view_layer.objects:
    if ob.type != 'MESH' or ob.name.startswith('PRX_') or not ob.get('leaf') or ob.data.name not in KIND: continue
    k = KIND[ob.data.name]; M = np.array(ob.matrix_world); G.setdefault(k, {}).setdefault(ob.data.name, []).append((M, ob.data))
for k, parts in G.items():
    n = {len(q) for q in parts.values()}; assert len(n) == 1, (k, n); names = sorted(parts); first = parts[names[0]]
    V, I, P, off = [], [], [], 0
    for j, nm in enumerate(names):                               # части одного куста — в координатах первой части
        v, t = light(parts[nm][0][1]); near = min(parts[nm], key=lambda q: np.linalg.norm(q[0][:3, 3] - first[0][0][:3, 3])); R = np.linalg.inv(first[0][0]) @ near[0]; v = v @ R[:3, :3].T + R[:3, 3]; V.append(v); I.append(t + off); P.append(np.full(len(v), j)); off += len(v)
    out[k + '_v'], out[k + '_i'], out[k + '_p'], out[k + '_m'] = np.concatenate(V).astype(np.float32), np.concatenate(I).astype(np.uint32), np.concatenate(P).astype(np.uint8), np.array([q[0] for q in first], np.float32); print('куст', k, names, len(first), 'вершин', off, 'треугольников', sum(map(len, I)))
np.savez(a['out'], **out)
