# Kalit: фото-кадры интерьера трассировкой пути (Movie Render Queue + Path Tracer).
# Запускается из init_unreal.py, когда задана переменная KALIT_RENDER=1 (см. Kalit-рендер.bat):
#   1) ждёт, пока редактор загрузится, открывает /Game/Interior/L_Interior;
#   2) делает секвенцию: по одному кадру на каждую камеру с тегом kalit_cam;
#   3) рендерит Path Tracer'ом в Saved/Renders/interior/<камера>.png и закрывает редактор.
# Настройки через переменные окружения:
#   KALIT_SPP (сэмплов на пиксель, по умолчанию 256), KALIT_RES (например 1920x1080),
#   KALIT_EXPOSURE (компенсация экспозиции, EV), KALIT_WB (баланс белого, К), KALIT_CAMS (через запятую: только эти камеры).
import os
import traceback
import unreal

LEVEL = os.environ.get('KALIT_LEVEL', '/Game/Interior/L_Interior')        # другой уровень — например линейка моделей
SEQ_DIR = LEVEL.rsplit('/', 1)[0]
SEQ_NAME = 'SEQ_Stills' if LEVEL.endswith('/L_Interior') else 'SEQ_' + LEVEL.rsplit('/', 1)[1]
assets = unreal.EditorAssetLibrary
log = []
_state = {'ticks': 0, 'handle': None, 'started': False, 'executor': None}


def say(m):
    log.append(str(m))
    unreal.log('[Kalit] %s' % m)


def flush_log():
    p = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), 'kalit_render_report.txt')
    with open(p, 'w', encoding='utf-8') as f:
        f.write('\n'.join(log))


def quit_later(ok):
    say('готово' if ok else 'рендер не удался')
    flush_log()
    if os.environ.get('KALIT_RENDER_STAY') != '1':
        unreal.SystemLibrary.quit_editor()


def cameras():
    want = [c.strip() for c in os.environ.get('KALIT_CAMS', '').split(',') if c.strip()]
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    cams = [a for a in sub.get_all_level_actors() if isinstance(a, unreal.CineCameraActor)
            and unreal.Name('kalit_cam') in a.tags]
    cams.sort(key=lambda a: a.get_actor_label())
    if want:
        cams = [c for c in cams if c.get_actor_label() in want]
    return cams


def make_sequence(cams, suffix=''):
    path = SEQ_DIR + '/' + SEQ_NAME + suffix
    if assets.does_asset_exist(path):
        assets.delete_asset(path)
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    seq = tools.create_asset(SEQ_NAME + suffix, SEQ_DIR, unreal.LevelSequence, unreal.LevelSequenceFactoryNew())
    seq.set_display_rate(unreal.FrameRate(24, 1))
    seq.set_playback_start(0)
    seq.set_playback_end(len(cams))
    track = seq.add_track(unreal.MovieSceneCameraCutTrack)
    for i, cam in enumerate(cams):
        b = seq.add_possessable(cam)
        sec = track.add_section()
        sec.set_range(i, i + 1)
        try:
            bid = unreal.MovieSceneSequenceExtensions.get_portable_binding_id(seq, seq, b)
        except Exception:
            bid = seq.get_binding_id(b)
        sec.set_camera_binding_id(bid)
    assets.save_asset(path)
    return seq


def set_exposure():
    """KALIT_EXPOSURE — компенсация экспозиции (EV), KALIT_WB — баланс белого (К; меньше — холоднее кадр)."""
    ev = os.environ.get('KALIT_EXPOSURE')
    wb = os.environ.get('KALIT_WB')
    hl = os.environ.get('KALIT_HIGHLIGHTS')        # локальная экспозиция: 0.4–0.7 «вытягивает» пересвеченный вид за окном
    if ev is None and wb is None and hl is None:
        return
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in sub.get_all_level_actors():
        if isinstance(a, unreal.PostProcessVolume):
            s = a.settings
            if ev is not None:
                s.set_editor_property('override_auto_exposure_bias', True)
                s.set_editor_property('auto_exposure_bias', float(ev))
                say('экспозиция %s EV' % ev)
            if wb is not None:
                s.set_editor_property('override_white_temp', True)
                s.set_editor_property('white_temp', float(wb))
                say('баланс белого %s K' % wb)
            if hl is not None:
                for prop, val in (('local_exposure_highlight_contrast_scale', float(hl)),
                                  ('local_exposure_shadow_contrast_scale', 0.9),
                                  ('local_exposure_detail_strength', 1.1)):
                    try:
                        s.set_editor_property('override_' + prop, True)
                        s.set_editor_property(prop, val)
                    except Exception as e:
                        say('%s: %s' % (prop, e))
                say('локальная экспозиция (света) %s' % hl)
            a.set_editor_property('settings', s)


def set_lights():
    """KALIT_LIGHTS — быстрые пробы света без пересборки уровня: «LED=0,Pendant=0.1,Sun=8» (начало имени актёра = яркость)."""
    want = [c.split('=') for c in os.environ.get('KALIT_LIGHTS', '').split(',') if '=' in c]
    if not want:
        return
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        for k, v in want:
            if a.get_actor_label().startswith(k.strip()):
                for c in a.get_components_by_class(unreal.LightComponentBase):
                    c.set_intensity(float(v))
            elif k.strip() == a.get_actor_label() + 'T':              # «SunT=8000» — температура, К
                for c in a.get_components_by_class(unreal.LightComponent):
                    c.set_editor_property('temperature', float(v))
    say('свет: %s' % want)


