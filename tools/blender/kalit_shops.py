# -*- coding: utf-8 -*-
"""Магазины первого этажа: вместо пустых коробок за стеклом — цветочный, кофейня, лобби, книжный и мебельный салон, у каждого своя дверь и вывеска.
У соседних домов вместо глухих штор — простые витрины с полками и светом.
run.ps1 kalit_shops.py <лог> blend=улица.blend out=улица2.blend [tex=1024]
План: x вдоль улицы, y вглубь дома, стекло на y≈6.5, z вверх."""
import bpy, sys, os, math, random, numpy as np
from mathutils import Matrix, Vector
a = dict(q.split('=', 1) for q in sys.argv[sys.argv.index('--') + 1:]); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); INB = os.path.join(ROOT, 'assets-inbox')
bpy.ops.wm.open_mainfile(filepath=a['blend'], use_scripts=False, load_ui=False); sc = bpy.context.scene; RN = random.Random(11); TEX = int(a.get('tex', 1024))
F0, H, YF, YB, XL, XR = .05, 4.44, 6.62, 12.2, -14.0, 14.0           # пол, потолок, линия стекла, задняя стена, края
CO = bpy.data.collections.new('Shops'); sc.collection.children.link(CO)


# ------------------------------------------------------------------ материалы
def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]; return [((v + .055) / 1.055) ** 2.4 if v > .04045 else v / 12.92 for v in c]


MT = {}
def mat(name, col='#888888', r=.5, metal=0.0, emit=0.0, coat=0.0):
    if name in MT: return MT[name]
    m = bpy.data.materials.new('sh_' + name); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']; c = (*lin(col), 1)
    p.inputs['Base Color'].default_value = c; p.inputs['Roughness'].default_value = r; p.inputs['Metallic'].default_value = metal; p.inputs['Coat Weight'].default_value = coat
    if emit: p.inputs['Emission Color'].default_value = c; p.inputs['Emission Strength'].default_value = emit
    MT[name] = m; return m


def tex(name, folder, tile, mul=(1, 1, 1), r=None, rot=0.0, bump=.3):
    """Поверхность 4K в мировых метрах."""
    m = bpy.data.materials.new('sh_' + name); m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links.new; p = N['Principled BSDF']; k = os.path.basename(folder)
    def pic(q):
        for ext in ('_4k.jpg', '.jpg'):
            f = os.path.join(INB, folder, '%s_%s%s' % (k, q, ext))
            if os.path.exists(f):
                have = [i for i in bpy.data.images if bpy.path.basename(i.filepath) == os.path.basename(f)]
                if have: return have[0]
                im = bpy.data.images.load(f); im.name = 'sh_%s_%s' % (k, q)
                if im.size[0] > 2048: im.scale(2048, 2048 * im.size[1] // im.size[0]); im.pack()   # видно с пяти метров: 2K хватает, бережём память видеокарты
                return im
    ge, mp = N.new('ShaderNodeNewGeometry'), N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / tile,) * 3; mp.inputs['Rotation'].default_value[2] = rot; L(ge.outputs['Position'], mp.inputs[0])
    def node(im, data):
        e = N.new('ShaderNodeTexImage'); e.image = im; e.projection = 'BOX'; e.projection_blend = .1; L(mp.outputs[0], e.inputs[0])
        if data: im.colorspace_settings.name = 'Non-Color'
        return e
    e = node(pic('diff'), False); mx = N.new('ShaderNodeVectorMath'); mx.operation = 'MULTIPLY'; mx.inputs[1].default_value = mul; L(e.outputs[0], mx.inputs[0]); L(mx.outputs[0], p.inputs['Base Color'])
    ro = pic('rough')
    if r is not None: p.inputs['Roughness'].default_value = r
    elif ro: L(node(ro, True).outputs[0], p.inputs['Roughness'])
    bw, bp = N.new('ShaderNodeRGBToBW'), N.new('ShaderNodeBump'); L(e.outputs[0], bw.inputs[0]); L(bw.outputs[0], bp.inputs['Height']); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = .002; L(bp.outputs[0], p.inputs['Normal'])
    MT[name] = m; return m


tex('parquet', 'surfaces_4k/herringbone_parquet', 1.7, (.95, .9, .84)); tex('oak', 'surfaces_4k/oak_veneer_01', 1.5, (.92, .86, .78)); tex('walnut', 'surfaces_v4/natural_walnut_veneer', 1.5, (.8, .74, .7)); tex('granite', 'surfaces_4k/granite_tile', 2.2, (1.15, 1.12, 1.05), r=.22)
tex('stucco', 'surfaces_4k/white_stucco', 2.4, (.92, .89, .83)); tex('viola', 'surfaces_v4/viola', 2.6, r=.12, bump=0); tex('calacatta', 'surfaces_v4/calacatta', 2.4, r=.14, bump=0); tex('tiles', 'surfaces_4k/long_white_tiles', 1.1, (.42, .52, .45), r=.2)
mat('green', '#33443A', .75); mat('sand', '#CFC3AF', .85); mat('graph', '#2B2A29', .6); mat('white', '#E8E4DC', .7); mat('black', '#151413', .45); mat('brass', '#B08A4E', .28, 1); mat('steel', '#B9BBBC', .25, 1); mat('kraft', '#B08D62', .85); mat('paper', '#EFE9DC', .8); mat('cream', '#EFE6D3', .5)
mat('led', '#FFE3BE', .5, emit=9); mat('bulb', '#FFD9A6', .5, emit=16); mat('sign', '#FFE6C0', .5, emit=5.5); mat('green_l', '#4E6B35', .6); mat('stem', '#5D7A3C', .6); mat('soil', '#33261C', .95); mat('terr', '#A9623F', .8); mat('bucket', '#9AA09E', .35, .8)
GL = bpy.data.materials.get('wglass')
BOOK = [mat('bk%d' % i, c, .7) for i, c in enumerate(('#7A2E26', '#27405A', '#D9CDB4', '#1F1E1D', '#3F5A46', '#B9812F', '#8D8A84', '#C9B9A0', '#53314A', '#E7E1D4', '#A4492F', '#2F6470'))]
CLOTH = [mat('cl%d' % i, c, .9) for i, c in enumerate(('#D6CCBC', '#2C2F36', '#8A6B4F', '#A9A49B', '#55624F', '#E6E1D8', '#7C3B34', '#46566B'))]
ROSE = [mat('fl%d' % i, c, .6) for i, c in enumerate(('#E9C9C4', '#C2354A', '#F2EDE2', '#E79A5B', '#D77C93', '#8C6FB0', '#F0D27A', '#B3293A'))]


