# Kalit: разбирает папку assets-inbox — распаковывает архивы, находит модели и текстуры, пишет каталог.
# Ничего из архивов не запускает. Запуск: python -I inbox_prepare.py [папка-входящих]
import json
import os
import subprocess
import sys
import zipfile

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
INBOX = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', 'assets-inbox'))
UNP = os.path.join(INBOX, '_unpacked')
WINRAR = r'C:\Program Files\WinRAR\WinRAR.exe'
MODEL = {'.fbx': 'fbx', '.obj': 'obj', '.glb': 'gltf', '.gltf': 'gltf', '.max': 'max', '.blend': 'blend', '.3ds': '3ds'}
TEX = {'.jpg', '.jpeg', '.png', '.tif', '.tiff', '.tga', '.exr', '.bmp'}
ARCH = {'.zip', '.rar', '.7z'}


# лицензия по папке: что не подтверждено — временная модель (placeholder), в кадры для публикации не идёт
LICENSE = {'polyhaven': ('CC0 (Poly Haven)', False), 'fab': ('Fab Standard License', False),
           'abo': ('CC BY 4.0 (Amazon Berkeley Objects) — указать автора, строка в abo/README.md', False),
           'telegram': ('не подтверждена: похоже на платные модели 3dsky, выложенные без разрешения', True)}


def safe_name(s):
    return ''.join(c if c.isalnum() or c in '-_' else '_' for c in s)[:60].strip('_') or 'model'


def unzip(path, dest):
    with zipfile.ZipFile(path) as z:
        for info in z.infolist():
            name = info.filename
            for enc in ('cp866',):        # русские имена в zip из Windows
                try:
                    if not info.flag_bits & 0x800:
                        name = info.filename.encode('cp437').decode(enc)
                except Exception:
                    pass
            target = os.path.abspath(os.path.join(dest, name))
            if not target.startswith(os.path.abspath(dest) + os.sep):    # защита от «../» в архиве
                continue
            if info.is_dir():
                os.makedirs(target, exist_ok=True)
                continue
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with z.open(info) as src, open(target, 'wb') as out:
                out.write(src.read())


def unpack(path, dest):
    os.makedirs(dest, exist_ok=True)
    ext = os.path.splitext(path)[1].lower()
    if ext == '.zip':
        unzip(path, dest)
    elif os.path.exists(WINRAR):            # rar / 7z — WinRAR только распаковывает (x), без запуска содержимого
        subprocess.run([WINRAR, 'x', '-ibck', '-y', '-o+', path, dest + os.sep], check=False, timeout=900)
    else:
        print('не могу распаковать (нет WinRAR):', path)


