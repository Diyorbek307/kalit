# Kalit: собирает сцену ЖК в Unreal Engine 5.8 из моделей и project.json.
# Запуск: в редакторе Unreal → Tools → Execute Python Script… → этот файл
# или из командной строки: UnrealEditor.exe KalitShowroom.uproject -ExecutePythonScript="…\kalit_scene.py"
#
# Что делает:
#   1) создаёт (или открывает) уровень /Game/Kalit/Kalit;
#   2) импортирует три модели блоков и ставит их как на сайте (x, z из project.json), подгоняет этажность;
#   3) создаёт невидимые «коробки» квартир с тегами-ID (A-3-2 …) — их красит и по ним ловит клики мост (kalit_bridge.py);
#   4) добавляет небо, солнце, облака, туман, землю, пост-обработку, камеру и актёр-мост BP_KalitBridge;
#   5) сохраняет всё.
# Повторный запуск безопасен: что уже есть в уровне — не трогает.

import json
import os
import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                                    # папка проекта buildings
PROJECT = os.path.join(ROOT, 'projects', 'demo', 'project.json')
LEVEL = '/Game/Kalit/Kalit'
CM = 100.0          # 1 метр = 100 см
TOP_TRIM = 0.06     # доля высоты модели над последним этажом (крыша, техэтаж)
# Если квартиры легли шире дома (у модели подиум/участок) — сузь здесь (0.5 = в два раза)
FOOTPRINT_SHRINK = {'A': 1.0, 'B': 1.0, 'C': 0.55}
AUTO = bool(os.environ.get('KALIT_AUTO'))                        # запуск без окон (из командной строки)

actors_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
level_sub = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
assets = unreal.EditorAssetLibrary
log = []


def say(msg):
    log.append(msg)
    unreal.log('[Kalit] ' + msg)


def model_path(tower_id):
    name = 'block-%s.glb' % tower_id.lower()
    local = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), 'SourceModels', name)
    return local if os.path.exists(local) else os.path.join(ROOT, 'models-src', name)


def all_actors():
    return list(actors_sub.get_all_level_actors())


def find_by_label(label):
    for a in all_actors():
        if a.get_actor_label() == label:
            return a
    return None


def find_by_tag(tag):
    for a in all_actors():
        if a.actor_has_tag(tag):
            return a
    return None


# ---------- уровень ----------
def open_level():
    if assets.does_asset_exist(LEVEL):
        level_sub.load_level(LEVEL)
        say('уровень Kalit открыт')
    else:
        level_sub.new_level(LEVEL)
        say('создан уровень Kalit')