class Mesh:
    """Много простых деталей одним объектом."""
    def __init__(s, n): s.n, s.v, s.f, s.m, s.ms, s.sm = n, [], [], [], [], False
    def mi(s, m):
        m = MT[m] if isinstance(m, str) else m
        if m not in s.ms: s.ms.append(m)
        return s.ms.index(m)
    def box(s, x0, x1, y0, y1, z0, z1, m, M=None):
        i = len(s.v); P = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]; s.v += [tuple(M @ Vector(p)) for p in P] if M else P
        s.f += [[i + t for t in q] for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]; s.m += [s.mi(m)] * 6
    def poly(s, P, m): i = len(s.v); s.v += P; s.f.append(list(range(i, i + len(P)))); s.m.append(s.mi(m))
    def lathe(s, x, y, z, prof, m, n=20):
        i = len(s.v); k = s.mi(m)
        for r, h in prof: s.v += [(x + r * math.cos(t * 2 * math.pi / n), y + r * math.sin(t * 2 * math.pi / n), z + h) for t in range(n)]
        for j in range(len(prof) - 1): s.f += [[i + j * n + t, i + j * n + (t + 1) % n, i + (j + 1) * n + (t + 1) % n, i + (j + 1) * n + t] for t in range(n)]; s.m += [k] * n
        s.f += [[i + t for t in range(n)][::-1], [i + (len(prof) - 1) * n + t for t in range(n)]]; s.m += [k] * 2
    def add(s, V, F, m, M): i = len(s.v); s.v += [tuple(M @ Vector(p)) for p in V]; s.f += [[i + t for t in q] for q in F]; s.m += [s.mi(m)] * len(F)
    def data(s, bev=0.0):
        me = bpy.data.meshes.new(s.n); me.from_pydata(s.v, [], s.f); [me.materials.append(m) for m in s.ms]; me.polygons.foreach_set('material_index', s.m); me.update(); me.uv_layers.new(name='UVMap')
        import bmesh; b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free()
        if s.sm: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(40))
        return me
    def put(s, M=None, bev=.004):
        o = bpy.data.objects.new(s.n, s.data()); CO.objects.link(o)
        if M: o.matrix_world = M
        if bev: b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = 2; b.limit_method = 'ANGLE'
        return o


