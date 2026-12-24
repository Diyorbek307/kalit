# -*- coding: utf-8 -*-
"""Ванная Kalit: мрамор плитами, тумба с канелюрами из дуба, зеркало с подсветкой, душ за стеклом. План: x 0…3.0, z 0…2.4.
run.ps1 kalit_bath.py <лог> out=<файл.blend>"""
import os
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kalit_base.py'), encoding='utf-8').read(), 'kalit_base.py', 'exec'))
W, D, H = 3.0, 2.4, 2.75
WXR = lambda u, v, h: (W - h, v, u); WZD = lambda u, v, h: (u, v, D - h)
MAT['slab'] = stone('slab', 'calacatta', 2.6, rot=8, gamma=1.25, mul=(.95, .93, .90), r=(.05, .17), smear=.06)
MAT['slab_floor'] = stone('slab_floor', 'calacatta', 1.9, rot=74, gamma=1.3, mul=(.86, .83, .79), r=(.10, .24), smear=.10)
MAT['brass_brushed'] = plain('brass_bath', '#C6B089', .20, .34, .25, metal=1); MAT['chrome'] = MAT['brass_brushed']; MAT['ceramic_san'] = plain('ceramic_san', '#EFEDE8', .04, .09, .8, coat=.5); MAT['ceramic_white'] = MAT['ceramic_san']; MAT['seat_white'] = plain('seat_white', '#EFEDE8', .12, .2); MAT['rubber_grey'] = plain('rubber_grey', '#2A2A2A', .6, .7); MAT['cardboard'] = plain('cardboard', '#8A6B4A', .9, 1); MAT['seal_clear'] = MAT['glass_clear']
MAT['towel_terry'] = fabric('towel_terry', 'terry_cloth', '#C9BCA8', .30, .0005, 21.32); MAT['towel_dark'] = fabric('towel_dark', 'terry_cloth', '#6E6252', .30, .0022, 2.2, contrast=1.3)
MAT['towel_white'] = fabric('towel_white', 'terry_cloth', '#E9E2D6', .30, .0010, 21.32); MAT['tile_insert'] = MAT['nero']; MAT['silver'] = plain('silver', '#E8EAEB', .004, .012, 1.5, metal=1); MAT['halo'] = glow('halo', '#FFD9AE', 10, 7)
# коробка
for n, x, y, z in (('W0', (-.2, W + .2), (0, 3), (-.2, 0)), ('WL', (-.2, 0), (0, 3), (0, D)), ('WR', (W, W + .2), (0, 3), (0, D)), ('WD', (-.2, W + .2), (0, 3), (D, D + .2)), ('Ceil', (-.2, W + .2), (H, 3), (-.2, D + .2))):
    box(n, x, y, z, 'ceil_neo' if n == 'Ceil' else 'wall_neo', .0002)


def slabs(tag, pl, u0, u1, v0, v1, n, mat, gap=.0016, t=.012):
    w = (u1 - u0) / n
    for i in range(n):
        A_, B_ = pl(u0 + i * w + gap / 2, v0, .0), pl(u0 + (i + 1) * w - gap / 2, v1, t); box('%s_%d' % (tag, i), *[tuple(sorted((A_[k], B_[k]))) for k in range(3)], mat, .0008)


slabs('SlabV', WZ0, 0, W, .0, H, 3, 'slab'); slabs('SlabSh', WXR, .012, 1.05, 0, H, 1, 'slab'); slabs('SlabL', WX0, .012, 1.30, 0, H, 1, 'slab')
slabs('SlabW', WX0, 1.30, D, 0, 1.18, 1, 'slab'); slabs('SlabR', WXR, 1.05, D, 0, 1.18, 1, 'slab'); slabs('SlabD', WZD, .012, .72, 0, 1.18, 1, 'slab'); slabs('SlabD2', WZD, 1.68, W - .012, 0, 1.18, 1, 'slab')
for i, (pl, u0, u1) in enumerate(((WX0, 1.302, D - .001), (WXR, 1.052, D - .001), (WZD, .012, .70), (WZD, 1.70, W - .012))):
    sweep('Rail%d' % i, [(u0, 1.18), (u1, 1.18)], [(0, 0), (0, .014), (.004, .018), (.010, .018), (.014, .014), (.018, .016), (.024, .024), (.034, .026), (.040, .020), (.044, .012), (.052, .010), (.052, 0)], pl, 'nero', closed=False); sweep('Skirt%d' % i, [(u0, 0), (u1, 0)], [(0, 0), (0, .020), (.10, .020), (.106, .014), (.112, .012), (.112, 0)], pl, 'nero', closed=False)
