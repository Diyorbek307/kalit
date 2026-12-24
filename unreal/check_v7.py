# Kalit v7: проверка без Unreal — синтаксис, конфиги, пути, карты, материалы, имена мешей.
#   python -I check_v7.py            — полный отчёт (код 1, если есть ошибки)
#   python -I check_v7.py --missing  — через запятую: модели из слотов, которых ещё нет в библиотеке Unreal
#   python -I check_v7.py --library  — после импорта: всё ли приехало и совпали ли размеры с исходным glTF
import glob
import json
import os
import re
import struct
import sys
from itertools import product

try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass
HERE = os.path.dirname(os.path.abspath(__file__))
INBOX = os.path.join(HERE, '..', 'assets-inbox')
PROJ = os.environ.get('KALIT_PROJ', r'C:\Users\USER\Documents\Unreal Projects\KalitShowroom')
J = lambda p: json.load(open(p, encoding='utf-8'))
bad = []


def need(ok, text):
    if not ok:
        bad.append(text)


SLOTS = os.environ.get('KALIT_SLOTS') or os.path.join(HERE, 'furniture_slots.json')      # v8: furniture_slots_v8.json
slots = J(SLOTS)
used = [(k, c) for k, c in slots.items() if isinstance(c, dict) and c.get('model')]
used += [('extra', c) for c in slots['extra'] if not c.get('off')]
alts = [(k + '.alt', c['alt']) for k, c in slots.items() if isinstance(c, dict) and (c.get('alt') or {}).get('model')]
catalog = {m['name']: m for m in J(os.path.join(INBOX, 'catalog.json'))}
lib_path = os.path.join(PROJ, 'Saved', 'kalit_library.json')
lib = J(lib_path) if os.path.exists(lib_path) else {}
missing = sorted({c['model'] for _, c in used + alts if c['model'] not in lib})


def abo_src(m):
    p = os.path.join(PROJ, 'SourceModels', 'abo', m['name'], m['name'] + '.glb')
    return p if os.path.exists(p) else m['path']          # y3d_*: path уже указывает на SourceModels/y3d


def read_json(path):
    if not path.lower().endswith('.glb'):
        return J(path)
    with open(path, 'rb') as fp:
        h = fp.read(20)
        need(h[:4] == b'glTF' and struct.unpack('<I', h[8:12])[0] == os.path.getsize(path), 'битый GLB: ' + path)
        return json.loads(fp.read(struct.unpack('<I', h[12:16])[0]))


