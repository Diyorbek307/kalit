# -*- coding: utf-8 -*-
"""Кадры и панорамы квартиры Kalit. Открывает .blend один раз и снимает всё, что перечислено в jobs.
jobs=CAM_01_Living:960x540:48:out.png;pano,x,z,h,yaw:4096x2048:64:out.png
sky, sun, ev, spots, led, back (фон за окном: .hdr), backk (яркость фона), rot — подбор света без пересборки."""
import bpy, sys, math, time
from mathutils import Vector

a = dict(x.split('=', 1) for x in sys.argv[sys.argv.index('--') + 1:])
f = lambda k, d: float(a.get(k, d))
bpy.ops.wm.open_mainfile(filepath=a['blend'], use_scripts=False)
sc = bpy.context.scene

w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
nt = w.node_tree; L = nt.links.new
out = nt.nodes['World Output']


def env(path, rot, k, cap, sat=1.0):
    tc, mp, e = nt.nodes.new('ShaderNodeTexCoord'), nt.nodes.new('ShaderNodeMapping'), nt.nodes.new('ShaderNodeTexEnvironment')
    e.image = bpy.data.images.load(path)
    mp.inputs['Rotation'].default_value[2] = math.radians(rot)
    mn = nt.nodes.new('ShaderNodeVectorMath'); mn.operation = 'MINIMUM'; mn.inputs[1].default_value = (cap,) * 3
    bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs[1].default_value = k
    L(tc.outputs['Generated'], mp.inputs[0]); L(mp.outputs[0], e.inputs[0]); hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = sat; L(e.outputs[0], hs.inputs['Color']); L(hs.outputs[0], mn.inputs[0]); L(mn.outputs[0], bg.inputs[0])
    return bg


sky = env(a['hdr'], f('skyrot', 0), f('sky', 3), 6)              # свет неба; диск солнца срезан, солнце — отдельной лампой
if a.get('back'):                                                # что видно в окно и в отражениях — фотопанорама
    bk = env(a['back'], f('rot', 0), f('backk', 3), 40, f('backsat', .78))
    lp, mx, mxs = nt.nodes.new('ShaderNodeLightPath'), nt.nodes.new('ShaderNodeMath'), nt.nodes.new('ShaderNodeMixShader')
    mx.operation = 'MAXIMUM'
    L(lp.outputs['Is Camera Ray'], mx.inputs[0]); L(lp.outputs['Is Glossy Ray'], mx.inputs[1])
    L(mx.outputs[0], mxs.inputs[0]); L(sky.outputs[0], mxs.inputs[1]); L(bk.outputs[0], mxs.inputs[2]); L(mxs.outputs[0], out.inputs[0])
else:
    L(sky.outputs[0], out.inputs[0])
for o in bpy.data.objects:
    if o.type == 'LIGHT':
        if o.name != 'Sun' and not o.visible_camera:
            o.visible_glossy = o.visible_glossy and o.data.type != 'POINT'
            o.visible_transmission = False                       # служебный свет не должен просвечивать через стекло
        if o.name == 'Sun':
            o.data.energy = f('sun', 16)
            if a.get('sun_soft'): o.data.angle = math.radians(f('sun_soft', .53))   # угловой размер солнца: мягче край тени
            if a.get('sun_dir'):
                el, az = (math.radians(float(v)) for v in a['sun_dir'].split(','))
                d = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
                o.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
        elif o.name.startswith('Spot_'):
            o.data.energy = f('spots', 22)
        elif o.name == 'KitchenLED':
            o.data.energy = f('led', 9)
for q in filter(None, a.get('fill', '').split(';')):              # мягкий свет от потолка в тёмной комнате: fill=x0,x1,z0,z1,мощность;…
    x0, x1, z0, z1, e = map(float, q.split(',')); d = bpy.data.lights.new('Fill', 'AREA'); d.energy, d.color, d.shape, d.size, d.size_y = e, (1, .94, .86), 'RECTANGLE', x1 - x0, z1 - z0
    o = bpy.data.objects.new('Fill', d); o.location = ((x0 + x1) / 2, -(z0 + z1) / 2, 2.72); sc.collection.objects.link(o); o.visible_camera = o.visible_glossy = o.visible_transmission = False
