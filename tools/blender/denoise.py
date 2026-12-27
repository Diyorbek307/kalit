# -*- coding: utf-8 -*-
"""Шумоочистка отдельно от рендера: сцена не загружена, поэтому хватает памяти и работает видеокарта.
run.ps1 denoise.py <лог> files="a.exr;b.exr" ev=1.05 wb=5700 [look=…] — рядом появится a.png"""
import bpy, sys, time, struct
a = dict(x.split('=', 1) for x in sys.argv[sys.argv.index('--') + 1:])
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
vs = sc.view_settings
vs.view_transform = 'AgX'; vs.look = a.get('look', 'AgX - Medium High Contrast'); vs.exposure = float(a.get('ev', .75))
if a.get('wb'):
    vs.use_white_balance = True; vs.white_balance_temperature = float(a['wb'])
for k in ('compositor_device', 'compositor_denoise_device'):
    if hasattr(sc.render, k) and a.get('dev', 'GPU') == 'GPU':
        setattr(sc.render, k, 'GPU')
sc.render.image_settings.file_format = 'PNG'; sc.render.resolution_percentage = 100; sc.render.dither_intensity = 1
sc.use_nodes = True; T = sc.node_tree
if a.get('depth16'):                                             # глубина NN_z.exr → NN_d.png: обратная величина .25/м, 16 бит, без тон-мэпа
    import numpy as np
    vs.view_transform, vs.look, vs.exposure, vs.use_white_balance, sc.render.dither_intensity = 'Raw', 'None', 0, False, 0; q = sc.render.image_settings; q.color_mode, q.color_depth = 'BW', '16'; sc.render.resolution_x, sc.render.resolution_y = 2048, 1024
    for p in a['files'].split(';'):
        T.nodes.clear(); im = bpy.data.images.load(p.replace('.exr', '_z.exr')); n = T.nodes.new('CompositorNodeImage'); n.image = im; D_ = [o for o in n.outputs if o.name.split('.')[-1] == 'Depth'][0]
        m = T.nodes.new('CompositorNodeMath'); m.operation = 'DIVIDE'; m.inputs[0].default_value = .25; T.links.new(D_, m.inputs[1]); c = T.nodes.new('CompositorNodeComposite'); T.links.new(m.outputs[0], c.inputs[0])
        sc.render.filepath = p.replace('.exr', '_d.png'); bpy.ops.render.render(write_still=True); bpy.data.images.remove(im)
    sys.exit(0)
for p in a['files'].split(';'):
    t = time.time(); T.nodes.clear()
    im = bpy.data.images.load(p); n = T.nodes.new('CompositorNodeImage'); n.image = im
    S = {o.name.split('.')[-1]: o for o in n.outputs}
    if 'Combined' not in S:
        print('слои', list(S))
    d = T.nodes.new('CompositorNodeDenoise'); d.use_hdr = True; d.prefilter = 'ACCURATE'
    if hasattr(d, 'quality'):
        d.quality = 'HIGH'
    c = T.nodes.new('CompositorNodeComposite')
    T.links.new(S['Combined'], d.inputs['Image']); T.links.new(S['Denoising Albedo'], d.inputs['Albedo']); T.links.new(S['Denoising Normal'], d.inputs['Normal'])
    if a.get('haze') and 'Depth' in S:                          # воздушная дымка: haze=дальность_м,r,g,b (небо не трогаем)
        q = list(map(float, a['haze'].split(',')))
        def mm(op, x, y):
            m = T.nodes.new('CompositorNodeMath'); m.operation = op
            for i, v in enumerate((x, y)): T.links.new(v, m.inputs[i]) if hasattr(v, 'links') else setattr(m.inputs[i], 'default_value', v)
            return m.outputs[0]
        z = S['Depth']; k = mm('MULTIPLY', mm('SUBTRACT', 1, mm('POWER', 2.71828, mm('DIVIDE', mm('MAXIMUM', mm('SUBTRACT', mm('MINIMUM', z, 4000), 18), 0), -q[0]))), mm('LESS_THAN', z, 4000)); bl = T.nodes.new('CompositorNodeBlur'); bl.filter_type = 'GAUSS'; bl.size_x = bl.size_y = 3; T.links.new(k, bl.inputs[0]); mx = T.nodes.new('CompositorNodeMixRGB'); T.links.new(bl.outputs[0], mx.inputs[0]); T.links.new(d.outputs[0], mx.inputs[1]); mx.inputs[2].default_value = (*q[1:4], 1); T.links.new(mx.outputs[0], c.inputs[0])
    else: T.links.new(d.outputs[0], c.inputs[0])
    h = open(p, 'rb').read(200000); i = h.index(b'dataWindow\0box2i\0') + 17 + 4      # у многослойного EXR im.size пуст — берём из заголовка
    x0, y0, x1, y1 = struct.unpack('<4i', h[i:i + 16])
    sc.render.resolution_x, sc.render.resolution_y = x1 - x0 + 1, y1 - y0 + 1; print('размер', x1 - x0 + 1, y1 - y0 + 1)
    sc.render.filepath = p.rsplit('.', 1)[0] + '.png'
    if a.get('exr'):                                             # чистый линейный EXR: фон за окном квартиры
        q = sc.render.image_settings; q.file_format = 'OPEN_EXR'; q.color_mode = 'RGB'; q.color_depth = '16'; q.exr_codec = 'DWAA'; sc.render.filepath = p.rsplit('.', 1)[0] + '_view.exr'
    bpy.ops.render.render(write_still=True); bpy.data.images.remove(im)
    print('DENOISE', p.replace('\\', '/').split('/')[-1], round(time.time() - t, 1), 'с', flush=True)
