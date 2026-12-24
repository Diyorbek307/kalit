# Kalit: фотореалистичный интерьер «кухня-гостиная» по дизайн-брифу (design/DESIGN-BRIEF.md).
# 1) импортирует сгенерированные модели (SourceModels/interior/*.gltf, их делает gen_interior_meshes.py)
#    и декор Poly Haven (SourceModels/furniture/*);
# 2) создаёт мастер-материал интерьера и материалы по палитре брифа;
# 3) собирает уровень /Game/Interior/L_Interior: оболочка 6 × 5 м, мебель, шторы, LED, солнце, небо,
#    газон и деревья за окном, кино-камеры для кадров;
# 4) пишет отчёт Saved/kalit_interior_report.txt.
# Запуск без окна: KALIT_AUTO=1 UnrealEditor-Cmd.exe KalitShowroom.uproject -ExecutePythonScript=<этот файл> -unattended -nosplash
# Повторный запуск пересобирает уровень с нуля (модели и материалы не переимпортирует).
import glob
import math
import os
import traceback
import unreal

AUTO = bool(os.environ.get('KALIT_AUTO'))
PROJ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
SRC_GEN = os.path.join(PROJ, 'SourceModels', 'interior')
SRC_FURN = os.path.join(PROJ, 'SourceModels', 'furniture')
SRC_TEX = os.path.join(PROJ, 'SourceTextures', 'interior')
SRC_GEN7 = os.path.join(PROJ, 'SourceModels', 'interior_v7')
SRC_YORK = os.path.join(PROJ, 'SourceModels', 'interior_v7_york')          # диван и плед по модели York (Telegram) — только для отката
V7 = os.environ.get('KALIT_V', '7') != '6' and os.path.isdir(SRC_GEN7)     # KALIT_V=6 — прежняя сцена v6
LEVEL = os.environ.get('KALIT_LEVEL', '/Game/Interior/L_Interior')        # v9: свой уровень на комнату
FLOOR_Z = 600.0          # квартира на 3-м этаже: за окном газон и кроны деревьев

assets = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
actors_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
level_sub = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
log = []


def say(m):
    log.append(str(m))
    unreal.log('[Kalit] %s' % m)


