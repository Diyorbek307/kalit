# -*- coding: utf-8 -*-
"""Облёт всего комплекса: блоки A, B, C, сквер через улицу, квартал до горизонта, горы в дымке. Кадры идут в web/photo, те же числа лежат в orbit.json.
Параметры света как у kalit_render.py, плюс n=48 r= h= th= lens= dir=… [list=0,12] [night=1]. Дома вокруг стоят так, что ни в одном кадре не закрывают комплекс, поэтому при вращении ничего не пропадает."""
import os, sys, re, json, random
HERE = os.path.dirname(os.path.abspath(__file__))
exec(compile(open(os.path.join(HERE, 'kalit_render.py'), encoding='utf-8').read(), 'kalit_render', 'exec'))
import bmesh
import numpy as np
from mathutils import Matrix
N, R, H, TH, LENS = int(a.get('n', 48)), f('r', 150), f('h', 58), f('th', 22), f('lens', 28); CX, CY = 0.0, 15.0; NIGHT = a.get('night') == '1'
WEB = os.path.join(HERE, '..', '..', 'web', 'textures'); RN = random.Random(5); T0 = time.time()
LAY = bpy.data.collections.new('Complex'); sc.collection.children.link(LAY)


def put(me, m, nm='City', leaf=False):
    o = bpy.data.objects.new(nm, me); o.matrix_world = m; LAY.objects.link(o)
    if leaf: o['leaf'] = 1
    return o


def join(objs, origin):                                              # много деталей → одна сетка с теми же материалами
    P, F, Mi, S_, mats = [], [], [], [], []; n = 0; inv = Matrix.Translation(-Vector(origin))
    for o in objs:
        me = o.data; k = len(me.vertices)
        if not k or not me.polygons: continue
        co = np.empty(k * 3, np.float32); me.vertices.foreach_get('co', co); M = np.array(inv @ o.matrix_world); co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        me.calc_loop_triangles(); t = len(me.loop_triangles); tr = np.empty(t * 3, np.int32); me.loop_triangles.foreach_get('vertices', tr); mi = np.empty(t, np.int32); me.loop_triangles.foreach_get('material_index', mi); sm = np.empty(t, bool); me.loop_triangles.foreach_get('use_smooth', sm)
        lut = []
        for s in (o.material_slots or [None]):
            q = s.material if s else None
            if q not in mats: mats.append(q)
            lut.append(mats.index(q))
        P.append(co); F.append(tr.reshape(-1, 3) + n); Mi.append(np.array(lut)[np.clip(mi, 0, len(lut) - 1)]); S_.append(sm); n += k
    P, F, Mi, S_ = np.concatenate(P), np.concatenate(F), np.concatenate(Mi), np.concatenate(S_)
    me = bpy.data.meshes.new('joined'); me.vertices.add(len(P)); me.vertices.foreach_set('co', P.ravel()); me.loops.add(len(F) * 3); me.loops.foreach_set('vertex_index', F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, len(F) * 3, 3)); me.polygons.foreach_set('loop_total', np.full(len(F), 3)); me.polygons.foreach_set('material_index', Mi); me.polygons.foreach_set('use_smooth', S_)
    for q in mats: me.materials.append(q)
    me.update(calc_edges=True); return me


# ---- дома квартала: каждый собран в одну сетку, дальше только копии
NB = []
for o in list(bpy.data.objects):
    if o.name.startswith('NRoof'):
        bb = [Vector(c) for c in o.bound_box]; NB.append({'m': o.matrix_world.inverted(), 'w': o.matrix_world.copy(), 'x': (min(c.x for c in bb), max(c.x for c in bb)), 'y': (min(c.y for c in bb), max(c.y for c in bb)), 'h': max(c.z for c in bb), 'o': [o]})
for o in bpy.data.objects:
    if o.name.startswith(('nb', 'ng')) and o.type == 'MESH':
        for b in NB:
            p = b['m'] @ o.matrix_world.translation
            if b['x'][0] - 1 < p.x < b['x'][1] + 1 and b['y'][0] - 1 < p.y < b['y'][1] + 1: b['o'].append(o); break
SRC_, seen = [], set()
for b in sorted(NB, key=lambda b: b['h']):
    st = sorted({o.name[:3] for o in b['o'] if o.name[:2] == 'nb'}); k = (st[0] if st else '', round(b['h'] / 7))
    if k in seen or len(SRC_) >= 9: continue
    seen.add(k); c = b['w'] @ Vector(((b['x'][0] + b['x'][1]) / 2, (b['y'][0] + b['y'][1]) / 2, 0)); rot = Matrix.Rotation(-b['w'].to_euler().z, 4, 'Z')
    for o in b['o']: o.matrix_world = rot @ Matrix.Translation((-c.x, -c.y, 0)) @ o.matrix_world
    bpy.context.view_layer.update(); SRC_.append({'me': join(b['o'], (0, 0, 0)), 'hx': (b['x'][1] - b['x'][0]) / 2, 'hy': (b['y'][1] - b['y'][0]) / 2, 'h': b['h']})
for b in NB:
    for o in b['o']: bpy.data.objects.remove(o)
