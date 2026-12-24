# -*- coding: utf-8 -*-
"""Мелочи, которые делают кадр живым. Выполняется внутри kalit_apartment.py (те же MAT, box, put, N, tone …)."""
import bmesh
RNG = np.random.default_rng(5)
NO = set(a.get('skip', '').split(','))


def principled(m):
    return [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']


# ------------------------------------------------------------------ паркет: каждая дощечка отдельная, с фаской
def plank_mat():
    g = N('plank'); p = g.add('ShaderNodeBsdfPrincipled')
    uv = g.uv(1.15); at = g.add('ShaderNodeVertexColor'); at.layer_name = 'tone'
    sp = g.add('ShaderNodeSeparateColor'); g.link(at.outputs['Color'], sp.inputs[0])
    hs = g.add('ShaderNodeHueSaturation')
    W4 = lambda k: os.path.join(INBOX, 'surfaces_v4', 'oak_veneer_05', 'oak_veneer_05_%s.jpg' % k)
    ga, mu = g.add('ShaderNodeGamma'), g.add('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY')      # дымчатый дуб/орех: тёмный тёплый тон, рисунок контрастнее
    ga.inputs[1].default_value = 1.15; mu.inputs[0].default_value = 1; mu.clamp_result = False; mu.inputs[7].default_value = (.92, .97, .84, 1)
    g.link(g.tex(W4('diff'), uv), ga.inputs[0]); g.link(ga.outputs[0], mu.inputs[6]); g.link(mu.outputs[2], hs.inputs['Color'])
    g.link(mapr(g, sp.outputs[1], .492, .506), hs.inputs['Hue'])
    g.link(mapr(g, sp.outputs[2], .50, .72), hs.inputs['Saturation'])
    g.link(mapr(g, sp.outputs[0], .70, 1.12), hs.inputs['Value'])
    g.link(hs.outputs[0], p.inputs['Base Color'])
    r = g.math('ADD', mapr(g, g.tex(W4('rough'), uv, True, 2048), .22, .44), g.math('MULTIPLY', g.math('SUBTRACT', sp.outputs[2], .5), .07))
    sm = g.tex(SMG, g.uv(1.7, 20), True)                              # следы шагов и протирки
    g.link(g.math('ADD', r, g.math('MULTIPLY', sm, .06)), p.inputs['Roughness'])
    nm = g.add('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = .8
    g.link(g.tex(W4('nor_gl'), uv, True), nm.inputs['Color']); g.link(nm.outputs[0], p.inputs['Normal'])
    p.inputs['Specular IOR Level'].default_value = .45
    g.link(p.outputs[0], g.out.inputs[0])
    return g.m


def parquet(x1=6.0, z1=5.06, W=.09, L=.54, gap=.00035, bev=.0010):
    c = math.sqrt(.5)
    Vs, Fs, UV, TN = [], [], [], []
    K = int(9 / W)
    for n in range(-K, K):
        for m in range(-14, 15):
            for ori in (0, 1):
                u0, v0 = n * W + m * L, n * W - m * L
                du, dv = (L, W) if ori == 0 else (W, L)
                if ori:
                    u0, v0 = u0 + L, v0 + W - L
                uc, vc = u0 + du / 2, v0 + dv / 2
                X, Z = (uc - vc) * c + 3.0, (uc + vc) * c + 2.5
                if not (-.35 < X < x1 + .35 and -.35 < Z < z1 + .35):
                    continue
                h = RNG.uniform(-.00012, .00012); tl = RNG.uniform(-.00012, .00012, 2)      # доски чуть «играют» — блик ломается на стыках
                ru, rv = RNG.uniform(0, 1.3, 2); t = (RNG.beta(2.4, 2.4), RNG.uniform(), RNG.uniform(), 1)
                b0 = len(Vs)
                for q, y in ((gap, -.0032), (gap, -bev), (gap + bev, 0)):
                    for su, sv in ((0, 0), (1, 0), (1, 1), (0, 1)):
                        U_, V_ = u0 + (du - q if su else q), v0 + (dv - q if sv else q)
                        yy = y + (h + (su - .5) * tl[0] + (sv - .5) * tl[1] if y > -.003 else 0)
                        Vs.append(((U_ - V_) * c + 3.0, -((U_ + V_) * c + 2.5), yy))
                        al, ac = (U_ - u0, V_ - v0) if ori == 0 else (V_ - v0, U_ - u0)
                        UV.append((al + rv, ac + ru)); TN.append(t)
                Fs.append((b0 + 8, b0 + 9, b0 + 10, b0 + 11))
                for r in (0, 4):
                    for i in range(4):
                        Fs.append((b0 + r + i, b0 + r + (i + 1) % 4, b0 + r + 4 + (i + 1) % 4, b0 + r + 4 + i))
    me = bpy.data.meshes.new('Parquet'); me.from_pydata(Vs, [], Fs)
    li = np.empty(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', li)
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.array(UV, np.float32)[li].ravel())
    me.color_attributes.new('tone', 'FLOAT_COLOR', 'CORNER').data.foreach_set('color', np.array(TN, np.float32)[li].ravel())
    b = bmesh.new(); b.from_mesh(me)
    for co, no in (((0, 0, 0), (-1, 0, 0)), ((x1, 0, 0), (1, 0, 0)), ((0, 0, 0), (0, 1, 0)), ((0, -z1, 0), (0, -1, 0))):
        bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=co, plane_no=no, clear_outer=True)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.to_mesh(me); b.free()
    top = [f for f in me.polygons if abs(f.normal.z) > .99]
    if top and top[0].normal.z < 0:
        me.flip_normals()
    me.materials.append(plank_mat())
    o = bpy.data.objects.new('Parquet', me); sc.collection.objects.link(o)
    sh_ = bpy.data.objects['Shell'].data                             # старый пол опускаем: он теперь тёмный шов между досками
    idx = [i for i, m in enumerate(sh_.materials) if m.name.startswith('floor')][0]
    vs = {v for f in sh_.polygons if f.material_index == idx for v in f.vertices}
    for v in vs:
        sh_.vertices[v].co.z -= .003
    g = N('floor_gap'); p = g.add('ShaderNodeBsdfDiffuse'); p.inputs[0].default_value = lin('#3A2C1E'); g.link(p.outputs[0], g.out.inputs[0])
    sh_.materials[idx] = g.m
    print('паркет: досок', len(top))


# ------------------------------------------------------------------ ковёр: рёбра и петли ворса геометрией
def rug_pile(step=.0062, high=.011):
    o = bpy.data.objects['rug']; me = o.data
    ci = [i for i, m in enumerate(me.materials) if m.name.startswith('M_Rug_Carpet')][0]
    P, T = [], []
    uvl = me.uv_layers[0].data
    for f in me.polygons:
        if f.material_index == ci and f.normal.z > .5:
            for l in f.loop_indices:
                co = me.vertices[me.loops[l].vertex_index].co; P.append((co.x, co.y, 1)); T.append(tuple(uvl[l].uv))
    P, T = np.array(P), np.array(T)
    ok = np.isfinite(T).all(1) & (np.abs(T) < 5).all(1)              # часть вершин модели с битой развёрткой — отсеиваем
    for _ in range(12):
        A = np.linalg.lstsq(P[ok], T[ok], rcond=None)[0]
        e = np.abs(P @ A - T).max(1); ok = e <= max(np.median(e[ok]) * 2.5, 1e-4)
    err, sc_ = float(np.median(e[ok])), np.linalg.norm(A[:2], axis=0)
    print('ковёр: развёртка по %d из %d, ошибка %.4f, масштаб' % (ok.sum(), len(ok), err), sc_.round(3))
    if err > .03 or ok.sum() < 12 or not .2 < sc_.min() <= sc_.max() < 3:   # не сошлось — ровная развёртка
        k = float(a.get('rug_uv', .55)); A = np.array([[k, 0], [0, k], [0, 0]]); print('ковёр: ровная развёртка', k)
    m = me.materials[ci]
    im = [n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE'][0].image
    w, h = im.size; px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px)
    lum = px.reshape(h, w, 4)[..., :3].mean(-1); del px
    lum_mean = float((lum ** 2.2).mean())
    for ax in (0, 1):                                                # мягкое размытие: рёбра, а не отдельные нитки
        lum = sum(np.roll(lum, k, ax) for k in range(-3, 4)) / 7
    lo, hi = np.percentile(lum, (4, 96)); lum = np.clip((lum - lo) / (hi - lo), 0, 1)
    x0, y0 = P[:, 0].min(), P[:, 1].min(); x1, y1 = P[:, 0].max(), P[:, 1].max()
    nx, ny = int((x1 - x0) / step), int((y1 - y0) / step)
    gx, gy = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny))
    jx, jy = gx + RNG.normal(0, step * .16, gx.shape), gy + RNG.normal(0, step * .16, gy.shape)
    uv = np.stack([jx.ravel(), jy.ravel(), np.ones(jx.size)], 1) @ A
    s = lum[(uv[:, 1] * h).astype(int) % h, (uv[:, 0] * w).astype(int) % w].reshape(ny, nx)
    z = .012 + high * (.72 * s ** .8 + .28 * RNG.uniform(0, 1, s.shape) * (.4 + .6 * s))
    k_ = .62                                                         # масштаб ковра в сцене
    mx_, my_ = gx * k_, gy * k_; Q = np.random.default_rng(21); f_ = np.zeros_like(gx); wx = np.zeros_like(gx); wy = np.zeros_like(gx)
    for _ in range(7):
        t = Q.uniform(0, 2 * math.pi); l = Q.uniform(.9, 2.2); ph = Q.uniform(0, 6.3, 2); c_ = 2 * math.pi / l * (mx_ * math.cos(t) + my_ * math.sin(t))
        wx += .07 * np.sin(c_ + ph[0]); wy += .07 * np.sin(c_ + ph[1])
    u_ = (mx_ + wx * 2.2) * math.cos(.72) + (my_ + wy * 2.2) * math.sin(.72)      # спокойные ленты по диагонали, без замкнутых пятен
    for _ in range(4):
        t = Q.normal(2.3, .5); l = Q.uniform(1.6, 3.2); u_ = u_ + .17 * np.sin(2 * math.pi / l * (mx_ * math.cos(t) + my_ * math.sin(t)) + Q.uniform(0, 6.3))
    f_ = u_
    lv = np.quantile(f_, (.10, .125, .30, .315, .52, .60, .615, .82, .84))
    HEX = ('#A79C8E', '#857A6E', '#CFC6B8', '#94897C', '#D8D0C3', '#8B8075', '#6E645A', '#C6BCAD', '#7E7368', '#B5AA9B')
    pal = np.array([[int(h_[j:j + 2], 16) / 255 for j in (1, 3, 5)] for h_ in HEX]) ** 2.2
    reg = np.searchsorted(lv, f_.ravel()).reshape(f_.shape)
    gr = np.hypot(*np.gradient(f_, step * k_)) + 1e-6
    ds = np.min([np.abs(f_ - q_) for q_ in lv], 0) / gr                # расстояние до контура, м
    cut_ = np.exp(-(ds / .0045) ** 2); z = z - cut_ * .011 + .0035 * np.isin(reg, (0, 5, 9))      # канавка по рисунку, цветные ленты чуть выше
    z = np.maximum(z, .004)
    colr = pal[reg] * (1 + RNG.normal(0, .07, reg.shape))[..., None] * (1 - .35 * cut_)[..., None]
    e = np.minimum(np.minimum(np.arange(nx)[None], nx - 1 - np.arange(nx)[None]), np.minimum(np.arange(ny)[:, None], ny - 1 - np.arange(ny)[:, None]))
    z = np.where(e < 2, .006, z)
    co = np.stack([jx, jy, z], -1).reshape(-1, 3).astype(np.float32)
    i0 = (np.arange(ny - 1)[:, None] * nx + np.arange(nx - 1)[None]).ravel()
    q = np.stack([i0, i0 + 1, i0 + nx + 1, i0 + nx], 1).astype(np.int32)
    pm = bpy.data.meshes.new('RugPile'); pm.vertices.add(len(co)); pm.vertices.foreach_set('co', co.ravel())
    pm.loops.add(q.size); pm.loops.foreach_set('vertex_index', q.ravel())
    pm.polygons.add(len(q)); pm.polygons.foreach_set('loop_start', np.arange(0, q.size, 4, dtype=np.int32))
    pm.update(calc_edges=True); pm.validate()
    pm.uv_layers.new(name='UVMap').data.foreach_set('uv', uv.astype(np.float32)[q.ravel()].ravel())
    pm.polygons.foreach_set('use_smooth', np.ones(len(q), bool))
    ca = np.ones((len(co), 4), np.float32); ca[:, :3] = colr.reshape(-1, 3)
    pm.color_attributes.new('pile', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', ca.ravel())
    m = m.copy(); t_ = m.node_tree                                   # цвет — свой, от фото остаётся только рисунок ниток
    for p in principled(m):
        src_ = p.inputs['Base Color'].links[0].from_socket
        bw_, vc_, mu_, ml_ = t_.nodes.new('ShaderNodeRGBToBW'), t_.nodes.new('ShaderNodeVertexColor'), t_.nodes.new('ShaderNodeMix'), t_.nodes.new('ShaderNodeMath')
        vc_.layer_name = 'pile'; mu_.data_type, mu_.blend_type, mu_.clamp_result = 'RGBA', 'MULTIPLY', False; mu_.inputs[0].default_value = 1
        ml_.operation = 'MULTIPLY'; ml_.inputs[1].default_value = 1 / lum_mean
        t_.links.new(src_, bw_.inputs[0]); t_.links.new(bw_.outputs[0], ml_.inputs[0]); t_.links.new(ml_.outputs[0], mu_.inputs[6]); t_.links.new(vc_.outputs[0], mu_.inputs[7]); t_.links.new(mu_.outputs[2], p.inputs['Base Color'])
    for p in principled(m):                                          # рельеф теперь настоящий: карту бугров убираем
        for l in list(p.inputs['Normal'].links):
            m.node_tree.links.remove(l)
        p.inputs['Sheen Weight'].default_value, p.inputs['Sheen Roughness'].default_value = .3, .5
    pm.materials.append(m)
    b = bmesh.new(); b.from_mesh(me); bmesh.ops.delete(b, geom=[f for f in b.faces if f.material_index == ci], context='FACES'); b.to_mesh(me); b.free()
    r = bpy.data.objects.new('RugPile', pm); r.matrix_world = o.matrix_world.copy(); sc.collection.objects.link(r)
    for x in (o, r):
        x.location.x += .2                                           # край ковра не торчит из-под спинки дивана
    print('ковёр: петель', len(q))


# ------------------------------------------------------------------ нити на мебельных тканях, листья на просвет
def weave(model, tex='rough_linen', tile=.3, dist=.0005, amt=.16, sheen=.2):
    for me in imp(find(model)):
        for m in me.materials:
            if not m or 'weave' in m:
                continue
            m['weave'] = 1; t = m.node_tree; L = t.links.new
            for p in principled(m):
                tc, mp, im = t.nodes.new('ShaderNodeTexCoord'), t.nodes.new('ShaderNodeMapping'), t.nodes.new('ShaderNodeTexImage')
                mp.inputs['Scale'].default_value = (1 / tile,) * 3
                im.image = img(s4(tex, 'diff'), mx=2048); im.projection, im.projection_blend = 'BOX', .3
                L(tc.outputs['Object'], mp.inputs[0]); L(mp.outputs[0], im.inputs[0])
                bw, bp, mr, hs = (t.nodes.new('ShaderNode' + k) for k in ('RGBToBW', 'Bump', 'MapRange', 'HueSaturation'))
                L(im.outputs[0], bw.inputs[0]); L(bw.outputs[0], bp.inputs['Height'])
                bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = 1, dist
                i = p.inputs['Normal']
                if i.links:
                    L(i.links[0].from_socket, bp.inputs['Normal'])
                L(bp.outputs[0], i)
                mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = .345, .45
                mr.inputs['To Min'].default_value, mr.inputs['To Max'].default_value = 1 - amt, 1 + amt
                L(bw.outputs[0], mr.inputs['Value']); L(mr.outputs[0], hs.inputs['Value'])
                i = p.inputs['Base Color']
                if i.links:
                    L(i.links[0].from_socket, hs.inputs['Color'])
                else:
                    hs.inputs['Color'].default_value = i.default_value
                L(hs.outputs[0], i)
                p.inputs['Sheen Weight'].default_value, p.inputs['Sheen Roughness'].default_value = sheen, .5


def leafy(model, key, k=.3):
    for me in imp(find(model)):
        for m in me.materials:
            if m and key in m.name and 'leaf' not in m:
                m['leaf'] = 1; t = m.node_tree
                p = principled(m)[0]; out = [n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'][0]
                tl, mx, hs = t.nodes.new('ShaderNodeBsdfTranslucent'), t.nodes.new('ShaderNodeMixShader'), t.nodes.new('ShaderNodeHueSaturation')
                hs.inputs['Value'].default_value, hs.inputs['Saturation'].default_value, hs.inputs['Hue'].default_value = 2.0, 1.1, .485
                if p.inputs['Base Color'].links:
                    t.links.new(p.inputs['Base Color'].links[0].from_socket, hs.inputs['Color'])
                t.links.new(hs.outputs[0], tl.inputs[0])
                src = out.inputs[0].links[0].from_socket
                mx.inputs[0].default_value = k
                if src.node == p:
                    t.links.new(p.outputs[0], mx.inputs[1]); t.links.new(tl.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], out.inputs[0])


# ------------------------------------------------------------------ мелкие предметы
def lathe(name, prof, mat, x, z, y, seg=72, sm=2):
    """Точёная форма: профиль (радиус, высота) вокруг оси, кромки скруглены подразделением."""
    v, f = [], []
    for r, h in prof:
        for i in range(seg):
            t = 2 * math.pi * i / seg; v.append((r * math.cos(t), r * math.sin(t), h))
    for k in range(len(prof) - 1):
        for i in range(seg):
            j = (i + 1) % seg; f.append((k * seg + i, k * seg + j, k * seg + seg + j, k * seg + seg + i))
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f)
    b = bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free()
    uv = me.uv_layers.new(name='UVMap')
    for l in me.loops:
        c = me.vertices[l.vertex_index].co; uv.data[l.index].uv = (math.atan2(c.y, c.x) * .04, c.z + math.hypot(c.x, c.y))
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.append(MAT[mat])
    o = bpy.data.objects.new(name, me); o.location = (x, -z, y); sc.collection.objects.link(o)
    m = o.modifiers.new('a', 'EDGE_SPLIT'); m.split_angle = math.radians(50)
    return o


