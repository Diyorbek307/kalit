# Kalit: пересоздать землю (материалы покрытия и участки), не трогая дома и квартиры.
# Запуск: Tools → Execute Python Script… → этот файл.
import os
import unreal

sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level('/Game/Kalit/Kalit')
for a in list(sub.get_all_level_actors()):
    if a.get_actor_label() in ('Kalit_Grass', 'Kalit_Yard', 'Kalit_Street', 'Kalit_SideStreet', 'Kalit_Parking'):
        sub.destroy_actor(a)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
for p in ('/Game/Kalit/MI_Grass', '/Game/Kalit/MI_Paving', '/Game/Kalit/MI_Asphalt', '/Game/Kalit/M_KalitSurface'):
    if unreal.EditorAssetLibrary.does_asset_exist(p):
        unreal.EditorAssetLibrary.delete_asset(p)
# остальное (идемпотентно) делает основной скрипт
path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kalit_scene.py')
exec(compile(open(path, encoding='utf-8').read(), path, 'exec'), {'__file__': path, '__name__': '__main__'})
