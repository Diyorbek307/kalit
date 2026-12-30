# -*- coding: utf-8 -*-
"""Точки прогулки → веб. python walk_prep.py <папка с NN.png и NN_d.png> <сцена, напр. flat> <nodes.json> <walk.json> [MW=2048]
Глубина: 16 бит в каналах R,G."""
import sys, os, json, numpy as np, cv2
src, scene, nodes, wmap = sys.argv[1:5]; MW = int(sys.argv[5]) if len(sys.argv) > 5 else 2048; MH = MW // 2
out = os.path.join('web', 'walk', 'data', scene); os.makedirs(out, exist_ok=True)
rd = lambda p, f: cv2.imdecode(np.fromfile(p, np.uint8), f)
wr = lambda p, im, *q: cv2.imencode(os.path.splitext(p)[1], im, list(q))[1].tofile(p)
N = json.load(open(nodes)); res = []
for i, (x, z, h) in enumerate(N):
    p = os.path.join(src, '%02d.png' % i); q = os.path.join(src, '%02d_d.png' % i)
    if not (os.path.exists(p) and os.path.exists(q)):
        print('нет точки', i); continue
    im = rd(p, 1); wr(os.path.join(out, '%02d.webp' % i), im, cv2.IMWRITE_WEBP_QUALITY, 86); wr(os.path.join(out, '%02d_s.webp' % i), cv2.resize(im, (1536, 768), interpolation=cv2.INTER_AREA), cv2.IMWRITE_WEBP_QUALITY, 78)
    d = rd(q, cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535
    if d.ndim == 3:
        d = d[..., 0]
    s = d if d.shape == (MH, MW) else cv2.resize(d, (MW, MH), interpolation=cv2.INTER_NEAREST); v = np.clip(np.maximum(s, .25 / 80) * 65535, 0, 65535).astype(np.uint16)
    wr(os.path.join(out, '%02d_d.png' % i), np.dstack([np.zeros_like(v, np.uint8), (v & 255).astype(np.uint8), (v >> 8).astype(np.uint8)]))
    res.append(dict(i=i, x=x, z=z, h=h))
LINK = {                                                              # двери: где стоят, куда ведут, где окажемся и куда смотрим (градусы, + влево)
    'kv': dict(start=[10.5, .95, 90], links=[dict(x=8.4, z=.2, r=1.1, to='street', at=[0, -4.4, 180], label='На улицу')]),
    'liv': dict(start=[2.7, 7.4, -8], links=[dict(x=1.45, z=8.6, to='hal', at=[2.6, 4.8, 90], label='В прихожую'), dict(x=3.95, z=8.6, to='kit', at=[3.9, .9, 180], label='На кухню')]),
    'kit': dict(start=[2.2, 7.4, 0], links=[dict(x=3.9, z=0, to='liv', at=[3.95, 7.8, 0], label='В гостиную')]),
    'mas': dict(start=[4.8, 6.1, 20], links=[dict(x=6.6, z=5.35, to='hal', at=[2.53, 6.2, 0], label='В прихожую')]),
    'ban': dict(start=[2.6, 4.7, 5], links=[dict(x=3.4, z=5.4, to='hal', at=[.87, 6.2, 0], label='В прихожую')]),
    'hal': dict(start=[1.7, 6.2, 0], links=[dict(x=3.4, z=4.8, r=1.7, to='liv', at=[1.45, 7.8, 0], label='В гостиную'), dict(x=.87, z=7, to='ban', at=[3.4, 4.7, 0], label='В ванную'), dict(x=2.53, z=7, to='mas', at=[5.9, 5.35, 90], label='В спальню'), dict(x=1.7, z=0, to='street', at=[0, -4.4, 180], label='На улицу')]),
    'street': dict(start=[-11.25, -1.05, -58, 8], links=[dict(x=0, z=-10.2, r=1.7, to='kv', at=[8.4, .75, 180], label='Подняться в квартиру')])}
if scene == 'kv':
    LINK['kv']['rooms'] = [dict(name=r['name'], rects=r['rects']) for r in json.load(open('design/plan143/plan.json', encoding='utf-8'))['rooms']]
if scene == 'street':
    LINK['street']['rooms'] = [dict(name=n, rects=[[a, b, -12.3, -6.6]]) for n, a, b in (('Цветочный', -12.1, -8.25), ('Кофейня', -8.25, -1.65), ('Лобби', -1.65, 1.65), ('Книжный', 1.65, 4.95), ('Мебельный салон', 4.95, 12.1))] + [dict(name='Улица', rects=[[-99, 99, -6.6, 99]])]
X = os.path.join('design', 'walk', scene + '.json'); X = json.load(open(X, encoding='utf-8')) if os.path.exists(X) else {}; X = {k: v for k, v in X.items() if k not in ('ext', 'mw', 'mh', 'nodes', 'map', 'start', 'links', 'rooms')}   # прохожие, машины, ветер, карта солнца
json.dump(dict(**X, ext='webp', mw=MW, **LINK.get(scene, {}), mh=MH, nodes=res, map=json.load(open(wmap))), open(os.path.join(out, 'scene.json'), 'w'))

print(scene, len(res), 'точек')
