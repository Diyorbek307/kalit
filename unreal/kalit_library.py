# Kalit: заводит модели из assets-inbox (каталог от inbox_prepare.py) в Unreal — /Game/Library/<имя>.
# Части модели — отдельные меши в общих координатах, Nanite выключен (для Path Tracer), если у материалов нет
# текстур, а рядом с моделью лежат карты — собирает материал из них. Пишет Saved/kalit_library.json
# (имя → меши и габариты): по нему kalit_interior.py ставит модели вместо самодельной мебели.
# Запуск без окна: KALIT_AUTO=1 UnrealEditor-Cmd.exe KalitShowroom.uproject -ExecutePythonScript=<этот файл> -unattended -nosplash -nullrhi
# KALIT_LIB_ONLY=имя1,имя2 — только эти модели (остальные записи библиотеки не трогаются).
# KALIT_INBOX — другая папка входящих; KALIT_REIMPORT=имя1,имя2 — переимпортировать.
import json
import os
import re
import traceback
import unreal

PROJ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
INBOX = os.environ.get('KALIT_INBOX') or os.path.join(
    os.environ.get('KALIT_REPO', r'C:\Users\USER\Desktop\IT и программирование\Стартапы\buildings'), 'assets-inbox')
ROOT = os.environ.get('KALIT_LIB_ROOT', '/Game/Library')
REIMPORT = {s.strip() for s in os.environ.get('KALIT_REIMPORT', '').split(',') if s.strip()}
LIB_ONLY = {s.strip() for s in os.environ.get('KALIT_LIB_ONLY', '').split(',') if s.strip()}
OUT = os.path.join(PROJ, 'Saved', os.environ.get('KALIT_LIB_OUT', 'kalit_library.json'))
REPORT = os.path.join(PROJ, 'Saved', 'kalit_library_report.txt')

assets = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
log = []


def say(m):
    log.append(str(m))
    unreal.log('[kalit-lib] ' + str(m))


# сколько треугольников оставить у слишком плотных моделей (доля): 2.6 млн у кресла — лишняя видеопамять на 6 ГБ
REDUCE = {'abo_armchair_rione': 0.25}


def source_of(m):
    """Очищенная копия (abo_prepare.py), если есть, иначе исходный файл."""
    p = os.path.join(PROJ, 'SourceModels', 'abo', m['name'], m['name'] + '.glb')
    return p if os.path.exists(p) else m['path']


def reduce_lod0(a, k):
    try:
        sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
        o = unreal.StaticMeshReductionOptions()
        o.set_editor_property('auto_compute_lod_screen_size', False)
        o.set_editor_property('reduction_settings', [unreal.StaticMeshReductionSettings(percent_triangles=k, screen_size=1.0)])
        before = a.get_num_triangles(0)
        sub.set_lods(a, o)
        say('%s: треугольников %d → %d' % (a.get_name(), before, a.get_num_triangles(0)))
    except Exception as e:
        say('%s: упростить не вышло (%s) — остаётся полная модель' % (a.get_name(), e))


def import_model(m):
    dest = '%s/%s' % (ROOT, m['name'])
    if m['name'] in REIMPORT and assets.does_directory_exist(dest):
        assets.delete_directory(dest)
    if not assets.does_directory_have_assets(dest):
        # стандартный импорт: части модели приходят отдельными мешами, но в общих координатах модели —
        # ставим их все одним трансформом (kalit_interior.py), поэтому склеивать не нужно
        t = unreal.AssetImportTask()
        t.filename = source_of(m)
        t.destination_path = dest
        t.automated = True
        t.replace_existing = True
        t.save = True
        tools.import_asset_tasks([t])
        fresh = True
    else:
        fresh = False
    meshes = []
    for ap in assets.list_assets(dest, recursive=True, include_folder=False):
        a = unreal.load_asset(ap)
        if isinstance(a, unreal.StaticMesh):
            meshes.append(a)
    if fresh and m['name'] in REDUCE:
        for a in meshes:
            reduce_lod0(a, REDUCE[m['name']])
    for a in meshes:
        try:
            ns = a.get_editor_property('nanite_settings')
            if ns.get_editor_property('enabled'):
                ns.set_editor_property('enabled', False)
                a.set_editor_property('nanite_settings', ns)
        except Exception:
            pass
        assets.save_asset(a.get_path_name())
    return dest, meshes