# ---------- материалы ----------
def status_material():
    path = '/Game/Kalit/M_KalitStatus'
    if assets.does_asset_exist(path):
        return unreal.load_asset(path)
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    mat = tools.create_asset('M_KalitStatus', '/Game/Kalit', unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
    mel = unreal.MaterialEditingLibrary
    color = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -400, 0)
    color.set_editor_property('parameter_name', 'Color')
    color.set_editor_property('default_value', unreal.LinearColor(0.18, 0.75, 0.44, 1.0))
    opacity = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -400, 200)
    opacity.set_editor_property('parameter_name', 'Opacity')
    opacity.set_editor_property('default_value', 0.0)   # по умолчанию невидимо — красит мост
    mel.connect_material_property(color, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.connect_material_property(opacity, '', unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(mat)
    assets.save_asset(path)
    say('создан материал M_KalitStatus')
    return mat


def ground_material():
    path = '/Game/Kalit/M_KalitGround'
    if assets.does_asset_exist(path):
        return unreal.load_asset(path)
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    mat = tools.create_asset('M_KalitGround', '/Game/Kalit', unreal.Material, unreal.MaterialFactoryNew())
    mel = unreal.MaterialEditingLibrary
    col = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -400, 0)
    col.set_editor_property('constant', unreal.LinearColor(0.11, 0.13, 0.09, 1.0))
    rough = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -400, 200)
    rough.set_editor_property('r', 0.92)
    mel.connect_material_property(col, '', unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(rough, '', unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(mat)
    assets.save_asset(path)
    return mat


def _expr(mat, cls, x, y):
    return unreal.MaterialEditingLibrary.create_material_expression(mat, cls, x, y)


def glass_material():
    """Фасадное стекло: непрозрачное, почти зеркальное — отражает небо и соседние дома (как в архвизе)."""
    path = '/Game/Kalit/M_KalitGlass'
    if assets.does_asset_exist(path):
        return unreal.load_asset(path)
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    mat = tools.create_asset('M_KalitGlass', '/Game/Kalit', unreal.Material, unreal.MaterialFactoryNew())
    mel = unreal.MaterialEditingLibrary
    col = _expr(mat, unreal.MaterialExpressionVectorParameter, -400, 0)
    col.set_editor_property('parameter_name', 'Tint')
    col.set_editor_property('default_value', unreal.LinearColor(0.035, 0.05, 0.06, 1.0))
    met = _expr(mat, unreal.MaterialExpressionScalarParameter, -400, 150)
    met.set_editor_property('parameter_name', 'Metallic')
    met.set_editor_property('default_value', 0.65)
    rough = _expr(mat, unreal.MaterialExpressionScalarParameter, -400, 250)
    rough.set_editor_property('parameter_name', 'Roughness')
    rough.set_editor_property('default_value', 0.03)
    mel.connect_material_property(col, '', unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(met, '', unreal.MaterialProperty.MP_METALLIC)
    mel.connect_material_property(rough, '', unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(mat)
    assets.save_asset(path)
    say('создан материал стекла M_KalitGlass')
    return mat


def import_texture(fname, normal=False, srgb=True):
    name = 'T_' + os.path.splitext(fname)[0]
    path = '/Game/Kalit/Tex/' + name
    if assets.does_asset_exist(path):
        return unreal.load_asset(path)
    src = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), 'SourceTextures', fname)
    task = unreal.AssetImportTask()
    task.set_editor_property('filename', src)
    task.set_editor_property('destination_path', '/Game/Kalit/Tex')
    task.set_editor_property('destination_name', name)
    task.set_editor_property('automated', True)
    task.set_editor_property('replace_existing', True)
    task.set_editor_property('save', False)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    tex = unreal.load_asset(path)
    if tex:
        if normal:
            tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP)
            tex.set_editor_property('flip_green_channel', True)     # у Poly Haven нормали в формате OpenGL
            tex.set_editor_property('srgb', False)
        elif not srgb:
            tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_MASKS)
            tex.set_editor_property('srgb', False)
        assets.save_asset(path)
    return tex


