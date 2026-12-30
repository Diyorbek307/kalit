# -*- coding: utf-8 -*-
"""Картины в кофейне: готовые рамки приходят с чёрным полотном, вставляем рисунок. run.ps1 shop_touch.py <лог> src=… out=… art=картинка.jpg"""
import bpy, sys
from mathutils import Vector
a = dict(x.split('=', 1) for x in sys.argv[sys.argv.index('--') + 1:]); assert a['src'] != a['out']; bpy.ops.wm.open_mainfile(filepath=a['src'], use_scripts=False); bpy.context.view_layer.update()
im = bpy.data.images.load(a['art']); W = [(8.60, 1.62), (7.75, 1.75), (9.35, 1.80)]; n = 0
for y, z in W:                                                        # рамки висят на стене x=-8.165 лицом внутрь (+x)
    q = [o for o in bpy.data.objects if o.type == 'MESH' and (b := [o.matrix_world @ Vector(c) for c in o.bound_box]) and max(v.x for v in b) < -8.0 and min(v.x for v in b) > -8.3 and abs(sum(v.y for v in b) / 8 - y) < .15 and abs(sum(v.z for v in b) / 8 - z) < .5 and max(v.y for v in b) - min(v.y for v in b) < 1]
    print('рамка', y, z, [(o.name, [m.name for m in o.data.materials if m]) for o in q])
    if not q: continue
    b = [o.matrix_world @ Vector(c) for o in q for c in o.bound_box]; y0, y1, z0, z1, x = min(v.y for v in b), max(v.y for v in b), min(v.z for v in b), max(v.z for v in b), max(v.x for v in b); e = .13 * min(y1 - y0, z1 - z0); print('  размер', round(y1 - y0, 2), round(z1 - z0, 2), 'лицо x', round(x, 3))
    d = bpy.context.evaluated_depsgraph_get(); h, l, *_ = bpy.context.scene.ray_cast(d, Vector((x + .1, (y0 + y1) / 2, (z0 + z1) / 2)), Vector((-1, 0, 0))); X = l.x + .002
    me = bpy.data.meshes.new('ShArt'); me.from_pydata([(X, y0 + e, z0 + e), (X, y1 - e, z0 + e), (X, y1 - e, z1 - e), (X, y0 + e, z1 - e)], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(name='UV'); w, t = (y1 - y0 - 2 * e) / 1.4, (z1 - z0 - 2 * e) / 1.4; ou, ov = .1 + .27 * n, .05 + .3 * n
    for i, c in enumerate(((ou, ov), (ou + w, ov), (ou + w, ov + t), (ou, ov + t))): uv.data[i].uv = c
    m = bpy.data.materials.new('sh_art%d' % n); m.use_nodes = True; T = m.node_tree; p = T.nodes['Principled BSDF']; p.inputs['Roughness'].default_value = .7; g = T.nodes.new('ShaderNodeTexImage'); g.image = im; mx = T.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; mx.inputs[7].default_value = ((.80, .70, .56, 1), (.62, .66, .52, 1), (.78, .60, .46, 1))[n]
    T.links.new(g.outputs[0], mx.inputs[6]); T.links.new(mx.outputs[2], p.inputs['Base Color']); me.materials.append(m); bpy.context.scene.collection.objects.link(bpy.data.objects.new('ShArt%d' % n, me)); n += 1
assert n == 3, n
bpy.ops.wm.save_as_mainfile(filepath=a['out'], compress=False, relative_remap=False); print('ГОТОВО')