def white_linear():
    """Белая линейная (не sRGB) текстура-заглушка для слотов шероховатости и маски.
    С sRGB-заглушкой сэмплер Linear Color не компилируется и Unreal молча ставит материал по умолчанию."""
    path = ROOT + '/_Pipe/T_WhiteLinear'
    if assets.does_asset_exist(path):
        return unreal.load_asset(path)
    import struct
    import zlib
    png = os.path.join(PROJ, 'Saved', 'T_WhiteLinear.png')
    raw = b''.join(b'\x00' + b'\xff\xff\xff' * 4 for _ in range(4))
    chunk = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    with open(png, 'wb') as fp:
        fp.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 4, 4, 8, 2, 0, 0, 0)) +
                 chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b''))
    t = unreal.AssetImportTask()
    t.filename = png
    t.destination_path = ROOT + '/_Pipe'
    t.destination_name = 'T_WhiteLinear'
    t.automated = True
    t.replace_existing = True
    tools.import_asset_tasks([t])
    x = unreal.load_asset(path)
    x.set_editor_property('srgb', False)
    assets.save_asset(path)
    return x


def lib_master(masked=False, rebuild=False):
    """Простой материал «по развёртке модели»: цвет × тон, нормаль, шероховатость.
    masked=True — с маской прозрачности и двусторонний (листья, колоски, ветки на карточках).
    rebuild=True — пересобрать граф существующего мастера (экземпляры сохраняют свои параметры)."""
    name = 'M_KalitLibMasked' if masked else 'M_KalitLib'
    path = ROOT + '/_Pipe/' + name
    if assets.does_asset_exist(path):
        mat = unreal.load_asset(path)
        if not rebuild:
            return mat
        mel.delete_all_material_expressions(mat)
    else:
        mat = tools.create_asset(name, ROOT + '/_Pipe', unreal.Material, unreal.MaterialFactoryNew())
    if masked:
        mat.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED)
        mat.set_editor_property('two_sided', True)
    E = lambda cls, x, y: mel.create_material_expression(mat, cls, x, y)
    S = {}
    lin_white = white_linear()
    defaults = {'Color': unreal.load_asset('/Engine/EngineResources/WhiteSquareTexture'),
                'Normal': unreal.load_asset('/Engine/EngineMaterials/FlatNormal'), 'Rough': lin_white}
    for i, (pn, st) in enumerate((('Color', unreal.MaterialSamplerType.SAMPLERTYPE_COLOR),
                                  ('Normal', unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL),
                                  ('Rough', unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR))):
        s = E(unreal.MaterialExpressionTextureSampleParameter2D, -900, -300 + i * 300)
        s.set_editor_property('parameter_name', pn)
        s.set_editor_property('texture', defaults[pn])
        s.set_editor_property('sampler_type', st)
        S[pn] = s
    tint = E(unreal.MaterialExpressionVectorParameter, -900, -560)
    tint.set_editor_property('parameter_name', 'Tint')
    tint.set_editor_property('default_value', unreal.LinearColor(1, 1, 1, 1))
    mul = E(unreal.MaterialExpressionMultiply, -500, -350)
    mel.connect_material_expressions(S['Color'], 'RGB', mul, 'A')
    mel.connect_material_expressions(tint, '', mul, 'B')
    mel.connect_material_property(mul, '', unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(S['Normal'], 'RGB', unreal.MaterialProperty.MP_NORMAL)
    # шероховатость: карта (или 1 − глянец), масштаб RoughScale
    inv = E(unreal.MaterialExpressionScalarParameter, -900, 620)
    inv.set_editor_property('parameter_name', 'InvertRough')
    inv.set_editor_property('default_value', 0.0)
    one_minus = E(unreal.MaterialExpressionOneMinus, -650, 520)
    mel.connect_material_expressions(S['Rough'], 'R', one_minus, '')
    lr = E(unreal.MaterialExpressionLinearInterpolate, -450, 400)
    mel.connect_material_expressions(S['Rough'], 'R', lr, 'A')
    mel.connect_material_expressions(one_minus, '', lr, 'B')
    mel.connect_material_expressions(inv, '', lr, 'Alpha')
    rs = E(unreal.MaterialExpressionScalarParameter, -650, 700)
    rs.set_editor_property('parameter_name', 'RoughScale')
    rs.set_editor_property('default_value', 1.0)
    rm = E(unreal.MaterialExpressionMultiply, -250, 420)
    mel.connect_material_expressions(lr, '', rm, 'A')
    mel.connect_material_expressions(rs, '', rm, 'B')
    mel.connect_material_property(rm, '', unreal.MaterialProperty.MP_ROUGHNESS)
    if masked:
        op = E(unreal.MaterialExpressionTextureSampleParameter2D, -900, 900)
        op.set_editor_property('parameter_name', 'Opacity')
        op.set_editor_property('texture', lin_white)
        op.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
        mel.connect_material_property(op, 'R', unreal.MaterialProperty.MP_OPACITY_MASK)
    mel.recompile_material(mat)
    assets.save_asset(path)
    return mat


KEYS = (('Color', ('basecolor', 'base_color', 'albedo', 'diffuse', '_diff', '_col', 'color', '_d.')),
        ('Normal', ('normal', '_nor', '_nrm', '_n.')),
        ('Rough', ('rough', '_r.')),
        ('Gloss', ('gloss', 'glossiness', 'reflect')))


def pick_textures(paths):
    got = {}
    for k, words in KEYS:
        for p in paths:
            n = os.path.basename(p).lower()
            if any(w in n for w in words) and 'preview' not in n and 'thumb' not in n:
                got.setdefault(k, p)
    return got


def has_textures(material):
    """Есть ли у материала свои карты (текстуры движка-заглушки не в счёт)."""
    own = lambda t: t and not t.get_path_name().startswith('/Engine/')
    m = material
    while isinstance(m, unreal.MaterialInstance):        # параметры экземпляра и его родителей
        if any(own(tp.parameter_value) for tp in m.get_editor_property('texture_parameter_values')):
            return True
        m = m.get_editor_property('parent')
    try:
        return any(own(t) for t in mel.get_material_used_textures(material))
    except Exception:
        return False


def import_tex(p, dest, kind):
    name = 'T_' + ''.join(c if c.isalnum() else '_' for c in os.path.splitext(os.path.basename(p))[0])[:60]
    path = dest + '/Tex/' + name
    if not assets.does_asset_exist(path):
        t = unreal.AssetImportTask()
        t.filename = p
        t.destination_path = dest + '/Tex'
        t.destination_name = name
        t.automated = True
        t.replace_existing = True
        tools.import_asset_tasks([t])
    x = unreal.load_asset(path)
    if x and kind == 'normal':
        x.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP)
        x.set_editor_property('srgb', False)
    elif x and kind == 'mask':
        x.set_editor_property('srgb', False)
    if x:
        assets.save_asset(path)
    return x


