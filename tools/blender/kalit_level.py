# -*- coding: utf-8 -*-
"""Единая палитра всех комнат: тёплый нейтральный крем, глубокое дерево, тихий камень. Планировка, мебель и камеры не меняются.
run.ps1 kalit_level.py <лог> src=сцена.blend out=копия.blend — исходник только читается."""
import bpy, os, sys
a = dict(x.split('=', 1) for x in sys.argv[sys.argv.index('--') + 1:]); assert a['src'].replace('\\', '/').lower() != a['out'].replace('\\', '/').lower()
bpy.ops.wm.open_mainfile(filepath=a['src'], use_scripts=False)
for i in bpy.data.images:                                            # сцену переносили в другую папку: относительный путь ведёт в никуда, хвост пути верный
    if i.source != 'FILE' or i.packed_file or os.path.exists(bpy.path.abspath(i.filepath)): continue
    q = os.path.join(os.path.expanduser('~'), i.filepath.replace('/', '\\').lstrip('\\').replace('..\\', '')); assert os.path.exists(q), 'нет текстуры: ' + i.filepath; i.filepath = q
lin = lambda h: tuple(((c / 12.92) if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))) + (1,)
CREAM, CEIL = '#D3C7B1', '#E4DCCF'
#            цвет, доля цвета, насыщенность фото, множитель яркости
G = {**{k: (CREAM, .60, .7, 1.0) for k in ('wall6', 'wallk', 'wallm', 'trim6', 'trimm')}, 'paint': ('#C6B9A4', .62, .7, .94), **{k: (CEIL, .60, .7, 1.0) for k in ('ceil6', 'ceilk', 'ceilm')},
     'viola6': ('#D8D0C6', .34, .45, 1.0), 'viola_t': ('#D6CAB9', .50, .50, 1.0), 'nerok': ('#CFC2AF', .32, .70, .84), 'gst': ('#A89A88', .4, .5, 1.0),
     'ink': ('#B09E86', .58, .6, 1.0), 'olive6': ('#6A442C', .90, .5, 1.0), 'slate': ('#6B5A42', .92, .4, 1.0), 'graph': ('#A39479', .88, .4, 1.0), 'herr': ('#8E7D6A', .70, .4, 1.0),
     'trav6': ('#B5A691', .35, .75, .94), 'plank': ('#76573A', .62, .7, .85), 'floorw': ('#5A3F2E', .35, .8, .82), 'rug6': ('#C9BEAE', .62, .4, 1.0), 'jute': ('#B9A98F', .35, .7, .95),
     'wood6': ('#574330', .78, .6, .60), 'woodt': ('#5E4231', .70, .8, .62), 'oakv': ('#5C4132', .50, .8, .84), 'wal': ('#5C4132', .45, .85, .88), 'wal_p': ('#5C4132', .45, .85, .88),
     'drape6': ('#A79B8A', .70, .5, 1.0), 'boucle6': ('#DDD2C2', .45, .6, .97), 'suede': ('#CBBEA6', .45, .6, 1.0)}
if a.get('only'): G = {k: v for k, v in {**G, 'sh_viola': G['viola6'], 'sh_parquet': ('#80634A', .40, .60, .84), 'sh_oak': ('#9C8468', .40, .55, .90)}.items() if k in a['only'].split(',')}      # only=sh_viola: перекрасить названное и больше ничего не трогать
hit = []
for m in bpy.data.materials:
    q = G.get(m.name.split('.')[0])
    if not q or not m.use_nodes: continue
    t = m.node_tree
    for n in list(t.nodes):
        s = n.inputs.get('Base Color') or (n.inputs.get('Color') if n.type in ('BSDF_DIFFUSE', 'BSDF_TRANSLUCENT') else None)
        if not s: continue
        c, k, sat, val = q; mx = t.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[0].default_value = k; mx.inputs[7].default_value = lin(c)
        if s.is_linked: h = t.nodes.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value, h.inputs['Value'].default_value = sat, val; t.links.new(s.links[0].from_socket, h.inputs['Color']); t.links.new(h.outputs[0], mx.inputs[6])
        else: mx.inputs[6].default_value = s.default_value
        t.links.new(mx.outputs[2], s); hit.append(m.name)
SOFT = ('boucle6', 'suede', 'cot', 'drape6', 'rug6', 'weave6', 'rib6', 'jute', 'herr', 'graph')
for m in [] if a.get('only') else bpy.data.materials:                # следы жизни: блеск гуляет пятнами, ткань фактурнее
    if not m.use_nodes: continue
    t = m.node_tree
    for n in [q for q in t.nodes if q.type == 'BSDF_PRINCIPLED']:
        r = n.inputs['Roughness']; nz, tc, mr, ad = (t.nodes.new('ShaderNode' + k) for k in ('TexNoise', 'TexCoord', 'MapRange', 'Math')); nz.inputs['Scale'].default_value, nz.inputs['Detail'].default_value = 3.2, 7
        t.links.new(tc.outputs['Object'], nz.inputs['Vector']); t.links.new(nz.outputs[0], mr.inputs[0]); mr.inputs[1].default_value, mr.inputs[2].default_value, mr.inputs[3].default_value, mr.inputs[4].default_value = .3, .7, -.05, .07
        if r.default_value < .03 and not r.is_linked: [t.nodes.remove(q) for q in (nz, tc, mr, ad)]; continue     # зеркала и стекло остаются чистыми
        ad.use_clamp = True; t.links.new(mr.outputs[0], ad.inputs[1])
        if r.is_linked: t.links.new(r.links[0].from_socket, ad.inputs[0])
        else: ad.inputs[0].default_value = r.default_value
        t.links.new(ad.outputs[0], r)
    if m.name.split('.')[0] in SOFT:
        for n in t.nodes:
            if n.type == 'BUMP' and not n.inputs['Distance'].is_linked: n.inputs['Distance'].default_value *= 1.7
tx = bpy.data.textures.new('Skladki', 'CLOUDS'); tx.noise_scale, tx.noise_depth = .34, 3
for o in [] if a.get('only') else bpy.data.objects:                  # постель: мягкие неровности вместо идеальной плоскости
    if o.type == 'MESH' and o.name.split('.')[0] in ('Duvet', 'DuvFold', 'Throw', 'Throw2') and len(o.data.vertices) > 800: d = o.modifiers.new('Skladki', 'DISPLACE'); d.texture, d.texture_coords, d.strength, d.mid_level = tx, 'GLOBAL', .026, .5
bpy.ops.wm.save_as_mainfile(filepath=a['out'], compress=False, relative_remap=False); print('перекрашено:', ', '.join(sorted(set(hit)))); print('ГОТОВО')