def main():
    os.makedirs(UNP, exist_ok=True)
    for root, _, files in os.walk(INBOX):
        if os.path.abspath(root).startswith(UNP):
            continue
        for f in files:
            p = os.path.join(root, f)
            if os.path.splitext(f)[1].lower() in ARCH:
                dest = os.path.join(UNP, safe_name(os.path.splitext(f)[0]))
                if not os.path.exists(dest):
                    print('распаковка:', f)
                    unpack(p, dest)
    for _ in range(2):                       # архивы внутри архивов
        for root, _, files in os.walk(UNP):
            for f in files:
                if os.path.splitext(f)[1].lower() in ARCH:
                    p = os.path.join(root, f)
                    dest = os.path.join(root, safe_name(os.path.splitext(f)[0]) + '_x')
                    if not os.path.exists(dest):
                        unpack(p, dest)
    models = []
    for root, _, files in os.walk(INBOX):
        for f in files:
            kind = MODEL.get(os.path.splitext(f)[1].lower())
            if not kind:
                continue
            p = os.path.join(root, f)
            texd = []
            for r2, _, f2 in os.walk(root):
                texd += [os.path.join(r2, x) for x in f2 if os.path.splitext(x)[1].lower() in TEX]
                if len(texd) > 200:
                    break
            models.append({'name': safe_name(os.path.splitext(f)[0]), 'kind': kind, 'path': p,
                           'mb': round(os.path.getsize(p) / 1e6, 1), 'textures': sorted(texd)[:200]})
    # один предмет часто лежит в нескольких форматах и версиях (V-Ray / Corona) — для Unreal берём одну:
    # fbx > gltf > obj, версия без «vray» предпочтительнее. Предмет = папка верхнего уровня
    # (для telegram/ и polyhaven/ — их подпапка), имя модели = имя этой папки.
    rank = {'fbx': 0, 'gltf': 1, 'obj': 2, '3ds': 3, 'blend': 4, 'max': 5}
    best = {}
    for m in models:
        parts = os.path.relpath(m['path'], INBOX).split(os.sep)
        if parts[0] == '_unpacked' or parts[0] in ('telegram', 'polyhaven', 'abo'):
            key = os.sep.join(parts[:2]) if len(parts) > 2 else parts[0]
        else:
            key = parts[0] if len(parts) > 1 else os.path.splitext(parts[0])[0]
        m['license'], m['placeholder'] = LICENSE.get(parts[0], ('не подтверждена', True))
        m['name'] = safe_name(key.split(os.sep)[-1]) if len(parts) > 2 else m['name']
        score = (rank[m['kind']], 'vray' in m['path'].lower(), len(m['path']))
        m['item_dir'] = os.path.join(INBOX, key) if os.path.isdir(os.path.join(INBOX, key)) else os.path.dirname(m['path'])
        if key not in best or score < best[key][0]:
            best[key] = (score, m)
    chosen = sorted((v[1] for v in best.values()), key=lambda m: m['path'])
    # карты часто лежат в соседней папке архива (Export/ и Textures/) — собираем по всей папке предмета
    for m in chosen:
        texd = []
        for r2, _, f2 in os.walk(m['item_dir']):
            texd += [os.path.join(r2, x) for x in f2 if os.path.splitext(x)[1].lower() in TEX]
        m['textures'] = sorted(texd)[:400]
    # превью 3dsky лежит рядом — для каталога
    for m in chosen:
        root = os.path.dirname(m['path'])
        m['preview'] = next((t for t in m['textures'] if os.path.basename(t).lower().split('.')[0] in
                             (m['name'].lower(), 'preview', 'render') or os.path.dirname(t) == root and
                             os.path.getsize(t) > 50000 and t.lower().endswith('.jpg')), None)
    # предметы, вырезанные y3d_prepare.py из сцены Y-3D (лежат в проекте Unreal, а не во входящих), — сохраняем,
    # а саму сцену целиком (fab/…/modernlivingroom.glb, 1540 мешей) в каталог не берём
    old = os.path.join(INBOX, 'catalog.json')
    keep = [m for m in json.load(open(old, encoding='utf-8')) if m['name'].startswith('y3d_')] if os.path.exists(old) else []
    chosen = [m for m in chosen if not m['path'].lower().endswith('modernlivingroom.glb')] + keep
    with open(os.path.join(INBOX, 'catalog.json'), 'w', encoding='utf-8') as fp:
        json.dump(chosen, fp, ensure_ascii=False, indent=1)
    ok = [m for m in chosen if m['kind'] in ('fbx', 'gltf', 'obj')]
    need = [m for m in chosen if m['kind'] not in ('fbx', 'gltf', 'obj')]
    lines = ['# Каталог моделей', '', 'Готово к Unreal: %d · нужна конвертация: %d' % (len(ok), len(need)), '',
             '| Модель | Формат | МБ | Текстур | Лицензия | Временная |', '|---|---|---|---|---|---|']
    lines += ['| %s | %s | %s | %d | %s | %s |' % (m['name'], m['kind'], m['mb'], len(m['textures']), m['license'], 'да' if m['placeholder'] else '') for m in chosen]
    if need:
        lines += ['', 'Форматы `max` — нужен 3ds Max, `blend` — Blender, `3ds` — Blender.']
    with open(os.path.join(INBOX, 'catalog.md'), 'w', encoding='utf-8') as fp:
        fp.write('\n'.join(lines) + '\n')
    print('моделей: %d, готово к Unreal: %d, нужна конвертация: %d' % (len(chosen), len(ok), len(need)))


main()
