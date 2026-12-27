# -*- coding: utf-8 -*-
"""Машина на ходу со стороны тротуара: 48 ракурсов от «едет на нас» до «уехала», колёса смазаны вращением, тень на асфальте. cars_shoot.py src=cars.blend car=CarA out=папка hdr=…"""
import bpy, sys, os, math, json, numpy as np
from mathutils import Vector
a = dict(x.split('=', 1) for x in sys.argv[sys.argv.index('--') + 1:]); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; nm = a['car']
with bpy.data.libraries.load(a['src']) as (s, d): d.objects = list(s.objects)
OB = [o for o in d.objects if o]; root = [o for o in OB if o.name == nm][0]
def tree(o): return [o] + [q for c in OB if c.parent == o for q in tree(c)]
for o in tree(root): sc.collection.objects.link(o)
root.animation_data_clear(); hd = root.rotation_euler.z; root.location = (0, 0, -.14); sc.render.fps = 30; sc.frame_set(40)
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True; nt = w.node_tree; L = nt.links.new; e = nt.nodes.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(a['hdr']); mn = nt.nodes.new('ShaderNodeVectorMath'); mn.operation = 'MINIMUM'; mn.inputs[1].default_value = (6,) * 3; bg = nt.nodes['Background']; bg.inputs[1].default_value = 1.35; L(e.outputs[0], mn.inputs[0]); L(mn.outputs[0], bg.inputs[0])
el, az = math.radians(25), math.radians(-72); D = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))); sd = bpy.data.lights.new('S', 'SUN'); sd.energy = 15; sd.angle = .0095; sd.color = (1, .93, .84); so = bpy.data.objects.new('S', sd); so.rotation_euler = (-D).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(so)
def plane(n, z, col, sx, x=0, y=0, rot=None):
    m = bpy.data.meshes.new(n); m.from_pydata([(-sx, -sx, 0), (sx, -sx, 0), (sx, sx, 0), (-sx, sx, 0)], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new(n, m); sc.collection.objects.link(o); o.location = (x, y, z); t = bpy.data.materials.new(n); t.use_nodes = True; p = t.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value = (*col, 1); p.inputs['Roughness'].default_value = .85; m.materials.append(t); return o
g = plane('road', -.14, (.09, .09, .095), 60); g.is_shadow_catcher = True
for y, c in ((14, (.42, .38, .32)), (-22, (.30, .28, .26))):          # дома по сторонам улицы: их видно только в отражениях кузова
    m = bpy.data.meshes.new('h'); m.from_pydata([(-60, y, 0), (60, y, 0), (60, y, 16), (-60, y, 16)], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new('h', m); sc.collection.objects.link(o); o.visible_camera = o.visible_shadow = o.visible_diffuse = False; t = bpy.data.materials.new('h'); t.use_nodes = True; p = t.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value = (*c, 1); p.inputs['Emission Color'].default_value = (*c, 1); p.inputs['Emission Strength'].default_value = .8; m.materials.append(t)
bpy.ops.preferences.addon_enable(module='cycles'); pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.refresh_devices()
for x in pr.devices: x.use = x.type == 'OPTIX'
r = sc.render; r.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'GPU'; cy.samples = 96; cy.adaptive_threshold = .02; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_use_gpu = True; cy.max_bounces = 8; cy.sample_clamp_indirect = 8; r.film_transparent = True; r.use_persistent_data = True; r.use_motion_blur = True; r.motion_blur_shutter = .6
vs = sc.view_settings; vs.view_transform, vs.look, vs.exposure = 'AgX', 'AgX - Medium High Contrast', .75; vs.use_white_balance = True; vs.white_balance_temperature = 6700
PW, PH, W, DIST, V, C = 560, 240, 6.6, 9., 48, 8; H = W * PH / PW; r.resolution_x, r.resolution_y, r.resolution_percentage = PW, PH, 100; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'
cd = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cd); sc.collection.objects.link(co); sc.camera = co; cd.sensor_width = 36; cd.lens = 36 * DIST / W; base = -.95; cd.shift_y = (base + H / 2 - 1.6) / W; os.makedirs(a['out'], exist_ok=True); S = np.zeros((V // C * PH, C * PW, 4), np.float32)
for v in range(V):
    t = math.radians(-85 + 170 * v / (V - 1)); co.location = (DIST * math.sin(t), DIST * math.cos(t), 1.6); co.rotation_euler = Vector((-math.sin(t), -math.cos(t), 0)).to_track_quat('-Z', 'Y').to_euler(); p = os.path.join(a['out'], 'c.png'); r.filepath = p; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(p); q = np.empty(PW * PH * 4, np.float32); im.pixels.foreach_get(q); bpy.data.images.remove(im); y = v // C; S[S.shape[0] - (y + 1) * PH:S.shape[0] - y * PH, (v % C) * PW:(v % C + 1) * PW] = q.reshape(PH, PW, 4); print('ракурс', v, flush=True)
os.remove(p)
f = np.clip(np.minimum((np.arange(PW) + .5) / PW, 1 - (np.arange(PW) + .5) / PW) / .08, 0, 1); f = np.tile(f * f * (3 - 2 * f), C)[None, :]; g = np.clip(np.minimum((np.arange(PH) + .5) / PH, 1) / .05, 0, 1); f = f * np.tile(g, V // C)[:, None]   # тень к краю кадра сходит на нет
S[..., 3] = np.clip((S[..., 3] - .07) / .93, 0, 1) * f; np.save(os.path.join(a['out'], 'v00.npy'), (S[::-1] * 255 + .5).astype(np.uint8)); json.dump(dict(car=1, n=V, cols=C, rows=V // C, views=1, w=W, h=H, base=base, span=170, step=0, head=0), open(os.path.join(a['out'], 'm.json'), 'w')); print('ГОТОВО', hd)