TINT = {}                                                            # стены соседей: у каждого дома свой цвет
def tinted(m):
    if m is None or m.name.split('.')[0] not in ('brick', 'concr', 'dark_f', 'lime_dark', 'lime'): return m
    if m.name not in TINT:
        q = m.copy(); t = q.node_tree; TINT[m.name] = q
        for b in [n for n in t.nodes if n.type == 'BSDF_PRINCIPLED' and n.inputs['Base Color'].is_linked]:
            i = b.inputs['Base Color']; oi, cr, mx = (t.nodes.new('ShaderNode' + k) for k in ('ObjectInfo', 'ValToRGB', 'MixRGB')); cr.color_ramp.interpolation = 'CONSTANT'; C_ = [(1.25, 1.18, 1.05), (.95, .70, .52), (1.5, 1.45, 1.36), (.80, .82, .86), (1.15, .92, .70), (.62, .52, .45), (1.35, 1.22, 1.0), (1.0, 1.0, 1.0)]; C_ = [tuple(v * 2.6 for v in c) for c in C_] if m.name.startswith('dark_f') else C_   # чёрных домов в городе почти не бывает
            while len(cr.color_ramp.elements) < len(C_): cr.color_ramp.elements.new(.5)
            for j, c in enumerate(C_): e = cr.color_ramp.elements[j]; e.position = j / len(C_); e.color = (*c, 1)
            mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; t.links.new(oi.outputs['Random'], cr.inputs[0]); t.links.new(i.links[0].from_socket, mx.inputs[1]); t.links.new(cr.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], i)
    return TINT[m.name]
if a.get('yard', '1') == '1':
    for s in SRC_:
        for i in range(len(s['me'].materials)): s['me'].materials[i] = tinted(s['me'].materials[i])
