# -*- coding: utf-8 -*-
"""Книжный и цветочный: настоящие книги и цветы вместо заготовок. run.ps1 shop_real.py <лог> src=street.blend lib=lib.blend out=… mesh=… (mesh — та же сцена с простыми оболочками, для walk_mesh)"""
import bpy, sys, math, random, bmesh, numpy as np
from mathutils import Matrix, Vector
a = dict(x.split('=', 1) for x in sys.argv[sys.argv.index('--') + 1:]); assert a['src'] not in (a['out'], a['mesh']); bpy.ops.wm.open_mainfile(filepath=a['src'], use_scripts=False); bpy.context.view_layer.update(); RN = random.Random(11); sc = bpy.context.scene
F0, YB, x0, x1 = .05, 12.2, 1.65, 4.95; ZS = [.12 + i * .36 for i in range(10)]; T_, R_, S_ = Matrix.Translation, Matrix.Rotation, Matrix.Scale
with bpy.data.libraries.load(a['lib'], link=False) as (s, t): t.meshes = [n for n in s.meshes if n[:3] in ('LB_', 'LF_', 'LT_', 'LL_')]
L = {m.name: m for m in t.meshes}; col = bpy.data.collections.new('ShopReal'); sc.collection.children.link(col); NEW = []
def put(me, M, kind='b'): o = bpy.data.objects.new('ShR_' + me.name[3:], me); o.matrix_world = M; col.objects.link(o); NEW.append((o, kind)); return o
def dims(me): v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); return v.min(0), v.max(0)
for n in ('Sh_books', 'Sh_flowers', 'Sh_bq', 'Sh_bq2'): bpy.data.objects.remove(bpy.data.objects[n])

# --- книги
B = [(m, dims(m)) for n, m in L.items() if n.startswith('LB_book')]; MAG = [(m, dims(m)) for n, m in L.items() if n[:7] in ('LB_maga', 'LB_cata')]; print('книг', len(B), 'журналов', len(MAG))
B = [(m, hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) for m, (lo, hi) in B]; MAG = [(m, hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) for m, (lo, hi) in MAG]; bag = []
def nxt():
    global bag
    if not bag: bag = B[:]; RN.shuffle(bag)
    return bag.pop()
FLAT = R_(-math.pi / 2, 4, 'Z') @ R_(-math.pi / 2, 4, 'Y')          # лежит обложкой вверх, верхом от улицы
FACE = R_(-math.pi / 2, 4, 'Z')                                      # стоит обложкой к улице
def row(p, q, W, z):
    """p..q — отрезок полки, W(u, d) — точка: вдоль полки и вглубь; поворот приходит вместе с ней."""
    u = p
    while u < q - .02:
        m, w, d, h = nxt(); s = RN.uniform(.88, 1.16); r = RN.random()
        if r < .05: u += RN.uniform(.03, .1); continue
        if r < .11 and u + d * s + .02 < q:                         # обложкой вперёд, пачкой
            for j in range(RN.randrange(2, 4)): put(m, W(u + d * s / 2, .03 + w * s * (j + .5)) @ T_((0, 0, z)) @ FACE @ S_(s, 4) @ T_((0, -d / 2, 0)))
            u += d * s + .02; continue
        if r < .15 and u + h * s + .02 < q:                         # стопка лёжа корешком к нам
            k = 0
            for j in range(RN.randrange(3, 6)):
                m, w, d, h = nxt(); put(m, W(u + .13, .012 + RN.uniform(0, .012)) @ T_((0, 0, z + k + w * s / 2)) @ R_(math.pi / 2, 4, 'Y') @ S_(s, 4) @ T_((0, 0, -h / 2))); k += w * s
                if k > .2: break
            u += .27; continue
        for j in range(RN.choice((1, 1, 1, 1, 2, 3))):               # одна книга или несколько одинаковых рядом
            if u + w * s > q: u = q; break
            put(m, W(u + w * s / 2, .012 + RN.uniform(0, .014)) @ T_((0, 0, z)) @ R_(RN.uniform(-.02, .02), 4, 'Z') @ S_(s, 4)); u += w * s + .0015
back = lambda u, d: T_((u, YB - .285 + d, 0)); left = lambda u, d: T_((x0 + .335 - d, u, 0)) @ R_(math.pi / 2, 4, 'Z'); right = lambda u, d: T_((x1 - .335 + d, u, 0)) @ R_(-math.pi / 2, 4, 'Z')
for z in ZS[:-1]:
    z += .029
    for p, q in ((x0 + .37, x0 + 1.09), (x0 + 1.14, x0 + 2.14), (x0 + 2.19, x1 - .37)): row(p, q, back, z)
    ys = np.linspace(7.7, YB - .35, 5); st = (YB - .35 - 7.7) / 4
    for y in ys[:-1]: row(y + .035, y + st - .01, left, z); row(y + .035, y + st - .01, right, z)
