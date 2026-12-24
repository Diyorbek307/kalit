# Kalit v9: квартира целиком — к кухне-гостиной v8 добавлены прихожая, ванная и спальня (gen_interior_v9.py),
# мебель ABO / Fab / Blender (assets-inbox), свет и камеры комнат. Вызывается из kalit_interior.build() при KALIT_V9=1.
# KALIT_V9_ROOM: living | bed | wet (ванная + прихожая) — у каждой комнаты свой уровень: в 6 ГБ видеопамяти вся квартира не влезает.
# План (метры, как SM_Shell): гостиная x 0…6, z 0…5; прихожая x 3.4…6.0, z −2.3…−0.2; ванная x 1.0…3.2, z −2.3…−0.2;
# спальня x 6.2…9.2, z 0…5, окно в пол на стене z = 5.
import glob
import json
import math
import os

import unreal

K = {}          # глобалы kalit_interior
INBOX = r'C:\Users\USER\Desktop\IT и программирование\Стартапы\buildings\assets-inbox'
HERE = os.path.dirname(os.path.abspath(__file__))


def say(s):
    K['say']('v9: ' + s)


# ---------------------------------------------------------------- материалы v9 (4K-сканы Poly Haven, CC0)
def materials(mats):
    M, FAB = K['interior_master'](), K['fabric_master']()
    mi, srgb, scan, fab_scan, tex = K['mi'], K['srgb'], K['scan'], K['fab_scan'], K['tex']
    one = unreal.LinearColor(1, 1, 1, 1)
    base = {'Diffuse': tex('white_plaster_02_diff_1k.jpg'), 'Normal': tex('white_plaster_02_nor_gl_1k.jpg', 'normal'),
            'Rough': tex('v7_smudge_rough.jpg', 'mask')}

    def plain(name, color, r0, r1, tile=0.6, **kw):
        sc = {'DiffuseAmount': 0.0, 'RoughMin': r0, 'RoughMax': r1, 'NormalStrength': 0.0, 'TileSize': tile}
        sc.update(kw)
        return mi(name, M, base, sc, {'Tint': srgb(color)})

    def surf(name, sid, tile, r0, r1, ns, tint=None, amount=1.0):
        t = scan(sid)
        if not t:
            say('СБОЙ: нет скана ' + sid)
            return plain(name, '#D8D6D2', r0, r1)
        return mi(name, M, {k: t[k] for k in ('Diffuse', 'Normal', 'Rough')},
                  {'TileSize': tile, 'DiffuseAmount': amount, 'RoughMin': r0, 'RoughMax': r1, 'NormalStrength': ns},
                  {'Tint': srgb(tint) if tint else one})

    def cloth(name, sid, color, tile, ns, var, c=0.8):
        maps = fab_scan(sid)
        if not maps:
            return plain(name, color, 0.85, 0.95)
        return mi(name, FAB, maps, {'TileSize': tile, 'NormalStrength': ns, 'VarAmount': var, 'Cloth': c}, {'Tint': srgb(color)})

    out = {
        # стена ванной: длинная белая плитка (шов в скане), пол — крупный керамогранит «под камень»
        'tile_wall': surf('V9_TileWall', 'long_white_tiles', 1.2, 0.08, 0.35, 0.9),
        'tile_floor': surf('V9_TileFloor', 'granite_tile', 1.6, 0.3, 0.6, 0.8),
        'tile_floor_bath': surf('V9_TileFloorBath', 'granite_tile', 1.2, 0.35, 0.65, 0.9, tint='#8C8A86'),
        'marble': surf('V9_Marble', 'marble_01', 1.0, 0.1, 0.3, 0.5),
        'switch_frame': plain('V9_SwitchFrame', '#1E1F21', 0.45, 0.6, 0.3),
        'switch_gap': plain('V9_SwitchGap', '#050506', 0.7, 0.9),
        'socket_hole': plain('V9_SocketHole', '#020202', 0.9, 1.0),
        'spot_lens': plain('V9_SpotLens', '#FFF1DC', 0.2, 0.3, Emissive=float(os.environ.get('KALIT_V9_SPOTGLOW', 2.0))),
        'mirror': plain('V9_Mirror', '#E9ECEE', 0.0, 0.03, Metallic=1.0),
        'mirror_led': plain('V9_MirrorLed', '#FFE9CF', 0.5, 0.6, Emissive=float(os.environ.get('KALIT_V9_MIRRORGLOW', 6.0))),
        'chrome': plain('V9_Chrome', '#DADDE0', 0.04, 0.1, Metallic=1.0),
        'steel_brushed': plain('V9_SteelBrushed', '#B4B6B8', 0.25, 0.4, Metallic=1.0),
        'black_metal': plain('V9_BlackMetal', '#1A1B1D', 0.35, 0.55),
        'rubber_grey': plain('V9_Rubber', '#3A3B3D', 0.7, 0.85),
        'ceramic_gloss': plain('V9_CeramicGloss', '#F2F1EE', 0.04, 0.12),
        'seat_white': plain('V9_SeatWhite', '#EEEDEA', 0.2, 0.3),
        'cardboard': plain('V9_Cardboard', '#9A7A58', 0.8, 0.9),
        'coat_camel': cloth('V9_CoatCamel', 'knitted_fleece', '#A88461', 0.25, 0.6, 0.5),
        'coat_charcoal': cloth('V9_CoatCharcoal', 'knitted_fleece', '#3A3B3E', 0.25, 0.6, 0.5),
        'leather_white': plain('V9_LeatherWhite', '#E6E3DD', 0.45, 0.6),
        'leather_black': plain('V9_LeatherBlack', '#18181A', 0.35, 0.5),
        'sole_white': plain('V9_SoleWhite', '#E9E7E2', 0.7, 0.85),
        'sole_black': plain('V9_SoleBlack', '#111112', 0.6, 0.8),
        'coir': cloth('V9_Coir', 'rough_linen', '#6E5A44', 0.2, 1.4, 0.9),
        'terry': cloth('V9_Terry', 'terry_cloth', '#EDEBE6', 0.35, 1.2, 0.5),
        'terry_sage': cloth('V9_TerrySage', 'terry_cloth', '#9AA393', 0.35, 1.2, 0.5),
        'towel_terry': cloth('V9_TowelTerry', 'terry_cloth', '#E9E6E0', 0.35, 1.2, 0.5),
        'towel_white': cloth('V9_TowelWhite', 'terry_cloth', '#F1F0EC', 0.35, 1.2, 0.5),
        'linen_curtain_bed': cloth('V9_CurtainBed', 'rough_linen', '#B9AE9E', 0.6, 0.8, 0.5),
        'bed_linen': cloth('V9_BedLinen', 'rough_linen', '#E7E3DB', 0.5, 0.9, 0.6),
        'throw_wool': cloth('V9_ThrowWool', 'knitted_fleece', '#8C8274', 0.4, 1.0, 0.6),
        'bottle_amber': plain('V9_BottleAmber', '#3A1C08', 0.03, 0.08),
        'water': plain('V9_Water', '#C8D4D8', 0.0, 0.02),
        'opal_glass': plain('V9_OpalGlass', '#FFF4E6', 0.25, 0.35, Emissive=float(os.environ.get('KALIT_V9_OPAL', 1.2))),
        'brass_brushed': mats.get('brass'),
        'oak_natural': mats.get('oak'),
        'plaster_art': surf('V9_PlasterArt', 'white_stucco', 0.6, 0.85, 0.95, 1.6, tint='#E9E5DD', amount=0.0),
        'ceramic_white': mats.get('ceramic_white'),
    }
    out['glass_clear'] = mats.get('glass')
    out['seal_clear'] = mats.get('glass')
    out['tile_insert'] = out['tile_floor_bath']
    out['led_warm'] = out['spot_lens']
    mats.update({k: v for k, v in out.items() if v})
    say('материалов: %d' % len(out))


