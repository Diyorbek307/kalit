# Kalit: экстерьер ЖК для фото-кадров «как у архвиз-студий» (ext_v2). Работает ТОЛЬКО на копии уровня:
#   /Game/Kalit/Kalit (Kalit.umap) не открывается на запись и не сохраняется — каждый запуск заново копирует его
#   в /Game/Kalit/Kalit_ExtV2 и правит копию. Новые материалы и текстуры — в /Game/KalitExt.
# Стадии (KALIT_EXT_STAGE):
#   before — копия как есть + камеры (кадры «до», тот же ракурс);
#   after  — копия + небо HDR и низкое солнце, стекло с отражениями и «жизнью» за окнами, штукатурка 4K с грязью
#            у земли, газон/плитка/асфальт 4K без видимого повтора, бордюры, соседние дома, камеры.
# Запуск (без окон): UnrealEditor-Cmd <uproject> -ExecutePythonScript=kalit_exterior.py, KALIT_AUTO=1 — см. kalit_ext.ps1.
import json
import math
import os
import re
import traceback
import unreal
import sys
if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PROJ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
INBOX = os.path.join(ROOT, 'assets-inbox', 'polyhaven_ext')            # Poly Haven 4K/8K, CC0 (скачано 19.12 с согласия)
SKY_FILE = os.environ.get('KALIT_EXT_SKYFILE', 'T_Ext_SkyDay.hdr')       # день: kloofendal_48d_partly_cloudy (солнце 48°, u=0.595), диск срезан
SKY_SRC = os.path.join(PROJ, 'SourceTextures', 'exterior', SKY_FILE)
IMPERF = os.path.join(ROOT, 'assets-inbox', 'imperfections')          # свои бесшовные маски (отпечатки, подтёки…)
SRC_LEVEL = '/Game/Kalit/Kalit'
LEVEL = '/Game/Kalit/Kalit_ExtV2'
FOLDER = '/Game/KalitExt'
STAGE = os.environ.get('KALIT_EXT_STAGE', 'after')
CM = 100.0
FH = 3.0                                                                 # высота этажа, м (project.json)
RW, RH = 1920, 1620                                                      # кадр рендера; чистовой 16:9 — вырезка (сдвиг объектива)

actors_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
level_sub = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
assets = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary
log = []


def say(m):
    log.append(str(m))
    unreal.log('[KalitExt] %s' % m)


def env(k, d):
    return float(os.environ.get(k, d))


def all_actors():
    return list(actors_sub.get_all_level_actors())


def by_label(label):
    for a in all_actors():
        if a.get_actor_label() == label:
            return a
    return None


def subtree(root):
    out = []
    for c in root.get_attached_actors():
        out.append(c)
        out += subtree(c)
    return out


def _norm(s):
    return ''.join(ch for ch in s.lower() if ch.isalnum())


# ---------------------------------------------------------------- копия уровня
def fresh_copy():
    level_sub.load_level(SRC_LEVEL)                     # только чтение: копию нельзя удалить, пока она открыта
    if assets.does_asset_exist(LEVEL):
        assets.delete_asset(LEVEL)
    if assets.does_directory_exist(FOLDER + '/Mat'):
        assets.delete_directory(FOLDER + '/Mat')        # материалы собираются заново (текстуры — нет)
    ok = assets.duplicate_asset(SRC_LEVEL, LEVEL) is not None      # ссылку на копию не держим: иначе GC не выгрузит мир (фатал «World Memory Leaks»)
    if not ok:
        raise RuntimeError('не удалось скопировать уровень')
    assets.save_asset(LEVEL, only_if_is_dirty=False)
    unreal.SystemLibrary.collect_garbage()
    if not level_sub.load_level(LEVEL):
        raise RuntimeError('не открыть копию ' + LEVEL)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if not world.get_path_name().startswith(LEVEL):
        raise RuntimeError('открыт не тот уровень: ' + world.get_path_name())
    say('копия уровня: %s (Kalit.umap не меняется)' % LEVEL)
    # мост сайта не нужен в кадрах и может двигать камеры по тегу kalit_cam; «коробки» квартир — невидимы, но лишние
    n = 0
    for a in all_actors():
        if a.actor_has_tag('kalit_bridge') or a.get_actor_label() == 'Kalit_Camera':
            actors_sub.destroy_actor(a)
            n += 1
        elif a.actor_has_tag('kalit_apt'):
            a.set_actor_hidden_in_game(True)
    say('убраны мост/старая камера: %d' % n)


# ---------------------------------------------------------------- габариты домов
def block_boxes():
    out = {}
    for t in 'ABC':
        root = by_label('Kalit_Block_' + t)
        if not root:
            say('ОШИБКА: нет Kalit_Block_' + t)
            continue
        parts = [a for a in subtree(root) if any(c.static_mesh for c in a.get_components_by_class(unreal.StaticMeshComponent))]
        boxes = []
        for a in parts:
            o, e = a.get_actor_bounds(False)
            boxes.append(((o.x - e.x, o.y - e.y, o.z - e.z), (o.x + e.x, o.y + e.y, o.z + e.z)))
        H = max(b[1][2] for b in boxes) - min(b[0][2] for b in boxes)
        tall = [b for b in boxes if b[1][2] - b[0][2] > 0.3 * H] or boxes
        lo = [min(b[0][i] for b in tall) for i in range(3)]
        hi = [max(b[1][i] for b in tall) for i in range(3)]
        out[t] = (lo, hi, parts)
        say('блок %s: x %.1f..%.1f  y %.1f..%.1f  z %.1f..%.1f м' % (t, lo[0] / CM, hi[0] / CM, lo[1] / CM, hi[1] / CM, lo[2] / CM, hi[2] / CM))
    return out