def _norm(path):
    n = os.path.splitext(os.path.basename(path))[0].lower()
    return re.sub(r'^(d\d?|diff|o|b|n|r)_', '', n)


def slot_textures(slot, textures):
    """Карты для слота по имени: «book_1» → d_book_1.jpg (цвет), o_book_1 (прозрачность), n_/normal, r_/rough."""
    s = slot.lower()
    if len(s) < 3 or s.startswith(('wire_', 'material__', '01_-_default', '13_-_default')):
        return {}
    got = {}
    for t in textures:
        n, base = _norm(t), os.path.basename(t).lower()
        if not (n == s or (len(s) >= 4 and (s in n or n in s) and len(n) >= 4)):
            continue
        if base.startswith('o_') or 'opacity' in base or 'alpha' in base:
            got.setdefault('Opacity', t)
        elif base.startswith(('b_', 'bump')) or 'bump' in base or 'disp' in base:
            continue
        elif base.startswith('n_') or 'normal' in base or '_nrm' in base:
            got.setdefault('Normal', t)
        elif base.startswith('r_') or 'rough' in base:
            got.setdefault('Rough', t)
        elif 'gloss' in base or 'refl' in base:
            got.setdefault('Gloss', t)
        else:
            got.setdefault('Color', t)
    return got


