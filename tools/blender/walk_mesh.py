# -*- coding: utf-8 -*-
"""Облегчённая геометрия сцены для прогулки: только форма, цвет придёт из снимков. run.ps1 walk_mesh.py <лог> blend=… out=mesh.bin [cap=30000 keep=3000 rad=,x,z,r]
Формат: 'KWM1', число вершин, число индексов, шаг (м), сдвиг xyz; int16 xyz (план x, y вверх, z), uint32 индексы."""
import bpy, sys, struct, math, numpy as np
a = dict(x.split('=', 1) for x in sys.argv[sys.argv.index('--') + 1:]); bpy.ops.wm.open_mainfile(filepath=a['blend'], use_scripts=False)
CAP, KEEP = int(a.get('cap', 24000)), int(a.get('keep', 2500)); SKIP = tuple(a.get('skip', 'Glass_,SGl').split(',')); box = [float(v) for v in a['box'].split(',')] if a.get('box') else None
sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); cache = {}; Vs, Is, Hs, off, tot0 = [], [], [], 0, 0; big = []
def tris(me):
    me.calc_loop_triangles(); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', t); return v.reshape(-1, 3), t.reshape(-1, 3)
def light(ob):
    k = (ob.data.name, bool(ob.modifiers)) if not ob.modifiers else ob.name
    if k in cache:
        return cache[k]
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); gl = [i for i, m in enumerate(me.materials) if m and m.name.split('.')[0] in ('glass', 'wglass', 'rglass', 'car_glass')]
    if gl:                                                           # стёкла не нужны: сквозь них видно то, что за ними
        import bmesh
        b = bmesh.new(); b.from_mesh(me); bmesh.ops.delete(b, geom=[f for f in b.faces if f.material_index in gl], context='FACES'); b.to_mesh(me); b.free(); print('стекло снято', ob.name)
    v, t = tris(me); n = len(t); tw = float(a.get('twig', 0)) / max(ob.matrix_world.to_scale())
    if tw and ob.name.startswith('PRX_Tree') and ob.data.name.split('.')[0] != 'PRX' and n:   # тонкие веточки сидят внутри оболочки листвы: браузер и так находит их по глубине
        lb = np.arange(len(v))
        for _ in range(4000):
            lo_ = lb[t].min(1); nb = lb.copy(); [np.minimum.at(nb, t[:, i], lo_) for i in range(3)]; nb = nb[nb]
            if (nb == lb).all(): break
            lb = nb
        q_, inv = np.unique(lb[t[:, 0]], return_inverse=True); ar = np.bincount(inv, np.linalg.norm(np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]), axis=1) / 2); l0 = np.full((len(q_), 3), 1e9); h0 = -l0
        for i in range(3): np.minimum.at(l0, inv, v[t[:, i]]); np.maximum.at(h0, inv, v[t[:, i]])
        dm = ar / (math.pi * np.maximum(np.linalg.norm(h0 - l0, axis=1), 1e-6)); keep_ = (dm > tw)[inv]; print('ветки', ob.name, 'частей', len(q_), 'граней', n, '→', int(keep_.sum())); t = t[keep_]
        if len(t):
            u_, i_ = np.unique(t, return_inverse=True); v, t = v[u_], i_.reshape(-1, 3); me = bpy.data.meshes.new('tw'); me.from_pydata(v.tolist(), [], t.tolist()); n = len(t)
    if n > KEEP:                                                     # каждый материал сжимаем отдельно и сверяем с оригиналом: не дальше 4 мм
        import bmesh
        from mathutils.bvhtree import BVHTree
        from mathutils import Vector
        mi = np.empty(n, np.int32); me.loop_triangles.foreach_get('material_index', mi); sc_ = max(ob.matrix_world.to_scale()); vs_, ts_, o_ = [], [], 0; rng = np.random.default_rng(1)
        for m_ in np.unique(mi):
            tt = t[mi == m_]; u_, inv = np.unique(tt, return_inverse=True); pv, pt = v[u_], inv.reshape(-1, 3)
            if len(pt) > KEEP // 3:
                p_ = bpy.data.meshes.new('part'); p_.from_pydata(pv.tolist(), [], pt.tolist()); b = bmesh.new(); b.from_mesh(p_); bmesh.ops.remove_doubles(b, verts=b.verts, dist=.0002 / sc_); b.to_mesh(p_); b.free()
                w0 = len(p_.polygons); goal = min(CAP, KEEP / 3 + len(pt) * float(a.get('ratio', .15))); smp = pv[rng.integers(0, len(pv), 1500)]
                tmp = bpy.data.objects.new('tmp', p_); sc.collection.objects.link(tmp); mod = tmp.modifiers.new('d', 'DECIMATE'); r_ = min(1, goal / max(w0, 1))
                while True:
                    mod.ratio = r_; bpy.context.view_layer.update(); mm = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get())); qv, qt = tris(mm)
                    tr_ = BVHTree.FromPolygons(qv.tolist(), qt.tolist()); far = np.percentile([(tr_.find_nearest(Vector(x))[3] or 0) * sc_ for x in smp], 98) if len(qt) else 9
                    if far < (float(a.get('ptol', .12)) if ob.name.startswith('PRX_') else .012 if ob.name.startswith('Hum') else float(a.get('tol', .004))) or r_ >= 1 or len(qt) > 90000:
                        break
                    r_ = min(1, r_ * 2)
                pv, pt = qv, qt; bpy.data.objects.remove(tmp)
            vs_.append(pv); ts_.append(pt + o_); o_ += len(pv)
        v, t = np.concatenate(vs_), np.concatenate(ts_)
    cache[k] = (v, t, n); return cache[k]