def surface_master():
    """Мастер-материал покрытия: фото-текстуры Poly Haven (цвет, нормаль, шероховатость) + плотность повтора."""
    path = '/Game/Kalit/M_KalitSurface'
    if assets.does_asset_exist(path):
        return unreal.load_asset(path)
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    mat = tools.create_asset('M_KalitSurface', '/Game/Kalit', unreal.Material, unreal.MaterialFactoryNew())
    mel = unreal.MaterialEditingLibrary
    # UV по мировым координатам: плитка одного размера на любых участках, без растяжения
    wp = _expr(mat, unreal.MaterialExpressionWorldPosition, -1300, 0)
    xy = _expr(mat, unreal.MaterialExpressionComponentMask, -1100, 0)
    xy.set_editor_property('r', True)
    xy.set_editor_property('g', True)
    mel.connect_material_expressions(wp, '', xy, '')
    til = _expr(mat, unreal.MaterialExpressionScalarParameter, -1100, 150)
    til.set_editor_property('parameter_name', 'TileSize')
    til.set_editor_property('default_value', 400.0)
    mul = _expr(mat, unreal.MaterialExpressionDivide, -900, 50)
    mel.connect_material_expressions(xy, '', mul, 'A')
    mel.connect_material_expressions(til, '', mul, 'B')
    samplers = {}
    # у параметра-текстуры обязательно должна быть текстура по умолчанию того же типа — иначе материал не скомпилируется
    defaults = {
        'Diffuse': import_texture('leafy_grass_diff_1k.jpg'),
        'Normal': import_texture('leafy_grass_nor_gl_1k.jpg', normal=True),
        'Rough': import_texture('leafy_grass_rough_1k.jpg', srgb=False),
    }
    for i, (pname, stype) in enumerate((('Diffuse', unreal.MaterialSamplerType.SAMPLERTYPE_COLOR),
                                        ('Normal', unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL),
                                        ('Rough', unreal.MaterialSamplerType.SAMPLERTYPE_MASKS))):
        s = _expr(mat, unreal.MaterialExpressionTextureSampleParameter2D, -650, -200 + i * 260)
        s.set_editor_property('parameter_name', pname)
        s.set_editor_property('texture', defaults[pname])
        s.set_editor_property('sampler_type', stype)
        mel.connect_material_expressions(mul, '', s, 'UVs')
        samplers[pname] = s
    tint = _expr(mat, unreal.MaterialExpressionVectorParameter, -650, -420)
    tint.set_editor_property('parameter_name', 'Tint')
    tint.set_editor_property('default_value', unreal.LinearColor(1, 1, 1, 1))
    cm = _expr(mat, unreal.MaterialExpressionMultiply, -300, -250)
    mel.connect_material_expressions(samplers['Diffuse'], 'RGB', cm, 'A')
    mel.connect_material_expressions(tint, '', cm, 'B')
    mel.connect_material_property(cm, '', unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(samplers['Normal'], 'RGB', unreal.MaterialProperty.MP_NORMAL)
    mel.connect_material_property(samplers['Rough'], 'R', unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(mat)
    assets.save_asset(path)
    return mat


def surface_instance(name, tex_prefix, tiling, tint=None):
    path = '/Game/Kalit/MI_' + name
    if assets.does_asset_exist(path):
        return unreal.load_asset(path)
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    mi = tools.create_asset('MI_' + name, '/Game/Kalit', unreal.MaterialInstanceConstant,
                            unreal.MaterialInstanceConstantFactoryNew())
    mel = unreal.MaterialEditingLibrary
    mel.set_material_instance_parent(mi, surface_master())
    mel.set_material_instance_texture_parameter_value(mi, 'Diffuse', import_texture(tex_prefix + '_diff_1k.jpg'))
    mel.set_material_instance_texture_parameter_value(mi, 'Normal', import_texture(tex_prefix + '_nor_gl_1k.jpg', normal=True))
    mel.set_material_instance_texture_parameter_value(mi, 'Rough', import_texture(tex_prefix + '_rough_1k.jpg', srgb=False))
    mel.set_material_instance_scalar_parameter_value(mi, 'TileSize', tiling)
    if tint:
        mel.set_material_instance_vector_parameter_value(mi, 'Tint', tint)
    mel.update_material_instance(mi)
    assets.save_asset(path)
    return mi


# Стекло в моделях Sketchfab (имена материалов, без регистра и знаков)
GLASS_KEYS = ('glassthinwall', 'solidglass', '01default', 'auto11', 'auto14', 'auto15', 'auto17', 'walldor', 'window', 'glass')


def _norm(s):
    return ''.join(ch for ch in s.lower() if ch.isalnum())


def fix_materials(root, glass):
    n = 0
    for a in subtree(root):
        for comp in a.get_components_by_class(unreal.StaticMeshComponent):
            for i in range(comp.get_num_materials()):
                m = comp.get_material(i)
                if m and any(k in _norm(m.get_name()) for k in GLASS_KEYS):
                    comp.set_material(i, glass)
                    n += 1
    return n


def surfaces():
    """Земля как на сайте: газон, плитка двора, улицы и парковка (метры сайта: x → X, z → Y)."""
    if find_by_label('Kalit_Grass'):
        return
    plane = unreal.load_asset('/Engine/BasicShapes/Plane.Plane')
    # размер одной плитки текстуры, см
    # текстура leafy_grass сама жёлто-бурая — подкрашиваем в зелень, как на сайте (0x8fc070)
    grass = surface_instance('Grass', 'leafy_grass', 350.0, unreal.LinearColor(0.27, 0.53, 0.16, 1))
    tile = surface_instance('Paving', 'patterned_paving_02', 250.0)
    asphalt = surface_instance('Asphalt', 'asphalt_02', 500.0)
    parts = [
        ('Kalit_Grass', grass, 4000, 4000, 0, 0, 0.0),
        ('Kalit_Yard', tile, 150, 62, -2, 2, 1.5),
        ('Kalit_Street', asphalt, 340, 14, 0, 44, 2.5),
        ('Kalit_SideStreet', asphalt, 14, 340, -82, 0, 2.0),
        ('Kalit_Parking', asphalt, 110, 7, -2, 33, 3.0),
    ]
    for label, mat, w, d, x, z, h in parts:
        a = actors_sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x * CM, z * CM, h))
        a.set_actor_label(label)
        a.set_folder_path('Kalit/Ground')
        a.static_mesh_component.set_static_mesh(plane)
        a.static_mesh_component.set_material(0, mat)
        a.set_actor_scale3d(unreal.Vector(w, d, 1))
    say('земля: газон, плитка двора, улицы, парковка (текстуры Poly Haven)')