[setattr(s['me'], 'use_fake_user', True) for s in SRC_]; bpy.data.orphans_purge(do_recursive=True)
print('видов домов', len(SRC_), [(round(s['h']), len(s['me'].polygons) // 1000) for s in SRC_], round(time.time() - T0), 'с', flush=True)

# ---- блоки B и C: те же модули, что у блока A
SRC = open(os.path.join(HERE, 'kalit_tower.py'), encoding='utf-8').read(); i1 = SRC.index('# ------------------------------------------------------------------ наш дом'); house = SRC[i1:SRC.index('def text(s_')]
G = dict(bpy=bpy, bmesh=bmesh, np=np, math=math, random=random, sc=sc, MAT={m.name: m for m in bpy.data.materials}, a={}, RN=random.Random(7)); exec(compile(SRC[SRC.index('class M3'):i1], 'moduli', 'exec'), G)


def tower_at(X, nx, ny, fl, ph):
    was = set(bpy.data.objects); t = house
    for p, r in (('NX, NY, FL = 7, 5, 11', f'NX, NY, FL = {nx}, {ny}, {fl}'), ('tower(0, 9.0, NX, NY, FL, 0,', f'tower(0, 9.0, NX, NY, FL, 0, seed={fl},'), ('for f in (4, 8):', f'for f in {tuple(q for q in (4, 8, 12) if q < fl - 1)}:'), ('i == 3 else', f'i == {nx // 2} else'), ('if i in (1, 2, 5):', 'if i in (1, 4):'),
                 ('NXp, NYp = 5, 3', f'NXp, NYp = {nx - 2}, {ny - 2}'), ('for f in range(2):', f'for f in range({ph}):'), ('zr = ztop + .05 + 2 * PH', f'zr = ztop + .05 + {ph} * PH'),
                 ("m.box(-4, 2, Yp + 3, Yp + 7, zr, zr + 2.4, 'lime_dark', .02); m.box(3.5, 5.5, Yp + 3, Yp + 5, zr, zr + 1.4, 'alu', .02)", "m.box(-3, 0, Yp + .4, Yp + 2.8, zr, zr + 2.0, 'lime_dark'); m.box(2, 3.6, Yp + .6, Yp + 2.2, zr, zr + 1.2, 'alu')")):
        assert p in t, p
        t = t.replace(p, r)
    exec(compile(t, 'dom', 'exec'), G); new = [o for o in bpy.data.objects if o not in was]
    for o in new:
        if not ph and o.name.split('.')[0] in ('PhCorn', 'PhRoof'): bpy.data.objects.remove(o); continue
        o.location.x += X
    b0 = G['b0']; return (b0[0] + X, b0[1] + X, b0[2], b0[3], G['ztop'] + (ph * G['PH'] + 1 if ph else 1.6))


OURS = [(-14.2, 14.2, 6.4, 28.1, 50.5), tower_at(-40, 6, 3, 14, 2), tower_at(40, 6, 3, 7, 0)]; print('блоки', [[round(v, 1) for v in q] for q in OURS], flush=True)

for o in bpy.data.objects:
    if o.type == 'LIGHT' and o.name == 'Sun': o.data.color = tuple(map(float, a.get('suncol', '1,.86,.68').split(',')))
CAM = [(CX + R * math.sin(2 * math.pi * i / N), CY - R * math.cos(2 * math.pi * i / N), H) for i in range(N)]
TG = np.array([(x, y, z) for x0, x1, y0, y1, zt in OURS for x in (x0, (x0 + x1) / 2, x1) for y in (y0, y1) for z in (2.5, 12, zt)]); CM = np.array(CAM); FROM = np.repeat(CM, len(TG), 0); TO = np.tile(TG, (len(CM), 1)); D_ = TO - FROM


def blocks(x, y, hx, hy, h):                                         # закрывает ли дом комплекс хоть в одном кадре
    if abs(x - CX) < hx + 60 and abs(y - CY) < hy + 22 or abs(x) < hx + 62 and -100 < y < 0: return True
    lo, hi = np.array((x - hx - 1, y - hy - 1, -1)), np.array((x + hx + 1, y + hy + 1, h + 1))
    with np.errstate(divide='ignore', invalid='ignore'):
        t0, t1 = (lo - FROM) / D_, (hi - FROM) / D_
    a0, a1 = np.nanmax(np.minimum(t0, t1), 1), np.nanmin(np.maximum(t0, t1), 1)
    if ((a0 < a1) & (a1 > 0) & (a0 < .985)).any(): return True
    d = CM - np.clip(CM, lo, hi); return bool((np.linalg.norm(d, axis=1) < 62).any())       # и не упирается ли в него камера


# ---- земля
def ground(name, img, tile, mul, val=(.72, 1.2)):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = [q for q in t.nodes if q.type == 'BSDF_PRINCIPLED'][0]; b.inputs['Roughness'].default_value = .95; b.inputs['Specular IOR Level'].default_value = .15
    g, mp, im, mx, nz = (t.nodes.new('ShaderNode' + k) for k in ('NewGeometry', 'Mapping', 'TexImage', 'MixRGB', 'TexNoise')); im.image = bpy.data.images.load(os.path.join(WEB, img)); mp.inputs['Scale'].default_value = (1 / tile,) * 3
    nz.inputs['Scale'].default_value = .09; nz.inputs['Detail'].default_value = 5; hs = t.nodes.new('ShaderNodeHueSaturation'); mr = t.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value, mr.inputs[2].default_value, mr.inputs[3].default_value, mr.inputs[4].default_value = .3, .7, *val
    t.links.new(g.outputs['Position'], mp.inputs[0]); t.links.new(mp.outputs[0], im.inputs[0]); mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; mx.inputs[2].default_value = (*mul, 1); t.links.new(im.outputs[0], mx.inputs[1]); t.links.new(mx.outputs[0], hs.inputs['Color'])
    t.links.new(g.outputs['Position'], nz.inputs['Vector']); t.links.new(nz.outputs[0], mr.inputs[0]); t.links.new(mr.outputs[0], hs.inputs['Value']); t.links.new(hs.outputs[0], b.inputs['Base Color']); return m


def flat(nm, col, rough=.9):
    m = bpy.data.materials.new(nm); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; return m


GR = ground('OrbGrass', 'leafy_grass_diff_1k.jpg', 3.0, (.34, .52, .24)); FAR = ground('OrbFar', 'leafy_grass_diff_1k.jpg', 9.0, (.30, .42, .22), (.55, 1.15)); AS = bpy.data.materials['asphalt']; CU = bpy.data.materials['curb']; PV = bpy.data.materials['pave']; WP = flat('OrbLine', (.72, .72, .70)); WA = flat('OrbWater', (.02, .06, .07), .04)
if a.get('yard', '1') == '1':                                         # вода: мелкая рябь вместо ровной краски
    t = WA.node_tree; b = [n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'][0]; g, nz, bp = (t.nodes.new('ShaderNode' + k) for k in ('NewGeometry', 'TexNoise', 'Bump')); nz.inputs['Scale'].default_value, nz.inputs['Detail'].default_value, nz.inputs['Distortion'].default_value = 2.6, 4, 1.2; bp.inputs['Distance'].default_value = .035; b.inputs['Base Color'].default_value = (.035, .075, .075, 1); b.inputs['IOR'].default_value = 1.33
    t.links.new(g.outputs['Position'], nz.inputs['Vector']); t.links.new(nz.outputs[0], bp.inputs['Height']); t.links.new(bp.outputs[0], b.inputs['Normal'])
for o in bpy.data.objects:
    if o.name.split('.')[0] == 'Ground': o.data.materials.clear(); o.data.materials.append(FAR); o.scale = (6, 6, 1)


def poly(nm, P, z, mat, z0=-.32):
    n = len(P); me = bpy.data.meshes.new(nm); me.from_pydata([(*p, z0) for p in P] + [(*p, z) for p in P], [], [list(range(n, 2 * n))] + [[q, (q + 1) % n, n + (q + 1) % n, n + q] for q in range(n)]); me.materials.append(mat); o = bpy.data.objects.new(nm, me); LAY.objects.link(o); return o


def slab(nm, x0, x1, y0, y1, z, mat, r=0.0):
    P = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    if r: P = [(cx + r * math.cos(t), cy_ + r * math.sin(t)) for cx, cy_, t0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)) for t in [math.radians(t0 + 90 * q / 8) for q in range(9)]]
    return poly(nm, P, z, mat)


def lawn(x0, x1, y0, y1, r=3.0):
    LAWNS.append((x0, x1, y0, y1, r))
    if a.get('yard', '1') != '1': slab('Curb', x0 - .18, x1 + .18, y0 - .18, y1 + .18, .10, CU, r + .2); slab('Lawn', x0, x1, y0, y1, .13, GR, r); return
    slab('Lawn', x0, x1, y0, y1, .13, GR, r); T_ = [(sx, sy, math.radians(t0 + 90 * q / 8)) for sx, sy, t0 in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)) for q in range(9)]; n = 36      # бордюр кольцом: стоит над газоном и над плиткой
    V = [((x1 - r if sx > 0 else x0 + r) + (r + d) * math.cos(t), (y1 - r if sy > 0 else y0 + r) + (r + d) * math.sin(t), z) for d, z in ((0, -.1), (0, .165), (.012, .175), (.138, .175), (.15, .16), (.15, -.1)) for sx, sy, t in T_]
    me = bpy.data.meshes.new('CurbRing'); me.from_pydata(V, [], [[k * n + i, (k + 1) * n + i, (k + 1) * n + (i + 1) % n, k * n + (i + 1) % n] for k in range(5) for i in range(n)]); me.materials.append(CU); LAY.objects.link(bpy.data.objects.new('CurbRing', me))