panel('PL', WX0, 1.40, D - .1, 1.34, 2.44, 'trim'); panel('PR', WXR, 1.15, D - .1, 1.34, 2.44, 'trim')
door('DoorBath', WZD, .75, 1.65, -1)
# пол: крупные плиты с тонкой полосой чёрного мрамора
B_ = .14
for i, (x, z) in enumerate((((0, 1.0), (0, 1.2)), ((1.0, 2.0), (0, 1.2)), ((2.0, W), (0, 1.2)), ((0, 1.0), (1.2, D)), ((1.0, 2.0), (1.2, D)), ((2.0, W), (1.2, D)))):
    box('Fl%d' % i, (x[0] + .0008, x[1] - .0008), (-.02, .0), (z[0] + .0008, z[1] - .0008), 'slab_floor', .0005)
for i, (x, z) in enumerate((((.20, 1.86), (.66, .70)), ((.20, 1.86), (D - .20, D - .16)), ((.20, .24), (.70, D - .20)), ((1.82, 1.86), (.70, D - .20)))):
    box('Nb%d' % i, x, (-.01, .0006), z, 'nero', .0002)
# карниз, тёплая линия
CPB = [(0, 0.012), (W, 0.012), (W, D), (0, D)]
sweep('Cornice', CPB, corn, CEI(H - .0005), 'trim_white'); ornament('Corn_bead', CPB, .063, .0465, H - .0005, 'trim_white', .0092, (.0042, .0042, .0042))
# ------------------------------------------------------------------ тумба: дубовые канелюры, мраморная столешница с врезной чашей
x0, x1, dz = .22, 1.62, .50
box('Van_core', (x0 + .012, x1 - .012), (.36, .70), (.014, dz - .02), 'oakv_plain', .001)
n = 46; V_, F_ = [], []                                              # канелюры по лицу и бокам
def flute(name, pts, y0, y1, mat, r=.0145):
    P = [np.array(p) for p in pts]; V_, F_ = [], []
    for a_, b_ in zip(P, P[1:]):
        L_ = np.linalg.norm(b_ - a_); k = max(1, int(round(L_ / (2 * r)))); t = (b_ - a_) / k; nr = np.array([-(b_ - a_)[1], (b_ - a_)[0]]) / L_ * -1
        for i in range(k):
            c = a_ + t * (i + .5); b0 = len(V_)
            for q in np.linspace(0, math.pi, 9):
                p = c - t / 2 * math.cos(q) * .985 + nr * (r * .75 * math.sin(q)); V_ += [(p[0], y0, p[1]), (p[0], y1, p[1])]
            F_ += [(b0 + 2 * j, b0 + 2 * j + 1, b0 + 2 * j + 3, b0 + 2 * j + 2) for j in range(8)] + [tuple(b0 + 2 * j for j in range(9)), tuple(b0 + 2 * j + 1 for j in range(9))]
    return mesh_obj(name, V_, F_, mat, sharp=50)
flute('Van_fl', [(x1 - .012, .02), (x1 - .012, dz - .02), (x0 + .012, dz - .02), (x0 + .012, .02)], .355, .795, 'oakv_plain')
box('Van_gap', ((x0 + x1) / 2 - .0015, (x0 + x1) / 2 + .0015), (.355, .795), (dz - .03, dz - .008), 'shadow_gap', .0002)
[box('Van_trim%d' % i, x, (.795, .806), z, 'brass_brushed', .001) for i, (x, z) in enumerate((((x0 - .001, x1 + .001), (dz - .03, dz - .004)), ((x0 - .001, x0 + .02), (.013, dz - .03)), ((x1 - .02, x1 + .001), (.013, dz - .03))))]
bx, bz = .92, .275                                                   # столешница кольцом вокруг чаши (вырез сеткой, без булевых операций)
def ell(r, y, k=.72, n=96):
    return [(bx + r * math.cos(t), y, bz + r * k * math.sin(t)) for t in np.linspace(0, 2 * math.pi, n + 1)[:-1]]
X0_, X1_, Z0_, Z1_ = x0 - .01, x1 + .01, .013, dz + .012; an_ = sorted([math.atan2(z - bz, x - bx) for x, y, z in ell(1, 0)] + [math.atan2(z - bz, x - bx) for x in (X0_, X1_) for z in (Z0_, Z1_)]); m_ = len(an_)
def rim(f, y):
    return [(bx + f(t) * math.cos(t), y, bz + f(t) * math.sin(t)) for t in an_]
