# Kalit: «линейка» моделей из библиотеки (Saved/kalit_library.json) — уровень /Game/Library/L_Lineup,
# модели рядами на светлом полу, подписи, по камере на ряд. Нужна, чтобы посмотреть модели в рендере
# (материалы, масштаб, куда смотрит «лицо») и выбрать лучшие для интерьера.
# Сборка: KALIT_AUTO=1 UnrealEditor-Cmd.exe <uproject> -ExecutePythonScript=<этот файл> -unattended -nosplash -nullrhi
# Рендер: KALIT_RENDER=1 KALIT_LEVEL=/Game/Library/L_Lineup KALIT_OUT=lineup UnrealEditor.exe <uproject>
# KALIT_LINEUP_FILTER=telegram — только модели, путь которых содержит это слово (по умолчанию telegram).
import json
import math
import os
import traceback
import unreal

LEVEL = '/Game/Library/L_Lineup'
PROJ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
LIB = os.path.join(PROJ, 'Saved', 'kalit_library.json')
FILTER = os.environ.get('KALIT_LINEUP_FILTER', 'telegram').lower()
PER_ROW = 5
assets = unreal.EditorAssetLibrary
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
level_sub = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
log = []


def say(m):
    log.append(str(m))
    unreal.log('[kalit-lineup] ' + str(m))


def open_level():
    if assets.does_asset_exist(LEVEL):
        if not level_sub.load_level(LEVEL):
            raise RuntimeError('не открыть ' + LEVEL)
    elif not level_sub.new_level(LEVEL):
        raise RuntimeError('не создать ' + LEVEL)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if not world.get_path_name().startswith(LEVEL):
        raise RuntimeError('открыт не тот уровень: ' + world.get_path_name())
    for a in actors.get_all_level_actors():
        if not isinstance(a, unreal.WorldSettings):
            actors.destroy_actor(a)


def build():
    with open(LIB, encoding='utf-8') as fp:
        lib = json.load(fp)
    items = sorted((k, v) for k, v in lib.items() if FILTER in v.get('source', '').lower())
    say('моделей в линейке: %d' % len(items))
    open_level()
    rows = [items[i:i + PER_ROW] for i in range(0, len(items), PER_ROW)]
    y0 = 0.0
    for r, row in enumerate(rows):
        x = 0.0
        depth = max(v['max_cm'][1] - v['min_cm'][1] for _, v in row)
        height = max(v['max_cm'][2] - v['min_cm'][2] for _, v in row)
        for name, v in row:
            lo, hi = v['min_cm'], v['max_cm']
            w = hi[0] - lo[0]
            loc = unreal.Vector(x - lo[0], y0 - (lo[1] + hi[1]) / 2, -lo[2])
            for i, path in enumerate(v['meshes']):
                m = unreal.load_asset(path)
                if m:
                    a = actors.spawn_actor_from_object(m, loc, unreal.Rotator())
                    a.set_actor_label('%s_%d' % (name, i))
            t = actors.spawn_actor_from_class(unreal.TextRenderActor, unreal.Vector(x + w / 2, y0 - depth / 2 - 40, 1),
                                              unreal.Rotator(roll=0, pitch=90, yaw=-90))
            tc = t.text_render
            tc.set_editor_property('text', '%s  %.1f×%.1f×%.1f м' % (name, *v['size_m']))
            tc.set_editor_property('world_size', 14.0)
            tc.set_editor_property('horizontal_alignment', unreal.HorizTextAligment.EHTA_CENTER)
            tc.set_editor_property('text_render_color', unreal.Color(20, 20, 20, 255))
            say('ряд %d: %s, %.1f×%.1f×%.1f м, частей %d' % (r + 1, name, *v['size_m'], len(v['meshes'])))
            x += w + 80
        W = x - 80
        fov = 2 * math.atan(18 / 20.0)                   # 20 мм на кадре 36 мм
        dist = max(W / 2 / math.tan(fov / 2) * 1.05, 350)
        cam = actors.spawn_actor_from_class(unreal.CineCameraActor,
                                            unreal.Vector(W / 2, y0 - depth / 2 - dist * 0.94, max(height * 0.9, 130) + dist * 0.34),
                                            unreal.Rotator(roll=0, pitch=-20, yaw=90))
        cam.set_actor_label('LINEUP_%02d' % (r + 1))
        cam.tags = [unreal.Name('kalit_cam')]
        cc = cam.get_cine_camera_component()
        fb = cc.get_editor_property('filmback')
        fb.set_editor_property('sensor_width', 36.0)
        fb.set_editor_property('sensor_height', 20.25)
        cc.set_editor_property('filmback', fb)
        cc.set_editor_property('current_focal_length', 20.0)
        cc.set_editor_property('current_aperture', 16.0)
        fs = cc.get_editor_property('focus_settings')
        fs.set_editor_property('focus_method', unreal.CameraFocusMethod.DISABLE)
        cc.set_editor_property('focus_settings', fs)
        y0 += depth + 900
    # пол, небо, солнце, мягкий свет
    floor = actors.spawn_actor_from_object(unreal.load_asset('/Engine/BasicShapes/Plane'), unreal.Vector(0, 0, 0), unreal.Rotator())
    floor.set_actor_scale3d(unreal.Vector(400, 400, 1))
    floor.set_actor_label('Floor')
    sun = actors.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 500), unreal.Rotator(roll=0, pitch=-45, yaw=60))
    sun.light_component.set_intensity(6.0)
    sun.light_component.set_editor_property('atmosphere_sun_light', True)
    actors.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector())
    sky = actors.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 300))
    sky.light_component.set_editor_property('real_time_capture', True)
    pp = actors.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector())
    pp.set_editor_property('unbound', True)
    level_sub.save_current_level()
    say('уровень сохранён: %s, камер %d' % (LEVEL, len(rows)))


try:
    build()
except Exception:
    say('ОШИБКА\n' + traceback.format_exc())
with open(os.path.join(PROJ, 'Saved', 'kalit_lineup_report.txt'), 'w', encoding='utf-8') as fp:
    fp.write('\n'.join(log) + '\n')
if os.environ.get('KALIT_AUTO'):
    unreal.SystemLibrary.quit_editor()