def ring(cx, cy_, r0, r1, z, mat, n=72):
    v = [(cx + r_ * math.cos(2 * math.pi * i / n), cy_ + r_ * math.sin(2 * math.pi * i / n), z) for r_ in (r0, r1) for i in range(n)]; me = bpy.data.meshes.new('Ring'); me.from_pydata(v, [], [[i, (i + 1) % n, n + (i + 1) % n, n + i][::-1] for i in range(n)]); me.materials.append(mat); LAY.objects.link(bpy.data.objects.new('Ring', me))


TR = list({o.data.name: o.data for o in bpy.data.objects if o.name.startswith('Tree6_') and o.type == 'MESH'}.values()); TH_ = {m.name: max(v.co.z for v in m.vertices) for m in TR}; TP = {}; NT = {}; LAWNS = []
LIB = a.get('nature', 'C:/Users/USER/Documents/Kalit Blender/live/kalit_nature.blend')
if a.get('yard', '1') == '1' and os.path.exists(LIB):                # живые деревья, кусты, цветы и трава из kalit_nature.py
    with bpy.data.libraries.load(LIB, link=False) as (s_, d_): d_.meshes = [m for m in s_.meshes if m.startswith('NT_')]
    NT = {m.name: m for m in d_.meshes}
    for m in {q for t_ in TR for q in t_.materials if q and 'leaf' in q.name}:      # старым клёнам — живая зелень вместо пыльной, у каждого свой оттенок
        t = m.node_tree
        for b in [n for n in t.nodes if n.type == 'BSDF_PRINCIPLED' and n.inputs['Base Color'].is_linked]:
            i = b.inputs['Base Color']; hs, oi, mr = (t.nodes.new('ShaderNode' + k) for k in ('HueSaturation', 'ObjectInfo', 'MapRange')); hs.inputs['Hue'].default_value, hs.inputs['Saturation'].default_value = .525, 1.25; mr.inputs[3].default_value, mr.inputs[4].default_value = .5, .82; t.links.new(oi.outputs['Random'], mr.inputs[0]); t.links.new(mr.outputs[0], hs.inputs['Value']); t.links.new(i.links[0].from_socket, hs.inputs['Color']); t.links.new(hs.outputs[0], i)
    TR = TR * 2 + [NT['NT_tree_small']] * 5 + [NT['NT_tree_jaca']] * 2 + [NT['NT_tree_olive']]
    TH_.update({m.name: max(v.co.z for v in m.vertices) for m in NT.values() if 'tree' in m.name or 'shrub' in m.name})
HOUSES = list(OURS); STR = []


def tree(x, y, h, gap=3.4):
    k = (round(x / 6), round(y / 6))
    if abs(x) < 16 and 40 < y < 59: return                           # площадка
    if a.get('yard', '1') == '1' and (24 < abs(x) < 58 and 39 < y < 57.6 or abs(x) < 15 and 60 < y < 77.6): return   # детская, тренажёры, перголы
    if any((x - u) ** 2 + (y - v) ** 2 < gap * gap for i in (-1, 0, 1) for j in (-1, 0, 1) for u, v in TP.get((k[0] + i, k[1] + j), ())): return
    if a.get('yard', '1') == '1' and any(x0 - 1.1 < x < x1 + 1.1 and y0 - 1.1 < y < y1 + 1.1 and not (x0 + .9 < x < x1 - .9 and y0 + .9 < y < y1 - .9) for x0, x1, y0, y1, _ in LAWNS): return   # на кромке газона деревья не сажают
    me = TR[RN.randrange(len(TR))]; h = min(h, 5.2) if 'olive' in me.name else h * 1.25 if 'jaca' in me.name else h; s = h / TH_[me.name]; w = s * RN.uniform(.85, 1.15); put(me, Matrix.Translation((x, y, 0)) @ Matrix.Rotation(RN.uniform(0, 6.28), 4, 'Z') @ Matrix.Diagonal((w, w, s, 1)), 'OrbTree', True); TP.setdefault(k, []).append((x, y))