def ground_blocks():
    """Дома стояли на 50 см над землёй (kalit_scene ставит низ модели на z=50) — в кадре с уровня глаз висят в воздухе.
    В копии опускаем каждый блок так, чтобы самый низ лёг на 2 см (плитка двора — 1.5 см)."""
    for t in 'ABC':
        root = by_label('Kalit_Block_' + t)
        if not root:
            continue
        parts = []
        for a in subtree(root):
            if any(c.static_mesh for c in a.get_components_by_class(unreal.StaticMeshComponent)):
                o, e = a.get_actor_bounds(False)
                parts.append((o.z - e.z, 4 * e.x * e.y))
        if parts:
            big = max(p[1] for p in parts)
            # 22.12: низ «всего» — опора под цоколем; садим по низу крупных частей (≥15 % площади самой большой),
            # опора уходит в землю, щели под цоколем нет
            base = min(z for z, s in parts if s >= 0.15 * big)
            dz = 1.0 - base - env('KALIT_EXT_SINK_' + t, 0.0)
            say('блок %s: частей %d, низ всего %.0f см, низ крупных %.0f см' % (t, len(parts), min(p[0] for p in parts), base))
            root.set_actor_location(root.get_actor_location() + unreal.Vector(0, 0, dz), False, False)
            say('блок %s: опущен на %.0f см (стоял над землёй)' % (t, -dz))


# ---------------------------------------------------------------- камеры
# (метка, позиция x,y,z м, цель x,y,z м, фокус мм, подогнать дома целиком, вырезка: 'eye' — горизонт на 3/4 кадра, 'mid' — центр)
SHOTS = [
    ('EXT_01_Street', (80, 44, 1.6), (-30, 5, 1.6), 24, '', 'eye'),       # с проезжей части вдоль улицы (20.12: с газона дома мелкие, полкадра трава)
    ('EXT_02_Corner', (-100, 58, 1.6), (-46, 0, 1.6), 28, 'A', 'eye'),
    ('EXT_03_Yard', (10, 26, 1.6), (42, 2, 1.6), 24, '', 'eye'),
    ('EXT_04_Entrance', (-10, 28, 1.6), (2, 0, 1.6), 35, '', 'eye'),
    ('EXT_05_Aerial', (95, 150, 75), (-5, 0, 12), 35, '', 'mid'),       # ближе: с (150, 230, 120) ЖК был мелким пятном на газоне
]
SENSOR_W = 36.0
SENSOR_H = SENSOR_W * RH / RW


def fits(p, yaw, f, boxes):
    """Все углы домов в кадре? Горизонт — на 3/4 высоты вырезки 16:9 (верх вырезки = верх полного кадра)."""
    hf = math.atan(SENSOR_W / 2 / f) * 0.96
    top = math.atan(SENSOR_H / 2 / f) * 0.95
    fx, fy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    for lo, hi, _ in boxes:
        for x in (lo[0], hi[0]):
            for y in (lo[1], hi[1]):
                dx, dy = x - p[0], y - p[1]
                d = dx * fx + dy * fy
                if d <= 0:
                    return False
                s = -dx * fy + dy * fx
                if abs(math.atan2(s, d)) > hf or math.atan2(hi[2] - p[2], d) > top:
                    return False
    return True


def cameras(boxes):
    crops = {}
    for a in all_actors():
        if a.actor_has_tag('kalit_cam'):
            actors_sub.destroy_actor(a)
    shots = list(SHOTS)
    if STAGE == 'after' and os.environ.get('KALIT_EXT_PROBE', '1') == '1':
        shots.append(('EXT_99_Probe', (0, 0, 205), (0.001, 0, 0), 50, '', 'mid'))       # зеркальный шар: где солнце в HDR
    for label, p, t, f, fit, crop in shots:
        p = [v * CM for v in p]
        t = [v * CM for v in t]
        yaw = math.degrees(math.atan2(t[1] - p[1], t[0] - p[0]))
        if label == 'EXT_99_Probe':
            pitch, yaw = -90.0, 0.0
        else:
            pitch = 0.0 if crop == 'eye' else math.degrees(math.atan2(t[2] - p[2], math.hypot(t[0] - p[0], t[1] - p[1])))
        if fit:
            bx = [boxes[k] for k in fit if k in boxes]
            fx, fy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            back = 0
            while not fits(p, yaw, f, bx) and back < 6000:
                p[0] -= fx * 200
                p[1] -= fy * 200
                back += 200
            say('%s: отодвинута на %.0f м, дома %s' % (label, back / CM, 'в кадре' if fits(p, yaw, f, bx) else 'НЕ влезают'))
        c = actors_sub.spawn_actor_from_class(unreal.CineCameraActor, unreal.Vector(*p), unreal.Rotator(roll=0, pitch=pitch, yaw=yaw))
        c.set_actor_label(label)
        c.set_folder_path('KalitExt/Cameras')
        c.tags = [unreal.Name('kalit_cam')]
        cc = c.get_cine_camera_component()
        fb = cc.get_editor_property('filmback')
        fb.set_editor_property('sensor_width', SENSOR_W)
        fb.set_editor_property('sensor_height', SENSOR_H)
        cc.set_editor_property('filmback', fb)
        cc.set_editor_property('current_focal_length', float(f))
        cc.set_editor_property('current_aperture', 11.0)
        fs = cc.get_editor_property('focus_settings')
        fs.set_editor_property('focus_method', unreal.CameraFocusMethod.DISABLE)     # всё резкое, как в архвизе
        cc.set_editor_property('focus_settings', fs)
        crops[label] = [0, 1080] if crop == 'eye' else [270, 1350]
        if label != 'EXT_99_Probe':
            clear_view(p, yaw, label)
        say('камера %s: (%.1f, %.1f, %.1f) м, курс %.0f°, наклон %.0f°, %d мм' % (label, p[0] / CM, p[1] / CM, p[2] / CM, yaw, pitch, f))
    with open(os.path.join(PROJ, 'Saved', 'kalit_ext_cams.json'), 'w', encoding='utf-8') as fh:
        json.dump({'res': [RW, RH], 'crops': crops}, fh, ensure_ascii=False, indent=1)


