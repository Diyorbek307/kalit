# -*- coding: utf-8 -*-
"""Помощники материалов: дерево, камень, штукатурка, ткань из фото. Выполняется внутри kalit_apartment.py после расстановки и света.
Референсы: орех + зелёный камень + оливковый велюр + бордовый стол, потолок в двух уровнях, тёплый контрастный свет."""
V4 = lambda k, m='diff': os.path.join(INBOX, 'surfaces_v4', k, '%s_%s.jpg' % (k, m))
AF = lambda k, d: float(a.get(k, d))


def swap(prefix, table):
    """Меняет материалы у объектов по началу имени; меш общий у копий — берём свою копию."""
    n = 0
    for o in bpy.data.objects:
        if o.type in ('MESH', 'CURVE') and o.name.startswith(prefix):
            for i, m in enumerate(o.data.materials):
                new = table.get(m.name.split('.')[0]) if m else None
                if new is None and '*' in table:
                    new = table['*']
                if new is not None:
                    o.data.materials[i] = new; n += 1
    if not n:
        print('ПУСТО: swap', prefix)


def texco(g, tile, rot=0, box_=False, island=False):
    """Развёртка в метрах (или по габаритам); island — каждая деталь берёт свой кусок рисунка."""
    tc, mp = g.add('ShaderNodeTexCoord'), g.add('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / tile,) * 3; mp.inputs['Rotation'].default_value[2] = math.radians(rot)
    g.link(tc.outputs['Object' if box_ else 'UV'], mp.inputs[0])
    if not island:
        return mp.outputs[0], None
    ge, cb, ad = g.add('ShaderNodeNewGeometry'), g.add('ShaderNodeCombineXYZ'), g.add('ShaderNodeVectorMath', operation='ADD')
    r = ge.outputs['Random Per Island']
    g.link(g.math('MULTIPLY', r, 7.31), cb.inputs[0]); g.link(g.math('MULTIPLY', r, 3.77), cb.inputs[1])
    g.link(mp.outputs[0], ad.inputs[0]); g.link(cb.outputs[0], ad.inputs[1])
    return ad.outputs[0], r


def pic(g, path, uv, data=False, box_=False, mx=None):
    c = g.tex(path, uv, data, mx)
    if box_:
        c.node.projection, c.node.projection_blend = 'BOX', .2
    return c


def tint(g, c, mul, sat=1.0, gamma=1.0):
    """Приводит фото к нужному тону: контраст рисунка, насыщенность, множитель в линейном цвете."""
    ga, hs, mu = g.add('ShaderNodeGamma'), g.add('ShaderNodeHueSaturation'), g.add('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY')
    ga.inputs[1].default_value = gamma; hs.inputs['Saturation'].default_value = sat
    mu.inputs[0].default_value = 1; mu.clamp_result = False; mu.inputs[7].default_value = (*mul, 1)
    g.link(c, ga.inputs[0]); g.link(ga.outputs[0], hs.inputs['Color']); g.link(hs.outputs[0], mu.inputs[6])
    return mu.outputs[2], hs


def wood(name, key, tile, mul, rot=0, sat=1.0, gamma=1.0, r=(.3, .5), ns=.6, box_=False, island=True, coat=0.0, vary=.16):
    g = N(name); p = g.add('ShaderNodeBsdfPrincipled'); uv, rnd = texco(g, tile, rot, box_, island)
    c, hs = tint(g, pic(g, V4(key), uv, box_=box_), mul, sat, gamma)
    if rnd is not None:
        g.link(mapr(g, rnd, 1 - vary, 1 + vary * .6), hs.inputs['Value'])
    g.link(c, p.inputs['Base Color'])
    g.link(mapr(g, pic(g, V4(key, 'rough'), uv, True, box_, 2048), *r), p.inputs['Roughness'])
    if box_:
        bw, bp = g.add('ShaderNodeRGBToBW'), g.add('ShaderNodeBump'); g.link(c, bw.inputs[0]); g.link(bw.outputs[0], bp.inputs['Height'])
        bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = .6, .0004; g.link(bp.outputs[0], p.inputs['Normal'])
    else:
        nm = g.add('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = ns
        g.link(pic(g, V4(key, 'nor_gl'), uv, True, mx=2048), nm.inputs['Color']); g.link(nm.outputs[0], p.inputs['Normal'])
    p.inputs['Coat Weight'].default_value, p.inputs['Coat Roughness'].default_value = coat, .12
    g.link(p.outputs[0], g.out.inputs[0])
    return g.m


def stone(name, key, tile, mul=(1, 1, 1), rot=0, sat=1.0, gamma=1.0, r=(.08, .24), nor=None, ns=.4, smear=.05):
    g = N(name); p = g.add('ShaderNodeBsdfPrincipled'); uv, _ = texco(g, tile, rot)
    g.link(tint(g, pic(g, V4(key), uv), mul, sat, gamma)[0], p.inputs['Base Color'])
    u2, _ = texco(g, .9, 17)
    g.link(g.math('ADD', mapr(g, pic(g, V4(key, 'rough'), uv, True, mx=2048), *r), g.math('MULTIPLY', pic(g, SMG, u2, True), smear)), p.inputs['Roughness'])
    if nor:
        nm = g.add('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = ns
        g.link(pic(g, V4(key, 'nor_gl'), uv, True, mx=2048), nm.inputs['Color']); g.link(nm.outputs[0], p.inputs['Normal'])
    g.link(p.outputs[0], g.out.inputs[0])
    return g.m


def lime(name, dark, light_, tile=2.6, bump=.0011, grain=.2, amp=1.0):
    """Декоративная штукатурка: два близких тона мазками, рельеф кисти и мелкое зерно."""
    g = N(name); p = g.add('ShaderNodeBsdfPrincipled'); uv, _ = texco(g, tile)
    m = pic(g, V4('limewash', 'mask'), uv, True); mx = g.add('ShaderNodeMix', data_type='RGBA')
    mr = g.add('ShaderNodeMapRange'); mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = .5 - .3 / amp, .5 + .3 / amp
    g.link(m, mr.inputs['Value']); g.link(mr.outputs[0], mx.inputs[0])
    mx.inputs[6].default_value, mx.inputs[7].default_value = lin(dark), lin(light_); g.link(mx.outputs[2], p.inputs['Base Color'])
    nm, bp = g.add('ShaderNodeNormalMap'), g.add('ShaderNodeBump'); u2, _ = texco(g, 1.7, 40)
    nm.inputs['Strength'].default_value = grain; g.link(pic(g, V4('Plaster001', 'nor_gl'), u2, True), nm.inputs['Color'])
    g.link(nm.outputs[0], bp.inputs['Normal']); g.link(pic(g, V4('limewash', 'height'), uv, True), bp.inputs['Height'])
    bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = 1, bump; g.link(bp.outputs[0], p.inputs['Normal'])
    g.link(mapr(g, m, .92, .68), p.inputs['Roughness']); p.inputs['Specular IOR Level'].default_value = .3
    g.link(p.outputs[0], g.out.inputs[0])
    return g.m


def cloth4(name, key, tile, color=None, sat=1.0, val=1.0, bump=.0006, sheen=.3, sr=.5, rough=.9, nap=0.0, gray=None):
    """Ткань из фото v4. color — перекрасить (рисунок нитей в серых), gray — средняя яркость фото; nap — примятый ворс пятнами."""
    g = N(name); p, bp, bw = g.add('ShaderNodeBsdfPrincipled'), g.add('ShaderNodeBump'), g.add('ShaderNodeRGBToBW')
    uv, _ = texco(g, tile, box_=True); c = pic(g, V4(key), uv, box_=True, mx=2048); g.link(c, bw.inputs[0])
    hs = g.add('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value, hs.inputs['Value'].default_value = sat, val
    if color:
        mu = g.add('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); mu.inputs[0].default_value = 1; mu.clamp_result = False; mu.inputs[7].default_value = lin(color)
        g.link(g.math('POWER', g.math('MULTIPLY', bw.outputs[0], 1 / gray), 1.6), mu.inputs[6]); g.link(mu.outputs[2], hs.inputs['Color'])
    else:
        g.link(c, hs.inputs['Color'])
    if nap:
        nz, tc = g.add('ShaderNodeTexNoise'), g.add('ShaderNodeTexCoord'); nz.inputs['Scale'].default_value, nz.inputs['Detail'].default_value, nz.inputs['Distortion'].default_value = 5, 4, .8
        g.link(tc.outputs['Object'], nz.inputs['Vector'])
        k = g.add('ShaderNodeMapRange'); k.inputs[1].default_value, k.inputs[2].default_value, k.inputs[3].default_value, k.inputs[4].default_value = .35, .65, val * (1 - nap), val * (1 + nap)
        g.link(nz.outputs[0], k.inputs[0]); g.link(k.outputs[0], hs.inputs['Value'])
    g.link(hs.outputs[0], p.inputs['Base Color']); g.link(bw.outputs[0], bp.inputs['Height'])
    bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = 1, bump; g.link(bp.outputs[0], p.inputs['Normal'])
    p.inputs['Roughness'].default_value, p.inputs['Specular IOR Level'].default_value = rough, .2
    p.inputs['Sheen Weight'].default_value, p.inputs['Sheen Roughness'].default_value = sheen, sr
    ti = g.add('ShaderNodeMix', data_type='RGBA'); ti.inputs[0].default_value = .35; ti.inputs[7].default_value = (1, 1, .92, 1)
    g.link(hs.outputs[0], ti.inputs[6]); g.link(ti.outputs[2], p.inputs['Sheen Tint'])
    g.link(p.outputs[0], g.out.inputs[0])
    return g.m


def glaze(name, body, rim):
    """Реактивная глазурь: цвет собирается в потёках, по кромке прогорает до глины."""
    g = N(name); p, nz, tc, sp = (g.add('ShaderNode' + k) for k in ('BsdfPrincipled', 'TexNoise', 'TexCoord', 'SeparateXYZ'))
    nz.inputs['Scale'].default_value, nz.inputs['Detail'].default_value, nz.inputs['Distortion'].default_value = 26, 6, 1.2
    g.link(tc.outputs['Object'], nz.inputs['Vector']); mx = g.add('ShaderNodeMix', data_type='RGBA')
    k = g.add('ShaderNodeMapRange'); k.inputs[1].default_value, k.inputs[2].default_value = .38, .68; g.link(nz.outputs[0], k.inputs[0]); g.link(k.outputs[0], mx.inputs[0])
    mx.inputs[6].default_value, mx.inputs[7].default_value = lin(body), lin(rim); g.link(mx.outputs[2], p.inputs['Base Color'])
    g.link(mapr(g, k.outputs[0], .18, .42), p.inputs['Roughness'])
    bp = g.add('ShaderNodeBump'); bp.inputs['Distance'].default_value = .0008; g.link(nz.outputs[0], bp.inputs['Height']); g.link(bp.outputs[0], p.inputs['Normal'])
    p.inputs['Coat Weight'].default_value, p.inputs['Coat Roughness'].default_value = .6, .06; g.link(p.outputs[0], g.out.inputs[0])
    return g.m


