# Kalit: тест реализма — сцена Y-3D «Modern Living Room» (Fab, Standard License) в отдельном проекте KalitFabY3D.
# Запуск (y3d_run.ps1 -Stage build): UnrealEditor-Cmd KalitFabY3D.uproject -ExecutePythonScript=y3d_build.py -nullrhi
#   1) новый уровень /Game/Fab_Y3D/L_Y3D, импорт GLB сценой (меши на своих местах, камеры, солнце) в /Game/Fab_Y3D/Assets;
#   2) правки: стекло вместо розовых заглушек экспортёра, HDRI-купол без теней, Nanite выкл., солнце, небо, пост-обработка;
#   3) свои кино-камеры Y3D_CAM_1..5 точно по камерам из GLB (тег kalit_cam — их берёт kalit_render.py).
# Повторный запуск не импортирует заново: только заново применяет правки (Y3D_REIMPORT=1 — импорт с нуля).
import json
import math
import os
import struct
import traceback
import unreal

GLB = r'C:\Users\USER\Desktop\IT и программирование\Стартапы\buildings\assets-inbox\fab\y3d_modern_living_room\modernlivingroom.glb'
LEVEL = '/Game/Fab_Y3D/L_Y3D'
DEST = '/Game/Fab_Y3D/Assets'
FIX = '/Game/Fab_Y3D/Fix'
assets = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
actors_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
level_sub = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
log = []

# заглушки экспортёра UE (цвет и свечение 1,0,1): стекло духовки, стеклянные перегородки, стекло в стене
SMOKED = ('M_Kitchen_Surface_86',)
CLEAR = ('M_Generic_145_SM_Wall_01_Part_54', 'M_Partition_Surface_07_SM_Partition_02', 'M_Partition_Surface_14_SM_Partition_02',
         'M_Partition_Surface_16_SM_Partition_02', 'M_Window_Surface_57')


def say(m):
    log.append(str(m))
    unreal.log('[Y3D] %s' % m)


def gltf_json():
    with open(GLB, 'rb') as f:
        f.read(12)
        n, _ = struct.unpack('<II', f.read(8))
        return json.loads(f.read(n))


def qrot(q, v):
    x, y, z, w = q
    vx, vy, vz = v
    tx, ty, tz = 2 * (y * vz - z * vy), 2 * (z * vx - x * vz), 2 * (x * vy - y * vx)
    return (vx + w * tx + (y * tz - z * ty), vy + w * ty + (z * tx - x * tz), vz + w * tz + (x * ty - y * tx))


def gl2ue(v, k=1.0):          # glTF (x, y, z) м → UE (x, z, y) см
    return (v[0] * k, v[2] * k, v[1] * k)


def gltf_cameras():
    """Камеры из GLB: узел CineCameraActorN (поворот актёра) → дочерний CameraComponent (поправка оси) → камера."""
    j = gltf_json()
    nodes = j['nodes']
    par = {c: i for i, n in enumerate(nodes) for c in n.get('children', [])}
    out = []
    for i, n in enumerate(nodes):
        if 'camera' not in n:
            continue
        a = nodes[par[par[i]]] if par.get(i) in par else nodes[par[i]]
        t = a.get('translation', [0, 0, 0])
        q = a.get('rotation', [0, 0, 0, 1])
        f = gl2ue(qrot(q, (1, 0, 0)))
        u = gl2ue(qrot(q, (0, 1, 0)))
        yaw = math.degrees(math.atan2(f[1], f[0]))
        pitch = math.degrees(math.asin(max(-1.0, min(1.0, f[2]))))
        yfov = j['cameras'][n['camera']]['perspective']['yfov']
        out.append({'name': a.get('name'), 'loc': gl2ue(t, 100.0), 'yaw': yaw, 'pitch': pitch, 'up_z': u[2],
                    'focal': 10.125 / math.tan(yfov / 2.0)})
    return out


def E(mat, cls, x, y):
    return mel.create_material_expression(mat, cls, x, y)