# ---------------------------------------------------------------- импорт
def import_glb(path, dest, assign_mats=None):
    if not os.path.exists(path):
        say('СБОЙ: нет файла ' + path)
        return []
    ms = K['import_gltf'](path, dest)
    if assign_mats is not None:
        for m in ms:
            K['assign'](m, assign_mats)
    return ms


def entry(ms):
    bb = [K['bounds'](m) for m in ms]
    return {'meshes': [m.get_path_name() for m in ms],
            'min_cm': [min(getattr(b[0], k) for b in bb) for k in 'xyz'],
            'max_cm': [max(getattr(b[1], k) for b in bb) for k in 'xyz']}


def lib_place(ms, F, x, z, y=0.0, face=(0, 1), height=None, length=None, label='V9', mat_all=None, yaw=0.0):
    """Модель «по габаритам»: низ на пол (+y), центр габаритов в (x, z); масштаб — по высоте или по длинной стороне плана."""
    if not ms:
        return []
    e = entry(ms)
    scale = 1.0
    ext = [e['max_cm'][i] - e['min_cm'][i] for i in range(3)]
    if length:
        scale = length * 100.0 / max(ext[0], ext[1])
        height = None
    acts = K['put_lib'](e, F, x, z, y=y, face=face, yaw=yaw, scale=scale, height_m=height, label=label)
    if mat_all is not None:
        for a in acts:
            c = a.static_mesh_component
            for i in range(c.get_num_materials()):
                c.set_material(i, mat_all)
    say('%s: %d мешей, габарит %s см, масштаб %.4f' % (label, len(ms), [round(v * (scale if not height else height * 100 / ext[2])) for v in ext],
                                                     scale if not height else height * 100 / ext[2]))
    return acts


