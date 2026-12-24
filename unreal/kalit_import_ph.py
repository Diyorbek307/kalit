# Kalit: импорт моделей Poly Haven (CC0) из SourceModels/polyhaven в /Game/PolyHaven, затем расстановка (kalit_dress.py).
# Папки названы так, чтобы kalit_dress.py узнал группу по пути (street_lamp → Lamppost, иначе «street» содержит «tree»).
import glob
import os
import unreal

SRC = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), 'SourceModels', 'polyhaven')
FOLDER = {'street_lamp_01': 'Lamppost_01', 'street_lamp_02': 'Lamppost_02', 'painted_wooden_bench': 'Bench_01'}
tasks = []
for gltf in sorted(glob.glob(os.path.join(SRC, '*', '*.gltf'))):
    pid = os.path.basename(os.path.dirname(gltf))
    dest = '/Game/PolyHaven/' + FOLDER.get(pid, pid)
    if unreal.EditorAssetLibrary.does_directory_have_assets(dest):
        continue
    t = unreal.AssetImportTask()
    t.filename = gltf
    t.destination_path = dest
    t.automated = True
    t.replace_existing = True
    t.save = True
    tasks.append(t)
if tasks:
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
for t in tasks:
    unreal.log('[Kalit] импорт %s → %d объектов' % (t.destination_path, len(t.imported_object_paths or [])))
unreal.EditorAssetLibrary.save_directory('/Game/PolyHaven')

path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kalit_dress.py')
exec(compile(open(path, encoding='utf-8').read(), path, 'exec'), {'__file__': path, '__name__': '__main__'})