def glass(name, color, opacity, transmit):
    path = FIX + '/' + name
    if assets.does_asset_exist(path):
        return unreal.load_asset(path)
    mat = tools.create_asset(name, FIX, unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_THIN_TRANSLUCENT)
    mat.set_editor_property('translucency_lighting_mode', unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    mat.set_editor_property('two_sided', True)
    c = E(mat, unreal.MaterialExpressionConstant3Vector, -500, -100)
    c.set_editor_property('constant', unreal.LinearColor(color[0], color[1], color[2], 1))
    mel.connect_material_property(c, '', unreal.MaterialProperty.MP_BASE_COLOR)
    o = E(mat, unreal.MaterialExpressionConstant, -500, 50)
    o.set_editor_property('r', opacity)
    mel.connect_material_property(o, '', unreal.MaterialProperty.MP_OPACITY)
    r = E(mat, unreal.MaterialExpressionConstant, -500, 150)
    r.set_editor_property('r', 0.02)
    mel.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
    try:
        out = E(mat, unreal.MaterialExpressionThinTranslucentMaterialOutput, -100, 250)
        tr = E(mat, unreal.MaterialExpressionConstant3Vector, -500, 250)
        tr.set_editor_property('constant', unreal.LinearColor(transmit[0], transmit[1], transmit[2], 1))
        mel.connect_material_expressions(tr, '', out, '')
    except Exception as e:
        say('thin translucent output: %s' % e)
    mel.recompile_material(mat)
    assets.save_asset(path)
    return mat


def open_level():
    fresh = os.environ.get('Y3D_REIMPORT') == '1' or not assets.does_asset_exist(LEVEL)
    if fresh:
        if assets.does_directory_exist('/Game/Fab_Y3D'):
            assets.delete_directory('/Game/Fab_Y3D')
        if not level_sub.new_level(LEVEL):
            raise RuntimeError('не удалось создать ' + LEVEL)
    elif not level_sub.load_level(LEVEL):
        raise RuntimeError('не удалось открыть ' + LEVEL)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if not world.get_path_name().startswith(LEVEL):
        raise RuntimeError('открыт не тот уровень: ' + world.get_path_name())
    return fresh


def import_scene():
    mgr = unreal.InterchangeManager.get_interchange_manager_scripted()
    src = unreal.InterchangeManager.create_source_data(GLB)
    prm = unreal.ImportAssetParameters()
    prm.is_automated = True
    prm.replace_existing = True
    ok = mgr.import_scene(DEST, src, prm)
    say('импорт сцены: %s' % ok)
    if not ok:
        raise RuntimeError('ImportScene вернул False')


def mat_name(m):
    return m.get_name() if m else ''


def fix_meshes():
    """Nanite выкл. (трассировщику нужна точная геометрия), счёт мешей и треугольников."""
    n = tri = nan = 0
    for ap in assets.list_assets(DEST, recursive=True, include_folder=False):
        a = unreal.load_asset(ap)
        if not isinstance(a, unreal.StaticMesh):
            continue
        n += 1
        try:
            tri += unreal.EditorStaticMeshLibrary.get_number_triangles(a, 0) if hasattr(unreal, 'EditorStaticMeshLibrary') else 0
        except Exception:
            pass
        try:
            ns = a.get_editor_property('nanite_settings')
            if ns.get_editor_property('enabled'):
                ns.set_editor_property('enabled', False)
                a.set_editor_property('nanite_settings', ns)
                assets.save_asset(a.get_path_name())
                nan += 1
        except Exception as e:
            say('nanite %s: %s' % (a.get_name(), e))
    say('мешей: %d, треугольников LOD0: %d, Nanite выключен у %d' % (n, tri, nan))


def fix_components(acts):
    smoked = glass('M_Y3D_OvenGlass', (0.02, 0.02, 0.02), 0.85, (0.06, 0.06, 0.06))
    clear = glass('M_Y3D_ClearGlass', (0.9, 0.95, 0.93), 0.12, (0.92, 0.96, 0.95))
    seen = {}
    n_dome = n_glass = 0
    for a in acts:
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            for i in range(c.get_num_materials()):
                nm = mat_name(c.get_material(i))
                seen[nm] = seen.get(nm, 0) + 1
                if nm.startswith('HDRI_'):            # купол HDRI из GLB запёкся почти чёрным — прячем, небо даёт SkyLight с HDR
                    c.set_editor_property('cast_shadow', False)
                    c.set_visibility(False)
                    c.set_hidden_in_game(True)
                    n_dome += 1
                elif any(nm.startswith(s) for s in SMOKED):
                    c.set_material(i, smoked)
                    n_glass += 1
                elif any(nm.startswith(s) for s in CLEAR):
                    c.set_material(i, clear)
                    n_glass += 1
    say('HDRI-купол без теней: %d, стекло вместо заглушек: %d, материалов в сцене: %d' % (n_dome, n_glass, len(seen)))
    bad = [k for k in seen if 'WorldGridMaterial' in k or k == '' or 'DefaultMaterial' in k]
    if bad:
        say('ВНИМАНИЕ: материалы по умолчанию: %s' % bad)


def sky_cubemap():
    """Небо: Poly Haven kloofendal_48d_partly_cloudy_puresky (CC0), диск солнца срезан — солнце даёт DirectionalLight."""
    path = '/Game/Fab_Y3D/Sky/T_Y3D_Sky'
    src = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), 'SourceTextures', 'T_Y3D_Sky.hdr')
    if not assets.does_asset_exist(path) and os.path.exists(src):
        t = unreal.AssetImportTask()
        t.filename = src
        t.destination_path = '/Game/Fab_Y3D/Sky'
        t.automated = True
        t.replace_existing = True
        t.save = True
        tools.import_asset_tasks([t])
    a = unreal.load_asset(path) if assets.does_asset_exist(path) else None
    say('небо HDR: %s' % (a.get_class().get_name() if a else 'НЕТ'))
    return a if isinstance(a, unreal.TextureCube) else None