# ---- машины: каждая одной сеткой
CARS = []; CARXY = []
for k in 'CarA CarB CarC CarD CarE CarH Park0 Park1 Park2 Park3 Park4 Park5 Park6'.split():
    q = [o for o in bpy.data.objects if o.name.startswith(k + '_p') and o.type == 'MESH']
    if not q: continue
    P = np.array([o.matrix_world @ Vector(c) for o in q for c in o.bound_box]); lo, hi = P.min(0), P.max(0); fwd = 1 if k in ('CarA', 'CarB', 'CarE') else -1
    CARS.append((join(q, ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2])), fwd))


if a.get('yard', '1') == '1':                                         # белые и серебристые кузова перекрашены: у каждой машины свой цвет
    for m in {m for me, _ in CARS for m in me.materials if m and m.name.startswith(('paint_white', 'paint_silver', 'paint_black'))}:
        t = m.node_tree; b = [n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'][0]; oi, cr = t.nodes.new('ShaderNodeObjectInfo'), t.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.interpolation = 'CONSTANT'; C_ = [(.74, .74, .72), (.30, .31, .32), (.03, .03, .035), (.05, .09, .17), (.36, .34, .30), (.20, .03, .03), (.55, .56, .57), (.09, .12, .10)]
        while len(cr.color_ramp.elements) < len(C_): cr.color_ramp.elements.new(.5)
        for j, c in enumerate(C_): e = cr.color_ramp.elements[j]; e.position = j / len(C_); e.color = (*c, 1)
        t.links.new(oi.outputs['Random'], cr.inputs[0]); t.links.new(cr.outputs[0], b.inputs['Base Color'])


def car(x, y, ang, z=.02):
    x, y, ang = x + RN.uniform(-.14, .14), y + RN.uniform(-.16, .16), ang + math.radians(RN.uniform(-2.2, 2.2)); me, w_ = CARS[RN.randrange(len(CARS))]
    if a.get('yard', '1') == '1':
        c, s_ = abs(math.cos(ang)), abs(math.sin(ang)); hx, hy = 2.7 * c + 1.15 * s_, 2.7 * s_ + 1.15 * c
        if any(abs(x - u) < hx + p and abs(y - v) < hy + q for u, v, p, q in CARXY): return
        CARXY.append((x, y, hx, hy)); ang += 0 if w_ > 0 else math.pi      # часть моделей смотрит назад: разворачиваем по ходу
    put(me, Matrix.Translation((x, y, z)) @ Matrix.Rotation(ang, 4, 'Z'), 'OrbCar')


# ---- улицы: главная вдоль x, поперечные вдоль y, параллельные через два ряда домов
EDGE = 860; XS = [s * (70 + 128 * i) for i in range(7) for s in (-1, 1)]; YS = [-86 - 92 * i for i in range(9)] + [88 + 92 * i for i in range(9)]
for s in (-1, 1): slab('Main', *sorted((s * 170, s * EDGE)), -13, 0, -.04, AS); slab('MainW', *sorted((s * 170, s * EDGE)), 0, 5, .03, PV); slab('MainW', *sorted((s * 170, s * EDGE)), -18, -13, .03, PV)
slab('Mid', *(-EDGE, EDGE), -13.02, -13.0, -.03, AS)
for y in YS:
    slab('PW', -EDGE, EDGE, y - 8.5, y + 8.5, .005, PV); slab('Par', -EDGE, EDGE, y - 5, y + 5, .015, AS)
    for i in range(-107, 108): slab('Ln', i * 8, i * 8 + 3, y - .07, y + .07, .02, WP) if abs(i) < 60 and abs(y) < 300 else None
for x in XS:
    for y0, y1 in ((-EDGE, -13), (0, EDGE)): slab('PWx', x - 8, x + 8, y0, y1, .010, PV); slab('Crs', x - 4.6, x + 4.6, y0, y1, .022, AS)
    for i in range(-50, 51):
        y = i * 8
        if abs(x) < 220 and not -16 < y < 3 and all(abs(y - q) > 8 for q in YS): slab('Ln', x - .07, x + .07, y, y + 3, .027, WP)
for y in YS + [-6.5]:                                                # поток
    for i in range(46):
        x = RN.uniform(-420, 420)
        if y == -6.5 and abs(x) < 60 or any(abs(x - q) < 8 for q in XS): continue
        lane = RN.choice((-1, 1)); car(x, y + lane * -2.6, 0 if lane > 0 else math.pi)
for x in XS[:8]:
    for i in range(26):
        y = RN.uniform(-330, 330)
        if -20 < y < 6 or any(abs(y - q) < 9 for q in YS): continue
        lane = RN.choice((-1, 1)); car(x + lane * 2.3, y, math.pi / 2 if lane > 0 else -math.pi / 2)

# ---- сквер через улицу и двор за домами
slab('ParkBase', -62.4, 62.4, -77.8, -17.9, .002 if a.get('yard', '1') == '1' else .02, PV)
for x0, x1, y0, y1 in ((-59, -22, -45, -20), (22, 59, -45, -20), (-59, -22, -75.5, -49), (22, 59, -75.5, -49), (-18.5, 18.5, -29, -20), (-18.5, 18.5, -75.5, -66)): lawn(x0, x1, y0, y1, 5.0 if x1 - x0 < 38 and y1 - y0 > 12 else 3.5)
ring(0, -47.5, 9.2, 10.0, .42, CU); ring(0, -47.5, 0.01, 9.2, .30, WA); ring(0, -47.5, 2.0, 2.4, .75, CU)
for q in range(230):
    x, y = RN.uniform(-58, 58), RN.uniform(-74.5, -21)
    if abs(x) < 20 and -64 < y < -30 or abs(abs(x) - 20.2) < 2.6 or abs(y + 47) < 3: continue
    if RN.random() < .55: tree(x, y, RN.uniform(6, 10.5), 5.4)
slab('YardBase', -62.4, 62.4, 31, 79.8, .012, PV); slab('YardLane', -61, 61, 31.5, 37.0, .02, AS)
for x0 in (-60, -19, 22):
    lawn(x0, x0 + 37, 40, 56, 5); lawn(x0, x0 + 37, 60, 77, 5)
    for q in range(26): tree(RN.uniform(x0 + 2, x0 + 35), RN.uniform(42, 75), RN.uniform(6, 10), 5.2)
for i in range(38):
    if RN.random() < .72: car(-56 + i * 3.0, 34.0 + 0.6, math.pi / 2 if RN.random() < .5 else -math.pi / 2)
RB = bpy.data.materials.new('OrbPlay'); RB.use_nodes = True; RB.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.42, .16, .09, 1); RB.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .9
slab('Court', -14, 14, 42, 57, .15, RB, .5); [slab('CL', *q, .165, WP) for q in ((-13.2, 13.2, 42.7, 42.8), (-13.2, 13.2, 56.2, 56.3), (-13.2, -13.1, 42.7, 56.3), (13.1, 13.2, 42.7, 56.3), (-.05, .05, 42.7, 56.3))]; ring(0, 49.5, 1.75, 1.85, .166, WP)
for sx in (-1, 1):
    lawn(*sorted((sx * 17.4, sx * 24.6)), 8.2, 28.3, 1.5); lawn(*sorted((sx * 55.0, sx * 60.4)), 8.2, 28.3, 1.5)
    for y in (11, 17.5, 24.5): tree(sx * 21, y, 6.4); tree(sx * 57.6, y, 7.0)

