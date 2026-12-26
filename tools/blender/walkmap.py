# -*- coding: utf-8 -*-
"""Карта проходимости для прогулки: где можно стоять человеку. run.ps1 walkmap.py <лог> blend=… box=x0,x1,z0,z1 out=walk.json [step=.05 r=.22]
Луч сверху вниз с высоты 2 м и четыре луча вбок на высоте колена и пояса; занятые клетки расширяются на радиус тела."""
import bpy, sys, json, math
import numpy as np
from mathutils import Vector
a = dict(x.split('=', 1) for x in sys.argv[sys.argv.index('--') + 1:]); bpy.ops.wm.open_mainfile(filepath=a['blend'], use_scripts=False)
x0, x1, z0, z1 = map(float, a['box'].split(',')); s = float(a.get('step', .05)); R = float(a.get('r', .20)); sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
nx, nz = int(round((x1 - x0) / s)), int(round((z1 - z0) / s)); occ = np.zeros((nz, nx), bool); SOFT = ('Sheer', 'Curtain')
for j in range(nz):
    for i in range(nx):
        x, z = x0 + (i + .5) * s, z0 + (j + .5) * s; h = 1.95; ok = False
        for _ in range(6):
            hit, loc, _n, _i, ob, _m = sc.ray_cast(dg, Vector((x, -z, h)), Vector((0, 0, -1)))
            if not hit or loc.z < float(a.get('floor', .06)):
                ok = hit; break
            if ob.name.startswith(SOFT):
                h = loc.z - .002; continue
            break
        occ[j, i] = not ok
solid = None
if a.get('plan'):                                                    # квартира целиком: ходить можно только внутри комнат и дверей плана, остальное — стены
    D = json.load(open(a['plan'], encoding='utf-8')); rects = [r for v in D['rooms'] for r in v['rects']] + [v['rect'] for v in D['doors'] if v['to'] != 'вход']
    X_, Z_ = np.meshgrid(x0 + (np.arange(nx) + .5) * s, z0 + (np.arange(nz) + .5) * s); solid = np.ones((nz, nx), bool)
    for r in rects: solid &= ~((X_ > r[0] - 1e-6) & (X_ < r[1] + 1e-6) & (Z_ > r[2] - 1e-6) & (Z_ < r[3] + 1e-6))
    occ |= solid
k = int(math.ceil(R / s)); big = occ.copy(); P = np.pad(occ, k, constant_values=True)
for dj in range(-k, k + 1):
    for di in range(-k, k + 1):
        if math.hypot(di, dj) * s <= R:
            big |= P[k + dj:k + dj + nz, k + di:k + di + nx]
json.dump(dict(x0=x0, z0=z0, step=s, nx=nx, nz=nz, rows=[''.join('1' if v else '0' for v in r) for r in big], **({} if solid is None else dict(solid=[''.join('1' if v else '0' for v in r) for r in solid]))), open(a['out'], 'w'))
print('свободно %.1f м²' % ((~big).sum() * s * s)); [print(''.join('#' if o else ('.' if b else ' ') for o, b in zip(r1, r2))) for r1, r2 in zip(occ[::3], big[::3])]