def env_lights(acts):
    suns = [a for a in acts if isinstance(a, unreal.DirectionalLight)]
    say('солнц из GLB: %d' % len(suns))
    if not suns:
        s = actors_sub.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 500), unreal.Rotator(roll=0, pitch=-35, yaw=-60))
        suns = [s]
    for i, s in enumerate(suns):
        s.set_actor_label('Sun' if i == 0 else 'Sun_%d' % i)
        lc = s.light_component
        lc.set_mobility(unreal.ComponentMobility.MOVABLE)
        lc.set_intensity(float(os.environ.get('Y3D_SUN', 10.0)) if i == 0 else 0.0)
        lc.set_editor_property('light_source_angle', 0.6)
        lc.set_editor_property('use_temperature', True)
        lc.set_editor_property('temperature', float(os.environ.get('Y3D_SUN_T', 5800)))
        lc.set_editor_property('atmosphere_sun_light', True)
        r = s.get_actor_rotation()
        say('солнце %s: pitch %.1f yaw %.1f' % (s.get_actor_label(), r.pitch, r.yaw))
    for a in list(actors_sub.get_all_level_actors()):          # небо — только HDR в SkyLight, атмосфера не нужна
        if isinstance(a, unreal.SkyAtmosphere):
            actors_sub.destroy_actor(a)
    for i, s in enumerate(suns):
        s.light_component.set_editor_property('atmosphere_sun_light', False)
    for cls, label in ((unreal.SkyLight, 'SkyLight'), (unreal.PostProcessVolume, 'PostProcess')):
        if not any(isinstance(a, cls) for a in actors_sub.get_all_level_actors()):
            a = actors_sub.spawn_actor_from_class(cls, unreal.Vector(0, 0, 300))
            a.set_actor_label(label)
    cube = sky_cubemap()
    for a in actors_sub.get_all_level_actors():
        if isinstance(a, unreal.SkyLight):
            lc = a.light_component
            lc.set_mobility(unreal.ComponentMobility.MOVABLE)
            lc.set_editor_property('real_time_capture', False)
            if cube:
                lc.set_editor_property('source_type', unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP)
                lc.set_editor_property('cubemap', cube)
                lc.set_editor_property('source_cubemap_angle', float(os.environ.get('Y3D_SKY_ANGLE', 0.0)))
                lc.set_editor_property('cubemap_resolution', 2048)     # трассировщик показывает небо в окне из этой кубемапы: 128 — мутное пятно
            lc.set_editor_property('lower_hemisphere_is_black', False)
            lc.set_intensity(float(os.environ.get('Y3D_SKY', 1.0)))
            say('SkyLight: %s, яркость %.2f' % (cube.get_name() if cube else 'захват сцены', lc.intensity))
        if isinstance(a, unreal.PostProcessVolume):
            a.set_editor_property('unbound', True)
            s = a.settings
            for prop, val in (('auto_exposure_method', unreal.AutoExposureMethod.AEM_MANUAL),
                              ('auto_exposure_apply_physical_camera_exposure', False),
                              ('auto_exposure_bias', float(os.environ.get('Y3D_EXPO', 0.5))),
                              ('bloom_intensity', 0.12), ('vignette_intensity', 0.15), ('motion_blur_amount', 0.0),
                              ('path_tracing_max_bounces', 12), ('path_tracing_samples_per_pixel', 512),
                              ('path_tracing_enable_denoiser', True)):
                try:
                    s.set_editor_property('override_' + prop, True)
                    s.set_editor_property(prop, val)
                except Exception as e:
                    say('пост-обработка %s: %s' % (prop, e))
            a.set_editor_property('settings', s)