# ---------- импорт модели блока ----------
def import_block(tower_id, glb):
    label = 'Kalit_Block_%s' % tower_id
    existing = find_by_label(label)
    if existing:
        say('блок %s: уже в сцене' % tower_id)
        return existing, False
    if not os.path.exists(glb):
        say('блок %s: нет файла %s' % (tower_id, glb))
        return None, False
    before = set(a.get_path_name() for a in all_actors())
    ok = False
    try:
        mgr = unreal.InterchangeManager.get_interchange_manager_scripted()
        source = unreal.InterchangeManager.create_source_data(glb)
        params = unreal.ImportAssetParameters()
        params.is_automated = True
        ok = mgr.import_scene('/Game/Kalit/Block%s' % tower_id, source, params)
    except Exception as e:
        say('блок %s: автоматический импорт не удался (%s)' % (tower_id, e))
    new = [a for a in all_actors() if a.get_path_name() not in before]
    if not ok or not new:
        say('блок %s: импорт не получился — перетащи %s в окно уровня, назови главный объект %s и запусти скрипт снова'
            % (tower_id, os.path.basename(glb), label))
        return None, False
    root = actors_sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0))
    root.set_actor_label(label)
    root.set_folder_path('Kalit/Blocks')
    root.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)
    for a in new:
        if a.get_attach_parent_actor() is None:
            a.attach_to_actor(root, '', unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD,
                              unreal.AttachmentRule.KEEP_WORLD, False)
    say('блок %s: импортирован (%d объектов)' % (tower_id, len(new)))
    return root, True


def subtree(root):
    out = []
    for c in root.get_attached_actors():
        out.append(c)
        out += subtree(c)
    return out


def mesh_parts(root):
    parts = []
    for a in subtree(root):
        comps = a.get_components_by_class(unreal.StaticMeshComponent)
        if any(c.static_mesh for c in comps):
            parts.append(a)
    return parts


def box_of(actors):
    """(min, max) по габаритам актёров."""
    lo = [1e18] * 3
    hi = [-1e18] * 3
    for a in actors:
        o, e = a.get_actor_bounds(False)
        for i, (c, x) in enumerate(((o.x, e.x), (o.y, e.y), (o.z, e.z))):
            lo[i] = min(lo[i], c - x)
            hi[i] = max(hi[i], c + x)
    return lo, hi


def building_box(parts, clean):
    """Габарит корпуса — по высоким частям; плоский участок у земли и провода убираем (как на сайте)."""
    lo, hi = box_of(parts)
    H = hi[2] - lo[2]
    tall = []
    for a in list(parts):
        alo, ahi = box_of([a])
        h = ahi[2] - alo[2]
        if clean and h < H * 0.04 and alo[2] < lo[2] + H * 0.05:
            actors_sub.destroy_actor(a)
            parts.remove(a)
            continue
        if h > H * 0.3:
            tall.append(a)
    return box_of(tall or parts)


# ---------- подгонка и расстановка ----------
def place_block(root, tw, fresh):
    parts = mesh_parts(root)
    if not parts:
        say('блок %s: в модели нет мешей' % tw['id'])
        return None
    if fresh:
        lo, hi = building_box(parts, True)
        k = tw['floors'] * FH * CM / ((hi[2] - lo[2]) * (1 - TOP_TRIM))
        root.set_actor_scale3d(root.get_actor_scale3d() * k)
        lo, hi = building_box(parts, False)
        cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
        delta = unreal.Vector(tw['x'] * CM - cx, tw['z'] * CM - cy, 50 - lo[2])
        root.set_actor_location(root.get_actor_location() + delta, False, False)
        lo, hi = building_box(parts, False)
        # провода и мусор далеко за пределами здания — убрать
        W, D = hi[0] - lo[0], hi[1] - lo[1]
        for a in list(parts):
            alo, ahi = box_of([a])
            if ahi[0] - alo[0] > W * 1.25 or ahi[1] - alo[1] > D * 1.25:
                actors_sub.destroy_actor(a)
                parts.remove(a)
    lo, hi = building_box(parts, False)
    say('блок %s: %.1f × %.1f × %.1f м' % (tw['id'], (hi[0] - lo[0]) / CM, (hi[1] - lo[1]) / CM, (hi[2] - lo[2]) / CM))
    return lo, hi


