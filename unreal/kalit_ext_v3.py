# Kalit: экстерьер, третий проход (22.12) — то, что выдавало 3D на пробах ext_v2.
# Вызывается из kalit_exterior.py (стадия after) после земли и соседей, до камер:
#   современные фонари/скамейки вместо кованых и крашеных, живые деревья вместо сухих, без высоких сорняков,
#   кочки травы у камер, машины на парковке и у бордюра, соседние дома (Fab, CC BY) рядами, двор по зонам
#   (окантовка плитки, детская площадка, деревья в приствольных кругах), вход в дом B (козырёк, площадка, дверь, домофон).
# Источники моделей и лицензии: assets-inbox/v9_rooms/README.md и source.md в каждой папке assets-inbox/fab.
import math
import os
import random

import unreal

G = {}
CM = 100.0
FAB = None
rnd = random.Random(22122026)


def init(g):
    global FAB
    G.update(g)
    FAB = os.path.join(G['ROOT'], 'assets-inbox', 'fab')


def say(m):
    G['say'](m)


def A():
    return G['actors_sub']


# ---------------------------------------------------------------- импорт и расстановка
def imp(src, dest):
    assets = G['assets']
    if not os.path.exists(src):
        say('СБОЙ: нет файла ' + src)
        return []
    if not assets.does_directory_have_assets(dest):
        t = unreal.AssetImportTask()
        t.filename = src
        t.destination_path = dest
        t.automated = True
        t.replace_existing = True
        t.save = True
        G['tools'].import_asset_tasks([t])
    out = []
    for ap in assets.list_assets(dest, recursive=True, include_folder=False):
        a = unreal.load_asset(ap)
        if isinstance(a, unreal.StaticMesh):
            try:                                     # трассировщик берёт у Nanite упрощённый fallback — нужна полная сетка
                ns = a.get_editor_property('nanite_settings')
                if ns.get_editor_property('enabled'):
                    ns.set_editor_property('enabled', False)
                    a.set_editor_property('nanite_settings', ns)
                    assets.save_asset(a.get_path_name())
            except Exception:
                pass
            out.append(a)
    return out


def ph_mesh(name):
    for ap in G['assets'].list_assets('/Game/PolyHaven/' + name, recursive=True, include_folder=False):
        a = unreal.load_asset(ap)
        if isinstance(a, unreal.StaticMesh):
            return a
    return None


def gbox(meshes):
    lo = [1e9] * 3
    hi = [-1e9] * 3
    for m in meshes:
        b = m.get_bounding_box()
        for i, k in enumerate('xyz'):
            lo[i] = min(lo[i], getattr(b.min, k))
            hi[i] = max(hi[i], getattr(b.max, k))
    return lo, hi


def place(meshes, x, y, yaw=0.0, scale=1.0, label='X', folder='KalitExt/V3', z0=0.0, mats=None, dress=False, along_x=None):
    """Группа мешей одной модели (общие координаты): низ на z0, центр габарита в (x, y) м, поворот yaw.
    along_x=True/False — повернуть так, чтобы длинная сторона шла вдоль X/Y мира (машины, скамейки)."""
    if not meshes:
        return []
    lo, hi = gbox(meshes)
    if along_x is not None and ((hi[0] - lo[0]) >= (hi[1] - lo[1])) != along_x:
        yaw += 90.0
    s = scale
    cx, cy = (lo[0] + hi[0]) / 2 * s, (lo[1] + hi[1]) / 2 * s
    c, sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    loc = unreal.Vector(x * CM - (cx * c - cy * sn), y * CM - (cx * sn + cy * c), z0 * CM - lo[2] * s)
    out = []
    for i, m in enumerate(meshes):
        a = A().spawn_actor_from_class(unreal.StaticMeshActor, loc, unreal.Rotator(roll=0, pitch=0, yaw=yaw))
        a.set_actor_label('%s_%d' % (label, i) if len(meshes) > 1 else label)
        a.set_folder_path(folder)
        a.static_mesh_component.set_static_mesh(m)
        a.set_actor_scale3d(unreal.Vector(s, s, s))
        if mats:
            for j in range(a.static_mesh_component.get_num_materials()):
                nm = (m.get_material(j).get_name() if m.get_material(j) else '').lower()
                for key, mat in mats.items():
                    if key == '*' or key in nm:
                        a.static_mesh_component.set_material(j, mat)
                        break
        if dress:
            a.tags = [unreal.Name('kalit_dress')]
        out.append(a)
    return out


def size_of(meshes):
    lo, hi = gbox(meshes)
    return [(hi[i] - lo[i]) / CM for i in range(3)]


# ---------------------------------------------------------------- простые материалы
PLAIN_ROUGH = '''
float3 n = normalize(N); float3 a = abs(n);
float2 uv = (a.z > 0.7) ? Pw.xy : ((a.x > a.y) ? Pw.yz : Pw.xz);
return uv / 250.0;
'''


def plain_master():
    """Плоский цвет, но шероховатость не постоянная: своя маска roughness_breakup (тайл 2,5 м) ±Breakup."""
    E, P, V, C, op, custom, sampler = (G[k] for k in ('E', 'P', 'V', 'C', 'op', 'custom', 'sampler'))
    mel = G['mel']
    m = G['new_mat']('M_ExtPlain')
    wp = E(m, unreal.MaterialExpressionWorldPosition, -1200, 0)
    nw = E(m, unreal.MaterialExpressionVertexNormalWS, -1200, 120)
    uv = custom(m, PLAIN_ROUGH, G['CMOT'].CMOT_FLOAT2, [('Pw', wp), ('N', nw)], -1000, 0, 'world uv')
    br = sampler(m, 'Breakup', unreal.MaterialSamplerType.SAMPLERTYPE_MASKS,
                 G['tex']('roughness_breakup.png', 'mask', G['IMPERF']), uv, -800, 0)
    d = op(m, unreal.MaterialExpressionSubtract, (br, 'R'), C(m, 0.5, -800, 300), -600, 0)
    r = op(m, unreal.MaterialExpressionAdd, P(m, 'Rough', 0.5, -600, 200), op(m, unreal.MaterialExpressionMultiply, d, P(m, 'Breakup', 0.15, -800, 400), -500, 300), -350, 200)
    mel.connect_material_property(V(m, 'BaseColor', (0.5, 0.5, 0.5), -350, -200), '', unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(P(m, 'Metal', 0.0, -350, 400), '', unreal.MaterialProperty.MP_METALLIC)
    mel.connect_material_property(P(m, 'Spec', 0.5, -350, 500), '', unreal.MaterialProperty.MP_SPECULAR)
    em = op(m, unreal.MaterialExpressionMultiply, V(m, 'Emissive', (1.0, 0.78, 0.55), -500, 650), P(m, 'Glow', 0.0, -500, 800), -350, 650)
    mel.connect_material_property(em, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    return G['finish'](m)


def paint_master():
    """Лак машин: Clear Coat (верхний слой 1, шероховатость лака 0,03)."""
    mel = G['mel']
    m = G['new_mat']('M_ExtCarPaint')
    m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_CLEAR_COAT)
    mel.connect_material_property(G['V'](m, 'BaseColor', (0.3, 0.3, 0.3), -300, 0), '', unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(G['P'](m, 'Metal', 0.6, -300, 100), '', unreal.MaterialProperty.MP_METALLIC)
    mel.connect_material_property(G['P'](m, 'Rough', 0.35, -300, 200), '', unreal.MaterialProperty.MP_ROUGHNESS)
    names = [n for n in dir(unreal.MaterialProperty) if n.startswith('MP_')]
    cc = [n for n in names if 'CLEAR' in n or 'CUSTOM' in n]
    say('свойства лака: %s' % ', '.join(cc))
    for val, keys in ((1.0, ('MP_CUSTOM_DATA0', 'MP_CLEAR_COAT', 'MP_CUSTOM_DATA_0')), (0.03, ('MP_CUSTOM_DATA1', 'MP_CLEAR_COAT_ROUGHNESS', 'MP_CUSTOM_DATA_1'))):
        k = next((k for k in keys if k in names), None)
        if k:
            mel.connect_material_property(G['C'](m, val, -300, 300 + 100 * val), '', getattr(unreal.MaterialProperty, k))
    return G['finish'](m)


MATS = {}


def mat(name, rgb, rough=0.5, metal=0.0, glow=0.0, emissive=(1.0, 0.78, 0.55)):
    if name not in MATS:
        MATS[name] = G['mi']('Ext' + name, MATS['_plain'], None, {'Rough': rough, 'Metal': metal, 'Glow': glow},
                             {'BaseColor': rgb, 'Emissive': emissive})
    return MATS[name]


def cube(label, m, cx, cy, sx, sy, sz, z0=0.0, folder='KalitExt/V3', yaw=0.0):
    a = G['box'](label, m, cx, cy, sx, sy, sz, z0, folder)
    if yaw:
        a.set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=yaw), False)
    return a


