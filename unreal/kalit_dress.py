# Kalit: «оживляет» сцену ассетами из Fab — деревья, кусты, трава, машины, люди, фонари, лавочки.
# Ассеты ищутся сами по названиям в любом месте проекта (/Game, кроме /Game/Kalit).
# Повторный запуск безопасен: всё, что скрипт ставил раньше (тег kalit_dress), удаляется и ставится заново.
# Запуск: Tools → Execute Python Script… → этот файл (или из командной строки, как kalit_scene.py).

import math
import os
import random
import unreal

CM = 100.0
AUTO = bool(os.environ.get('KALIT_AUTO'))
actors_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
level_sub = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
rnd = random.Random(2026)
log = []


def say(msg):
    log.append(msg)
    unreal.log('[Kalit] ' + msg)


# ---------- поиск ассетов ----------
GROUPS = {
    # фонари первыми: в «street_lamp» есть подстрока «tree»
    'lamp': ('streetlight', 'street_light', 'streetlamp', 'street_lamp', 'lamppost', 'lamp_post', 'lightpole', 'light_pole', 'lamp'),
    'tree': ('tree', 'hornbeam', 'birch', 'oak', 'maple', 'pine', 'linden', 'poplar', 'acer', 'betula',
             'quercus', 'tilia', 'platanus', 'sycamore', 'elm', 'ash_', 'beech', 'chestnut', 'cypress', 'spruce'),
    'shrub': ('shrub', 'bush', 'hedge', 'boxwood', 'buxus', 'juniper', 'privet'),
    'grass': ('grass', 'flower', 'fern', 'clover', 'dandelion', 'groundcover', 'ground_cover', 'weed', 'lavender'),
    'car': ('car', 'vehicle', 'sedan', 'suv', 'hatchback', 'taxi', 'coupe', 'pickup'),
    'person': ('person', 'people', 'human', 'pedestrian', 'woman', 'man_', '_man', 'girl', 'boy', 'walking', 'standing'),
    'bench': ('bench',),
}
SKIP = ('lod', 'impostor', 'billboard', 'collision', 'proxy', '_ui', 'icon', 'decal', 'atlas', 'interior', 'wheel', 'door')


def find_assets():
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    found = {g: [] for g in GROUPS}
    for ad in reg.get_assets_by_path('/Game', recursive=True):
        path = str(ad.package_name)
        if path.startswith('/Game/Kalit') or path.startswith('/Game/Developers'):
            continue
        cls = str(ad.asset_class_path.asset_name) if hasattr(ad, 'asset_class_path') else str(ad.asset_class)
        if cls not in ('StaticMesh', 'SkeletalMesh', 'Blueprint'):
            continue
        name = (path.lower() + '/' + str(ad.asset_name).lower())
        leaf = str(ad.asset_name).lower()
        if any(s in leaf.replace('_lod0', '') for s in SKIP):   # «…_LOD0» — это сам меш, а не лишний LOD
            continue
        for g, keys in GROUPS.items():
            if any(k in name for k in keys):
                # у машин и людей берём «целые» объекты: Blueprint или скелетный меш важнее статического
                found[g].append((path + '.' + str(ad.asset_name), cls))
                break
    return found


def height_of(asset):
    try:
        if isinstance(asset, unreal.StaticMesh):
            b = asset.get_bounds()
            return b.box_extent.z * 2
        if isinstance(asset, unreal.SkeletalMesh):
            b = asset.get_bounds()
            return b.box_extent.z * 2
    except Exception:
        pass
    return None


def load_group(items, lo=None, hi=None, limit=12):
    """Загружает ассеты группы; фильтр по высоте (см), чтобы, например, «дерево» не оказалось листком."""
    out = []
    for p, cls in items:
        a = unreal.load_asset(p)
        if not a:
            continue
        h = height_of(a)
        if h is not None and ((lo and h < lo) or (hi and h > hi)):
            continue
        out.append(a)
        if len(out) >= limit:
            break
    return out


# ---------- где можно ставить ----------
def block_boxes():
    boxes = []
    for a in actors_sub.get_all_level_actors():
        if a.get_actor_label().startswith('Kalit_Block_'):
            parts = []

            def walk(x):
                for c in x.get_attached_actors():
                    parts.append(c)
                    walk(c)
            walk(a)
            if not parts:
                continue
            origin, ext = unreal.GameplayStatics.get_actor_array_bounds(parts, False)
            boxes.append((origin.x - ext.x - 300, origin.y - ext.y - 300, origin.x + ext.x + 300, origin.y + ext.y + 300))
    return boxes


# дороги и парковка (метры сайта → см): x → X, z → Y
ROADS = [(0, 44, 340, 14), (-82, 0, 14, 340), (-2, 33, 110, 7)]


def on_road(x, y, pad=150):
    for cx, cz, w, d in ROADS:
        if abs(x - cx * CM) < w * CM / 2 + pad and abs(y - cz * CM) < d * CM / 2 + pad:
            return True
    return False


def in_blocks(x, y, boxes):
    return any(x0 < x < x1 and y0 < y < y1 for x0, y0, x1, y1 in boxes)