def tube(name, pts, r, mat, taper=None, cyclic=False):
    """Гнутая трубка через точки плана (x, y вверх, z)."""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth, cu.bevel_resolution, cu.resolution_u = r, 5, 14
    s = cu.splines.new('BEZIER'); s.bezier_points.add(len(pts) - 1); s.use_cyclic_u = cyclic
    for i, (p, q) in enumerate(zip(s.bezier_points, pts)):
        p.co = (q[0], -q[2], q[1]); p.handle_left_type = p.handle_right_type = 'AUTO'; p.radius = taper[i] if taper else 1
    cu.use_fill_caps = True; cu.materials.append(MAT[mat])
    o = bpy.data.objects.new(name, cu); sc.collection.objects.link(o)
    return o


MAT['knit_black'] = plain('knit_black', '#141416', .45, .6, .4)
MAT['pod_white'] = plain('pod_white', '#E9E7E2', .35, .5)
MAT['salt_oak'] = surf('salt_oak', diff=V('v7_oak_diff.jpg'), tile=.6, r=(.4, .6), ns=.5, **oakN)
MAT['mill_walnut'] = surf('mill_walnut', diff=V('v7_smoked_diff.jpg'), tile=.6, r=(.3, .5), ns=.5, **oakN)


def towel_mat():
    g = N('towel_linen'); p, bp = g.add('ShaderNodeBsdfPrincipled'), g.add('ShaderNodeBump')
    uv = g.uv(.3); bw = g.add('ShaderNodeRGBToBW'); g.link(g.tex(s4('rough_linen', 'diff'), uv, mx=2048), bw.inputs[0])
    tc, sp = g.add('ShaderNodeTexCoord'), g.add('ShaderNodeSeparateXYZ'); g.link(tc.outputs['UV'], sp.inputs[0])
    band = None
    for c, w in ((-.352, .006), (-.336, .0022), (-.368, .0022)):       # три полоски у нижнего края
        s = g.math('LESS_THAN', g.math('ABSOLUTE', g.math('SUBTRACT', sp.outputs[1], c)), w)
        band = s if band is None else g.math('MAXIMUM', band, s)
    mx = g.add('ShaderNodeMix', data_type='RGBA'); g.link(band, mx.inputs[0]); mx.inputs[6].default_value = lin('#EFE9DD'); mx.inputs[7].default_value = lin('#6E5A48')
    mu = g.add('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); mu.inputs[0].default_value = 1
    g.link(mx.outputs[2], mu.inputs[6]); g.link(g.math('MULTIPLY', bw.outputs[0], 2.45), mu.inputs[7]); g.link(mu.outputs[2], p.inputs['Base Color'])
    g.link(bw.outputs[0], bp.inputs['Height']); bp.inputs['Distance'].default_value = .0008; g.link(bp.outputs[0], p.inputs['Normal'])
    p.inputs['Roughness'].default_value, p.inputs['Specular IOR Level'].default_value, p.inputs['Sheen Weight'].default_value = .95, .1, .2
    g.link(p.outputs[0], g.out.inputs[0])
    return g.m


MAT['towel_linen'] = towel_mat()


def kitchen_bits():
    T = .911                                                          # столешница
    X, Z = .52, .30                                                   # чайник с гусиным носиком
    lathe('Kettle_base', [(0, 0), (.080, 0), (.082, .002), (.082, .016), (.079, .019), (0, .019)], 'knit_black', X, Z, T)
    lathe('Kettle_body', [(0, .021), (.074, .021), (.077, .024), (.0775, .032), (.062, .142), (.0605, .147), (.057, .150), (.054, .150), (.054, .153), (.030, .157), (.008, .1585),
                          (.0065, .165), (.0065, .170), (.014, .174), (.016, .179), (.014, .185), (0, .187)], 'black_metal', X, Z, T)
    an = math.radians(-28); cx, cz = math.cos(an), -math.sin(an)
    P = lambda r, h: (X + r * cx, T + h, Z + r * cz)
    tube('Kettle_spout', [P(.066, .050), P(.098, .056), P(.112, .092), P(.108, .128), P(.124, .158), P(.150, .160)], .0082, 'black_metal', [1.25, 1, .85, .7, .62, .55])
    tube('Kettle_handle', [P(-.055, .138), P(-.092, .146), P(-.120, .132), P(-.122, .095), P(-.112, .055)], .0068, 'mill_walnut', [.7, 1, 1.15, 1.2, 1])
    mill = [(0, 0), (.0275, 0), (.029, .003), (.029, .010), (.0245, .034), (.0195, .078), (.0215, .108), (.0262, .124), (.0262, .1295), (.0245, .1305), (.0245, .132), (.0268, .1335),
            (.0268, .140), (.0240, .160), (.0175, .172), (.0085, .1765), (.0060, .179), (.0060, .183), (.0092, .188), (.0092, .193), (.0060, .1975), (0, .1985)]
    lathe('Mill_pepper', mill, 'mill_walnut', 1.500, .175, T)
    lathe('Mill_salt', [(r, h * .78) for r, h in mill], 'salt_oak', 1.573, .215, T)
    put('Soap', imp(os.path.join(INBOX, 'abo', 'abo_soap_pump', 'abo_soap_pump.glb')), 2.90, .115, y=T, face=(-.3, 1), scale=.0825, fit=True)
    put('Towel', mine('tea_towel'), 3.70, .31 + .334, y=1.315, face=(0, 1))
    for i, (m, y, yaw) in enumerate((('y3d_book_art', 1.769, 88), ('y3d_book_a', 1.7965, 95))):     # кулинарные книги на полке
        put('Cookbook_%d' % i, imp(find(m)), 2.63, .122, y=y, yaw=yaw, scale=.68, fit=True)


def living_bits():
    # очки на книге
    X, Y, Zz = 4.315, .4555, 3.035
    an = math.radians(38); R = lambda u, h, w: (X + u * math.cos(an) - w * math.sin(an), Y + h, Zz + u * math.sin(an) + w * math.cos(an))
    for s in (-1, 1):
        ring = [R(s * .0335 + .0235 * math.cos(t), .0215 + .0195 * math.sin(t), -.012 + .004 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 9)[:-1]]
        tube('Glasses_rim%d' % s, ring, .0013, 'plastic_dark', cyclic=True)
        me = bpy.data.meshes.new('lens'); me.from_pydata([(p[0], -p[2], p[1]) for p in ring], [], [tuple(range(8))]); me.materials.append(MAT['glass'])
        sc.collection.objects.link(bpy.data.objects.new('Glasses_lens%d' % s, me))
        tube('Glasses_arm%d' % s, [R(s * .0585, .026, -.011), R(s * .0600, .026, .002), R(s * .0590, .018, .055), R(s * .0570, .008, .098), R(s * .0550, .0016, .124)], .0015, 'plastic_dark', [1, 1, 1, 1.1, 1.3])
    tube('Glasses_bridge', [R(-.0105, .0255, -.012), R(0, .029, -.0135), R(.0105, .0255, -.012)], .0013, 'plastic_dark')
    # пульт на тумбе
    y = .551
    o = box('Remote', (5.655, 5.697), (y, y + .013), (3.47, 3.625), 'knit_black', .005)
    for i in range(3):
        for k in range(4):
            lathe('Rb%d%d' % (i, k), [(0, 0), (.0036, 0), (.0036, .0008), (.003, .0013), (0, .0013)], 'pod_white' if (i, k) == (1, 0) else 'mark', 5.665 + i * .011, 3.545 + k * .017, y + .013, 20)
    lathe('Rb_ring', [(.0095, 0), (.0145, 0), (.0145, .0009), (.0095, .0009), (.0095, 0)], 'mark', 5.676, 3.505, y + .013, 40)
    # провод торшера уходит за штору
    tube('Cord', [(3.12, .012, 4.70), (3.15, .0035, 4.76), (3.24, .0035, 4.80), (3.30, .0035, 4.86), (3.32, .0035, 4.96), (3.22, .03, 4.985), (3.18, .22, 4.99)], .003, 'cable_black')
    put('Socket_Lamp', mine('socket_double'), 3.12, 4.998, face=(0, -1))
    lathe('TV_led', [(0, 0), (.0016, 0), (.0016, .0004), (0, .0004)], 'led_green', 5.925, 3.0, .93, 16)


MAT['napkin'] = fabric('napkin', 'rough_linen', '#A89A86', .3, .0010, 2.5, contrast=1.5)
MAT['crumb'] = plain('crumb', '#B9783A', .85, .3)


def table_bits():
    """Салфетка, сложенная втрое, и крошки вокруг круассана."""
    from mathutils import noise
    from mathutils.bvhtree import BVHTree
    w, L_, r, P = .105, .225, .0024, []
    for lay in range(3):                                             # змейка в разрезе: слой, сгиб, слой
        h = .0012 + lay * 2 * r; d = 1 if lay % 2 == 0 else -1
        for t in np.linspace(0, 1, 26):
            P.append((d * (t - .5) * (w - lay * .003), h))
        if lay < 2:
            for t in np.linspace(-math.pi / 2, math.pi / 2, 8)[1:-1]:
                P.append((d * (w / 2 - lay * .0015 + r * math.cos(t)), h + r + r * math.sin(t)))
    n, V_, F_ = 48, [], []
    for j in range(n + 1):
        y = (j / n - .5) * L_
        for k, (u, h) in enumerate(P):
            q = noise.noise(Vector((u * 16, y * 16, 4))) * .0016 + noise.noise(Vector((u * 45, y * 45, k * .02))) * .0006
            V_.append((u - .262 + .004 * noise.noise(Vector((y * 9, h * 200, 1))), y + .02 * u + .002 * noise.noise(Vector((u * 20, h * 300, 2))), h + max(0, h - .001) / .011 * (q + .0014)))
    m_ = len(P)
    for j in range(n):
        for k in range(m_ - 1):
            i = j * m_ + k; F_.append((i, i + 1, i + 1 + m_, i + m_))
    me = bpy.data.meshes.new('Napkin'); me.from_pydata(V_, [], F_); me.polygons.foreach_set('use_smooth', [True] * len(F_)); me.materials.append(MAT['napkin'])
    for o in put('Napkin', [me], td['x'], td['z'], y=td['y'] + .0004, face=td['face'], yaw=9):
        q = o.modifiers.new('s', 'SOLIDIFY'); q.thickness, q.offset = .0009, 0
    pl = [m for m in g7('TableDecor')]
    trees = [BVHTree.FromPolygons([v.co for v in m.vertices], [tuple(p.vertices) for p in m.polygons]) for m in pl]
    v, f = [], []
    for _ in range(46):
        t, rr = RNG.uniform(0, 2 * math.pi), .035 + .075 * RNG.beta(1.3, 1.8)
        x, y = rr * math.cos(t), rr * math.sin(t)
        hit = [h[0].z for h in (b.ray_cast(Vector((x, y, .3)), Vector((0, 0, -1))) for b in trees) if h[0]]
        if not hit:
            continue
        s = .0005 + .0016 * RNG.beta(1.2, 3.5); b0 = len(v); z = max(hit) + s * .35
        for c in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, .6), (0, 0, -.5)):
            j = RNG.uniform(.6, 1.35, 3); v.append((x + c[0] * s * j[0], y + c[1] * s * j[1], z + c[2] * s * j[2]))
        f += [tuple(b0 + i for i in q) for q in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5))]
    me = bpy.data.meshes.new('Crumbs'); me.from_pydata(v, [], f); me.materials.append(MAT['crumb'])
    put('Crumbs', [me], td['x'], td['z'], y=td['y'], face=td['face'])