f_in = lambda t: .198 * .72 / math.hypot(.72 * math.cos(t), math.sin(t)); f_out = lambda t: min((X1_ - bx if math.cos(t) > 0 else bx - X0_) / max(abs(math.cos(t)), 1e-9), (Z1_ - bz if math.sin(t) > 0 else bz - Z0_) / max(abs(math.sin(t)), 1e-9))
L_ = [rim(f_in, .806), rim(f_in, .844), rim(lambda t: f_in(t) + .002, .846), rim(lambda t: f_out(t) - .002, .846), rim(f_out, .844), rim(f_out, .806)]
mesh_obj('Van_top', sum(L_, []), [(j * m_ + i, j * m_ + (i + 1) % m_, ((j + 1) % 6) * m_ + (i + 1) % m_, ((j + 1) % 6) * m_ + i) for j in range(6) for i in range(m_)], 'viola', sharp=30)
bp = [(.204, .842), (.201, .843), (.197, .838), (.190, .807), (.168, .757), (.115, .727), (.05, .719), (.024, .717), (.022, .712), (.001, .712)]
mesh_obj('Basin', sum([ell(r_, y_) for r_, y_ in bp], []), [(j * 96 + i, j * 96 + (i + 1) % 96, (j + 1) * 96 + (i + 1) % 96, (j + 1) * 96 + i) for j in range(len(bp) - 1) for i in range(96)], 'ceramic_san', sharp=60)
lathe('Drain', [(0, .004), (.018, .0035), (.021, .001), (.021, 0)], 'brass_brushed', bx, bz, .7135, 48)
# смеситель из стены
yT = 1.02
tube('Tap_r0', [(bx, yT, .012), (bx, yT, .018), (bx, yT, .024)], .027, 'brass_brushed'); tube('Tap', [(bx, yT, .02), (bx, yT, .12), (bx, yT - .002, .19), (bx, yT - .016, .212), (bx, yT - .035, .215)], .0105, 'brass_brushed', [1, 1, 1, 1, .98])
for s_ in (-1, 1):
    tube('Tap_r%d' % s_, [(bx + s_ * .11, yT, .012), (bx + s_ * .11, yT, .018), (bx + s_ * .11, yT, .024)], .025, 'brass_brushed'); tube('Tap_s%d' % s_, [(bx + s_ * .11, yT, .02), (bx + s_ * .11, yT, .045), (bx + s_ * .11, yT, .066)], .013, 'brass_brushed'); tube('Tap_h%d' % s_, [(bx + s_ * .11, yT - .034, .056), (bx + s_ * .11, yT, .056), (bx + s_ * .11, yT + .034, .056)], .0055, 'brass_brushed')
# зеркало с подсветкой: скруглённые верх и низ
def pill(name, x0, x1, y0, y1, z0, z1, mat, r=None, n=28):
    r = r or (x1 - x0) / 2; P = [(x1 - r + r * math.cos(t), y1 - r + r * math.sin(t)) for t in np.linspace(0, math.pi / 2, n)] + [(x0 + r + r * math.cos(t), y1 - r + r * math.sin(t)) for t in np.linspace(math.pi / 2, math.pi, n)] + [(x0 + r + r * math.cos(t), y0 + r + r * math.sin(t)) for t in np.linspace(math.pi, 1.5 * math.pi, n)] + [(x1 - r + r * math.cos(t), y0 + r + r * math.sin(t)) for t in np.linspace(1.5 * math.pi, 2 * math.pi, n)]
    m = len(P); V_ = [(x, y, z0) for x, y in P] + [(x, y, z1) for x, y in P]; F_ = [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)] + [tuple(range(m)), tuple(range(m, 2 * m))]
    return mesh_obj(name, V_, F_, mat, sharp=40)
pill('Mir_halo', bx - .315, bx + .315, 1.215, 2.235, .016, .026, 'halo'); pill('Mir_fr', bx - .345, bx + .345, 1.185, 2.265, .030, .046, 'brass_brushed'); pill('Mir', bx - .337, bx + .337, 1.193, 2.257, .0462, .0475, 'silver')
light('MirL', 'AREA', bx, .06, 1.75, 5, (1, .80, .58), aim=(0, 0, -1), shape='RECTANGLE', size=.6, size_y=.02).visible_glossy = False; bpy.data.objects['MirL'].visible_camera = False
# бра-цилиндры по бокам
for i, x in enumerate((.40, 1.46)):
    tube('Br_r%d' % i, [(x, 1.78, .012), (x, 1.78, .02), (x, 1.78, .028)], .032, 'brass_brushed'); tube('Br_a%d' % i, [(x, 1.78, .02), (x, 1.78, .06), (x, 1.78, .085)], .006, 'brass_brushed')
    for k, (r0_, r1_, a0_, a1_, mt) in enumerate(((.026, .030, 1.62, 1.94, 'glass_amber'), (0, .011, 1.63, 1.93, 'led_down'), (0, .033, 1.608, 1.624, 'brass_brushed'), (0, .033, 1.936, 1.952, 'brass_brushed'), (.0301, .033, 1.772, 1.788, 'brass_brushed'))):
        lathe('Br%d_%d' % (i, k), [(r0_, a0_), (r1_, a0_), (r1_, a1_), (r0_, a1_), (r0_, a0_)] if r0_ else [(0, a0_), (r1_, a0_), (r1_, a1_), (0, a1_)], mt, x, .115, 0, 56)
    light('BrL%d' % i, 'POINT', x, .19, 1.78, 3.2, (1, .76, .50), shadow_soft_size=.05).visible_glossy = False; bpy.data.objects['BrL%d' % i].visible_camera = False