if a.get('yard', '1') == '1': exec(compile(open(os.path.join(HERE, 'kalit_yard.py'), encoding='utf-8').read(), 'kalit_yard', 'exec'))

# ---- квартал: ряды домов между улицами
rows = []; ys = sorted(YS + [-6.5])
for u, v in zip(ys, ys[1:]):
    m = (u + v) / 2; rows += [(u + 9 + 11, 0), (v - 9 - 11, 1)] if v - u > 70 else [(m, 0)]
xs = sorted(XS); cnt = 0
for y, s in rows + [(ys[0] - 24, 1), (ys[-1] + 24, 0)]:
    for u, v in zip(xs, xs[1:]):
        x = u + 9.5; d = math.hypot((u + v) / 2, y)
        while x < v - 34:
            hi_ = 1 if d < 330 else 2; Q = [q for q in SRC_ if q['hx'] * 2 < v - 9 - x]
            RN.shuffle(Q); g = 0
            for q in Q:
                if not blocks(x + q['hx'], y, q['hx'], q['hy'], q['h']):
                    if RN.random() < .93:
                        put(q['me'], Matrix.Translation((x + q['hx'], y, 0)) @ Matrix.Rotation(math.pi if s else 0, 4, 'Z') @ Matrix.Diagonal((1, 1, RN.choice((.72, .86, 1, 1.12, 1.28)) if a.get('yard', '1') == '1' and not blocks(x + q['hx'], y, q['hx'], q['hy'], q['h'] * 1.3) else 1, 1)), 'OrbHouse'); HOUSES.append((x, x + 2 * q['hx'], y - q['hy'], y + q['hy'], q['h'])); cnt += 1
                    g = 2 * q['hx']; break
            x += (g or 16) + RN.uniform(4, 9)
print('домов', cnt, flush=True)
HB = np.array(HOUSES)
def free(x, y, p=2.2):
    if ((HB[:, 0] - p < x) & (x < HB[:, 1] + p) & (HB[:, 2] - p < y) & (y < HB[:, 3] + p)).any(): return False
    return not (-15 < y < 1.5 or any(abs(x - q) < 6 for q in XS) or any(abs(y - q) < 6.2 for q in YS))
for u, v in zip(ys, ys[1:]):                                         # дворы: газон между рядами
    for p, q in zip(xs, xs[1:]):
        if abs(p + q) < 2 and -90 < u < 88: continue
        if math.hypot((p + q) / 2, (u + v) / 2) < 700: slab('Yard', p + 9, q - 9, u + (11 if u != -6.5 else 14), v - (11 if v != -6.5 else 14), .035, GR, 4)
for q in range(14000):
    r_ = 60 + 800 * RN.random() ** .8; t = RN.uniform(0, 6.2832); x, y = r_ * math.cos(t), r_ * math.sin(t)
    if abs(x) < 62 and -78 < y < 80 or not free(x, y): continue
    tree(x, y, RN.uniform(6.5, 12), 5.0 if r_ < 300 else 7)