# ---------------------------------------------------------------- зоны участка
YARD = (-77.0, 73.0, -29.0, 33.0)


def in_rect(x, y, r, pad=0.0):
    return r[0] - pad <= x <= r[1] + pad and r[2] - pad <= y <= r[3] + pad


def on_street(x, y, pad=0.0):
    return (36.8 - pad <= y <= 51.2 + pad) or (-89.2 - pad <= x <= -74.8 + pad)


def bounds_of(label):
    a = G['by_label'](label)
    if not a:
        return None
    o, e = a.get_actor_bounds(False)
    return ((o.x - e.x) / CM, (o.x + e.x) / CM, (o.y - e.y) / CM, (o.y + e.y) / CM)


def hide_dress_in(rect, pad=2.0):
    n = 0
    for a in G['all_actors']():
        if a.actor_has_tag('kalit_dress'):
            p = a.get_actor_location()
            if in_rect(p.x / CM, p.y / CM, rect, pad):
                a.set_actor_hidden_in_game(True)
                n += 1
    return n


# ---------------------------------------------------------------- 1. озеленение и малые формы
def redress():
    tree = ph_mesh('tree_small_02')
    shr = [m for m in (ph_mesh('shrub_01'), ph_mesh('shrub_04')) if m]
    seat = imp(os.path.join(G['ROOT'], 'assets-inbox', 'polyhaven_v9', 'modular_street_seating', 'modular_street_seating_2k.gltf'),
               '/Game/KalitExt/PH/modular_street_seating')
    cnt = {}
    lamps, benches = [], []
    for a in list(G['all_actors']()):
        if not a.actor_has_tag('kalit_dress') or not isinstance(a, unreal.StaticMeshActor):
            continue
        sm = a.static_mesh_component.static_mesh
        p = sm.get_path_name().lower() if sm else ''
        if 'island_tree' in p and tree:                         # корявые «сухие» деревья → живое лиственное
            a.static_mesh_component.set_static_mesh(tree)
            k = rnd.uniform(1.15, 1.5)
            a.set_actor_scale3d(unreal.Vector(k, k, k))
            a.set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=rnd.uniform(0, 360)), False)
            cnt['деревья заменены'] = cnt.get('деревья заменены', 0) + 1
        elif 'lamppost' in p or 'street_lamp' in p:
            lamps.append(a.get_actor_location())
            A().destroy_actor(a)
        elif 'bench' in p:
            benches.append((a.get_actor_location(), a.get_actor_rotation().yaw))
            A().destroy_actor(a)
        elif 'grass_medium_02' in p:                            # высокие «сорняки» у бордюра
            A().destroy_actor(a)
            cnt['сорняки убраны'] = cnt.get('сорняки убраны', 0) + 1
        elif ('shrub_02' in p or 'shrub_03' in p) and shr:
            a.static_mesh_component.set_static_mesh(rnd.choice(shr))
            cnt['кусты заменены'] = cnt.get('кусты заменены', 0) + 1
    # современные фонари: прямой столб, плоская LED-голова (генератор — модели Fab в сантиметрах, смотрим ниже)
    pole = mat('PoleGraphite', (0.035, 0.036, 0.038), 0.42, 0.3)
    led = mat('LedPanel', (0.85, 0.85, 0.82), 0.3, 0.0, G['env']('KALIT_EXT_LAMPS', 0.0), (1.0, 0.82, 0.62))
    fab_lamps = fab_lamp_meshes()
    for i, p in enumerate(lamps):
        x, y = p.x / CM, p.y / CM
        street = on_street(x, y, 4.0)
        if fab_lamps:
            ms = fab_lamps['street' if street else 'yard']
            m = rnd.choice(ms)
            place([m], x, y, yaw=rnd.choice((0, 90, 180, 270)), label='Lamp_%02d' % i, folder='KalitExt/Lamps',
                  mats={'*': pole}, dress=True)
            if G['env']('KALIT_EXT_LAMPS', 0.0) > 0:           # вечер: LED 3000 K, конус вниз
                h = size_of([m])[2]
                L = A().spawn_actor_from_class(unreal.SpotLight, unreal.Vector(x * CM, y * CM, (h - 0.25) * CM),
                                               unreal.Rotator(roll=0, pitch=-90, yaw=0))
                L.set_actor_label('LampLight_%02d' % i)
                L.set_folder_path('KalitExt/Lamps')
                lc = L.spot_light_component
                lc.set_intensity(6000.0 if street else 2500.0)
                lc.set_editor_property('use_temperature', True)
                lc.set_editor_property('temperature', 3000.0)
                lc.set_editor_property('outer_cone_angle', 62.0)
                lc.set_editor_property('inner_cone_angle', 35.0)
                lc.set_editor_property('attenuation_radius', 3000.0)
                lc.set_editor_property('source_radius', 18.0)
        else:
            h = 6.0 if street else 3.6
            cube('Lamp_%02d_pole' % i, pole, x, y, 0.11, 0.11, h, folder='KalitExt/Lamps').tags = [unreal.Name('kalit_dress')]
            cube('Lamp_%02d_head' % i, pole, x + 0.3, y, 0.7, 0.16, 0.07, h - 0.07, folder='KalitExt/Lamps').tags = [unreal.Name('kalit_dress')]
            cube('Lamp_%02d_led' % i, led, x + 0.35, y, 0.55, 0.11, 0.01, h - 0.08, folder='KalitExt/Lamps').tags = [unreal.Name('kalit_dress')]
    for i, (p, yaw) in enumerate(benches):
        place(seat, p.x / CM, p.y / CM, yaw=yaw, label='Seat_%02d' % i, folder='KalitExt/Benches', dress=True)
    cnt['фонари'] = len(lamps)
    cnt['скамейки'] = len(benches)
    say('озеленение и малые формы: ' + ', '.join('%s %d' % kv for kv in cnt.items()) +
        ('; фонари Fab' if fab_lamps else '; фонари генератором (Fab-набор не разобрался)'))
    return seat


