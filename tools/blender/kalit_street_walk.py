# -*- coding: utf-8 -*-
"""Улица для прогулки: кроны и кусты получают простые оболочки PRX_ (только для глубины и формы), идущие люди рядом убраны.
run.ps1 kalit_street_walk.py <лог> blend=… out=…"""
import bpy, sys, numpy as np, bmesh
a = dict(x.split('=', 1) for x in sys.argv[sys.argv.index('--') + 1:]); bpy.ops.wm.open_mainfile(filepath=a['blend'], use_scripts=False); sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
kill = []
for o in bpy.data.objects:                                          # люди на нашем тротуаре застыли бы на полушаге
    if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers):
        e = o.evaluated_get(dg); P = np.array([(e.matrix_world @ v.co)[:] for v in list(e.data.vertices)[::40]]); c = P.mean(0); near = -20 < c[0] < 20 and -.5 < c[1] < 7
        print('человек', o.name, c.round(1), 'убран' if near else 'остался')
        if near:
            kill.append(o)
for o in bpy.data.objects:                                          # стоящие сканы тоже: на их месте ходят живые люди (kalit_people.py); сидящих на скамьях оставляем
    if o.name.startswith('Hum') and o not in kill:
        c = o.matrix_world.translation; far = abs(c.x) > 22 or not -.5 < c.y < 7
        if not far and 'Sitting' not in o.data.name and 'Bettina' not in o.data.name: kill.append(o); print('человек', o.name, o.data.name, 'убран')
for o in kill:
    bpy.data.objects.remove(o)


def hull(P, vx):
    """Оболочка облака точек: заполненные кубики, внешние грани, сглаживание."""
    lo = P.min(0) - 2 * vx; I = np.floor((P - lo) / vx).astype(int); n = I.max(0) + 3; G = np.zeros(n, bool); G[tuple(I.T)] = True; F = G.copy()
    for ax in range(3):
        F |= np.roll(G, 1, ax) | np.roll(G, -1, ax)
    C = F.copy()                                                     # закрываем мелкие дырки между листьями
    for ax in range(3):
        C &= np.roll(F, 1, ax) & np.roll(F, -1, ax)
    F = C | G; vs, fs = [], []
    Q = {(0, 1): [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)], (0, -1): [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)], (1, 1): [(0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)], (1, -1): [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)], (2, 1): [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)], (2, -1): [(0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)]}
    for (ax, d), q in Q.items():
        E_ = np.argwhere(F & ~np.roll(F, -d, ax)); vs.append((E_[:, None] + np.array(q)[None]).reshape(-1, 3))
    V = np.concatenate(vs); u, inv = np.unique(V, axis=0, return_inverse=True); me = bpy.data.meshes.new('PRX'); me.from_pydata((lo + u * vx).tolist(), [], inv.reshape(-1, 4).tolist())
    b = bmesh.new(); b.from_mesh(me)
    for _ in range(3):
        bmesh.ops.smooth_vert(b, verts=b.verts, factor=.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    b.to_mesh(me); b.free(); return me


memo = {}
lind = [o for o in bpy.data.objects if o.name.startswith('Tree') and o.type == 'EMPTY' and o.instance_collection]
if lind:                                                             # липы стоят копиями набора: собираем одну оболочку и ставим её на место каждой
    o0 = lind[0]; inv = np.array(o0.matrix_world.inverted()); dg.update(); LP, TR = [], []
    for it in dg.object_instances:
        if not it.is_instance or not it.parent or it.parent.original != o0 or it.object.type != 'MESH':
            continue
        me = it.object.data; n = len(me.vertices)
        if not n:
            continue
        M = inv @ np.array(it.matrix_world); V = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; nm = ' '.join(m.name.lower() for m in me.materials if m) + ' ' + it.object.name.lower()
        if 'leaf' in nm or 'canopy' in nm:
            LP.append(V[::3] if n > 3000 else V)
        else:
            t = bpy.data.meshes.new('LindTrunk'); me.calc_loop_triangles(); f = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', f); t.from_pydata(V.tolist(), [], f.reshape(-1, 3).tolist()); TR.append(t)
    LP = np.concatenate(LP); q_ = [hull(LP, .2 / o0.matrix_world.to_scale()[2])] + TR; print('оболочка липы: точек', len(LP), 'частей', [len(m.polygons) for m in q_])
    for o in lind:
        o['leaf'] = 1
        for q in q_:
            p = bpy.data.objects.new('PRX_' + o.name, q); sc.collection.objects.link(p); p.matrix_world = o.matrix_world; p.hide_render = True
for o in list(bpy.data.objects):
    if o.type != 'MESH' or not o.name.startswith(('Tree', 'Pl_', 'Ball', 'RoofG')) or o.hide_render or not o.visible_camera:
        continue
    k = o.data.name
    if k not in memo:
        me = o.data; mats = [m.name if m else '' for m in me.materials]; tree = o.name.startswith('Tree'); lf = np.array([(not tree) or n.lower().startswith(('leaf', 'hedge_l')) for n in mats] or [not tree]); mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', mi); L = lf[mi]
        V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3); w = np.zeros(len(V), bool); ls = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', ls); lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', lt); w[ls[np.repeat(L, lt)]] = True; out = []
        if w.any():
            out.append(hull(V[w], .2 if tree else .05))
        if (~L).any():
            t = me.copy(); b = bmesh.new(); b.from_mesh(t); bmesh.ops.delete(b, geom=[f for f in b.faces if lf[f.material_index]], context='FACES'); b.to_mesh(t); b.free(); out.append(t)
        memo[k] = out; print('оболочка', o.name, mats, 'граней', len(me.polygons), '->', [len(q.polygons) for q in out])
    o['leaf'] = 1
    for q in memo[k]:
        p = bpy.data.objects.new('PRX_' + o.name, q); sc.collection.objects.link(p); p.matrix_world = o.matrix_world; p.hide_render = True
bpy.ops.wm.save_as_mainfile(filepath=a['out'], compress=True); print('УЛИЦА ГОТОВА', len(memo))
