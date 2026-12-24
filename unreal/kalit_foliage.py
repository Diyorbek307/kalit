# Kalit: правильная листва для моделей Poly Haven.
# В glTF у листьев/кустов/травы прозрачность лежит в отдельной карте *_alpha (её нет в архиве glTF),
# поэтому после импорта листья невидимы. Скрипт делает мастер-материал листвы (маска + двусторонняя листва)
# и назначает его экземпляры нужным слотам мешей в /Game/PolyHaven. Повторный запуск безопасен.
import glob
import os
import unreal

AUTO = bool(os.environ.get('KALIT_AUTO'))
assets = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
SRC = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), 'SourceModels', 'polyhaven')
log = []


def say(m):
    log.append(m)
    unreal.log('[Kalit] ' + m)


def tex(folder, fname, kind):
    """kind: color | normal | mask"""
    name = 'T_' + os.path.splitext(os.path.basename(fname))[0]
    dest = '/Game/PolyHaven/%s/Tex' % folder
    path = dest + '/' + name
    if not assets.does_asset_exist(path):
        t = unreal.AssetImportTask()
        t.filename = fname
        t.destination_path = dest
        t.destination_name = name
        t.automated = True
        t.replace_existing = True
        t.save = False
        tools.import_asset_tasks([t])
    x = unreal.load_asset(path)
    if x:
        if kind == 'normal':
            x.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP)
            x.set_editor_property('flip_green_channel', True)   # нормали Poly Haven в формате OpenGL
            x.set_editor_property('srgb', False)
        elif kind == 'mask':
            x.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_MASKS)
            x.set_editor_property('srgb', False)
        assets.save_asset(path)
    return x


def expr(mat, cls, x, y):
    return mel.create_material_expression(mat, cls, x, y)


def foliage_master(defaults):
    path = '/Game/Kalit/M_KalitFoliage'
    if assets.does_asset_exist(path):
        return unreal.load_asset(path)
    mat = tools.create_asset('M_KalitFoliage', '/Game/Kalit', unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED)
    mat.set_editor_property('two_sided', True)
    mat.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    mat.set_editor_property('opacity_mask_clip_value', 0.4)
    s = {}
    for i, (pname, stype) in enumerate((('Diffuse', unreal.MaterialSamplerType.SAMPLERTYPE_COLOR),
                                        ('Alpha', unreal.MaterialSamplerType.SAMPLERTYPE_MASKS),
                                        ('Normal', unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL),
                                        ('ARM', unreal.MaterialSamplerType.SAMPLERTYPE_MASKS))):
        e = expr(mat, unreal.MaterialExpressionTextureSampleParameter2D, -700, -300 + i * 260)
        e.set_editor_property('parameter_name', pname)
        e.set_editor_property('texture', defaults[pname])
        e.set_editor_property('sampler_type', stype)
        s[pname] = e
    tint = expr(mat, unreal.MaterialExpressionVectorParameter, -700, -520)
    tint.set_editor_property('parameter_name', 'Tint')
    tint.set_editor_property('default_value', unreal.LinearColor(1, 1, 1, 1))
    col = expr(mat, unreal.MaterialExpressionMultiply, -350, -350)
    mel.connect_material_expressions(s['Diffuse'], 'RGB', col, 'A')
    mel.connect_material_expressions(tint, '', col, 'B')
    mel.connect_material_property(col, '', unreal.MaterialProperty.MP_BASE_COLOR)
    # просвет листвы на солнце — тот же цвет, приглушённый
    sss = expr(mat, unreal.MaterialExpressionMultiply, -150, -200)
    mel.connect_material_expressions(col, '', sss, 'A')
    k = expr(mat, unreal.MaterialExpressionConstant, -350, -150)
    k.set_editor_property('r', 0.6)
    mel.connect_material_expressions(k, '', sss, 'B')
    mel.connect_material_property(sss, '', unreal.MaterialProperty.MP_SUBSURFACE_COLOR)
    mel.connect_material_property(s['Alpha'], 'R', unreal.MaterialProperty.MP_OPACITY_MASK)
    mel.connect_material_property(s['Normal'], 'RGB', unreal.MaterialProperty.MP_NORMAL)
    mel.connect_material_property(s['ARM'], 'R', unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    mel.connect_material_property(s['ARM'], 'G', unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(mat)
    assets.save_asset(path)
    return mat


def norm(n):
    n = n.lower()
    for p in ('mi_', 'm_'):
        if n.startswith(p):
            n = n[len(p):]
    return n


def textures_for(pid, base):
    d = os.path.join(SRC, pid, 'textures')
    files = {k: os.path.join(d, '%s_%s_2k.jpg' % (base, k)) for k in ('diff', 'alpha', 'nor_gl', 'arm')}
    return files if all(os.path.exists(f) for f in files.values()) else None


def main():
    ids = [os.path.basename(p) for p in glob.glob(os.path.join(SRC, '*')) if os.path.isdir(p)]
    master = None
    done = 0
    for pid in sorted(ids):
        folder = '/Game/PolyHaven/' + pid
        if not assets.does_directory_exist(folder):
            continue
        for ap in assets.list_assets(folder, recursive=True, include_folder=False):
            mesh = unreal.load_asset(ap)
            if not isinstance(mesh, unreal.StaticMesh):
                continue
            changed = False
            for i, sm in enumerate(mesh.static_materials):
                cands = [norm(str(sm.material_slot_name))]
                if sm.material_interface:
                    cands.append(norm(sm.material_interface.get_name()))
                base = next((c for c in cands if textures_for(pid, c)), None)
                if not base:
                    continue
                f = textures_for(pid, base)
                t = {'Diffuse': tex(pid, f['diff'], 'color'), 'Alpha': tex(pid, f['alpha'], 'mask'),
                     'Normal': tex(pid, f['nor_gl'], 'normal'), 'ARM': tex(pid, f['arm'], 'mask')}
                master = master or foliage_master(t)
                mi_path = '%s/MI_%s_Foliage' % (folder, base)
                mi = unreal.load_asset(mi_path) if assets.does_asset_exist(mi_path) else tools.create_asset(
                    'MI_%s_Foliage' % base, folder, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
                mel.set_material_instance_parent(mi, master)
                for k, v in t.items():
                    mel.set_material_instance_texture_parameter_value(mi, k, v)
                assets.save_asset(mi_path)
                mesh.set_material(i, mi)
                changed = True
                done += 1
            if changed:
                assets.save_asset(ap)
                say('листва: %s' % ap.split('.')[0])
    say('слотов листвы исправлено: %d' % done)


main()
report = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), 'kalit_foliage_report.txt')
with open(report, 'w', encoding='utf-8') as fp:
    fp.write('\n'.join(log))
if AUTO:
    unreal.SystemLibrary.quit_editor()