def cameras(acts):
    imported = [a for a in acts if isinstance(a, unreal.CameraActor) and not a.get_actor_label().startswith('Y3D_CAM_')]
    for a in acts:
        if a.get_actor_label().startswith('Y3D_CAM_'):
            actors_sub.destroy_actor(a)
    for a in imported:
        cc = a.get_component_by_class(unreal.CameraComponent)
        r = cc.get_world_rotation() if cc else a.get_actor_rotation()
        l = cc.get_world_location() if cc else a.get_actor_location()
        say('камера из GLB %s: %.0f %.0f %.0f, pitch %.1f yaw %.1f roll %.1f' % (a.get_actor_label(), l.x, l.y, l.z, r.pitch, r.yaw, r.roll))
    for k, c in enumerate(gltf_cameras(), 1):
        loc = unreal.Vector(*c['loc'])
        cam = actors_sub.spawn_actor_from_class(unreal.CineCameraActor, loc, unreal.Rotator(roll=0, pitch=c['pitch'], yaw=c['yaw']))
        cam.set_actor_label('Y3D_CAM_%d' % k)
        cam.tags = [unreal.Name('kalit_cam')]
        cc = cam.get_cine_camera_component()
        fb = cc.get_editor_property('filmback')
        fb.set_editor_property('sensor_width', 36.0)
        fb.set_editor_property('sensor_height', 20.25)
        cc.set_editor_property('filmback', fb)
        cc.set_editor_property('current_focal_length', c['focal'])
        cc.set_editor_property('current_aperture', 22.0)
        fs = cc.get_editor_property('focus_settings')
        fs.set_editor_property('focus_method', unreal.CameraFocusMethod.MANUAL)
        fs.set_editor_property('manual_focus_distance', 300.0)
        cc.set_editor_property('focus_settings', fs)
        # ближайший импортированный — для сверки направления
        near = min(imported, key=lambda a: (a.get_actor_location() - loc).length(), default=None)
        d = ''
        if near:
            ic = near.get_component_by_class(unreal.CameraComponent)
            ir = ic.get_world_rotation() if ic else near.get_actor_rotation()
            d = ' | импорт %s: смещение %.0f см, yaw %.1f pitch %.1f' % (near.get_actor_label(), (near.get_actor_location() - loc).length(), ir.yaw, ir.pitch)
        say('Y3D_CAM_%d (%s): %.0f %.0f %.0f, yaw %.1f pitch %.1f, %.1f мм, верх %.2f%s'
            % (k, c['name'], loc.x, loc.y, loc.z, c['yaw'], c['pitch'], c['focal'], c['up_z'], d))


def build():
    fresh = open_level()
    if fresh:
        import_scene()
    acts = list(actors_sub.get_all_level_actors())
    kinds = {}
    for a in acts:
        kinds[a.get_class().get_name()] = kinds.get(a.get_class().get_name(), 0) + 1
    say('актёров: %d %s' % (len(acts), sorted(kinds.items(), key=lambda kv: -kv[1])[:10]))
    fix_meshes()
    fix_components(acts)
    env_lights(acts)
    cameras(acts)
    level_sub.save_current_level()
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    say('уровень сохранён: ' + LEVEL)


try:
    build()
except Exception:
    say('ОШИБКА:\n' + traceback.format_exc())
with open(os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), 'y3d_report.txt'), 'w', encoding='utf-8') as fp:
    fp.write('\n'.join(log))
unreal.SystemLibrary.quit_editor()