def window_bits():
    """Створки с внутренней рамой, уплотнителем и ручкой — вместо голого профиля."""
    y0, y1, s = .045, 2.535, .044
    for i, (xa, xb) in enumerate(((.565, 1.665), (1.735, 2.835), (3.365, 4.465), (4.535, 5.635))):
        for k, (x, y) in enumerate((((xa, xa + s), (y0, y1)), ((xb - s, xb), (y0, y1)), ((xa + s, xb - s), (y0, y0 + s)), ((xa + s, xb - s), (y1 - s, y1)))):
            box('Sash_%d%d' % (i, k), x, y, (5.046, 5.090), 'metal_black', .003)
        g_ = .004
        for k, (x, y) in enumerate((((xa + s, xa + s + g_), (y0 + s, y1 - s)), ((xb - s - g_, xb - s), (y0 + s, y1 - s)), ((xa + s, xb - s), (y0 + s, y0 + s + g_)), ((xa + s, xb - s), (y1 - s - g_, y1 - s)))):
            box('Gasket_%d%d' % (i, k), x, y, (5.070, 5.093), 'gasket', .0005)
        hx = xb - s / 2 if i % 2 else xa + s / 2
        if i == 1:
            hx = xb - s / 2
        if i == 2:
            hx = xa + s / 2
        box('HPlate_%d' % i, (hx - .0135, hx + .0135), (1.00, 1.125), (5.038, 5.047), 'black_metal', .003)
        tube('HNeck_%d' % i, [(hx, 1.085, 5.045), (hx, 1.085, 5.024), (hx, 1.085, 5.004)], .0075, 'black_metal')
        box('HLever_%d' % i, (hx - .0095, hx + .0095), (.955, 1.098), (4.990, 5.004), 'black_metal', .005)


