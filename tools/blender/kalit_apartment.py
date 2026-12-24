# -*- coding: utf-8 -*-
"""Квартира Kalit (гостиная + кухня) в Blender/Cycles: собирает сцену из моделей проекта и сохраняет .blend.
Запуск: run.ps1 kalit_apartment.py <лог> out=<файл.blend>
План: x вдоль кухни, z к окнам, y вверх (метры) → Blender: (x, −z, y). Unreal-файлы только читаются."""
import bpy, sys, math, os, json, time, glob
import numpy as np
from mathutils import Vector, Matrix

a = dict(x.split('=', 1) for x in sys.argv[sys.argv.index('--') + 1:])
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
INBOX = os.path.join(ROOT, 'assets-inbox')
UE = r'C:\Users\USER\Documents\Unreal Projects\KalitShowroom'
SM, TX = os.path.join(UE, 'SourceModels'), os.path.join(UE, 'SourceTextures', 'interior')
T0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def lin(h):
    h = h.lstrip('#')
    f = lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    return tuple(f(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (1.0,)


# ------------------------------------------------------------------ материалы
IMG = {}


def img(path, data=False, mx=None):
    k = (path, data)
    if k not in IMG:
        if not os.path.exists(path):
            raise FileNotFoundError(path)
        i = bpy.data.images.load(path)
        i.colorspace_settings.name = 'Non-Color' if data else 'sRGB'
        if mx and max(i.size) > mx:
            i.scale(int(i.size[0] * mx / max(i.size)), int(i.size[1] * mx / max(i.size)))
        IMG[k] = i
    return IMG[k]


def s4(sid, k):
    return os.path.join(INBOX, 'surfaces_4k', sid, '%s_%s_4k.jpg' % (sid, k))


class N:
    """Короткая запись графа материала."""
    def __init__(self, name):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.t.nodes.clear()
        self.out = self.add('ShaderNodeOutputMaterial')

    def add(self, cls, **kw):
        n = self.t.nodes.new(cls)
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def link(self, s, d):
        self.t.links.new(s, d)

    def math(self, op, x, y=None):
        n = self.add('ShaderNodeMath', operation=op)
        for i, v in enumerate((x, y)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                self.link(v, n.inputs[i])
        return n.outputs[0]

    def uv(self, tile, rot=0.0):
        tc = self.add('ShaderNodeTexCoord')
        mp = self.add('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (1 / tile, 1 / tile, 1)
        mp.inputs['Rotation'].default_value[2] = math.radians(rot)
        self.link(tc.outputs['UV'], mp.inputs['Vector'])
        return mp.outputs[0]

    def tex(self, path, uv, data=False, mx=None):
        n = self.add('ShaderNodeTexImage')
        n.image = img(path, data, mx)
        if uv is not None:
            self.link(uv, n.inputs['Vector'])
        return n.outputs['Color']


def mapr(g, v, lo, hi):
    n = g.add('ShaderNodeMapRange')
    n.inputs['To Min'].default_value, n.inputs['To Max'].default_value = lo, hi
    g.link(v, n.inputs['Value'])
    return n.outputs[0]


def normal(g, nor, strength, bevel):
    """Карта нормалей + скруглённые кромки (узел Bevel): на острых углах мебели появляется живой блик."""
    if a.get('bevel') != '1':      # узел Bevel требует отдельного ядра OptiX: компиляция не помещается в 16 ГБ памяти
        bevel = 0
    out = None
    if nor is not None and strength > 0:
        nm = g.add('ShaderNodeNormalMap')
        nm.inputs['Strength'].default_value = strength
        g.link(nor, nm.inputs['Color'])
        out = nm.outputs[0]
    if bevel:
        b = g.add('ShaderNodeBevel', samples=6)
        b.inputs['Radius'].default_value = bevel
        if out is None:
            return b.outputs[0]
        geo = g.add('ShaderNodeNewGeometry')
        d = g.add('ShaderNodeVectorMath', operation='SUBTRACT')
        g.link(b.outputs[0], d.inputs[0]); g.link(geo.outputs['Normal'], d.inputs[1])
        s = g.add('ShaderNodeVectorMath', operation='ADD')
        g.link(out, s.inputs[0]); g.link(d.outputs[0], s.inputs[1])
        n = g.add('ShaderNodeVectorMath', operation='NORMALIZE')
        g.link(s.outputs[0], n.inputs[0])
        out = n.outputs[0]
    return out


def surf(name, color='#FFFFFF', diff=None, nor=None, rough=None, tile=1.0, r=(.4, .6), ns=1.0, metal=0.0, bevel=.0015,
         rot=0.0, gain=1.0, sat=1.0, coat=0.0, spec=.5, sheen=0.0, vary=0.0, mx=None):
    g = N(name)
    p = g.add('ShaderNodeBsdfPrincipled')
    uv = g.uv(tile, rot) if (diff or nor or rough) else None
    c = lin(color)
    if diff:
        hs = g.add('ShaderNodeHueSaturation')
        hs.inputs['Saturation'].default_value, hs.inputs['Value'].default_value = sat, gain
        g.link(g.tex(diff, uv, mx=mx), hs.inputs['Color'])
        mu = g.add('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY')
        mu.inputs[0].default_value = 1
        mu.inputs[7].default_value = c
        g.link(hs.outputs[0], mu.inputs[6])
        cs = mu.outputs[2]
    else:
        rgb = g.add('ShaderNodeRGB')
        rgb.outputs[0].default_value = c
        cs = rgb.outputs[0]
    if vary:                       # крупная мягкая неровность тона: стены и ткани не выглядят залитыми
        nz = g.add('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value, nz.inputs['Detail'].default_value = 1.3, 3
        tc = g.add('ShaderNodeTexCoord')
        g.link(tc.outputs['Object'], nz.inputs['Vector'])
        hv = g.add('ShaderNodeHueSaturation')
        g.link(mapr(g, nz.outputs[0], 1 - vary, 1 + vary), hv.inputs['Value'])
        g.link(cs, hv.inputs['Color'])
        cs = hv.outputs[0]
    g.link(cs, p.inputs['Base Color'])
    if rough:
        g.link(mapr(g, g.tex(rough, uv, True, mx), *r), p.inputs['Roughness'])
    else:
        p.inputs['Roughness'].default_value = sum(r) / 2
    nn = normal(g, g.tex(nor, uv, True, mx) if nor else None, ns, bevel)
    if nn is not None:
        g.link(nn, p.inputs['Normal'])
    p.inputs['Metallic'].default_value = metal
    p.inputs['Specular IOR Level'].default_value = spec
    p.inputs['Coat Weight'].default_value = coat
    p.inputs['Coat Roughness'].default_value = .08
    if sheen:
        p.inputs['Sheen Weight'].default_value, p.inputs['Sheen Roughness'].default_value = sheen, .4
        g.link(cs, p.inputs['Sheen Tint'])
    g.link(p.outputs[0], g.out.inputs[0])
    return g.m


def thin_glass(name, tint=(.95, .975, .965, 1)):
    g = N(name)
    lp, mix, tr, gl, fr = (g.add('ShaderNode' + k) for k in ('LightPath', 'MixShader', 'BsdfTransparent', 'BsdfGlossy', 'Fresnel'))
    gl.inputs['Roughness'].default_value = 0
    fr.inputs['IOR'].default_value = 1.45
    tr.inputs['Color'].default_value = tint
    g.link(g.math('MULTIPLY', fr.outputs[0], g.math('SUBTRACT', 1, lp.outputs['Is Shadow Ray'])), mix.inputs[0])
    g.link(tr.outputs[0], mix.inputs[1]); g.link(gl.outputs[0], mix.inputs[2]); g.link(mix.outputs[0], g.out.inputs[0])
    return g.m


def curtain(name, color, through, open_=0.0, tile=.35, ns=.6):
    """Ткань на просвет: часть света проходит рассеянно, у тюля ещё и сквозь переплетение нитей."""
    g = N(name)
    tc, mp, bp, bw, xyz = (g.add('ShaderNode' + k) for k in ('TexCoord', 'Mapping', 'Bump', 'RGBToBW', 'SeparateXYZ'))
    mp.inputs['Scale'].default_value = (1 / tile,) * 3
    g.link(tc.outputs['Object'], mp.inputs[0]); g.link(tc.outputs['Object'], xyz.inputs[0])
    c = g.tex(s4('rough_linen', 'diff'), mp.outputs[0], mx=2048); c.node.projection, c.node.projection_blend = 'BOX', .3
    g.link(c, bw.inputs[0]); g.link(bw.outputs[0], bp.inputs['Height'])
    bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = 1, .0006 * ns
    hem = g.math('LESS_THAN', xyz.outputs[2], .085)                                         # подгибка: ткань вдвое, плотнее
    seam = g.math('LESS_THAN', g.math('ABSOLUTE', g.math('SUBTRACT', xyz.outputs[2], .086)), .0011)   # строчка
    dash = g.math('LESS_THAN', g.math('FRACT', g.math('MULTIPLY', xyz.outputs[0], 210)), .62)
    k = g.math('MULTIPLY', g.math('MULTIPLY', bw.outputs[0], 2.5), g.math('SUBTRACT', 1, g.math('MULTIPLY', g.math('MULTIPLY', seam, dash), .4)))
    mu = g.add('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); mu.inputs[0].default_value = 1; mu.inputs[7].default_value = lin(color)
    g.link(k, mu.inputs[6])
    d, t, m1 = g.add('ShaderNodeBsdfDiffuse'), g.add('ShaderNodeBsdfTranslucent'), g.add('ShaderNodeMixShader')
    for x in (d, t):
        g.link(mu.outputs[2], x.inputs['Color'])
        g.link(bp.outputs[0], x.inputs['Normal'])
    m1.inputs[0].default_value = through
    g.link(d.outputs[0], m1.inputs[1]); g.link(t.outputs[0], m1.inputs[2])
    last = m1
    if open_:
        tr, m2, lw = g.add('ShaderNodeBsdfTransparent'), g.add('ShaderNodeMixShader'), g.add('ShaderNodeLayerWeight')
        lw.inputs['Blend'].default_value = .35       # вдоль складки нитей больше — тюль плотнее
        o_ = g.math('MULTIPLY', g.math('SUBTRACT', 1, lw.outputs['Facing']), g.math('MULTIPLY', g.math('SUBTRACT', 1.95, g.math('MULTIPLY', bw.outputs[0], 2.4)), open_))
        g.link(g.math('MULTIPLY', o_, g.math('SUBTRACT', 1, g.math('MULTIPLY', hem, .75))), m2.inputs[0])
        g.link(m1.outputs[0], m2.inputs[1]); g.link(tr.outputs[0], m2.inputs[2])
        last = m2
    g.link(last.outputs[0], g.out.inputs[0])
    return g.m


def glow(name, color, strength, cam=None):
    """Светящаяся поверхность; cam — яркость для глаза отдельно от света в комнату."""
    g = N(name)
    e = g.add('ShaderNodeEmission')
    e.inputs[0].default_value = lin(color)
    if cam is None:
        e.inputs[1].default_value = strength
    else:
        lp = g.add('ShaderNodeLightPath')
        g.link(mapr(g, lp.outputs['Is Camera Ray'], strength, cam), e.inputs[1])
    g.link(e.outputs[0], g.out.inputs[0])
    return g.m


def fabric(name, tex, color, tile, bump=.0006, gain=1.6, box=True, sheen=.25, contrast=1.0):
    """Плотная ткань: рисунок нитей берём из фото (в серых тонах), цвет свой. box — без развёртки, по габаритам модели."""
    g = N(name)
    p, bp = g.add('ShaderNodeBsdfPrincipled'), g.add('ShaderNodeBump')
    tc, mp = g.add('ShaderNodeTexCoord'), g.add('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / tile,) * 3
    g.link(tc.outputs['Object' if box else 'UV'], mp.inputs[0])
    c = g.tex(s4(tex, 'diff'), mp.outputs[0], mx=2048)
    if box:
        c.node.projection, c.node.projection_blend = 'BOX', .25
    bw, bc = g.add('ShaderNodeRGBToBW'), g.add('ShaderNodeBrightContrast')
    g.link(c, bc.inputs[0]); bc.inputs['Contrast'].default_value = contrast - 1
    g.link(bc.outputs[0], bw.inputs[0])
    mu = g.add('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); mu.inputs[0].default_value = 1; mu.inputs[7].default_value = lin(color)
    g.link(g.math('MULTIPLY', bw.outputs[0], gain), mu.inputs[6]); g.link(mu.outputs[2], p.inputs['Base Color'])
    bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = 1, bump
    g.link(bw.outputs[0], bp.inputs['Height']); g.link(bp.outputs[0], p.inputs['Normal'])
    p.inputs['Roughness'].default_value, p.inputs['Specular IOR Level'].default_value = .92, .15
    p.inputs['Sheen Weight'].default_value, p.inputs['Sheen Roughness'].default_value = sheen, .5
    g.link(mu.outputs[2], p.inputs['Sheen Tint'])
    g.link(p.outputs[0], g.out.inputs[0])
    return g.m


def opal(name, strength):
    """Молочное стекло плафона: ровно светится, по краю блик."""
    g = N(name)
    p = g.add('ShaderNodeBsdfPrincipled')
    p.inputs['Base Color'].default_value = (.86, .85, .82, 1)
    p.inputs['Roughness'].default_value = .08
    p.inputs['Emission Color'].default_value = lin('#FFE3C2')
    lw = g.add('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .5      # к краю шара темнее: виден объём, а не белый кружок
    g.link(mapr(g, lw.outputs['Facing'], strength, strength * .28), p.inputs['Emission Strength'])
    p.inputs['Coat Weight'].default_value, p.inputs['Coat Roughness'].default_value = 1, .03
    g.link(p.outputs[0], g.out.inputs[0])
    return g.m


V = lambda f: os.path.join(TX, f)
SMG = V('v7_smudge_rough.jpg')
stu, oakN, parN, tedN, flN, linN = (dict(nor=s4(k, 'nor_gl'), rough=s4(k, 'rough')) for k in
                                    ('white_stucco', 'oak_veneer_01', 'herringbone_parquet', 'curly_teddy_natural', 'knitted_fleece', 'rough_linen'))


def plain(name, color, r0, r1, tile=.6, **kw):
    return surf(name, color, rough=SMG, tile=tile, r=(r0, r1), **kw)


trav = dict(diff=V('v7_travertine_diff.jpg'), nor=V('v7_travertine_nor_gl.png'), rough=V('v7_travertine_rough.jpg'))
MAT = {
    'floor': surf('floor', diff=V('v7_floor_diff.jpg'), tile=3.4, r=(.2, .42), ns=.9, bevel=0, **parN),
    'oak': surf('oak', diff=V('v7_oak_diff.jpg'), tile=1.3, r=(.4, .66), ns=.7, **oakN),
    'smoked': surf('smoked', diff=V('v7_smoked_diff.jpg'), tile=1.3, r=(.34, .58), ns=.7, gain=float(a.get('smoked', '1.35')), **oakN),
    'travertine': surf('travertine', tile=1.9, r=(.2, .6), ns=.8, **trav),
    'stone_out': surf('stone_out', '#A3A2A0', tile=2.5, r=(.6, .9), ns=.8, bevel=0, **trav),
    'plaster': surf('plaster', '#EDEAE4', tile=2.4, r=(.8, .95), ns=.22, vary=.012, bevel=0, **stu),
    'ceiling': surf('ceiling', '#F4F3F0', tile=2.4, r=(.9, .97), ns=.06, bevel=0, **stu),
    'plaster_smooth': plain('plaster_smooth', '#F2F1EE', .6, .75),
    'cabinet': plain('cabinet', '#E8E6E1', .42, .56, 1.5),
    'metal_black': plain('metal_black', '#1C1D1F', .3, .55, .5),
    'gunmetal': plain('gunmetal', '#4A4743', .18, .42, .25, metal=1),
    'steel': plain('steel', '#C3C5C7', .27, .285, .8, metal=1),
    'brass': plain('brass', '#BC9A63', .18, .42, .25, metal=1),
    'black_glass': plain('black_glass', '#07080A', .02, .12, .45),
    'screen': plain('screen', '#050607', .05, .14, .9),
    'bottle': plain('bottle', '#17200F', .02, .08, .3),
    'mark': plain('mark', '#8E8F90', .4, .5),
    'paper': plain('paper', '#EFEBE3', .8, .9),
    'soil': surf('soil', '#33281F', tile=.2, r=(.9, 1), ns=2.0, bevel=0, **stu),
    'ceramic_white': surf('ceramic_white', '#E9E6DF', nor=stu['nor'], rough=SMG, tile=.45, r=(.25, .45), ns=.3, bevel=0),
    'ceramic_dark': surf('ceramic_dark', '#35322F', nor=stu['nor'], rough=SMG, tile=.45, r=(.4, .68), ns=.35, bevel=0),
    'ceramic_sand': surf('ceramic_sand', '#BFB29F', nor=stu['nor'], rough=SMG, tile=.45, r=(.5, .8), ns=.35, bevel=0),
    'rug': surf('rug', '#CDC7BC', tile=.45, r=(.85, 1), ns=1.3, sheen=.4, bevel=0, **flN),
    'linen_curtain': curtain('linen_curtain', '#8C7F70', .34, tile=.34, ns=1.2),
    'sheer': curtain('sheer', '#F9F4E9', .55, .42, .22, ns=.5),
    'glass': thin_glass('glass'),
    'lemon_scan': surf('lemon_scan', diff=os.path.join(INBOX, 'polyhaven/lemon/textures/lemon_diff_2k.jpg'),
                       nor=os.path.join(INBOX, 'polyhaven/lemon/textures/lemon_nor_gl_2k.jpg'), r=(.38, .42), bevel=0),
    'led': glow('led', '#FFD9A8', float(a.get('led', '5'))),
    # своя фурнитура (assets-inbox/blender_v9)
    'paint_white': plain('paint_white', '#F3F2EF', .45, .6),
    'plastic_white': plain('plastic_white', '#F1F0EC', .28, .4),
    'plastic_dark': plain('plastic_dark', '#2B2B2C', .4, .5),
    'baffle_black': plain('baffle_black', '#0C0C0D', .5, .7),
    'black_metal': plain('black_metal', '#1A1B1D', .32, .5, .5),
    'cable_black': plain('cable_black', '#141414', .6, .7),
    'brass_brushed': plain('brass_brushed', '#B8975F', .22, .42, .25, metal=1),
    'steel_brushed': plain('steel_brushed', '#C3C5C7', .2, .4, .3, metal=1),
    'led_warm': glow('led_warm', '#FFE2BF', 0, 18),
    'led_down': glow('led_down', '#FFE2BF', 14, 14),
    'led_green': glow('led_green', '#54D26A', 0, 2),
    'opal_glass': opal('opal_glass', float(a.get('opal', '.85'))),
    'glass_clear': None, 'water': None, 'glass_smoke': None,
    'walnut_dark': surf('walnut_dark', diff=V('v7_smoked_diff.jpg'), tile=.8, r=(.35, .55), ns=.5, **oakN),
    'oak_natural': surf('oak_natural', diff=V('v7_oak_diff.jpg'), tile=1.0, r=(.4, .6), ns=.6, **oakN),
    'ceramic_matte': plain('ceramic_matte', '#D9D3C8', .55, .7),
    'candle': plain('candle', '#EFE6D6', .4, .5),
    'throw_wool': fabric('throw_wool', 'waffle_pique_cotton', '#7C7064', .52, .0032, 2.6, box=False, contrast=1.5),
    'throw_fringe': plain('throw_fringe', '#7C7064', .9, 1),
    'rust_linen': fabric('rust_linen', 'rough_linen', '#5A5B3C', .42, .0016, 3.1, contrast=2.0),
    'rug_bind': fabric('rug_bind', 'rough_linen', '#A89A84', .4, .0007, 1.7),
    'baffle_light': plain('baffle_light', '#ECE8E0', .35, .45),
    'screen_black': plain('screen_black', '#08090A', .06, .12),
    'door_white': plain('door_white', '#EDEBE6', .38, .5, 1.5),
    'plaster_art': surf('plaster_art', '#E6DECF', tile=.8, r=(.8, .95), ns=.5, bevel=0, **stu),
    'gasket': plain('gasket', '#1A1A1A', .6, .7),
}


def real_glass(name, color, ior=1.45):
    g = N(name)
    b, tr, lp, mx = g.add('ShaderNodeBsdfGlass'), g.add('ShaderNodeBsdfTransparent'), g.add('ShaderNodeLightPath'), g.add('ShaderNodeMixShader')
    b.inputs['Color'].default_value = tr.inputs['Color'].default_value = color
    b.inputs['Roughness'].default_value, b.inputs['IOR'].default_value = 0, ior
    g.link(lp.outputs['Is Shadow Ray'], mx.inputs[0])
    g.link(b.outputs[0], mx.inputs[1]); g.link(tr.outputs[0], mx.inputs[2]); g.link(mx.outputs[0], g.out.inputs[0])
    return g.m


MAT['glass_clear'] = real_glass('glass_clear', (.96, .98, .97, 1))
MAT['water'] = real_glass('water', (.98, .99, 1, 1), 1.33)
MAT['glass_smoke'] = real_glass('glass_smoke', (.35, .32, .3, 1))

# ------------------------------------------------------------------ модели
LIB = {}


def imp(path, own=False, only=None):
    """glTF → список мешей с применёнными трансформами. own — свои модели: материалы по имени из MAT."""
    k = (path, tuple(only or ()))
    if k in LIB:
        return LIB[k]
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path, merge_vertices=False, import_shading='NORMALS')
    new = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    res = []
    for o in new:
        if o.type == 'MESH' and (not only or any(o.name.startswith(x) or o.data.name.startswith(x) for x in only)):
            me = o.data
            me.transform(o.matrix_world)
            if own:
                for i, m in enumerate(me.materials):
                    key = m.name.split('.')[0]
                    if MAT.get(key) is None:
                        print('НЕТ МАТЕРИАЛА', key, os.path.basename(path))
                    else:
                        me.materials[i] = MAT[key]
            res.append(me)
    names = [o.name for o in new if o.type == 'MESH']
    for o in new:
        bpy.data.objects.remove(o)
    if not res:
        print('ПУСТО', path, names)
    LIB[k] = res
    return res


def put(label, meshes, x, z, y=0.0, face=(0, 1), yaw=0.0, scale=1.0, roll=0.0, fit=False, anchor=None):
    """fit — как в Unreal: центр габаритов в (x, z), низ на высоте y; иначе ставит по началу координат модели."""
    ang = math.atan2(-face[1], face[0]) + math.pi / 2 - math.radians(yaw)
    R = Matrix.Rotation(ang, 4, 'Z')
    X = Matrix.Rotation(math.radians(roll), 4, 'X') @ Matrix.Scale(scale, 4)
    off = Vector((0, 0, 0))
    if fit:
        P = []
        for me in meshes:
            c = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get('co', c)
            P.append(c.reshape(-1, 3))
        P = np.concatenate(P)
        lo, hi = P.min(0).tolist(), P.max(0).tolist()
        C = [X @ Vector((u, v, w)) for u in (lo[0], hi[0]) for v in (lo[1], hi[1]) for w in (lo[2], hi[2])]
        lo2 = [min(c[i] for c in C) for i in range(3)]
        hi2 = [max(c[i] for c in C) for i in range(3)]
        cx, cy = (lo2[0] + hi2[0]) / 2, (lo2[1] + hi2[1]) / 2
        if anchor:
            cx, cy = anchor[0] / 100 * scale, -anchor[1] / 100 * scale
        off = Vector((-cx, -cy, -lo2[2]))
    M = Matrix.Translation((x, -z, y)) @ R @ Matrix.Translation(off) @ X
    out = []
    for i, me in enumerate(meshes):
        o = bpy.data.objects.new(label if len(meshes) == 1 else '%s_%d' % (label, i), me)
        o.matrix_world = M
        sc.collection.objects.link(o)
        out.append(o)
    return out


def find(model):
    for p in (os.path.join(SM, 'abo', model, model + '.glb'), os.path.join(SM, 'y3d', model, model + '.glb'),
              os.path.join(INBOX, 'polyhaven', model, model + '_2k.gltf')):
        if os.path.exists(p):
            return p
    raise FileNotFoundError(model)


g7 = lambda n: imp(os.path.join(SM, 'interior_v7', 'V7_%s.gltf' % n), own=True)
g1 = lambda n: imp(os.path.join(SM, 'interior', 'SM_%s.gltf' % n), own=True)
mine = lambda n: imp(os.path.join(INBOX, 'blender_v9', 'interior', n + '.glb'), own=True)
J = json.load(open(os.path.join(ROOT, 'unreal', 'furniture_slots_v8.json'), encoding='utf-8'))


def slot(label, c, x=None, z=None, face=None, **kw):
    return put(label, imp(find(c['model']), only=c.get('only')), c.get('x', x), c.get('z', z), y=c.get('y', 0) + c.get('dy', 0),
               face=face or c.get('face', (0, 1)), yaw=c.get('yaw', 0), scale=c.get('scale', 1), roll=c.get('roll', 0), fit=True,
               anchor=c.get('anchor'), **kw)


# --- оболочка, кухня, стена с ТВ
put('Shell', g1('Shell'), 0, 0)
put('KitchenRun', g7('KitchenRun'), 1.8, .31)
put('KitchenTall', g7('KitchenTall'), 3.64, .31)
put('KitchenDecor', g7('KitchenDecor'), 1.8, .31)
put('TVWall', g7('TVWall'), 5.975, 3.0, face=(-1, 0))
put('Island', g7('Island'), J['island']['x'], J['island']['z'])
put('LemonBowl', g7('LemonBowl'), J['island_decor']['x'], J['island_decor']['z'], y=.94)


def box(name, x, y, z, mat, bev=.0015):
    """Брусок по границам плана (x0,x1), (y0,y1), (z0,z1) с развёрткой в метрах и мягкой кромкой."""
    v = [(X, -Z, Y) for X in x for Y in y for Z in z]
    F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], F); me.validate()
    import bmesh
    b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free()
    uv = me.uv_layers.new(name='UVMap')
    for f in me.polygons:
        n = [abs(c) for c in f.normal]
        for li in f.loop_indices:
            c = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (c.x, c.y) if n[2] > .5 else (c.x, c.z) if n[1] > .5 else (c.y, c.z)
    me.materials.append(MAT[mat])
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    m = o.modifiers.new('b', 'BEVEL'); m.width, m.segments = bev, 3
    for f in me.polygons:
        f.use_smooth = True
    m = o.modifiers.new('n', 'WEIGHTED_NORMAL')
    return o


# добор кухни до стены: в исходной модели между гарнитуром и стеной щель 30 см
box('Fill_plinth', (0, .3), (0, .1), (.01, .529), 'metal_black')
box('Fill_body', (0, .3), (.1, .87), (.02, .589), 'metal_black')
box('Fill_door', (.004, .2985), (.1015, .4785), (.59, .61), 'smoked')
box('Fill_door2', (.004, .2985), (.4815, .85), (.59, .61), 'smoked')
box('Fill_top', (0, .3), (.879, .91), (0, .64), 'travertine')
box('Fill_back', (0, .3), (.91, 1.539), (0, .021), 'travertine')
for i, x in enumerate(((.0005, 1.0995), (1.1005, 2.1995), (2.2005, 3.299))):      # фартук до самой полки: без белой полосы над плитой
    box('Splash_%d' % i, x, (.9105, 1.7295), (.004, .0225), 'travertine', .0008)
box('Fill_shelf', (0, .3), (1.73, 1.769), (0, .251), 'smoked')
# --- мебель v8
for k in ('sofa', 'armchair', 'coffee_table', 'dining_table', 'rug', 'art', 'plant'):
    slot(k, J[k])
for me in imp(find(J['art']['model'])):       # панно: карта цвета в модели из крупных пикселей — своя, с волокнами
    for i, m in enumerate(me.materials):
        if m.name.startswith('M_Decor_Wood'):
            P = os.path.join(INBOX, 'blender_v9', 'interior')
            g = N('panel_fiber'); p = g.add('ShaderNodeBsdfPrincipled'); bp = g.add('ShaderNodeBump')
            p.inputs['Roughness'].default_value, p.inputs['Specular IOR Level'].default_value = .85, .2
            bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = .7, .0012
            g.link(g.tex(os.path.join(P, 'panel_color.jpg'), None), p.inputs['Base Color'])
            g.link(g.tex(os.path.join(P, 'panel_height.jpg'), None, True), bp.inputs['Height'])
            g.link(bp.outputs[0], p.inputs['Normal']); g.link(p.outputs[0], g.out.inputs[0])
            me.materials[i] = g.m


def tone(model, sat=1.0, val=1.0, hue=.5, only=None):
    """Приглушает цвет готовой модели: из фотосканов дерево и кожа часто выходят слишком рыжими."""
    for me in imp(find(model)):
        for m in me.materials:
            if not m or 'tone' in m or (only and not m.name.startswith(only)):
                continue
            m['tone'] = 1
            for n in [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']:
                i = n.inputs['Base Color']
                h = m.node_tree.nodes.new('ShaderNodeHueSaturation')
                h.inputs['Hue'].default_value, h.inputs['Saturation'].default_value, h.inputs['Value'].default_value = hue, sat, val
                if i.links:
                    m.node_tree.links.new(i.links[0].from_socket, h.inputs['Color'])
                else:
                    h.inputs['Color'].default_value = i.default_value
                m.node_tree.links.new(h.outputs[0], i)


tone('wooden_cutting_board', .72, .78, .508)
tone(J['dining_chair']['model'], .76, .62)
for me in imp(find(J['rug']['model'])):       # ковёр: кромка в тон, ворс рельефный и толще листа бумаги
    if 'tone' not in me:
        me['tone'] = 1
        me.transform(Matrix.Diagonal((1, 1, 2.4, 1)))
    for i, m in enumerate(me.materials):
        if m.name.startswith('M_Rug_Fabric'):
            me.materials[i] = MAT['rug_bind']
        elif m.name.startswith('M_Rug_Carpet'):
            p = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
            t = p.inputs['Base Color'].links[0].from_socket
            bp = m.node_tree.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = .9, .004
            m.node_tree.links.new(t, bp.inputs['Height']); m.node_tree.links.new(bp.outputs[0], p.inputs['Normal'])
            p.inputs['Roughness'].default_value, p.inputs['Specular IOR Level'].default_value = .95, .1
put('Planter', g7('Planter'), J['plant']['x'], J['plant']['z'])
tx, tz = J['dining_table']['x'], J['dining_table']['z']
for i, (x, z) in enumerate(J['dining_chair']['positions']):
    slot('chair_%d' % i, J['dining_chair'], x, z, (tx - x, tz - z))
td = J['table_decor']
put('TableDecor', g7('TableDecor'), td['x'], td['z'], y=td['y'], face=td['face'])
for i, c in enumerate(J['extra']):
    if 'pillow' in c['model']:               # подушки проминают сиденье, а не висят над ним
        c = dict(c, y=c['y'] - .022)
    if c['model'] == 'abo_pillow_leather':   # глянцевая рыжая кожа выглядела пластиком — подушка из плотного льна
        ps = [me.copy() for me in imp(os.path.join(INBOX, 'abo', 'abo_pillow_velvet', 'abo_pillow_velvet.glb'))]     # пуховая, с мягкими углами
        for me in ps:
            me.materials.clear(); me.materials.append(MAT['rust_linen'])
        put('extra_rust_pillow', ps, 3.13, 1.99, y=.452, face=(1, .22), roll=float(a.get('proll', -14)), scale=1.06, fit=True)
        continue
    slot('extra_%d_%s' % (i, c['model']), c)
# --- шторы: лён по краям и на простенке, за ним тюль
sh = imp(find('y3d_curtain'))
for me in sh:
    for i in range(len(me.materials)):
        me.materials[i] = MAT['sheer']
for i, x in enumerate(json.loads(a.get('sheers', 'null')) or J['sheer']['positions']):
    put('Sheer_%d' % i, sh, x, J['sheer']['z'], y=.008, face=(0, -1), fit=True)
for i, x in enumerate((.36, 3.1, 5.66)):
    w = np.ptp([v.co.x for me in g7('Curtain_%d' % i) for v in me.vertices])
    ln = [me.copy() for me in sh]
    for me in ln:
        me.transform(Matrix.Diagonal((float(w) / .92 * (-1 if i == 1 else 1), 1.35, 1, 1)))
        if i == 1:
            me.flip_normals()
        me.materials.clear(); me.materials.append(MAT['linen_curtain'])
    put('Curtain_%d' % i, ln, x, 4.80, y=.008, face=(0, -1), fit=True)
put('Rail', g7('Rail'), 3.0, 4.865, y=2.79)

# --- живые детали
put('Throw', mine('throw_chaise2'), 0, 0)
for me in mine('art_plaster_80x110'):         # рельеф к раме сходит на нет, а не упирается в неё волной
    if me.materials[0] == MAT['plaster_art']:
        c = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', c); c = c.reshape(-1, 3)
        lo, hi = c.min(0), c.max(0)
        e = np.minimum(np.minimum(c[:, 0] - lo[0], hi[0] - c[:, 0]), np.minimum(c[:, 2] - lo[2], hi[2] - c[:, 2]))
        k = np.clip(e / .045, 0, 1); k = k * k * (3 - 2 * k)
        base = hi[1]                          # стена позади: у модели ось глубины −y
        c[:, 1] = base + (c[:, 1] - base) * k
        me.vertices.foreach_set('co', c.ravel()); me.update()
        me.normals_split_custom_set([(0, 0, 0)] * len(me.loops))
put('Art', mine('art_plaster_80x110'), .002, 1.95, y=.16, face=(1, 0), scale=1.0)
put('Tray', mine('decor_tray'), 5.72, 3.05, y=.55, face=(-1, 0), scale=.9)
put('Carafe', mine('carafe_glasses'), .93, 3.36, y=.787, face=(1, .4))
# --- потолок и стены: настоящая фурнитура
put('Track', mine('track_light_2m'), 1.75, 1.12, y=2.8, face=(0, -1))
put('Pendant', mine('pendant_globes_5'), tx, tz, y=2.8, scale=.86)
for me in mine('downlight_85'):               # светлый рефлектор: в чёрном лампа сбоку выглядела дыркой в потолке
    for i, m in enumerate(me.materials):
        if m == MAT['baffle_black']:
            me.materials[i] = MAT['baffle_light']
        elif m == MAT['led_warm']:
            me.materials[i] = MAT['led_down']
TRAYS = [(3.42, 5.42, 1.42, 4.10), (.50, 2.66, 1.42, 2.62)]          # ниши потолка: гостиная и остров (x0, x1, z0, z1)
SPOTS = [(.75, .80), (1.8, .80), (2.85, .80), (4.95, .62), (5.70, 1.95), (5.70, 3.0), (5.70, 4.05)]
for i, (x, z) in enumerate(SPOTS):
    put('Downlight_%d' % i, mine('downlight_85'), x, z, y=2.7985)


def cut_ceiling():
    """Отверстия в потолке под светильники и вентиляцию: лампа видна утопленной, а не закрытой плитой."""
    import bmesh
    sh_ = bpy.data.objects['Shell']
    idx = [i for i, m in enumerate(sh_.data.materials) if m.name.startswith('ceiling')][0]
    top = sh_.data.copy()
    for me, keep in ((sh_.data, False), (top, True)):
        b = bmesh.new(); b.from_mesh(me)
        bmesh.ops.delete(b, geom=[f for f in b.faces if (f.material_index == idx) != keep], context='FACES')
        if keep:
            bmesh.ops.remove_doubles(b, verts=b.verts, dist=.0005)
        b.to_mesh(me); b.free()
    c = bpy.data.objects.new('Ceiling', top); c.matrix_world = sh_.matrix_world; sc.collection.objects.link(c)
    b = bmesh.new()
    for x, z in SPOTS:
        bmesh.ops.create_cone(b, cap_ends=True, segments=48, radius1=.0372, radius2=.0372, depth=.12, matrix=Matrix.Translation((x, -z, 2.82)))
    bmesh.ops.create_cube(b, size=1, matrix=Matrix.Translation((3.05, -.97, 2.82)) @ Matrix.Diagonal((1.17, .05, .12, 1)))
    for X0, X1, Z0, Z1 in TRAYS:
        bmesh.ops.create_cube(b, size=1, matrix=Matrix.Translation(((X0 + X1) / 2, -(Z0 + Z1) / 2, 2.86)) @ Matrix.Diagonal((X1 - X0, Z1 - Z0, .3, 1)))
    cm = bpy.data.meshes.new('cut'); b.to_mesh(cm); b.free()
    co = bpy.data.objects.new('cut', cm); sc.collection.objects.link(co)
    m = c.modifiers.new('cut', 'BOOLEAN'); m.object = co; m.operation = 'DIFFERENCE'; m.solver = 'EXACT'
    bpy.context.view_layer.objects.active = c; c.select_set(True)
    bpy.ops.object.modifier_apply(modifier='cut')
    for f in c.data.polygons:
        f.use_smooth = False
    bpy.data.objects.remove(co)
    assert len(c.data.polygons) > 50, 'потолок вырезан неверно: отверстия пересекаются'
    print('потолок: граней', len(c.data.polygons))


cut_ceiling()
put('Vent', mine('vent_linear_120'), 3.05, .97, y=2.799)
put('Smoke', mine('smoke_detector'), 3.04, 2.30, y=2.8)
put('Socket_TV', mine('socket_double'), 5.998, 1.72, face=(-1, 0))
put('Socket_Win', mine('socket_double'), .002, 2.75, face=(1, 0))
put('Thermostat', mine('thermostat'), 4.355, .002)


def switch(x, z, y, face, keys=2):
    """Выключатель 80 мм: рамка с мягкими кромками и клавиши с зазором."""
    def box(name, w, h, d, cx, cd, mat, bev, tilt=0.0):
        bpy.ops.mesh.primitive_cube_add(size=1)
        o = bpy.context.object
        o.name = name
        o.scale = (w, d, h)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        b = o.modifiers.new('b', 'BEVEL'); b.width, b.segments = bev, 4
        bpy.ops.object.shade_smooth()
        o.data.materials.append(MAT[mat])
        ang = math.atan2(-face[1], face[0]) + math.pi / 2
        o.matrix_world = Matrix.Translation((x, -z, y)) @ Matrix.Rotation(ang, 4, 'Z') @ Matrix.Translation((cx, -cd, 0)) @ Matrix.Rotation(tilt, 4, 'X')
    box('SwitchFrame', .082, .082, .008, 0, .004, 'plastic_white', .003)
    box('SwitchGap', .061, .061, .008, 0, .0045, 'baffle_black', .0005)
    w = .0595 / keys
    for i in range(keys):
        box('SwitchKey', w - .0008, .0595, .009, (i - (keys - 1) / 2) * w, .0062, 'plastic_white', .0012, math.radians(1.6 * (-1) ** i))


switch(4.355, .0, .95, (0, 1))
switch(6.0, 1.62, .95, (-1, 0), 1)

exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kalit_detail.py'), encoding='utf-8').read(), 'kalit_detail.py', 'exec'))

# ------------------------------------------------------------------ свет
def light(name, kind, x, z, y, power, color, aim=(0, 0, -1), **kw):
    L = bpy.data.lights.new(name, kind)
    L.energy, L.color = power, color
    for k, v in kw.items():
        setattr(L, k, v)
    o = bpy.data.objects.new(name, L)
    o.location = (x, -z, y)
    o.rotation_euler = Vector(aim).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(o)
    return o


warm = (1, .85, .68)
for i, (x, z) in enumerate(SPOTS):
    light('Spot_%d' % i, 'SPOT', x, z, 2.79, 13, warm, spot_size=math.radians(72), spot_blend=.7, shadow_soft_size=.03)
for i, x in enumerate((1.05, 1.52, 1.98, 2.45)):      # трек над проходом кухни светит на фасады
    light('Spot_t%d' % i, 'SPOT', x, 1.06, 2.62, 12, warm, aim=(0, .62, -1), spot_size=math.radians(62), spot_blend=.8, shadow_soft_size=.03)
# подсветка рабочей зоны под верхней полкой
o = light('KitchenLED', 'AREA', 1.65, .30, 1.728, 8, (1, .74, .46), aim=(0, .35, -1), shape='RECTANGLE', size=3.2, size_y=.012)
o.visible_camera = False
light('LampShade', 'POINT', 3.12, 4.47, 1.46, float(a.get('lamp', '7')), (1, .74, .48), shadow_soft_size=.035)      # торшер включён: тёплое пятно у окна
el, az = math.radians(float(a.get('sun_el', '24'))), math.radians(float(a.get('sun_az', '-30')))      # азимут от нормали окон
d = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))                   # на солнце
light('Sun', 'SUN', 0, 0, 10, 16, (1, .90, .77), aim=-d, angle=math.radians(.6))
for f_ in ('kalit_mats.py', 'kalit_neo.py'):
    exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), f_), encoding='utf-8').read(), f_, 'exec'))

