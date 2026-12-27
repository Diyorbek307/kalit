# -*- coding: utf-8 -*-
"""Где на тротуаре солнце: доля света на высоте колена, пояса и головы. sun_map.py blend=… sun_dir=25,-72 lanes=-5,-4.4,-3.8 x=-34,34,.5 out=sun.json"""
import bpy, sys, json, math, numpy as np
from mathutils import Vector
a = dict(x.split('=', 1) for x in sys.argv[sys.argv.index('--') + 1:]); bpy.ops.wm.open_mainfile(filepath=a['blend'], use_scripts=False); sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
el, az = (math.radians(float(v)) for v in a['sun_dir'].split(',')); D = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))); x0, x1, s = map(float, a['x'].split(',')); L = [float(v) for v in a['lanes'].split(',')]; R = []
from mathutils.bvhtree import BVHTree
for z in L:
    row = []
    for i in range(int(round((x1 - x0) / s)) + 1):
        k = 0
        for h in (.5, 1.1, 1.6):
            p = Vector((x0 + i * s, -z, h)); hit = sc.ray_cast(dg, p, D); k += 0 if hit[0] else 1
        row.append(round(k / 3, 2))
    R.append(row); print('полоса', z, ''.join(str(int(v * 3)) for v in row), flush=True)
json.dump(dict(x0=x0, s=s, lanes=L, v=R), open(a['out'], 'w')); print('ГОТОВО')