for q in filter(None, a.get('dim', '').split(',')):               # убавить свет группы ламп и сделать его белее: dim=имя:доля,…
    n, v = q.split(':')
    for o in bpy.data.objects:
        if o.type == 'LIGHT' and o.name.startswith(n): o.data.energy *= float(v); o.data.color = [z + (1 - z) * .35 for z in o.data.color]
for h in a.get('hide', '').split(','):
    for o in bpy.data.objects:
        if h and o.name.startswith(h):
            o.hide_render = True

if a.get('near'):                                                # проба: только то, что внутри x0,x1,y0,y1
    q = [float(v) for v in a['near'].split(',')]; bpy.context.view_layer.update()
    for o in list(bpy.data.objects):
        if o.type in ('MESH', 'CURVE', 'EMPTY') and max(o.dimensions[:2]) < 30 and not (q[0] < o.matrix_world.translation.x < q[1] and q[2] < o.matrix_world.translation.y < q[3]): bpy.data.objects.remove(o)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
pr = bpy.context.preferences.addons['cycles'].preferences
pr.compute_device_type = 'OPTIX'; pr.get_devices()
for d in pr.devices:
    d.use = d.type == 'OPTIX'
print('dev', [d.name for d in pr.devices if d.use])
sc.render.engine = 'CYCLES'
cy = sc.cycles
cy.device = 'CPU' if a.get('cpu') == '1' else 'GPU'; cy.use_adaptive_sampling = True; cy.adaptive_threshold = f('noise', .01)
cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_use_gpu = False
cy.denoising_prefilter = a.get('prefilter', 'ACCURATE'); cy.denoising_quality = a.get('dq', 'HIGH'); cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
cy.max_bounces = 12; cy.diffuse_bounces = 8; cy.glossy_bounces = 6; cy.transmission_bounces = 10; cy.transparent_max_bounces = 24
cy.sample_clamp_indirect = f('clamp', 12); cy.caustics_reflective = False; cy.caustics_refractive = False
sc.render.threads_mode = 'FIXED'; sc.render.threads = 6
sc.render.use_persistent_data = a.get('persist', '1') == '1'
vs = sc.view_settings
vs.view_transform = 'AgX'; vs.look = a.get('look', 'AgX - Medium High Contrast'); vs.exposure = f('ev', .75)
if a.get('wb'):
    vs.use_white_balance = True; vs.white_balance_temperature = f('wb', 6500)
sc.render.image_settings.file_format = 'PNG'
if a.get('raw'):                                                 # без шумоочистки: слои в EXR, чистит отдельный лёгкий шаг denoise.py
    cy.use_denoising = False; sc.view_layers[0].cycles.denoising_store_passes = True; sc.view_layers[0].use_pass_z = a.get('depth') == '1'
    q = sc.render.image_settings; q.file_format = 'OPEN_EXR_MULTILAYER'; q.color_depth = '32' if a.get('zonly') == '1' else '16'; q.exr_codec = 'ZIP'
sc.render.resolution_percentage = 100
for job in (a['jobs'].split(';') if a.get('jobs') and a.get('zonly') != '1' else []):
    cam, res, spp, path = job.split('|')
    if cam.startswith('pano'):
        x, z, h, yaw = map(float, cam.split(',')[1:])
        cd = bpy.data.cameras.new('Pano'); cd.type = 'PANO'; cd.panorama_type = 'EQUIRECTANGULAR'; cd.clip_start = .02
        co = bpy.data.objects.new('Pano', cd); sc.collection.objects.link(co)
        co.location = (x, -z, h); co.rotation_euler = (math.pi / 2, 0, math.radians(yaw)); sc.camera = co
    elif cam.startswith('cam,'):               # cam,x,z,h,цель_x,цель_z,объектив[,сдвиг кадра по вертикали[,диафрагма,фокус x,z,h]]
        v = list(map(float, cam.split(',')[1:]))
        cd = bpy.data.cameras.new('Free'); co = bpy.data.objects.new('Free', cd); sc.collection.objects.link(co); sc.camera = co
        co.location = (v[0], -v[1], v[2]); cd.lens = v[5]; cd.clip_start = .05
        co.rotation_euler = Vector((v[3] - v[0], v[1] - v[4], 0)).to_track_quat('-Z', 'Y').to_euler()
        cd.shift_y = v[6] if len(v) > 6 else 0
        if len(v) > 10:
            cd.dof.use_dof, cd.dof.aperture_fstop = True, v[7]
            cd.dof.focus_distance = (Vector((v[8], -v[9], v[10])) - co.location).length
    else:
        sc.camera = bpy.data.objects[cam]
        if a.get('nodof'):
            sc.camera.data.dof.use_dof = False
    sc.render.resolution_x, sc.render.resolution_y = map(int, res.split('x'))
    cy.samples = int(spp)
    sc.render.filepath = path
    t = time.time(); bpy.ops.render.render(write_still=True); print('RENDER', cam, round(time.time() - t, 1), 'с', flush=True)