def fab_lamp_meshes():
    ms = imp(os.path.join(FAB, 'street_lamps_90_ztr', 'street_lamp_set.fbx'), '/Game/KalitExt/Fab/Lamps')
    by = {}
    for m in ms:
        n = m.get_name().lower()
        for code in ('090', '010', '091', '068', '037', '041'):
            if n.endswith(code) or ('lamp' + code) in n or ('_' + code) in n:
                by[code] = m
    say('фонари Fab: мешей %d, нужные %s' % (len(ms), sorted(by)))
    yard = [by[c] for c in ('090', '010') if c in by]
    street = [by[c] for c in ('068', '037', '041') if c in by]
    if not yard or not street:
        return None
    # проверка масштаба: улица 4,8–5,8 м
    h = size_of([street[0]])[2]
    if not 3.0 < h < 9.0:
        say('фонари Fab: высота %.1f м — не то, беру генератор' % h)
        return None
    return {'yard': yard, 'street': street}


def grass_tufts():
    """Объёмная трава у камер: кочки grass_medium_01 (Poly Haven, CC0), низкие, только на газоне."""
    g = ph_mesh('grass_medium_01')
    if not g:
        say('нет grass_medium_01')
        return
    park = bounds_of('Kalit_Parking')
    blocks = [((lo[0] / CM, hi[0] / CM, lo[1] / CM, hi[1] / CM)) for lo, hi, _ in G['BOXES'].values()]
    n = 0
    for label, p, t, f, fit, crop in G['SHOTS']:
        if crop != 'eye':
            continue
        yaw = math.atan2(t[1] - p[1], t[0] - p[0])
        for _ in range(420):
            d = 2.0 + 24.0 * rnd.random() ** 1.6
            ang = yaw + math.radians(rnd.uniform(-48, 48))
            x, y = p[0] + d * math.cos(ang), p[1] + d * math.sin(ang)
            if in_rect(x, y, YARD, 0.3) or on_street(x, y, 0.4) or (park and in_rect(x, y, park, 0.3)):
                continue
            if any(in_rect(x, y, b, 1.0) for b in blocks):
                continue
            a = A().spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x * CM, y * CM, 0),
                                           unreal.Rotator(roll=0, pitch=0, yaw=rnd.uniform(0, 360)))
            a.static_mesh_component.set_static_mesh(g)
            k = rnd.uniform(0.35, 0.7)
            a.set_actor_scale3d(unreal.Vector(k * rnd.uniform(0.8, 1.3), k * rnd.uniform(0.8, 1.3), k * rnd.uniform(0.25, 0.45)))
            a.set_actor_label('Tuft_%04d' % n)
            a.set_folder_path('KalitExt/Tufts')
            n += 1
    say('кочки травы у камер: %d' % n)


# ---------------------------------------------------------------- 2. двор
def yard():
    edge = mat('EdgeStone', (0.42, 0.41, 0.39), 0.75)
    x0, x1, y0, y1 = YARD
    k = 0
    for (cx, cy, sx, sy) in (((x0 + x1) / 2, y0, x1 - x0, 0.12), ((x0 + x1) / 2, y1, x1 - x0, 0.12),
                             (x0, (y0 + y1) / 2, 0.12, y1 - y0), (x1, (y0 + y1) / 2, 0.12, y1 - y0)):
        cube('YardEdge_%d' % k, edge, cx, cy, sx, sy, 0.06, folder='KalitExt/Yard')
        k += 1
    # детская площадка между B и C: мягкое покрытие двух цветов, качели и горка — простые современные формы
    rub1 = mat('RubberTerracotta', (0.42, 0.16, 0.10), 0.92)
    rub2 = mat('RubberSage', (0.20, 0.27, 0.18), 0.92)
    steel = mat('PlaySteel', (0.05, 0.06, 0.06), 0.4, 0.5)
    oak = mat('PlayOak', (0.36, 0.24, 0.14), 0.6)
    cube('Play_Rubber1', rub1, 21.5, -8.0, 11.0, 9.0, 0.03, 0.015, folder='KalitExt/Yard')
    cube('Play_Rubber2', rub2, 21.5, -8.0, 5.0, 4.0, 0.035, 0.016, folder='KalitExt/Yard')
    for dx in (-1.6, 1.6):
        cube('Play_SwingPost', steel, 18.0 + dx, -11.0, 0.09, 0.09, 2.4, folder='KalitExt/Yard')
    cube('Play_SwingBeam', steel, 18.0, -11.0, 3.4, 0.09, 0.09, 2.4, folder='KalitExt/Yard')
    for dx in (-0.6, 0.6):
        cube('Play_Seat', oak, 18.0 + dx, -11.0, 0.45, 0.2, 0.04, 0.45, folder='KalitExt/Yard')
        for sx in (-0.18, 0.18):
            cube('Play_Rope', steel, 18.0 + dx + sx, -11.0, 0.015, 0.015, 1.95, 0.49, folder='KalitExt/Yard')
    cube('Play_SlideDeck', oak, 25.0, -6.5, 1.4, 1.4, 0.08, 1.2, folder='KalitExt/Yard')
    for dx, dy in ((-0.65, -0.65), (0.65, -0.65), (-0.65, 0.65), (0.65, 0.65)):
        cube('Play_SlidePost', steel, 25.0 + dx, -6.5 + dy, 0.08, 0.08, 1.9, folder='KalitExt/Yard')
    slide = cube('Play_Slide', mat('SlideSteel', (0.62, 0.63, 0.64), 0.18, 1.0), 25.0, -8.6, 0.6, 2.9, 0.03, 0.55, folder='KalitExt/Yard')
    slide.set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=0), False)
    slide.set_actor_rotation(unreal.Rotator(roll=-24, pitch=0, yaw=0), False)
    hide_dress_in((15.5, 27.5, -13.0, -3.0), 0.5)
    # деревья в приствольных кругах по краю двора (металлическая окантовка, мульча)
    tree = ph_mesh('tree_small_02')
    mulch = mat('Mulch', (0.10, 0.075, 0.055), 0.95)
    rim = mat('CortenRim', (0.20, 0.09, 0.05), 0.6, 0.4)
    spots = [(-48, 24), (-30, 24), (-14, 24), (24, 24), (56, 24), (64, -20), (-60, -21), (30, -24)]
    for i, (x, y) in enumerate(spots):
        cube('Pit_%d_mulch' % i, mulch, x, y, 2.2, 2.2, 0.03, folder='KalitExt/Yard')
        for (cx, cy, sx, sy) in ((x, y - 1.12, 2.3, 0.02), (x, y + 1.12, 2.3, 0.02), (x - 1.12, y, 0.02, 2.3), (x + 1.12, y, 0.02, 2.3)):
            cube('Pit_%d_rim' % i, rim, cx, cy, sx, sy, 0.05, folder='KalitExt/Yard')
        if tree:
            a = A().spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x * CM, y * CM, 0),
                                           unreal.Rotator(roll=0, pitch=0, yaw=rnd.uniform(0, 360)))
            a.static_mesh_component.set_static_mesh(tree)
            k = rnd.uniform(1.1, 1.35)
            a.set_actor_scale3d(unreal.Vector(k, k, k))
            a.set_actor_label('YardTree_%d' % i)
            a.set_folder_path('KalitExt/Yard')
            a.tags = [unreal.Name('kalit_dress')]
    say('двор: окантовка плитки, детская площадка (покрытие, качели, горка), деревья в кругах %d' % len(spots))