def snap(acts, F, axis, value, side):
    """Сдвигает модель так, чтобы её габарит по оси плана axis ('x' | 'z') упёрся в value: side 'max' или 'min' (стена)."""
    if not acts:
        return
    i, sg = F.ax[axis]
    lo, hi = 1e18, -1e18
    for a in acts:
        o, e = a.get_actor_bounds(False)
        c, ex = [o.x, o.y, o.z][i], [e.x, e.y, e.z][i]
        p0, p1 = sorted(((c - ex) * sg / 100.0, (c + ex) * sg / 100.0))
        lo, hi = min(lo, p0), max(hi, p1)
    d = value - (hi if side == 'max' else lo)
    for a in acts:
        L = a.get_actor_location()
        v = [L.x, L.y, L.z]
        v[i] += sg * d * 100.0
        a.set_actor_location(unreal.Vector(*v), False, False)
    say('прижато по %s к %.2f (сдвиг %.3f м)' % (axis, value, d))


def plan_bounds(acts, F):
    """Габарит актёров в координатах плана: {'x': (min, max), 'y': …, 'z': …}, метры (y от пола)."""
    out = {}
    for axis in ('x', 'y', 'z'):
        i, sg = F.ax[axis]
        lo, hi = 1e18, -1e18
        for a in acts:
            o, e = a.get_actor_bounds(False)
            c, ex = [o.x, o.y, o.z][i], [e.x, e.y, e.z][i]
            if axis == 'y':
                c -= K['FLOOR_Z'] if i == 2 else 0.0
            p0, p1 = sorted(((c - ex) * sg / 100.0, (c + ex) * sg / 100.0))
            lo, hi = min(lo, p0), max(hi, p1)
        out[axis] = (round(lo, 3), round(hi, 3))
    return out


def own_place(ms, F, x, z, y=0.0, face=(0, 1), label='V9'):
    """Модель из Blender, собранная «на месте»: стена на z = 0, пол y = 0, лицо +z — ставим по её началу координат."""
    out = []
    for i, m in enumerate(ms):
        out.append(K['put'](m, F, x, z, y=y, face=face, label='%s_%d' % (label, i) if len(ms) > 1 else label))
    return out