if a.get('zmap') == '1':                                         # точная глубина для прогулки: один луч на точку, прозрачные стёкла убраны
    for o in bpy.data.objects:
        if o.type == 'LIGHT' or o.name.startswith(('Glass_', 'SGl')) or (o.type == 'MESH' and o.data.materials and all(m and m.name.split('.')[0] in ('glass', 'wglass', 'rglass', 'car_glass') for m in o.data.materials)):
            o.hide_render = True
    for o in bpy.data.objects:                                   # листва в глубине — простыми оболочками, той же формы, что в прогулке
        if a.get('zleaf') == '1':                                # …или настоящие листья: браузер сам найдёт их внутри оболочки
            o.hide_render = True if o.name.startswith('PRX_') else o.hide_render
        elif o.get('leaf'):
            o.hide_render = True
        elif o.name.startswith('PRX_'):
            o.hide_render = False
    for m in bpy.data.materials:                                 # стекло бывает частью рамы: делаем его полностью прозрачным
        if m.use_nodes and m.name.split('.')[0] in ('glass', 'wglass', 'rglass', 'car_glass'):
            t_ = m.node_tree; b_ = t_.nodes.new('ShaderNodeBsdfTransparent'); [t_.links.new(b_.outputs[0], o_.inputs[0]) for o_ in t_.nodes if o_.type == 'OUTPUT_MATERIAL']
    cy.use_adaptive_sampling = False; cy.samples = 1; cy.max_bounces = 0; cy.filter_width = .01; sc.render.resolution_x, sc.render.resolution_y = 2048, 1024; sc.view_layers[0].use_pass_z = True; sc.view_layers[0].cycles.denoising_store_passes = False; cy.use_denoising = False
    for job in a['jobs'].split(';'):
        cam, _, _, path = job.split('|'); x, z, h, yaw = map(float, cam.split(',')[1:]); co = bpy.data.objects.new('PanoZ', bpy.data.cameras.new('PanoZ')); cd = co.data; cd.type = 'PANO'; cd.panorama_type = 'EQUIRECTANGULAR'; cd.clip_start = .02; sc.collection.objects.link(co)
        co.location = (x, -z, h); co.rotation_euler = (math.pi / 2, 0, math.radians(yaw)); sc.camera = co; sc.render.filepath = path.replace('.exr', '_z.exr'); bpy.ops.render.render(write_still=True)
    print('ZMAP готово', flush=True)

if a.get('anim'):                                                # видео: anim=x,z,h,цель_x,цель_z>x,z,h,цель_x,цель_z,объектив,сдвиг кадры=1-180 dir=… (готовые кадры пропускает — можно продолжить)
    import os
    p0, p1 = a['anim'].split('>'); p0 = list(map(float, p0.split(','))); p1 = list(map(float, p1.split(','))); f0, f1 = map(int, a.get('frames', '1-180').split('-')); n0, n1 = map(int, a.get('span', a.get('frames', '1-180')).split('-'))
    cd = bpy.data.cameras.new('Move'); co = bpy.data.objects.new('Move', cd); sc.collection.objects.link(co); sc.camera = co; cd.lens, cd.shift_y = p1[5], p1[6]; cd.clip_start = .05; co.rotation_mode = 'QUATERNION'
    for fr in range(n0 - 1, n1 + 2):                             # ровный ход камеры без рывков
        k = (fr - n0) / (n1 - n0); v = [u + (w_ - u) * k for u, w_ in zip(p0, p1)]; co.location = (v[0], -v[1], v[2]); co.rotation_quaternion = Vector((v[3] - v[0], v[1] - v[4], 0)).to_track_quat('-Z', 'Y'); co.keyframe_insert('location', frame=fr); co.keyframe_insert('rotation_quaternion', frame=fr)
    sc.render.use_motion_blur = a.get('blur', '1') == '1'; sc.render.motion_blur_shutter = .4; cy.samples = int(a.get('spp', 48)); sc.render.resolution_x, sc.render.resolution_y = map(int, a.get('res', '1280x720').split('x'))
    for fr in range(f0, f1 + 1, int(a.get('step', 1))):
        o = '%s/%04d.exr' % (a['dir'], fr)
        if os.path.exists(o) or os.path.exists(o[:-3] + 'png'):
            continue
        sc.frame_set(fr); cy.seed = fr; sc.render.filepath = o; t = time.time(); bpy.ops.render.render(write_still=True); print('КАДР', fr, round(time.time() - t, 1), 'с', flush=True)

