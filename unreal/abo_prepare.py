# Kalit: мебель Amazon Berkeley Objects (CC BY 4.0) → чистые GLB для Unreal. Исходники в assets-inbox/abo только читаются.
# Что делает: имена узлов, мешей, материалов и карт приводит к имени модели (в исходниках там кавычки и коды),
# «запекает» повороты и масштаб узлов в вершины, палитровые PNG переводит в обычные RGB, картам мелких ваз хватает 2K,
# светильнику включает слабое свечение только там, где его карта свечения белая (плафоны). Цвет и рельеф не меняются.
# Запуск: python -I abo_prepare.py <assets-inbox/abo> <SourceModels/abo> [имена…]
import io
import json
import os
import struct
import sys
import numpy as np
from PIL import Image

SMALL = {'abo_vase_geo', 'abo_vases_totem', 'abo_vases_stoneware'}
GLOW = {'abo_pendant_eclipse': [0.45, 0.45, 0.45]}          # тёплый тон уже в самой карте; днём плафоны лишь чуть светятся


def read_glb(p):
    b = open(p, 'rb').read()
    assert b[:4] == b'glTF'
    n = struct.unpack('<I', b[12:16])[0]
    return json.loads(b[20:20 + n]), b[28 + n:]


def local(nd):
    if 'matrix' in nd:
        return np.array(nd['matrix'], float).reshape(4, 4).T
    x, y, z, w = nd.get('rotation', [0, 0, 0, 1])
    m = np.eye(4)
    m[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                          [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * np.array(nd.get('scale', [1, 1, 1]))
    m[:3, 3] = nd.get('translation', [0, 0, 0])
    return m


def mesh_world(g):
    """[(номер меша, мировая матрица)] по дереву узлов."""
    out = []

    def walk(i, m):
        m = m @ local(g['nodes'][i])
        if 'mesh' in g['nodes'][i]:
            out.append((g['nodes'][i]['mesh'], m))
        for c in g['nodes'][i].get('children', []):
            walk(c, m)
    for r in g['scenes'][g.get('scene', 0)]['nodes']:
        walk(r, np.eye(4))
    return out


def accessor(g, blob, i):
    a = g['accessors'][i]
    v = g['bufferViews'][a['bufferView']]
    n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
    dt = np.dtype({5126: '<f4', 5125: '<u4', 5123: '<u2', 5121: 'u1'}[a['componentType']])
    st = v.get('byteStride', dt.itemsize * n)
    raw = np.frombuffer(blob, 'u1', st * (a['count'] - 1) + dt.itemsize * n, v.get('byteOffset', 0) + a.get('byteOffset', 0))
    if st == dt.itemsize * n:
        return raw.view(dt).reshape(a['count'], n)
    k = np.lib.stride_tricks.as_strided(raw, (a['count'], dt.itemsize * n), (st, 1))
    return np.ascontiguousarray(k).view(dt).reshape(a['count'], n)


def load(p):
    """GLB → (V, N, UV, T, материал, карты-байты) в метрах, всё в одном меше."""
    g, blob = read_glb(p)
    Vs, Ns, Us, Ts, off = [], [], [], [], 0
    for mi, m in mesh_world(g):
        R = np.linalg.inv(m[:3, :3]).T
        for q in g['meshes'][mi]['primitives']:
            at = q['attributes']
            V = accessor(g, blob, at['POSITION']).astype(float) @ m[:3, :3].T + m[:3, 3]
            N = accessor(g, blob, at['NORMAL']).astype(float) @ R.T
            N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
            T = accessor(g, blob, q['indices']).reshape(-1, 3).astype(np.int64)
            if np.linalg.det(m[:3, :3]) < 0:
                T = T[:, ::-1]
            Vs.append(V), Ns.append(N), Us.append(accessor(g, blob, at['TEXCOORD_0']).astype(float)), Ts.append(T + off)
            off += len(V)
    assert len(g['materials']) == 1
    ims = []
    for im in g['images']:
        v = g['bufferViews'][im['bufferView']]
        o = v.get('byteOffset', 0)
        ims.append((im['mimeType'], blob[o:o + v['byteLength']]))
    return np.concatenate(Vs), np.concatenate(Ns), np.concatenate(Us), np.concatenate(Ts), g['materials'][0], [ims[t['source']] for t in g['textures']]


def write(p, name, V, N, U, T, mat, tex):
    buf, views, accs, images = bytearray(), [], [], []

    def view(b, **kw):
        while len(buf) % 4:
            buf.append(0)
        views.append(dict({'buffer': 0, 'byteOffset': len(buf), 'byteLength': len(b)}, **kw))
        buf.extend(b)
        return len(views) - 1

    def acc(a, ct, ty, tg, **kw):
        accs.append(dict({'bufferView': view(a.tobytes(), target=tg), 'componentType': ct, 'count': a.size if ty == 'SCALAR' else len(a), 'type': ty}, **kw))
        return len(accs) - 1
    V = V.astype('<f4')
    at = {'POSITION': acc(V, 5126, 'VEC3', 34962, min=V.min(0).tolist(), max=V.max(0).tolist()),
          'NORMAL': acc(N.astype('<f4'), 5126, 'VEC3', 34962), 'TEXCOORD_0': acc(U.astype('<f4'), 5126, 'VEC2', 34962)}
    ix = acc(T.astype('<u4').ravel(), 5125, 'SCALAR', 34963)
    pbr = mat['pbrMetallicRoughness']
    used = [('diff', pbr, 'baseColorTexture'), ('mr', pbr, 'metallicRoughnessTexture'), ('nor', mat, 'normalTexture')]
    m = {'name': name, 'alphaMode': 'OPAQUE', 'doubleSided': bool(mat.get('doubleSided')),
         'pbrMetallicRoughness': {'baseColorFactor': pbr.get('baseColorFactor', [1, 1, 1, 1]), 'metallicFactor': pbr.get('metallicFactor', 1), 'roughnessFactor': pbr.get('roughnessFactor', 1)}}
    if name in GLOW:
        used.append(('glow', mat, 'emissiveTexture'))
        m['emissiveFactor'] = GLOW[name]
    for key, where, slot in used:
        mime, b = tex[where[slot]['index']]
        im = Image.open(io.BytesIO(b))
        if im.mode != 'RGB' or (name in SMALL and im.width > 2048):
            im = im.convert('RGB')
            if name in SMALL and im.width > 2048:
                im = im.resize((2048, 2048), Image.LANCZOS)
            f = io.BytesIO()
            im.save(f, 'PNG')
            mime, b = 'image/png', f.getvalue()
        images.append({'name': '%s_%s' % (name, key), 'mimeType': mime, 'bufferView': view(b)})
        ref = {'index': len(images) - 1}
        (m['pbrMetallicRoughness'] if where is pbr else m)[slot] = ref
    while len(buf) % 4:
        buf.append(0)
    g = {'asset': {'version': '2.0', 'generator': 'kalit abo_prepare', 'copyright': 'Amazon Berkeley Objects (c) Amazon.com, CC BY 4.0, modified'},
         'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'name': name, 'mesh': 0}],
         'meshes': [{'name': name, 'primitives': [{'attributes': at, 'indices': ix, 'material': 0}]}], 'materials': [m],
         'textures': [{'name': i['name'], 'source': k, 'sampler': 0} for k, i in enumerate(images)], 'samplers': [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497}],
         'images': images, 'accessors': accs, 'bufferViews': views, 'buffers': [{'byteLength': len(buf)}]}
    js = json.dumps(g).encode()
    js += b' ' * (-len(js) % 4)
    with open(p, 'wb') as f:
        f.write(struct.pack('<4sIIII', b'glTF', 2, 28 + len(js) + len(buf), len(js), 0x4E4F534A) + js + struct.pack('<II', len(buf), 0x004E4942) + buf)


if __name__ == '__main__':
    SRC, OUT = sys.argv[1], sys.argv[2]
    ONLY = set(sys.argv[3:])
    os.makedirs(OUT, exist_ok=True)
    boxes = json.load(open(os.path.join(SRC, 'boxes.json'), encoding='utf-8'))
    for name in sorted(ONLY or boxes):
        geo = load(os.path.join(SRC, name, name + '.glb'))
        lo, hi = geo[0].min(0), geo[0].max(0)
        assert np.abs(lo - boxes[name]['min']).max() < 0.003 and np.abs(hi - boxes[name]['max']).max() < 0.003, (name, lo, hi)
        d = os.path.join(OUT, name)
        os.makedirs(d, exist_ok=True)
        write(os.path.join(d, name + '.glb'), name, *geo)
        print('%-26s %8d tris  %s  %.0f MB' % (name, len(geo[3]), (hi - lo).round(3), os.path.getsize(os.path.join(d, name + '.glb')) / 1e6), flush=True)