# ---------- квартиры ----------
def apartments_for(tw, lo, hi, mat, cube):
    xs = [s['x'] - s['w'] / 2 for s in tw['layout']] + [s['x'] + s['w'] / 2 for s in tw['layout']]
    zs = [s['z'] - s['d'] / 2 for s in tw['layout']] + [s['z'] + s['d'] / 2 for s in tw['layout']]
    W, D = max(xs) - min(xs), max(zs) - min(zs)
    shrink = FOOTPRINT_SHRINK.get(tw['id'], 1.0)
    sx = (hi[0] - lo[0]) * shrink / W
    sy = (hi[1] - lo[1]) * shrink / D
    fh = (hi[2] - lo[2]) * (1 - TOP_TRIM) / tw['floors']
    cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
    folder = 'Kalit/Apartments/%s' % tw['id']
    made = 0
    existing = set(a.get_actor_label() for a in all_actors())
    for f in range(1, tw['floors'] + 1):
        for i, s in enumerate(tw['layout']):
            apt_id = '%s-%d-%d' % (tw['id'], f, i + 1)
            label = 'APT_' + apt_id
            if label in existing:
                continue
            loc = unreal.Vector(cx + s['x'] * sx, cy + s['z'] * sy, lo[2] + (f - 0.5) * fh)
            a = actors_sub.spawn_actor_from_class(unreal.StaticMeshActor, loc)
            a.set_actor_label(label)
            a.set_folder_path(folder)
            a.tags = ['kalit_apt', apt_id]
            comp = a.static_mesh_component
            comp.set_mobility(unreal.ComponentMobility.MOVABLE)
            comp.set_static_mesh(cube)
            comp.set_material(0, mat)
            comp.set_cast_shadow(False)
            comp.set_collision_profile_name('OverlapAllDynamic')
            comp.set_collision_response_to_channel(unreal.CollisionChannel.ECC_VISIBILITY,
                                                   unreal.CollisionResponseType.ECR_BLOCK)
            a.set_actor_scale3d(unreal.Vector((s['w'] * sx + 40) / CM, (s['d'] * sy + 40) / CM, (fh - 5) / CM))
            made += 1
    say('блок %s: квартир создано %d' % (tw['id'], made))


# ---------- окружение ----------
def ensure(cls, label, loc=None, rot=None, tag=None):
    a = find_by_label(label)
    if a:
        return a
    a = actors_sub.spawn_actor_from_class(cls, loc or unreal.Vector(0, 0, 0), rot or unreal.Rotator(0, 0, 0))
    a.set_actor_label(label)
    a.set_folder_path('Kalit/Environment')
    if tag:
        a.tags = [tag]
    return a