def spot(F, label, x, z, y=2.76, intensity=3.0, cone=40.0, temp=3000.0, target=None):
    """Встроенный спот: SpotLight вниз (2700–3000 K) с мягким краем."""
    L = K['light'](unreal.SpotLight, label, F.vec(x, y, z), unreal.Rotator(roll=0, pitch=-90, yaw=0),
                   intensity=intensity, outer_cone_angle=cone, inner_cone_angle=cone * 0.35, source_radius=2.5,
                   attenuation_radius=600.0, use_temperature=True, temperature=temp)
    return L


def point(F, label, x, y, z, intensity, radius=4.0, temp=2800.0, att=500.0):
    return K['light'](unreal.PointLight, label, F.vec(x, y, z), unreal.Rotator(), intensity=intensity, source_radius=radius,
                      attenuation_radius=att, use_temperature=True, temperature=temp)


def rect(F, label, x, y, z, face, w, h, intensity, temp=3500.0):
    """Плоский свет лицом в направлении face=(fx, fz) плана (LED зеркала)."""
    return K['light'](unreal.RectLight, label, F.vec(x, y, z), unreal.Rotator(roll=0, pitch=0, yaw=F.look((0, 0), face)),
                      intensity=intensity, source_width=w, source_height=h, attenuation_radius=400.0,
                      use_temperature=True, temperature=temp)


