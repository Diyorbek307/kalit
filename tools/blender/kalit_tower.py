# -*- coding: utf-8 -*-
"""Дом Kalit и улица (Blender/Cycles). Дом собран из модулей-копий: в памяти один пролёт, на фасаде сотни.
План: x вдоль улицы, y вглубь участка (фасад смотрит на −y), z вверх. run.ps1 kalit_tower.py <лог> out=<файл.blend>"""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
R_ = lambda f: open(os.path.join(HERE, f), encoding='utf-8').read()
ap_ = R_('kalit_apartment.py')
exec(compile(ap_[:ap_.index('# --- оболочка, кухня')], 'ap1', 'exec'))
exec(compile(R_('kalit_mats.py'), 'mats', 'exec'))
import bmesh, random
RN = random.Random(7); rng = np.random.default_rng(7)
FAST = a.get('fast') == '1'

# ------------------------------------------------------------------ материалы улицы
def world_mat(name, path_d, tile, r=(.5, .8), nor=None, rough=None, mul=(1, 1, 1), sat=1.0, gamma=1.0, ns=.8, vary=.0, dirt=0.0):
    """Материал в мировых метрах (BOX): стыки модулей не видны; dirt — потёки и пыль сверху вниз."""
    g = N(name); p = g.add('ShaderNodeBsdfPrincipled'); ge, mp = g.add('ShaderNodeNewGeometry'), g.add('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / tile,) * 3; g.link(ge.outputs['Position'], mp.inputs[0]); uv = mp.outputs[0]
    c, hs = tint(g, pic(g, path_d, uv, box_=True, mx=2048), mul, sat, gamma)
    if vary or dirt:
        nz, mz = g.add('ShaderNodeTexNoise'), g.add('ShaderNodeMapping'); mz.inputs['Scale'].default_value = (1.1, 1.1, .16); g.link(ge.outputs['Position'], mz.inputs[0]); g.link(mz.outputs[0], nz.inputs['Vector']); nz.inputs['Detail'].default_value = 6
        k = mapr(g, nz.outputs[0], 1 - dirt - vary, 1 + vary)
        if vary:
            k = g.math('MULTIPLY', k, mapr(g, ge.outputs['Random Per Island'], 1 - vary, 1 + vary * .6))
        g.link(k, hs.inputs['Value'])
    g.link(c, p.inputs['Base Color'])
    if rough:
        g.link(mapr(g, pic(g, rough, uv, True, True, 2048), *r), p.inputs['Roughness'])
    else:
        p.inputs['Roughness'].default_value = sum(r) / 2
    bw, bp = g.add('ShaderNodeRGBToBW'), g.add('ShaderNodeBump'); g.link(c, bw.inputs[0]); g.link(bw.outputs[0], bp.inputs['Height']); bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = ns, .004
    g.link(bp.outputs[0], p.inputs['Normal']); g.link(p.outputs[0], g.out.inputs[0])
    return g.m


MAT['lime'] = world_mat('lime', V4('Travertine003'), 3.4, r=(.55, .85), rough=V4('Travertine003', 'rough'), mul=(1.13, 1.05, .92), sat=.42, gamma=.62, ns=.4, vary=.035, dirt=.07)
MAT['lime_dark'] = world_mat('lime_dark', V4('Travertine003'), 3.0, r=(.5, .8), rough=V4('Travertine003', 'rough'), mul=(.45, .41, .365), sat=.3, gamma=.8, ns=.4, vary=.05, dirt=.08)
MAT['anod'] = plain('anod', '#2A2522', .28, .46, 1.0, metal=.7); MAT['bronze'] = plain('bronze', '#5E4735', .25, .42, 1.0, metal=1); MAT['alu'] = plain('alu', '#8D8B87', .3, .45, 1.0, metal=1)
MAT['asphalt'] = world_mat('asphalt', s4('clean_asphalt', 'diff'), 3.2, r=(.55, .92), rough=s4('clean_asphalt', 'rough'), mul=(.62, .62, .64), ns=1.2, dirt=.22)
MAT['pave'] = world_mat('pave', s4('rectangular_paving', 'diff'), 2.4, r=(.5, .85), rough=s4('rectangular_paving', 'rough'), mul=(1.0, .98, .95), sat=.6, ns=1.4, dirt=.14)
MAT['curb'] = world_mat('curb', s4('granite_tile', 'diff'), 2.0, r=(.5, .8), rough=s4('granite_tile', 'rough'), sat=.4, ns=.5, dirt=.12)
MAT['lawn'] = plain('lawn', '#3E4F26', .9, 1); MAT['roof'] = plain('roof', '#6B6862', .8, .95, 3)
MAT['paint_road'] = world_mat('paint_road', s4('clean_asphalt', 'diff'), 1.6, r=(.5, .8), mul=(3.6, 3.6, 3.5), sat=.1, gamma=.55, ns=.6, dirt=.25)
for i, (c, r0) in enumerate((('#D8D0C4', .8), ('#B9AFA2', .8), ('#8D7E70', .7), ('#3E3A36', .7))):
    MAT['in%d' % i] = plain('in%d' % i, c, r0, r0 + .1)
MAT['in_wood'] = wood('in_wood', 'white_oak_veneer', 1.4, (.9, .8, .68), box_=True, island=False)
MAT['in_curt'] = plain('in_curt', '#E9E2D4', .9, 1); MAT['in_curt2'] = plain('in_curt2', '#9B8E7E', .9, 1); MAT['in_lamp'] = glow('in_lamp', '#FFC98C', 9, 6); MAT['shop_led'] = glow('shop_led', '#FFE2BC', 7, 5)
MAT['sign'] = glow('sign', '#FFDDAE', 5, 4)


def window_glass(name, tint_=(.80, .86, .84, 1), refl=.0):
    """Стеклопакет: отражение сильнее под углом, стекло чуть волной — отражения домов ломаются, как в жизни."""
    g = N(name); tr, gl, fr, mx, lp = (g.add('ShaderNode' + k) for k in ('BsdfTransparent', 'BsdfGlossy', 'Fresnel', 'MixShader', 'LightPath'))
    ge, nz, bp = g.add('ShaderNodeNewGeometry'), g.add('ShaderNodeTexNoise'), g.add('ShaderNodeBump'); nz.inputs['Scale'].default_value, nz.inputs['Detail'].default_value = .55, 1
    ad, cb = g.add('ShaderNodeVectorMath', operation='ADD'), g.add('ShaderNodeCombineXYZ'); oi = g.add('ShaderNodeObjectInfo'); g.link(g.math('MULTIPLY', oi.outputs['Random'], 40), cb.inputs[0]); g.link(ge.outputs['Position'], ad.inputs[0]); g.link(cb.outputs[0], ad.inputs[1]); g.link(ad.outputs[0], nz.inputs['Vector'])
    g.link(nz.outputs[0], bp.inputs['Height']); bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = .35, .012; g.link(bp.outputs[0], gl.inputs['Normal']); g.link(bp.outputs[0], fr.inputs['Normal'])
    gl.inputs['Roughness'].default_value = .004; gl.inputs['Color'].default_value = (.93, .96, 1, 1); fr.inputs['IOR'].default_value = 1.9; tr.inputs['Color'].default_value = tint_
    g.link(g.math('MULTIPLY', g.math('ADD', fr.outputs[0], refl), g.math('SUBTRACT', 1, lp.outputs['Is Shadow Ray'])), mx.inputs[0]); g.link(tr.outputs[0], mx.inputs[1]); g.link(gl.outputs[0], mx.inputs[2]); g.link(mx.outputs[0], g.out.inputs[0])
    return g.m


MAT['wglass'] = window_glass('wglass'); MAT['rglass'] = window_glass('rglass', (.92, .96, .95, 1), -.03)


# ------------------------------------------------------------------ сборщик модулей
class M3:
    """Копит коробки и полосы в один меш с материалами по именам."""
    def __init__(s, name):
        s.n, s.v, s.f, s.m, s.names = name, [], [], [], []

    def mi(s, k):
        if k not in s.names:
            s.names.append(k)
        return s.names.index(k)

    def box(s, x0, x1, y0, y1, z0, z1, mat, b=0.0):
        k = s.mi(mat); i = len(s.v)
        if b:                                                        # фаска по всем рёбрам: 24 вершины
            for (sx, X) in ((0, x0), (1, x1)):
                for (sy, Y) in ((0, y0), (1, y1)):
                    for (sz, Z) in ((0, z0), (1, z1)):
                        dx, dy, dz = b * (1 - 2 * sx), b * (1 - 2 * sy), b * (1 - 2 * sz); s.v += [(X, Y + dy, Z + dz), (X + dx, Y, Z + dz), (X + dx, Y + dy, Z)]
            q = lambda sx, sy, sz, c: i + (sx * 4 + sy * 2 + sz) * 3 + c
            F = [[q(e, 0, 0, 0), q(e, 1, 0, 0), q(e, 1, 1, 0), q(e, 0, 1, 0)] for e in (0, 1)] + [[q(0, e, 0, 1), q(1, e, 0, 1), q(1, e, 1, 1), q(0, e, 1, 1)] for e in (0, 1)] + [[q(0, 0, e, 2), q(1, 0, e, 2), q(1, 1, e, 2), q(0, 1, e, 2)] for e in (0, 1)]
            for u in (0, 1):
                for w in (0, 1):
                    F += [[q(0, u, w, 1), q(1, u, w, 1), q(1, u, w, 2), q(0, u, w, 2)], [q(u, 0, w, 0), q(u, 1, w, 0), q(u, 1, w, 2), q(u, 0, w, 2)], [q(u, w, 0, 0), q(u, w, 1, 0), q(u, w, 1, 1), q(u, w, 0, 1)]]
                    F += [[q(u, w, e, 0), q(u, w, e, 1), q(u, w, e, 2)] for e in (0, 1)]
        else:
            s.v += [(X, Y, Z) for X in (x0, x1) for Y in (y0, y1) for Z in (z0, z1)]
            F = [[i + t for t in q] for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
        s.f += F; s.m += [k] * len(F)

    def quad(s, P, mat):
        i = len(s.v); s.v += P; s.f.append(list(range(i, i + len(P)))); s.m.append(s.mi(mat))

    def strip(s, A_, B_, mat, closed=False):
        """Лента между двумя рядами точек."""
        i, n = len(s.v), len(A_); s.v += list(A_) + list(B_); k = s.mi(mat)
        for j in range(n if closed else n - 1):
            t = (j + 1) % n; s.f.append([i + j, i + t, i + n + t, i + n + j]); s.m.append(k)

    def mesh(s, smooth=False):
        me = bpy.data.meshes.new(s.n); me.from_pydata(s.v, [], s.f); me.polygons.foreach_set('material_index', s.m)
        for k in s.names:
            me.materials.append(MAT[k])
        b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free()
        me.uv_layers.new(name='UVMap'); me.update()
        if smooth:
            me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(35))
        return me


def inst(me, x, y, z, rot=0.0, sc_=1.0, name=None, col=None):
    o = bpy.data.objects.new(name or me.name, me); o.location = (x, y, z); o.rotation_euler = (0, 0, rot); o.scale = (sc_,) * 3; sc.collection.objects.link(o)
    return o


# ------------------------------------------------------------------ модули фасада
B, FH = 3.3, 3.3                                                     # пролёт и этаж


def interior(m, x0, x1, z0, z1, var, d=3.6):
    """Комната за окном: стены, потолок со светильником, шторы, мебель — у вариантов разная."""
    y = .42; w = ('in0', 'in1', 'in2', 'in0', 'in1', 'in0')[var % 6]
    m.quad([(x0, y, z0), (x0, y + d, z0), (x0, y + d, z1), (x0, y, z1)], w); m.quad([(x1, y, z0), (x1, y + d, z0), (x1, y + d, z1), (x1, y, z1)], w); m.quad([(x0, y + d, z0), (x1, y + d, z0), (x1, y + d, z1), (x0, y + d, z1)], w if var % 3 else 'in_wood')
    m.quad([(x0, y, z0), (x1, y, z0), (x1, y + d, z0), (x0, y + d, z0)], 'in_wood'); m.quad([(x0, y, z1), (x1, y, z1), (x1, y + d, z1), (x0, y + d, z1)], 'in0')
    def drape(a_, b_, mat, yy=.52, n=14):
        P = [(a_ + (b_ - a_) * i / (n * 4), yy + .035 * math.sin(i * math.pi / 2)) for i in range(n * 4 + 1)]; m.strip([(p[0], p[1], z0 + .02) for p in P], [(p[0], p[1], z1 - .04) for p in P], mat)
    if var in (0, 3):
        drape(x0 + .05, x0 + .55, 'in_curt2'); drape(x1 - .55, x1 - .05, 'in_curt2')
    if var in (1, 4):
        drape(x0 + .05, x0 + (x1 - x0) * .55, 'in_curt', n=20)
    if var == 5:
        drape(x0 + .05, x1 - .05, 'in_curt', n=34)
    if var in (0, 2, 4):
        m.box(x0 + .5, x1 - .7, y + 1.6, y + 2.4, z0, z0 + .42, 'in2', .05); m.box(x0 + .5, x1 - .7, y + 2.3, y + 2.5, z0 + .3, z0 + .85, 'in2', .05); m.box(x0 + .8, x0 + 1.9, y + d - .06, y + d - .02, z0 + 1.2, z0 + 2.0, 'in3', .01)
    if var in (0, 1, 3):
        cx = (x0 + x1) / 2; m.box(cx - .25, cx + .25, y + 1.3, y + 1.8, z1 - .75, z1 - .45, 'in_lamp', .06); m.box(cx - .01, cx + .01, y + 1.54, y + 1.56, z1 - .45, z1, 'in3')
    if var in (2, 3):
        m.box(x1 - .55, x1 - .25, y + .7, y + 1.0, z0 + 1.25, z0 + 1.6, 'in_lamp', .05); m.box(x1 - .42, x1 - .38, y + .83, y + .87, z0, z0 + 1.25, 'in3')


def frame(m, x0, x1, y, z0, z1, mat='anod', w=.055, d=.09, glass='wglass', split=None):
    m.box(x0, x0 + w, y, y + d, z0, z1, mat, .006); m.box(x1 - w, x1, y, y + d, z0, z1, mat, .006); m.box(x0 + w, x1 - w, y, y + d, z0, z0 + w, mat, .006); m.box(x0 + w, x1 - w, y, y + d, z1 - w, z1, mat, .006)
    if split:
        m.box(x0 + w, x1 - w, y + .005, y + d - .005, split - .02, split + .02, mat, .005)
    m.quad([(x0 + w, y + .05, z0 + w), (x1 - w, y + .05, z0 + w), (x1 - w, y + .05, z1 - w), (x0 + w, y + .05, z1 - w)], glass)


def bay(var, dark=False, loggia=False, h=FH):
    """Пролёт: каменный пилон в три блока, тонкий импост, бронзовая вставка между этажами, два высоких окна."""
    m = M3('bay%d%d%d' % (var, dark, loggia)); st = 'lime_dark' if dark else 'lime'; pw = .34
    for i in range(3):                                               # блоки пилона с открытым швом 10 мм
        z0, z1 = h * i / 3 + .005, h * (i + 1) / 3 - .005
        for s_ in (0, 1):
            xa, xb = (-.0, pw) if not s_ else (B - pw, B)
            m.box(xa, xb, -.30, .30, z0, z1, st, .012)
    for xa, xb in ((pw, pw + .09), (B - pw - .09, B - pw)):          # отступающее ребро камня
        m.box(xa, xb, -.12, .30, 0, h, st, .010)
    sp0, sp1 = -.02, .62                                             # вставка: снизу пролёта
    if loggia:
        m.box(pw + .09, B - pw - .09, -.10, 1.55, -.02, .20, st, .012)
        m.quad([(pw + .09, .30, .2), (pw + .09, 1.55, .2), (pw + .09, 1.55, h), (pw + .09, .30, h)], st); m.quad([(B - pw - .09, .30, .2), (B - pw - .09, 1.55, .2), (B - pw - .09, 1.55, h), (B - pw - .09, .30, h)], st)
        m.quad([(pw + .09, .0, h - .02), (B - pw - .09, .0, h - .02), (B - pw - .09, 1.55, h - .02), (pw + .09, 1.55, h - .02)], 'in_wood')
        m.quad([(pw + .09, -.02, .28), (B - pw - .09, -.02, .28), (B - pw - .09, -.02, 1.28), (pw + .09, -.02, 1.28)], 'rglass'); m.box(pw + .09, B - pw - .09, -.045, .005, 1.28, 1.32, 'anod', .006); m.box(pw + .09, B - pw - .09, -.04, .0, .2, .28, 'anod', .006)
        mid = B / 2; g2 = M3('t')
        for xa, xb in ((pw + .10, mid), (mid, B - pw - .10)):
            frame(m, xa, xb, 1.47, .22, h - .1)
        k = len(m.v); interior(m, pw + .1, B - pw - .1, .22, h - .1, var); m.v[k:] = [(p[0], p[1] + 1.2, p[2]) for p in m.v[k:]]
        m.box(pw + .25, pw + .75, .25, .75, .2, .62, 'in3', .02)
        return m.mesh()
    m.box(pw + .09, B - pw - .09, .10, .26, sp0, sp1, 'anod', .006)
    n = 13
    for i in range(n):
        x = pw + .16 + (B - 2 * pw - .32) * i / (n - 1); m.box(x - .018, x + .018, .062, .10, sp0 + .05, sp1 - .05, 'anod', .006)
    m.box(pw + .09, B - pw - .09, .02, .26, sp1, sp1 + .035, 'anod', .006)
    mid = B / 2; m.box(mid - .075, mid + .075, -.06, .30, 0, h, 'anod', .012)
    for xa, xb in ((pw + .09, mid - .075), (mid + .075, B - pw - .09)):
        frame(m, xa, xb, .14, sp1 + .035, h - .02)
    interior(m, pw + .09, B - pw - .09, .30, h - .1, var)
    return m.mesh()


def shop(h, var, door=False):
    m = M3('shop%d%d' % (var, door)); pw = .40
    for s_ in (0, 1):
        xa, xb = (0, pw) if not s_ else (B - pw, B); m.box(xa, xb, -.34, .36, .0, .62, 'lime_dark', .014)
        for i in range(5):
            m.box(xa, xb, -.32, .34, .63 + (h - 1.3) * i / 5, .62 + (h - 1.3) * (i + 1) / 5, 'lime', .014)
    m.box(0, B, -.32, .34, h - .67, h, 'lime', .014); z1 = h - .72
    m.box(pw, B - pw, .02, .2, .0, .16, 'lime_dark', .01)
    if door:
        c = B / 2; frame(m, pw, c - .95, .10, .16, z1, 'bronze', split=2.6); frame(m, c + .95, B - pw, .10, .16, z1, 'bronze', split=2.6); frame(m, c - .95, c + .95, .10, 2.6, z1, 'bronze')
        for q in (0, 1):
            xa, xb = (c - .95, c) if not q else (c, c + .95); frame(m, xa, xb, .12, .02, 2.6, 'bronze'); hx = c - .1 if not q else c + .1; m.box(hx - .015, hx + .015, .03, .06, .75, 1.75, 'bronze', .008)
    else:
        frame(m, pw, B / 2, .10, .16, z1, 'bronze', split=3.0); frame(m, B / 2, B - pw, .10, .16, z1, 'bronze', split=3.0)
    k = len(m.v); interior(m, .02, B - .02, .05, z1, 6 + var, 6.0); m.v[k:] = [(p[0], p[1] - .1, p[2]) for p in m.v[k:]]
    for i in range(3):
        m.box(.4 + i * 1.0, 1.1 + i * 1.0, 1.6, 1.75, z1 - .10, z1 - .06, 'shop_led'); m.box(.4 + i * 1.0, 1.1 + i * 1.0, 3.6, 3.75, z1 - .10, z1 - .06, 'shop_led')
    if var == 0:                                                     # кафе: столы, лампы
        for i in range(2):
            x = .8 + i * 1.7; m.box(x - .35, x + .35, 1.1, 1.8, .74, .78, 'in_wood', .01); m.box(x - .03, x + .03, 1.4, 1.5, .05, .74, 'in3'); m.box(x - .12, x + .12, 1.33, 1.57, 2.1, 2.35, 'in_lamp', .05); m.box(x - .006, x + .006, 1.44, 1.456, 2.35, z1, 'in3')
            for dx in (-.65, .65):
                m.box(x + dx - .2, x + dx + .2, 1.25, 1.65, .43, .48, 'in2', .02); m.box(x + dx - .2 + (.36 if dx > 0 else 0), x + dx - .16 + (.36 if dx > 0 else 0), 1.25, 1.65, .48, .9, 'in2', .01)
        m.box(.2, B - .2, 4.4, 5.0, .05, 1.1, 'in_wood', .02)
    else:                                                            # бутик: стеллажи и свет
        for i in range(4):
            m.box(.3, B - .3, 4.6, 4.95, .4 + i * .55, .43 + i * .55, 'in_wood', .004)
            for j in range(7):
                x = .45 + j * .36; q = RN.uniform(.12, .3); m.box(x, x + RN.uniform(.12, .26), 4.65, 4.9, .43 + i * .55, .43 + i * .55 + q, 'in%d' % RN.randrange(4), .012)
        m.box(.9, 2.3, 1.7, 2.4, .05, .85, 'in0', .02)
    return m.mesh()


def corner(r, h, kind, var=0, dark=False, n=20):
    """Скруглённый угол: дуга из остекления, каменная плита-полка и балкон с ограждением. Центр дуги в (0,0), угол смотрит в −x −y."""
    m = M3('corner_%s%d%d' % (kind, var, dark)); st = 'lime_dark' if dark else 'lime'
    A_ = lambda rr, z, n=n: [(-rr * math.cos(t), -rr * math.sin(t), z) for t in np.linspace(0, math.pi / 2, n + 1)]
    def ring(r0, r1, z0, z1, mat, nn=n):
        m.strip(A_(r1, z0, nn), A_(r1, z1, nn), mat); m.strip(A_(r0, z0, nn), A_(r0, z1, nn), mat); m.strip(A_(r0, z1, nn), A_(r1, z1, nn), mat); m.strip(A_(r0, z0, nn), A_(r1, z0, nn), mat)
    R1 = r + .30
    ring(r - 1.4, R1 + .02, -.18, .22, st); ring(R1 + .02, R1 + .05, -.04, .02, 'anod')
    gr = r - 1.05
    for i in range(6):                                               # гранёное остекление по дуге
        t0, t1 = math.pi / 2 * i / 6, math.pi / 2 * (i + 1) / 6; p, q = (-gr * math.cos(t0), -gr * math.sin(t0)), (-gr * math.cos(t1), -gr * math.sin(t1))
        m.quad([(*p, .26), (*q, .26), (*q, h - .2), (*p, h - .2)], 'wglass')
        m.box(p[0] - .04, p[0] + .04, p[1] - .04, p[1] + .04, .2, h - .18, 'anod', .008)
    ring(gr - .04, gr + .05, .2, .28, 'anod', 6); ring(gr - .04, gr + .05, h - .24, h - .18, 'anod', 6)
    if kind == 'balc':
        m.strip(A_(R1 - .04, .24), A_(R1 - .04, 1.24), 'rglass'); ring(R1 - .065, R1 - .015, 1.24, 1.285, 'anod'); ring(R1 - .06, R1 - .02, .2, .26, 'anod')
    else:
        for t in np.linspace(.02, math.pi / 2 - .02, 34):
            x, y = -(R1 - .04) * math.cos(t), -(R1 - .04) * math.sin(t); m.box(x - .008, x + .008, y - .008, y + .008, .22, 1.24, 'anod')
        ring(R1 - .065, R1 - .015, 1.24, 1.285, 'anod')
    e = 2.6; w = 'in%d' % (var % 3)                                  # комната в углу
    m.quad([(-.2, e, .22), (e, e, .22), (e, e, h - .2), (-.2, e, h - .2)], w); m.quad([(e, -.2, .22), (e, e, .22), (e, e, h - .2), (e, -.2, h - .2)], w); m.quad([(-gr, 0, .22), (0, -gr, .22), (e, -.2, .22), (e, e, .22), (-.2, e, .22)], 'in_wood')
    m.quad([(-gr, 0, h - .19), (0, -gr, h - .19), (e, -.2, h - .19), (e, e, h - .19), (-.2, e, h - .19)], 'in0')
    m.quad([(-R1, 0, h - .185), *[(p[0], p[1], h - .185) for p in A_(R1, 0, 8)[1:-1]], (0, -R1, h - .185), (0, 0, h - .185)], 'in0')
    if var % 2 == 0:
        m.box(.6, 1.1, .6, 1.1, h - .85, h - .55, 'in_lamp', .08)
    if var != 1:
        m.box(1.2, 2.4, 1.0, 1.9, .22, .66, 'in2', .06)
    return m.mesh(True)


def path_rr(x0, x1, y0, y1, r, n=14):
    """Скруглённый прямоугольник против часовой, с нормалями наружу."""
    P = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for t in np.linspace(a0, a0 + 90, n):
            P.append((cx, cy, math.cos(math.radians(t)), math.sin(math.radians(t)), r))
    return P


def belt(name, box4, r, prof, mat, z):
    """Профильный пояс вокруг дома: prof = [(наружу, вверх)]."""
    P = path_rr(*box4, r); m = M3(name)
    for (d0, h0), (d1, h1) in zip(prof, prof[1:]):
        m.strip([(c[0] + c[2] * (r + d0), c[1] + c[3] * (r + d0), z + h0) for c in P], [(c[0] + c[2] * (r + d1), c[1] + c[3] * (r + d1), z + h1) for c in P], mat, True)
    return inst(m.mesh(True), 0, 0, 0)


BAY = {}


def get_bay(var, dark, log):
    k = (var, dark, log)
    if k not in BAY:
        BAY[k] = bay(var, dark, log)
    return BAY[k]


CORN = {}


def tower(X, Y, nx, ny, floors, z0, r=2.6, dark_top=0, loggias=True, seed=1, crn='balc', nshop=None, base_h=5.2, rot=0):
    """Дом nx × ny пролётов: возвращает габарит. Низ — магазины, выше жилые этажи, углы скруглены."""
    Q = random.Random(seed); Lx, Ly = nx * B, ny * B; x0, y0 = X - Lx / 2, Y
    sides = [(x0, y0 - r, 0, nx), (x0 + Lx + r, y0, math.pi / 2, ny), (x0 + Lx, y0 + Ly + r, math.pi, nx), (x0 - r, y0 + Ly, -math.pi / 2, ny)]
    cor = [((x0, y0), 0), ((x0 + Lx, y0), math.pi / 2), ((x0 + Lx, y0 + Ly), math.pi), ((x0, y0 + Ly), -math.pi / 2)]
    for f in range(floors):
        z = z0 + base_h * (nshop is not None) + f * FH; dk = f >= floors - dark_top
        for si, (sx, sy, an, n) in enumerate(sides):
            if si == 2 and not a.get('back'):
                pass
            for i in range(n):
                lg = loggias and (i in (1, n - 2)) and f % 3 != 0 and si != 2 and n > 4
                inst(get_bay(Q.randrange(6), dk, lg), sx + math.cos(an) * i * B, sy + math.sin(an) * i * B, z, an)
        for (cx, cy), an in cor:
            k = (r, crn, Q.randrange(3), dk)
            if k not in CORN:
                CORN[k] = corner(r, FH, k[1], k[2], dk)
            inst(CORN[k], cx, cy, z, an)
    return x0 - r, x0 + Lx + r, y0 - r, y0 + Ly + r


# ------------------------------------------------------------------ наш дом
NX, NY, FL = 7, 5, 11
BASE = 5.2
b4 = tower(0, 9.0, NX, NY, FL, 0, r=2.6, dark_top=0, nshop=1, base_h=BASE)
S0, S1, SD, SQ = shop(BASE, 0), shop(BASE, 1), shop(BASE, 1, True), None
X0, Y0 = -NX * B / 2, 9.0; r = 2.6
for i in range(NX):
    inst(SD if i == 3 else (S0 if i in (1, 2, 5) else S1), X0 + i * B, Y0 - r, 0, 0)
for i in range(NY):
    inst(S1 if i % 2 else S0, X0 + NX * B + r, Y0 + i * B, 0, math.pi / 2); inst(S0 if i % 2 else S1, X0 - r, Y0 + NY * B - i * B, 0, -math.pi / 2)
for i in range(NX):
    inst(S1, X0 + NX * B - i * B, Y0 + NY * B + r, 0, math.pi)
def shop_corner(r, h, n=24):
    m = M3('shopcorner'); A_ = lambda rr, z, n=n: [(-rr * math.cos(t), -rr * math.sin(t), z) for t in np.linspace(0, math.pi / 2, n + 1)]
    def ring(r0, r1, z0, z1, mat):
        m.strip(A_(r1, z0), A_(r1, z1), mat); m.strip(A_(r0, z0), A_(r0, z1), mat); m.strip(A_(r0, z1), A_(r1, z1), mat); m.strip(A_(r0, z0), A_(r1, z0), mat)
    ring(r - .1, r + .32, h - .67, h, 'lime'); ring(r - .2, r - .02, 0, .16, 'lime_dark'); m.strip(A_(r - .1, .16), A_(r - .1, h - .67), 'wglass'); ring(r - .15, r - .05, 3.0, 3.05, 'bronze'); ring(r - .15, r - .05, h - .75, h - .67, 'bronze'); ring(r - .15, r - .05, .16, .22, 'bronze')
    for t in np.linspace(0, math.pi / 2, 5):
        x, y = -(r - .1) * math.cos(t), -(r - .1) * math.sin(t); m.box(x - .035, x + .035, y - .035, y + .035, .16, h - .67, 'bronze', .008)
    e = 5.5; m.quad([(-r, e, .05), (e, e, .05), (e, e, h - .7), (-r, e, h - .7)], 'in_wood'); m.quad([(e, -r, .05), (e, e, .05), (e, e, h - .7), (e, -r, h - .7)], 'in1'); m.quad([(-r, -r, .04), (e, -r, .04), (e, e, .04), (-r, e, .04)], 'in_wood'); m.quad([(-r + .3, -r + .8, h - .71), (e, -r + .8, h - .71), (e, e, h - .71), (-r + .3, e, h - .71)], 'in0')
    for i in range(4):
        m.box(-.8 + i * 1.2, -.2 + i * 1.2, .8, .95, h - .8, h - .74, 'shop_led'); m.box(.0 + i * .9, .25 + i * .9, .6, .85, 2.3, 2.6, 'in_lamp', .06)
    return m.mesh(True)


sc_m = shop_corner(r, BASE)
for (cx, cy), an in (((X0, Y0), 0), ((X0 + NX * B, Y0), math.pi / 2), ((X0 + NX * B, Y0 + NY * B), math.pi), ((X0, Y0 + NY * B), -math.pi / 2)):
    inst(sc_m, cx, cy, 0, an)
core = (X0, X0 + NX * B, Y0, Y0 + NY * B)
b0 = (core[0] - r, core[1] + r, core[2] - r, core[3] + r)
PB = [(0, -.02), (.34, -.02), (.34, .06), (.42, .10), (.42, .22), (.52, .30), (.60, .32), (.60, .42), (.36, .46), (0, .46)]
belt('Belt_base', b0, r, PB, 'lime', BASE - .30)
for f in (4, 8):
    belt('Belt%d' % f, b0, r, [(d * .8, h * .75) for d, h in PB], 'lime', BASE + f * FH - .17)
ztop = BASE + FL * FH
belt('Cornice', b0, r, [(-.5, .0), (.30, .0), (.32, .12), (.44, .20), (.60, .26), (.78, .34), (.80, .50), (.86, .54), (.86, .64), (.30, .70), (.30, 1.25), (-.02, 1.25), (-.02, .1)], 'lime', ztop - .1)
m = M3('Roof'); m.box(b0[0] + .4, b0[1] - .4, b0[2] + .4, b0[3] - .4, ztop - .4, ztop + .05, 'pave'); inst(m.mesh(), 0, 0, 0)
# пентхаус с отступом: стекло и бронза, пергола
SB = 3.0; NXp, NYp = 5, 3; Xp, Yp = -NXp * B / 2, Y0 + B; PH = 3.9
for f in range(2):
    for (sx, sy, an, n) in ((Xp, Yp - 1.2, 0, NXp), (Xp + NXp * B + 1.2, Yp, math.pi / 2, NYp), (Xp + NXp * B, Yp + NYp * B + 1.2, math.pi, NXp), (Xp - 1.2, Yp + NYp * B, -math.pi / 2, NYp)):
        for i in range(n):
            k = ('ph', RN.randrange(4))
            if k not in BAY:
                m = M3('ph%d' % k[1]); frame(m, 0, B / 2, .1, .12, PH - .35, 'bronze'); frame(m, B / 2, B, .1, .12, PH - .35, 'bronze'); m.box(0, B, -.12, .3, PH - .35, PH, 'lime', .01); m.box(0, B, .0, .3, 0, .12, 'lime_dark'); m.box(-.09, .09, -.16, .22, 0, PH - .35, 'lime', .012); interior(m, .0, B, .12, PH - .35, k[1], 5); BAY[k] = m.mesh()
            inst(BAY[k], sx + math.cos(an) * i * B, sy + math.sin(an) * i * B, ztop + .05 + f * PH, an)
    for (cx, cy), an in (((Xp, Yp), 0), ((Xp + NXp * B, Yp), math.pi / 2), ((Xp + NXp * B, Yp + NYp * B), math.pi), ((Xp, Yp + NYp * B), -math.pi / 2)):
        k = ('phc',)
        if k not in CORN:
            m = M3('phc'); A_ = lambda rr, z: [(-rr * math.cos(t), -rr * math.sin(t), z) for t in np.linspace(0, math.pi / 2, 15)]
            m.strip(A_(1.1, .12), A_(1.1, PH - .35), 'wglass'); m.strip(A_(1.32, PH - .35), A_(1.32, PH), 'lime'); m.strip(A_(.8, PH - .35), A_(1.32, PH - .35), 'lime'); m.strip(A_(1.2, 0), A_(1.2, .12), 'lime_dark'); m.strip(A_(.0, PH), A_(1.32, PH), 'lime')
            for t in (0, math.pi / 4, math.pi / 2):
                x, y = -1.1 * math.cos(t), -1.1 * math.sin(t); m.box(x - .035, x + .035, y - .035, y + .035, .1, PH - .35, 'bronze', .006)
            CORN[k] = m.mesh(True)
        inst(CORN[k], cx, cy, ztop + .05 + f * PH, an)
zr = ztop + .05 + 2 * PH; bp4 = (Xp - 1.2, Xp + NXp * B + 1.2, Yp - 1.2, Yp + NYp * B + 1.2)
belt('PhCorn', bp4, 1.2, [(-.3, 0), (.15, 0), (.18, .1), (.55, .22), (.6, .24), (.6, .42), (.1, .48), (.1, .95), (-.15, .95), (-.15, .1)], 'lime', zr - .05)
m = M3('PhRoof'); m.box(bp4[0] + .3, bp4[1] - .3, bp4[2] + .3, bp4[3] - .3, zr - .2, zr + .1, 'roof'); m.box(-4, 2, Yp + 3, Yp + 7, zr, zr + 2.4, 'lime_dark', .02); m.box(3.5, 5.5, Yp + 3, Yp + 5, zr, zr + 1.4, 'alu', .02); inst(m.mesh(), 0, 0, 0)
m = M3('Pergola')                                                    # пергола на террасе
for i in range(30):
    x = core[1] - 6.2 + i * .27; m.box(x, x + .06, b0[2] + .6, Yp - 1.0, ztop + 2.75, ztop + 2.93, 'bronze', .006)
for y in (b0[2] + .8, Yp - 1.4):
    m.box(core[1] - 6.4, core[1] + 2.0, y, y + .12, ztop + 2.6, ztop + 2.76, 'bronze', .008)
for x in (core[1] - 6.2, core[1] - 2.2, core[1] + 1.7):
    m.box(x, x + .12, b0[2] + .8, b0[2] + .92, ztop, ztop + 2.6, 'bronze', .008)
inst(m.mesh(), 0, 0, 0)
P = path_rr(*b0, r); m = M3('RoofRail'); q = lambda d, z: [(c[0] + c[2] * (c[4] + d), c[1] + c[3] * (c[4] + d), z) for c in P]
m.strip(q(.12, ztop + 1.15), q(.12, ztop + 1.75), 'rglass', True); m.strip(q(.10, ztop + 1.75), q(.14, ztop + 1.75), 'anod', True); m.strip(q(.10, ztop + 1.79), q(.14, ztop + 1.79), 'anod', True); m.strip(q(.14, ztop + 1.75), q(.14, ztop + 1.79), 'anod', True); inst(m.mesh(True), 0, 0, 0)
# козырёк, вывеска, маркизы
m = M3('Canopy'); cx = 0; yf = Y0 - r; m.box(-2.6, 2.6, yf - 2.3, yf - .2, 3.62, 3.86, 'bronze', .02); m.box(-2.5, 2.5, yf - 2.2, yf - .3, 3.60, 3.625, 'in_wood')
for i in range(6):
    m.box(-2.1 + i * .8, -2.0 + i * .8, yf - 1.3, yf - 1.2, 3.592, 3.602, 'shop_led')
for i in range(NX):
    if i in (1, 2, 5):
        x = X0 + i * B + .42; m.quad([(x, yf - .32, 4.35), (x + B - .84, yf - .32, 4.35), (x + B - .84, yf - 1.55, 3.55), (x, yf - 1.55, 3.55)], 'awn'if 'awn' in MAT else 'in3'); m.quad([(x, yf - 1.55, 3.55), (x + B - .84, yf - 1.55, 3.55), (x + B - .84, yf - 1.56, 3.33), (x, yf - 1.56, 3.33)], 'in3')
inst(m.mesh(), 0, 0, 0)
def text(s_, x, y, z, size, mat, ext=.03, rot=0):
    cu = bpy.data.curves.new('txt', 'FONT'); cu.body = s_; cu.size = size; cu.extrude = ext; cu.align_x = 'CENTER'; cu.space_character = 1.35; f_ = r'C:\Windows\Fonts\georgia.ttf'
    if os.path.exists(f_):
        cu.font = bpy.data.fonts.load(f_)
    cu.materials.append(MAT[mat]); o = bpy.data.objects.new('txt', cu); o.location = (x, y, z); o.rotation_euler = (math.pi / 2, 0, rot); sc.collection.objects.link(o)


text('KALIT RESIDENCE', 0, yf - 2.34, 3.665, .24, 'sign')

exec(compile(R_('kalit_street.py'), 'kalit_street.py', 'exec'))
tri = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH')
print('объектов', len(bpy.data.objects), 'граней со всеми копиями %.1f млн' % (tri / 1e6))
bpy.ops.wm.save_as_mainfile(filepath=a['out'], compress=False)
print('ГОТОВО', round(time.time() - T0, 1), 'с')
