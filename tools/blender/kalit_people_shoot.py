# -*- coding: utf-8 -*-
"""Снимает движущегося человека со всех сторон в свете нашей улицы: одна картинка = один ракурс, в ней все кадры движения.
src=имя.npz (рядом лежит .blend с моделью) head=курс_градусы out=папка hdr=… [every=2 — каждый второй кадр, views=24 cols=8 px=200x400 spp=48 only=0,6]
Курс: 0 — вдоль +x плана, 90 — от дороги к дому (план -z). Кадр 0 ракурса v: камера стоит под углом v*360/views от направления взгляда человека."""
import bpy, sys, os, math, json
import numpy as np
from mathutils import Matrix, Vector
a = dict(x.split('=', 1) for x in sys.argv[sys.argv.index('--') + 1:]); f = lambda k, d: float(a.get(k, d))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; Z = np.load(a['src']); P = Z['P'].astype(float)[::int(a.get('every', 1))]; n = len(P)
with bpy.data.libraries.load(a['src'].replace('.npz', '.blend')) as (s, d): d.meshes = ['man']
me = d.meshes[0]; V, C = int(a.get('views', 24)), int(a.get('cols', 8)); PW, PH = map(int, a.get('px', '200x400').split('x')); RW = -(-n // C); H = 2.0; W = H * PW / PH
walk = np.linalg.norm(P[-1].mean(0) - P[0].mean(0)) > .5; step = float(np.linalg.norm((P[-1].mean(0) - P[0].mean(0))[:2]) * n / (n - 1)) if walk else 0
c0 = P[0].mean(0)[:2]; hd = math.radians(f('head', 0)) + math.pi / 2; R = np.array([[math.cos(hd), math.sin(hd)], [-math.sin(hd), math.cos(hd)]])   # запись смотрит в -y
Q = P.copy()
for i in range(n):
    Q[i, :, :2] -= c0 + (np.array([0, -step * i / n]) if walk else 0); Q[i, :, :2] = Q[i, :, :2] @ R
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True; nt = w.node_tree; L = nt.links.new; e = nt.nodes.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(a['hdr']); mn = nt.nodes.new('ShaderNodeVectorMath'); mn.operation = 'MINIMUM'; mn.inputs[1].default_value = (6,) * 3; bg = nt.nodes['Background']; bg.inputs[1].default_value = f('sky', 1.35); L(e.outputs[0], mn.inputs[0]); L(mn.outputs[0], bg.inputs[0])
el, az = (math.radians(float(v)) for v in a.get('sun_dir', '25,-72').split(',')); D = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))); sd = bpy.data.lights.new('S', 'SUN'); sd.energy = f('sun', 15); sd.angle = .0095; sd.color = (1, .93, .84); so = bpy.data.objects.new('S', sd); so.rotation_euler = (-D).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(so)
for m in me.materials:
    p = [q for q in m.node_tree.nodes if q.type == 'BSDF_PRINCIPLED'][0]; p.inputs['Subsurface Weight'].default_value = .05; p.inputs['Subsurface Radius'].default_value = (.012, .005, .003); p.inputs['Subsurface Scale'].default_value = 1; p.inputs['Sheen Weight'].default_value = f('sheen', .1)
    t = [q for q in m.node_tree.nodes if q.type == 'TEX_IMAGE'][0]; b, bw = m.node_tree.nodes.new('ShaderNodeBump'), m.node_tree.nodes.new('ShaderNodeRGBToBW'); b.inputs['Strength'].default_value, b.inputs['Distance'].default_value = .5, .003; m.node_tree.links.new(t.outputs[0], bw.inputs[0]); m.node_tree.links.new(bw.outputs[0], b.inputs['Height']); m.node_tree.links.new(b.outputs[0], p.inputs['Normal'])
if a.get('recolor'):                                                # тот же человек в другой одежде
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True; from recolor import recolor
    for m in me.materials:
        im = [q for q in m.node_tree.nodes if q.type == 'TEX_IMAGE'][0].image; w_, h_ = im.size; x = np.empty(w_ * h_ * 4, np.float32); im.pixels.foreach_get(x); x = x.reshape(h_, w_, 4)[::-1].copy(); x[..., :3] = recolor(x[..., :3], open(a['recolor'], encoding='utf-8').read().strip()); nw = bpy.data.images.new("recolor", w_, h_); nw.colorspace_settings.name = im.colorspace_settings.name; nw.pixels.foreach_set(x[::-1].ravel()); nw.update(); [setattr(q, "image", nw) for q in m.node_tree.nodes if q.type == "TEX_IMAGE"]; print("перекрашено", w_, h_)
OB = []
for i in range(n):
    k = me.copy(); k.vertices.foreach_set('co', Q[i].astype(np.float32).ravel()); k.update(); o = bpy.data.objects.new('m%d' % i, k); sc.collection.objects.link(o); OB.append(o)
