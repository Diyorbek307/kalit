# -*- coding: utf-8 -*-
"""Библиотека живой природы из сканов Poly Haven (CC0): деревья, кусты, цветы и плитки скошенной травы 1x1 м. Собирает один .blend, его берёт kalit_complex.py.
run.ps1 kalit_nature.py лог src=assets-inbox/polyhaven_nature/mod out=….blend"""
import bpy, sys, os, random, math, numpy as np
from mathutils import Matrix
a = dict(x.split('=', 1) for x in sys.argv[sys.argv.index('--') + 1:]); RN = random.Random(4)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; KEEP = []


def load(name, want):                                                # только нужные сетки, без узлов геометрии
    with bpy.data.libraries.load(f"{a['src']}/{name}/{name}.blend", link=False) as (s, d): d.objects = [o for o in s.objects if o in want]; got = list(d.objects)
    r = []
    for o in d.objects: o.modifiers.clear(); o.data.transform(Matrix.Diagonal((*o.scale, 1))); o.matrix_world = Matrix(); r.append(o)   # масштаб объекта переносим в сетку
    print(name, got, [len(o.data.polygons) for o in r], flush=True); return r


def keep(me, nm): me.name = nm; o = bpy.data.objects.new(nm, me); sc.collection.objects.link(o); KEEP.append(nm); return o


def tint(me, words, hue=.5, sat=1.0, val=1.0, spread=.10):             # у каждого дерева свой оттенок листвы
    for m in me.materials:
        if not any(w in m.name for w in words) or m.get('tinted'): continue
        t = m.node_tree; m['tinted'] = 1
        for b in [n for n in t.nodes if n.type == 'BSDF_PRINCIPLED']:
            i = b.inputs['Base Color']
            if not i.is_linked: continue
            hs, oi, mr, mh = (t.nodes.new('ShaderNode' + k) for k in ('HueSaturation', 'ObjectInfo', 'MapRange', 'MapRange')); mr.inputs[3].default_value, mr.inputs[4].default_value = val * (1 - 1.6 * spread), val * (1 + 1.6 * spread); mh.inputs[3].default_value, mh.inputs[4].default_value = hue - .022, hue + .012
            t.links.new(oi.outputs['Random'], mr.inputs[0]); t.links.new(oi.outputs['Random'], mh.inputs[0]); t.links.new(mh.outputs[0], hs.inputs['Hue']); t.links.new(mr.outputs[0], hs.inputs['Value']); hs.inputs['Saturation'].default_value = sat; t.links.new(i.links[0].from_socket, hs.inputs['Color']); t.links.new(hs.outputs[0], i)
            if 'grass' in words:                                     # газон: рисунок травинки свой, цвет ухоженный зелёный с пятнами посуше
                mx, nz, g, cr = (t.nodes.new('ShaderNode' + k) for k in ('MixRGB', 'TexNoise', 'NewGeometry', 'ValToRGB')); nz.inputs['Scale'].default_value, nz.inputs['Detail'].default_value = .6, 5; cr.color_ramp.elements[0].position, cr.color_ramp.elements[1].position = .32, .68; cr.color_ramp.elements[0].color, cr.color_ramp.elements[1].color = (.115, .235, .040, 1), (.235, .330, .085, 1)
                t.links.new(g.outputs['Position'], nz.inputs['Vector']); t.links.new(nz.outputs[0], cr.inputs[0]); mx.inputs[0].default_value = .72; t.links.new(hs.outputs[0], mx.inputs[1]); t.links.new(cr.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], i); b.inputs['Roughness'].default_value = .6; b.inputs['Specular IOR Level'].default_value = .2; hs = mx
            if any(w in ('leaves', 'grass') for w in words) and b.outputs[0].links:      # лист просвечивает на солнце
                sk = b.outputs[0].links[0].to_socket; tr, tp, m1, m2 = (t.nodes.new('ShaderNode' + k) for k in ('BsdfTranslucent', 'BsdfTransparent', 'MixShader', 'MixShader')); m2.inputs[0].default_value = .32; t.links.new(hs.outputs[0], tr.inputs[0])
                al = b.inputs['Alpha']; m1.inputs[0].default_value = al.default_value
                if al.is_linked: t.links.new(al.links[0].from_socket, m1.inputs[0])
                t.links.new(tp.outputs[0], m1.inputs[1]); t.links.new(tr.outputs[0], m1.inputs[2]); t.links.new(b.outputs[0], m2.inputs[1]); t.links.new(m1.outputs[0], m2.inputs[2]); t.links.new(m2.outputs[0], sk)


def thin(me, leaf, part, grow=1.25):                                  # часть листьев убрать целиком, остальные чуть крупнее: крона та же, памяти меньше
    n, k = len(me.polygons), len(me.vertices); mi = np.empty(n, np.int32); me.polygons.foreach_get('material_index', mi); L = [i for i, m in enumerate(me.materials) if leaf in m.name]
    e = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get('vertices', e); e = e.reshape(-1, 2); lab = np.arange(k)
    while True:                                                      # связные куски
        m = np.minimum(lab[e[:, 0]], lab[e[:, 1]]); new = lab.copy(); np.minimum.at(new, e[:, 0], m); np.minimum.at(new, e[:, 1], m); new = new[new]
        if (new == lab).all(): break
        lab = new
    ls = np.empty(n, np.int32); me.polygons.foreach_get('loop_start', ls); lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', lv); pl = lab[lv[ls]]; isl = np.isin(mi, L)
    rnd = np.random.default_rng(3).random(k); bad = np.zeros(k, bool); R = np.unique(pl[isl]); bad[R[rnd[R] > part]] = True
    co = np.empty(k * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); good = np.zeros(k, bool); good[R] = True; good &= ~bad; w = good[lab]; cnt = np.bincount(lab, minlength=k); cen = np.stack([np.bincount(lab, co[:, i], k) for i in range(3)], 1) / np.maximum(cnt, 1)[:, None]; co[w] = cen[lab][w] + (co[w] - cen[lab][w]) * grow; me.vertices.foreach_set('co', co.ravel())
    import bmesh; b = bmesh.new(); b.from_mesh(me); b.verts.ensure_lookup_table(); bmesh.ops.delete(b, geom=[v for v, q in zip(b.verts, bad[lab]) if q], context='VERTS'); b.to_mesh(me); b.free(); me.update(); print('  прорежено до', len(me.polygons), 'кусков', len(R), flush=True)


