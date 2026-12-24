# Kalit v8: мебель из сцены Y-3D (Fab, «Modern Living Room Interior Scene») → отдельные GLB для библиотеки Unreal.
# Исходник assets-inbox/fab/y3d_modern_living_room/modernlivingroom.glb только читается (Python с -I).
# Что делает: берёт группу узлов предмета (GRP_… / SM_…), снимает с неё мировой сдвиг и поворот (масштаб остаётся),
# доворачивает так, чтобы лицо смотрело по +z glTF (так ставит put_lib), ставит низ на 0 и центр габаритов в 0,
# сливает части с общим материалом в один кусок и пишет один узел с одним мешем (материалы, карты и расширения
# KHR — как в исходнике). Готовые файлы: <проект>/SourceModels/y3d/<имя>/<имя>.glb, записи y3d_* в assets-inbox/catalog.json.
# Лицензия Fab Standard License: в рендерах и проектах можно, отдельно модели раздавать и продавать нельзя.
# Запуск: python -I y3d_prepare.py [--info] [--views папка] [имена…]
import json
import math
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import abo_prepare as ap  # noqa: E402

try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass
REPO = os.path.abspath(os.path.join(HERE, '..'))
SRC = os.path.join(REPO, 'assets-inbox', 'fab', 'y3d_modern_living_room', 'modernlivingroom.glb')
PROJ = os.environ.get('KALIT_PROJ', r'C:\Users\USER\Documents\Unreal Projects\KalitShowroom')
OUT = os.path.join(PROJ, 'SourceModels', 'y3d')
CATALOG = os.path.join(REPO, 'assets-inbox', 'catalog.json')
LICENSE = 'Fab Standard License (Y-3D) — только в рендерах и проектах Kalit; модели отдельно не раздавать и не продавать; для веб-шоурума (модель уходит в браузер) — перепроверить'

# имя в библиотеке: (узлы сцены, доворот в градусах вокруг вертикали, чтобы лицо смотрело по +z[, размер {'w': ширина, 'h': высота} в м])
# доворот подобран по видам сверху/спереди (--views): спинка дивана «a» была по +z, спинка кресла — по +x, панно смотрело в +x
ITEMS = {
    'y3d_sofa_curved_a': (['GRP_Sofa_Curved_01'], 180),
    'y3d_sofa_curved_b': (['GRP_Sofa_Curved_02'], 0),
    'y3d_armchair_fringed': (['GRP_Chair_Arm_Fringed_01'], 90),
    'y3d_coffee_table_a': (['SM_Table_Coffee_01'], 0),
    'y3d_coffee_table_b': (['SM_Table_Coffee_02'], 0),
    'y3d_side_table': (['SM_Table_Side_01'], 0),
    'y3d_floor_lamp': (['GRP_Lamp_Floor_01'], 0),
    'y3d_rug_woven': (['SM_Rug_Woven_01'], 0),
    'y3d_curtain': (['SM_Curtain_03'], 0, {'w': 0.92, 'h': 2.775}),       # тюль: полотно уже — складки гуще, высота под наш потолок 2.8
    'y3d_arched_panel': (['GRP_Decor_ArchedPanel_01'], -90),
    'y3d_book_a': (['SM_Book_01'], 0),
    'y3d_book_b': (['SM_Book_02'], 0),
    'y3d_book_c': (['SM_Book_03'], 0),
    'y3d_book_art': (['SM_Book_Art_01'], 0),
    'y3d_candle': (['SM_Candle_01'], 0),
    'y3d_bubble_candle': (['SM_Bubble_Candle_01'], 0),
    'y3d_cup_saucer': (['SM_Cup_Saucer_01'], 0),
    'y3d_container': (['SM_Cylinder_Container_01'], 0),
}


def read():
    g, blob = ap.read_glb(SRC)
    return g, blob


def subtree(g, root):
    """[(узел, матрица от корня предмета)] — корень без сдвига и поворота, его масштаб остаётся."""
    N = g['nodes']
    r = next(i for i, n in enumerate(N) if n['name'] == root)
    L = ap.local(N[r])
    s = np.linalg.norm(L[:3, :3], axis=0)
    base = np.eye(4)
    Rn = L[:3, :3] / s
    # поворот только вокруг вертикали — снимаем; с наклоном (модель «лежала» в исходнике) — оставляем как в сцене
    base[:3, :3] = np.diag(s) if abs(Rn[1, 1]) > 0.999 else L[:3, :3]
    out = []

    def walk(i, m):
        if 'mesh' in N[i]:
            out.append((i, m))
        for c in N[i].get('children', []):
            walk(c, m @ ap.local(N[c]))
    walk(r, base)
    return out


def yaw_m(deg):
    a = math.radians(deg)
    m = np.eye(4)
    m[0, 0], m[0, 2], m[2, 0], m[2, 2] = math.cos(a), math.sin(a), -math.sin(a), math.cos(a)
    return m