# ---------------------------------------------------------------- 3. машины
CAR_COLORS = [(0.62, 0.63, 0.64), (0.02, 0.022, 0.025), (0.30, 0.32, 0.34), (0.55, 0.54, 0.50), (0.08, 0.12, 0.20), (0.36, 0.05, 0.05)]


def cars(paint):
    ms = imp(os.path.join(FAB, 'car_sedan_mmcworks', 'generic_sedan_car.glb'), '/Game/KalitExt/Fab/Car')
    if not ms:
        return
    L = max(size_of(ms)[:2])
    slots = sorted({(m.get_material(j).get_name() if m.get_material(j) else '-') for m in ms for j in range(len(m.static_materials))})
    say('машина: мешей %d, длина %.1f м, слоты %s' % (len(ms), L, ', '.join(slots[:14])))
    paint_keys = [k for k in ('paint', 'body', 'car_paint', 'carpaint') if any(k in s.lower() for s in slots)]
    spots = []
    park = bounds_of('Kalit_Parking')
    if park:
        x0, x1, y0, y1 = park
        long_x = (x1 - x0) >= (y1 - y0)
        # разметка: белые полосы через 2,6 м поперёк длинной стороны
        white = mat('Marking', (0.70, 0.70, 0.68), 0.7)
        if long_x:
            n = int((x1 - x0) // 2.6)
            for i in range(n + 1):
                cube('ParkLine_%d' % i, white, x0 + 0.5 + i * 2.6, y0 + 2.6, 0.12, 5.0, 0.004, 0.012, folder='KalitExt/Parking')
            idx = rnd.sample(range(n), min(5, n))
            spots += [(x0 + 0.5 + (i + 0.5) * 2.6, y0 + 2.6, False) for i in idx]
        else:
            n = int((y1 - y0) // 2.6)
            for i in range(n + 1):
                cube('ParkLine_%d' % i, white, x0 + 2.6, y0 + 0.5 + i * 2.6, 5.0, 0.12, 0.004, 0.012, folder='KalitExt/Parking')
            idx = rnd.sample(range(n), min(5, n))
            spots += [(x0 + 2.6, y0 + 0.5 + (i + 0.5) * 2.6, True) for i in idx]
        say('парковка %.0f..%.0f × %.0f..%.0f м: разметка, машин %d' % (x0, x1, y0, y1, len(idx)))
    # у бордюра вдоль улицы (полоса у y≈38,2), не перед камерами
    spots += [(-40.0, 38.3, True), (12.0, 38.3, True), (31.0, 49.7, True)]
    for i, (x, y, along_x) in enumerate(spots):
        col = CAR_COLORS[i % len(CAR_COLORS)]
        mats = {}
        if paint_keys:
            pm = G['mi']('ExtCarPaint_%d' % i, paint, None, {'Metal': 0.5 if col[0] > 0.25 else 0.2, 'Rough': 0.35}, {'BaseColor': col})
            for k in paint_keys:
                mats[k] = pm
        place(ms, x, y, yaw=rnd.choice((0.0, 180.0)) + rnd.uniform(-2.5, 2.5), label='Car_%d' % i, folder='KalitExt/Cars',
              mats=mats, along_x=along_x)
        hide_dress_in((x - 2.6, x + 2.6, y - 2.6, y + 2.6), 0.0)


# ---------------------------------------------------------------- 4. соседи
HOUSES = [  # x, y (м), поворот — средний план: ряды вдоль улиц, за ЖК и через дорогу
    (-120, -70, 0), (-62, -74, 90), (0, -72, 0), (62, -74, 90), (122, -70, 0),
    (-135, 5, 90), (-135, 75, 0), (20, 84, 0), (62, 86, 90), (112, 84, 0), (150, 8, 90),
]
TOWERS = [(-60, -165, 0), (120, -150, 30), (215, 70, 0)]


def neighbours():
    house = imp(os.path.join(G['ROOT'], 'assets-inbox', 'blender_v9', 'house_residential_lite.glb'), '/Game/KalitExt/Fab/HouseLite')
    tower = imp(os.path.join(FAB, 'tower_highrise01_mirzaev3d', 'high_rise_building.glb'), '/Game/KalitExt/Fab/Tower')
    tri = 0
    for m in house:
        try:
            tri += m.get_num_triangles(0)
        except Exception:
            pass
    if house:
        sx, sy, sz = size_of(house)
        say('соседний дом (Fab, упрощён): %.1f × %.1f × %.1f м, треугольников %d' % (sx, sy, sz, tri))
        for i, (x, y, yaw) in enumerate(HOUSES):
            place(house, x, y, yaw=yaw + rnd.uniform(-2, 2), label='House_%02d' % i, folder='KalitExt/Neighbours')
            r = max(sx, sy) / 2 + 3
            hide_dress_in((x - r, x + r, y - r, y + r), 0.0)
    if tower:
        sx, sy, sz = size_of(tower)
        k = 105.0 / sz if not 60 < sz < 160 else 1.0
        for i, (x, y, yaw) in enumerate(TOWERS):
            place(tower, x, y, yaw=yaw, scale=k, label='Tower_%d' % i, folder='KalitExt/Neighbours')
        say('высотки (Fab): %d шт., высота %.0f м' % (len(TOWERS), sz * k))
    # коробки CONTEXT, попавшие под новые дома, убрать
    for a in G['all_actors']():
        lab = a.get_actor_label()
        if lab.startswith('Context_'):
            p = a.get_actor_location()
            for x, y, _ in HOUSES + TOWERS:
                if math.hypot(p.x / CM - x, p.y / CM - y) < 45:
                    a.set_actor_hidden_in_game(True)
                    break


# ---------------------------------------------------------------- 5. вход в дом B
def trace_y(x, z, y_from, y_to):
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    try:
        r = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x * CM, y_from * CM, z * CM), unreal.Vector(x * CM, y_to * CM, z * CM),
                                                   unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
    except Exception as e:
        say('трассировка: %s' % e)
        return None
    hit = r[1] if isinstance(r, tuple) else r
    if hit is None:
        return None
    try:
        t = unreal.GameplayStatics.break_hit_result(hit)
        if not t[0]:
            return None
        return t[4].y / CM
    except Exception as e:
        say('трассировка (разбор): %s' % e)
        return None


def entrance():
    lo, hi, _ = G['BOXES']['B']
    x0, x1 = lo[0] / CM, hi[0] / CM
    ys = []
    for i in range(13):
        x = x0 + 1.0 + (x1 - x0 - 2.0) * i / 12
        y = trace_y(x, 1.2, 40.0, -20.0)
        if y is not None:
            ys.append((x, y))
    # 1-й этаж по частям модели: низ у земли, высота до 7 м — его край по +Y и есть фасад входа
    gf = []
    for a in G['BOXES']['B'][2]:
        o, e = a.get_actor_bounds(False)
        if o.z - e.z < 100 and o.z + e.z < 900 and e.x > 300:
            gf.append(((o.y + e.y) / CM, (o.x - e.x) / CM, (o.x + e.x) / CM, a.get_actor_label()))
    say('части 1-го этажа B: ' + '; '.join('%s y≤%.2f x %.1f..%.1f' % (g[3], g[0], g[1], g[2]) for g in gf[:8]))
    if gf:
        face = max(g[0] for g in gf)
        say('фасад B по 1-му этажу: y=%.2f м' % face)
    elif ys:
        face = sorted(y for _, y in ys)[len(ys) // 2]
        say('фасад B на 1,2 м: y=%.2f м (попаданий %d: %s)' % (face, len(ys), ', '.join('%.1f' % y for _, y in ys)))
    else:
        face = hi[1] / CM - 1.5
        say('фасад B: трассировка не попала, беру габарит−1,5 м: y=%.2f' % face)
    cx = (x0 + x1) / 2
    granite = mat('Granite', (0.20, 0.20, 0.21), 0.55)
    metal = mat('CanopyMetal', (0.045, 0.046, 0.05), 0.4, 0.4)
    alu = mat('DoorAlu', (0.03, 0.03, 0.032), 0.35, 0.6)
    glow = G['env']('KALIT_EXT_LAMPS', 0.0)
    warm = mat('EntryLight', (0.9, 0.88, 0.85), 0.3, 0.0, 6.0 * glow, (1.0, 0.8, 0.58))
    F = 'KalitExt/Entrance'
    if G['env']('KALIT_EXT_V4', 1.0) > 0:
        try:
            if portal(cx, face):
                cube('Plinth_B', mat('PlinthStone', (0.09, 0.09, 0.095), 0.6), cx, face + 0.02, x1 - x0 - 0.4, 0.05, 0.35, z0=-0.1, folder=F)
                cube('Apron_B', mat('ApronConcrete', (0.33, 0.32, 0.30), 0.8), cx, face + 0.45, x1 - x0 - 0.4, 0.8, 0.025, folder=F)
                return cx, face
        except Exception:
            import traceback
            say('СБОЙ (портал): ' + traceback.format_exc())
    cube('Entry_Landing', granite, cx, face + 1.15, 4.2, 2.3, 0.10, folder=F)
    cube('Entry_Step', granite, cx, face + 2.55, 4.2, 0.5, 0.05, folder=F)
    cube('Entry_Canopy', metal, cx, face + 0.95, 4.0, 1.9, 0.14, 2.95, folder=F)
    for dx in (-1.2, 0.0, 1.2):
        cube('Entry_Downlight', warm, cx + dx, face + 1.1, 0.16, 0.16, 0.005, 2.945, folder=F)
    # дверь: тёмный алюминий, два полотна со стеклом, ручки-скобы
    cube('Entry_DoorFrame_L', alu, cx - 0.95, face + 0.06, 0.07, 0.12, 2.5, 0.10, folder=F)
    cube('Entry_DoorFrame_R', alu, cx + 0.95, face + 0.06, 0.07, 0.12, 2.5, 0.10, folder=F)
    cube('Entry_DoorFrame_T', alu, cx, face + 0.06, 1.97, 0.12, 0.08, 2.52, folder=F)
    cube('Entry_DoorMid', alu, cx, face + 0.07, 0.05, 0.1, 2.42, 0.10, folder=F)
    cube('Entry_Glass', G['GLASS'], cx, face + 0.05, 1.84, 0.02, 2.40, 0.12, folder=F)
    for dx in (-0.12, 0.12):
        cube('Entry_Handle', mat('Brass', (0.55, 0.42, 0.22), 0.3, 1.0), cx + dx, face + 0.15, 0.025, 0.04, 1.1, 0.6, folder=F)
    cube('Entry_Intercom', alu, cx + 1.35, face + 0.03, 0.14, 0.03, 0.30, 1.20, folder=F)
    cube('Entry_IntercomScreen', mat('Screen', (0.01, 0.012, 0.015), 0.08), cx + 1.35, face + 0.046, 0.09, 0.003, 0.07, 1.38, folder=F)
    cube('Entry_Number', mat('NumberPlate', (0.85, 0.84, 0.80), 0.5), cx - 1.5, face + 0.03, 0.30, 0.02, 0.20, 2.45, folder=F)
    # пандус сбоку площадки
    ramp = cube('Entry_Ramp', granite, cx + 3.3, face + 1.15, 2.4, 1.2, 0.05, 0.03, folder=F)
    ramp.set_actor_rotation(unreal.Rotator(roll=0, pitch=2.4, yaw=0), False)
    # цоколь (тёмный камень 35 см) по всему фасаду — закрывает тёмную щель под белым первым этажом; отмостка 0,8 м
    cube('Plinth_B', mat('PlinthStone', (0.09, 0.09, 0.095), 0.6), cx, face + 0.02, x1 - x0 - 0.4, 0.05, 0.35, folder=F)
    cube('Apron_B', mat('ApronConcrete', (0.33, 0.32, 0.30), 0.8), cx, face + 0.45, x1 - x0 - 0.4, 0.8, 0.025, folder=F)
    hide_dress_in((cx - 4, cx + 5, face, face + 4), 0.0)
    say('вход B: x=%.1f, фасад y=%.1f: площадка, ступень, козырёк с подсветкой, дверь, домофон, номер, пандус' % (cx, face))
    return cx, face



# ---------------------------------------------------------------- v4: модели напарника из Blender (assets-inbox/blender_v9)
# Его конвенция: метры, Y вверх, лицо +Z, низ на y = 0. Interchange переводит оси glTF→UE; куда ушла ось +Z, узнаём по порталу входа.
ZAX = {}


def peer(n):
    """Импорт модели напарника; меши lobby_* (вестибюль за дверью, уходит в дом) не берём."""
    ms = imp(os.path.join(G['ROOT'], 'assets-inbox', 'blender_v9', n + '.glb'), '/Game/KalitExt/Peer/' + n.replace('/', '_'))
    return [m for m in ms if 'lobby' not in m.get_name().lower()]


def learn_axes(portal_all):
    """Портал: по glTF x −2,06…7,74, z −2,65…3,42. Ось UE с размахом ≈6,07 м — бывшая z; знак — по положению минимума."""
    lo, hi = gbox(portal_all)
    ex, ey = hi[0] - lo[0], hi[1] - lo[1]
    i = 0 if abs(ex - 607) < abs(ey - 607) else 1
    sg = 1.0 if abs(lo[i] + 265) < abs(lo[i] + 342) else -1.0
    ZAX['i'], ZAX['s'] = i, sg
    say('оси glTF→UE: +Z модели = %s%s мира (габарит портала %.0f × %.0f см)' % ('+' if sg > 0 else '−', 'XY'[i], ex, ey))


def yaw_to(dx, dy):
    """Поворот, при котором лицо модели (+Z glTF) смотрит в направлении (dx, dy) мира."""
    v = (ZAX.get('s', 1.0), 0.0) if ZAX.get('i', 0) == 0 else (0.0, ZAX.get('s', 1.0))
    return math.degrees(math.atan2(dy, dx) - math.atan2(v[1], v[0]))


def at_origin(meshes, x, y, yaw, z=0.0, label='P', folder='KalitExt/Peer', mats=None, scale=1.0):
    """Ставит модель по её началу координат (вход, лавки у стены), а не по центру габарита."""
    out = []
    for i, m in enumerate(meshes):
        a = A().spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x * CM, y * CM, z * CM), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
        a.set_actor_label('%s_%d' % (label, i) if len(meshes) > 1 else label)
        a.set_folder_path(folder)
        a.static_mesh_component.set_static_mesh(m)
        a.set_actor_scale3d(unreal.Vector(scale, scale, scale))
        if mats:
            for j in range(a.static_mesh_component.get_num_materials()):
                nm = (m.get_material(j).get_name() if m.get_material(j) else '').lower()
                for key, mt in mats.items():
                    if key in nm:
                        a.static_mesh_component.set_material(j, mt)
                        break
        a.tags = [unreal.Name('kalit_dress')]
        out.append(a)
    return out


def foliage_master():
    """Листва: Two Sided Foliage, просвечивание = цвет листа × Trans (1,9), шероховатость 0,45 — иначе в трассировке листва чёрная."""
    E, P, V, op = (G[k] for k in ('E', 'P', 'V', 'op'))
    mel = G['mel']
    m = G['new_mat']('M_ExtFoliage')
    sm = getattr(unreal.MaterialShadingModel, 'MSM_TWO_SIDED_FOLIAGE', None) or getattr(unreal.MaterialShadingModel, 'MSM_TWOSIDED_FOLIAGE')
    m.set_editor_property('shading_model', sm)
    m.set_editor_property('two_sided', True)
    col = V(m, 'BaseColor', (0.1, 0.2, 0.04), -500, -200)
    mel.connect_material_property(col, '', unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(op(m, unreal.MaterialExpressionMultiply, col, P(m, 'Trans', 1.9, -500, 0), -300, 0), '',
                                  unreal.MaterialProperty.MP_SUBSURFACE_COLOR)
    mel.connect_material_property(P(m, 'Rough', 0.45, -500, 150), '', unreal.MaterialProperty.MP_ROUGHNESS)
    return G['finish'](m)


def leaf(name, rgb):
    if name not in MATS:
        MATS[name] = G['mi']('Ext' + name, MATS['_foliage'], None, {'Trans': 1.9, 'Rough': 0.45}, {'BaseColor': rgb})
    return MATS[name]


PM = {}


def peer_mats():
    if PM:
        return PM
    MATS['_foliage'] = foliage_master()
    lamps = G['env']('KALIT_EXT_LAMPS', 0.0)
    PM.update({
        'leaf_linden_1': leaf('LeafLinden1', (0.095, 0.185, 0.034)), 'leaf_linden_2': leaf('LeafLinden2', (0.125, 0.235, 0.043)),
        'leaf_linden_3': leaf('LeafLinden3', (0.175, 0.28, 0.06)), 'leaf_plane_1': leaf('LeafPlane1', (0.085, 0.165, 0.035)),
        'leaf_plane_2': leaf('LeafPlane2', (0.11, 0.2, 0.045)), 'leaf_plane_3': leaf('LeafPlane3', (0.16, 0.235, 0.06)),
        'leaf_box_1': leaf('LeafBox1', (0.045, 0.10, 0.022)), 'leaf_box_2': leaf('LeafBox2', (0.07, 0.145, 0.03)),
        'lavender_leaf': leaf('LavenderLeaf', (0.12, 0.16, 0.10)), 'lavender_flower': leaf('LavenderFlower', (0.22, 0.16, 0.38)),
        'grass_reed_1': leaf('Reed1', (0.2, 0.27, 0.08)), 'grass_reed_2': leaf('Reed2', (0.36, 0.34, 0.15)), 'plume': leaf('Plume', (0.55, 0.43, 0.27)),
        'lawn_1': leaf('Lawn1', (0.12, 0.24, 0.045)), 'lawn_2': leaf('Lawn2', (0.17, 0.30, 0.06)), 'lawn_dry': leaf('LawnDry', (0.36, 0.32, 0.15)),
        'hedge_core': mat('HedgeCore', (0.012, 0.017, 0.008), 0.9), 'bark_linden': mat('BarkLinden', (0.17, 0.135, 0.10), 0.85),
        'bark_plane': mat('BarkPlane', (0.42, 0.39, 0.31), 0.8),
        'alu_anthracite': mat('AluAnthracite', (0.045, 0.047, 0.05), 0.45, 0.6), 'black_metal': mat('BlackMetalExt', (0.03, 0.03, 0.033), 0.45, 0.4),
        'led_warm': mat('LedWarmExt', (0.9, 0.8, 0.65), 0.4, 0.0, 6.0 * lamps),
        'wood_slat': mat('WoodSlat', (0.30, 0.19, 0.11), 0.6), 'steel_brushed': mat('SteelBrushedExt', (0.55, 0.56, 0.57), 0.3, 1.0),
        'galvanized': mat('Galvanized', (0.50, 0.51, 0.52), 0.45, 1.0), 'bag_black': mat('BagBlack', (0.01, 0.01, 0.01), 0.5),
        'corten': mat('CortenRim', (0.20, 0.09, 0.05), 0.6, 0.4), 'soil': mat('Mulch', (0.10, 0.075, 0.055), 0.95),
        'concrete_light': mat('ConcreteLight', (0.52, 0.51, 0.49), 0.8), 'concrete_step': mat('ConcreteStep', (0.40, 0.39, 0.38), 0.75),
        'mat_ribbed': mat('MatRibbed', (0.035, 0.035, 0.036), 0.9), 'tactile_yellow': mat('Tactile', (0.72, 0.5, 0.05), 0.6),
        'rubber_grey': mat('RubberGrey', (0.12, 0.12, 0.12), 0.85), 'screen_black': mat('Screen', (0.01, 0.012, 0.015), 0.08),
        'glass_door': G['GLASS'], 'rope_grey': mat('RopeGrey', (0.3, 0.29, 0.27), 0.9),
        'plastic_sand': mat('PlasticSand', (0.62, 0.52, 0.38), 0.5), 'plastic_green': mat('PlasticGreen', (0.16, 0.25, 0.17), 0.5),
        'epdm_beige': mat('EpdmBeige', (0.52, 0.43, 0.32), 0.92), 'epdm_terra': mat('EpdmTerra', (0.40, 0.19, 0.11), 0.92),
        'epdm_grey': mat('EpdmGrey', (0.25, 0.26, 0.26), 0.92),
    })
    return PM


def portal(cx, face):
    """Вход целиком (напарник): портал 4 × 2 м, ступени, пандус, козырёк, домофон — вплотную к фасаду B лицом на +Y."""
    pm = peer_mats()
    allm = imp(os.path.join(G['ROOT'], 'assets-inbox', 'blender_v9', 'entrance_portal.glb'), '/Game/KalitExt/Peer/entrance_portal')
    if not allm:
        return False
    learn_axes(allm)
    ms = [m for m in allm if 'lobby' not in m.get_name().lower()]
    acts = at_origin(ms, cx, face, yaw_to(0, 1), label='Portal', folder='KalitExt/Entrance', mats=pm)
    xs = []
    for a in acts:
        o, e = a.get_actor_bounds(False)
        xs += [(o.x - e.x) / CM, (o.x + e.x) / CM]
    G['PORTAL_X'] = (min(xs), max(xs))
    hide_dress_in((min(xs) - 0.5, max(xs) + 0.5, face, face + 4.5), 0.0)
    if G['env']('KALIT_EXT_LAMPS', 0.0) > 0:
        for k, dx in enumerate((-1.2, 0.0, 1.2)):
            L = A().spawn_actor_from_class(unreal.SpotLight, unreal.Vector((cx + dx) * CM, (face + 1.1) * CM, 3.2 * CM), unreal.Rotator(roll=0, pitch=-90, yaw=0))
            L.set_actor_label('EntryLight_%d' % k)
            lc = L.spot_light_component
            lc.set_intensity(400.0)
            lc.set_editor_property('use_temperature', True)
            lc.set_editor_property('temperature', 3000.0)
            lc.set_editor_property('outer_cone_angle', 55.0)
            lc.set_editor_property('attenuation_radius', 800.0)
    say('портал входа (Blender): %d мешей без вестибюля, x=%.1f, фасад y=%.2f' % (len(ms), cx, face))
    return True


def trees_v4():
    """Все деревья — липы 6/7/8 м (листья настоящей геометрией), две самые свободные — чинары 11 м."""
    pm = peer_mats()
    lind = [m for m in (peer('veg/tree_linden_6m'), peer('veg/tree_linden_7m'), peer('veg/tree_linden_8m')) if m]
    plane = peer('veg/tree_plane_11m')
    if not lind:
        return
    olds = []
    for a in list(G['all_actors']()):
        if not isinstance(a, unreal.StaticMeshActor):
            continue
        sm = a.static_mesh_component.static_mesh
        p = sm.get_path_name().lower() if sm else ''
        if any(k in p for k in ('tree_small_02', 'jacaranda', 'island_tree')):
            L = a.get_actor_location()
            olds.append((L.x / CM, L.y / CM, a))
    blocks = [((lo[0] / CM, hi[0] / CM, lo[1] / CM, hi[1] / CM)) for lo, hi, _ in G['BOXES'].values()]
    free = lambda x, y: min([abs(x - (b[0] + b[1]) / 2) + abs(y - (b[2] + b[3]) / 2) for b in blocks] or [99])
    big = set(id(o[2]) for o in sorted(olds, key=lambda o: -free(o[0], o[1]))[:2]) if plane else set()
    n = 0
    for x, y, a in olds:
        A().destroy_actor(a)
        ms = plane if id(a) in big else rnd.choice(lind)
        place(ms, x, y, yaw=rnd.uniform(0, 360), label='Tree4_%03d' % n, folder='KalitExt/Trees', mats=pm, dress=True)
        n += 1
    say('деревья: %d → липы, из них чинар %d' % (n, len(big)))


def lawn_v4():
    """Газон 1 × 1 м (травинки 3–6 см) в 18 м от уличных камер, поворот 0/90/180/270; вместо кочек."""
    pm = peer_mats()
    pa, pb = peer('veg/lawn_patch_a'), peer('veg/lawn_patch_b')
    if not pa:
        return False
    for a in list(G['all_actors']()):
        if a.get_actor_label().startswith('Tuft_'):
            A().destroy_actor(a)
    park = bounds_of('Kalit_Parking')
    blocks = [((lo[0] / CM, hi[0] / CM, lo[1] / CM, hi[1] / CM)) for lo, hi, _ in G['BOXES'].values()]
    R = G['env']('KALIT_EXT_LAWN_R', 18.0)
    done, n = set(), 0
    for label, p, t, f, fit, crop in G['SHOTS']:
        if crop != 'eye' or label not in ('EXT_01_Street', 'EXT_02_Corner', 'EXT_03_Yard', 'EXT_04_Entrance'):
            continue
        yaw = math.atan2(t[1] - p[1], t[0] - p[0])
        for gx in range(int(p[0] - R), int(p[0] + R) + 1):
            for gy in range(int(p[1] - R), int(p[1] + R) + 1):
                x, y = gx + 0.5, gy + 0.5
                d = math.hypot(x - p[0], y - p[1])
                if d > R or (x, y) in done:
                    continue
                da = (math.atan2(y - p[1], x - p[0]) - yaw + math.pi) % (2 * math.pi) - math.pi
                if abs(da) > math.radians(55) and d > 2.0:
                    continue
                if in_rect(x, y, YARD, 0.6) or on_street(x, y, 0.7) or (park and in_rect(x, y, park, 0.6)):
                    continue
                if any(in_rect(x, y, b, 1.0) for b in blocks):
                    continue
                done.add((x, y))
                at_origin(pa if rnd.random() < 0.5 or not pb else pb, x, y, rnd.choice((0, 90, 180, 270)) + rnd.uniform(-3, 3), z=0.005,
                          label='Lawn_%04d' % n, folder='KalitExt/Lawn', mats=pm)
                n += 1
    say('газон у камер: %d патчей 1×1 м (радиус %.0f м)' % (n, R))
    return True


def road_marks():
    """Разметка: осевая прерывистая, края, «зебра» у входа во двор; люки."""
    white = mat('RoadWhite', (0.75, 0.75, 0.73), 0.6)
    F = 'KalitExt/Road'
    n = 0
    for x0 in range(-168, 168, 9):
        if -92 < x0 < -72 or -8 < x0 < 8:
            continue
        cube('Mark_Dash_%03d' % n, white, x0 + 1.5, 44.0, 3.0, 0.12, 0.004, folder=F)
        n += 1
    for y in (37.6, 50.4):
        for x0, x1 in ((-168, -92), (-72, 168)):
            cube('Mark_Edge', white, (x0 + x1) / 2, y, x1 - x0, 0.12, 0.004, folder=F)
    for k in range(13):                                         # переход x −2…2, полосы по 0,5 м через 1 м
        cube('Mark_Zebra_%02d' % k, white, 0.0, 38.0 + k * 1.0, 4.0, 0.5, 0.005, folder=F)
    hatch = mat('Manhole', (0.06, 0.06, 0.065), 0.55, 0.5)
    for k, (x, y) in enumerate(((-40, 41.5), (25, 47.0), (70, 41.0), (-120, 46.5))):
        cube('Manhole_%d' % k, hatch, x, y, 0.7, 0.7, 0.006, folder=F)
    say('дорога: разметка %d штрихов, края, зебра 13 полос, люки 4' % n)


def entry_plants(cx, face):
    pm = peer_mats()
    hedge, boxb, reed, lav = peer('veg/hedge_box_2m'), peer('veg/boxwood_ball_70'), (peer('veg/grass_reed_a') + []), peer('veg/lavender')
    reedb = peer('veg/grass_reed_b')
    n = 0
    px0, px1 = G.get('PORTAL_X', (cx - 2.2, cx + 7.9))           # пандус портала с одной стороны — изгородь по обе стороны от него
    for a, b in ((px0 - 12.0, px0 - 0.6), (px1 + 0.6, px1 + 8.6)):
        x = a
        while x + 2.0 <= b:
            place(hedge, x + 1.0, face + 1.25, yaw=yaw_to(0, 1), label='Hedge_%02d' % n, folder='KalitExt/Planting', mats=pm, dress=True)
            if n % 2 == 0:
                place(rnd.choice([m for m in (reed, reedb) if m]), x + 1.0, face + 2.1, yaw=rnd.uniform(0, 360), scale=rnd.uniform(0.8, 1.0),
                      label='Reed_%02d' % n, folder='KalitExt/Planting', mats=pm, dress=True)
            else:
                for j in range(3):
                    place(lav, x + 0.4 + 0.6 * j, face + 2.0, yaw=rnd.uniform(0, 360), label='Lav_%02d%d' % (n, j), folder='KalitExt/Planting', mats=pm, dress=True)
            x += 2.0
            n += 1
    for i, dx in enumerate((-2.6, 2.6)):
        place(boxb, cx + dx, face + 2.4, label='Boxwood_%d' % i, folder='KalitExt/Planting', mats=pm, dress=True)
    say('у входа: изгородь %d × 2 м, вейник, лаванда, самшит' % n)


def yard_v4():
    """Площадка и малые формы двора — модели напарника вместо кубов; приствольные решётки."""
    pm = peer_mats()
    surf, tower, swings = peer('yard_play_surface'), peer('yard_playtower'), peer('yard_swings')
    if surf:
        for a in list(G['all_actors']()):
            if a.get_actor_label().startswith('Play_') or a.get_actor_label().startswith('Pit_'):
                A().destroy_actor(a)
        place(surf, 21.5, -8.0, yaw=yaw_to(1, 0), z0=0.0, label='PlaySurface', folder='KalitExt/Yard', mats=pm, dress=True)
        place(tower, 24.0, -7.0, yaw=yaw_to(0, 1), z0=0.02, label='PlayTower', folder='KalitExt/Yard', mats=pm, dress=True)
        place(swings, 18.0, -9.5, yaw=yaw_to(0, 1), z0=0.02, label='Swings', folder='KalitExt/Yard', mats=pm, dress=True)
    grate = peer('yard_tree_grate')
    if grate:
        for i, (x, y) in enumerate(((-48, 24), (-30, 24), (-14, 24), (24, 24), (56, 24), (64, -20), (-60, -21), (30, -24))):
            place(grate, x, y, z0=-0.1, label='Grate_%d' % i, folder='KalitExt/Yard', mats=pm, dress=True)
    bench, bin_, pl, lav = peer('yard_bench'), peer('yard_bin'), peer('yard_planter'), peer('veg/lavender')
    # старые скамейки (и замена Poly Haven) → скамейка напарника
    nb = 0
    for a in list(G['all_actors']()):
        lab = a.get_actor_label()
        if lab.startswith('Seat_') and bench:
            L, yw = a.get_actor_location(), a.get_actor_rotation().yaw
            if lab.endswith('_0') or '_' not in lab[5:]:
                place(bench, L.x / CM, L.y / CM, yaw=yw, label='Bench4_%02d' % nb, folder='KalitExt/Benches', mats=pm, dress=True, along_x=None)
                nb += 1
            A().destroy_actor(a)
    for i, (x, y) in enumerate(((-30, 24), (-14, 24), (24, 24), (56, 24), (30, -24), (-60, -21))):
        sy = -1 if y > 0 else 1
        place(bench, x, y + sy * 1.9, yaw=yaw_to(0, sy), label='YardBench_%d' % i, folder='KalitExt/Benches', mats=pm, dress=True)
        place(pl, x + 3.2, y + sy * 1.7, label='YardPlanter_%d' % i, folder='KalitExt/Peer', mats=pm, dress=True, along_x=True)
        for j, ox in enumerate((-0.45, 0.0, 0.45)):
            place(lav, x + 3.2 + ox, y + sy * 1.7, yaw=rnd.uniform(0, 360), scale=0.8, z0=0.5, label='YardLav_%d%d' % (i, j),
                  folder='KalitExt/Peer', mats=pm, dress=True)
        if i % 2 == 0:
            place(bin_, x - 1.7, y + sy * 1.9, label='YardBin_%d' % i, folder='KalitExt/Peer', mats=pm, dress=True)
    cx, face = G['ENTRY']
    place(bin_, cx - 3.6, face + 3.0, label='Bin_Entry', folder='KalitExt/Peer', mats=pm, dress=True)
    place(peer('yard_bike_rack'), cx - 9.0, face + 3.2, label='BikeRack', folder='KalitExt/Peer', mats=pm, dress=True, along_x=True)
    bol = peer('yard_bollard_light')
    n = 0
    x0, x1, y0, y1 = YARD
    for x in range(int(x0) + 6, int(x1) - 3, 9):
        place(bol, x, 29.0, label='Bollard_%02d' % n, folder='KalitExt/Bollards', mats=pm, dress=True)
        if G['env']('KALIT_EXT_LAMPS', 0.0) > 0:
            Lt = A().spawn_actor_from_class(unreal.PointLight, unreal.Vector(x * CM, 29.0 * CM, 0.78 * CM), unreal.Rotator())
            Lt.set_actor_label('BollardLight_%02d' % n)
            lc = Lt.point_light_component
            lc.set_intensity(float(G['env']('KALIT_EXT_BOLLARD', 60.0)))
            lc.set_editor_property('use_temperature', True)
            lc.set_editor_property('temperature', 2900.0)
            lc.set_editor_property('attenuation_radius', 900.0)
        n += 1
    say('двор v4: площадка (покрытие, башня, качели), решётки 8, скамейки %d + 6 у деревьев, кашпо, урны, велопарковка, столбики %d' % (nb, n))


HOUSES2 = [(-175, -125, 90), (-20, -135, 0), (60, -125, 90), (175, -115, 0), (-60, 145, 90), (40, 150, 0), (120, 140, 90), (-190, 60, 0)]


def far_belt():
    """Второй ряд застройки и пояс лип до горизонта (вид с высоты EXT_05)."""
    pm = peer_mats()
    house = imp(os.path.join(G['ROOT'], 'assets-inbox', 'blender_v9', 'house_residential_lite.glb'), '/Game/KalitExt/Fab/HouseLite')
    for i, (x, y, yaw) in enumerate(HOUSES2 if house else []):
        place(house, x, y, yaw=yaw + rnd.uniform(-2, 2), label='House2_%02d' % i, folder='KalitExt/Neighbours')
    lind = [m for m in (peer('veg/tree_linden_7m'), peer('veg/tree_linden_8m')) if m]
    n = 0
    occupied = [(x, y) for x, y, _ in HOUSES + HOUSES2 + TOWERS]
    for line in ((-100, None), (100, None), (None, -105), (None, 120)):
        for t in range(-200, 201, 11):
            x, y = (t, line[0]) if line[1] is None else (line[1], t)
            if any(math.hypot(x - hx, y - hy) < 20 for hx, hy in occupied) or on_street(x, y, 2.0):
                continue
            place(rnd.choice(lind), x + rnd.uniform(-2, 2), y + rnd.uniform(-2, 2), yaw=rnd.uniform(0, 360), scale=rnd.uniform(0.9, 1.2),
                  label='Belt_%03d' % n, folder='KalitExt/Belt', mats=pm)
            n += 1
    say('второй ряд: домов %d, липы поясом %d' % (len(HOUSES2) if house else 0, n))


# ---------------------------------------------------------------- запуск
def run(g):
    init(g)
    MATS['_plain'] = plain_master()
    try:
        cx, face = entrance()
        G['ENTRY'] = (cx, face)
        shots = G['SHOTS']
        for i, sh in enumerate(shots):
            if sh[0] == 'EXT_04_Entrance':        # вход в центре кадра, чуть сбоку
                px = sum(G.get('PORTAL_X', (cx - 0.5, cx + 0.5))) / 2       # портал виден целиком: камера дальше, по его центру
                shots[i] = ('EXT_04_Entrance', (px + 2.0, face + 14.0, 1.6), (px, face + 0.8, 1.6), 28, '', 'eye')
            elif sh[0] == 'EXT_05_Aerial':        # ниже (32 м) и на дома — без пустого поля
                shots[i] = ('EXT_05_Aerial', (70, 60, 30), (-2, -4, 6), 24, '', 'mid')
    except Exception:
        import traceback
        say('СБОЙ (вход): ' + traceback.format_exc())
    steps = (('малые формы', redress), ('трава', grass_tufts), ('двор', yard), ('машины', lambda: cars(paint_master())),
             ('соседи', neighbours))
    if G['env']('KALIT_EXT_V4', 1.0) > 0 and 'ENTRY' in G:
        steps = steps + (('двор v4', yard_v4), ('деревья v4', trees_v4), ('газон v4', lawn_v4), ('дорога', road_marks),
                         ('посадки у входа', lambda: entry_plants(*G['ENTRY'])), ('второй ряд', far_belt))
    for name, fn in steps:
        try:
            fn()
        except Exception as e:
            import traceback
            say('СБОЙ (%s): %s' % (name, traceback.format_exc()))
