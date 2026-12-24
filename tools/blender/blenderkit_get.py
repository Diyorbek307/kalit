# -*- coding: utf-8 -*-
"""Бесплатные модели BlenderKit без входа. python -I blenderkit_get.py папка "запрос@начало_id" …   (файлы .blend открывать только с --disable-autoexec)"""
import json, urllib.request, urllib.parse, sys, os, uuid, re
from concurrent.futures import ThreadPoolExecutor
out = sys.argv[1]; sys.stdout.reconfigure(encoding='utf-8'); SC = str(uuid.uuid4())
G = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60)
def f(k):
    q, i = k.split('@')
    for t in ('model', 'material'):
        r = json.load(G('https://www.blenderkit.com/api/v1/search/?query=' + urllib.parse.quote(q + ' asset_type:' + t + ' is_free:true order:-score').replace('%20', '+') + '&page_size=60&dict_parameters=1'))
        for a in r['results']:
            if a['assetBaseId'].startswith(i):
                fs = {x['fileType']: x for x in a['files']}; want = next((fs[n] for n in ('resolution_4K', 'blend') if n in fs), None)
                if not want: return k, 'нет файла', list(fs)
                u = json.load(G(want['downloadUrl'] + '?scene_uuid=' + SC))['filePath']; d = os.path.join(out, i + '_' + re.sub(r'\W+', '_', a['name'])[:40]); os.makedirs(d, exist_ok=True); p = os.path.join(d, 'a.blend'); n = 0
                with G(u) as s, open(p, 'wb') as o:
                    while b := s.read(1 << 20): o.write(b); n += len(b)
                json.dump(dict(name=a['name'], author=a['author'].get('fullName'), license=a['license'], id=a['assetBaseId'], file=want['fileType']), open(os.path.join(d, 'info.json'), 'w', encoding='utf-8'), ensure_ascii=False)
                return a['name'], a['license'], want['fileType'], round(n / 1e6), 'МБ'
    return k, 'не найдено'
def g(k):
    try: return f(k)
    except Exception as e: return k, repr(e)[:200]
with ThreadPoolExecutor(4) as p:
    for r in p.map(g, sys.argv[2:]): print(*r, flush=True)