def make_mi(dest, name, tx):
    name = re.sub(r'[^A-Za-z0-9_]', '_', name)[:60]
    inst_path = dest + '/MI_' + name
    inst = unreal.load_asset(inst_path) if assets.does_asset_exist(inst_path) else tools.create_asset(
        'MI_' + name, dest, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(inst, lib_master('Opacity' in tx))
    mel.set_material_instance_texture_parameter_value(inst, 'Color', import_tex(tx['Color'], dest, 'color'))
    if 'Normal' in tx:
        mel.set_material_instance_texture_parameter_value(inst, 'Normal', import_tex(tx['Normal'], dest, 'normal'))
    if 'Opacity' in tx:
        mel.set_material_instance_texture_parameter_value(inst, 'Opacity', import_tex(tx['Opacity'], dest, 'mask'))
    r = tx.get('Rough') or tx.get('Gloss')
    if r:
        mel.set_material_instance_texture_parameter_value(inst, 'Rough', import_tex(r, dest, 'mask'))
        mel.set_material_instance_scalar_parameter_value(inst, 'InvertRough', 0.0 if 'Rough' in tx else 1.0)
    else:
        mel.set_material_instance_scalar_parameter_value(inst, 'RoughScale', 0.6)
    mel.update_material_instance(inst)
    assets.save_asset(inst_path)
    return inst


def fix_materials(m, dest, meshes):
    """Материалы без текстур (частый случай для моделей из 3ds Max): карта подбирается по имени слота
    (decor: «vase_grey» → d_vase_grey.jpg). Если слот один, а карта одна — она и ставится."""
    textures = m.get('textures', [])
    bare = [(a, i, str(sm.material_slot_name)) for a in meshes for i, sm in enumerate(a.static_materials)
            if not sm.material_interface or not has_textures(sm.material_interface)]
    if not bare:
        return 'текстуры уже в материалах'
    done, cache = 0, {}
    for a, i, slot in bare:
        tx = slot_textures(slot, textures)
        if 'Color' not in tx:
            continue
        if slot not in cache:
            cache[slot] = make_mi(dest, m['name'][:24] + '_' + slot, tx)
        a.set_material(i, cache[slot])
        done += 1
    if not done and len({b[2] for b in bare}) == 1:
        tx = pick_textures(textures)
        if 'Color' in tx:
            inst = make_mi(dest, m['name'][:40], tx)
            for a, i, _ in bare:
                a.set_material(i, inst)
            done = len(bare)
    for a in meshes:
        assets.save_asset(a.get_path_name())
    if not done:
        return 'карт по слотам не нашлось — цвета как пришли (%d слотов)' % len(bare)
    return 'карты по именам слотов: %d из %d слотов' % (done, len(bare))


def main():
    cat_path = os.path.join(INBOX, 'catalog.json')
    catalog = []
    if os.path.exists(cat_path):
        with open(cat_path, encoding='utf-8') as fp:
            catalog = json.load(fp)
    else:
        say('нет каталога %s — модели из входящих пропущены (сначала python -I inbox_prepare.py)' % cat_path)
    lib = {}
    if os.path.exists(OUT):
        with open(OUT, encoding='utf-8') as fp:
            lib = json.load(fp)
    for m in catalog:
        if LIB_ONLY and m['name'] not in LIB_ONLY:
            continue
        if m['kind'] not in ('fbx', 'gltf', 'obj'):
            say('%s: формат %s — нужна конвертация, пропуск' % (m['name'], m['kind']))
            continue
        try:
            dest, meshes = import_model(m)
            if not meshes:
                say('%s: меш не получился' % m['name'])
                continue
            note = fix_materials(m, dest, meshes)
            lo = [min(a.get_bounding_box().min.x for a in meshes), min(a.get_bounding_box().min.y for a in meshes), min(a.get_bounding_box().min.z for a in meshes)]
            hi = [max(a.get_bounding_box().max.x for a in meshes), max(a.get_bounding_box().max.y for a in meshes), max(a.get_bounding_box().max.z for a in meshes)]
            dims = [round((hi[i] - lo[i]) / 100, 3) for i in range(3)]
            warn = ''
            if max(dims) > 12 or max(dims) < 0.05:
                warn = ' ⚠ странный масштаб — проверь единицы'
            lib[m['name']] = {'meshes': [a.get_path_name() for a in meshes], 'min_cm': [round(v, 1) for v in lo],
                              'max_cm': [round(v, 1) for v in hi], 'size_m': dims, 'source': m['path'],
                              'license': m.get('license', ''), 'placeholder': bool(m.get('placeholder'))}
            say('%s: %d меш., %.2f×%.2f×%.2f м, %s%s' % (m['name'], len(meshes), dims[0], dims[1], dims[2], note, warn))
        except Exception:
            say('%s: ОШИБКА\n%s' % (m['name'], traceback.format_exc()))
    # 3D-ассеты, добавленные из Fab (Megascans и др.), — тоже в библиотеку: имя «fab:<меш>»
    for root in ('/Game/Fab', '/Game/Megascans'):
        if not assets.does_directory_exist(root):
            continue
        for ap in assets.list_assets(root, recursive=True, include_folder=False):
            if str(assets.find_asset_data(ap).asset_class_path.asset_name) != 'StaticMesh':
                continue
            a = unreal.load_asset(ap)
            try:
                ns = a.get_editor_property('nanite_settings')
                if ns.get_editor_property('enabled'):      # Path Tracer видит у Nanite упрощённую копию
                    ns.set_editor_property('enabled', False)
                    a.set_editor_property('nanite_settings', ns)
                    assets.save_asset(a.get_path_name())
            except Exception:
                pass
            b = a.get_bounding_box()
            lo, hi = [b.min.x, b.min.y, b.min.z], [b.max.x, b.max.y, b.max.z]
            key = 'fab:' + a.get_name()
            lib[key] = {'meshes': [a.get_path_name()], 'min_cm': [round(v, 1) for v in lo], 'max_cm': [round(v, 1) for v in hi],
                        'size_m': [round((hi[i] - lo[i]) / 100, 3) for i in range(3)], 'source': ap}
            say('%s: %.2f×%.2f×%.2f м' % (key, *lib[key]['size_m']))
    with open(OUT, 'w', encoding='utf-8') as fp:
        json.dump(lib, fp, ensure_ascii=False, indent=1)
    say('в библиотеке моделей: %d → %s' % (len(lib), OUT))


try:
    main()
except Exception:
    say('ОШИБКА\n' + traceback.format_exc())
with open(REPORT, 'w', encoding='utf-8') as fp:
    fp.write('\n'.join(log) + '\n')
if os.environ.get('KALIT_AUTO'):
    unreal.SystemLibrary.quit_editor()