gm = bpy.data.meshes.new('g'); G = 400; gm.from_pydata([(-G, -G, 0), (G, -G, 0), (G, G, 0), (-G, G, 0)], [], [(0, 1, 2, 3)]); g = bpy.data.objects.new('g', gm); sc.collection.objects.link(g); g.visible_camera = False; mg = bpy.data.materials.new('g'); mg.use_nodes = True; mg.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.33, .31, .28, 1); mg.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .9; gm.materials.append(mg)
cd = bpy.data.cameras.new('c'); cd.type = 'ORTHO'; cd.clip_end = 5000; co = bpy.data.objects.new('c', cd); sc.collection.objects.link(co); sc.camera = co
pr = bpy.context.preferences.addons['cycles'].preferences if 'cycles' in bpy.context.preferences.addons else None
if not pr: bpy.ops.preferences.addon_enable(module='cycles'); pr = bpy.context.preferences.addons['cycles'].preferences
pr.compute_device_type = 'OPTIX'; pr.refresh_devices()
for x in pr.devices: x.use = x.type == 'OPTIX'
print('видеокарта', [(x.name, x.type, x.use) for x in pr.devices])
sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'GPU'; cy.samples = int(a.get('spp', 48)); cy.use_adaptive_sampling = True; cy.adaptive_threshold = .03; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_use_gpu = True; cy.max_bounces = 5; cy.sample_clamp_indirect = 8; sc.render.film_transparent = True; sc.render.use_persistent_data = True
vs = sc.view_settings; vs.view_transform, vs.look, vs.exposure = 'AgX', a.get('look', 'AgX - Medium High Contrast'), f('ev', .75); vs.use_white_balance = True; vs.white_balance_temperature = f('wb', 6700)
r = sc.render; r.resolution_percentage = 100; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; os.makedirs(a['out'], exist_ok=True); SH = Vector((D.x, D.y, 0)).normalized()


def shoot(fw, up, path, rows, cols, w_, h_, cz, spp):
    """fw — куда смотрит камера. Копии разнесены так, чтобы не затенять друг друга; ортокамера этого не видит."""
    rt = fw.cross(up).normalized(); hz = Vector((fw.x, fw.y, 0)); hz = hz.normalized() if hz.length > .01 else SH
    for i, o in enumerate(OB):
        c_, r_ = i % cols, i // cols; o.location = rt * ((c_ - (cols - 1) / 2) * w_) + up * (((rows - 1) / 2 - r_) * h_); s = o.location.z; o.location -= fw * (s / fw.z) if abs(fw.z) > .2 else Vector((0, 0, 0))
        if abs(fw.z) <= .2: o.location.z = 0
        side = 1 if abs((rt.x * SH.y - rt.y * SH.x)) > .35 else 0
        o.location += hz * ((i * 9.0) if not side else (c_ * 1.2 * (1 if (hz.dot(SH) * rt.dot(SH)) < 0 else -1)))
    r.resolution_x, r.resolution_y = path[1]; cy.samples = spp; r.filepath = path[0]; bpy.context.view_layer.update(); bpy.ops.render.render(write_still=True)


only = [int(q) for q in a['only'].split(',')] if a.get('only') else range(V); C1 = n
LIGHT = [('v', f('sun', 11), f('sky', 2.6))] + ([('s', 0, f('shade', 3.4))] if a.get('pair') == '1' else [])   # v — на солнце, s — в тени: в прогулке они плавно сменяют друг друга
for v in only:                                                      # каждый ракурс: все кадры в одну строку, потом складываются в сетку
  for tag, sd.energy, bg.inputs[1].default_value in LIGHT:
      t = math.radians(f('head', 0)) + 2 * math.pi * v / V; fw = Vector((-math.cos(t), -math.sin(t), 0)); up = Vector((0, 0, 1))
      co.rotation_euler = fw.to_track_quat('-Z', 'Y').to_euler(); co.location = -fw * 1200 + Vector((0, 0, H / 2 - .06)); cd.ortho_scale = max(W * n, H)
      p = os.path.join(a['out'], '%s%02d.png' % (tag, v)); shoot(fw, up, (p, (PW * n, PH)), 1, n, W, H, H / 2, int(a.get('spp', 48)))
      im = bpy.data.images.load(p); q = np.empty(PW * n * PH * 4, np.float32); im.pixels.foreach_get(q); q = q.reshape(PH, PW * n, 4); bpy.data.images.remove(im); S = np.zeros((RW * PH, C * PW, 4), np.float32)
      for i in range(n): S[(RW - 1 - i // C) * PH:(RW - i // C) * PH, (i % C) * PW:(i % C + 1) * PW] = q[:, i * PW:(i + 1) * PW]
      np.save(p[:-4] + '.npy', (S[::-1] * 255 + .5).astype(np.uint8)); os.remove(p); print('ракурс', v, flush=True)
json.dump(dict(n=n, cols=C, rows=RW, views=V, w=W, h=H, pw=PW, ph=PH, step=step, head=f('head', 0)), open(os.path.join(a['out'], 'm.json'), 'w')); print('ГОТОВО', step)
