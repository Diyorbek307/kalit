# -*- coding: utf-8 -*-
"""Положить готовые сцены в постоянную папку живого Blender: пути к текстурам становятся полными, иначе после переезда файла они ломаются.
run.ps1 live/pack.py <лог> папка сцена.blend [сцена.blend …]"""
import bpy, os, sys
out, *files = sys.argv[sys.argv.index('--') + 1:]; os.makedirs(out, exist_ok=True)
for f in files:
    bpy.ops.wm.open_mainfile(filepath=f, use_scripts=False)
    lost0 = {i.name for i in bpy.data.images if i.source == 'FILE' and not i.packed_file and not os.path.exists(bpy.path.abspath(i.filepath))}
    bpy.ops.file.make_paths_absolute()
    d = os.path.join(out, os.path.basename(f)); bpy.ops.wm.save_as_mainfile(filepath=d, copy=True, relative_remap=False, compress=False)
    bpy.ops.wm.open_mainfile(filepath=d, use_scripts=False)
    lost = {i.name for i in bpy.data.images if i.source == 'FILE' and not i.packed_file and not os.path.exists(bpy.path.abspath(i.filepath))}
    print('СЦЕНА', os.path.basename(f), 'потеряно текстур было', len(lost0), 'стало', len(lost), flush=True)