tx, ty = (x0 + x1) / 2, 9.2
for i in range(4):
    for j in range(6):
        if (i, j) in ((0, 5), (0, 4)): continue                      # здесь настольная лампа
        m, w, d, h = nxt(); X, Y, z = tx - .37 + i * .245, ty - .64 + j * .255, .781
        for _ in range(RN.randrange(2, 6)): put(m, T_((X, Y, z + w / 2)) @ R_(RN.uniform(-.05, .05), 4, 'Z') @ FLAT @ T_((0, -d / 2, -h / 2))); z += w
for X0 in (x0 + .33, x1 - .33):
    for i in range(2): m, w, d, h = nxt(); put(m, T_((X0 - .115 + i * .23, 7.13 + (i % 2) * .05, .702)) @ R_(-.2, 4, 'X') @ FACE @ S_(1.12, 4) @ T_((0, -d / 2, 0)))
print('книг расставлено', len(NEW))

# --- цветы
def tint(me, name, mul, sat=1.0, val=1.0):
    q = me.copy(); q.name = me.name + '_' + name
    for i, m in enumerate(q.materials):
        if not any(k in m.name for k in ('flower', 'bloom')): continue
        k = m.name.split('.')[0] + '_' + name; c = bpy.data.materials.get(k)
        if not c:
            c = m.copy(); c.name = k; T = c.node_tree
            for l in list(T.links):
                if l.to_socket.name in ('Base Color', 'Color') and l.to_node.type in ('BSDF_PRINCIPLED', 'BSDF_TRANSLUCENT'):
                    h = T.nodes.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value = sat; h.inputs['Value'].default_value = val; x = T.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; x.inputs[7].default_value = (*mul, 1); f, t = l.from_socket, l.to_socket; T.links.new(f, h.inputs['Color']); T.links.new(h.outputs[0], x.inputs[6]); T.links.new(x.outputs[2], t)
        q.materials[i] = c
    return q
HY = dict(white=((1, .98, .92), .5, 1.25), blush=((1, .72, .72), .4, 1.25), blue=((.62, .74, 1), .4, 1.2), lilac=((.80, .66, .95), .4, 1.2), cream=((1, .90, .70), .5, 1.25)); H0 = [m for n, m in L.items() if n.startswith('LF_white')]; hyd = {k: [tint(m, k, *v) for m in H0] for k, v in HY.items()}; hyd['red'] = [m for n, m in L.items() if n.startswith('LF_red')]
TU = dict(coral=((1, 1, 1), 1.1, 1.0), white=((1, .97, .90), .12, 1.5), pink=((1, .55, .62), .15, 1.45), yellow=((1, .78, .22), .12, 1.5), plum=((.52, .22, .42), .15, 1.3)); TP = {}
for k, v in TU.items():
    TP[k] = []
    for n in ('LT_Tulip', 'LT_tulip_02', 'LT_tulip_03', 'LT_tulip_04'):
        m = tint(L[n], k, *v); c = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', c); c = c.reshape(-1, 3); b = c[c[:, 2] < c[:, 2].min() + .02].mean(0); m.transform(T_((-b[0], -b[1], -c[:, 2].min()))); TP[k].append((m, float(np.ptp(c[:, 2]))))
LEAF = L['LT_tulip_05']; HL = [m for n, m in L.items() if n.startswith('LL_')]; SV, SF = [], []
def stem(p, q, r=.0035):
    d = (q - p).normalized(); u = d.orthogonal().normalized(); w = d.cross(u); i = len(SV); mid = (p + q) / 2 + Vector((0, 0, .012))
    for c in (p, mid, q): SV.extend(tuple(c + (u * math.cos(t) + w * math.sin(t)) * r) for t in np.linspace(0, 2 * math.pi, 9)[:-1])
    for k in (0, 8): SF.extend([i + k + j, i + k + (j + 1) % 8, i + k + 8 + (j + 1) % 8, i + k + 8 + j] for j in range(8))
def hydr(x, y, z, top, cs, n=8, r=.115, s=1.55):
    for i in range(n):
        t, q = i * 2.4 + 1, math.sqrt((i + .3) / n); p = Vector((x + math.cos(t) * q * r, y + math.sin(t) * q * r, top + .10 + (1 - q * q) * .075 + RN.uniform(-.01, .01))); ax = Vector((-math.sin(t), math.cos(t), 0)); k = s * RN.uniform(.85, 1.12)
        put(RN.choice(hyd[RN.choice(cs)]), T_(p) @ R_(q * .8, 4, ax) @ R_(RN.uniform(0, 6.3), 4, 'Z') @ S_(k, 4), 'f'); stem(Vector((x + (p.x - x) * .25, y + (p.y - y) * .25, z)), p - Vector((0, 0, .02)))
    for i in range(4):
        t = i * 1.571 + RN.uniform(-.2, .2); put(RN.choice(HL), T_((x + math.cos(t) * r * .62, y + math.sin(t) * r * .62, top + .045)) @ R_(RN.uniform(0, 6.3), 4, 'Z') @ S_(RN.uniform(.62, .8), 4), 'l')