# на столешнице
put('Soap', imp(find('abo_soap_pump')), 1.36, .16, y=.846, fit=True); put('Van_vase', imp(find('abo_vases_stoneware')), .40, .20, y=.846, scale=.55, fit=True)
prs = lathe('Tray', [(0, 0), (.095, 0), (.10, .004), (.10, .014), (.096, .014), (.094, .006), (0, .006)], 'nero', 1.36, .16, .8455, 72)
# полотенца
put('TStack', mine('../towel_stack') if os.path.exists(os.path.join(INBOX, 'blender_v9', 'towel_stack.glb')) else [], .62, .26, y=.10, fit=True); box('Shelf_low', (x0 + .012, x1 - .012), (.085, .10), (.014, dz - .03), 'nero', .002)
bv = lambda k: imp(os.path.join(INBOX, 'blender_v9', k + '.glb'), own=True)
put('TRail', bv('towel_rail'), W - .02, 1.70, y=0, face=(-1, 0))
put('Toilet', bv('toilet_wallhung'), .012, 1.86, face=(1, 0))
# ------------------------------------------------------------------ душ справа: стекло, ниша, колонна
SX = 1.95
box('Sh_floor', (SX, W - .012), (-.004, .001), (.012, 1.03), 'nero', .0005); put('SDrain', bv('shower_drain_700'), (SX + W) / 2, .16, y=.0015)
put('SCol', bv('shower_column'), (SX + W) / 2 + .02, .012)
box('SGl', (SX, SX + .010), (.012, 2.12), (.014, 1.03), 'glass_clear', .001)
for i, (x, y, z) in enumerate((((SX - .006, SX + .016), (0, .014), (.012, 1.03)), ((SX - .004, SX + .014), (2.12, 2.134), (.012, 1.03)), ((SX - .004, SX + .014), (.014, 2.134), (.012, .024)), ((SX - .004, SX + .014), (.014, 2.134), (1.03, 1.042)))):
    box('SGf%d' % i, x, y, z, 'brass_brushed', .001)
box('SGbar', (SX + .001, W - .012), (2.110, 2.126), (1.028, 1.044), 'brass_brushed', .001)
box('Niche_fr', (W - .016, W - .008), (1.10, 1.52), (.34, .80), 'brass_brushed', .001); box('Niche_in', (W - .0165, W - .015), (1.112, 1.508), (.352, .788), 'nero', .0002); box('Niche_led', (W - .030, W - .017), (1.500, 1.508), (.352, .788), 'halo', .0002)
for i, z in enumerate((.42, .52, .66)):
    lathe('NB%d' % i, [(0, 0), (.026, 0), (.028, .003), (.028, .12), (.022, .135), (.011, .142), (.011, .165), (0, .165)], ('ceramic_dark', 'glass_amber', 'ceramic_sand')[i], W - .055, z, 1.112, 48)
box('NShelf', (W - .10, W - .012), (1.098, 1.110), (.34, .80), 'nero', .001)
put('BMat', [bpy.data.meshes['Fl0']], 0, 0) if False else None
# корзина и банкетка-табурет
put('Basket', imp(find('abo_baskets_woven'))[:1] or [], 1.76, .36, scale=.8, fit=True) if a.get('basket') else None
# споты
for i, (x, z) in enumerate(((.55, .62), (1.30, .62), (.55, 1.75), (1.55, 1.75), (2.48, .52), (2.45, 1.70))):
    lathe('Dl%d' % i, [(.041, 0), (.040, -.003), (.031, -.003), (.029, .022), (.0, .022)], 'brass_brushed', x, z, H - .0005, 64); lathe('DlL%d' % i, [(0, .010), (.024, .010)], 'led_down', x, z, H, 32); light('Spot_w%d' % i, 'SPOT', x, z, H - .006, 14, warm, aim=(0, 0, -1), spot_size=math.radians(72), spot_blend=.7, shadow_soft_size=.02)
switch(.012, 1.36, 1.02, (1, 0), 1) if False else None
o = light('Fill', 'AREA', W / 2, D / 2, H - .02, 14, (1, .90, .78), shape='RECTANGLE', size=1.8, size_y=1.2); o.visible_camera = o.visible_glossy = False
bpy.ops.wm.save_as_mainfile(filepath=a['out'], compress=False); print('объектов', len(bpy.data.objects)); print('ГОТОВО', round(time.time() - T0, 1), 'с')