for ob in list(bpy.context.view_layer.objects):                    # только то, что стоит в сцене, без заготовок
    if ob.type not in ('MESH', 'CURVE', 'FONT') or ob.get('leaf') or (ob.hide_render and not ob.name.startswith('PRX_')) or not ob.visible_camera or ob.name.startswith(SKIP):
        continue
    v, t, n = light(ob)
    if not len(t):
        continue
    M = np.array(ob.matrix_world); w = v @ M[:3, :3].T + M[:3, 3]; w = np.stack([w[:, 0], w[:, 2], -w[:, 1]], 1)
    if box and (w[:, 0].min() > box[1] or w[:, 0].max() < box[0] or w[:, 2].min() > box[3] or w[:, 2].max() < box[2]):
        continue
    hl = ob.name.startswith('PRX_') and ob.data.name.split('.')[0] == 'PRX'    # оболочка листвы: чуть раздуваем, чтобы листья не торчали наружу; браузер ищет их внутри
    if hl:
        fn = np.cross(w[t[:, 1]] - w[t[:, 0]], w[t[:, 2]] - w[t[:, 0]]); vn = np.zeros_like(w); [np.add.at(vn, t[:, i], fn) for i in range(3)]; w = w + vn / np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-9) * (.12 if ob.name.startswith('PRX_Tree') else .04)
    Hs.append(np.full(len(t), hl)); tot0 += n; Vs.append(w); Is.append(t + off); off += len(w); big.append((len(t), n, ob.name))
V, I, HL = np.concatenate(Vs), np.concatenate(Is), np.concatenate(Hs)
if a.get('clip'):                                                    # улица: дальше clip метров от точки (0,-3) всё лежит на дальней сфере
    R_ = float(a['clip']); c0 = np.array([0, -3]); out_ = (np.abs(V[:, [0, 2]] - c0) > R_)
    dead = np.zeros(len(I), bool)
    for ax, sg in ((0, 1), (0, -1), (1, 1), (1, -1)):
        dead |= ((V[:, 0 if ax == 0 else 2] - c0[ax]) * sg > R_)[I].all(1)
    I = I[~dead]; HL = HL[~dead]; cut = out_.any(1)[I].any(1) & ~HL; import bmesh; b = bmesh.new(); T_ = V[I[cut]].reshape(-1, 3); vv = [b.verts.new(p) for p in T_.tolist()]
    for i in range(0, len(vv), 3):
        b.faces.new(vv[i:i + 3])
    for co, no in (((R_, 0, 0), (1, 0, 0)), ((-R_, 0, 0), (-1, 0, 0)), ((0, 0, R_ - 3), (0, 0, 1)), ((0, 0, -R_ - 3), (0, 0, -1))):
        bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=co, plane_no=no, clear_outer=True)
    bmesh.ops.triangulate(b, faces=b.faces[:]); m_ = bpy.data.meshes.new('cut'); b.to_mesh(m_); b.free(); cv, ct = tris(m_); I = np.concatenate([I[~cut], ct + len(V)]); HL = np.concatenate([HL[~cut], np.zeros(len(ct), bool)]); V = np.concatenate([V, cv]); us, inv = np.unique(I, return_inverse=True); V, I = V[us], inv.reshape(-1, 3)
lo, hi = V.min(0), V.max(0); st = max(.0005, float((hi - lo).max()) / 65000); q = np.round((V - lo) / st).astype(np.int64)
u, inv = np.unique(q[:, 0] << 34 | q[:, 1] << 17 | q[:, 2], return_inverse=True); q = np.stack([u >> 34, (u >> 17) & 131071, u & 131071], 1); I = inv.reshape(-1)[I]; ok_ = (I[:, 0] != I[:, 1]) & (I[:, 1] != I[:, 2]) & (I[:, 0] != I[:, 2]); I, HL = I[ok_], HL[ok_]; I = np.concatenate([I[~HL], I[HL]]); print('листва: треугольников', int(HL.sum()))
with open(a['out'], 'wb') as f:
    f.write(b'KWM1' + struct.pack('<II4f', len(q), I.size, st, *map(float, lo)) + q.astype('<u2').tobytes()); f.write(b'\0' * (-f.tell() % 4)); f.write(I.astype('<u4').tobytes() + b'LEAF' + struct.pack('<I', int(HL.sum()) * 3))
import gzip; open(a['out'] + '.gz', 'wb').write(gzip.compress(open(a['out'], 'rb').read(), 9))
big.sort(reverse=True); print('исходно %.2f млн, стало %.2f млн треугольников, вершин %d, шаг %.2f мм' % (tot0 / 1e6, len(I) / 1e6, len(q), st * 1000), big[:8])