o = load('tree_small_02', ['tree_small_02_LOD1'])[0]; tint(o.data, ['leaves'], sat=.95, val=.95); keep(o.data, 'NT_tree_small')
o = load('jacaranda_tree', ['jacaranda_tree_LOD1'])[0]; thin(o.data, 'leaves', .60, 1.25); tint(o.data, ['leaves'], hue=.53, sat=1.0, val=1.25); keep(o.data, 'NT_tree_jaca')
o = load('island_tree_02', ['island_tree_02_LOD1'])[0]; tint(o.data, ['leaves'], sat=.9); keep(o.data, 'NT_tree_olive')
for o in load('searsia_lucida', [f'searsia_lucida_{q}_LOD1' for q in 'abcde']): tint(o.data, ['leaves']); keep(o.data, 'NT_shrub_' + o.name[15])
for o in load('shrub_02', [f'shrub_02_{q}_LOD0' for q in 'abcd']): keep(o.data, 'NT_low_' + o.name[9])


def patch(nm, src, n, size, s0, s1, sink=.0, slot=0):                 # плитка: много мелких растений одной сеткой
    V, F, UV, M = [], [], [], []; k = 0; mats = []
    for o in src:
        if max(o.dimensions) > .6: print('  пропуск', o.name, tuple(o.dimensions)); continue
        me = o.data; me.calc_loop_triangles(); T = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', T); TL = np.empty(len(T), np.int32); me.loop_triangles.foreach_get('loops', TL); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', uv)
        if me.materials[0] not in mats: mats.append(me.materials[0])
        o['_'] = 1; V.append((co.reshape(-1, 3), T.reshape(-1, 3), uv.reshape(-1, 2)[TL], mats.index(me.materials[0])))
    P, FF, UU, MM = [], [], [], []
    for i in range(n):
        co, T, uv, mi = V[RN.randrange(len(V))]; t = RN.uniform(0, 6.283); s = RN.uniform(s0, s1); c, q = math.cos(t) * s, math.sin(t) * s; p = np.empty_like(co); p[:, 0] = co[:, 0] * c - co[:, 1] * q + RN.uniform(-size / 2, size / 2); p[:, 1] = co[:, 0] * q + co[:, 1] * c + RN.uniform(-size / 2, size / 2); p[:, 2] = co[:, 2] * s - sink
        P.append(p); FF.append(T + k); UU.append(uv); MM.append(np.full(len(T), mi)); k += len(p)
    P, FF, UU, MM = np.concatenate(P), np.concatenate(FF), np.concatenate(UU), np.concatenate(MM); me = bpy.data.meshes.new(nm); me.vertices.add(len(P)); me.vertices.foreach_set('co', P.ravel()); me.loops.add(len(FF) * 3); me.loops.foreach_set('vertex_index', FF.ravel().astype(np.int32)); me.polygons.add(len(FF)); me.polygons.foreach_set('loop_start', np.arange(0, len(FF) * 3, 3)); me.polygons.foreach_set('material_index', MM.astype(np.int32)); u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', UU.ravel().astype(np.float32))
    for q in mats: me.materials.append(q)
    me.update(calc_edges=True); keep(me, nm); print(nm, len(FF), flush=True)


G = load('grass_bermuda_01', ['grass_bermuda_01_' + q for q in ('medium_a', 'medium_c', 'medium_d', 'medium_e', 'medium_f', 'small_a', 'small_b', 'small_c', 'small_d', 'small_e', 'small_f', 'flattened_a')]); tint(G[0].data, ['grass'], hue=.55, sat=1.0, val=3.1, spread=.06)
for i in range(4): patch(f'NT_grass_{i}', G, 2600, 1.0, .7, 1.15)
patch('NT_fl_gaz', load('flower_gazania', [f'flower_gazania_{q}_LOD0' for q in 'abcdefgh']), 60, .62, 1.0, 1.6); patch('NT_fl_peri', load('periwinkle_plant', [f'periwinkle_plant_0{q}_LOD2' for q in '1234']), 34, .62, .8, 1.25); patch('NT_fl_cel', load('celandine_01', [f'celandine_01_{q}_LOD1' for q in 'abcde']), 42, .62, .9, 1.4)
for o in list(bpy.data.objects):
    if o.name not in KEEP: bpy.data.objects.remove(o)
bpy.ops.outliner.orphans_purge(do_recursive=True)
for im in bpy.data.images: im.filepath = bpy.path.abspath(im.filepath, library=im.library)
print('КАРТИНКИ нет:', [im.filepath for im in bpy.data.images if im.source == 'FILE' and not os.path.exists(im.filepath)])
bpy.ops.wm.save_as_mainfile(filepath=a['out'], relative_remap=False, compress=False); print('ГОТОВО', [(o.name, len(o.data.polygons), [round(v, 1) for v in o.dimensions]) for o in bpy.data.objects])