def gather(g, blob, roots, yaw, fit=None, S=None):
    """Куски по материалам: {материал: (V, N, Tg, UV0, UV1, T)} в метрах, лицо по +z, низ на 0, центр в 0.
    fit — подогнать ширину и высоту (разный масштаб по осям; глубина складок остаётся)."""
    if fit and S is None:
        size = gather(g, blob, roots, yaw)[1]
        S = np.diag([fit.get('w', size[0]) / size[0], fit.get('h', size[1]) / size[1], 1.0, 1.0])
    parts = {}
    for root in roots:
        for i, m in subtree(g, root):
            m = (S if S is not None else np.eye(4)) @ yaw_m(yaw) @ m
            R = np.linalg.inv(m[:3, :3]).T
            flip = np.linalg.det(m[:3, :3]) < 0
            for q in g['meshes'][g['nodes'][i]['mesh']]['primitives']:
                at = q['attributes']
                A = lambda k: ap.accessor(g, blob, at[k]).astype(float)
                V = A('POSITION') @ m[:3, :3].T + m[:3, 3]
                Nn = A('NORMAL') @ R.T
                Nn /= np.maximum(np.linalg.norm(Nn, axis=1, keepdims=True), 1e-9)
                Tg = A('TANGENT')
                t3 = Tg[:, :3] @ m[:3, :3].T
                t3 /= np.maximum(np.linalg.norm(t3, axis=1, keepdims=True), 1e-9)
                Tg = np.concatenate([t3, Tg[:, 3:4] * (-1 if flip else 1)], 1)
                U0 = A('TEXCOORD_0')
                U1 = A('TEXCOORD_1') if 'TEXCOORD_1' in at else U0.copy()
                T = ap.accessor(g, blob, q['indices']).reshape(-1, 3).astype(np.int64)
                if flip:
                    T = T[:, ::-1]
                parts.setdefault(q['material'], []).append((V, Nn, Tg, U0, U1, T))
    merged = {}
    for k, lst in parts.items():
        off, Ts = 0, []
        for p in lst:
            Ts.append(p[5] + off)
            off += len(p[0])
        merged[k] = tuple(np.concatenate([p[j] for p in lst]) for j in range(5)) + (np.concatenate(Ts),)
    allv = np.concatenate([p[0] for p in merged.values()])
    lo, hi = allv.min(0), allv.max(0)
    shift = np.array([-(lo[0] + hi[0]) / 2, -lo[1], -(lo[2] + hi[2]) / 2])
    for k in merged:
        merged[k] = (merged[k][0] + shift,) + merged[k][1:]
    return merged, hi - lo