def environment():
    sun = ensure(unreal.DirectionalLight, 'Kalit_Sun', rot=unreal.Rotator(roll=0, pitch=-40, yaw=150), tag='kalit_sun')
    try:
        lc = sun.light_component
        lc.set_mobility(unreal.ComponentMobility.MOVABLE)
        lc.set_editor_property('atmosphere_sun_light', True)
        lc.set_intensity(10.0)
    except Exception as e:
        say('солнце: %s' % e)
    ensure(unreal.SkyAtmosphere, 'Kalit_SkyAtmosphere')
    sky = ensure(unreal.SkyLight, 'Kalit_SkyLight')
    try:
        sky.light_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        sky.light_component.set_editor_property('real_time_capture', True)
    except Exception as e:
        say('небесный свет: %s' % e)
    ensure(unreal.VolumetricCloud, 'Kalit_Clouds')
    fog = ensure(unreal.ExponentialHeightFog, 'Kalit_Fog')
    for prop, val in (('fog_density', 0.006), ('fog_height_falloff', 0.15)):
        try:
            fog.component.set_editor_property(prop, val)
        except Exception:
            pass
    pp = ensure(unreal.PostProcessVolume, 'Kalit_PostProcess')
    pp.set_editor_property('unbound', True)
    s = pp.settings
    # «архвиз»-настройки: мягкий bloom, без смаза в движении, качество Lumen выше.
    # Цветокоррекцию (white_temp, color_*, film_*) через Python не трогаем — на 5.8 она давала чёрный кадр.
    for prop in ('white_temp', 'color_saturation', 'color_contrast', 'film_toe', 'scene_fringe_intensity'):
        try:
            s.set_editor_property('override_' + prop, False)
        except Exception:
            pass
    for prop, val in (
        ('bloom_intensity', 0.35),
        ('vignette_intensity', 0.22),
        ('auto_exposure_bias', 0.0),
        ('motion_blur_amount', 0.0),
        ('lumen_final_gather_quality', 2.0),
        ('lumen_reflection_quality', 2.0),
        ('lumen_scene_lighting_quality', 2.0),
        ('lumen_scene_detail', 2.0),
    ):
        try:
            s.set_editor_property('override_' + prop, True)
            s.set_editor_property(prop, val)
        except Exception as e:
            say('пост-обработка %s: %s' % (prop, e))
    pp.set_editor_property('settings', s)
    cam = ensure(unreal.CameraActor, 'Kalit_Camera', unreal.Vector(0, 16000, 3000),
                 unreal.Rotator(roll=0, pitch=-10, yaw=-90), tag='kalit_cam')
    try:
        cam.camera_component.set_editor_property('field_of_view', 45.0)
        cam.camera_component.set_editor_property('constrain_aspect_ratio', False)
    except Exception:
        pass
    say('окружение: солнце, небо, облака, туман, пост-обработка, земля, камера')


def bridge_actor():
    if find_by_tag('kalit_bridge'):
        return
    path = '/Game/Kalit/BP_KalitBridge'
    bp = unreal.load_asset(path) if assets.does_asset_exist(path) else None
    if bp is None:
        try:
            factory = unreal.BlueprintFactory()
            factory.set_editor_property('parent_class', unreal.Actor)
            bp = unreal.AssetToolsHelpers.get_asset_tools().create_asset('BP_KalitBridge', '/Game/Kalit',
                                                                         unreal.Blueprint, factory)
            sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
            handles = sds.k2_gather_subobject_data_for_blueprint(bp)
            params = unreal.AddNewSubobjectParams(parent_handle=handles[0],
                                                  new_class=unreal.PixelStreaming2Input,
                                                  blueprint_context=bp)
            sds.add_new_subobject(params)
            unreal.BlueprintEditorLibrary.compile_blueprint(bp)
            assets.save_asset(path)
            say('создан BP_KalitBridge с компонентом Pixel Streaming 2 Input')
        except Exception as e:
            say('BP_KalitBridge не создан: %s' % e)
            return
    a = actors_sub.spawn_actor_from_object(bp, unreal.Vector(0, 0, 200))
    a.set_actor_label('Kalit_Bridge')
    a.set_folder_path('Kalit')
    a.tags = ['kalit_bridge']
    say('мост к сайту поставлен в уровень')


# ---------- запуск ----------
with open(PROJECT, encoding='utf-8') as fp:
    cfg = json.load(fp)
FH = cfg.get('floorHeight', 3)
open_level()
mat = status_material()
cube = unreal.load_asset('/Engine/BasicShapes/Cube.Cube')
environment()
surfaces()
bridge_actor()
glass = glass_material()
for tw in cfg['towers']:
    root, fresh = import_block(tw['id'], model_path(tw['id']))
    if not root:
        continue
    placed = place_block(root, tw, fresh)
    if placed:
        say('блок %s: стекло заменено в %d местах' % (tw['id'], fix_materials(root, glass)))
        apartments_for(tw, placed[0], placed[1], mat, cube)

level_sub.save_current_level()
assets.save_directory('/Game/Kalit', only_if_is_dirty=False, recursive=True)
say('готово, уровень сохранён. Play (Alt+P) — и стрим пойдёт на сайт.')

report = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), 'kalit_scene_report.txt')
with open(report, 'w', encoding='utf-8') as fp:
    fp.write('\n'.join(log))
if AUTO:
    unreal.SystemLibrary.quit_editor()
else:
    unreal.EditorDialog.show_message('Kalit', '\n'.join(log), unreal.AppMsgType.OK)