def tree_shadow(x=-1.0, z=11.0, y=.6, yaw=0):
    """Липа во дворе: в кадр не попадает, но от неё на тюль и пол ложится живая тень листвы."""
    T = imp(os.path.join(INBOX, 'blender_v9', 'veg', 'tree_linden_6m.glb'))
    for me in T:                                                     # крона реже: солнце проходит сквозь листву
        k = [i for i, m in enumerate(me.materials) if m and m.name.startswith('leaf_linden_1')]
        if k:
            b = bmesh.new(); b.from_mesh(me); bmesh.ops.delete(b, geom=[f for f in b.faces if f.material_index in k], context='FACES'); b.to_mesh(me); b.free()
    for o in put('TreeShade', T, x, z, y=y, yaw=yaw):
        o.visible_camera = o.visible_diffuse = o.visible_glossy = o.visible_transmission = False


if 'floor' not in NO:
    parquet()
if 'rug' not in NO:
    rug_pile()
weave('abo_sofa_chaise_beige', tile=.36, dist=.0006, amt=.07)
weave(J['armchair']['model'], tile=.30, dist=.0009, amt=.1, sheen=.3)
weave('abo_floorlamp_linen', tile=.4, dist=.0002, amt=.06, sheen=0)
leafy('pachira_aquatica_01', 'leaves')
leafy('potted_plant_04', '', .15)
tone('croissant', .74, 1.12)
kitchen_bits(); living_bits(); window_bits(); table_bits()
if 'tree' not in NO:
    tree_shadow(float(a.get('tree_x', -1.0)), float(a.get('tree_z', 11.0)), float(a.get('tree_y', .6)))