def write(path, name, g, blob, merged):
    buf, views, accs = bytearray(), [], []

    def view(b, **kw):
        while len(buf) % 4:
            buf.append(0)
        views.append(dict({'buffer': 0, 'byteOffset': len(buf), 'byteLength': len(b)}, **kw))
        buf.extend(b)
        return len(views) - 1

    def acc(a, ct, ty, tg=None, **kw):
        kv = {'target': tg} if tg else {}
        accs.append(dict({'bufferView': view(a.tobytes(), **kv), 'componentType': ct, 'count': a.size if ty == 'SCALAR' else len(a), 'type': ty}, **kw))
        return len(accs) - 1

    # материалы и всё, на что они ссылаются (текстуры → картинки, сэмплеры)
    tex_map, img_map, smp_map = {}, {}, {}
    textures, images, samplers, materials = [], [], [], []
    used_ext = set()

    def tex(i):
        if i not in tex_map:
            t = dict(g['textures'][i])
            s = t.get('source')
            if s not in img_map:
                im = g['images'][s]
                v = g['bufferViews'][im['bufferView']]
                o = v.get('byteOffset', 0)
                images.append({'name': '%s_%d' % (name, len(images)), 'mimeType': im['mimeType'], 'bufferView': view(blob[o:o + v['byteLength']])})
                img_map[s] = len(images) - 1
            t['source'] = img_map[s]
            if 'sampler' in t:
                if t['sampler'] not in smp_map:
                    samplers.append(g['samplers'][t['sampler']])
                    smp_map[t['sampler']] = len(samplers) - 1
                t['sampler'] = smp_map[t['sampler']]
            t.pop('name', None)
            textures.append(t)
            tex_map[i] = len(textures) - 1
        return tex_map[i]

    def remap(d):
        if isinstance(d, dict):
            out = {}
            for k, v in d.items():
                if k == 'extensions':
                    used_ext.update(v)
                if isinstance(v, dict) and k.endswith('Texture') and 'index' in v:
                    v = dict(v)
                    v['index'] = tex(v['index'])
                    out[k] = remap(v) if 'extensions' in v else v
                    if 'extensions' in v:
                        out[k]['index'] = v['index']
                else:
                    out[k] = remap(v)
            return out
        if isinstance(d, list):
            return [remap(x) for x in d]
        return d

    prims = []
    for k, (V, Nn, Tg, U0, U1, T) in merged.items():
        mt = remap(g['materials'][k])
        materials.append(mt)
        V = V.astype('<f4')
        at = {'POSITION': acc(V, 5126, 'VEC3', 34962, min=V.min(0).tolist(), max=V.max(0).tolist()),
              'NORMAL': acc(Nn.astype('<f4'), 5126, 'VEC3', 34962), 'TANGENT': acc(Tg.astype('<f4'), 5126, 'VEC4', 34962),
              'TEXCOORD_0': acc(U0.astype('<f4'), 5126, 'VEC2', 34962), 'TEXCOORD_1': acc(U1.astype('<f4'), 5126, 'VEC2', 34962)}
        prims.append({'attributes': at, 'indices': acc(T.astype('<u4').ravel(), 5125, 'SCALAR', 34963), 'material': len(materials) - 1})
    while len(buf) % 4:
        buf.append(0)
    out = {'asset': {'version': '2.0', 'generator': 'kalit y3d_prepare',
                     'copyright': 'Y-3D, Modern Living Room Interior Scene (Fab Standard License); part extracted for Kalit renders only, do not redistribute'},
           'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'name': name, 'mesh': 0}],
           'meshes': [{'name': name, 'primitives': prims}], 'materials': materials, 'textures': textures, 'images': images,
           'accessors': accs, 'bufferViews': views, 'buffers': [{'byteLength': len(buf)}]}
    if samplers:
        out['samplers'] = samplers
    if used_ext:
        out['extensionsUsed'] = sorted(used_ext)
    js = json.dumps(out).encode()
    js += b' ' * (-len(js) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sIIII', b'glTF', 2, 28 + len(js) + len(buf), len(js), 0x4E4F534A) + js + struct.pack('<II', len(buf), 0x004E4942) + buf)


def views(folder, name, merged):
    """Сверху (лицо +z смотрит вниз картинки) и спереди (с +z) — чтобы проверить, куда смотрит предмет."""
    from PIL import Image, ImageDraw
    V = np.concatenate([p[0] for p in merged.values()])
    lo, hi = V.min(0), V.max(0)
    k = 300 / max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2], 1e-6)
    im = Image.new('L', (640, 340), 255)
    d = ImageDraw.Draw(im)
    for x, y, z in V[::max(1, len(V) // 60000)]:
        d.point((10 + (x - lo[0]) * k, 10 + (z - lo[2]) * k), 0)          # сверху: +z вниз
        d.point((330 + (x - lo[0]) * k, 330 - (y - lo[1]) * k), 0)       # спереди: смотрим с +z
    d.text((10, 320), 'top (+z down)', fill=0)
    d.text((330, 10), 'front (from +z)', fill=0)
    im.save(os.path.join(folder, name + '.png'))


def catalog(names):
    c = json.load(open(CATALOG, encoding='utf-8'))
    c = [m for m in c if not m['name'].startswith('y3d_')]
    for n in sorted(names):
        p = os.path.join(OUT, n, n + '.glb')
        c.append({'name': n, 'kind': 'gltf', 'path': p, 'mb': round(os.path.getsize(p) / 1e6, 1), 'textures': [],
                  'license': LICENSE, 'placeholder': False, 'item_dir': os.path.dirname(p), 'preview': None, 'derived_from': SRC})
    with open(CATALOG, 'w', encoding='utf-8') as fp:
        json.dump(c, fp, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    args = [a for a in sys.argv[1:]]
    info = '--info' in args
    vdir = args[args.index('--views') + 1] if '--views' in args else None
    only = [a for a in args if a in ITEMS]
    g, blob = read()
    done = []
    for name in only or ITEMS:
        roots, yaw = ITEMS[name][:2]
        merged, size = gather(g, blob, roots, yaw, ITEMS[name][2] if len(ITEMS[name]) > 2 else None)
        tris = sum(len(p[5]) for p in merged.values())
        print('%-22s ширина %.2f  глубина %.2f  высота %.2f м  %7d треуг.  материалов %d  доворот %d°' % (name, size[0], size[2], size[1], tris, len(merged), yaw), flush=True)
        if vdir:
            os.makedirs(vdir, exist_ok=True)
            views(vdir, name, merged)
        if info:
            continue
        d = os.path.join(OUT, name)
        os.makedirs(d, exist_ok=True)
        write(os.path.join(d, name + '.glb'), name, g, blob, merged)
        done.append(name)
    if done:
        have = [n for n in ITEMS if os.path.exists(os.path.join(OUT, n, n + '.glb'))]
        catalog(have)
        print('в каталоге y3d: %d' % len(have))