def srgb(hexstr, k=1.0):
    """#RRGGBB (как в брифе) → линейный цвет для материала."""
    h = hexstr.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [(v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return unreal.LinearColor(lin[0] * k, lin[1] * k, lin[2] * k, 1.0)


# ---------------------------------------------------------------- импорт
REIMPORT = {n.strip() for n in os.environ.get('KALIT_REIMPORT', '').split(',') if n.strip()}   # напр. SM_Shell


def import_gltf(path, dest):
    name = os.path.splitext(os.path.basename(path))[0]
    if name in REIMPORT or not assets.does_directory_have_assets(dest):
        t = unreal.AssetImportTask()
        t.filename = path
        t.destination_path = dest
        t.automated = True
        t.replace_existing = True
        t.save = True
        tools.import_asset_tasks([t])
    meshes = []
    for ap in assets.list_assets(dest, recursive=True, include_folder=False):
        a = unreal.load_asset(ap)
        if isinstance(a, unreal.StaticMesh):
            meshes.append(a)
    for m in meshes:      # трассировщику пути нужна точная геометрия, а не упрощённая замена Nanite
        try:
            ns = m.get_editor_property('nanite_settings')
            if ns.get_editor_property('enabled'):
                ns.set_editor_property('enabled', False)
                m.set_editor_property('nanite_settings', ns)
                assets.save_asset(m.get_path_name())
        except Exception as e:
            say('nanite %s: %s' % (m.get_name(), e))
    return meshes


def bounds(m):
    b = m.get_bounding_box()
    return b.min, b.max


RETEX = {n.strip() for n in os.environ.get('KALIT_RETEX', '').split(',') if n.strip()}         # перечитать текстуры: v7_art_diff.jpg,…
_retex_done = set()


def tex(fname, kind='color', folder='/Game/Interior/Tex', src=SRC_TEX):
    name = 'T_' + ''.join(c if c.isalnum() else '_' for c in os.path.splitext(os.path.basename(fname))[0])
    path = folder + '/' + name
    if not assets.does_asset_exist(path) or (os.path.basename(fname) in RETEX and name not in _retex_done):
        _retex_done.add(name)
        t = unreal.AssetImportTask()
        t.filename = fname if os.path.isabs(fname) else os.path.join(src, fname)
        t.destination_path = folder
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


# ---------------------------------------------------------------- материалы
def E(mat, cls, x, y):
    return mel.create_material_expression(mat, cls, x, y)


def scalar(mat, name, val, x, y):
    e = E(mat, unreal.MaterialExpressionScalarParameter, x, y)
    e.set_editor_property('parameter_name', name)
    e.set_editor_property('default_value', val)
    return e


def interior_master(name='M_KalitInterior', rough_ch='R'):
    """Один мастер на все поверхности: фото-текстура или «рельеф без цвета» (только нормаль/шероховатость + свой тон).
    rough_ch='G' — вариант для упакованных карт Megascans (ORDp: шероховатость в зелёном канале)."""
    path = '/Game/Interior/' + name
    if assets.does_asset_exist(path):
        return unreal.load_asset(path)
    mat = tools.create_asset(name, '/Game/Interior', unreal.Material, unreal.MaterialFactoryNew())
    uv = E(mat, unreal.MaterialExpressionTextureCoordinate, -1500, 0)        # развёртка в метрах
    tile = scalar(mat, 'TileSize', 1.0, -1500, 120)                           # метров на один повтор текстуры
    uvd = E(mat, unreal.MaterialExpressionDivide, -1300, 40)
    mel.connect_material_expressions(uv, '', uvd, 'A')
    mel.connect_material_expressions(tile, '', uvd, 'B')
    defaults = {'Diffuse': tex('white_plaster_02_diff_1k.jpg'),
                'Normal': tex('white_plaster_02_nor_gl_1k.jpg', 'normal'),
                'Rough': tex('white_plaster_02_rough_1k.jpg', 'mask')}
    S = {}
    for i, (pn, st) in enumerate((('Diffuse', unreal.MaterialSamplerType.SAMPLERTYPE_COLOR),
                                  ('Normal', unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL),
                                  ('Rough', unreal.MaterialSamplerType.SAMPLERTYPE_MASKS))):
        s = E(mat, unreal.MaterialExpressionTextureSampleParameter2D, -1050, -300 + i * 300)
        s.set_editor_property('parameter_name', pn)
        s.set_editor_property('texture', defaults[pn])
        s.set_editor_property('sampler_type', st)
        mel.connect_material_expressions(uvd, '', s, 'UVs')
        S[pn] = s
    tint = E(mat, unreal.MaterialExpressionVectorParameter, -1050, -560)
    tint.set_editor_property('parameter_name', 'Tint')
    tint.set_editor_property('default_value', unreal.LinearColor(1, 1, 1, 1))
    # цвет: lerp(тон, текстура × тон, DiffuseAmount)
    dm = E(mat, unreal.MaterialExpressionMultiply, -700, -400)
    mel.connect_material_expressions(S['Diffuse'], 'RGB', dm, 'A')
    mel.connect_material_expressions(tint, '', dm, 'B')
    da = scalar(mat, 'DiffuseAmount', 1.0, -700, -520)
    col = E(mat, unreal.MaterialExpressionLinearInterpolate, -450, -450)
    mel.connect_material_expressions(tint, '', col, 'A')
    mel.connect_material_expressions(dm, '', col, 'B')
    mel.connect_material_expressions(da, '', col, 'Alpha')
    mel.connect_material_property(col, '', unreal.MaterialProperty.MP_BASE_COLOR)
    # шероховатость: lerp(RoughMin, RoughMax, карта)
    rmin = scalar(mat, 'RoughMin', 0.4, -700, 40)
    rmax = scalar(mat, 'RoughMax', 0.9, -700, 140)
    rl = E(mat, unreal.MaterialExpressionLinearInterpolate, -450, 80)
    mel.connect_material_expressions(rmin, '', rl, 'A')
    mel.connect_material_expressions(rmax, '', rl, 'B')
    mel.connect_material_expressions(S['Rough'], rough_ch, rl, 'Alpha')
    mel.connect_material_property(rl, '', unreal.MaterialProperty.MP_ROUGHNESS)
    # рельеф с регулируемой силой
    flat = E(mat, unreal.MaterialExpressionConstant3Vector, -700, 250)
    flat.set_editor_property('constant', unreal.LinearColor(0, 0, 1, 1))
    ns = scalar(mat, 'NormalStrength', 1.0, -700, 380)
    nl = E(mat, unreal.MaterialExpressionLinearInterpolate, -450, 260)
    mel.connect_material_expressions(flat, '', nl, 'A')
    mel.connect_material_expressions(S['Normal'], 'RGB', nl, 'B')
    mel.connect_material_expressions(ns, '', nl, 'Alpha')
    mel.connect_material_property(nl, '', unreal.MaterialProperty.MP_NORMAL)
    met = scalar(mat, 'Metallic', 0.0, -450, 420)
    mel.connect_material_property(met, '', unreal.MaterialProperty.MP_METALLIC)
    spec = scalar(mat, 'Specular', 0.5, -450, 500)
    mel.connect_material_property(spec, '', unreal.MaterialProperty.MP_SPECULAR)
    em = scalar(mat, 'Emissive', 0.0, -700, 560)
    emm = E(mat, unreal.MaterialExpressionMultiply, -450, 580)
    mel.connect_material_expressions(tint, '', emm, 'A')
    mel.connect_material_expressions(em, '', emm, 'B')
    mel.connect_material_property(emm, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(mat)
    assets.save_asset(path)
    return mat


def fabric_master():
    """Ткань (букле, подушки, плед, ковёр): модель Cloth — мягкий ворс по контуру, как у настоящей ткани."""
    path = '/Game/Interior/M_KalitFabric'
    if assets.does_asset_exist(path):
        return unreal.load_asset(path)
    mat = tools.create_asset('M_KalitFabric', '/Game/Interior', unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_CLOTH)
    uv = E(mat, unreal.MaterialExpressionTextureCoordinate, -1300, 0)
    tile = scalar(mat, 'TileSize', 0.2, -1300, 120)
    uvd = E(mat, unreal.MaterialExpressionDivide, -1100, 40)
    mel.connect_material_expressions(uv, '', uvd, 'A')
    mel.connect_material_expressions(tile, '', uvd, 'B')
    S = {}
    for i, (pn, fn, kind, st) in enumerate((('Normal', 'boucle_nor_gl.png', 'normal', unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL),
                                            ('Rough', 'boucle_rough.png', 'mask', unreal.MaterialSamplerType.SAMPLERTYPE_MASKS),
                                            ('Var', 'boucle_var.png', 'mask', unreal.MaterialSamplerType.SAMPLERTYPE_MASKS))):
        x = E(mat, unreal.MaterialExpressionTextureSampleParameter2D, -850, -250 + i * 280)
        x.set_editor_property('parameter_name', pn)
        x.set_editor_property('texture', tex(fn, kind))
        x.set_editor_property('sampler_type', st)
        mel.connect_material_expressions(uvd, '', x, 'UVs')
        S[pn] = x
    tint = E(mat, unreal.MaterialExpressionVectorParameter, -850, -500)
    tint.set_editor_property('parameter_name', 'Tint')
    tint.set_editor_property('default_value', srgb('#E6DDCF'))
    va = scalar(mat, 'VarAmount', 1.0, -850, 600)
    one = E(mat, unreal.MaterialExpressionConstant, -850, 680)
    one.set_editor_property('r', 1.0)
    vl = E(mat, unreal.MaterialExpressionLinearInterpolate, -550, 400)
    mel.connect_material_expressions(one, '', vl, 'A')
    mel.connect_material_expressions(S['Var'], 'R', vl, 'B')
    mel.connect_material_expressions(va, '', vl, 'Alpha')
    col = E(mat, unreal.MaterialExpressionMultiply, -350, -300)
    mel.connect_material_expressions(tint, '', col, 'A')
    mel.connect_material_expressions(vl, '', col, 'B')
    mel.connect_material_property(col, '', unreal.MaterialProperty.MP_BASE_COLOR)
    flat = E(mat, unreal.MaterialExpressionConstant3Vector, -550, 120)
    flat.set_editor_property('constant', unreal.LinearColor(0, 0, 1, 1))
    ns = scalar(mat, 'NormalStrength', 1.0, -550, 200)
    nl = E(mat, unreal.MaterialExpressionLinearInterpolate, -350, 0)
    mel.connect_material_expressions(flat, '', nl, 'A')
    mel.connect_material_expressions(S['Normal'], 'RGB', nl, 'B')
    mel.connect_material_expressions(ns, '', nl, 'Alpha')
    mel.connect_material_property(nl, '', unreal.MaterialProperty.MP_NORMAL)
    mel.connect_material_property(S['Rough'], 'R', unreal.MaterialProperty.MP_ROUGHNESS)
    spec = scalar(mat, 'Specular', 0.3, -350, 300)
    mel.connect_material_property(spec, '', unreal.MaterialProperty.MP_SPECULAR)
    fz = scalar(mat, 'FuzzBoost', 1.15, -550, -150)
    fuzz = E(mat, unreal.MaterialExpressionMultiply, -350, -150)
    mel.connect_material_expressions(col, '', fuzz, 'A')
    mel.connect_material_expressions(fz, '', fuzz, 'B')
    mel.connect_material_property(fuzz, '', unreal.MaterialProperty.MP_SUBSURFACE_COLOR)      # Fuzz Color
    cloth = scalar(mat, 'Cloth', 0.8, -350, 400)
    mp = next((getattr(unreal.MaterialProperty, n) for n in ('MP_CUSTOM_DATA0', 'MP_CUSTOMDATA0', 'MP_CLOTH')
               if hasattr(unreal.MaterialProperty, n)), None)
    if mp is not None:                                   # вход Cloth; не подключён — по умолчанию 1 (полный ворс)
        mel.connect_material_property(cloth, '', mp)
    else:
        say('вход Cloth недоступен из Python: %s' % [n for n in dir(unreal.MaterialProperty) if n.startswith('MP_')])
    mel.recompile_material(mat)
    assets.save_asset(path)
    return mat


def curtain_master():
    """Льняная штора: двусторонняя, просвечивает на солнце (two-sided foliage)."""
    path = '/Game/Interior/M_KalitCurtain'
    if assets.does_asset_exist(path):
        return unreal.load_asset(path)
    mat = tools.create_asset('M_KalitCurtain', '/Game/Interior', unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property('two_sided', True)
    mat.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    uv = E(mat, unreal.MaterialExpressionTextureCoordinate, -900, 0)
    tile = scalar(mat, 'TileSize', 0.35, -900, 120)
    uvd = E(mat, unreal.MaterialExpressionDivide, -700, 40)
    mel.connect_material_expressions(uv, '', uvd, 'A')
    mel.connect_material_expressions(tile, '', uvd, 'B')
    n = E(mat, unreal.MaterialExpressionTextureSampleParameter2D, -500, 0)
    n.set_editor_property('parameter_name', 'Normal')
    n.set_editor_property('texture', tex('rough_linen_nor_gl_1k.jpg', 'normal'))
    n.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    mel.connect_material_expressions(uvd, '', n, 'UVs')
    mel.connect_material_property(n, 'RGB', unreal.MaterialProperty.MP_NORMAL)
    tint = E(mat, unreal.MaterialExpressionVectorParameter, -500, -250)
    tint.set_editor_property('parameter_name', 'Tint')
    tint.set_editor_property('default_value', srgb('#ECE4D6'))
    mel.connect_material_property(tint, '', unreal.MaterialProperty.MP_BASE_COLOR)
    sss = E(mat, unreal.MaterialExpressionMultiply, -250, -150)
    k = E(mat, unreal.MaterialExpressionConstant, -500, -120)
    k.set_editor_property('r', 0.85)
    mel.connect_material_expressions(tint, '', sss, 'A')
    mel.connect_material_expressions(k, '', sss, 'B')
    mel.connect_material_property(sss, '', unreal.MaterialProperty.MP_SUBSURFACE_COLOR)
    r = E(mat, unreal.MaterialExpressionConstant, -250, 150)
    r.set_editor_property('r', 0.95)
    mel.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(mat)
    assets.save_asset(path)
    return mat


def glass_clear():
    """Оконное стекло: прозрачное тонкое, с отражениями (трассировщик пути пропускает сквозь него солнце)."""
    path = '/Game/Interior/M_KalitWindowGlass'
    if assets.does_asset_exist(path):
        return unreal.load_asset(path)
    mat = tools.create_asset('M_KalitWindowGlass', '/Game/Interior', unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_THIN_TRANSLUCENT)
    mat.set_editor_property('translucency_lighting_mode', unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    mat.set_editor_property('two_sided', True)
    c = E(mat, unreal.MaterialExpressionConstant3Vector, -500, -100)
    c.set_editor_property('constant', unreal.LinearColor(0.9, 0.95, 0.93, 1))
    mel.connect_material_property(c, '', unreal.MaterialProperty.MP_BASE_COLOR)
    o = E(mat, unreal.MaterialExpressionConstant, -500, 50)
    o.set_editor_property('r', 0.12)
    mel.connect_material_property(o, '', unreal.MaterialProperty.MP_OPACITY)
    r = E(mat, unreal.MaterialExpressionConstant, -500, 150)
    r.set_editor_property('r', 0.02)
    mel.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
    try:   # пропускание тонкого стекла (лёгкий зеленоватый оттенок)
        out = E(mat, unreal.MaterialExpressionThinTranslucentMaterialOutput, -100, 250)
        tr = E(mat, unreal.MaterialExpressionConstant3Vector, -500, 250)
        tr.set_editor_property('constant', unreal.LinearColor(0.9, 0.96, 0.94, 1))
        mel.connect_material_expressions(tr, '', out, '')
    except Exception as e:
        say('thin translucent output: %s' % e)
    mel.recompile_material(mat)
    assets.save_asset(path)
    return mat


def mi(name, parent, textures=None, scalars=None, vectors=None):
    path = '/Game/Interior/Mat/MI_' + name
    m = unreal.load_asset(path) if assets.does_asset_exist(path) else tools.create_asset(
        'MI_' + name, '/Game/Interior/Mat', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(m, parent)
    for k, v in (textures or {}).items():
        mel.set_material_instance_texture_parameter_value(m, k, v)
    for k, v in (scalars or {}).items():
        mel.set_material_instance_scalar_parameter_value(m, k, float(v))
    for k, v in (vectors or {}).items():
        mel.set_material_instance_vector_parameter_value(m, k, v)
    mel.update_material_instance(m)
    assets.save_asset(path)
    return m


def tset(prefix):
    return {'Diffuse': tex(prefix + '_diff_1k.jpg'), 'Normal': tex(prefix + '_nor_gl_1k.jpg', 'normal'),
            'Rough': tex(prefix + '_rough_1k.jpg', 'mask')}


SCAN_4K = [s.strip() for s in os.environ.get('KALIT_4K', 'herringbone_parquet,oak_veneer_01,white_stucco').split(',')]   # крупно в кадре; остальным хватает 2K


def scan(sid, fallback=None):
    """2K-скан поверхности (Poly Haven, CC0) из assets-inbox/surfaces/<sid>/ → {'Diffuse','Normal','Rough','AO'}.
    Нет файлов или ключ в KALIT_SCAN_OFF — None (остаётся старая 1K-текстура)."""
    if sid in [s.strip() for s in os.environ.get('KALIT_SCAN_OFF', '').split(',')]:
        return fallback
    res = '4k' if sid in SCAN_4K and os.path.isdir(os.path.join(INBOX, 'surfaces_4k', sid)) else '2k'
    d = os.path.join(INBOX, 'surfaces_4k' if res == '4k' else 'surfaces', sid)
    f = lambda k: os.path.join(d, '%s_%s_%s.jpg' % (sid, k, res))
    if not all(os.path.exists(f(k)) for k in ('diff', 'nor_gl', 'rough')):
        return fallback
    folder = '/Game/Interior/Tex'
    t = {'Diffuse': tex(f('diff'), 'color', folder), 'Normal': tex(f('nor_gl'), 'normal', folder),
         'Rough': tex(f('rough'), 'mask', folder)}
    if os.path.exists(f('ao')):
        t['AO'] = tex(f('ao'), 'mask', folder)
    say('скан %s: %s' % (res, sid))
    return t


def fab_scan(sid):
    """Ткань из 2K-скана для мастера ткани: рельеф, шероховатость и «пятнистость» (AO) самой ткани."""
    t = scan(sid)
    if not t:
        return None
    return {'Normal': t['Normal'], 'Rough': t['Rough'], 'Var': t.get('AO', t['Rough'])}


def materials():
    M = interior_master()
    FAB = fabric_master()
    lin = unreal.LinearColor
    s_floor = scan('herringbone_parquet')
    s_stucco = scan('white_stucco')
    s_marble = scan('marble_01')
    s_oak = scan('oak_veneer_01')
    nao = lambda t: {k: v for k, v in t.items() if k != 'AO'}       # у мастера поверхностей нет входа AO
    f_boucle = fab_scan('curly_teddy_natural')
    f_rug = fab_scan('knitted_fleece')
    # родные карты мастера ткани — чтобы при откате скана инстанс не сохранил чужие текстуры
    fab0 = {'Normal': tex('boucle_nor_gl.png', 'normal'), 'Rough': tex('boucle_rough.png', 'mask'), 'Var': tex('boucle_var.png', 'mask')}
    mats = {
        # пол — светлый дуб, широкая доска (#C9A882)
        # 2K-скан ёлочки: повтор ~3.4 м; тон подогнан к прежней средней яркости и теплоте пола
        'floor': mi('OakFloor', M, nao(s_floor), {'TileSize': 3.4, 'RoughMin': 0.4, 'RoughMax': 0.75, 'NormalStrength': 0.7},
                    {'Tint': lin(1.8, 2.1, 2.5, 1)}) if s_floor else
                 mi('OakFloor', M, tset('laminate_floor_02'), {'TileSize': 2.4, 'RoughMin': 0.45, 'RoughMax': 0.75, 'NormalStrength': 0.8},
                    {'Tint': lin(1.62, 1.6, 1.58, 1)}),
        # стены — тёплая белая штукатурка (#EFEAE2), только рельеф
        'plaster': mi('Plaster', M, nao(s_stucco) if s_stucco else tset('white_plaster_02'), {'TileSize': 3.0, 'DiffuseAmount': 0.0, 'RoughMin': 0.8, 'RoughMax': 0.95, 'NormalStrength': 0.35},
                      {'Tint': srgb('#EFEAE2')}),
        'ceiling': mi('Ceiling', M, nao(s_stucco) if s_stucco else tset('white_plaster_02'), {'TileSize': 3.0, 'DiffuseAmount': 0.0, 'RoughMin': 0.9, 'RoughMax': 0.95, 'NormalStrength': 0.1},
                      {'Tint': srgb('#F3F0EB')}),
        # дуб мебели (тумба, пенал, стол, полка)
        'oak': mi('Oak', M, nao(s_oak), {'TileSize': 1.83, 'RoughMin': 0.4, 'RoughMax': 0.7, 'NormalStrength': 0.6},
                  {'Tint': lin(1.48, 1.69, 2.28, 1)}) if s_oak else
               mi('Oak', M, tset('white_oak_veneer'), {'TileSize': 1.6, 'RoughMin': 0.4, 'RoughMax': 0.7, 'NormalStrength': 0.6},
                  {'Tint': lin(1.9, 1.85, 1.78, 1)}),
        # травертин (#D8CBB6)
        'travertine': mi('Travertine', M, nao(s_marble) if s_marble else tset('marble_01'), {'TileSize': 2.6, 'DiffuseAmount': 0.55, 'RoughMin': 0.35, 'RoughMax': 0.7, 'NormalStrength': 0.5},
                         {'Tint': srgb('#E2D6C2')}),
        'stone_out': mi('StoneOut', M, nao(s_marble) if s_marble else tset('marble_01'), {'TileSize': 3.0, 'DiffuseAmount': 0.5, 'RoughMin': 0.6, 'RoughMax': 0.9},
                        {'Tint': srgb('#D9D2C6')}),
        # букле (#E6DDCF) и ковёр (#B9A88F) — рельеф льна, свой тон
        'boucle': mi('BoucleFabric', FAB, f_boucle, {'TileSize': 0.33, 'NormalStrength': 1.0, 'VarAmount': 0.6}, {'Tint': srgb('#E6DDCF')}) if f_boucle else
                  mi('BoucleFabric', FAB, fab0, {'TileSize': 0.2, 'NormalStrength': 1.0, 'VarAmount': 0.8}, {'Tint': srgb('#E6DDCF')}),
        'rug': mi('RugFabric', FAB, f_rug, {'TileSize': 0.5, 'NormalStrength': 1.0, 'VarAmount': 0.7, 'Cloth': 1.0}, {'Tint': srgb('#B9A88F')}) if f_rug else
               mi('RugFabric', FAB, fab0, {'TileSize': 0.09, 'NormalStrength': 1.0, 'VarAmount': 1.0, 'Cloth': 1.0}, {'Tint': srgb('#B9A88F')}),
        'cushion_terra': mi('CushionTerra', FAB, {'Normal': tex('rough_linen_nor_gl_1k.jpg', 'normal')},
                            {'TileSize': 0.25, 'VarAmount': 0.25, 'NormalStrength': 0.9}, {'Tint': srgb('#A9694F')}),
        'cushion_sand': mi('CushionSand', FAB, None, {'TileSize': 0.16, 'VarAmount': 0.7}, {'Tint': srgb('#D3C3A9')}),
        # бархат стульев — тёплый песочный, мягкий отлив
        'velvet_sand': mi('VelvetSand', FAB, None, {'TileSize': 0.3, 'VarAmount': 0.35, 'NormalStrength': 0.4, 'Cloth': 1.0},
                          {'Tint': srgb('#C8B293')}),
        'throw': mi('Throw', FAB, {'Normal': tex('rough_linen_nor_gl_1k.jpg', 'normal')},
                    {'TileSize': 0.12, 'VarAmount': 0.3, 'NormalStrength': 1.0}, {'Tint': srgb('#BCA98F')}),
        # керамика, книги, лимоны
        'ceramic_white': mi('CeramicWhite', M, tset('white_plaster_02'), {'DiffuseAmount': 0.0, 'RoughMin': 0.3, 'RoughMax': 0.4, 'NormalStrength': 0.15, 'TileSize': 0.5},
                            {'Tint': srgb('#EAE6DE')}),
        'ceramic_dark': mi('CeramicDark', M, tset('white_plaster_02'), {'DiffuseAmount': 0.0, 'RoughMin': 0.5, 'RoughMax': 0.65, 'NormalStrength': 0.4, 'TileSize': 0.4},
                           {'Tint': srgb('#3B3733')}),
        'ceramic_sand': mi('CeramicSand', M, tset('white_plaster_02'), {'DiffuseAmount': 0.0, 'RoughMin': 0.6, 'RoughMax': 0.8, 'NormalStrength': 0.5, 'TileSize': 0.4},
                           {'Tint': srgb('#C9B79C')}),
        'book_a': mi('BookA', M, tset('rough_linen'), {'DiffuseAmount': 0.0, 'RoughMin': 0.7, 'RoughMax': 0.8, 'NormalStrength': 0.3, 'TileSize': 0.3}, {'Tint': srgb('#6E7B6A')}),
        'book_b': mi('BookB', M, tset('rough_linen'), {'DiffuseAmount': 0.0, 'RoughMin': 0.7, 'RoughMax': 0.8, 'NormalStrength': 0.3, 'TileSize': 0.3}, {'Tint': srgb('#C9B8A0')}),
        'book_c': mi('BookC', M, tset('rough_linen'), {'DiffuseAmount': 0.0, 'RoughMin': 0.6, 'RoughMax': 0.7, 'NormalStrength': 0.3, 'TileSize': 0.3}, {'Tint': srgb('#2F3640')}),
        'paper': mi('Paper', M, tset('white_plaster_02'), {'DiffuseAmount': 0.0, 'RoughMin': 0.85, 'RoughMax': 0.9, 'NormalStrength': 0.0}, {'Tint': srgb('#EFE9DC')}),
        'lemon': mi('Lemon', M, tset('white_plaster_02'), {'DiffuseAmount': 0.0, 'RoughMin': 0.4, 'RoughMax': 0.55, 'NormalStrength': 0.6, 'TileSize': 0.05},
                    {'Tint': srgb('#D9B43A')}),
        # соседние дома
        'city_stone': mi('CityStone', M, tset('white_plaster_02'), {'DiffuseAmount': 0.3, 'RoughMin': 0.7, 'RoughMax': 0.9, 'TileSize': 6.0}, {'Tint': srgb('#E2D7C6')}),
        'city_stone2': mi('CityStone2', M, tset('white_plaster_02'), {'DiffuseAmount': 0.3, 'RoughMin': 0.7, 'RoughMax': 0.9, 'TileSize': 6.0}, {'Tint': srgb('#EDE9E2')}),
        'city_frame': mi('CityFrame', M, tset('white_plaster_02'), {'DiffuseAmount': 0.0, 'RoughMin': 0.4, 'RoughMax': 0.5, 'NormalStrength': 0.0}, {'Tint': srgb('#2A2B2D')}),
        'city_glass': unreal.load_asset('/Game/Kalit/M_KalitGlass') or glass_clear(),
        # фасады кухни — тёплый грейж, мат
        'cabinet': mi('Cabinet', M, tset('white_plaster_02'), {'TileSize': 4.0, 'DiffuseAmount': 0.0, 'RoughMin': 0.55, 'RoughMax': 0.6, 'NormalStrength': 0.0},
                      {'Tint': srgb('#DCD5CA')}),
        # чёрный металл (#1E1F21), порошковая краска
        'metal_black': mi('MetalBlack', M, tset('white_plaster_02'), {'DiffuseAmount': 0.0, 'RoughMin': 0.4, 'RoughMax': 0.45, 'NormalStrength': 0.0},
                          {'Tint': srgb('#1E1F21')}),
        'steel': mi('Steel', M, tset('white_plaster_02'), {'DiffuseAmount': 0.0, 'RoughMin': 0.22, 'RoughMax': 0.25, 'NormalStrength': 0.0, 'Metallic': 1.0},
                    {'Tint': srgb('#C9C9C6')}),
        'brass': mi('Brass', M, tset('white_plaster_02'), {'DiffuseAmount': 0.0, 'RoughMin': 0.28, 'RoughMax': 0.32, 'NormalStrength': 0.0, 'Metallic': 1.0},
                    {'Tint': srgb('#C9A46A')}),
        'screen': mi('Screen', M, tset('white_plaster_02'), {'DiffuseAmount': 0.0, 'RoughMin': 0.04, 'RoughMax': 0.05, 'NormalStrength': 0.0},
                     {'Tint': srgb('#08090A')}),
        # LED-линия 2700 K
        'led': mi('Led', M, tset('white_plaster_02'), {'DiffuseAmount': 0.0, 'NormalStrength': 0.0, 'Emissive': 6.0},
                  {'Tint': lin(1.0, 0.62, 0.32, 1)}),
        # плафон-облако (светильник Cotton Clouds): матовый тёплый белый, светится изнутри
        'cloud_glow': mi('CloudGlow', M, tset('white_plaster_02'), {'DiffuseAmount': 0.0, 'RoughMin': 0.9, 'RoughMax': 0.95, 'NormalStrength': 0.3,
                                                                   'TileSize': 0.15, 'Emissive': float(os.environ.get('KALIT_CLOUD_GLOW', 1.5))},
                         {'Tint': srgb('#F6EEE2')}),
        'linen_curtain': curtain_master(),
        'glass': glass_clear(),
    }
    return mats


# ---------------------------------------------------------------- материалы v7 (текстуры — gen_v7_textures.py)
def curtain7_master(masked):
    """Ткань на просвет (two-sided foliage): лён — плотный, тюль — с настоящим плетением (маска нитей, без прозрачности)."""
    name = 'M_KalitSheer7' if masked else 'M_KalitCurtain7'
    path = '/Game/Interior/' + name
    if assets.does_asset_exist(path):
        return unreal.load_asset(path)
    mat = tools.create_asset(name, '/Game/Interior', unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property('two_sided', True)
    mat.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    uv = E(mat, unreal.MaterialExpressionTextureCoordinate, -1100, 0)
    if masked:
        mat.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED)
        mt = tex('v7_sheer_mask.png', 'mask')
        try:                                                 # нити нельзя усреднять: без мип-уровней и без сглаживания
            mt.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
            mt.set_editor_property('filter', unreal.TextureFilter.TF_NEAREST)
            assets.save_asset(mt.get_path_name())
        except Exception as e:
            say('тюль, фильтр маски: %s' % e)
        mk = scalar(mat, 'MaskTile', 0.022, -1100, 500)
        md = E(mat, unreal.MaterialExpressionDivide, -900, 420)
        mel.connect_material_expressions(uv, '', md, 'A')
        mel.connect_material_expressions(mk, '', md, 'B')
        ms = E(mat, unreal.MaterialExpressionTextureSampleParameter2D, -700, 420)
        ms.set_editor_property('parameter_name', 'Mask')
        ms.set_editor_property('texture', mt)
        ms.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
        mel.connect_material_expressions(md, '', ms, 'UVs')
        mel.connect_material_property(ms, 'R', unreal.MaterialProperty.MP_OPACITY_MASK)
    else:
        tile = scalar(mat, 'TileSize', 0.35, -1100, 120)
        uvd = E(mat, unreal.MaterialExpressionDivide, -900, 40)
        mel.connect_material_expressions(uv, '', uvd, 'A')
        mel.connect_material_expressions(tile, '', uvd, 'B')
        n = E(mat, unreal.MaterialExpressionTextureSampleParameter2D, -700, 0)
        n.set_editor_property('parameter_name', 'Normal')
        n.set_editor_property('texture', tex('rough_linen_nor_gl_1k.jpg', 'normal'))
        n.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
        mel.connect_material_expressions(uvd, '', n, 'UVs')
        mel.connect_material_property(n, 'RGB', unreal.MaterialProperty.MP_NORMAL)
    tint = E(mat, unreal.MaterialExpressionVectorParameter, -700, -300)
    tint.set_editor_property('parameter_name', 'Tint')
    tint.set_editor_property('default_value', srgb('#EEEAE2'))
    mel.connect_material_property(tint, '', unreal.MaterialProperty.MP_BASE_COLOR)
    k = scalar(mat, 'Trans', 0.5 if masked else 0.28, -700, -140)       # доля света на просвет
    sss = E(mat, unreal.MaterialExpressionMultiply, -400, -180)
    mel.connect_material_expressions(tint, '', sss, 'A')
    mel.connect_material_expressions(k, '', sss, 'B')
    mel.connect_material_property(sss, '', unreal.MaterialProperty.MP_SUBSURFACE_COLOR)
    r = E(mat, unreal.MaterialExpressionConstant, -400, 180)
    r.set_editor_property('r', 0.9)
    mel.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
    sp = E(mat, unreal.MaterialExpressionConstant, -400, 260)
    sp.set_editor_property('r', 0.2)
    mel.connect_material_property(sp, '', unreal.MaterialProperty.MP_SPECULAR)
    mel.recompile_material(mat)
    assets.save_asset(path)
    return mat


def materials_v7(mats):
    """Палитра v7: нейтральный белый, светлый натуральный дуб, травертин без желтизны, тёмный акцент — копчёный дуб.
    Тон уже заложен в текстурах v7_*, поэтому Tint = 1. Блеск слегка «гуляет» по карте разводов."""
    M, FAB = interior_master(), fabric_master()
    lin = unreal.LinearColor
    one = lin(1, 1, 1, 1)
    oak = scan('oak_veneer_01') or tset('white_oak_veneer')
    par = scan('herringbone_parquet') or tset('laminate_floor_02')
    stu = scan('white_stucco') or tset('white_plaster_02')
    sm = tex('v7_smudge_rough.jpg', 'mask')
    base = {'Diffuse': tex('white_plaster_02_diff_1k.jpg'), 'Normal': tex('white_plaster_02_nor_gl_1k.jpg', 'normal'), 'Rough': sm}
    trav = {'Diffuse': tex('v7_travertine_diff.jpg'), 'Normal': tex('v7_travertine_nor_gl.png', 'normal'), 'Rough': tex('v7_travertine_rough.jpg', 'mask')}
    linen = {'Normal': tex('rough_linen_nor_gl_1k.jpg', 'normal'), 'Rough': tex('rough_linen_rough_1k.jpg', 'mask'), 'Var': tex('boucle_var.png', 'mask')}
    fab0 = {'Normal': tex('boucle_nor_gl.png', 'normal'), 'Rough': tex('boucle_rough.png', 'mask'), 'Var': tex('boucle_var.png', 'mask')}
    ph_tex = lambda pid, k: os.path.join(INBOX, 'polyhaven', pid, 'textures', '%s_%s_2k.jpg' % (pid, k))
    # подушки Poly Haven: берём только складки и шероховатость, пёстрый рисунок заменён ровным льном
    pillow = {'Normal': tex(ph_tex('throw_pillows_01', 'nor_gl'), 'normal'), 'Rough': tex(ph_tex('throw_pillows_01', 'rough'), 'mask'),
              'Var': tex('boucle_var.png', 'mask')}
    teddy, fleece = fab_scan('curly_teddy_natural') or fab0, fab_scan('knitted_fleece') or fab0

    def wood(name, diff, s, tile, r0, r1, ns):
        return mi(name, M, {'Diffuse': tex(diff), 'Normal': s['Normal'], 'Rough': s['Rough']},
                  {'TileSize': tile, 'DiffuseAmount': 1.0, 'RoughMin': r0, 'RoughMax': r1, 'NormalStrength': ns}, {'Tint': one})

    def plain(name, color, r0, r1, tile=0.6, **kw):
        sc = {'DiffuseAmount': 0.0, 'RoughMin': r0, 'RoughMax': r1, 'NormalStrength': 0.0, 'TileSize': tile}
        sc.update(kw)
        return mi(name, M, base, sc, {'Tint': srgb(color)})

    def cloth(name, maps, color, tile, ns, var, c=0.8):
        return mi(name, FAB, maps, {'TileSize': tile, 'NormalStrength': ns, 'VarAmount': var, 'Cloth': c}, {'Tint': srgb(color)})

    out = {
        'floor': wood('V7_Floor', 'v7_floor_diff.jpg', par, 3.4, 0.34, 0.62, 0.8),
        'oak': wood('V7_Oak', 'v7_oak_diff.jpg', oak, 1.3, 0.42, 0.68, 0.6),
        'smoked': wood('V7_Smoked', 'v7_smoked_diff.jpg', oak, 1.3, 0.36, 0.60, 0.6),
        'travertine': mi('V7_Travertine', M, trav, {'TileSize': 1.9, 'DiffuseAmount': 1.0, 'RoughMin': 0.22, 'RoughMax': 0.62, 'NormalStrength': 0.8}, {'Tint': one}),
        'stone_out': mi('V7_StoneOut', M, trav, {'TileSize': 2.5, 'DiffuseAmount': 1.0, 'RoughMin': 0.6, 'RoughMax': 0.9, 'NormalStrength': 0.8},
                        {'Tint': lin(0.36, 0.36, 0.37, 1)}),
        'plaster': mi('V7_Plaster', M, {k: stu[k] for k in ('Diffuse', 'Normal', 'Rough')},
                      {'TileSize': 2.4, 'DiffuseAmount': 0.0, 'RoughMin': 0.82, 'RoughMax': 0.95, 'NormalStrength': 0.22}, {'Tint': srgb('#EFEDE9')}),
        'ceiling': mi('V7_Ceiling', M, {k: stu[k] for k in ('Diffuse', 'Normal', 'Rough')},
                      {'TileSize': 2.4, 'DiffuseAmount': 0.0, 'RoughMin': 0.9, 'RoughMax': 0.97, 'NormalStrength': 0.08}, {'Tint': srgb('#F4F3F0')}),
        'plaster_smooth': plain('V7_PlasterSmooth', '#F2F1EE', 0.7, 0.8),
        'cabinet': plain('V7_Door', '#E8E6E1', 0.5, 0.62, 1.5),
        'metal_black': plain('V7_MetalBlack', '#1C1D1F', 0.28, 0.58, 0.5),
        'gunmetal': plain('V7_Gunmetal', '#4A4743', 0.18, 0.42, 0.25, Metallic=1.0),
        'steel': plain('V7_Steel', '#C3C5C7', 0.16, 0.42, 0.3, Metallic=1.0),
        'brass': plain('V7_Brass', '#BC9A63', 0.18, 0.42, 0.25, Metallic=1.0),
        'black_glass': plain('V7_BlackGlass', '#07080A', 0.02, 0.14, 0.45),
        'screen': plain('V7_Screen', '#050607', 0.05, 0.16, 0.9),
        'bottle': plain('V7_Bottle', '#17200F', 0.02, 0.08, 0.3),
        'mark': plain('V7_Mark', '#8E8F90', 0.4, 0.5),
        'paper': plain('V7_Paper', '#EFEBE3', 0.8, 0.9),
        'art': mi('V7_Art', M, {'Diffuse': tex('v7_art_diff.jpg'), 'Normal': tex('v7_art_nor_gl.png', 'normal'), 'Rough': sm},
                  {'TileSize': 1.0, 'DiffuseAmount': 1.0, 'RoughMin': 0.5, 'RoughMax': 0.8, 'NormalStrength': 0.7}, {'Tint': one}),
        'boucle_york': cloth('V7_BoucleYork', teddy, '#EAE6DD', 0.33, 1.5, 0.8, 1.0),
        'boucle': cloth('V7_Boucle', teddy, '#EAE6DD', 0.33, 1.5, 0.8, 1.0),
        'cushion_linen': cloth('V7_CushionLinen', linen, '#CFC3B0', 0.28, 1.0, 0.25, 0.5),
        'cushion_rust': cloth('V7_CushionRust', linen, '#97583E', 0.28, 1.0, 0.25, 0.6),
        'cushion_graphite': cloth('V7_CushionGraphite', teddy, '#4A4C4F', 0.22, 1.2, 0.7, 0.8),
        'throw': cloth('V7_Throw', fleece, '#8C8274', 0.30, 1.4, 0.8, 0.8),
        'rug': cloth('V7_Rug', fleece, '#CDC7BC', 0.45, 1.4, 0.85, 0.9),
        'velvet_sand': cloth('V7_ChairVelvet', fab0, '#8E8172', 0.3, 0.35, 0.3, 1.0),
        'linen_curtain': mi('V7_LinenCurtain', curtain7_master(False), None, None, {'Tint': srgb('#ECE8E0')}),
        'sheer': mi('V7_Sheer', curtain7_master(True), None, None, {'Tint': srgb('#F3F2EF')}),
        'lemon': mi('V7_Lemon', M, {k: stu[k] for k in ('Diffuse', 'Normal', 'Rough')},
                    {'TileSize': 0.16, 'DiffuseAmount': 0.0, 'RoughMin': 0.34, 'RoughMax': 0.52, 'NormalStrength': 0.8}, {'Tint': srgb('#DDB52F')}),
        'led': plain('V7_LedOff', '#F2F1EE', 0.5, 0.6, Emissive=float(os.environ.get('KALIT_LED_GLOW', 0.0))),
        # плафоны: тёплые, как их свет 2800 К, но без пересвета — днём светильник только тлеет
        'cloud_glow': plain('V7_CloudGlow', '#FFE4C6', 0.85, 0.95, Emissive=float(os.environ.get('KALIT_CLOUD_GLOW', 0.45))),
        'lemon_scan': mi('V7_LemonScan', interior_master('M_KalitInteriorG', 'G'),
                         {'Diffuse': tex(ph_tex('lemon', 'diff')), 'Normal': tex(ph_tex('lemon', 'nor_gl'), 'normal'), 'Rough': tex(ph_tex('lemon', 'arm'), 'mask')},
                         {'TileSize': 1.0, 'DiffuseAmount': 1.0, 'RoughMin': 0.0, 'RoughMax': 1.0, 'NormalStrength': 1.0}, {'Tint': one}),
        'pillow_linen': cloth('V7_PillowLinen', pillow, '#D3C9B8', 1.0, 1.0, 0.0, 0.5),
        'pillow_rust': cloth('V7_PillowRust', pillow, '#97583E', 1.0, 1.0, 0.0, 0.6),
        'pillow_graphite': cloth('V7_PillowGraphite', pillow, '#4A4C4F', 1.0, 1.0, 0.0, 0.6),
        'soil': mi('V7_Soil', M, {k: stu[k] for k in ('Diffuse', 'Normal', 'Rough')},
                   {'TileSize': 0.2, 'DiffuseAmount': 0.0, 'RoughMin': 0.9, 'RoughMax': 1.0, 'NormalStrength': 2.0}, {'Tint': srgb('#33281F')}),
        'city_stone': plain('V7_CityStone', '#BFB8AC', 0.8, 0.9, 6.0),
        'city_stone2': plain('V7_CityStone2', '#C9C7C1', 0.8, 0.9, 6.0),
        'city_brick': plain('V7_CityBrick', '#8F7767', 0.8, 0.9, 6.0),
        'city_blind': plain('V7_CityBlind', '#B9B6AF', 0.8, 0.9, 6.0),
        'lawn': mi('V7_Lawn', M, {'Diffuse': tex('v7_lawn_diff.jpg'), 'Normal': base['Normal'], 'Rough': sm},
                   {'TileSize': 0.005, 'DiffuseAmount': 1.0, 'RoughMin': 0.9, 'RoughMax': 1.0, 'NormalStrength': 0.0, 'Specular': 0.1}, {'Tint': one}),
    }
    for k, c, a, b in (('ceramic_white', '#E9E6DF', 0.28, 0.5), ('ceramic_dark', '#35322F', 0.42, 0.7), ('ceramic_sand', '#BFB29F', 0.5, 0.8)):
        out[k] = mi('V7_' + k, M, {'Diffuse': base['Diffuse'], 'Normal': stu['Normal'], 'Rough': sm},
                    {'TileSize': 0.45, 'DiffuseAmount': 0.0, 'RoughMin': a, 'RoughMax': b, 'NormalStrength': 0.35}, {'Tint': srgb(c)})
    mats.update(out)
    say('материалы v7: %d' % len(out))


def assign(mesh, mats):
    used = []
    for i, sm in enumerate(mesh.static_materials):
        names = [str(sm.material_slot_name).lower()]
        if sm.material_interface:
            names.append(sm.material_interface.get_name().lower())
        key = next((n for n in names if n in mats), None)
        for n in names if key is None else []:
            for k in mats:
                if n == k or n.endswith('_' + k) or n == 'mi_' + k or n.startswith(k):
                    key = k
                    break
            if key:
                break
        if key:
            mesh.set_material(i, mats[key])
        used.append('%s→%s' % (names[0], key))
    assets.save_asset(mesh.get_path_name())
    return used


# ---------------------------------------------------------------- Megascans: сканы поверхностей вместо фото-текстур
MS_ROOTS = ('/Game/Fab', '/Game/Megascans', '/Game/Quixel', '/Game/MSPresets')
MS_CFG = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'megascans_slots.json')


def megascans(mats):
    """По megascans_slots.json ищет скачанные из Fab поверхности и ставит их на слоты интерьера (пол, стены, камень…).
    Пустой конфиг или нет ассетов — остаются наши материалы."""
    import json
    if not os.path.exists(MS_CFG):
        return
    with open(MS_CFG, encoding='utf-8') as fp:
        cfg = json.load(fp)
    groups = {}
    for root in MS_ROOTS:
        if not assets.does_directory_exist(root):
            continue
        for ap in assets.list_assets(root, recursive=True, include_folder=False):
            if str(assets.find_asset_data(ap).asset_class_path.asset_name) == 'Texture2D':
                groups.setdefault(ap.rsplit('/', 1)[0], []).append(ap)
    if not groups:
        say('Megascans: в проекте пока нет скачанных поверхностей (%s)' % ', '.join(MS_ROOTS))
        return
    MG = interior_master('M_KalitInteriorG', 'G')
    M = interior_master()
    for slot, c in cfg.items():
        if slot.startswith('_') or slot not in mats or not c.get('find'):
            continue
        words = [w.lower() for w in c['find']]
        cands = [d for d in groups if all(w in d.lower() for w in words)]
        if not cands:
            say('Megascans %s: не найдено (%s)' % (slot, ' '.join(words)))
            continue
        d = sorted(cands)[0]
        names = {ap: ap.split('/')[-1].split('.')[0].lower() for ap in groups[d]}
        pick = lambda *keys: next((ap for ap, n in names.items() if any(k in n for k in keys)), None)
        col, nor = pick('basecolor', 'albedo', 'diffuse'), pick('normal')
        rough, packed = pick('roughness'), pick('ordp', '_orm', '_ord', '_arm')
        if not col:
            say('Megascans %s: в %s нет карты цвета' % (slot, d))
            continue
        tx = {'Diffuse': unreal.load_asset(col)}
        if nor:
            tx['Normal'] = unreal.load_asset(nor)
        parent = M
        if rough:
            tx['Rough'] = unreal.load_asset(rough)
        elif packed:
            tx['Rough'] = unreal.load_asset(packed)
            parent = MG
        tint = c.get('tint')
        mats[slot] = mi('MS_' + slot, parent, tx,
                        {'TileSize': c.get('tile_m', 2.0), 'DiffuseAmount': 1.0, 'RoughMin': c.get('rough_min', 0.0),
                         'RoughMax': c.get('rough_max', 1.0), 'NormalStrength': c.get('normal', 1.0)},
                        {'Tint': srgb(tint) if tint else unreal.LinearColor(1, 1, 1, 1)})
        say('Megascans %s ← %s' % (slot, d))


# ---------------------------------------------------------------- модели из библиотеки (kalit_library.py) вместо самодельной мебели
SLOTS_CFG = os.environ.get('KALIT_SLOTS') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'furniture_slots.json')
LIB_JSON = os.path.join(PROJ, 'Saved', os.environ.get('KALIT_LIB_OUT', 'kalit_library.json'))


def load_slots():
    import json
    slots, lib = {}, {}
    if os.path.exists(SLOTS_CFG):
        with open(SLOTS_CFG, encoding='utf-8') as fp:
            slots = {k: v for k, v in json.load(fp).items() if not k.startswith('_')}
    slots['extra'] = [c for c in slots.get('extra', []) if not c.get('off')]
    if os.environ.get('KALIT_NO_PLACEHOLDERS') == '1':       # кадры для публикации: без моделей с неясной лицензией
        for k, c in list(slots.items()):
            if k != 'extra' and c.get('placeholder'):
                slots[k] = c.get('alt') or {}
        slots['extra'] = [c for c in slots['extra'] if not c.get('placeholder')]
        say('временные модели (placeholder) отключены')
    if os.path.exists(LIB_JSON):
        with open(LIB_JSON, encoding='utf-8') as fp:
            lib = json.load(fp)
    return slots, lib


ROLL_SIGN = -1.0     # крен Unreal (roll) противоположен правой системе: roll=+90 кладёт ось -Y вверх (проверено рендером)
INBOX = os.path.join(os.environ.get('KALIT_REPO', r'C:\Users\USER\Desktop\IT и программирование\Стартапы\buildings'), 'assets-inbox')
_spec_cache = {}


def spec_mi(spec):
    """Материал слота из карт самой модели: {"color": "telegram/orchid/33/leaf.jpg", "normal": …, "rough": …,
    "gloss": …, "opacity": …, "tint": "#RRGGBB", "rough_scale": 0.6}. Пути — от assets-inbox."""
    import hashlib
    import json as _js
    key = _js.dumps(spec, sort_keys=True)
    if key in _spec_cache:
        return _spec_cache[key]
    masked = bool(spec.get('opacity') or spec.get('two_sided'))      # маскированный мастер — двусторонний (лепестки, листья)
    parent = unreal.load_asset('/Game/Library/_Pipe/' + ('M_KalitLibMasked' if masked else 'M_KalitLib'))
    if not parent:              # мастер ещё не создан — берём построитель из kalit_library (без запуска его main)
        import sys
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        auto = os.environ.pop('KALIT_AUTO', None)
        try:
            import kalit_library
            parent = kalit_library.lib_master(masked)
        except Exception as e:
            say('spec_mi: мастер не создан: %s' % e)
        finally:
            if auto is not None:
                os.environ['KALIT_AUTO'] = auto
    if not parent:
        say('spec_mi: нет мастера M_KalitLib — запусти kalit_library.py')
        return None
    folder = '/Game/Library/_Custom'
    name = 'MI_Spec_' + hashlib.md5(key.encode('utf-8')).hexdigest()[:10]
    path = folder + '/' + name
    inst = unreal.load_asset(path) if assets.does_asset_exist(path) else tools.create_asset(
        name, folder, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(inst, parent)

    def t(rel, kind):
        p = os.path.join(INBOX, rel)
        if not os.path.exists(p):
            say('spec_mi: нет файла %s' % rel)
            return None
        tx = tex(p, kind, folder=folder + '/Tex')
        if kind == 'normal' and tx.get_editor_property('flip_green_channel'):   # карты 3ds Max — DirectX
            tx.set_editor_property('flip_green_channel', False)
            assets.save_asset(tx.get_path_name())
        return tx
    for k, pn, kind in (('color', 'Color', 'color'), ('normal', 'Normal', 'normal'), ('rough', 'Rough', 'mask'),
                        ('gloss', 'Rough', 'mask'), ('opacity', 'Opacity', 'mask')):
        if spec.get(k):
            x = t(spec[k], kind)
            if x:
                mel.set_material_instance_texture_parameter_value(inst, pn, x)
    mel.set_material_instance_scalar_parameter_value(inst, 'InvertRough', 1.0 if spec.get('gloss') else 0.0)
    mel.set_material_instance_scalar_parameter_value(inst, 'RoughScale', float(spec.get('rough_scale',
                                                     1.0 if (spec.get('rough') or spec.get('gloss')) else 0.6)))
    if spec.get('tint'):
        mel.set_material_instance_vector_parameter_value(inst, 'Tint', srgb(spec['tint'], float(spec.get('bright', 1.0))))
    elif spec.get('bright'):
        b = float(spec['bright'])
        mel.set_material_instance_vector_parameter_value(inst, 'Tint', unreal.LinearColor(b, b, b, 1))
    mel.update_material_instance(inst)
    assets.save_asset(path)
    _spec_cache[key] = inst
    return inst


def put_lib(entry, F, x, z, y=0.0, face=(0, 1), yaw=0.0, scale=1.0, height_m=None, label='Lib', roll=0.0,
            mat_map=None, mats=None, only=None, anchor=None):
    """Ставит модель из библиотеки: центр по плану в (x, z), низ — на пол (+y), лицо — в сторону face (+ доворот yaw).
    roll — поставить «лежащую» модель (OBJ с осью Y вверх): -90 / 90. mat_map — {слот: ключ материала из mats}.
    Все части модели получают один трансформ. only — взять только эти меши набора (имена);
    anchor — [x, y] в см модели, что ставить в (x, z) вместо центра габаритов (например ствол дерева)."""
    lo0, hi0 = entry['min_cm'], entry['max_cm']
    paths = entry['meshes']
    if only:
        paths = [p for p in paths if p.split('.')[-1] in only]
        if len(paths) != len(only):
            say('НЕТ МЕШЕЙ %s: нужны %s' % (label, only))
        bb = [bounds(unreal.load_asset(p)) for p in paths]
        if not bb:
            return []
        lo0 = [min(getattr(b[0], k) for b in bb) for k in 'xyz']
        hi0 = [max(getattr(b[1], k) for b in bb) for k in 'xyz']
    r = math.radians(roll * ROLL_SIGN)
    pts = []
    for X in (lo0[0], hi0[0]):
        for Y in (lo0[1], hi0[1]):
            for Z in (lo0[2], hi0[2]):
                pts.append((X, Y * math.cos(r) - Z * math.sin(r), Y * math.sin(r) + Z * math.cos(r)))
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    if height_m:
        scale = height_m * 100.0 / max(hi[2] - lo[2], 1e-3)
    a = math.radians(F.yaw(*face) + yaw)
    cx, cy = (lo[0] + hi[0]) / 2 * scale, (lo[1] + hi[1]) / 2 * scale
    if anchor:
        cx, cy = anchor[0] * scale, anchor[1] * scale
    base = F.vec(x, y, z)
    loc = unreal.Vector(base.x - (cx * math.cos(a) - cy * math.sin(a)), base.y - (cx * math.sin(a) + cy * math.cos(a)),
                        base.z - lo[2] * scale)
    out = []
    for i, path in enumerate(paths):
        mesh = unreal.load_asset(path)
        if not mesh:
            continue
        act = actors_sub.spawn_actor_from_object(mesh, loc, unreal.Rotator(roll=roll, pitch=0, yaw=math.degrees(a)))
        act.set_actor_scale3d(unreal.Vector(scale, scale, scale))
        act.set_actor_label('%s_%d' % (label, i) if len(paths) > 1 else label)
        act.tags = [unreal.Name('kalit_interior')]
        if mat_map and mats:
            comp = act.static_mesh_component
            for k, sm in enumerate(mesh.static_materials):
                key = mat_map.get(str(sm.material_slot_name))
                if isinstance(key, dict):
                    m_ = spec_mi(key)
                    if m_:
                        comp.set_material(k, m_)
                elif key in mats:
                    comp.set_material(k, mats[key])
        out.append(act)
    return out


def inner_lights(acts, c, label):
    """Лампы внутри светильника из каталога: c['lights'] — точки в метрах модели (x, y вверх, z вперёд).
    no_shadow — плафон в модели непрозрачный: без его тени свет выходит наружу."""
    if not acts or not c.get('lights'):
        return 0
    o, a, k = acts[0].get_actor_location(), math.radians(acts[0].get_actor_rotation().yaw), c.get('scale', 1.0) * 100.0
    if c.get('no_shadow'):
        for act in acts:
            act.static_mesh_component.set_editor_property('cast_shadow', False)
    for i, (x, y, z) in enumerate(c['lights']):
        light(unreal.PointLight, '%s_Light_%d' % (label, i),
              unreal.Vector(o.x + (x * math.cos(a) - z * math.sin(a)) * k, o.y + (x * math.sin(a) + z * math.cos(a)) * k, o.z + y * k), unreal.Rotator(),
              intensity=float(os.environ.get('KALIT_PENDANT', c.get('light', 0.1))), source_radius=c.get('light_cm', 4.0),
              attenuation_radius=500.0, use_temperature=True, temperature=2800.0)
    return len(c['lights'])


# ---------------------------------------------------------------- координаты: план (x, z) в метрах → Unreal (см)
class Frame:
    """Из габаритов импортированной оболочки находит, куда Unreal повернул оси glTF."""

    def __init__(self, shell):
        lo, hi = bounds(shell)
        L = [lo.x, lo.y, lo.z]
        H = [hi.x, hi.y, hi.z]
        ext = [H[i] - L[i] for i in range(3)]
        say('оболочка: min %s max %s' % ([round(v) for v in L], [round(v) for v in H]))
        # x: −0.2…6.2 (640 см), y: −0.2…2.92 (312), z: −0.2…6.8 (700)
        ax = {}
        for name, want in (('x', 640), ('y', 312), ('z', 700)):
            i = min(range(3), key=lambda k: abs(ext[k] - want))
            near_neg = abs(L[i] - (-20)) < 15        # начало оси glTF у минимума → знак +
            ax[name] = (i, 1.0 if near_neg else -1.0)
        self.ax = ax
        say('оси glTF→UE: %s' % ax)

    def vec(self, x, y, z):
        v = [0.0, 0.0, 0.0]
        for name, val in (('x', x), ('y', y), ('z', z)):
            i, s = self.ax[name]
            v[i] += s * val * 100.0
        v[2] += FLOOR_Z
        return unreal.Vector(v[0], v[1], v[2])

    def dvec(self, x, z):
        v = [0.0, 0.0, 0.0]
        for name, val in (('x', x), ('z', z)):
            i, s = self.ax[name]
            v[i] += s * val
        return v

    def yaw(self, fx, fz):
        """Поворот модели (лицом по +z glTF) так, чтобы лицо смотрело в направление (fx, fz) плана."""
        d = self.dvec(fx, fz)
        f0 = self.dvec(0, 1)
        return math.degrees(math.atan2(d[1], d[0]) - math.atan2(f0[1], f0[0]))

    def look(self, frm, to):
        d = self.dvec(to[0] - frm[0], to[1] - frm[1])
        return math.degrees(math.atan2(d[1], d[0]))


# ---------------------------------------------------------------- уровень
def new_level():
    """Открывает уровень интерьера (или создаёт новый) и очищает его. Если открылся не он — стоп:
    иначе всё встанет в уровень ЖК."""
    if assets.does_asset_exist(LEVEL):
        if not level_sub.load_level(LEVEL):
            raise RuntimeError('не удалось открыть ' + LEVEL)
    elif not level_sub.new_level(LEVEL):
        raise RuntimeError('не удалось создать ' + LEVEL)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if not world.get_path_name().startswith(LEVEL):
        raise RuntimeError('открыт не тот уровень: ' + world.get_path_name())
    old = [a for a in actors_sub.get_all_level_actors() if not isinstance(a, unreal.WorldSettings)]
    for a in old:
        actors_sub.destroy_actor(a)
    say('уровень очищен: %d актёров' % len(old))


def put(mesh, F, x, z, y=0.0, face=(0, 1), scale=1.0, label=None, shadow=True):
    a = actors_sub.spawn_actor_from_object(mesh, F.vec(x, y, z), unreal.Rotator(roll=0, pitch=0, yaw=F.yaw(*face)))
    a.set_actor_scale3d(unreal.Vector(scale, scale, scale))
    if label:
        a.set_actor_label(label)
    if not shadow:
        a.static_mesh_component.set_editor_property('cast_shadow', False)
    a.tags = [unreal.Name('kalit_interior')]
    return a


def light(cls, label, loc, rot, **props):
    a = actors_sub.spawn_actor_from_class(cls, loc, rot)
    a.set_actor_label(label)
    c = a.get_component_by_class(unreal.LightComponent)
    for k, v in props.items():
        if k == 'intensity':
            c.set_intensity(v)
        else:
            c.set_editor_property(k, v)
    return a


def sky_hdr():
    """v8: небо для SkyLight — Poly Haven kloofendal_48d_partly_cloudy_puresky (CC0), диск солнца срезан
    (солнце даёт DirectionalLight); тот же файл, что в пробной сцене Y-3D (KalitFabY3D)."""
    path = '/Game/Interior/Sky/T_Kalit_Sky'
    src = os.path.join(SRC_TEX, 'T_Kalit_Sky.hdr')
    if not assets.does_asset_exist(path) and os.path.exists(src):
        t = unreal.AssetImportTask()
        t.filename = src
        t.destination_path = '/Game/Interior/Sky'
        t.automated = True
        t.replace_existing = True
        t.save = True
        tools.import_asset_tasks([t])
    a = unreal.load_asset(path) if assets.does_asset_exist(path) else None
    return a if isinstance(a, unreal.TextureCube) else None


def ph_mesh(meshes, prefer=None):
    """Из нескольких мешей набора Poly Haven берёт нужный (по подстроке) или первый."""
    if prefer:
        for m in meshes:
            if prefer in m.get_name().lower():
                return m
    return sorted(meshes, key=lambda m: m.get_name())[0]


def foliage_fix(pid, meshes):
    master = unreal.load_asset('/Game/Kalit/M_KalitFoliage')
    d = os.path.join(SRC_FURN, pid, 'textures')
    if not master or not os.path.exists(os.path.join(d, pid + '_alpha_1k.jpg')):
        return
    folder = '/Game/Interior/PH/%s/Tex' % pid
    t = {'Diffuse': tex(os.path.join(d, pid + '_diff_1k.jpg'), 'color', folder),
         'Alpha': tex(os.path.join(d, pid + '_alpha_1k.jpg'), 'mask', folder),
         'Normal': tex(os.path.join(d, pid + '_nor_gl_1k.jpg'), 'normal', folder),
         'ARM': tex(os.path.join(d, pid + '_arm_1k.jpg'), 'mask', folder)}
    m = mi(pid + '_Foliage', master, t)
    for mesh in meshes:
        for i in range(len(mesh.static_materials)):
            mesh.set_material(i, m)
        assets.save_asset(mesh.get_path_name())


def hang_cords(acts, glow, canopy, ceiling_z):
    """Шнуры подвеса: дотянуть каждый до потолка и закрыть крепление общей чашей."""
    xs, ys = [], []
    for act in acts:
        mesh = act.static_mesh_component.static_mesh
        if any(str(sm.material_slot_name) in glow for sm in mesh.static_materials):
            continue
        o, e = act.get_actor_bounds(False)
        if max(e.x, e.y) > 3.0 or e.z < 8.0:                 # не шнур, а держатель плафона
            continue
        low, high = o.z - e.z, o.z + e.z
        loc, sc = act.get_actor_location(), act.get_actor_scale3d()
        k = (ceiling_z - 1.0 - low) / max(high - low, 1.0)
        act.set_actor_scale3d(unreal.Vector(sc.x, sc.y, sc.z * k))
        act.set_actor_location(unreal.Vector(loc.x, loc.y, low - (low - loc.z) * k), False, False)
        xs.append(o.x)
        ys.append(o.y)
    if xs and canopy:
        a = actors_sub.spawn_actor_from_object(canopy, unreal.Vector((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, ceiling_z), unreal.Rotator())
        a.set_actor_label('Pendant_Canopy')
        a.tags = [unreal.Name('kalit_interior')]
    say('шнуры до потолка: %d' % len(xs))


def build():
    mats = materials()
    if V7:
        materials_v7(mats)
    megascans(mats)
    gen = {}
    for g in sorted(glob.glob(os.path.join(SRC_GEN, '*.gltf'))):
        name = os.path.splitext(os.path.basename(g))[0]
        ms = import_gltf(g, '/Game/Interior/Gen/' + name)
        if not ms:
            say('НЕ импортировано: ' + name)
            continue
        gen[name] = ms[0]
        lo, hi = bounds(ms[0])
        say('%s: %s | %s…%s' % (name, ', '.join(assign(ms[0], mats)),
                                [round(v) for v in (lo.x, lo.y, lo.z)], [round(v) for v in (hi.x, hi.y, hi.z)]))
    slots, lib = load_slots()
    york = (slots.get('sofa') or {}).get('model') == 'sofa_york'
    src7 = glob.glob(os.path.join(SRC_GEN7, '*.gltf')) + (glob.glob(os.path.join(SRC_YORK, '*.gltf')) if york else [])
    for g in sorted(src7) if V7 else []:
        name = os.path.splitext(os.path.basename(g))[0]
        ms = import_gltf(g, '/Game/Interior/Gen7/' + name)
        if not ms:
            say('НЕ импортировано: ' + name)
            continue
        gen[name] = ms[0]
        lo, hi = bounds(ms[0])
        say('%s: %s | %s…%s' % (name, ', '.join(assign(ms[0], mats)),
                                [round(v) for v in (lo.x, lo.y, lo.z)], [round(v) for v in (hi.x, hi.y, hi.z)]))
    ph = {}
    for d in sorted(glob.glob(os.path.join(SRC_FURN, '*'))):
        pid = os.path.basename(d)
        g = glob.glob(os.path.join(d, '*.gltf'))
        if not g:
            continue
        ms = import_gltf(g[0], '/Game/Interior/PH/' + pid)
        ph[pid] = ms
        foliage_fix(pid, ms)
        for m in ms:
            lo, hi = bounds(m)
            say('PH %s/%s: %s…%s' % (pid, m.get_name(), [round(v) for v in (lo.x, lo.y, lo.z)], [round(v) for v in (hi.x, hi.y, hi.z)]))

    F = Frame(gen['SM_Shell'])
    new_level()

    # --- оболочка и мебель (план: x 0…6, z 0…5; окна в пол на стене z = 5; дверь в холл z = 0, x 4.5…5.4)
    put(gen['SM_Shell'], F, 0, 0, label='Shell')
    before_living = set(a.get_name() for a in actors_sub.get_all_level_actors())
    G = lambda name: gen.get('V7_' + name) or gen['SM_' + name]      # модель v7, а если её нет — прежняя
    put(G('KitchenRun'), F, 1.8, 0.31, label='KitchenRun')
    put(G('KitchenTall'), F, 3.64, 0.31, label='KitchenTall')
    put(G('TVWall'), F, 5.975, 3.0, face=(-1, 0), label='TVWall')

    # мебель: модель из furniture_slots.json (если указана и есть в библиотеке), иначе — своя
    swapped = set()
    at = lambda name, x, z: ((slots.get(name) or {}).get('x', x), (slots.get(name) or {}).get('z', z))       # место своей вещи из конфига
    put(G('Island'), F, *at('island', 1.8, 1.95), label='Island')

    def slot(name, x, z, face, fallback, label, y=0.0):
        c = slots.get(name) or {}
        e = lib.get(c.get('model', ''))
        x, z, face = c.get('x', x), c.get('z', z), tuple(c.get('face', face))       # своё место слота в конфиге
        if c.get('model') and not e:
            say('слот %s: модели «%s» нет в библиотеке — ставлю свою' % (name, c['model']))
        if e:
            put_lib(e, F, x + c.get('dx', 0.0), z + c.get('dz', 0.0), y=y + c.get('dy', 0.0), face=face,
                    yaw=c.get('yaw', 0.0), scale=c.get('scale', 1.0), height_m=c.get('height_m'), label=label,
                    roll=c.get('roll', 0.0), mat_map=c.get('materials'), mats=mats, only=c.get('only'), anchor=c.get('anchor'))
            swapped.add(name)
            say('слот %s ← %s' % (name, c['model']))
        elif fallback is not None:
            put(fallback, F, x, z, y=y, face=face, label=label)

    slot('dining_table', 1.7, 3.75, (0, 1), gen['SM_DiningTable'], 'DiningTable')
    if 'V7_Sofa' in gen and york:     # тот же York, но сглаженный, с подушками и пледом
        pillows = 'Pillows' if 'V7_Pillows' in gen else 'Cushions'         # подушки Poly Haven (CC0), запасные — из York
        for part in ('Sofa', pillows, 'Throw'):
            if 'V7_' + part in gen:
                put(gen['V7_' + part], F, 3.75, 3.0, face=(1, 0), label=part)
        swapped.add('sofa')
    else:
        slot('sofa', 3.75, 3.0, (1, 0), gen['SM_SofaBoucle'], 'Sofa')
    slot('rug', 4.6, 3.0, (1, 0), G('Rug'), 'Rug')
    slot('coffee_table', 4.85, 3.0, (1, 0), gen.get('V7_CoffeeTable') or gen['SM_CoffeeTravertine'], 'CoffeeTable')
    slot('armchair', 5.15, 4.45, (-0.6, -0.8), gen['SM_ArmchairBoucle'], 'Armchair')
    if (slots.get('curtain') or {}).get('model') in lib:          # готовые шторы (например из сцены Fab): те же три места
        for i, x in enumerate((0.36, 3.1, 5.66)):
            slot('curtain', x, 4.80, (0, -1), None, 'Curtain_%d' % i)
    elif 'V7_Curtain_0' in gen:                # лён по краям и на простенке, за ним тюль на части остекления
        for i, x in enumerate((0.36, 3.1, 5.66)):
            put(gen['V7_Curtain_%d' % i], F, x, 4.80, y=0.006, label='Curtain_%d' % i)
        sc = slots.get('sheer') or {}
        if sc.get('model') in lib:             # v8: тюль из сцены Y-3D — несколько полотен на местах "positions" (x плана)
            for i, x in enumerate(sc.get('positions', [])):
                put_lib(lib[sc['model']], F, x, sc.get('z', 4.935), y=sc.get('y', 0.008), face=tuple(sc.get('face', (0, -1))),
                        scale=sc.get('scale', 1.0), label='Sheer_%d' % i)
            say('тюль ← %s × %d' % (sc['model'], len(sc.get('positions', []))))
        else:
            for i, x in enumerate((1.46, 4.80)):
                if 'V7_Sheer_%d' % i in gen:
                    put(gen['V7_Sheer_%d' % i], F, x, 4.925, y=0.008, label='Sheer_%d' % i)
        if 'V7_Rail' in gen:
            put(gen['V7_Rail'], F, 3.0, 4.865, y=2.79, label='CurtainRail')
    else:
        for i, x in enumerate((0.42, 3.1, 5.72)):
            put(gen['SM_Curtain'], F, x, 4.9, y=0.16, label='Curtain_%d' % i)
    for i, (x, z, f) in enumerate(((1.8, 0.95, (0, 1)), (4.3, 3.0, (1, 0)), (5.55, 3.0, (1, 0)))):
        put(gen['SM_LedLine'], F, x, z, y=2.795, face=f, label='LED_%d' % i, shadow=False)
        led = float(os.environ.get('KALIT_LED', 0.0 if V7 else 0.7))            # днём линии выключены: комнату лепит окно
        light(unreal.RectLight, 'LED_Light_%d' % i, F.vec(x, 2.77, z), unreal.Rotator(roll=0, pitch=-90, yaw=F.yaw(*f) + 90),
              intensity=led, source_width=230.0, source_height=4.0, attenuation_radius=700.0,
              use_temperature=True, temperature=3500.0)

    # декор Poly Haven
    # стулья: свои места из "positions": [[x, z], …] (лицом к центру стола) — для круглого стола
    pos = (slots.get('dining_chair') or {}).get('positions')
    chairs = [(p[0], p[1], tuple(p[2:4]) if len(p) > 3 else (at('dining_table', 1.7, 3.75)[0] - p[0], at('dining_table', 1.7, 3.75)[1] - p[1])) for p in pos] if pos else \
        ((1.2, 3.02, (0, 1)), (2.2, 3.02, (0, 1)), (1.2, 4.48, (0, -1)), (2.2, 4.48, (0, -1)))
    for i, (x, z, f) in enumerate(chairs):
        slot('dining_chair', x, z, f, gen['SM_DiningChairBoucle'], 'Chair_%d' % i)
    if 'sofa' not in swapped:            # подушки и плед сшиты под свой диван
        put(gen['SM_SofaDecor'], F, 3.75, 3.0, face=(1, 0), label='SofaDecor')
    extra = slots.get('extra', [])
    replaced = {c.get('replaces') for c in extra if c.get('model') in lib}
    if 'coffee_table' not in swapped and 'coffee_decor' not in replaced:    # книги и чаша — на высоте своего столика
        put(gen['SM_CoffeeDecor'], F, 4.85, 3.0, face=(1, 0), label='CoffeeDecor')
    put(G('KitchenDecor'), F, 1.8, 0.31, label='KitchenDecor')
    if 'V7_LemonBowl' in gen:
        put(gen['V7_LemonBowl'], F, *at('island_decor', 2.25, 1.98), y=0.94, label='LemonBowl')
        if 'V7_TableDecor' in gen:
            td = slots.get('table_decor') or {}
            put(gen['V7_TableDecor'], F, td.get('x', 2.12), td.get('z', 3.42), y=td.get('y', 0.756), face=tuple(td.get('face', (0.5, -0.85))), label='TableDecor')
    else:
        put(gen['SM_IslandDecor'], F, 1.8, 1.95, label='IslandDecor')
    if slots.get('plant', {}).get('model') in lib:
        slot('plant', 3.1, 4.36 if V7 else 4.6, (0, -1), None, 'Plant')
        if slots['plant'].get('planter') and 'V7_Planter' in gen:
            put(gen['V7_Planter'], F, slots['plant'].get('x', 3.1), slots['plant'].get('z', 4.36), label='Planter')
    elif ph.get('anthurium_botany_01'):
        put(ph_mesh(ph['anthurium_botany_01'], '_b'), F, 3.1, 4.6, face=(0, -1), scale=2.6, label='Plant')
    # свободные предметы из библиотеки: "extra": [{"model": …, "x": …, "z": …, "y": …, "face": [fx, fz], "yaw": …}]
    import json as _json
    for i, c in enumerate(extra):
        e = lib.get(c.get('model', ''))
        if e:
            acts = put_lib(e, F, c['x'], c['z'], y=c.get('y', 0.0), face=tuple(c.get('face', (0, 1))), yaw=c.get('yaw', 0.0),
                    scale=c.get('scale', 1.0), height_m=c.get('height_m'), label='Extra_%d' % i,
                    roll=c.get('roll', 0.0), mat_map=c.get('materials'), mats=mats, only=c.get('only'), anchor=c.get('anchor'))
            inner_lights(acts, c, 'Lamp_%d' % i)
        else:
            say('extra %d: модели «%s» нет в библиотеке' % (i, c.get('model')))
    if ph.get('ceramic_vase_01') and 'vase' not in replaced:
        put(ph_mesh(ph['ceramic_vase_01']), F, 1.75, 3.75, y=0.77, label='Vase')
    pc = slots.get('pendant') or {}
    pe = lib.get(pc.get('model', ''))
    if pe:
        # подвес из библиотеки: "glow" — слоты плафонов; у них нет тени, а внутри каждого — точечный свет
        acts = put_lib(pe, F, pc.get('x', 1.7), pc.get('z', 3.75), y=pc.get('y', 1.4), face=tuple(pc.get('face', (0, 1))),
                       yaw=pc.get('yaw', 0.0), scale=pc.get('scale', 1.0), label='Pendant', mat_map=pc.get('materials'), mats=mats, anchor=pc.get('anchor'))
        glow = set(pc.get('glow', []))
        n = 0
        for act in acts:
            comp = act.static_mesh_component
            mesh = comp.static_mesh
            if not any(str(sm.material_slot_name) in glow for sm in mesh.static_materials):
                continue
            comp.set_editor_property('cast_shadow', False)
            o, ext = act.get_actor_bounds(False)
            light(unreal.PointLight, 'Pendant_Light_%d' % n, o, unreal.Rotator(),
                  intensity=float(os.environ.get('KALIT_PENDANT', 0.08 if V7 else pc.get('light', 0.5))), source_radius=max(2.0, min(ext.x, ext.y, ext.z) * 0.6),
                  attenuation_radius=500.0, use_temperature=True, temperature=2800.0)
            n += 1
        n += inner_lights(acts, pc, 'Pendant')
        say('подвес %s: %d плафонов со светом' % (pc['model'], n))
        if V7 and glow:                  # у подвеса с «glow» шнуры отдельными мешами — дотянуть до потолка
            hang_cords(acts, glow, gen.get('V7_Canopy'), FLOOR_Z + 280.0)
    elif ph.get('modern_ceiling_lamp_01'):
        lamp = ph_mesh(ph['modern_ceiling_lamp_01'])
        lo, hi = bounds(lamp)
        top = 2.8 - hi.z / 100.0                      # верх светильника — в потолок
        put(lamp, F, 1.7, 3.75, y=top, label='Pendant')
        light(unreal.PointLight, 'Pendant_Light', F.vec(1.7, top + lo.z / 100.0 + 0.1, 3.75), unreal.Rotator(),
              intensity=float(os.environ.get('KALIT_PENDANT', 1.2)), source_radius=6.0, attenuation_radius=500.0, use_temperature=True, temperature=2800.0)
    if (slots.get('art') or {}).get('model') in lib:          # v8: панно из библиотеки (арочное панно Y-3D) вместо своей картины
        slot('art', 0.003, 3.75, (1, 0), None, 'Picture', y=slots['art'].get('y', 1.0))
    elif 'V7_Art' in gen:
        put(gen['V7_Art'], F, *at('art', 0.003, 3.75), y=1.52, face=(1, 0), label='Picture')
    elif ph.get('hanging_picture_frame_01'):
        put(ph_mesh(ph['hanging_picture_frame_01']), F, 0.02, 3.75, y=1.55, face=(1, 0), label='Picture')

    living_actors = [a for a in actors_sub.get_all_level_actors() if a.get_name() not in before_living]
    # --- улица: газон и деревья за окном
    ground = actors_sub.spawn_actor_from_object(unreal.load_asset('/Engine/BasicShapes/Plane'), unreal.Vector(0, 0, 0), unreal.Rotator())
    ground.set_actor_label('Ground')
    ground.set_actor_scale3d(unreal.Vector(800, 800, 1))       # 800 м: до горизонта за домами
    grass = unreal.load_asset('/Game/Kalit/MI_Grass')
    if V7:
        ground.static_mesh_component.set_material(0, mats['lawn'])
    elif grass:   # газон на солнце при «комнатной» экспозиции выгорает — для вида из окна делаем его глубже
        ground.static_mesh_component.set_material(0, mi('GrassInteriorView', grass, None, None,
                                                           {'Tint': unreal.LinearColor(0.5, 0.62, 0.42, 1)}))
    # у «island_tree» листья крупные и редкие — в окне они выглядят как хлопья; берём густые породы
    import random
    rnd = random.Random(11)
    trees = []
    for pid in ('jacaranda_tree', 'tree_small_02'):
        folder = '/Game/PolyHaven/' + pid
        if assets.does_directory_exist(folder):
            for ap in assets.list_assets(folder, recursive=True, include_folder=False):
                a = unreal.load_asset(ap)
                if isinstance(a, unreal.StaticMesh):
                    trees.append(a)
                    lo, hi = bounds(a)
                    say('дерево %s: высота %.1f м' % (a.get_name(), (hi.z - lo.z) / 100.0))
                    break
    shrubs = []
    for pid in ('shrub_01', 'shrub_02', 'shrub_03', 'shrub_04'):
        folder = '/Game/PolyHaven/' + pid
        if assets.does_directory_exist(folder):
            shrubs += [unreal.load_asset(ap) for ap in assets.list_assets(folder, recursive=True, include_folder=False)
                       if isinstance(unreal.load_asset(ap), unreal.StaticMesh)][:2]
    sun_o, sun_d = (3.0, 5.0), (-0.498, 0.867)          # луч солнца в окна (план), чтобы деревья его не перекрыли

    def off_sun(x, z):
        vx, vz = x - sun_o[0], z - sun_o[1]
        along = vx * sun_d[0] + vz * sun_d[1]
        return along < 0 or abs(vx * sun_d[1] - vz * sun_d[0]) > 6 or along > 45

    dimmed = {}

    def no_nanite(mesh):
        """Трассировщик пути берёт у Nanite-меша упрощённую копию — у деревьев в ней почти нет листьев."""
        ns = mesh.get_editor_property('nanite_settings')
        if ns.get_editor_property('enabled'):
            ns.set_editor_property('enabled', False)
            mesh.set_editor_property('nanite_settings', ns)
            assets.save_asset(mesh.get_path_name())
            say('Nanite выключен: ' + mesh.get_name())

    for mesh in trees + shrubs:
        no_nanite(mesh)

    def dim_foliage(actor):
        """Листва за окном в контровом солнце светится насквозь и выгорает в белое — в этом уровне делаем её темнее
        (свой экземпляр материала на актёре; общие материалы и сцена ЖК не меняются)."""
        comp = actor.static_mesh_component
        for i in range(comp.get_num_materials()):
            src = comp.get_material(i)
            if not src or 'Foliage' not in src.get_name():
                continue
            if src.get_name() not in dimmed:
                dimmed[src.get_name()] = mi(src.get_name() + '_InteriorView', src, None, None,
                                            {'Tint': unreal.LinearColor(0.6, 0.72, 0.5, 1)})
            comp.set_material(i, dimmed[src.get_name()])

    n = 0
    for gx, gz, cnt, spread in ((-12, 22, 4, 5), (4, 24, 5, 6), (17, 20, 4, 5), (-3, 34, 5, 7), (12, 36, 4, 6),
                                (26, 30, 3, 5), (-22, 32, 4, 6), (6, 48, 5, 9), (-14, 50, 4, 8), (24, 50, 4, 8)):
        for _ in range(cnt):
            x, z = gx + rnd.uniform(-spread, spread), gz + rnd.uniform(-spread, spread)
            if not trees or not off_sun(x, z):
                continue
            big = rnd.random() < 0.3 or len(trees) == 1
            t = trees[0] if big else trees[1]
            a = actors_sub.spawn_actor_from_object(t, F.vec(x, -FLOOR_Z / 100.0, z), unreal.Rotator(roll=0, pitch=0, yaw=rnd.uniform(0, 360)))
            sc = rnd.uniform(0.6, 0.8) if big else rnd.uniform(1.8, 2.6)      # джакаранда 19.5 м → 12–16 м; густое малое 4.6 м → 8–12 м
            a.set_actor_scale3d(unreal.Vector(sc, sc, sc))
            a.set_actor_label('Tree_%d' % n)
            dim_foliage(a)
            n += 1
    n_sh = (110 if V7 else 40) if shrubs else 0
    for i in range(n_sh):                    # кусты под кронами (v7 — гуще, чтобы за балконом не было голой земли)
        x, z = rnd.uniform(-25, 30), rnd.uniform(12 if V7 else 14, 45)
        a = actors_sub.spawn_actor_from_object(shrubs[i % len(shrubs)], F.vec(x, -FLOOR_Z / 100.0, z),
                                               unreal.Rotator(roll=0, pitch=0, yaw=rnd.uniform(0, 360)))
        sc = rnd.uniform(1.0, 1.8)
        a.set_actor_scale3d(unreal.Vector(sc, sc, sc))
        a.set_actor_label('Shrub_%d' % i)
        dim_foliage(a)
    say('деревьев: %d, кустов: %d' % (n, n_sh))
    for i, (name, x, z, f) in enumerate((('SM_CityBlockA', -10, 140, (0, -1)), ('SM_CityBlockB', 48, 175, (-0.3, -0.95)),
                                         ('SM_CityBlockC', -62, 190, (0.3, -0.95)), ('SM_CityBlockA', 85, 150, (-0.6, -0.8)),
                                         ('SM_CityBlockB', -100, 150, (0.55, -0.83)), ('SM_CityBlockC', 20, 230, (0, -1)))):
        put(gen.get(name.replace('SM_CityBlock', 'V7_City')) or gen[name], F, x, z, y=-FLOOR_Z / 100.0, face=f, label='City_%d' % i)

    # --- небо и солнце: низкое утреннее солнце светит в окна, длинные тени по полу
    # KALIT_LIGHT=y3d (v8) — свет как в сцене Y-3D: нейтральное солнце 5800 K без атмосферы, небо — HDR в SkyLight
    # (облака и голубизна из снимка неба, янтарного сдвига атмосферы нет), баланс белого ~6300 задаёт рендер (KALIT_WB)
    y3d_light = os.environ.get('KALIT_LIGHT') == 'y3d'
    sun = light(unreal.DirectionalLight, 'Sun', F.vec(3, 6, 3), unreal.Rotator(roll=0, pitch=float(os.environ.get('KALIT_SUN_PITCH', -27 if V7 else -21)), yaw=F.look((0, 0), (0.5, -0.87))),
                intensity=float(os.environ.get('KALIT_SUN', 10.0)), light_source_angle=0.8 if V7 else 0.55, use_temperature=True,
                temperature=float(os.environ.get('KALIT_SUN_T', 5800 if y3d_light else 7800 if V7 else 6300)))       # атмосфера сама желтит низкое солнце — компенсируем
    sun.light_component.set_editor_property('atmosphere_sun_light', not y3d_light)
    cube = sky_hdr() if y3d_light else None
    if not cube:
        if y3d_light:
            say('ОШИБКА: нет неба HDR (SourceTextures/interior/T_Kalit_Sky.hdr) — свет Y-3D не собрать')
        actors_sub.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0)).set_actor_label('SkyAtmosphere')
    sky = actors_sub.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 200))
    sky.set_actor_label('SkyLight')
    sky.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    if cube:
        lc = sky.light_component
        lc.set_editor_property('real_time_capture', False)
        lc.set_editor_property('source_type', unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP)
        lc.set_editor_property('cubemap', cube)
        lc.set_editor_property('source_cubemap_angle', float(os.environ.get('KALIT_SKY_ANGLE', 0.0)))
        lc.set_editor_property('cubemap_resolution', 2048)     # трассировщик показывает небо в окне из этой кубемапы: 128 — мутное пятно
        lc.set_editor_property('lower_hemisphere_is_black', False)
        sky.light_component.set_intensity(float(os.environ.get('KALIT_SKY', 2.0)))
        say('небо: HDR %s, SkyLight %.2f, солнце %.0f K' % (cube.get_name(), lc.intensity, sun.light_component.get_editor_property('temperature')))
    else:
        sky.light_component.set_editor_property('real_time_capture', True)
        sky.light_component.set_intensity(float(os.environ.get('KALIT_SKY', 2.2 if V7 else 1.0)))     # голубая заливка от неба в тенях
        actors_sub.spawn_actor_from_class(unreal.VolumetricCloud, unreal.Vector(0, 0, 0)).set_actor_label('Clouds')
    fog = actors_sub.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, 0))
    fog.set_actor_label('Fog')
    fog.component.set_editor_property('fog_density', 0.012)

    pp = actors_sub.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0))
    pp.set_actor_label('PostProcess')
    pp.set_editor_property('unbound', True)
    s = pp.settings
    expo = float(os.environ.get('KALIT_EXPOSURE', '0.5'))
    for prop, val in (('auto_exposure_method', unreal.AutoExposureMethod.AEM_MANUAL),
                      ('auto_exposure_apply_physical_camera_exposure', False),
                      ('auto_exposure_bias', expo),
                      ('bloom_intensity', 0.12),
                      ('vignette_intensity', 0.15),
                      ('motion_blur_amount', 0.0),
                      ('path_tracing_max_bounces', 12),
                      ('path_tracing_samples_per_pixel', 512),
                      ('path_tracing_enable_denoiser', True)):
        try:
            s.set_editor_property('override_' + prop, True)
            s.set_editor_property(prop, val)
        except Exception as e:
            say('пост-обработка %s: %s' % (prop, e))
    pp.set_editor_property('settings', s)

    # --- кино-камеры: высота 1.3 м, 22 мм на полном кадре, вертикали ровные (pitch 0)
    cams = (('CAM_01_Living', (5.7, 0.4), (2.2, 4.8)),
            ('CAM_02_Kitchen', (0.35, 2.9), (4.8, 0.3)),
            ('CAM_03_Window', (3.0, 0.8), (3.0, 5.0)))
    # v7: имя: (высота, цель по высоте — None = ровные вертикали, фокусное, диафрагма, фокус на точку (x, y, z), вертикальный 4:5)
    shot = {}
    if V7:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cameras_v7.json'), encoding='utf-8') as fp:
            shot = {k: v for k, v in _json.load(fp).items() if not k.startswith('_')}
        cams = [(k, v['from'], v['to']) for k, v in shot.items()]
    if os.environ.get('KALIT_V9') == '1':          # v9: вся квартира, комната — KALIT_V9_ROOM, камеры — cameras_v9.json
        import sys as _sys
        _sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import importlib
        import kalit_v9
        importlib.reload(kalit_v9)
        kalit_v9.run(globals(), F, mats, gen, living_actors)
        shot = kalit_v9.cameras(F)
        cams = [(k, v['from'], v['to']) for k, v in shot.items()]
    for label, p, t in cams:
        sh = shot.get(label, {})
        hgt = sh.get('height', 1.3)
        dist = math.hypot(t[0] - p[0], t[1] - p[1])
        pitch = math.degrees(math.atan2(sh['to_height'] - hgt, dist)) if sh.get('to_height') is not None else 0.0
        c = actors_sub.spawn_actor_from_class(unreal.CineCameraActor, F.vec(p[0], hgt, p[1]),
                                              unreal.Rotator(roll=0, pitch=pitch, yaw=F.look(p, t)))
        c.set_actor_label(label)
        c.tags = [unreal.Name('kalit_cam')] + ([unreal.Name('kalit_45')] if sh.get('portrait') else [])
        cc = c.get_cine_camera_component()
        fb = cc.get_editor_property('filmback')
        fb.set_editor_property('sensor_width', 24.0 if sh.get('portrait') else 36.0)
        fb.set_editor_property('sensor_height', 30.0 if sh.get('portrait') else 20.25)
        cc.set_editor_property('filmback', fb)
        cc.set_editor_property('current_focal_length', float(sh.get('lens', 20.0)))
        cc.set_editor_property('current_aperture', float(sh.get('f', 8.0)))
        fs = cc.get_editor_property('focus_settings')
        fs.set_editor_property('focus_method', unreal.CameraFocusMethod.MANUAL)
        fs.set_editor_property('manual_focus_distance', 100.0 * math.dist((p[0], hgt, p[1]), sh['focus']) if sh.get('focus') else 300.0)
        cc.set_editor_property('focus_settings', fs)
    level_sub.save_current_level()
    say('уровень сохранён: ' + LEVEL)


try:
    build()
except Exception:
    say('ОШИБКА:\n' + traceback.format_exc())
report = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), 'kalit_interior_report.txt')
with open(report, 'w', encoding='utf-8') as fp:
    fp.write('\n'.join(log))
if AUTO:
    unreal.SystemLibrary.quit_editor()