for y in YS + [-15.4, 2.6]:                                          # аллеи вдоль улиц
    for i in range(-46, 47):
        x = i * 9.5 + RN.uniform(-.8, .8)
        if abs(y) < 20 and abs(x) < 72: continue
        for s in ((-1, 1) if abs(y) > 20 else (0,)):
            if all(abs(x - q) > 8 for q in XS): tree(x, y + s * 6.9, RN.uniform(6, 8.5), 4)
for q in range(5200):                                                # пояс зелени до гор
    r_ = 860 + 2300 * RN.random() ** 1.5; t = RN.uniform(0, 6.2832); tree(r_ * math.cos(t), r_ * math.sin(t), RN.uniform(9, 16), 6)
if a.get('yard', '1') == '1': exec(compile(open(os.path.join(HERE, 'kalit_logic.py'), encoding='utf-8').read(), 'kalit_logic', 'exec'))
print('деревьев', sum(map(len, TP.values())), 'видов', len(TR), flush=True)
from mathutils import noise as NO                                  # горы на горизонте: гребни из шума, выше на северо-востоке
MT = flat('OrbHill', (.075, .085, .075)); n, nr = 900, 26; V, F_ = [], []
for j in range(nr):
    r_ = 3700 + 130 * j; k = math.sin(math.pi * min(1, j / (nr - 6))) if j < nr - 6 else 0
    for i in range(n):
        t = 2 * math.pi * i / n; x, y = r_ * math.cos(t), r_ * math.sin(t); z = NO.ridged_multi_fractal((x / 1500, y / 1500, 3.1), .95, 2.1, 6, 1.0, 2.0)
        V.append((x, y, -4 + k * 230 * max(0, z * .62 - .12) * (.62 + .38 * math.cos(t - .9))))
for j in range(nr - 1):
    for i in range(n): F_.append([j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i])
me = bpy.data.meshes.new('Hills'); me.from_pydata(V, [], F_); me.materials.append(MT); me.polygons.foreach_set('use_smooth', [True] * len(F_)); put(me, Matrix(), 'Hills')

if not NIGHT and a.get('yard', '1') == '1':                          # днём люстры почти везде выключены
    m = bpy.data.materials.get('in_lamp')
    for e in [q for q in m.node_tree.nodes if q.type == 'EMISSION'] if m else []:
        t = m.node_tree; g, dv, fl_, wn, gt = (t.nodes.new('ShaderNode' + k) for k in ('NewGeometry', 'VectorMath', 'VectorMath', 'TexWhiteNoise', 'Math')); dv.operation = 'DIVIDE'; dv.inputs[1].default_value = (3.3, 3.3, 3.3); fl_.operation = 'FLOOR'; gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = .93
        t.links.new(g.outputs['Position'], dv.inputs[0]); t.links.new(dv.outputs[0], fl_.inputs[0]); t.links.new(fl_.outputs[0], wn.inputs[0]); t.links.new(wn.outputs['Value'], gt.inputs[0]); t.links.new(gt.outputs[0], e.inputs[1])
if NIGHT:                                                            # вечер: в части комнат горит свет, витрины и фонари ярче
    for m in bpy.data.materials:
        nm = m.name.split('.')[0]
        if not m.use_nodes: continue
        t = m.node_tree; B_ = [q for q in t.nodes if q.type == 'BSDF_PRINCIPLED']
        if nm in ('in0', 'in1', 'in2', 'in_wood', 'in_curt', 'in_curt2') and B_:
            g, dv, fl_, wn, cr, hs = (t.nodes.new('ShaderNode' + k) for k in ('NewGeometry', 'VectorMath', 'VectorMath', 'TexWhiteNoise', 'Math', 'MixRGB'))
            dv.operation = 'DIVIDE'; dv.inputs[1].default_value = (3.3, 3.3, 3.3); fl_.operation = 'FLOOR'; t.links.new(g.outputs['Position'], dv.inputs[0]); t.links.new(dv.outputs[0], fl_.inputs[0]); t.links.new(fl_.outputs[0], wn.inputs[0])
            cr.operation = 'GREATER_THAN'; cr.inputs[1].default_value = 1 - f('lit', .42); t.links.new(wn.outputs['Value'], cr.inputs[0])
            lv = {'in0': 1.0, 'in1': .8, 'in2': .55, 'in_wood': .45, 'in_curt': 1.1, 'in_curt2': .7}[nm] * f('room', .55); ml = t.nodes.new('ShaderNodeMath'); ml.operation = 'MULTIPLY'; ml.inputs[1].default_value = lv; t.links.new(cr.outputs[0], ml.inputs[0])
            hs.inputs[1].default_value = (1, .50, .20, 1); hs.inputs[2].default_value = (1, .74, .46, 1); t.links.new(wn.outputs['Color'], hs.inputs[0]); t.links.new(hs.outputs[0], B_[0].inputs['Emission Color']); t.links.new(ml.outputs[0], B_[0].inputs['Emission Strength'])
