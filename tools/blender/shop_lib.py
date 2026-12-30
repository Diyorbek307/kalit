# -*- coding: utf-8 -*-
"""Настоящие книги, гортензии и тюльпаны одной библиотекой. run.ps1 shop_lib.py <лог> inbox=…/assets-inbox out=lib.blend png=проба.png
Книги: Poly Haven decorative_book_set_01 (CC0). Цветы: BlenderKit (royalty free), только для снимков, файлы не раздаём."""
import bpy, sys, os, glob, math, numpy as np
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree
a = dict(x.split('=', 1) for x in sys.argv[sys.argv.index('--') + 1:]); INB = a['inbox']; bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def pull(f, want=None):
    with bpy.data.libraries.load(f, link=False) as (s, t): t.objects = [n for n in s.objects if want is None or want(n)]
    q = [o for o in t.objects if o and o.type == 'MESH']; [sc.collection.objects.link(o) for o in q]; bpy.context.view_layer.update(); return q
def bake(o, name):
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()), preserve_all_data_layers=True, depsgraph=bpy.context.evaluated_depsgraph_get()); me.transform(Matrix.LocRotScale(None, o.rotation_euler, o.scale)); me.name = name; return me
def small(mx):
    for i in bpy.data.images:
        if i.size[0] > mx: i.scale(mx, max(1, round(i.size[1] * mx / i.size[0]))); i.pack()
res = []
for o in pull(os.path.join(INB, 'polyhaven_1k/decorative_book_set_01/decorative_book_set_01.blend')):
    for m in o.modifiers:
        if m.type == 'SUBSURF': m.levels = min(m.levels, 1)
    me = bake(o, 'LB_' + o.name); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); lo, hi = v.min(0), v.max(0); me.transform(Matrix.Translation((-(lo[0] + hi[0]) / 2, -lo[1], -lo[2]))); res.append(me); bpy.data.objects.remove(o)
print('книг', len(res), 'вершин', sum(len(m.vertices) for m in res)); small(1024)
def heads(f, tag):                                                    # соцветия с куста: лепестки одного шара стоят вплотную
    o = pull(f)[0]; me = o.data; n, P = len(me.vertices), len(me.polygons); co = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); g = lambda k, s=P: (lambda x: (me.polygons.foreach_get(k, x), x)[1])(np.empty(s, np.int32)); mi, ls, lt = g('material_index'), g('loop_start'), g('loop_total'); lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', lv); uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    k = max(range(len(me.materials)), key=lambda i: 'flower' in me.materials[i].name); q = np.where(mi == k)[0]; c = co[lv[ls[q]]]; s = c[::40]; T = KDTree(len(s)); [T.insert(p, i) for i, p in enumerate(s)]; T.balance(); lab = -np.ones(len(s), int); L = 0
    for i in range(len(s)):
        if lab[i] >= 0: continue
        lab[i] = L; st = [i]
        while st:
            for _, j, _ in T.find_range(s[st.pop()], .014):
                if lab[j] < 0: lab[j] = L; st.append(j)
        L += 1
    out = []
    for l in np.argsort(-np.bincount(lab)):
        w = s[lab == l]
        if len(w) < 60: break
        e = w.max(0) - w.min(0)
        if max(e) > .24 or min(e) < .06: continue
        ctr = (w.max(0) + w.min(0)) / 2; r = max(e) / 2 + .01; f_ = q[np.linalg.norm(c - ctr, axis=1) < r]; out.append((f_, ctr, e))
        if len(out) == 5: break
    print(tag, 'кустов', L, 'соцветий', [(len(x[0]), x[2].round(2).tolist()) for x in out])
    for j, (f_, ctr, e) in enumerate(out):
        L_ = np.concatenate([np.arange(ls[i], ls[i] + lt[i]) for i in f_]); u, ix = np.unique(lv[L_], return_inverse=True); m2 = bpy.data.meshes.new('LF_%s_%d' % (tag, j)); off = np.concatenate([[0], np.cumsum(lt[f_])[:-1]]).astype(np.int32)
        m2.vertices.add(len(u)); m2.vertices.foreach_set('co', (co[u] - ctr).ravel()); m2.loops.add(len(L_)); m2.loops.foreach_set('vertex_index', ix.astype(np.int32)); m2.polygons.add(len(f_)); m2.polygons.foreach_set('loop_start', off); m2.uv_layers.new(name='UVMap').data.foreach_set('uv', uv[L_].ravel()); m2.materials.append(me.materials[k]); m2.update(calc_edges=True); m2.validate(); m2.polygons.foreach_set('use_smooth', np.ones(len(f_), bool)); res.append(m2)
    if tag == 'red':                                                  # пучки листвы с того же куста, под соцветия
        k = [i for i, m in enumerate(me.materials) if '130' in m.name][0]; q = np.where(mi == k)[0]; c = co[lv[ls[q]]]; w = np.unique(lv[ls[q]]); W = np.unique(np.concatenate([lv[ls[q] + j] for j in range(3)])); T = KDTree(len(W)); [T.insert(co[v], i) for i, v in enumerate(W)]; T.balance(); par = np.arange(n)      # лист порезан на полоски: сшиваем по близким краям
        def root(v):
            while par[v] != v: par[v] = par[par[v]]; v = par[v]
            return v
        for v in W:
            for _, i, _ in T.find_range(co[v], .0008): par[root(v)] = root(W[i])
        for f_ in q:
            r_ = root(lv[ls[f_]]); [par.__setitem__(root(lv[ls[f_] + j]), r_) for j in range(1, lt[f_])]
        comp = np.array([root(lv[ls[f_]]) for f_ in q]); ids, cnt = np.unique(comp, return_counts=True); print('листьев', len(ids), np.percentile(cnt, (5, 50, 95, 100))); rg = np.random.default_rng(4); best = sorted(((-(np.linalg.norm(c[::7] - p, axis=1) < .075).sum(), tuple(p)) for p in c[rg.integers(0, len(c), 300)]))[::60][:4]
        for j, (m_, p) in enumerate(best):
            hit = np.unique(comp[np.linalg.norm(c - np.array(p), axis=1) < .05]); hit = hit[np.isin(hit, ids[cnt < 200])]; f_ = q[np.isin(comp, hit)]; L_ = np.concatenate([np.arange(ls[i], ls[i] + lt[i]) for i in f_]); u, ix = np.unique(lv[L_], return_inverse=True); m2 = bpy.data.meshes.new('LL_%d' % j); m2.vertices.add(len(u)); m2.vertices.foreach_set('co', (co[u] - np.array(p, np.float32)).ravel()); m2.loops.add(len(L_)); m2.loops.foreach_set('vertex_index', ix.astype(np.int32)); m2.polygons.add(len(f_)); m2.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(lt[f_])[:-1]]).astype(np.int32)); m2.uv_layers.new(name='UVMap').data.foreach_set('uv', uv[L_].ravel()); m2.materials.append(me.materials[k]); m2.update(calc_edges=True); m2.validate(); m2.polygons.foreach_set('use_smooth', np.ones(len(f_), bool)); res.append(m2); print('пучок', len(f_))
    bpy.data.objects.remove(o)
