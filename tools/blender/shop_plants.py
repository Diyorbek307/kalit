# -*- coding: utf-8 -*-
"""Мебельный: убрать деревца без горшков (одно росло сквозь покупателя), вместо них одно растение в горшке у стены. run.ps1 shop_plants.py <лог> src=… out=…"""
import bpy, sys
from mathutils import Matrix
a = dict(x.split('=', 1) for x in sys.argv[sys.argv.index('--') + 1:]); assert a['src'] != a['out']; bpy.ops.wm.open_mainfile(filepath=a['src'], use_scripts=False)
q = [o for o in bpy.data.objects if o.name.startswith('Sh_pachira_aquatica')]; assert len(q) == 8, len(q)
for o in q: bpy.data.objects.remove(o)
for k in ('016', '017', '018', '019'):
    o = bpy.data.objects['Sh_potted_plant_01.' + k]; c = o.copy(); o.users_collection[0].objects.link(c); c.matrix_world = Matrix.Translation((3.45, 0, 0)) @ o.matrix_world; c.name = 'Sh_plant_new_' + k
bpy.ops.wm.save_as_mainfile(filepath=a['out'], compress=False, relative_remap=False); print('ГОТОВО', len(q))
