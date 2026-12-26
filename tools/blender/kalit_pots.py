# -*- coding: utf-8 -*-
"""Каменные кадки под шарами самшита у углов дома: blender -b -P kalit_pots.py -- blend=сцена.blend (сцена сохраняется)."""
import bpy, sys, math
bpy.ops.wm.open_mainfile(filepath=[x[6:] for x in sys.argv if x.startswith('blend=')][0], load_ui=False)
def lathe(n, pr, mat, x, y, seg=72):
    v = [(r * math.cos(6.283185307 * i / seg), r * math.sin(6.283185307 * i / seg), z) for r, z in pr for i in range(seg)]
    fc = [(k * seg + i, k * seg + (i + 1) % seg, (k + 1) * seg + (i + 1) % seg, (k + 1) * seg + i) for k in range(len(pr) - 1) for i in range(seg)]
    me = bpy.data.meshes.new(n); me.from_pydata(v, [], fc); me.materials.append(mat); me.validate(); o = bpy.data.objects.new(n, me); o.location = (x, y, 0); bpy.context.scene.collection.objects.link(o)
    for p in me.polygons: p.use_smooth = True
    me.set_sharp_from_angle(angle=.6); return o
m = bpy.data.materials.new('pot_stone'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.115, .105, .095, 1); b.inputs['Roughness'].default_value = .62
nt = m.node_tree; ns = nt.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 38; ns.inputs['Detail'].default_value = 8; bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .12; bp.inputs['Distance'].default_value = .004; nt.links.new(ns.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
for o in [o for o in bpy.data.objects if o.name.startswith('Pot_')]: bpy.data.objects.remove(o)
for i, o in enumerate([bpy.data.objects['Ball_0'], bpy.data.objects['Ball_0.001']]):
    x, y = o.matrix_world.translation[:2]
    lathe('Pot_%d' % i, [(0, .004), (.27, .004), (.285, .02), (.365, .585), (.36, .6), (.325, .6), (.318, .59), (.312, .54)], m, x, y); lathe('Pot_soil_%d' % i, [(.316, .55), (.15, .57), (0, .575)], bpy.data.materials['soil'], x, y); print('POT', round(x, 2), round(y, 2))
bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_mainfile(); print('СОХРАНЕНО')