def set_sun():
    """KALIT_SUN_YAW / KALIT_SKY_ANGLE — свой курс солнца и поворот неба для этого запуска (уровень не сохраняется).
    Экстерьер 22.12: EXT_02 и EXT_03 — солнце −53, небо 179,4; угол неба = 126,4 − курс солнца."""
    yaw, ang = os.environ.get('KALIT_SUN_YAW'), os.environ.get('KALIT_SKY_ANGLE')
    if not yaw and not ang:
        return
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        if yaw and isinstance(a, unreal.DirectionalLight):
            r = a.get_actor_rotation()
            a.set_actor_rotation(unreal.Rotator(roll=r.roll, pitch=r.pitch, yaw=float(yaw)), False)
        if ang and isinstance(a, unreal.SkyLight):
            a.light_component.set_editor_property('source_cubemap_angle', float(ang))
            a.light_component.recapture_sky()
    say('солнце %s, небо %s' % (yaw, ang))


def start():
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(LEVEL)
    set_exposure()
    set_lights()
    set_sun()
    cams = cameras()
    say('камеры: %s' % [c.get_actor_label() for c in cams])
    spp = int(os.environ.get('KALIT_SPP', '256'))
    w, h = (int(v) for v in os.environ.get('KALIT_RES', '1920x1080').lower().split('x'))
    out_dir = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), 'Renders', os.environ.get('KALIT_OUT', 'interior'))

    qs = unreal.get_editor_subsystem(unreal.MoviePipelineQueueSubsystem)
    queue = qs.get_queue()
    queue.delete_all_jobs()
    tall = [c for c in cams if unreal.Name('kalit_45') in c.tags]                     # вертикальные кадры 4:5 — отдельным заданием
    wide = [c for c in cams if c not in tall]
    ph = int(round(w * 0.9375 / 2.0)) * 2
    for part, suffix, rw, rh in ((wide, '', w, h), (tall, '_45', int(round(ph * 0.4)) * 2, ph)):
        if part:
            add_job(queue, make_sequence(part, suffix), rw, rh, spp, out_dir)
    flush_log()

    ex = qs.render_queue_with_executor(unreal.MoviePipelinePIEExecutor)
    _state['executor'] = ex

    def finished(executor, success):
        quit_later(bool(success))

    def errored(executor, pipeline, fatal, text):
        say('ошибка MRQ: %s' % text)

    ex.on_executor_finished_delegate.add_callable(finished)
    ex.on_executor_errored_delegate.add_callable(errored)


def add_job(queue, seq, w, h, spp, out_dir):
    job = queue.allocate_new_job(unreal.MoviePipelineExecutorJob)
    job.job_name = 'KalitInterior'
    job.sequence = unreal.SoftObjectPath(seq.get_path_name())
    job.map = unreal.SoftObjectPath(LEVEL)
    cfg = job.get_configuration()
    cfg.find_or_add_setting_by_class(unreal.MoviePipelineDeferredPass_PathTracer)
    cfg.find_or_add_setting_by_class(unreal.MoviePipelineImageSequenceOutput_PNG)
    aa = cfg.find_or_add_setting_by_class(unreal.MoviePipelineAntiAliasingSetting)
    aa.set_editor_property('spatial_sample_count', spp)
    aa.set_editor_property('temporal_sample_count', 1)
    aa.set_editor_property('override_anti_aliasing', True)
    aa.set_editor_property('anti_aliasing_method', unreal.AntiAliasingMethod.AAM_NONE)
    aa.set_editor_property('engine_warm_up_count', 32)     # небо с real-time capture успевает «проявиться»
    aa.set_editor_property('render_warm_up_count', 0)
    out = cfg.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting)
    out.set_editor_property('output_directory', unreal.DirectoryPath(out_dir))
    out.set_editor_property('output_resolution', unreal.IntPoint(w, h))
    out.set_editor_property('file_name_format', '{camera_name}')
    out.set_editor_property('override_existing_output', True)
    cv = cfg.find_or_add_setting_by_class(unreal.MoviePipelineConsoleVariableSetting)
    extra = [kv.split('=', 1) for kv in os.environ.get('KALIT_CVARS', '').split(',') if '=' in kv]       # напр. r.PathTracing.VisibleLights=3
    for k, v in [('r.PathTracing.ProgressDisplay', 0), ('r.Streaming.FullyLoadUsedTextures', 1)] + [(k.strip(), float(v)) for k, v in extra]:
        try:
            cv.add_or_update_console_variable(k, v)
        except Exception as e:
            say('cvar %s: %s' % (k, e))
    cfg.find_or_add_setting_by_class(unreal.MoviePipelineGameOverrideSetting)
    say('рендер: %dx%d, %d spp → %s' % (w, h, spp, out_dir))


def _tick(dt):
    _state['ticks'] += 1
    if _state['started'] or _state['ticks'] < 120:      # даём редактору полностью проснуться
        return
    _state['started'] = True
    unreal.unregister_slate_post_tick_callback(_state['handle'])
    try:
        start()
    except Exception:
        say('ОШИБКА:\n' + traceback.format_exc())
        quit_later(False)


def schedule():
    _state['handle'] = unreal.register_slate_post_tick_callback(_tick)
    say('рендер запланирован')
