# -*- coding: utf-8 -*-
"""Сцена легче для видеокарты 6 ГБ, на глаз без разницы. run.ps1 scene_slim.py <лог> blend=… out=…
Очень плотные модели — до 260 тыс. граней, шероховатость и рельеф 4K → 2K, одинаковые картинки — одна."""
import bpy, sys, os, hashlib
a = dict(q.split('=', 1) for q in sys.argv[sys.argv.index('--') + 1:]); bpy.ops.wm.open_mainfile(filepath=a['blend'], use_scripts=False, load_ui=False); LIM = int(a.get('faces', 260000)); sc = bpy.context.scene
for me in list(bpy.data.meshes):
    n = len(me.polygons)
    if not me.name.startswith('sh_') or n < LIM: continue
    o = bpy.data.objects.new('tmp', me); sc.collection.objects.link(o); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = LIM / n; bpy.context.view_layer.update(); q = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); q.name = me.name + '_l'
    us = [x.name for x in bpy.data.objects if x.data == me and x != o]; bpy.data.objects.remove(o); me.user_remap(q); print('модель', me.name, us, n, '→', len(q.polygons), flush=True)
seen = {}
def key(i):
    if i.packed_file: return hashlib.md5(i.packed_file.data).hexdigest()
    p = bpy.path.abspath(i.filepath); return hashlib.md5(open(p, 'rb').read()).hexdigest() if p and os.path.exists(p) else None
for i in list(bpy.data.images):
    if i.size[0] < 1000 or i.source != 'FILE': continue
    k = key(i); k = k and (k, i.colorspace_settings.name)
    if k and k in seen: print('повтор', i.name, '=', seen[k].name); i.user_remap(seen[k]); continue
    if k: seen[k] = i
for i in list(bpy.data.images):
    if i.users and i.size[0] >= 4000 and any(t in i.name.lower() for t in ('rough', 'nor', 'disp', 'bark_willow')): w, h = i.size; i.scale(2048, 2048 * h // w); i.pack(); print('2K', i.name)
bpy.ops.outliner.orphans_purge(do_recursive=True); print('граней %.2f млн, картинки %.0f МБ' % (sum(len(m.polygons) for m in bpy.data.meshes) / 1e6, sum(i.size[0] * i.size[1] * 4 * (2 if i.is_float else 1) for i in bpy.data.images) / 1e6)); bpy.ops.wm.save_as_mainfile(filepath=a['out'], compress=True); print('СЦЕНА ЛЕГЧЕ')