# ------------------------------------------------------------------ готовые модели
LIB = {}
def lib(n):
    if n in LIB: return LIB[n]
    f = os.path.join(INB, 'abo', n, n + '.glb') if n.startswith('abo_') else os.path.join(INB, 'polyhaven_1k', n, n + '.gltf'); b, bi = set(bpy.data.objects), set(bpy.data.images)
    bpy.ops.import_scene.gltf(filepath=f); new = [o for o in bpy.data.objects if o not in b]; bpy.context.view_layer.update(); res = []
    for im in set(bpy.data.images) - bi:
        if max(im.size) > TEX: im.scale(max(1, im.size[0] * TEX // max(im.size)), max(1, im.size[1] * TEX // max(im.size))); im.pack()
    for o in new:
        if o.type == 'MESH': me = o.data.copy(); me.transform(o.matrix_world); me.name = 'sh_' + o.data.name; res.append((o.name, me))
    for o in new: bpy.data.objects.remove(o)
    LIB[n] = res; return res


def box_of(ms):
    P = np.concatenate([np.array([v.co[:] for v in me.vertices]) for _, me in ms]); return P.min(0), P.max(0)


def put(n, x, y, z=F0, yaw=0.0, s=1.0, only=None, origin=False, top=False):
    """Модель в точку: середина габаритов в (x, y), низ на z; only — части по имени; top — z это точка подвеса."""
    ms = [q for q in lib(n) if not only or any(q[0].endswith(t) or t in q[0] for t in only)]; assert ms, (n, only, [q[0] for q in lib(n)]); lo, hi = box_of(ms); c = Vector((0, 0, 0)) if origin else Vector((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -(hi[2] if top else lo[2])))
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Scale(s, 4) @ Matrix.Translation(c)
    for q, me in ms: o = bpy.data.objects.new('Sh_' + n, me); CO.objects.link(o); o.matrix_world = M


def area(n, x, y, z, w, d, e, col=(1, .80, .58)):
    l = bpy.data.lights.new('Sho_' + n, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = w, d; l.energy = e * float(a.get('lk', 1)); l.color = col; o = bpy.data.objects.new(l.name, l); CO.objects.link(o); o.location = (x, y, z); o.visible_camera = False; o.visible_glossy = False


def bulb(x, y, z, r=.045):
    m = Mesh('Bulb'); m.sm = True; m.lathe(x, y, z, [(r * math.sin(t * math.pi / 8), -r * math.cos(t * math.pi / 8)) for t in range(1, 8)], 'bulb', 12); m.put(bev=0)


def text(s_, x, y, z, size, m='sign', ext=.02, sp=1.25, M=None):
    cu = bpy.data.curves.new('shtxt', 'FONT'); cu.body = s_; cu.size = size; cu.extrude = ext; cu.align_x = 'CENTER'; cu.space_character = sp; f = r'C:\Windows\Fonts\georgia.ttf'
    if os.path.exists(f): cu.font = bpy.data.fonts.load(f, check_existing=True)
    cu.materials.append(MT[m]); o = bpy.data.objects.new('ShSign', cu); o.location = (x, y, z); o.rotation_euler = (math.pi / 2, 0, 0); CO.objects.link(o)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); q = bpy.data.objects.new('ShSign', me); q.matrix_world = M or Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.pi / 2, 4, 'X'); CO.objects.link(q); bpy.data.objects.remove(o)


# ------------------------------------------------------------------ убираем старые внутренности, ставим двери
OLD = {'in0', 'in1', 'in2', 'in3', 'in_wood', 'in_curt', 'in_curt2', 'in_lamp', 'shop_led'}
def strip(me):
    import bmesh; q = me.copy(); q.name = me.name + '_s'; b = bmesh.new(); b.from_mesh(q); bad = {i for i, m in enumerate(q.materials) if m and m.name.split('.')[0] in OLD}; bmesh.ops.delete(b, geom=[f for f in b.faces if f.material_index in bad], context='FACES'); b.to_mesh(q); b.free(); return q


def swing(me, dg=82):
    """Створки двери распахнуты внутрь: в магазин можно зайти."""
    import bmesh; b = bmesh.new(); b.from_mesh(me); b.verts.ensure_lookup_table(); seen, n = set(), 0
    for v in b.verts:
        if v.index in seen: continue
        st, isl = [v], []; seen.add(v.index)
        while st:
            q = st.pop(); isl.append(q)
            for e in q.link_edges:
                w = e.other_vert(q)
                if w.index not in seen: seen.add(w.index); st.append(w)
        X, Y, Z = ([q.co[i] for q in isl] for i in range(3))
        if min(X) > .68 and max(X) < 2.62 and max(Z) < 2.63 and max(X) - min(X) < 1 and min(Y) > -.1:
            lf = (min(X) + max(X)) / 2 < 1.65; hx = .72 if lf else 2.58; M = Matrix.Translation((hx, .14, 0)) @ Matrix.Rotation(math.radians(dg if lf else -dg), 4, 'Z') @ Matrix.Translation((-hx, -.14, 0)); n += 1
            for q in isl: q.co = M @ q.co
    b.to_mesh(me); b.free(); print('створки: частей', n)


ST = {n: strip(bpy.data.meshes[n]) for n in ('shop00', 'shop10', 'shop11', 'shopcorner')}; swing(ST['shop11']); side, ngs = [], []
for o in list(bpy.data.objects):
    if o.type != 'MESH': continue
    n = o.data.name; w = o.matrix_world.translation; rz = round(math.degrees(o.rotation_euler.z))
    if n in ('shop00', 'shop10', 'shop11'):
        if abs(w.y - 6.4) < .1 and rz == 0:
            i = round((w.x + 11.55) / 3.3); o.data = ST['shop11' if i in (0, 2, 3, 4, 6) else 'shop10']; print('витрина', i, 'дверь' if i in (0, 2, 3, 4, 6) else 'стекло')
        else: o.data = ST[n]; corner = abs(abs(w.x) - 14.15) < .1 and ((rz == 90 and abs(w.y - 9) < .1) or (rz == -90 and abs(w.y - 12.3) < .1)); corner or side.append(o.matrix_world.copy())
    elif n == 'shopcorner':
        if w.y < 12: o.data = ST[n]
    elif n.startswith('ng') and n[2] in 'abcd' and abs(w.x) < 75 and -24 < w.y < 40:
        if n not in ST:
            ST[n] = strip(o.data)
        o.data = ST[n]; ngs.append(o.matrix_world.copy())
for o in list(bpy.data.objects):
    if o.type == 'LIGHT' and o.name.startswith('Shop'): bpy.data.objects.remove(o)
print('соседних витрин', len(ngs), 'боковых', len(side))

# ------------------------------------------------------------------ коробки помещений
arc = lambda cx, sx: [(cx + sx * 2.4 * math.cos(t), 9 - 2.4 * math.sin(t)) for t in np.linspace(0, math.pi / 2, 14)]
UN = dict(gul=(XL, -8.25), qahva=(-8.25, -1.65), lobby=(-1.65, 1.65), kitob=(1.65, 4.95), mebel=(4.95, XR))
SURF = dict(gul=('granite', 'sand', 'green', 'white'), qahva=('parquet', 'stucco', 'tiles', 'white'), lobby=('granite', 'stucco', 'viola', 'white'), kitob=('parquet', 'green', 'green', 'white'), mebel=('oak', 'stucco', 'sand', 'white'))   # пол, бока, зад, потолок
for u, (x0, x1) in UN.items():
    P = [(x0, YF), (x1, YF)] if u not in ('gul', 'mebel') else arc(-11.55, -1) + [(x1, 6.6)] if u == 'gul' else [(x0, 6.6)] + arc(11.55, 1)[::-1]
    P = P + [(x1, YB), (x0, YB)]; fl, si, bk, ce = SURF[u]; m = Mesh('Sh_room_' + u); m.poly([(x, y, F0) for x, y in P], fl); m.poly([(x, y, H) for x, y in P], ce); m.box(x0, x1, YB, YB + .1, F0, H, bk)
    if x0 > XL: m.box(x0, x0 + .06, 6.70, YB, F0, H, si)
    if x1 < XR: m.box(x1 - .06, x1, 6.70, YB, F0, H, si)
    m.box(x0, x1, YB - .02, YB, F0, F0 + .12, 'graph'); [m.box(x0 + .8 + i * 1.6, x0 + .8 + i * 1.6 + .07, 7.3, YB - .6, H - .05, H - .02, 'black') for i in range(int((x1 - x0) / 1.6))]   # плинтус, шинопроводы
    for i in range(int((x1 - x0) / 1.6)):
        for j in range(4): X, Y = x0 + .835 + i * 1.6, 7.7 + j * 1.15; m.lathe(X, Y, H - .24, [(.04, 0), (.045, .02), (.045, .17), (.01, .19)], 'black', 12); m.lathe(X, Y, H - .243, [(.034, 0), (.034, .002)], 'bulb', 12)
    m.put(bev=0); area(u, (x0 + x1) / 2, 9.3, H - .3, (x1 - x0) * .8, 4.2, 42 * (x1 - x0)); area(u + '_f', (x0 + x1) / 2, 7.3, H - .3, (x1 - x0) * .8, .5, 14 * (x1 - x0))


def shelf(m, x0, x1, y0, y1, zs, wood='oak', sides=True, t=.03, back=None):
    for z in zs: m.box(x0, x1, y0, y1, z, z + t, wood)
    if sides: m.box(x0, x0 + t, y0, y1, F0, zs[-1] + t, wood); m.box(x1 - t, x1, y0, y1, F0, zs[-1] + t, wood)
    if back: m.box(x0, x1, y1 - .01, y1, F0, zs[-1] + t, back)


# ------------------------------------------------------------------ кофейня
m = Mesh('Sh_bar'); cx0, cx1, cy = -7.6, -3.4, 10.1
m.box(cx0, cx1, cy + .03, cy + .65, F0, 1.06, 'walnut'); [m.box(cx0 + i * .06, cx0 + i * .06 + .038, cy, cy + .03, .14, 1.02, 'walnut') for i in range(int((cx1 - cx0) / .06))]; m.box(cx0 - .04, cx1 + .04, cy - .05, cy + .7, 1.06, 1.10, 'calacatta'); m.box(cx0, cx1, cy + .02, cy + .05, F0, .13, 'black')
m.box(cx0, cx1 + .9, YB - .55, YB, F0, .9, 'walnut'); m.box(cx0, cx1 + .9, YB - .57, YB, .9, .94, 'calacatta')
shelf(m, cx0 + .2, cx1 + .6, YB - .28, YB - .02, [1.75, 2.2], 'oak', False, .035)
for x in np.arange(cx0 + .4, cx1 + .6, .9): m.box(x, x + .02, YB - .27, YB - .02, 1.70, 1.75, 'brass'); m.box(x, x + .02, YB - .27, YB - .02, 2.15, 2.2, 'brass')
m.box(cx0 + .2, cx1 + .6, YB - .05, YB - .03, 1.72, 1.74, 'led'); m.box(cx0 + .2, cx1 + .6, YB - .05, YB - .03, 2.17, 2.19, 'led')
X = -4.9                                                             # кофемашина
m.box(X - .42, X + .42, cy + .16, cy + .62, 1.16, 1.5, 'steel'); m.box(X - .45, X + .45, cy + .12, cy + .64, 1.5, 1.53, 'steel'); m.box(X - .4, X + .4, cy + .1, cy + .17, 1.18, 1.27, 'black'); m.box(X - .44, X - .4, cy + .15, cy + .63, 1.1, 1.52, 'walnut'); m.box(X + .4, X + .44, cy + .15, cy + .63, 1.1, 1.52, 'walnut'); [m.lathe(X + d, cy + .1 + .54, 1.28, [(.035, 0), (.04, .02), (.04, .07)], 'black', 12) for d in (-.2, .2)]
m.box(X + .62, X + .8, cy + .25, cy + .5, 1.10, 1.42, 'black'); m.lathe(X + .71, cy + .37, 1.42, [(.05, 0), (.09, .16), (.09, .2)], 'steel', 14)
for i in range(16): m.lathe(X - .36 + (i % 8) * .1, cy + .28 + (i // 8) * .13, 1.53, [(.026, 0), (.036, .03), (.04, .065)], 'white', 12)
gx0, gx1 = -7.45, -5.75                                              # витрина с выпечкой
for z in (1.30, 1.5): m.box(gx0 + .02, gx1 - .02, cy + .1, cy + .55, z, z + .012, 'steel')
for x in (gx0, gx1 - .02): m.box(x, x + .02, cy + .06, cy + .08, 1.1, 1.7, 'brass'); m.box(x, x + .02, cy + .56, cy + .58, 1.1, 1.7, 'brass')
m.box(gx0, gx1, cy + .05, cy + .59, 1.7, 1.72, 'brass'); m.box(gx0 + .05, gx1 - .05, cy + .1, cy + .12, 1.68, 1.695, 'led')
m.box(-5.72, -5.5, cy + .2, cy + .45, 1.10, 1.13, 'black'); m.box(-5.71, -5.51, cy + .28, cy + .30, 1.13, 1.33, 'black')   # касса-планшет
for z0, n in ((2.235, 26), (1.785, 24), (.94, 0)):                   # чашки, банки с зерном и чаем
    x = cx0 + .32
    for i in range(n):
        q = RN.random(); w_ = .055 if q < .55 else .075
        if q < .55: [m.lathe(x, YB - .15, z0 + j * .075, [(.028, 0), (.042, .035), (.046, .072)], RN.choice(('white', 'cream', 'green')), 14) for j in range(RN.choice((1, 2, 3)))]
        elif q < .85: hh = RN.uniform(.14, .24); m.lathe(x, YB - .15, z0, [(.058, 0), (.06, .01), (.06, hh)], RN.choice(('kraft', 'soil', 'cream')), 16); m.lathe(x, YB - .15, z0 + hh, [(.062, 0), (.062, .02)], 'black', 16)
        else: m.box(x - .05, x + .05, YB - .2, YB - .1, z0, z0 + .22, RN.choice(('kraft', 'black')))
        x += w_ * 2 + RN.uniform(.02, .06)
        if x > cx1 + .5: break
m.box(-7.9, -7.0, 11.2, 11.2, 0, 0, 'black'); m.box(-2.55, -1.75, 9.4, 9.42, 0, 0, 'black')
for i, x in enumerate((-6.9, -5.5, -4.1)):                           # меню над баром
    m.box(x - .55, x + .55, cy + .9, cy + .93, 2.75, 3.55, 'black'); [m.box(x - .45, x - .45 + RN.uniform(.35, .6), cy + .885, cy + .9, 3.38 - j * .09, 3.40 - j * .09, 'paper') for j in range(7)]; [m.box(x + .3, x + .45, cy + .885, cy + .9, 3.38 - j * .09, 3.40 - j * .09, 'paper') for j in range(7)]; [m.box(x + d - .005, x + d + .005, cy + .91, cy + .92, 3.55, H, 'black') for d in (-.4, .4)]
m.box(-8.15, -5.05, 6.98, 7.32, 1.02, 1.06, 'oak'); [m.box(x, x + .04, 7.0, 7.3, F0, 1.02, 'black') for x in (-8.1, -6.6, -5.12)]   # стойка у окна
m.put()
g = Mesh('Sh_case'); g.box(gx0, gx1, cy + .06, cy + .064, 1.12, 1.7, GL); g.box(gx0, gx0 + .004, cy + .06, cy + .58, 1.12, 1.7, GL); g.box(gx1 - .004, gx1, cy + .06, cy + .58, 1.12, 1.7, GL); g.put(bev=0)
for i in range(3): put('carrot_cake' if i % 2 else 'strawberry_chocolate_cake', gx0 + .25 + i * .3, cy + .32, 1.11, i * 50)
for z in (1.313, 1.513): [put('croissant', gx0 + .16 + i * .17, cy + .2 + j * .15, z, RN.uniform(60, 120), .85) for i in range(9) for j in range(2) if RN.random() < .85]
[put('croissant', gx0 + 1.05 + i * .14, cy + .25 + j * .14, 1.11, 90, .8) for i in range(4) for j in range(2)]
[put('bar_chair_round_01', x, 7.62, F0, RN.uniform(-20, 20)) for x in (-7.7, -6.95, -6.2, -5.5)]
for x, y, t in ((-7.35, 8.75, 0), (-2.55, 9.25, 40), (-5.55, 8.95, 20)):
    put('abo_table_round_dining', x, y, F0, 0, .72); [put('abo_chair_rattan', x + .62 * math.cos(math.radians(t + q)), y + .62 * math.sin(math.radians(t + q)), F0, t + q - 90, .95) for q in (0, 180)]; put('tea_set_01', x + .05, y, F0 + .545, t, .9, only=('cup_small_01', 'plate_small'))if False else None
    c = Mesh('Sh_cup'); c.sm = True; zt = F0 + box_of(lib('abo_table_round_dining'))[1][2] * .72 - box_of(lib('abo_table_round_dining'))[0][2] * .72; [(c.lathe(x + d, y + e, zt, [(.03, 0), (.07, .012), (.072, .016)], 'white', 18), c.lathe(x + d, y + e, zt + .014, [(.026, 0), (.04, .035), (.043, .06)], 'white', 18)) for d, e in ((.17, .06), (-.16, -.08))]; c.lathe(x, y + .02, zt, [(.03, 0), (.035, .08), (.02, .13)], 'green', 14); c.put(bev=0)
for x in (-7.0, -6.0, -5.0, -4.0): put('modern_ceiling_lamp_01', x, cy + .2, H, 0, 1.0, top=True); bulb(x, cy + .2, H - .82, .05)
for x, y in ((-7.35, 8.75), (-5.55, 8.95), (-2.55, 9.25)): put('modern_ceiling_lamp_01', x, y, H, 0, 1.25, top=True); bulb(x, y, H - 1.03, .05)
put('potted_plant_01', -2.1, 11.6, F0, 30, 1.25); put('potted_plant_02', -7.95, 9.7, F0, 200, .9); [put('potted_plant_04', x, YB - .15, z, RN.uniform(0, 360), .75) for x, z in ((-3.2, 1.785), (-5.2, 2.235))]
put('standing_chalkboard_01', -5.05, 5.5, 0, 188, .8)
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); ray = lambda x, z: sc.ray_cast(dg, Vector((x, 4.6, z)), Vector((0, 1, 0)), distance=1.6)[1]
A_, B_, C_ = ray(-5.2, .5), ray(-4.9, .5), ray(-5.05, .95); ux = (B_ - A_).normalized(); nz = ux.cross(C_ - A_).normalized(); uy = nz.cross(ux); mid = (A_ + B_) / 2 + uy * .32; print('доска', [round(v, 2) for v in mid], [round(v, 2) for v in nz])
mat('chalk', '#E9E6DF', .95); BM = lambda dx, dy: Matrix.Translation(mid + ux * dx + uy * dy + nz * .004) @ Matrix(((ux.x, uy.x, nz.x), (ux.y, uy.y, nz.y), (ux.z, uy.z, nz.z))).to_4x4()
text('QAHVA', 0, 0, 0, .115, 'chalk', .0005, 1.15, BM(0, .17))
for i, q in enumerate(('espresso   18 000', 'cappuccino   26 000', 'latte   28 000', 'kruassan   22 000')): text(q, 0, 0, 0, .05, 'chalk', .0005, 1.0, BM(0, .06 - i * .085))
for i, (y, z, n) in enumerate(((7.75, 1.75, '01'), (8.6, 1.62, '02'), (9.35, 1.8, '01'))): put('hanging_picture_frame_' + n, -8.165, y, z, 90, 1.0)

# ------------------------------------------------------------------ цветочный
def rose():
    V, F = [], []
    for r, n, z, tilt, sz in ((.006, 4, .036, 1.35, .024), (.013, 5, .028, 1.1, .03), (.021, 6, .016, .75, .034)):
        for i in range(n):
            t = i * 2 * math.pi / n + r * 90; c, s_ = math.cos(t), math.sin(t); k = len(V)
            for u, h in ((-1, 0), (1, 0), (1.15, .6), (.5, 1), (-.5, 1), (-1.15, .6)):
                d = r + h * sz * math.cos(tilt); V.append((c * d - s_ * u * sz * .42, s_ * d + c * u * sz * .42, z + h * sz * math.sin(tilt) - .015))
            F.append([k + j for j in range(6)])
    return V, F
RV, RF = rose(); LV, LF = [(0, 0, 0), (.02, .04, .008), (0, .1, .0), (-.02, .04, .008)], [[0, 1, 2, 3]]
def bunch(m, x, y, z, col, n=22, r=.13, h=.34, s=1.25):
    for i in range(n):
        t, q = i * 2.4, math.sqrt((i + .5) / n); X, Y, Z = x + math.cos(t) * q * r, y + math.sin(t) * q * r, z + h + (1 - q * q) * .07 + RN.uniform(-.015, .015); T = Matrix.Translation((X, Y, Z)) @ Matrix.Rotation(q * .75, 4, Vector((-math.sin(t), math.cos(t), 0)))
        m.add(RV, RF, RN.choice(col), T @ Matrix.Rotation(RN.uniform(0, 6), 4, 'Z') @ Matrix.Scale(s * RN.uniform(.85, 1.15), 4)); bx, by = x + (X - x) * .3, y + (Y - y) * .3
        m.poly([(bx - .002, by, z), (bx + .002, by, z), (X + .002, Y, Z), (X - .002, Y, Z)], 'stem')
        for _ in range(2): m.add(LV, LF, 'green_l', Matrix.Translation((X * .8 + bx * .2, Y * .8 + by * .2, Z - RN.uniform(.03, .1))) @ Matrix.Rotation(RN.uniform(0, 6.3), 4, 'Z') @ Matrix.Rotation(RN.uniform(.1, .9), 4, 'X') @ Matrix.Scale(RN.uniform(.8, 1.4), 4))
m, fl = Mesh('Sh_gul'), Mesh('Sh_flowers')
for i in range(3):                                                   # лесенка с вёдрами вдоль дуги окна
    m.box(-11.2, -9.0, 9.0 + i * .34, 9.36 + i * .34, F0, .3 + i * .3, 'oak')
rows = [(-11.0 + j * .37, 9.17 + i * .34, .3 + i * .3) for i in range(3) for j in range(6)] + [(-11.55 + 1.75 * math.cos(t), 9 + 1.75 * math.sin(t), F0) for t in np.radians(np.arange(188, 268, 13))] + [(-11.55 + 1.35 * math.cos(t), 9 + 1.35 * math.sin(t), F0 + .32) for t in np.radians(np.arange(192, 268, 17))]
for k, (x, y, z) in enumerate(rows):
    if z == F0 + .32: m.lathe(x, y, F0, [(.17, 0), (.17, .31), (.16, .32)], 'oak', 20)
    c = RN.randrange(8); hh = RN.uniform(.24, .32); m.lathe(x, y, z, [(.095, 0), (.125, hh), (.13, hh + .005), (.115, hh - .01)], RN.choice(('bucket', 'bucket', 'terr', 'cream', 'black')), 20); bunch(fl, x, y, z + hh * .55, [ROSE[c]] if k % 3 else [ROSE[c], ROSE[(c + 2) % 8], ROSE[2]], RN.randrange(20, 30), .15, .34, 1.45)
m.box(-13.7, -12.1, 10.7, 11.25, F0, .98, 'oak'); m.box(-13.75, -12.05, 10.65, 11.3, .98, 1.02, 'calacatta'); shelf(m, -13.8, -8.5, YB - .36, YB - .02, [.45, 1.0, 1.55, 2.1, 2.65], 'oak', True, .035)
[m.box(x, x + .03, YB - .36, YB - .02, F0, 2.68, 'oak') for x in (-12.1, -10.3)]; [m.lathe(-13.4 + i * .16, 11.0, 1.02, [(.05, 0), (.05, .32)], ('kraft', 'white', 'fl0')[i % 3], 14) for i in range(4)]; [m.box(-13.75, -8.55, YB - .06, YB - .05, z - .012, z, 'led') for z in (1.0, 1.55, 2.1, 2.65)]
m.put(); fl.put(bev=0)
for z in (.485, 1.035, 1.585, 2.135):
    x = -13.6
    while x < -8.7:
        q = RN.choice(('potted_plant_04', 'potted_plant_04', 'ceramic_vase_01', 'ceramic_vase_02', 'ceramic_vase_04', 'planter_pot_clay', 'antique_ceramic_vase_01', 'brass_vase_02', 'abo_vases_stoneware')); lo, hi = box_of(lib(q)); s_ = min(1.25, .46 / (hi[2] - lo[2])); put(q, x, YB - .19, z, RN.uniform(0, 360), s_); x += (hi[0] - lo[0]) * s_ / 2 + RN.uniform(.16, .34)
put('potted_plant_01', -13.35, 9.9, F0, 0, 1.3); put('potted_plant_02', -8.62, 8.35, F0, 40, 1.0); put('potted_plant_01', -8.75, 10.8, F0, 140, 1.1); put('watering_can_metal_01', -12.35, 11.0, 1.02, 30)
for x, y in ((-12.2, 8.6), (-10.9, 8.2), (-9.6, 8.2)): put('hanging_industrial_lamp', x, y, H, 0, 1.0, top=True); bulb(x, y, H - 1.27, .06)
for i, x in enumerate((-13.2, -12.0, -10.0, -8.9)):                  # папоротники под потолком
    y = 9.9 + (i % 2) * .4; m = Mesh('Sh_hang'); m.sm = True; m.lathe(x, y, 2.95, [(.06, 0), (.13, .06), (.15, .18)], 'cream', 20); [m.box(x + .13 * math.cos(t) - .003, x + .13 * math.cos(t) + .003, y + .13 * math.sin(t) - .003, y + .13 * math.sin(t) + .003, 3.12, H, 'black') for t in (0, 2.1, 4.2)]; m.put(bev=0); put('fern_02', x, y, 3.06, RN.uniform(0, 360), .85, only=(('fern_02_a', 'fern_02_b')[i % 2],))

# ------------------------------------------------------------------ лобби
m = Mesh('Sh_lobby'); m.box(-1.2, .5, 10.3, 10.95, F0, 1.08, 'walnut'); m.box(-1.24, .54, 10.24, 11.0, 1.08, 1.13, 'calacatta'); m.box(-1.2, .5, 10.28, 10.3, .1, .13, 'led'); [m.box(-1.2 + i * .07, -1.16 + i * .07, 10.27, 10.3, .14, 1.06, 'walnut') for i in range(25)]
[m.box(s_ * 1.58 - .02, s_ * 1.58 + .02, 7.2 + i * .09, 7.25 + i * .09, F0, H, 'walnut') for i in range(52) for s_ in (-1, 1)]; m.box(-1.5, 1.5, YB - .06, YB - .04, H - .12, H - .1, 'led'); m.put()
text('KALIT', 0, YB - .05, 2.55, .42, 'brass', .02); put('potted_plant_01', 1.15, 11.5, F0, 60, 1.35); put('abo_vase_geo', .3, 10.6, 1.13, 0, 1.1); put('abo_pendant_eclipse', 0, 8.8, H, 0, 1.2, top=True); bulb(0, 8.8, H - .95, .06); put('abo_rug_wool', 0, 8.6, F0, 90, .8); put('abo_armchair_rione', -1.02, 9.0, F0, 60, .9); put('abo_armchair_rione', 1.02, 8.3, F0, -60, .9)
b = Mesh('Sh_bq'); bunch(b, .3, 10.6, 1.35, [ROSE[2], ROSE[0]], 26, .16, .22, 1.4); b.put(bev=0)

# ------------------------------------------------------------------ книжный
def books(m, x0, x1, y0, z, hmax, axis=0, dep=.17, fill=1.0):
    """Ряд книг: axis 0 — вдоль x корешком к улице, 1/-1 — вдоль y у боковой стены."""
    x = x0; run = RN.randrange(12)
    while x < x1 - .03:
        w_ = RN.uniform(.014, .046); hh = min(hmax - .02, RN.uniform(.19, .29)); d = dep * RN.uniform(.8, 1.0)
        if RN.random() > fill: x += RN.uniform(.05, .2); continue
        c = BOOK[run] if RN.random() < .35 else RN.choice(BOOK); run = RN.randrange(12) if RN.random() < .12 else run
        if RN.random() < .06: k = RN.randrange(3, 7); [m.box(*((x, x + .22, y0, y0 + d) if axis == 0 else (y0, y0 + d, x, x + .22) if axis > 0 else (y0 - d, y0, x, x + .22)), z + j * .032, z + j * .032 + .03, RN.choice(BOOK)) for j in range(k)]; x += .24; continue
        m.box(*((x, x + w_, y0, y0 + d) if axis == 0 else (y0, y0 + d, x, x + w_) if axis > 0 else (y0 - d, y0, x, x + w_)), z, z + hh, c); x += w_ + .0012
x0, x1 = UN['kitob']; m, bk = Mesh('Sh_kitob'), Mesh('Sh_books'); ZS = [.12 + i * .36 for i in range(10)]
shelf(m, x0 + .1, x1 - .1, YB - .3, YB - .02, ZS, 'walnut', True, .028, 'walnut'); [m.box(x, x + .028, YB - .3, YB - .02, F0, ZS[-1], 'walnut') for x in (x0 + 1.1, x0 + 2.15)]; [books(bk, p, q, YB - .27, z + .028, .33, 0, .17, .94) for z in ZS[:-1] for p, q in ((x0 + .14, x0 + 1.09), (x0 + 1.14, x0 + 2.14), (x0 + 2.19, x1 - .14))]
for s_, X in ((1, x0 + .07), (-1, x1 - .07)):
    p, q = sorted((X, X + s_ * .28)); [m.box(p, q, 7.7, YB - .32, z, z + .028, 'walnut') for z in ZS]; [m.box(p, q, y, y + .028, F0, ZS[-1] + .028, 'walnut') for y in np.linspace(7.7, YB - .35, 5)]
    for z in ZS[:-1]: [books(bk, y + .035, y + (YB - .35 - 7.7) / 4 - .01, X + s_ * .02, z + .028, .33, s_, .19, .95) for y in np.linspace(7.7, YB - .35, 5)[:-1]]
    m.box(p, q, 7.7, YB - .32, ZS[-1] + .06, ZS[-1] + .075, 'led')
tx, ty = (x0 + x1) / 2, 9.2; m.box(tx - .5, tx + .5, ty - .8, ty + .8, .74, .78, 'oak'); [m.box(tx + p * .44 - .03, tx + p * .44 + .03, ty + q * .72 - .03, ty + q * .72 + .03, F0, .74, 'oak') for p in (-1, 1) for q in (-1, 1)]
for i in range(4):
    for j in range(6):
        X, Y, n = tx - .37 + i * .245, ty - .64 + j * .255, RN.randrange(1, 7); c = RN.choice(BOOK); [bk.box(X - .08, X + .08, Y - .11, Y + .11, .78 + q * .027, .78 + q * .027 + .025, c, None) for q in range(n)]
for s_ in (0, 1):                                                    # книги в окне, обложкой к улице
    X0 = x0 + .33 if not s_ else x1 - .33
    m.box(X0 - .24, X0 + .24, 6.95, 7.35, F0, .7, 'oak')
    for i in range(2): T = Matrix.Translation((X0 - .11 + i * .22, 7.12 + (i % 2) * .08, .7)) @ Matrix.Rotation(-.22, 4, 'X'); bk.box(-.085, .085, 0, .025, 0, .25, RN.choice(BOOK), T); bk.box(-.06, .06, -.002, 0, .15, .19, 'paper', T)
m.put(); bk.put(bev=0); put('abo_armchair_coen', tx + .5, 11.0, F0, 200, .9); put('abo_floorlamp_wood', tx + 1.05, 11.35, F0, 0); bulb(tx + 1.05, 11.35, F0 + 1.42, .05); [(put('modern_ceiling_lamp_01', tx, y, H, 0, 1.2, top=True), bulb(tx, y, H - .99, .05)) for y in (8.6, 9.8)]; put('desk_lamp_arm_01', tx - .35, ty + .6, .78, 120, .7)

# ------------------------------------------------------------------ мебельный салон
put('abo_rug_trellis', 7.4, 8.9, F0, 0, 1.0); put('abo_sofa_revolve', 7.4, 9.75, F0, 0); put('abo_coffee_birch', 7.35, 8.65, F0, 0, .95); put('abo_armchair_coen', 6.0, 8.55, F0, 75); put('abo_armchair_coen', 8.95, 8.35, F0, -115); put('abo_floorlamp_linen', 6.1, 9.85, F0, 200); bulb(6.1, 9.85, F0 + 1.45, .05)
put('abo_pillow_leather', 6.75, 9.72, F0 + .47, 8, .85); put('abo_pillow_texture', 8.05, 9.75, F0 + .47, 0, .9) if False else None; put('abo_vases_totem', 7.25, 8.7, F0 + .385, 20, .8)
put('abo_rug_wool', 11.7, 8.95, F0, 20, 1.0); put('abo_table_dining_rect', 11.7, 8.9, F0, 20); zt = F0 + box_of(lib('abo_table_dining_rect'))[1][2] - box_of(lib('abo_table_dining_rect'))[0][2]
R20 = lambda u, v: (11.7 + u * math.cos(math.radians(20)) - v * math.sin(math.radians(20)), 8.9 + u * math.sin(math.radians(20)) + v * math.cos(math.radians(20)))
for u, v, y in ((-.45, .72, 20), (.45, .72, 20), (-.45, -.72, 200), (.45, -.72, 200)): put('abo_chair_clarice', *R20(u, v), F0, y)
put('abo_vase_geo', *R20(-.1, .05), zt, 0, 1.0); b = Mesh('Sh_bq2'); bunch(b, *R20(-.1, .05), zt + .16, [ROSE[2], ROSE[3], ROSE[0]], 28, .17, .22, 1.4); b.put(bev=0); put('abo_pendant_eclipse', 11.7, 8.9, H, 0, 1.45, top=True); [bulb(11.7 + dx, 8.9 + dy, H - dz, .05) for dx, dy, dz in ((0, .1, 1.45), (.15, -.1, 1.2))]
put('abo_media_walnut', 7.4, YB - .28, F0, 0, 1.25); put('abo_vases_stoneware', 7.0, YB - .28, F0 + .64, 0, .8); put('abo_tablelamp_globe', 7.95, YB - .28, F0 + .64, 0); put('abo_art_waves', 7.4, YB - .05, 1.45, 0, 1.3); put('abo_art_sand', 10.2, YB - .05, 1.4, 0, 1.3); put('abo_dresser_oak', 10.2, YB - .32, F0, 0); put('ceramic_vase_01', 9.9, YB - .3, F0 + .95, 0, 1.0) if False else None
put('abo_sofa_chaise_beige', 12.3, 11.35, F0, 0, .95); put('abo_floorlamp_wood', 13.6, 10.3, F0, 0); bulb(13.6, 10.3, F0 + 1.42, .05); put('potted_plant_01', 5.4, 11.6, F0, 0, 1.4); put('pachira_aquatica_01', 9.25, 10.6, F0, 0, 1.0, only=('_a', '_01_a')); put('abo_pouf_round', 7.0, 7.4, F0, 0)

# ------------------------------------------------------------------ люди (сканы xoio: в сеть уходят только снимки)
PX = os.path.join(INB, 'people_xoio', 'x'); b4 = set(bpy.data.objects); bpy.ops.wm.obj_import(filepath=os.path.join(PX, 'xoio_People_Collection_OBJ.obj'), use_split_groups=True, use_split_objects=True); new = [o for o in bpy.data.objects if o not in b4]; bpy.context.view_layer.update()
for n, pic, x, y, rot in (('P_Peter_Waiter_001', 'Peter_Waiter', -5.75, 10.98, 0), ('P_Daniel_001', 'Daniel_Sitzend_Diffuse', -6.76, 8.75, -90), ('P_Miguel_001', 'Miguel_Sitting_Diffuse', -2.08, 9.64, -50), ('P_Miguel_001.001', 'Miguel_Scarf_Diffuse', -10.55, 8.35, 165), ('P_Peter_Thinking_001', 'Peter_Thinking_Diffuse', 10.25, 10.75, -35)):
    q = [o for o in new if o.name == n]
    if not q: print('НЕТ', n, [o.name for o in new][:40]); continue
    me = q[0].data.copy(); me.transform(q[0].matrix_world); lo, hi = box_of([(n, me)]); me.transform(Matrix.Scale(.01, 4) @ Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); m = mat('scan_' + n, '#888888', .72); p_ = m.node_tree.nodes['Principled BSDF']; t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(PX, '01_maps', pic + '.jpg'), check_existing=True); m.node_tree.links.new(t.outputs[0], p_.inputs['Base Color']); p_.inputs['Specular IOR Level'].default_value = .25; me.materials.clear(); me.materials.append(m)
    o = bpy.data.objects.new('HumShop_' + n, me); CO.objects.link(o); o.matrix_world = Matrix.Translation((x, y, F0)) @ Matrix.Rotation(math.radians(rot), 4, 'Z')
for o in new: bpy.data.objects.remove(o)

# ------------------------------------------------------------------ вывески
for s_, x in (('GULLAR', -9.9), ('QAHVA', -4.95), ('KITOBLAR', 3.3), ('MEBEL', 8.25)): text(s_, x, 6.03, 4.585, .27, 'brass', .025, 1.3)
for u, x in (('GULLAR', -9.9), ('QAHVA', -3.3), ('KITOBLAR', 3.3), ('MEBEL', 9.9)):    # торцевые кронштейны-вывески у дверей
    m = Mesh('Sh_blade'); m.box(x + 1.47, x + 1.50, 5.55, 6.1, 3.02, 3.04, 'brass'); m.box(x + 1.465, x + 1.505, 5.52, 5.98, 2.5, 3.0, 'graph'); m.put(bev=.003); [text(u[0], 0, 0, 0, .3, 'sign', .004, 1, Matrix.Translation((x + 1.485 + q * .021, 5.75, 2.645)) @ Matrix.Rotation(q * math.pi / 2, 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'X')) for q in (-1, 1)]

# ------------------------------------------------------------------ витрины соседей: четыре готовых набора на пролёт 3,6 м
def filler(k, W, z1, d=4.6):
    m = Mesh('Sh_nb%d' % k); y = .42; wl = ('stucco', 'green', 'sand', 'graph')[k]
    m.poly([(0, y, F0), (0, y + d, F0), (0, y + d, z1), (0, y, z1)], wl); m.poly([(W, y, F0), (W, y + d, F0), (W, y + d, z1), (W, y, z1)], wl); m.box(0, W, y + d, y + d + .05, F0, z1, wl); m.poly([(0, .2, F0), (W, .2, F0), (W, y + d, F0), (0, y + d, F0)], 'oak'); m.poly([(0, .2, z1), (W, .2, z1), (W, y + d, z1), (0, y + d, z1)], 'white')
    for i in range(3): m.box(.5 + i * 1.1, 1.2 + i * 1.1, 1.3, 1.4, z1 - .08, z1 - .05, 'led'); m.box(.5 + i * 1.1, 1.2 + i * 1.1, 3.3, 3.4, z1 - .08, z1 - .05, 'led')
    if k == 0:                                                       # продукты
        for Y in (2.0, 3.4, y + d - .3):
            for i in range(5):
                z = .15 + i * .42; m.box(.35, W - .35, Y, Y + .35, z, z + .025, 'white'); x = .4
                while x < W - .5: w_ = RN.uniform(.07, .16); h_ = RN.uniform(.12, .3); c = RN.choice(BOOK + ROSE); [m.box(x + j * w_, x + j * w_ + w_ - .008, Y + .03, Y + .3, z + .025, z + .025 + h_, c) for j in range(RN.randrange(2, 5)) if x + j * w_ + w_ < W - .36]; x += w_ * 4 + .01
    elif k == 1:                                                     # одежда: штанги и манекены
        for Y in (1.9, y + d - .5):
            m.box(.4, W - .4, Y - .012, Y + .012, 1.62, 1.645, 'brass'); [m.box(x, x + .03, Y - .015, Y + .015, F0, 1.65, 'brass') for x in (.4, W - .43)]; x = .5
            while x < W - .5: w_ = RN.uniform(.03, .055); m.box(x, x + w_, Y - .24, Y + .24, 1.62 - RN.uniform(.65, 1.05), 1.56, RN.choice(CLOTH)); x += w_ + RN.uniform(.012, .05)
        for x in (.95, 2.6): c = RN.choice(CLOTH); m.lathe(x, .95, F0, [(.16, 0), (.16, .02), (.012, .025), (.012, .8)], 'brass', 14); m.lathe(x, .95, .8, [(.13, 0), (.17, .06), (.115, .32), (.17, .55), (.19, .62), (.06, .68), (.045, .75)], c, 18)
    elif k == 2:                                                     # кафе
        m.box(.4, W - .4, 3.7, 4.3, F0, 1.08, 'walnut'); m.box(.36, W - .36, 3.65, 4.35, 1.08, 1.12, 'calacatta'); [m.box(.5, W - .5, y + d - .28, y + d - .02, z, z + .03, 'oak') for z in (1.5, 1.95, 2.4)]
        for z in (1.53, 1.98, 2.43): [m.lathe(x, y + d - .15, z, [(.04, 0), (.045, .2), (.02, .28)], RN.choice(BOOK), 10) for x in np.arange(.6, W - .55, .13)]
        for x in (.95, 2.6):
            m.lathe(x, 1.7, F0, [(.2, 0), (.2, .02), (.03, .03), (.03, .7)], 'black', 16); m.lathe(x, 1.7, .75, [(.36, 0), (.36, .03)], 'oak', 24); m.lathe(x, 1.7, 2.2, [(.17, 0), (.12, .16), (.02, .2)], 'brass', 16); m.lathe(x, 1.7, 2.2, [(.05, 0), (.05, .03)], 'bulb', 10); m.box(x - .004, x + .004, 1.696, 1.704, 2.4, z1, 'black')
            for s_ in (-1, 1): X = x + s_ * .58; m.box(X - .2, X + .2, 1.5, 1.9, .43, .47, 'walnut'); m.box(X + s_ * .18, X + s_ * .2, 1.5, 1.9, .47, .85, 'walnut'); [m.box(X + p - .014, X + p + .014, 1.7 + q - .014, 1.7 + q + .014, F0, .43, 'black') for p in (-.17, .17) for q in (-.17, .17)]
    else:                                                            # салон: зеркала и свет
        for i in range(3): X = .75 + i * 1.05; m.box(X - .32, X + .32, y + d - .06, y + d - .01, .9, 2.5, 'steel'); m.box(X - .34, X - .32, y + d - .07, y + d - .01, .88, 2.52, 'led'); m.box(X + .32, X + .34, y + d - .07, y + d - .01, .88, 2.52, 'led'); m.box(X - .4, X + .4, y + d - .4, y + d, .8, .85, 'oak'); m.box(X - .27, X + .27, 3.2, 3.75, .42, .58, 'black'); m.box(X - .27, X + .27, 3.2, 3.3, .58, 1.0, 'black'); m.lathe(X, 3.5, F0, [(.24, 0), (.24, .03), (.04, .04), (.04, .4)], 'steel', 16)
        m.lathe(.5, .95, F0, [(.16, 0), (.19, .3)], 'cream', 16); [m.add(LV, LF, 'green_l', Matrix.Translation((.5, .95, .35 + RN.uniform(0, .7))) @ Matrix.Rotation(RN.uniform(0, 6.3), 4, 'Z') @ Matrix.Rotation(RN.uniform(.2, 1.2), 4, 'X') @ Matrix.Scale(RN.uniform(2.5, 4.5), 4)) for _ in range(70)]
    return m.data()


FN, FS = [filler(k, 3.6, 3.68) for k in range(4)], [filler(k, 3.3, H) for k in range(4)]
for L_, F_ in ((ngs, FN), (side, FS)):
    for i, M in enumerate(L_): o = bpy.data.objects.new('Sh_nb', F_[(i * 7 + i // 3) % 4]); CO.objects.link(o); o.matrix_world = M
bpy.ops.outliner.orphans_purge(do_recursive=True); print('объектов в магазинах', len(CO.objects), 'граней %.2f млн' % (sum(len(o.data.polygons) for o in CO.objects if o.type == 'MESH') / 1e6))
bpy.ops.wm.save_as_mainfile(filepath=a['out'], compress=True); print('МАГАЗИНЫ ГОТОВЫ')