def gltf_nodes(path):
    """Имена узлов с мешами и габариты (x, z, y → оси Unreal, см)."""
    g = read_json(path)
    for u in g.get('buffers', []) + g.get('images', []):
        if 'uri' in u and not u['uri'].startswith('data:'):
            need(os.path.exists(os.path.join(os.path.dirname(path), u['uri'])), 'нет файла %s для %s' % (u['uri'], path))
    names, lo, hi = [], [1e9] * 3, [-1e9] * 3
    for n in g['nodes']:
        if 'mesh' not in n:
            continue
        names.append(n['name'])
        x, y, z, w = n.get('rotation', [0, 0, 0, 1])
        R = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
             [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
        t, s = n.get('translation', [0, 0, 0]), n.get('scale', [1, 1, 1])
        for p in g['meshes'][n['mesh']]['primitives']:
            a = g['accessors'][p['attributes']['POSITION']]
            for c in product(*zip(a['min'], a['max'])):
                q = [sum(R[i][k] * c[k] * s[k] for k in range(3)) + t[i] for i in range(3)]
                lo, hi = [min(v) for v in zip(lo, q)], [max(v) for v in zip(hi, q)]
    return names, [(hi[i] - lo[i]) * 100 for i in (0, 2, 1)], all(n.get('rotation', [0, 0, 0, 1])[3] > 0.9999 for n in g['nodes'])


if '--missing' in sys.argv:
    print(','.join(missing))
    sys.exit(0)

if '--library' in sys.argv:
    need(not missing, 'не импортированы: %s' % missing)
    for name, c in used:
        e, m = lib.get(c['model']), catalog.get(c['model'])
        if not e:
            continue
        meshes = [p.split('.')[-1] for p in e['meshes']]
        need(not set(c.get('only', [])) - set(meshes), '%s: в Unreal нет мешей %s, есть %s' % (c['model'], c.get('only'), meshes))
        if m and m['kind'] == 'gltf':
            names, size, plain = gltf_nodes(abo_src(m))
            need(len(names) == len(meshes), '%s: мешей %d, в glTF %d' % (c['model'], len(meshes), len(names)))
            got = [e['max_cm'][i] - e['min_cm'][i] for i in range(3)]
            if plain:      # у повёрнутых частей габарит по углам больше настоящего — не сравниваем
                need(all(abs(a - b) < 1.0 for a, b in zip(size, got)), '%s: размер %s, ожидался %s' % (c['model'], got, [round(v, 1) for v in size]))
else:
    for f in sorted(glob.glob(os.path.join(HERE, '*.py'))):
        try:
            compile(open(f, encoding='utf-8').read(), f, 'exec')
        except SyntaxError as e:
            bad.append('%s: %s' % (os.path.basename(f), e))
    src = open(os.path.join(HERE, 'kalit_interior.py'), encoding='utf-8').read()
    body = src[src.index('\ndef materials('):src.index('\ndef assign(')]
    keys = set(re.findall(r"'(\w+)'\s*:", body)) | set(re.findall(r"\('(ceramic_\w+)'", body))
    tex_dir = os.path.join(PROJ, 'SourceTextures', 'interior')
    for t in set(re.findall(r"tex\('([\w.]+\.(?:png|jpg))'", src)):
        need(os.path.exists(os.path.join(tex_dir, t)), 'нет карты ' + t)
    for pid, k in set(re.findall(r"ph_tex\('(\w+)', '(\w+)'\)", src)):
        need(os.path.exists(os.path.join(INBOX, 'polyhaven', pid, 'textures', '%s_%s_2k.jpg' % (pid, k))), 'нет карты %s %s' % (pid, k))
    gl = glob.glob(os.path.join(PROJ, 'SourceModels', 'interior_v7', '*.gltf'))
    have = {os.path.splitext(os.path.basename(p))[0] for p in gl}
    for p in gl:
        for m in J(p)['materials']:
            need(m['name'] in keys, '%s: нет материала %s' % (os.path.basename(p), m['name']))
    want = set(re.findall(r"gen\['(V7_\w+)'\]", src)) - {'V7_Sofa', 'V7_Cushions', 'V7_Throw', 'V7_Pillows'} | {'V7_' + n for n in re.findall(r"G\('(\w+)'\)", src)}
    for n in want - {'V7_Curtain_', 'V7_Sheer_', 'V7_'}:
        need(n in have, 'нет модели ' + n)
    for name, c in used + alts:
        m = catalog.get(c['model'])
        need(m or c['model'] in lib, '%s: модели %s нет ни в каталоге, ни в библиотеке' % (name, c['model']))
        if m:
            need(os.path.exists(m['path']), 'нет файла ' + m['path'])
            need(not c['model'].startswith('abo_') or abo_src(m) != m['path'], c['model'] + ': нет очищенной копии (abo_prepare.py)')
            need(not c['model'].startswith('abo_') or not c.get('materials'), c['model'] + ': у abo свои карты, materials не нужны')
            need(not c.get('placeholder') and not m.get('placeholder') or os.environ.get('KALIT_ALLOW_PLACEHOLDERS') == '1', c['model'] + ': неясная лицензия, в сборку по умолчанию нельзя')
            need(bool(m.get('placeholder')) == bool(c.get('placeholder')) or name.endswith('.alt'), '%s: пометка placeholder не совпадает с каталогом' % c['model'])
            if m['kind'] == 'gltf':
                need(not set(c.get('only', [])) - set(gltf_nodes(abo_src(m))[0]), '%s: нет частей %s' % (c['model'], c.get('only')))
        for s, k in (c.get('materials') or {}).items():
            if isinstance(k, str):
                need(k in keys, '%s: нет материала %s' % (c['model'], k))
            else:
                for f in ('color', 'normal', 'rough', 'gloss', 'opacity'):
                    need(not k.get(f) or os.path.exists(os.path.join(INBOX, k.get(f))), '%s/%s: нет карты %s' % (c['model'], s, k.get(f)))
    ids = re.search(r"'KALIT_4K', '([\w,]+)'", src).group(1).split(',')
    for sid in ids:
        for k in ('diff', 'nor_gl', 'rough', 'ao'):
            need(os.path.exists(os.path.join(INBOX, 'surfaces_4k', sid, '%s_%s_4k.jpg' % (sid, k))), 'нет 4K-карты %s %s' % (sid, k))
    if os.environ.get('KALIT_LIGHT') == 'y3d':
        need(os.path.exists(os.path.join(tex_dir, 'T_Kalit_Sky.hdr')), 'нет неба HDR для света Y-3D: SourceTextures/interior/T_Kalit_Sky.hdr')
    for name, c in used:
        need(not c['model'].startswith('y3d_') or 'Fab Standard' in c.get('license', ''), '%s: у модели Y-3D в слоте нет пометки о лицензии Fab' % c['model'])
    cams = [k for k in J(os.path.join(HERE, 'cameras_v7.json')) if not k.startswith('_')]
    need(len(cams) == 5, 'камер %d, а не 5' % len(cams))
    print('моделей v7: %d, предметов в слотах: %d (временных: %d), камер: %d' % (len(have), len(used), sum(bool(c.get('placeholder')) for _, c in used), len(cams)))
    print('импортирует вечером: ' + (', '.join(missing) or 'ничего'))
print('\n'.join('ОШИБКА: ' + b for b in bad) or 'проверка пройдена')
sys.exit(1 if bad else 0)
