# Kalit: после загрузки редактора нажимает Play — стрим идёт на сайт (режим «★ Фотореализм»).
# Подключается из init_unreal.py проекта, когда задана переменная KALIT_PLAY=1.
import unreal

_n = [0]
_h = [None]


def _wait(dt):
    _n[0] += 1
    if _n[0] < 300:          # даём редактору догрузиться
        return
    unreal.unregister_slate_post_tick_callback(_h[0])
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
    unreal.log('[Kalit] Play запущен — стрим стартует')


_h[0] = unreal.register_slate_post_tick_callback(_wait)
