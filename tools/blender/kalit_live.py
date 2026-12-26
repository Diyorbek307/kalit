# -*- coding: utf-8 -*-
"""Живой Blender для сайта: сцена открыта постоянно, сайт присылает камеру, обратно уходит кадр Cycles.
Обычно его запускает и переключает между комнатами server/live-blender.mjs. Комнаты и свет — live/rooms.json.
run.ps1 kalit_live.py <лог> room=liv scenes=папка_сцен site=http://127.0.0.1:5173 key=файл_ключа
Blender сам ходит на сайт за заданиями (долгий запрос), поэтому может стоять и на арендованной видеокарте.
bench=папка — без сайта: два кадра и замер времени. Код выхода 10 — людям нужна другая комната."""
import bpy, sys, os, math, time, json, tempfile, urllib.request, urllib.error
T00 = time.time(); a = dict(x.split('=', 1) for x in sys.argv[sys.argv.index('--') + 1:]); HERE = os.path.dirname(os.path.abspath(__file__))
LV = a; RM = json.load(open(HERE + '/live/rooms.json', encoding='utf-8'))[a['room']]
where = lambda n: os.path.normpath(os.path.join(HERE, '../../assets-inbox/polyhaven_ext', n[10:])) if n.startswith('polyhaven:') else os.path.join(LV['scenes'], n)
sys.argv = ['blender', '--'] + ['%s=%s' % (k, where(v) if k in ('blend', 'hdr', 'back') else v) for k, v in RM.items() if k not in ('cam', 'haze')]
exec(compile(open(HERE + '/kalit_render.py', encoding='utf-8').read(), 'kalit_render.py', 'exec'))   # свет, материалы, цвет — один в один как в фильме
a = LV

if RM.get('haze'):                                               # воздушная дымка улицы — та же, что в denoise.py: дальность_м,r,g,b
    hz = list(map(float, RM['haze'].split(','))); sc.view_layers[0].use_pass_z = True; sc.use_nodes = True; T = sc.node_tree; T.nodes.clear()
    rl, out_, bl, mx = (T.nodes.new('CompositorNode' + k) for k in ('RLayers', 'Composite', 'Blur', 'MixRGB'))
    def mm(op, x, y):
        m = T.nodes.new('CompositorNodeMath'); m.operation = op
        for i, v in enumerate((x, y)): T.links.new(v, m.inputs[i]) if hasattr(v, 'links') else setattr(m.inputs[i], 'default_value', v)
        return m.outputs[0]
    z = rl.outputs['Depth']; k = mm('MULTIPLY', mm('SUBTRACT', 1, mm('POWER', 2.71828, mm('DIVIDE', mm('MAXIMUM', mm('SUBTRACT', mm('MINIMUM', z, 4000), 18), 0), -hz[0]))), mm('LESS_THAN', z, 4000))
    bl.filter_type = 'GAUSS'; bl.size_x = bl.size_y = 3; T.links.new(k, bl.inputs[0]); T.links.new(bl.outputs[0], mx.inputs[0]); T.links.new(rl.outputs['Image'], mx.inputs[1]); mx.inputs[2].default_value = (*hz[1:4], 1); T.links.new(mx.outputs[0], out_.inputs[0])

cd = bpy.data.cameras.new('Live'); co = bpy.data.objects.new('Live', cd); sc.collection.objects.link(co); sc.camera = co
cd.clip_start = .05; cd.clip_end = 3000; cd.sensor_fit = 'VERTICAL'; sc.render.use_motion_blur = False
cy.use_denoising = True
q = sc.render.image_settings; q.file_format = 'JPEG'; q.quality = 93
TMP = os.path.join(tempfile.gettempdir(), 'kalit_live_%d.jpg' % os.getpid())
# ступени: доля размера, образцов, порог шума, шумоочистка (быстрая на видеокарте — первой, точная — последней)
STAGES = [(.5, 24, .12, 'OPTIX'), (1, 48, .05, 'OPENIMAGEDENOISE')]


def shoot(j, st, path=TMP):
    k, spp, noise, dn = st
    co.location = (j['x'], -j['z'], j['y']); co.rotation_euler = (math.pi / 2 + j['pitch'], 0, j['yaw']); cd.angle_y = math.radians(j['fov'])
    sc.render.resolution_x, sc.render.resolution_y = max(16, round(j['w'] * k)), max(16, round(j['h'] * k))
    cy.samples = spp; cy.adaptive_threshold = noise; cy.denoiser = dn
    if dn == 'OPENIMAGEDENOISE':
        cy.denoising_use_gpu = a.get('oidn', 'gpu') == 'gpu'; cy.denoising_prefilter = 'ACCURATE'; cy.denoising_quality = 'HIGH'
    sc.render.filepath = path; t = time.time(); bpy.ops.render.render(write_still=True); return time.time() - t


cx, cz, cyaw, cpitch = map(float, RM['cam'].split(',')); START = dict(x=cx, y=1.62, z=cz, yaw=math.radians(cyaw), pitch=math.radians(cpitch), fov=66)
shoot(dict(START, w=640, h=360), STAGES[0]); print('ГОТОВ', a['room'], 'загрузка', round(time.time() - T00, 1), 'с', flush=True)      # разогрев: сцена уже в видеопамяти
if a.get('bench'):
    os.makedirs(a['bench'], exist_ok=True)
    for n, st in enumerate(STAGES):
        print('ЗАМЕР', a['room'], n, round(shoot(dict(START, w=1600, h=900), st, '%s/%s_%d.jpg' % (a['bench'], a['room'], n)), 2), 'с', flush=True)
    os.system('nvidia-smi --query-gpu=memory.used --format=csv,noheader'); sys.stdout.flush(); os._exit(0)

SITE = a.get('site', 'http://127.0.0.1:5173').rstrip('/'); KEY = open(a['key'], encoding='utf-8').read().strip()


def call(path, data=None, wait=30):
    r = urllib.request.Request(SITE + path, data=data, headers={'X-Live-Key': KEY, 'Content-Type': 'image/jpeg'}, method='POST' if data is not None else 'GET')
    with urllib.request.urlopen(r, timeout=wait) as x:
        return x.status, x.read()


boss = None
if a.get('parent') and os.name == 'nt':                          # окно запуска закрыли — Blender не остаётся висеть в памяти
    import ctypes
    K32 = ctypes.windll.kernel32; K32.OpenProcess.restype = ctypes.c_void_p; K32.WaitForSingleObject.argtypes = (ctypes.c_void_p, ctypes.c_uint32); boss = K32.OpenProcess(0x100000, False, int(a['parent']))
    if not boss: os._exit(0)
while True:
    if boss and K32.WaitForSingleObject(boss, 0) == 0:
        os._exit(0)
    try:
        s, b = call('/api/live/next?room=' + a['room'])
        if s == 205:                                             # людям нужна другая комната
            print('СМЕНА', flush=True); os._exit(10)
        if s != 200:
            continue
        j = json.loads(b); T = []
        for i, st in enumerate(STAGES):
            T.append(round(shoot(j, st), 2))
            s, _ = call('/api/live/done?id=%s&stage=%d&last=%d' % (j['id'], i, i == len(STAGES) - 1), open(TMP, 'rb').read())
            if s == 205:                                         # человек уже ушёл дальше
                break
        print('КАДР', j['id'], T, flush=True)
    except (urllib.error.URLError, OSError) as e:
        print('связь', e, flush=True); time.sleep(2)