# ---------- расстановка ----------
def place(asset, x, y, yaw=None, scale=1.0, z=0.0):
    a = actors_sub.spawn_actor_from_object(asset, unreal.Vector(x, y, z),
                                           unreal.Rotator(roll=0, pitch=0, yaw=rnd.uniform(0, 360) if yaw is None else yaw))
    if not a:
        return None
    a.set_actor_scale3d(unreal.Vector(scale, scale, scale))
    a.set_folder_path('Kalit/Dressing')
    tags = list(a.tags)
    tags.append('kalit_dress')
    a.tags = tags
    return a


def clear_old():
    n = 0
    for a in list(actors_sub.get_all_level_actors()):
        if a.actor_has_tag('kalit_dress'):
            actors_sub.destroy_actor(a)
            n += 1
    if n:
        say('убрано старое оформление: %d' % n)


def dress():
    found = find_assets()
    say('найдено в проекте: ' + ', '.join('%s %d' % (g, len(v)) for g, v in found.items()))
    boxes = block_boxes()
    trees = load_group(found['tree'], lo=300)
    shrubs = load_group(found['shrub'], lo=30, hi=400)
    grass = load_group(found['grass'], hi=150)
    cars = load_group(found['car'], lo=100, hi=400, limit=8)
    people = load_group(found['person'], lo=120, hi=220, limit=10)
    lamps = load_group(found['lamp'], lo=300, hi=1400, limit=3)
    benches = load_group(found['bench'], hi=200, limit=3)
    count = {}

    def put(group, assets, x, y, road_ok=False, **kw):
        if assets and not in_blocks(x, y, boxes) and (road_ok or not on_road(x, y, 40)):
            if place(rnd.choice(assets), x, y, **kw):
                count[group] = count.get(group, 0) + 1

    # аллеи деревьев вдоль улиц (по обе стороны) и вдоль боковой улицы
    for x in range(-16000, 16001, 1100):
        for y in (5550, 6300):
            put('деревья', trees, x + rnd.uniform(-150, 150), y + rnd.uniform(-60, 60), scale=rnd.uniform(0.85, 1.15))
    for y in range(-16000, 16001, 1100):
        for x in (-9400, -7000):
            put('деревья', trees, x + rnd.uniform(-60, 60), y + rnd.uniform(-150, 150), scale=rnd.uniform(0.85, 1.15))
    # группы деревьев за домами
    for _ in range(45):
        x, y = rnd.uniform(-14000, 14000), rnd.uniform(-9000, -2600)
        if not on_road(x, y):
            put('деревья', trees, x, y, scale=rnd.uniform(0.8, 1.25))
    # кусты по краю двора и у домов
    for _ in range(160):
        side = rnd.random()
        if side < 0.5:
            x, y = rnd.uniform(-7500, 7300), rnd.choice((-2900, 3300)) + rnd.uniform(-120, 120)
        else:
            x, y = rnd.choice((-7700, 7300)) + rnd.uniform(-120, 120), rnd.uniform(-2900, 3300)
        if not on_road(x, y, 60):
            put('кусты', shrubs, x, y, scale=rnd.uniform(0.8, 1.3))
    # трава и цветы — пятнами на газоне вокруг двора
    for _ in range(260):
        x, y = rnd.uniform(-12000, 12000), rnd.uniform(-9000, 3300)
        if not on_road(x, y, 60) and not (-7500 < x < 7300 and -2900 < y < 3300):
            put('трава', grass, x, y, scale=rnd.uniform(0.8, 1.4))
    # машины на парковке (места как на сайте) и несколько на улице
    if cars:
        for i, xm in enumerate(range(-5200, 4900, 320)):
            if rnd.random() < 0.65:
                put('машины', cars, xm + 160, 3300, road_ok=True, yaw=90 + rnd.choice((0, 180)) + rnd.uniform(-2, 2))
        for xm in (-12000, -6500, 1500, 9000, 14000):
            put('машины', cars, xm, 4400 + rnd.choice((-180, 180)), road_ok=True, yaw=rnd.choice((0, 180)))
    # люди во дворе и на тротуарах
    for _ in range(26):
        if rnd.random() < 0.6:
            x, y = rnd.uniform(-7000, 7000), rnd.uniform(-2500, 2600)
        else:
            x, y = rnd.uniform(-14000, 14000), rnd.choice((5300, 2650))
        put('люди', people, x, y, road_ok=True)
    # фонари вдоль улицы и двора, лавочки во дворе
    for x in range(-15500, 15501, 1800):
        put('фонари', lamps, x, 5400, yaw=-90)
        put('фонари', lamps, x + 900, 2700, road_ok=True, yaw=90)
    for x in range(-6600, 6601, 2200):
        put('фонари', lamps, x, -2700, yaw=-90)
        put('лавочки', benches, x + 600, 2500, yaw=180)
    say('поставлено: ' + (', '.join('%s %d' % kv for kv in count.items()) or 'ничего — ассетов из Fab в проекте нет'))


level_sub.load_level('/Game/Kalit/Kalit')
clear_old()
dress()
level_sub.save_current_level()
say('готово, уровень сохранён')
report = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), 'kalit_dress_report.txt')
with open(report, 'w', encoding='utf-8') as fp:
    fp.write('\n'.join(log))
if AUTO:
    unreal.SystemLibrary.quit_editor()
else:
    unreal.EditorDialog.show_message('Kalit', '\n'.join(log), unreal.AppMsgType.OK)