def clear_view(p, yaw, label):
    """Дерево/фонарь прямо перед объективом (ближе 7 м в поле зрения) или вокруг камеры — скрыть в этой копии."""
    hidden = []
    fx, fy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    for a in all_actors():
        if not a.actor_has_tag('kalit_dress'):
            continue
        o, e = a.get_actor_bounds(False)
        dx, dy = o.x - p[0], o.y - p[1]
        d = math.hypot(dx, dy) - max(e.x, e.y)
        if d < 150 or (d < 700 and dx * fx + dy * fy > 0 and abs(math.atan2(-dx * fy + dy * fx, dx * fx + dy * fy)) < math.radians(45)):
            a.set_actor_hidden_in_game(True)
            hidden.append(a.get_actor_label())
    if hidden:
        say('%s: скрыто перед объективом: %s' % (label, ', '.join(hidden[:8])))


# ---------------------------------------------------------------- текстуры
def tex(fname, kind='color', folder=None):
    name = 'T_' + ''.join(c if c.isalnum() else '_' for c in os.path.splitext(fname)[0])
    path = FOLDER + '/Tex/' + name
    if not assets.does_asset_exist(path):
        src = os.path.join(folder or INBOX, fname)
        if not os.path.exists(src):
            say('ОШИБКА: нет файла ' + src)
            return None
        t = unreal.AssetImportTask()
        t.filename = src
        t.destination_path = FOLDER + '/Tex'
        t.destination_name = name
        t.automated = True
        t.replace_existing = True
        t.save = False
        tools.import_asset_tasks([t])
        x = unreal.load_asset(path)
        if kind == 'normal':
            x.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP)
            x.set_editor_property('flip_green_channel', True)        # нормали Poly Haven — OpenGL
            x.set_editor_property('srgb', False)
        elif kind == 'mask':
            x.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_MASKS)
            x.set_editor_property('srgb', False)
        assets.save_asset(path)
    return unreal.load_asset(path)


def tset(prefix):
    return {'Diffuse': tex(prefix + '_diff_4k.jpg'), 'Normal': tex(prefix + '_nor_gl_4k.jpg', 'normal'),
            'Rough': tex(prefix + '_rough_4k.jpg', 'mask')}


def sky_cube():
    path = FOLDER + '/Sky/' + os.path.splitext(SKY_FILE)[0]
    if not assets.does_asset_exist(path):
        if not os.path.exists(SKY_SRC):
            say('ОШИБКА: нет неба ' + SKY_SRC)
            return None
        t = unreal.AssetImportTask()
        t.filename = SKY_SRC
        t.destination_path = FOLDER + '/Sky'
        t.automated = True
        t.replace_existing = True
        t.save = True
        tools.import_asset_tasks([t])
    a = unreal.load_asset(path) if assets.does_asset_exist(path) else None
    return a if isinstance(a, unreal.TextureCube) else None


# ---------------------------------------------------------------- материалы
def E(mat, cls, x, y):
    return mel.create_material_expression(mat, cls, x, y)


def P(mat, name, val, x, y):
    e = E(mat, unreal.MaterialExpressionScalarParameter, x, y)
    e.set_editor_property('parameter_name', name)
    e.set_editor_property('default_value', float(val))
    return e


def V(mat, name, rgb, x, y):
    e = E(mat, unreal.MaterialExpressionVectorParameter, x, y)
    e.set_editor_property('parameter_name', name)
    e.set_editor_property('default_value', unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1))
    return e


def C(mat, v, x, y):
    e = E(mat, unreal.MaterialExpressionConstant, x, y)
    e.set_editor_property('r', float(v))
    return e


def op(mat, cls, a, b, x, y, alpha=None):
    e = E(mat, cls, x, y)
    pins = ('A', 'B')
    for pin, src in zip(pins, (a, b)):
        if isinstance(src, tuple):
            mel.connect_material_expressions(src[0], src[1], e, pin)
        else:
            mel.connect_material_expressions(src, '', e, pin)
    if alpha is not None:
        if isinstance(alpha, tuple):
            mel.connect_material_expressions(alpha[0], alpha[1], e, 'Alpha')
        else:
            mel.connect_material_expressions(alpha, '', e, 'Alpha')
    return e


def custom(mat, code, out, ins, x, y, desc):
    c = E(mat, unreal.MaterialExpressionCustom, x, y)
    c.set_editor_property('code', code)
    c.set_editor_property('description', desc)
    c.set_editor_property('output_type', out)
    lst = []
    for n, _ in ins:
        ci = unreal.CustomInput()
        ci.set_editor_property('input_name', n)
        lst.append(ci)
    c.set_editor_property('inputs', lst)
    for n, src in ins:
        mel.connect_material_expressions(src, '', c, n)
    return c


def sampler(mat, pname, stype, texture, uv, x, y):
    s = E(mat, unreal.MaterialExpressionTextureSampleParameter2D, x, y)
    s.set_editor_property('parameter_name', pname)
    s.set_editor_property('texture', texture)
    s.set_editor_property('sampler_type', stype)
    mel.connect_material_expressions(uv, '', s, 'UVs')
    return s


def new_mat(name):
    path = FOLDER + '/Mat/' + name
    if assets.does_asset_exist(path):
        assets.delete_asset(path)
    return tools.create_asset(name, FOLDER + '/Mat', unreal.Material, unreal.MaterialFactoryNew())


def finish(mat):
    mel.recompile_material(mat)
    assets.save_asset(mat.get_path_name())
    return mat