# ------------------------------------------------------------------ камеры
for k, c in json.load(open(os.path.join(ROOT, 'unreal', 'cameras_v9.json'), encoding='utf-8')).items():
    if not isinstance(c, dict) or c.get('room') != 'living':
        continue
    cd = bpy.data.cameras.new(k)
    o = bpy.data.objects.new(k, cd)
    sc.collection.objects.link(o)
    p, t = Vector((c['from'][0], -c['from'][1], c['height'])), Vector((c['to'][0], -c['to'][1], c.get('to_height', c['height'])))
    o.location, cd.lens, cd.clip_start = p, c['lens'], .05
    o.rotation_euler = (t - p).to_track_quat('-Z', 'Y').to_euler()
    fx, fy, fz = c['focus']
    cd.dof.use_dof, cd.dof.aperture_fstop = True, c['f']
    cd.dof.focus_distance = (Vector((fx, -fz, fy)) - p).length
tri = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH')
print('объектов', len(bpy.data.objects), 'треугольников %.1f млн' % (tri / 1e6), 'картинок', len(bpy.data.images))
for i in bpy.data.images:                 # мелочи 4K не нужна: экономим видеопамять
    if max(i.size) > 2048 and any(k in i.name.lower() for k in ('pillow', 'vase', 'cup', 'book', 'lamp', 'chair')):
        i.scale(i.size[0] // 2, i.size[1] // 2)
bpy.ops.wm.save_as_mainfile(filepath=a['out'], compress=False)
print('ГОТОВО', round(time.time() - T0, 1), 'с')
