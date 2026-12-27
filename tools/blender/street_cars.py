# -*- coding: utf-8 -*-
"""Едущие машины снимаем со сцены улицы (в прогулке они поедут по-настоящему) и складываем отдельно. street_cars.py blend=… out=… cars=…"""
import bpy, sys
a = dict(x.split('=', 1) for x in sys.argv[sys.argv.index('--') + 1:]); bpy.ops.wm.open_mainfile(filepath=a['blend'], use_scripts=False)
def tree(o): return [o] + [q for c in o.children for q in tree(c)]
E_ = [o for o in bpy.data.objects if o.type == 'EMPTY' and o.name.split('.')[0].startswith('Car') and not o.parent and len(tree(o)) > 3]; print('машины', [(o.name, [round(v, 1) for v in o.matrix_world.translation], len(tree(o))) for o in E_])
print('прочие корни', sorted({o.name for o in bpy.data.objects if o.type == 'EMPTY' and not o.parent and len(o.children) > 3})[:60])
if a.get('cars'): bpy.data.libraries.write(a['cars'], set(q for o in E_ for q in tree(o)), fake_user=True)
if a.get('out'):
    for o in E_:
        for q in tree(o): bpy.data.objects.remove(q)
    bpy.ops.wm.save_as_mainfile(filepath=a['out'], compress=True)
print('ГОТОВО')