def tulp(x, y, z, top, cs, n=17, r=.10):
    for i in range(n):
        t, q = i * 2.4, math.sqrt((i + .5) / n); m, h = TP[RN.choice(cs)][RN.choice((0, 1, 1, 2, 2, 2, 3))]; H = top - z + .15 + (1 - q * q) * .05 + RN.uniform(-.02, .02); k = min(1.5, H / h)
        ax = Vector((-math.sin(t), math.cos(t), 0)); zz = z + max(0, H - h * k); put(m, T_((x + math.cos(t) * q * r * .55, y + math.sin(t) * q * r * .55, zz)) @ R_(q * .24, 4, ax) @ R_(RN.uniform(0, 6.3), 4, 'Z') @ S_(k, 4), 'f')
    for i in range(4): put(LEAF, T_((x, y, z + .03)) @ R_(i * 1.57 + RN.uniform(0, .6), 4, 'Z') @ S_(1.0 * (top - z + .10) / .277, 4), 'l')
g = bpy.data.objects['Sh_gul']; gv = np.empty(len(g.data.vertices) * 3, np.float32); g.data.vertices.foreach_get('co', gv); gv = gv.reshape(-1, 3) @ np.array(g.matrix_world)[:3, :3].T + np.array(g.matrix_world)[:3, 3]
rows = [(-11.0 + j * .37, 9.17 + i * .34, .3 + i * .3) for i in range(3) for j in range(6)] + [(-11.55 + 1.75 * math.cos(t), 9 + 1.75 * math.sin(t), F0) for t in np.radians(np.arange(188, 268, 13))] + [(-11.55 + 1.35 * math.cos(t), 9 + 1.35 * math.sin(t), F0 + .32) for t in np.radians(np.arange(192, 268, 17))]
MIX = [['white'], ['blush'], ['cream', 'white'], ['lilac'], ['blush', 'white'], ['blue'], ['red', 'blush']]; TM = [['white'], ['pink'], ['coral'], ['yellow', 'white'], ['plum', 'pink'], ['pink', 'white']]
for k, (x, y, z) in enumerate(rows):
    w = gv[(np.abs(np.hypot(gv[:, 0] - x, gv[:, 1] - y) - .13) < .012) & (gv[:, 2] > z + .2) & (gv[:, 2] < z + .36)]; top = float(w[:, 2].max()) if len(w) else z + .28; assert len(w), (k, x, y)
    if (k + k // 6) % 2: tulp(x, y, z + .06, top, TM[(k * 5 + k // 6) % 6])
    else: hydr(x, y, z + .10, top, MIX[(k * 3 + k // 6) % 7])
hydr(.3, 10.6, 1.20, 1.33, ['white', 'blush'], 6, .085, 1.35); c, s = math.cos(math.radians(20)), math.sin(math.radians(20)); hydr(11.7 - .1 * c - .05 * s, 8.9 - .1 * s + .05 * c, .86, 1.0, ['blush', 'cream'], 6, .085, 1.3)
me = bpy.data.meshes.new('ShStems'); me.from_pydata(SV, [], SF); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.append(bpy.data.materials['sh_stem']); col.objects.link(bpy.data.objects.new('ShStems', me))
for n in ('Sh_gul',): me = bpy.data.objects[n].data; me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(30))
print('всего', len(NEW)); bpy.context.view_layer.update(); bpy.ops.wm.save_as_mainfile(filepath=a['out'], compress=False, relative_remap=False)
# --- та же сцена, но книги и цветы простыми оболочками
V, F, hull = [], [], {}
def shape(me, kind):
    if me.name in hull: return hull[me.name]
    if kind == 'b': lo, hi = dims(me); v = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]; f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    else:
        c = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', c); c = c.reshape(-1, 3); c = c[c[:, 2] > c[:, 2].max() - .085] if 'ulip' in me.name else c; c = c[::max(1, len(c) // 900)]; b = bmesh.new(); [b.verts.new(p) for p in c]; r = bmesh.ops.convex_hull(b, input=b.verts); [b.verts.remove(x) for x in list(b.verts) if not x.link_faces]; bmesh.ops.remove_doubles(b, verts=b.verts, dist=.012); b.verts.index_update(); v = [tuple(x.co * .93) if 'ulip' not in me.name else tuple(x.co) for x in b.verts]; f = [[q.index for q in p.verts] for p in b.faces]; b.free()
    hull[me.name] = (v, f); return v, f
for o, kind in NEW:
    if kind == 'l': continue
    v, f = shape(o.data, kind); i = len(V); M_ = o.matrix_world.copy(); V += [tuple(M_ @ Vector(p)) for p in v]; F += [[i + t for t in q] for q in f]
for o, _ in NEW: bpy.data.objects.remove(o)
me = bpy.data.meshes.new('Sh_proxy'); me.from_pydata(V, [], F); me.materials.append(bpy.data.materials['sh_stem']); o = bpy.data.objects.new('Sh_books', me); sc.collection.objects.link(o); print('оболочки: граней', len(F)); bpy.ops.wm.save_as_mainfile(filepath=a['mesh'], compress=False, relative_remap=False); print('ГОТОВО')