def mi(name, parent, textures=None, scalars=None, vectors=None):
    m = tools.create_asset('MI_' + name, FOLDER + '/Mat', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(m, parent)
    for k, v in (textures or {}).items():
        if v:
            mel.set_material_instance_texture_parameter_value(m, k, v)
    for k, v in (scalars or {}).items():
        mel.set_material_instance_scalar_parameter_value(m, k, float(v))
    for k, v in (vectors or {}).items():
        mel.set_material_instance_vector_parameter_value(m, k, unreal.LinearColor(v[0], v[1], v[2], 1))
    mel.update_material_instance(m)
    assets.save_asset(m.get_path_name())
    return m


# окно = ячейка «шаг × этаж» на плоскости фасада; в части окон шторы (с частичным задёргиванием), в части — свет
ROOM_HASH = '''
float3 n = normalize(N);
bool sx = abs(n.x) > abs(n.y);
float2 h = sx ? float2(Pw.y, Pw.z) : float2(Pw.x, Pw.z);
float side = sx ? (n.x > 0 ? 1.0 : 2.0) : (n.y > 0 ? 3.0 : 4.0);
float2 q = h / float2(BayW, FloorH);
float2 cell = floor(q);
float2 f = frac(q);
float r = frac(sin(dot(cell + side * 17.0, float2(12.9898, 78.233))) * 43758.5453);
float r2 = frac(r * 91.7 + 0.13);
'''
ROOM_COLOR = ROOM_HASH + '''
float3 room = lerp(float3(0.010, 0.010, 0.011), float3(0.050, 0.044, 0.038), r2) * lerp(0.55, 1.0, f.y);
float3 curtain = float3(0.17, 0.16, 0.145) * (0.78 + 0.22 * sin(f.x * 80.0));
float cover = (r < Curt && Pw.z > 450.0) ? step(f.x, 0.25 + 0.7 * r2) : 0.0;   // 1-й этаж — витрины/вход, без штор
return lerp(room, curtain, cover);
'''
ROOM_GLOW = ROOM_HASH + '''
float lit = step(1.0 - Lit, r);
return lit * float3(1.0, 0.74, 0.50) * Glow * (0.5 + 0.5 * r2) * lerp(0.4, 1.0, f.y);
'''
CMOT = unreal.CustomMaterialOutputType


def room_nodes(mat, x, y):
    wp = E(mat, unreal.MaterialExpressionWorldPosition, x - 600, y)
    nw = E(mat, unreal.MaterialExpressionVertexNormalWS, x - 600, y + 120)
    ins = [('Pw', wp), ('N', nw), ('BayW', P(mat, 'BayW', 135.0, x - 600, y + 240)),
           ('FloorH', P(mat, 'FloorH', FH * CM, x - 600, y + 340))]
    col = custom(mat, ROOM_COLOR, CMOT.CMOT_FLOAT3, ins + [('Curt', P(mat, 'Curtains', 0.26, x - 600, y + 440))], x - 300, y, 'Kalit room colour')
    glow = custom(mat, ROOM_GLOW, CMOT.CMOT_FLOAT3, ins + [('Lit', P(mat, 'LitShare', env('KALIT_EXT_LIT', 0.04), x - 600, y + 540)),
                                                           ('Glow', P(mat, 'Glow', env('KALIT_EXT_GLOW', 1.2), x - 600, y + 640))], x - 300, y + 300, 'Kalit room glow')
    return wp, nw, col, glow


def glass_master():
    """Стекло фасада: настоящий Френель (4–8 % в лоб, зеркало под углом) — в нём небо и соседние дома;
    сквозь стекло — тёмная комната, в трети окон шторы, в немногих — тёплый свет."""
    m = new_mat('M_ExtGlass')
    _, _, col, glow = room_nodes(m, -400, 0)
    mel.connect_material_property(col, '', unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(glow, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.connect_material_property(C(m, 0.0, -300, 700), '', unreal.MaterialProperty.MP_METALLIC)
    mel.connect_material_property(P(m, 'Specular', 0.75, -300, 800), '', unreal.MaterialProperty.MP_SPECULAR)
    mel.connect_material_property(P(m, 'Roughness', 0.02, -300, 900), '', unreal.MaterialProperty.MP_ROUGHNESS)
    wp = E(m, unreal.MaterialExpressionWorldPosition, -900, 1000)
    nw = E(m, unreal.MaterialExpressionVertexNormalWS, -900, 1100)
    tilt = custom(m, TILT, CMOT.CMOT_FLOAT3, [('Pw', wp), ('N', nw), ('BayW', P(m, 'BayW', 135.0, -900, 1200)),
                                              ('FloorH', P(m, 'FloorH', FH * CM, -900, 1300)), ('Amt', P(m, 'Tilt', 0.006, -900, 1400))],
                  -600, 1000, 'per-window tilt')
    mel.connect_material_property(tilt, '', unreal.MaterialProperty.MP_NORMAL)
    return finish(m)


# у каждой створки свой наклон ±0,3°: отражения ломаются между окнами, как у настоящего стеклопакета
TILT = ROOM_HASH + '''
float a = frac(r * 7.13) - 0.5, b = frac(r2 * 3.71) - 0.5;
return normalize(float3(a * Amt * 2.0, b * Amt * 2.0, 1.0));
'''


UV_FACADE = '''
float3 n = normalize(N); float3 a = abs(n);
float2 uv = (a.z > 0.7) ? Pw.xy : ((a.x > a.y) ? float2(Pw.y, -Pw.z) : float2(Pw.x, -Pw.z));
return uv / Tile;
'''
GRIME = '''
float h = max(Pw.z - G, 0.0);
float g = saturate(1.0 - h / H);
float streak = frac(sin(floor((Pw.x + Pw.y) / 37.0) * 12.9898) * 43758.5453);
return saturate(g * g + streak * 0.25 * saturate(1.0 - h / (H * 2.5)));
'''


SEAM = '''
float3 n = normalize(N); float3 a = abs(n);
if (a.z > 0.7) return 0.0;
float u = (a.x > a.y) ? Pw.y : Pw.x;
float du = abs(frac(u / PanelW + 0.5) - 0.5) * PanelW;
float dz = abs(frac(Pw.z / FloorH + 0.5) - 0.5) * FloorH;
return saturate(1.0 - min(du, dz) / W);
'''


def surface_master(name, facade):
    """facade=True: проекция по нормали (стены/плиты), грязь и потёки у земли; False — земля (проекция сверху),
    второй и третий слой той же текстуры крупно — пятна, без видимого повтора плитки."""
    m = new_mat(name)
    wp = E(m, unreal.MaterialExpressionWorldPosition, -1600, 0)
    nw = E(m, unreal.MaterialExpressionVertexNormalWS, -1600, 120)
    tile = P(m, 'TileSize', 300.0, -1600, 240)
    if facade:
        uv = custom(m, UV_FACADE, CMOT.CMOT_FLOAT2, [('Pw', wp), ('N', nw), ('Tile', tile)], -1350, 0, 'world UV by normal')
    else:
        xy = E(m, unreal.MaterialExpressionComponentMask, -1400, 0)
        xy.set_editor_property('r', True)
        xy.set_editor_property('g', True)
        mel.connect_material_expressions(wp, '', xy, '')
        uv = op(m, unreal.MaterialExpressionDivide, xy, tile, -1250, 0)
    S = unreal.MaterialSamplerType
    d0 = tex('beige_wall_001_diff_4k.jpg')
    diff = sampler(m, 'Diffuse', S.SAMPLERTYPE_COLOR, d0, uv, -1000, -300)
    nor = sampler(m, 'Normal', S.SAMPLERTYPE_NORMAL, tex('beige_wall_001_nor_gl_4k.jpg', 'normal'), uv, -1000, 0)
    rough = sampler(m, 'Rough', S.SAMPLERTYPE_MASKS, tex('beige_wall_001_rough_4k.jpg', 'mask'), uv, -1000, 300)
    # крупные пятна: та же текстура в 0.071 и 0.013 масштаба
    uv2 = op(m, unreal.MaterialExpressionMultiply, uv, C(m, 0.071, -1250, 500), -1150, 500)
    uv3 = op(m, unreal.MaterialExpressionMultiply, uv, C(m, 0.013, -1250, 650), -1150, 650)
    mac1 = sampler(m, 'Diffuse', S.SAMPLERTYPE_COLOR, d0, uv2, -1000, 550)
    mac2 = sampler(m, 'Diffuse', S.SAMPLERTYPE_COLOR, d0, uv3, -1000, 800)
    var = P(m, 'Variation', 0.25, -900, 1000)
    k1 = op(m, unreal.MaterialExpressionLinearInterpolate, C(m, 1.0, -800, 1050), (mac1, 'G'), -700, 550, alpha=var)
    k2 = op(m, unreal.MaterialExpressionLinearInterpolate, C(m, 1.0, -800, 1100), (mac2, 'G'), -700, 800, alpha=var)
    # насыщенность и тон
    des = E(m, unreal.MaterialExpressionDesaturation, -700, -300)
    mel.connect_material_expressions(diff, 'RGB', des, '')
    mel.connect_material_expressions(P(m, 'Desaturate', 0.5, -900, -150), '', des, 'Fraction')
    col = op(m, unreal.MaterialExpressionMultiply, des, V(m, 'Tint', (1, 1, 1), -700, -450), -500, -350)
    col = op(m, unreal.MaterialExpressionMultiply, col, op(m, unreal.MaterialExpressionMultiply, k1, k2, -550, 650), -350, -300)
    r = op(m, unreal.MaterialExpressionMultiply, (rough, 'R'), P(m, 'RoughMul', 1.0, -700, 350), -500, 300)
    if facade:
        g = custom(m, GRIME, CMOT.CMOT_FLOAT1, [('Pw', wp), ('G', P(m, 'GroundZ', 0.0, -1600, 400)), ('H', P(m, 'GrimeHeight', 140.0, -1600, 500))],
                   -1350, 400, 'grime near ground')
        ga = op(m, unreal.MaterialExpressionMultiply, g, P(m, 'Grime', 0.45, -1350, 600), -1150, 400)
        dirt = op(m, unreal.MaterialExpressionMultiply, col, V(m, 'DirtColor', (0.55, 0.50, 0.44), -500, -100), -350, -100)
        col = op(m, unreal.MaterialExpressionLinearInterpolate, col, dirt, -200, -300, alpha=ga)
        r = op(m, unreal.MaterialExpressionLinearInterpolate, r, C(m, 0.95, -400, 400), -250, 300, alpha=ga)
        # швы панелей (по этажам и через 3 м, ширина ~1 см) и подтёки дождя (своя маска rain_streaks_vertical, тайл 3 м)
        seam = custom(m, SEAM, CMOT.CMOT_FLOAT1, [('Pw', wp), ('N', nw), ('FloorH', P(m, 'FloorH', FH * CM, -1600, 700)),
                                                  ('PanelW', P(m, 'PanelW', 300.0, -1600, 800)), ('W', P(m, 'SeamW', 1.2, -1600, 900))],
                      -1350, 800, 'panel seams')
        ruv = custom(m, UV_FACADE, CMOT.CMOT_FLOAT2, [('Pw', wp), ('N', nw), ('Tile', C(m, 300.0, -1600, 1000))], -1350, 1000, 'rain uv')
        rain = sampler(m, 'Rain', S.SAMPLERTYPE_MASKS, tex('rain_streaks_vertical.png', 'mask', IMPERF), ruv, -1100, 1000)
        dark = op(m, unreal.MaterialExpressionAdd, op(m, unreal.MaterialExpressionMultiply, seam, P(m, 'SeamDark', 0.45, -1100, 800), -950, 800),
                  op(m, unreal.MaterialExpressionMultiply, (rain, 'R'), P(m, 'Rain', 0.10, -1100, 1150), -950, 1000), -800, 900)
        col = op(m, unreal.MaterialExpressionMultiply, col, op(m, unreal.MaterialExpressionOneMinus if False else unreal.MaterialExpressionSubtract,
                                                                C(m, 1.0, -700, 900), dark, -650, 900), -150, -300)
    flat = E(m, unreal.MaterialExpressionConstant3Vector, -700, 100)
    flat.set_editor_property('constant', unreal.LinearColor(0, 0, 1, 1))          # «плоская» нормаль
    nf = op(m, unreal.MaterialExpressionLinearInterpolate, flat, (nor, 'RGB'), -500, 50, alpha=P(m, 'NormalStrength', 0.6, -700, 200))
    mel.connect_material_property(col, '', unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(nf, '', unreal.MaterialProperty.MP_NORMAL)
    mel.connect_material_property(P(m, 'Specular', 0.5, -300, 600), '', unreal.MaterialProperty.MP_SPECULAR)
    return finish(m)


CONTEXT_MASK = '''
float3 n = normalize(N); float3 a = abs(n);
if (a.z > 0.7) return 0.0;
float2 h = (a.x > a.y) ? float2(Pw.y, Pw.z) : float2(Pw.x, Pw.z);
float2 f = frac(h / float2(BayW, FloorH));
return step(0.14, f.x) * step(f.x, 0.86) * step(0.30, f.y) * step(f.y, 0.92);
'''


def context_master():
    """Соседние дома (фон и отражения): коробка с сеткой окон и той же «жизнью» за стеклом."""
    m = new_mat('M_ExtContext')
    wp, nw, col, glow = room_nodes(m, -400, 0)
    mask = custom(m, CONTEXT_MASK, CMOT.CMOT_FLOAT1, [('Pw', wp), ('N', nw), ('BayW', P(m, 'BayW', 135.0, -1000, 800)),
                                                      ('FloorH', P(m, 'FloorH', FH * CM, -1000, 900))], -300, 700, 'window grid')
    wall = V(m, 'Wall', (0.55, 0.53, 0.50), -300, 900)
    mel.connect_material_property(op(m, unreal.MaterialExpressionLinearInterpolate, wall, col, -100, 0, alpha=mask), '', unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(op(m, unreal.MaterialExpressionMultiply, glow, mask, -100, 300), '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.connect_material_property(op(m, unreal.MaterialExpressionLinearInterpolate, C(m, 0.85, -300, 1000), C(m, 0.03, -300, 1050), -100, 600, alpha=mask), '',
                                  unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(op(m, unreal.MaterialExpressionLinearInterpolate, C(m, 0.5, -300, 1100), C(m, 0.75, -300, 1150), -100, 800, alpha=mask), '',
                                  unreal.MaterialProperty.MP_SPECULAR)
    return finish(m)


def chrome_master():
    m = new_mat('M_ExtChrome')
    mel.connect_material_property(C(m, 1.0, -300, 0), '', unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(C(m, 1.0, -300, 100), '', unreal.MaterialProperty.MP_METALLIC)
    mel.connect_material_property(C(m, 0.0, -300, 200), '', unreal.MaterialProperty.MP_ROUGHNESS)
    return finish(m)


# ---------------------------------------------------------------- материалы домов
# что в моделях стена/плита (по площади и вертикальности, см. models-src: block-a 05/22/06/11/02 + Wall_Paint — белые без текстур;
# block-b auto_9/auto_20 белые, auto_8 серый, auto_21 тёмно-серый, auto_10 почти чёрный). block-c уже с текстурами — не трогаем.
FACADE = {
    '05default': ('white', (1, 1, 1)), '22default': ('white', (1, 1, 1)), '06default': ('white', (1, 1, 1)),
    '11default': ('white', (1, 1, 1)), '02default': ('white', (1, 1, 1)), 'wallpaint': ('white', (1, 1, 1)),
    'auto9': ('white', (1, 1, 1)), 'auto20': ('white', (1, 1, 1)), 'auto8': ('grey', (0.83, 0.82, 0.82)),
    'auto21': ('grey', (0.43, 0.40, 0.40)), 'auto10': ('dark', (0.04, 0.04, 0.04)),
}
GLASS_KEYS = ('mkalitglass', 'glassthinwall', 'solidglass', '01default', 'auto11', 'auto14', 'auto15', 'auto17', 'walldor', 'window', 'glass')


def key_of(name):
    """Interchange даёт копиям материалов номер: «02_-_Default149», «auto_9_2», «Wall_Paint3» — номер отбрасываем."""
    low = name.lower()
    for rx in (r'^(?:mi_)?(\d\d_-_default)\d*$', r'^(?:mi_)?(auto_\d+)(?:_\d+)?$', r'^(?:mi_)?(wall_paint)\d*$'):
        m = re.match(rx, low)
        if m:
            return _norm(m.group(1))
    return _norm(low)


def upgrade_blocks(boxes, glass, facades):
    used = {}
    nglass = nfac = 0
    for t, (lo, hi, parts) in boxes.items():
        for a in parts:
            for comp in a.get_components_by_class(unreal.StaticMeshComponent):
                for i in range(comp.get_num_materials()):
                    m = comp.get_material(i)
                    if not m:
                        continue
                    k = key_of(m.get_name())
                    used[m.get_name()] = used.get(m.get_name(), 0) + 1
                    if any(g in k for g in GLASS_KEYS):
                        comp.set_material(i, glass)
                        nglass += 1
                    elif t in 'AB' and k in FACADE:
                        comp.set_material(i, facades[k])
                        nfac += 1
    say('стекло заменено: %d слотов, фасад (штукатурка 4K, грязь у земли): %d' % (nglass, nfac))
    grp = {}
    for n, k in used.items():
        grp[key_of(n)] = grp.get(key_of(n), 0) + k
    say('материалы в домах (по ключу): ' + ', '.join('%s×%d' % kv for kv in sorted(grp.items(), key=lambda kv: -kv[1])))


# ---------------------------------------------------------------- свет
def light():
    for lab in ('Kalit_SkyAtmosphere', 'Kalit_Clouds'):
        a = by_label(lab)
        if a:
            actors_sub.destroy_actor(a)
    for a in all_actors():
        if isinstance(a, (unreal.SkyAtmosphere, unreal.VolumetricCloud)):
            actors_sub.destroy_actor(a)
    sun = by_label('Kalit_Sun')
    lc = sun.light_component
    lc.set_editor_property('atmosphere_sun_light', False)
    lc.set_intensity(env('KALIT_EXT_SUN', 9.0))
    lc.set_editor_property('use_temperature', True)
    lc.set_editor_property('temperature', env('KALIT_EXT_SUN_T', 5500))
    lc.set_editor_property('light_source_angle', 0.53)
    sun.set_actor_rotation(unreal.Rotator(roll=0, pitch=env('KALIT_EXT_SUN_PITCH', -35), yaw=env('KALIT_EXT_SUN_YAW', -53)), False)
    cube = sky_cube()
    sky = by_label('Kalit_SkyLight')
    sl = sky.light_component
    sl.set_editor_property('real_time_capture', False)
    if cube:
        sl.set_editor_property('source_type', unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP)
        sl.set_editor_property('cubemap', cube)
        sl.set_editor_property('source_cubemap_angle', env('KALIT_EXT_SKY_ANGLE', 0.0))
        sl.set_editor_property('cubemap_resolution', 2048)
        sl.set_editor_property('lower_hemisphere_is_black', False)
    sl.set_intensity(env('KALIT_EXT_SKY', 1.0))
    fog = by_label('Kalit_Fog')
    if fog and env('KALIT_EXT_FOG', 0.0) <= 0:      # проба 22.12: в трассировщике туман «съедал» небо — фон чёрный, газон синий
        fog.set_actor_hidden_in_game(True)
        fog.component.set_visibility(False)
        fog = None
    if fog:
        fc = fog.component
        for prop, val in (('fog_density', env('KALIT_EXT_FOG', 0.012)), ('fog_height_falloff', 0.08),
                          ('fog_inscattering_luminance', unreal.LinearColor(0.32, 0.38, 0.48, 1)),
                          ('fog_inscattering_color', unreal.LinearColor(0.32, 0.38, 0.48, 1)), ('start_distance', 3000.0)):
            try:
                fc.set_editor_property(prop, val)
            except Exception:
                pass
    pp = by_label('Kalit_PostProcess')
    s = pp.settings
    for prop, val in (('auto_exposure_method', unreal.AutoExposureMethod.AEM_MANUAL),
                      ('auto_exposure_apply_physical_camera_exposure', False),
                      ('auto_exposure_bias', 0.0),
                      ('bloom_intensity', 0.1),
                      ('vignette_intensity', 0.12),
                      ('film_slope', 0.78), ('film_toe', 0.35), ('film_shoulder', 0.26),        # мягче кривая: тени не проваливаются
                      ('color_saturation', unreal.Vector4(0.92, 0.92, 0.92, 1.0)),
                      ('path_tracing_max_bounces', 12),
                      ('path_tracing_enable_denoiser', True)):
        try:
            s.set_editor_property('override_' + prop, True)
            s.set_editor_property(prop, val)
        except Exception as e:
            say('пост-обработка %s: %s' % (prop, e))
    pp.set_editor_property('settings', s)
    say('свет: небо HDR %s, солнце %.0f лк %.0f K, высота %.0f°, курс %.0f°' % (
        cube.get_name() if cube else 'НЕТ', lc.intensity, lc.get_editor_property('temperature'),
        -env('KALIT_EXT_SUN_PITCH', -35), env('KALIT_EXT_SUN_YAW', -53)))


# ---------------------------------------------------------------- земля, бордюры, соседи
def box(label, mat, cx, cy, sx, sy, sz, z0=0.0, folder='KalitExt/Context'):
    cube = unreal.load_asset('/Engine/BasicShapes/Cube.Cube')
    a = actors_sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(cx * CM, cy * CM, z0 * CM + sz * CM / 2))
    a.set_actor_label(label)
    a.set_folder_path(folder)
    a.static_mesh_component.set_static_mesh(cube)
    a.static_mesh_component.set_material(0, mat)
    a.set_actor_scale3d(unreal.Vector(sx, sy, sz))
    return a


def ground(gm, fm):
    S4 = os.path.join(ROOT, 'assets-inbox', 'surfaces_4k')
    t4 = lambda sid: {'Diffuse': tex(sid + '_diff_4k.jpg', 'color', os.path.join(S4, sid)), 'Normal': tex(sid + '_nor_gl_4k.jpg', 'normal', os.path.join(S4, sid)),
                      'Rough': tex(sid + '_rough_4k.jpg', 'mask', os.path.join(S4, sid))}
    # 22.12 (разбор напарника): трава светлее и теплее ×1.5, плиты двора 600×300 (concrete_pavement, 1,8 м) вместо розовой брусчатки,
    # асфальт clean_asphalt 2,1 м и светлее ×1.4
    grass = mi('ExtGrass', gm, tset('leafy_grass'), {'TileSize': 260, 'Desaturate': 0.65, 'Variation': 0.45, 'NormalStrength': 0.8}, {'Tint': (0.54, 0.84, 0.32)})
    paving = mi('ExtPaving', gm, t4('concrete_pavement'), {'TileSize': 180, 'Desaturate': 0.85, 'Variation': 0.25}, {'Tint': (1.1, 1.1, 1.1)})
    asphalt = mi('ExtAsphalt', gm, t4('clean_asphalt'), {'TileSize': 210, 'Desaturate': 0.5, 'Variation': 0.35}, {'Tint': (1.4, 1.4, 1.4)})
    for lab, m in (('Kalit_Grass', grass), ('Kalit_Yard', paving), ('Kalit_Street', asphalt), ('Kalit_SideStreet', asphalt), ('Kalit_Parking', asphalt)):
        a = by_label(lab)
        if a:
            a.static_mesh_component.set_material(0, m)
        else:
            say('нет ' + lab)
    kerb = mi('ExtKerb', fm, tset('concrete_floor_worn_001'), {'TileSize': 120, 'Desaturate': 0.6, 'Grime': 0.0, 'Variation': 0.2}, {'Tint': (3.0, 3.0, 3.0)})
    # бордюры вдоль улиц (улица y 37..51 м, x −170..170; боковая x −89..−75); на перекрёстке — разрыв
    n = 0
    for y in (37.0, 51.0):
        for x0, x1 in ((-170, -90), (-74, 170)):
            box('Kerb_%d' % n, kerb, (x0 + x1) / 2, y, (x1 - x0), 0.3, 0.16, folder='KalitExt/Kerbs')
            n += 1
    for x in (-89.0, -75.0):
        for y0, y1 in ((-170, 36.5), (51.5, 170)):
            box('Kerb_%d' % n, kerb, x, (y0 + y1) / 2, 0.3, (y1 - y0), 0.16, folder='KalitExt/Kerbs')
            n += 1
    say('земля: газон/плитка/асфальт 4K без видимого повтора; бордюров %d' % n)


CONTEXT = [   # x, y, ширина, глубина, высота (м), цвет стены — дальше и темнее (проба 22.12: белые коробки рядом выглядели макетом)
    (-170, -170, 40, 18, 45, (0.36, 0.33, 0.30)), (-45, -200, 60, 16, 36, (0.30, 0.30, 0.31)), (90, -185, 30, 30, 54, (0.42, 0.39, 0.35)),
    (215, -120, 20, 40, 30, (0.28, 0.26, 0.24)), (-240, -25, 18, 60, 27, (0.40, 0.37, 0.33)), (-225, 115, 30, 20, 39, (0.45, 0.44, 0.42)),
    (200, 35, 20, 50, 33, (0.33, 0.32, 0.31)), (250, -60, 25, 25, 60, (0.26, 0.26, 0.27)),
    (-80, 185, 50, 16, 30, (0.40, 0.37, 0.33)), (60, 195, 40, 18, 42, (0.31, 0.31, 0.32)), (185, 170, 30, 20, 24, (0.44, 0.42, 0.39)),
]


def context(cm):
    for i, (x, y, w, d, h, c) in enumerate(CONTEXT):
        box('Context_%02d' % i, mi('ExtContext_%02d' % i, cm, None, {'LitShare': env('KALIT_EXT_LIT', 0.04) * 1.2}, {'Wall': c}), x, y, w, d, h)
    say('соседние дома (фон и отражения в стекле): %d' % len(CONTEXT))


def probe(chrome):
    s = actors_sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 200 * CM))
    s.set_actor_label('EXT_ProbeBall')
    s.set_folder_path('KalitExt/Probe')
    s.static_mesh_component.set_static_mesh(unreal.load_asset('/Engine/BasicShapes/Sphere.Sphere'))
    s.static_mesh_component.set_material(0, chrome)
    s.set_actor_scale3d(unreal.Vector(2, 2, 2))


# ---------------------------------------------------------------- сборка
def build():
    fresh_copy()
    if STAGE == 'after':
        ground_blocks()
    boxes = block_boxes()
    if STAGE == 'after':
        light()
        glass = glass_master()
        fm = surface_master('M_ExtFacade', True)
        gm = surface_master('M_ExtGround', False)
        tw = tset('beige_wall_001')
        facades = {}
        for k, (kind, c) in FACADE.items():
            target = {'white': 0.62, 'grey': 0.45 * c[0], 'dark': 0.035}[kind]
            gain = target / 0.25                   # средняя яркость beige_wall_001 после обесцвечивания ≈ 0.25–0.28
            tint = (gain * 1.0, gain * 0.995, gain * 0.985) if kind == 'white' else (gain, gain, gain * 1.01)
            facades[k] = mi('ExtFacade_' + k, fm, tw, {'TileSize': 260, 'Desaturate': 0.88, 'Variation': 0.22, 'Grime': 0.45 if kind != 'dark' else 0.2,
                                                     'GroundZ': 50.0, 'GrimeHeight': 150.0, 'NormalStrength': 0.5,
                                                     'RoughMul': 1.0 if kind != 'dark' else 0.6}, {'Tint': tint})
        upgrade_blocks(boxes, glass, facades)
        ground(gm, fm)
        context(context_master())
        global BOXES, GLASS
        BOXES, GLASS = boxes, glass
        import importlib
        import kalit_ext_v3
        importlib.reload(kalit_ext_v3)
        kalit_ext_v3.run(globals())                 # третий проход: малые формы, трава, двор, машины, соседи, вход
        if os.environ.get('KALIT_EXT_PROBE', '1') == '1':
            probe(chrome_master())
    cameras(boxes)
    level_sub.save_current_level()
    say('уровень сохранён: ' + LEVEL)


def main():
    try:
        build()
    except Exception:
        say('ОШИБКА:\n' + traceback.format_exc())
    with open(os.path.join(PROJ, 'Saved', 'kalit_ext_report.txt'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(log))
    if os.environ.get('KALIT_AUTO'):
        unreal.SystemLibrary.quit_editor()


main()