# ---------------------------------------------------------------- сборка
def run(g, F, mats, gen, living_actors):
    K.update(g)
    room = os.environ.get('KALIT_V9_ROOM', 'living')
    actors_sub = K['actors_sub']
    materials(mats)
    # свои модели v9 (всегда переимпорт: генератор их меняет)
    src = os.path.join(K['PROJ'], 'SourceModels', 'interior_v9')
    v9 = {}
    for p in sorted(glob.glob(os.path.join(src, '*.gltf'))):
        name = os.path.splitext(os.path.basename(p))[0]
        K['REIMPORT'].add(name)
        ms = K['import_gltf'](p, '/Game/Interior/Gen9/' + name)
        if not ms:
            say('СБОЙ: не импортирован ' + name)
            continue
        v9[name] = ms[0]
        say('%s: %s' % (name, ', '.join(K['assign'](ms[0], mats))))
    for name in ('V9_Rooms', 'V9_HallWardrobe', 'V9_BedWardrobe', 'V9_HallDecor', 'V9_BathDecor', 'V9_BedDecor'):
        if name in v9:
            K['put'](v9[name], F, 0, 0, label=name)

    if room != 'living':           # в чужой комнате мебель гостиной не видна (двери закрыты) — не грузим её в видеопамять
        n = 0
        for a in living_actors:
            try:
                a.destroy_actor()
                n += 1
            except Exception:
                pass
        say('гостиная убрана: %d актёров' % n)

    BV9 = os.path.join(INBOX, 'blender_v9')
    ABO = lambda n: os.path.join(INBOX, 'abo', n, n + '.glb')
    imp = lambda name, path, am=None: import_glb(path, '/Game/Interior/V9Lib/' + name, am)

    # ---------- ванная: тумба с двумя раковинами на стене z = −0.2, душ в углу x 1.0…2.0 / z −2.3…−1.3, унитаз у стены z = −2.3
    if room in ('wet', 'all'):
        van = imp('vanity_double', os.path.join(INBOX, 'fab', 'vanity_double_3dshowdown', 'bathroom_furniture.fbx'))
        if van:
            acts = lib_place(van, F, 1.75, -0.2 - 0.27, face=(0, -1), length=float(os.environ.get('KALIT_V9_VANITY_W', 1.2)), label='Vanity')
            snap(acts, F, 'z', -0.2, 'max')
            say('тумба в плане: %s' % plan_bounds(acts, F))
            for a in acts:          # материалы Fab-модели без текстур: дуб, белая керамика, хром, зеркало
                c = a.static_mesh_component
                for i, sm in enumerate(c.static_mesh.static_materials):
                    n = str(sm.material_slot_name).lower()
                    key = 'oak' if 'wood' in n else 'marble' if 'tile' in n else None
                    if n.endswith('005'):
                        key = 'chrome'
                    elif n.endswith('006'):
                        key = 'mirror'
                    if key and key in mats:
                        c.set_material(i, mats[key])
                    say('тумба: слот %s → %s' % (n, key))
        say('унитаз в плане: %s' % plan_bounds(own_place(imp('toilet', os.path.join(BV9, 'toilet_wallhung.glb'), mats), F, 2.62, -2.3, face=(0, 1), label='Toilet'), F))
        own_place(imp('shower_column', os.path.join(BV9, 'shower_column.glb'), mats), F, 1.5, -2.3, face=(0, 1), label='ShowerColumn')
        own_place(imp('shower_glass', os.path.join(BV9, 'shower_glass.glb'), mats), F, 1.5, -1.3, face=(0, 1), label='ShowerGlass')
        own_place(imp('shower_drain', os.path.join(BV9, 'shower_drain_700.glb'), mats), F, 1.5, -2.12, y=0.001, label='ShowerDrain')
        own_place(imp('towel_rail', os.path.join(BV9, 'towel_rail.glb'), mats), F, 3.2, -1.7, y=-0.25, face=(-1, 0), label='TowelRail')
        own_place(imp('towel_stack', os.path.join(BV9, 'towel_stack.glb'), mats), F, 2.15, -0.42,
                  y=float(os.environ.get('KALIT_V9_VANITY_TOP', 0.86)), face=(0, -1), label='TowelStack')
        lib_place(imp('soap_pump', ABO('abo_soap_pump')), F, 1.25, -0.36, y=float(os.environ.get('KALIT_V9_VANITY_TOP', 0.86)),
                  height=0.15, label='SoapPump')
        for i, (x, z) in enumerate(((2.1, -0.7), (2.1, -1.8))):
            spot(F, 'V9Spot_Bath_%d' % i, x, z, intensity=float(os.environ.get('KALIT_V9_SPOT', 4.0)))
        rect(F, 'V9Mirror_Bath', 1.75, 1.5, -0.32, (0, -1), 90.0, 60.0, float(os.environ.get('KALIT_V9_MIRRORLIGHT', 1.5)))

    # ---------- прихожая: шкаф до потолка, скамья под зеркалом, крючки, свет — споты
    if room in ('wet', 'all'):
        snap(lib_place(imp('bench_hall', ABO('abo_bench_hall')), F, 3.4 + 0.2, -1.75, face=(1, 0), height=0.47, label='HallBench'), F, 'x', 3.41, 'min')
        for i, (x, z) in enumerate(((4.2, -1.0), (5.2, -1.6))):
            spot(F, 'V9Spot_Hall_%d' % i, x, z, intensity=float(os.environ.get('KALIT_V9_SPOT', 4.0)))
        point(F, 'V9Fill_Hall', 4.7, 2.2, -1.2, float(os.environ.get('KALIT_V9_FILL', 0.6)), radius=30.0)

    # ---------- спальня: кровать изголовьем к стене x = 9.2, тумбы, лампы, панно, шкаф вдоль z = 0
    if room in ('bed', 'all'):
        bed = imp('bed', os.path.join(INBOX, 'fab', 'bed_modern_real3darts', 'double_bed_modern_contemporary.glb'))
        acts = lib_place(bed, F, 8.1, 2.9, face=tuple(json.loads(os.environ.get('KALIT_V9_BED_FACE', '[-1, 0]'))),
                         length=float(os.environ.get('KALIT_V9_BED_L', 2.2)), label='Bed',
                         yaw=float(os.environ.get('KALIT_V9_BED_YAW', 0)))
        snap(acts, F, 'x', 9.19, 'max')
        say('кровать в плане: %s' % plan_bounds(acts, F))
        if os.environ.get('KALIT_V9_BED_LINEN') == '1':
            for a in acts:
                c = a.static_mesh_component
                for i in range(c.get_num_materials()):
                    c.set_material(i, mats['bed_linen'])
        ns = imp('nightstand', ABO('abo_nightstand_wood'))
        lamp = imp('lamp_globe', ABO('abo_tablelamp_globe'))
        for i, z in enumerate((1.57, 4.23)):
            snap(lib_place(ns, F, 8.96, z, face=(-1, 0), height=0.632, label='Nightstand_%d' % i), F, 'x', 9.19, 'max')
            lib_place(lamp, F, 9.0, z - 0.12 if i == 0 else z, y=0.632, height=0.48, label='BedLamp_%d' % i)
            point(F, 'V9Lamp_Bed_%d' % i, 9.0, 0.632 + 0.36, z - 0.12 if i == 0 else z, float(os.environ.get('KALIT_V9_LAMP', 0.15)), radius=5.0)
        snap(lib_place(imp('art_waves', ABO('abo_art_waves')), F, 9.15, 2.9, y=1.25, face=(-1, 0), height=0.61, label='BedArt'), F, 'x', 9.2, 'max')
        own_place(imp('carafe', os.path.join(BV9, 'interior', 'carafe_glasses.glb'), mats), F, 8.95, 4.3, y=0.632, face=(-1, 0), label='Carafe')
        for i, (x, z) in enumerate(((6.9, 1.0), (8.5, 1.0), (6.9, 4.0), (8.5, 4.0))):
            spot(F, 'V9Spot_Bed_%d' % i, x, z, intensity=float(os.environ.get('KALIT_V9_SPOT_BED', 0.0)))

    # ---------- гостиная-кухня: люстра из молочных шаров вместо жёлтой, рельефное панно вместо пиксельного
    if room in ('living', 'all'):
        for a in list(actors_sub.get_all_level_actors()):
            lab = a.get_actor_label()
            if lab.startswith('Pendant') or lab.startswith('Picture'):
                a.destroy_actor()
        pend = own_place(imp('pendant_globes', os.path.join(BV9, 'interior', 'pendant_globes_5.glb'), mats), F, 1.15, 3.6, y=2.8, label='Pendant9')
        for a in pend:
            a.static_mesh_component.set_editor_property('cast_shadow', False)
        for i, (dx, dz) in enumerate(((0, 0), (0.16, 0.1), (-0.15, 0.12), (0.12, -0.16), (-0.13, -0.12))):
            point(F, 'Pendant_Light9_%d' % i, 1.15 + dx, 1.5 + 0.05 * i, 3.6 + dz, float(os.environ.get('KALIT_PENDANT', 0.02)), radius=6.0)
        own_place(imp('art_plaster', os.path.join(BV9, 'interior', 'art_plaster_80x110.glb'), mats), F, 0.0, 4.15, face=(1, 0), label='Picture9')
        # под полками кухни — тёплая LED-лента (CAM_02 был тёмный)
        rect(F, 'V9Led_Kitchen', 1.8, 1.42, 0.2, (0, 1), 300.0, 2.0, float(os.environ.get('KALIT_V9_KITCHEN_LED', 2.0)), temp=3000.0)

    say('комната %s собрана' % room)


def cameras(F):
    """Камеры v9 из cameras_v9.json: у каждой поле room; ev — своя поправка экспозиции (PP камеры)."""
    room = os.environ.get('KALIT_V9_ROOM', 'living')
    with open(os.path.join(HERE, 'cameras_v9.json'), encoding='utf-8') as fp:
        cfg = {k: v for k, v in json.load(fp).items() if not k.startswith('_')}
    out = {k: v for k, v in cfg.items() if v.get('room') == room or room == 'all'}
    say('камеры: %s' % ', '.join(out))
    return out