if a.get('shots'):                                               # фильм: shots=файл.txt, строка «имя кадр0 кадров x,z,h,цx,цz,цh,объектив > … [> …]»; test=1 — только начало и конец; only=имя,имя
    import os
    cd = bpy.data.cameras.new('Film'); co = bpy.data.objects.new('Film', cd); sc.collection.objects.link(co); sc.camera = co; cd.clip_start = .05; cd.clip_end = 3000; co.rotation_mode = 'QUATERNION'; test = a.get('test') == '1'; only = a.get('only', '').split(',') if a.get('only') else None
    sc.render.motion_blur_shutter = .5; cy.samples = int(a.get('spp', 64)); sc.render.resolution_x, sc.render.resolution_y = map(int, a.get('res', '1920x1080').split('x')); fps = 24; tk = float(a.get('time', 1.25))
    def path(P, k):                                              # плавная кривая через точки (Катмулл — Ром)
        n = len(P) - 1; u = k * n; i = max(0, min(int(u), n - 1)); t = u - i; p1, p2 = P[i], P[i + 1]; p0 = P[i - 1] if i else [2 * q - w for q, w in zip(p1, p2)]; p3 = P[i + 2] if i + 2 <= n else [2 * w - q for q, w in zip(p1, p2)]
        return [.5 * (2 * b + (c - a_) * t + (2 * a_ - 5 * b + 4 * c - d) * t * t + (3 * b - a_ - 3 * c + d) * t ** 3) for a_, b, c, d in zip(p0, p1, p2, p3)]
    for ln in open(a['shots'], encoding='utf-8'):
        ln = ln.split('#')[0].strip()
        if not ln:
            continue
        nm, g0, n, rest = ln.split(None, 3); g0, n = int(g0), int(n); P = [list(map(float, q.split(','))) for q in rest.split('>')]
        if only and nm not in only:
            continue
        sc.render.use_motion_blur = a.get('blur', '1') == '1' and not test; co.animation_data_clear(); cd.animation_data_clear()
        for i in range(-1, n + 1):                               # сцена идёт в 30 кадрах/с, фильм в 24: шаг времени 1.25
            k = i / (n - 1); v = path(P, k)
            fr = g0 + i * tk; co.location = (v[0], -v[1], v[2]); q_ = Vector((v[3] - v[0], v[1] - v[4], v[5] - v[2])).to_track_quat('-Z', 'Y'); co.rotation_quaternion = q_ if i < 0 or q_.dot(last) >= 0 else -q_; last = co.rotation_quaternion.copy(); cd.lens = v[6]
            co.keyframe_insert('location', frame=fr); co.keyframe_insert('rotation_quaternion', frame=fr); cd.keyframe_insert('lens', frame=fr)
        for ac in (co.animation_data.action, cd.animation_data.action):
            for fc in ac.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = 'LINEAR'
        for i in ([min(n, int(a['pick'])) - 1] if a.get('pick') else [0, n - 1] if test else range(n)):
            o = '%s/%s_%04d.exr' % (a['dir'], nm, i + 1)
            if os.path.exists(o) or os.path.exists(o[:-3] + 'png') or os.path.exists(o[:-3] + 'jpg'):
                continue
            fr = g0 + i * tk + float(a.get('nudge', 0)); sc.frame_set(int(fr // 1), subframe=fr % 1); cy.seed = i; sc.render.filepath = o; t = time.time(); bpy.ops.render.render(write_still=True); print('КАДР', nm, i + 1, round(time.time() - t, 1), 'с', flush=True)