if NIGHT or a.get('yard', '1') == '1':
    LP = []                                                          # фонари вдоль всех улиц рядом с комплексом: столбы стоят всегда, свет только вечером
    ld = bpy.data.lights.new('StreetLamp', 'POINT'); ld.energy = f('lamp', 420); ld.color = (1, .72, .42); ld.shadow_soft_size = .25
    bm_ = bpy.data.materials.new('LampBall'); bm_.use_nodes = True; bm_.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (1, .74, .45, 1); bm_.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 30 if NIGHT else 0
    me = bpy.data.meshes.new('LampBall'); b_ = bmesh.new(); bmesh.ops.create_uvsphere(b_, u_segments=10, v_segments=6, radius=.28); bmesh.ops.create_cone(b_, segments=6, radius1=.07, radius2=.06, depth=7, matrix=Matrix.Translation((0, 0, -3.6))); b_.to_mesh(me); b_.free(); me.materials.append(bm_); pm_ = bpy.data.materials.get('anod'); me.materials.append(pm_)
    for q in me.polygons: q.material_index = int(q.center.z < -.3)
    for y in (-15.2, 2.2, *[q + s_ * 6.4 for q in YS if abs(q) < 200 for s_ in (-1, 1)]):
        for i in range(-9, 10): LP.append((i * 22 + 7, y))
    for x in [q + s_ * 5.6 for q in XS if abs(q) < 220 for s_ in (-1, 1)]:
        for i in range(-7, 9): LP.append((x, i * 22 + 4))
    LP += [(x, y) for x in (-20, 20) for y in (-25, -38, -57, -70, 42, 56, 70)] + [(x, 38.6) for x in range(-55, 60, 18)]
    for x, y in LP:
        if a.get('yard', '1') == '1':                                     # не в кроне и не в машине: отходим вдоль дорожки, пока не станет свободно
            for d_ in (0, 1.5, -1.5, 3, -3, 4.5, -4.5):
                u, v = (x + d_, y) if abs(y) > 24 and abs(x) > 24 or abs(y) < 24 else (x, y + d_)
                if np.hypot(TXY[:, 0] - u, TXY[:, 1] - v).min() > 2.6 and not ONROAD(u, v, .1) and not any(abs(u - p) < q_ + .4 and abs(v - r) < w + .4 for p, r, q_, w in CARXY) and not any(x0 - .3 < u < x1 + .3 and y0 - .3 < v < y1 + .3 for x0, x1, y0, y1, _ in OURS): x, y = u, v; break
            else: continue
        put(me, Matrix.Translation((x, y, 7.0)), 'Lamp')
        if not NIGHT: continue
        o = bpy.data.objects.new('LampL', ld); o.location = (x, y, 6.4); LAY.objects.link(o); o.visible_glossy = False; o.visible_camera = False
    print('фонарей', len(LP), flush=True)

cd = bpy.data.cameras.new('Orbit'); co = bpy.data.objects.new('Orbit', cd); sc.collection.objects.link(co); sc.camera = co; cd.lens = LENS; cd.clip_start = .5; cd.clip_end = 9000
cy.samples = int(a.get('spp', 80)); sc.render.resolution_x, sc.render.resolution_y = map(int, a.get('res', '1920x1080').split('x')); sc.render.use_motion_blur = False
sc.frame_set(int(a.get('frame', 20))); sc.render.use_simplify = True; cy.texture_limit_render = a.get('tex', '1024')      # с высоты мелкая текстура не видна, а память спасает
bpy.data.orphans_purge(do_recursive=True); print('СОБРАНО', round(time.time() - T0), 'с, граней в памяти', sum(len(m.polygons) for m in bpy.data.meshes) // 1000, 'тыс.', sorted(((len(m.polygons) // 1000, m.users, m.name) for m in bpy.data.meshes), reverse=True)[:14], flush=True)
if a.get('save'): bpy.ops.wm.save_as_mainfile(filepath=a['save'], compress=False)
for i in ([int(v) for v in a['list'].split(',')] if a.get('list') else range(N)):
    o_ = '%s/orbit_%03d.exr' % (a['dir'], i)
    if os.path.exists(o_) or os.path.exists(o_[:-3] + 'png'): continue
    V_ = a['cam'].split('/')[i % len(a['cam'].split('/'))].split(';') if a.get('cam') else None; cd.lens = float(V_[2]) if V_ and len(V_) > 2 else LENS
    eye, at = [Vector(map(float, q.split(','))) for q in V_[:2]] if V_ else (Vector(CAM[i]), Vector((CX, CY, TH)))   # cam=глаз;цель;объектив/следующий… — отдельные ракурсы
    co.location = eye; co.rotation_euler = (at - co.location).to_track_quat('-Z', 'Y').to_euler()   # кадр 0 — со стороны улицы, дальше против часовой
    if a.get('pano'): cd.type, cd.panorama_type = 'PANO', 'EQUIRECTANGULAR'      # вид из окна для сцен комнат: круговой снимок с высоты квартиры, середина смотрит на цель
    cd.dof.use_dof = bool(V_ and len(V_) > 3); cd.dof.focus_distance, cd.dof.aperture_fstop = (at - eye).length, float(V_[3]) if V_ and len(V_) > 3 else 8
    cy.seed = i; sc.render.filepath = o_; t = time.time(); bpy.ops.render.render(write_still=True); print('КАДР', i, round(time.time() - t, 1), 'с', flush=True)
