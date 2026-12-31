# -*- coding: utf-8 -*-
"""Рисунок дерева вдоль детали: у стоячих реек, стоек и боковин магазинов он идёт вверх, и у каждой свой. blend=… out=…"""
import bpy, sys
import numpy as np
A = dict(a.split('=', 1) for a in sys.argv[sys.argv.index('--') + 1:] if '=' in a)
bpy.ops.wm.open_mainfile(filepath=A['blend'], use_scripts=False)


def upright(m):
    v = m.copy(); v.name = m.name + '_v'; nt = v.node_tree; N, L = nt.nodes, nt.links
    mp = next(n for n in N if n.bl_idname == 'ShaderNodeMapping'); g = next(n for n in N if n.bl_idname == 'ShaderNodeNewGeometry')
    s, c = N.new('ShaderNodeSeparateXYZ'), N.new('ShaderNodeCombineXYZ'); L.new(g.outputs['Position'], s.inputs[0])

    def mth(op, a, b):
        n = N.new('ShaderNodeMath'); n.operation = op
        for i, q in enumerate((a, b)):
            if isinstance(q, (int, float)): n.inputs[i].default_value = q
            else: L.new(q, n.inputs[i])
        return n.outputs[0]
    r = g.outputs['Random Per Island']
    u = mth('ADD', s.outputs[2], mth('MULTIPLY', r, 7.3)); w = mth('ADD', mth('ADD', s.outputs[0], s.outputs[1]), mth('MULTIPLY', r, 41.7))
    for i, q in enumerate((u, u, w)): L.new(q, c.inputs[i])   # проекция «коробкой»: вдоль снимка теперь идёт высота
    L.new(c.outputs[0], mp.inputs[0]); return v


V = {k: upright(bpy.data.materials[k]) for k in ('sh_walnut', 'sh_oak')}
for me in {o.data for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('Sh_')}:
    slot = {i: m.name for i, m in enumerate(me.materials) if m and m.name in V}
    if not slot: continue
    n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    e = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get('vertices', e); e = e.reshape(-1, 2); p = np.arange(n)
    while True:   # куски, не связанные рёбрами
        q = p.copy(); m = np.minimum(q[e[:, 0]], q[e[:, 1]]); np.minimum.at(q, e[:, 0], m); np.minimum.at(q, e[:, 1], m)
        if (q == p).all(): break
        p = q
    lo, hi = np.full((n, 3), 9e9, np.float32), np.full((n, 3), -9e9, np.float32); np.minimum.at(lo, p, co); np.maximum.at(hi, p, co); d = (hi - lo)[p]
    tall = (d[:, 2] > .5) & (d[:, 2] > 1.8 * np.maximum(d[:, 0], d[:, 1])); add = {}; k = 0; isl = set()
    for f in me.polygons:
        s = slot.get(f.material_index); vi = f.vertices[0]
        if s and tall[vi]:
            if s not in add: me.materials.append(V[s]); add[s] = len(me.materials) - 1
            f.material_index = add[s]; k += 1; isl.add(int(p[vi]))
    if k: print('GRAIN', me.name, 'деталей', len(isl), 'граней', k)
bpy.ops.wm.save_as_mainfile(filepath=A['out'], compress=False)
