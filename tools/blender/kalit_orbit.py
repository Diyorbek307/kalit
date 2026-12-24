# -*- coding: utf-8 -*-
"""Облёт дома кадрами Cycles для сайта: по кадру на каждый шаг круга. Соседние дома, которые встали между камерой и нашим домом, в этом кадре не снимаются.
Параметры света как у kalit_render.py, плюс n=48 r=88 h=50 th=23 lens=28 dir=… [list=0,12,24]. Те же числа лежат в web/photo/orbit.json, по ним сайт накладывает квартиры."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
exec(compile(open(os.path.join(HERE, 'kalit_render.py'), encoding='utf-8').read(), 'kalit_render', 'exec'))
import json
N, R, H, TH, LENS = int(a.get('n', 48)), f('r', 88), f('h', 50), f('th', 23), f('lens', 28); CX, CY, HW, HD = 0.0, 17.25, 14.2, 10.9   # середина и полуразмеры дома
cd = bpy.data.cameras.new('Orbit'); co = bpy.data.objects.new('Orbit', cd); sc.collection.objects.link(co); sc.camera = co; cd.lens = LENS; cd.clip_start = .5; cd.clip_end = 3000
cy.samples = int(a.get('spp', 80)); sc.render.resolution_x, sc.render.resolution_y = map(int, a.get('res', '1920x1080').split('x')); sc.render.use_motion_blur = False
sc.frame_set(int(a.get('frame', 20)))
B_ = []                                                              # соседние дома: габарит по крыше
for o in bpy.data.objects:
    if o.name.startswith('NRoof'):
        bb = [Vector(c) for c in o.bound_box]; B_.append({'m': o.matrix_world.inverted(), 'w': o.matrix_world.copy(), 'x': (min(c.x for c in bb), max(c.x for c in bb)), 'y': (min(c.y for c in bb), max(c.y for c in bb)), 'h': max(c.z for c in bb), 'o': [o]})
for o in bpy.data.objects:
    if o.name.startswith(('nb', 'ng')) and o.type == 'MESH':
        for b in B_:
            p = b['m'] @ o.matrix_world.translation
            if b['x'][0] - 1 < p.x < b['x'][1] + 1 and b['y'][0] - 1 < p.y < b['y'][1] + 1:
                b['o'].append(o); break
print('соседей', len(B_), [len(b['o']) for b in B_], flush=True)

# ---- двор и зелень вокруг: в уличных кадрах их не видно, а с воздуха сзади был голый камень
import random
import numpy as np
RN = random.Random(5); WEB = os.path.join(HERE, '..', '..', 'web', 'textures')


def ground(name, img, tile, mul):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = [q for q in t.nodes if q.type == 'BSDF_PRINCIPLED'][0]; b.inputs['Roughness'].default_value = .95; b.inputs['Specular IOR Level'].default_value = .15
    g, mp, im, mx, nz = (t.nodes.new('ShaderNode' + k) for k in ('NewGeometry', 'Mapping', 'TexImage', 'MixRGB', 'TexNoise')); im.image = bpy.data.images.load(os.path.join(WEB, img)); mp.inputs['Scale'].default_value = (1 / tile,) * 3
    nz.inputs['Scale'].default_value = .09; nz.inputs['Detail'].default_value = 5; hs = t.nodes.new('ShaderNodeHueSaturation'); mr = t.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value, mr.inputs[2].default_value, mr.inputs[3].default_value, mr.inputs[4].default_value = .3, .7, .72, 1.2
    t.links.new(g.outputs['Position'], mp.inputs[0]); t.links.new(mp.outputs[0], im.inputs[0]); mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; mx.inputs[2].default_value = (*mul, 1); t.links.new(im.outputs[0], mx.inputs[1]); t.links.new(mx.outputs[0], hs.inputs['Color'])
    t.links.new(g.outputs['Position'], nz.inputs['Vector']); t.links.new(nz.outputs[0], mr.inputs[0]); t.links.new(mr.outputs[0], hs.inputs['Value']); t.links.new(hs.outputs[0], b.inputs['Base Color']); return m


GR = ground('OrbGrass', 'leafy_grass_diff_1k.jpg', 3.0, (.40, .60, .30)); AS = bpy.data.materials['asphalt']; CU = bpy.data.materials['curb']; PT = bpy.data.materials.get('paint_road')


def slab(nm, x0, x1, y0, y1, z, mat, r=0.0):
    P = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    if r:
        P = [(cx + r * math.cos(t), cy_ + r * math.sin(t)) for cx, cy_, t0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)) for t in [math.radians(t0 + 90 * q / 8) for q in range(9)]]
    n = len(P); me = bpy.data.meshes.new(nm); me.from_pydata([(*p, -.1) for p in P] + [(*p, z) for p in P], [], [list(range(n, 2 * n))] + [[q, (q + 1) % n, n + (q + 1) % n, n + q] for q in range(n)]); me.materials.append(mat); o = bpy.data.objects.new(nm, me); sc.collection.objects.link(o); return o


def inside(x, y, pad=2.0):
    if abs(x - CX) < HW + 5 and abs(y - CY) < HD + 5:
        return True
    for b in B_:
        p = b['m'] @ Vector((x, y, 0))
        if b['x'][0] - pad < p.x < b['x'][1] + pad and b['y'][0] - pad < p.y < b['y'][1] + pad:
            return True
    return False


bpy.data.objects['Ground'].data.materials.clear() if 'Ground' in bpy.data.objects else None
for o in bpy.data.objects:
    if o.name.split('.')[0] == 'Ground':
        o.data.materials.append(GR)
slab('Lane', -190, 190, 31.5, 37.0, .012, AS); TR = [o.data for o in bpy.data.objects if o.name.startswith('Tree6_') and o.type == 'MESH']; TR = list({m.name: m for m in TR}.values()); TH_ = {m.name: max(v.co.z for v in m.vertices) for m in TR}; put_ = []


def tree(x, y, h):
    if inside(x, y) or any((x - u) ** 2 + (y - v) ** 2 < 16 for u, v in put_[-60:]):
        return
    me = TR[RN.randrange(len(TR))]; s = h / TH_[me.name]; o = bpy.data.objects.new('OrbTree', me); o['leaf'] = 1; o.location = (x, y, 0); o.rotation_euler = (0, 0, RN.uniform(0, 6.28)); o.scale = (s * RN.uniform(.9, 1.1),) * 2 + (s,); sc.collection.objects.link(o); put_.append((x, y))


for i in range(-6, 6):                                               # двор: газоны со скруглением, между ними дорожки
    x0 = i * 26 + 1.5; x1 = x0 + 23
    for y0, y1 in ((39.5, 48), (50.5, 57)):
        slab('Curb', x0 - .18, x1 + .18, y0 - .18, y1 + .18, .10, CU, 3.2); slab('Lawn', x0, x1, y0, y1, .13, GR, 3.0)
        for q in range(4):
            tree(RN.uniform(x0 + 2.5, x1 - 2.5), RN.uniform(y0 + 2, y1 - 2), RN.uniform(6.5, 10))
    if not (-1 <= i <= 0):
        tree(x0 + 4, 30, 7.5); tree(x0 + 15, 30, 8.2)
for sx in (-1, 1):                                                   # сквер по бокам дома
    slab('Curb', *sorted((sx * 17.2, sx * 21.2)), 8, 28.5, .10, CU, 1.6)
    slab('Lawn', *sorted((sx * 17.4, sx * 21.0)), 8.2, 28.3, .13, GR, 1.5)
    for y in (11, 17.5, 24.5):
        put_.append((sx * 19.2, y)); me = TR[0]; s = 6.2 / TH_[me.name]; o = bpy.data.objects.new('OrbTree', me); o['leaf'] = 1; o.location = (sx * 19.2, y, .1); o.rotation_euler = (0, 0, y); o.scale = (s * .8, s * .8, s); sc.collection.objects.link(o)
for q in range(900):                                                 # дальняя зелень между домами
    x, y = RN.uniform(-210, 210), RN.choice((RN.uniform(74, 210), RN.uniform(-190, -40)))
    if RN.random() < .62: tree(x, y, RN.uniform(8, 13))
print('двор: деревьев', len(put_), 'видов', len(TR), flush=True)

def blocks(b, cam):
    d = Vector((CX - cam.x, CY - cam.y)); L_ = d.length; d /= L_; s = Vector((-d.y, d.x))
    for i in range(9):
        for j in range(7):
            p = b['w'] @ Vector((b['x'][0] + (b['x'][1] - b['x'][0]) * i / 8, b['y'][0] + (b['y'][1] - b['y'][0]) * j / 6, 0)); v = Vector((p.x - cam.x, p.y - cam.y)); t = v.dot(d); k = t / (L_ - 12)
            if t < -12 or k > .98:
                continue
            if abs(v.dot(s)) < 20 * max(k, .12) + 4 and b['h'] > cam.z + (2 - cam.z) * max(k, 0) - 3:
                return True
    return False


for i in ([int(v) for v in a['list'].split(',')] if a.get('list') else range(N)):
    o_ = '%s/orbit_%03d.exr' % (a['dir'], i)
    if os.path.exists(o_) or os.path.exists(o_[:-3] + 'png'):
        continue
    an = 2 * math.pi * i / N; co.location = (CX + R * math.sin(an), CY - R * math.cos(an), H)          # кадр 0 — со стороны улицы, дальше против часовой
    co.rotation_euler = (Vector((CX, CY, TH)) - co.location).to_track_quat('-Z', 'Y').to_euler(); hid = 0
    for b in B_:
        q = blocks(b, co.location); hid += q
        for o in b['o']:
            if o.hide_render != q:
                o.hide_render = q
    cy.seed = i; sc.render.filepath = o_; t = time.time(); bpy.ops.render.render(write_still=True); print('КАДР', i, round(time.time() - t, 1), 'с, убрано домов', hid, flush=True)