for d, t in (('91fd4116*', 'red'), ('2aec3a35*', 'white')): heads(glob.glob(os.path.join(INB, 'blenderkit', d, '*.blend'))[0], t)
for o in pull(glob.glob(os.path.join(INB, 'blenderkit', '8eb8129d*', '*.blend'))[0], lambda n: 'root' not in n):
    me = bake(o, 'LT_' + o.name); res.append(me); v = [x.co for x in me.vertices]; print(me.name, [round(min(p[i] for p in v), 3) for i in range(3)], [round(max(p[i] for p in v), 3) for i in range(3)], [m.name for m in me.materials]); bpy.data.objects.remove(o)
small(1024)
for m in res: m.use_fake_user = True
for m in bpy.data.meshes:
    if m not in res: m.use_fake_user = False
bpy.ops.outliner.orphans_purge(do_recursive=True); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=a['out'], compress=False)
# проба
def ob(me, x, y, z, s=1): o = bpy.data.objects.new('t', me); o.location = (x, y, z); o.scale = (s,) * 3; sc.collection.objects.link(o)
x = 0
for i, m in enumerate([m for m in res if m.name.startswith('LB_')]):
    ob(m, (i % 35) * .046, 0, .27 * (i // 35))
for i, m in enumerate([m for m in res if m.name[:3] in ('LF_', 'LL_')]): ob(m, .08 + i * .17, -.1, .92)
for i, m in enumerate([m for m in res if m.name.startswith('LT_')]): ob(m, .1 + i * .25, -.1, 1.08)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.8, .8, .8, 1); l = bpy.data.lights.new('s', 'SUN'); l.energy = 2; lo = bpy.data.objects.new('s', l); lo.rotation_euler = (.8, .3, 0); sc.collection.objects.link(lo)
c = bpy.data.cameras.new('c'); c.lens = 60; co_ = bpy.data.objects.new('c', c); co_.location = (.8, -3.1, .7); co_.rotation_euler = (math.pi / 2, 0, 0); sc.collection.objects.link(co_); sc.camera = co_
sc.render.engine = 'CYCLES'; p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices(); [setattr(d, 'use', True) for d in p.devices]; sc.cycles.device = 'GPU'; sc.cycles.samples = 48; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 1800, 1500; sc.render.filepath = a['png']; bpy.ops.render.render(write_still=True); print('ГОТОВО')
