# Kalit: убирает из основного уровня ЖК (/Game/Kalit/Kalit) актёров интерьера, попавших туда по ошибке
# (сборка интерьера 07.12 не смогла пересоздать свой уровень и расставила всё в открытый уровень ЖК).
# Критерии строгие: тег kalit_interior / kalit_cam или точные метки, которых в сцене ЖК нет.
import os
import re
import unreal

AUTO = bool(os.environ.get('KALIT_AUTO'))
EXACT = {'Sun', 'SkyAtmosphere', 'SkyLight', 'Clouds', 'Fog', 'PostProcess', 'Ground', 'Pendant_Light'}
PAT = re.compile(r'^(LED_Light_\d+|Tree_\d+|CAM_0\d_\w+)$')
log = []
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level('/Game/Kalit/Kalit')
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
allA = sub.get_all_level_actors()
kill = []
for a in allA:
    lab = a.get_actor_label()
    tags = [str(t) for t in a.tags]
    if lab.startswith('Kalit_') or lab.startswith('APT_'):
        continue
    if 'kalit_interior' in tags or ('kalit_cam' in tags and lab.startswith('CAM_')) or lab in EXACT or PAT.match(lab):
        kill.append(a)
log.append('актёров в уровне: %d, удаляю: %d' % (len(allA), len(kill)))
log += sorted('  ' + a.get_actor_label() + ' (' + a.get_class().get_name() + ')' for a in kill)
for a in kill:
    sub.destroy_actor(a)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
log.append('осталось: %d' % len(sub.get_all_level_actors()))
with open(os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), 'kalit_cleanup_report.txt'), 'w', encoding='utf-8') as f:
    f.write('\n'.join(log))
if AUTO:
    unreal.SystemLibrary.quit_editor()
