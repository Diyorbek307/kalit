# Kalit v7: модели интерьера «ближе к фото» — кухня с фасками и мойкой, шкаф до потолка, остров, ТВ-стена, шторы и тюль,
# декор, картина, крепёж светильника, дома за окном. Диван, подушки и плед — в gen_sofa_v7.py.
# Без Unreal и без скачивания.
# Запуск: python -I gen_interior_v7.py <папка вывода SourceModels/interior_v7> [имя_модели …]
import math
import os
import sys
import numpy as np
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates, zoom

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kalit_meshlib import Mesh, grid_tris, lathe, orient, rbox, smooth_profile, tube, vertex_normals, xform   # noqa: E402

OUT = sys.argv[1]
ONLY = set(sys.argv[2:])
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)


def ro():
    """Случайный сдвиг развёртки — соседние доски и плиты не повторяют рисунок."""
    return tuple(rng.uniform(0, 3, 2))


def save(m, name):
    if not ONLY or name in ONLY:
        m.save(OUT, name)


def quad(p0, du, dv, n, uvs=None):
    """Плоский прямоугольник: угол p0, стороны du и dv, нормаль n; UV в метрах (или uvs — 4 готовых угла)."""
    p0, du, dv = (np.array(q, float) for q in (p0, du, dv))
    V = np.array([p0, p0 + dv, p0 + du, p0 + du + dv])
    N = np.repeat(np.array([n], float), 4, 0)
    if uvs is None:
        ia, ib = np.abs(du).argmax(), np.abs(dv).argmax()
        uvs = np.stack([V[:, ia], -V[:, ib]], 1)
    return V, N, np.array(uvs, float), orient(V, N, np.array([[0, 1, 2], [1, 3, 2]]))


def inside_out(geo, drop_top):
    """Чаша мойки: брусок, вывернутый внутрь, без верхней грани."""
    V, N, U, T = geo
    T = T[~(V[T][:, :, 1] > drop_top - 1e-4).all(1)]
    return V, -N, U, T[:, [0, 2, 1]]


def front(m, x, y, w, h, z=0.291, mat='smoked', uvo=(0, 0), grain='y', t=0.022):
    m.add(mat, rbox(w - 0.003, h - 0.003, t, 0.0014, x, y, z, n=3, grain=grain, uvo=uvo))


# ================================================================ кухня вдоль стены (центр x = 1.8, z = 0.31)
m = Mesh()
L, TOP = 3.0, 0.91
m.add('metal_black', rbox(L, 0.1, 0.52, 0.002, 0, 0.05, -0.04))                                    # цоколь
m.add('metal_black', rbox(L, 0.765, 0.04, 0.002, 0, 0.4835, 0.255))                                # тёмный корпус — виден в зазорах
m.add('metal_black', rbox(1.95, 0.765, 0.50, 0.002, -0.525, 0.4835, -0.03))                        # (под мойкой пусто)
for k in range(5):
    x = -L / 2 + 0.3 + 0.6 * k
    o = ro()
    if k in (0, 1, 4):
        front(m, x, 0.29, 0.6, 0.38, uvo=o)
        front(m, x, 0.665, 0.6, 0.37, uvo=o)
    else:
        front(m, x, 0.475, 0.6, 0.75, uvo=o)
# столешница с вырезом под мойку: плоскости без швов + скруглённая передняя кромка
sx0, sx1, sz0, sz1 = 0.48, 1.02, -0.18, 0.06 + 0.16                                                # вырез
X0, X1, Z0, Z1, R = -1.5, 1.5, -0.31, 0.33, 0.003
zf = Z1 - R
for x0, x1, z0, z1 in ((X0, sx0, Z0, zf), (sx1, X1, Z0, zf), (sx0, sx1, Z0, sz0), (sx0, sx1, sz1, zf)):
    m.add('travertine', quad((x0, TOP, z0), (x1 - x0, 0, 0), (0, 0, z1 - z0), (0, 1, 0)))
arcs = np.linspace(0, math.pi / 2, 6)
prof = [(TOP - R + R * math.cos(q), zf + R * math.sin(q), math.cos(q), math.sin(q)) for q in arcs]
prof += [(TOP - 0.03 + R - R * math.sin(q), zf + R * math.cos(q), -math.sin(q), math.cos(q)) for q in arcs]
prof += [(TOP - 0.03, 0.22, -1.0, 0.0)]
P = np.array(prof)
V = np.concatenate([np.column_stack([np.full(len(P), x), P[:, 0], P[:, 1]]) for x in (X0, X1)])
N = np.concatenate([np.column_stack([np.zeros(len(P)), P[:, 2], P[:, 3]])] * 2)
U = np.column_stack([V[:, 0], -V[:, 2] + (TOP - V[:, 1])])
m.add('travertine', (V, N, U, orient(V, N, grid_tris(2, len(P)))))
for x, n in ((X0, -1), (X1, 1)):
    m.add('travertine', quad((x, TOP - 0.03, Z0), (0, 0, Z1 - Z0), (0, 0.03, 0), (n, 0, 0)))
for p0, du, n in (((sx0, TOP - 0.03, sz0), (sx1 - sx0, 0, 0), (0, 0, 1)), ((sx0, TOP - 0.03, sz1), (sx1 - sx0, 0, 0), (0, 0, -1)),
                  ((sx0, TOP - 0.03, sz0), (0, 0, sz1 - sz0), (1, 0, 0)), ((sx1, TOP - 0.03, sz0), (0, 0, sz1 - sz0), (-1, 0, 0))):
    m.add('travertine', quad(p0, du, (0, 0.03, 0), n))
# мойка под столешницу: чаша внутрь, слив
szc = (sz0 + sz1) / 2
bw, bd, bh = sx1 - sx0 + 0.006, sz1 - sz0 + 0.006, 0.2
BY = TOP - 0.03 - bh                                                                               # дно чаши
m.add('steel', inside_out(rbox(bw, bh, bd, 0.022, 0.75, BY + bh / 2, szc, n=6), TOP - 0.0301))
m.add('steel', lathe([(0.044, 0.0004), (0.043, 0.002), (0.034, 0.002), (0.031, 0.0006), (0.0, 0.0006)][::-1], 48, 0.75, BY, szc - 0.06))
m.add('metal_black', lathe([(0.0, 0.0012), (0.030, 0.0012)], 40, 0.75, BY, szc - 0.06))
# смеситель: стойка, дуга, излив, рычаг
fx, fz = 0.75, -0.245
arc = [(fx, TOP + 0.02 + 0.28 * i / 8, fz) for i in range(9)]
arc += [(fx, TOP + 0.30 + 0.085 * math.sin(q), fz + 0.085 - 0.085 * math.cos(q)) for q in np.linspace(0.12, math.pi, 22)]
arc += [(fx, TOP + 0.30 - 0.05 * i, fz + 0.17) for i in (0.5, 1.0)]
m.add('gunmetal', tube(arc, 0.0115, 28))
m.add('gunmetal', lathe(smooth_profile([(0.026, 0), (0.026, 0.006), (0.021, 0.012), (0.017, 0.03), (0.017, 0.085), (0.013, 0.092), (0.0115, 0.094)], 5), 40, fx, TOP, fz))
m.add('gunmetal', tube([(fx + 0.014, TOP + 0.06, fz), (fx + 0.035, TOP + 0.062, fz), (fx + 0.085, TOP + 0.085, fz)], 0.0055, 16))
# варочная панель: стекло 4 мм и тонкая разметка зон
m.add('black_glass', rbox(0.58, 0.004, 0.50, 0.0015, -0.7, TOP + 0.002, 0.0, n=3))
for dx, dz, r in ((-0.14, -0.11, 0.09), (0.14, -0.11, 0.072), (-0.14, 0.11, 0.072), (0.14, 0.11, 0.09)):
    m.add('mark', lathe([(r, 0), (r + 0.0012, 0)], 72, -0.7 + dx, TOP + 0.0043, dz))
m.add('mark', rbox(0.10, 0.0009, 0.0015, 0.0004, -0.7, TOP + 0.0040, 0.215, n=1))
# фартук двумя плитами, полка
for k, x in enumerate((-0.75, 0.75)):
    m.add('travertine', rbox(1.498, 0.63, 0.02, 0.001, x, TOP + 0.316, -0.30, uvo=(k * 1.31, 0.4 * k)))
m.add('smoked', rbox(L, 0.036, 0.25, 0.0015, 0, 1.75, -0.185, grain='x', uvo=ro()))
save(m, 'V7_KitchenRun')

# ================================================================ высокий шкаф до потолка с духовкой (центр x = 3.64)
m = Mesh()
W, HT = 0.64, 2.785
m.add('metal_black', rbox(W - 0.04, HT - 0.1, 0.56, 0.002, 0, 0.1 + (HT - 0.1) / 2, -0.02))
m.add('metal_black', rbox(W - 0.04, 0.1, 0.52, 0.002, 0, 0.05, -0.04))
for x in (-W / 2 + 0.009, W / 2 - 0.009):
    m.add('smoked', rbox(0.018, HT, 0.613, 0.0014, x, HT / 2, -0.003, grain='y', uvo=ro()))
o = ro()
fw = W - 0.036
for y0, y1 in ((0.1, 0.86), (1.465, HT)):
    front(m, 0, (y0 + y1) / 2, fw, y1 - y0, z=0.292, uvo=o)
m.add('black_glass', rbox(fw - 0.004, 0.596, 0.02, 0.002, 0, 1.1625, 0.292, n=3))
m.add('metal_black', rbox(fw - 0.004, 0.003, 0.0215, 0.0004, 0, 1.352, 0.292, n=1))
m.add('steel', tube([(-0.235, 1.315, 0.338), (0.0, 1.315, 0.338), (0.235, 1.315, 0.338)], 0.007, 20))
for x in (-0.215, 0.215):
    m.add('steel', tube([(x, 1.315, 0.300), (x, 1.315, 0.318), (x, 1.315, 0.336)], 0.005, 14))
m.add('mark', rbox(0.055, 0.010, 0.001, 0.0004, 0, 1.405, 0.3022, n=1))
save(m, 'V7_KitchenTall')

# ================================================================ остров: каменный «водопад», ящики к кухне, рейки к столовой
m = Mesh()
TX, TZ0, TZ1 = 1.8, -0.45, 0.48                                       # 1.8 м, примыкает к стене x = 0: до дивана остаётся проход 0.9 м
zc, dz = (TZ0 + TZ1) / 2, TZ1 - TZ0
m.add('travertine', rbox(TX, 0.04, dz, 0.0025, 0, 0.92, zc, n=4))
for s in (-1, 1):
    m.add('travertine', rbox(0.04, 0.8995, dz, 0.0025, s * (TX / 2 - 0.02), 0.45, zc, n=4, uvo=(s * 0.7, 0.3)))
IW = TX - 0.084
m.add('metal_black', rbox(IW, 0.80, 0.84, 0.002, 0, 0.495, 0.0))
m.add('metal_black', rbox(IW, 0.095, 0.76, 0.002, 0, 0.0475, 0.0))
w = IW / 3
for k in range(3):                                                                                 # фасады к кухне (-Z)
    x, o = -IW / 2 + w * (k + 0.5), ro()
    for y0, h in ((0.1, 0.38), (0.48, 0.375)):
        m.add('smoked', rbox(w - 0.003, h - 0.003, 0.022, 0.0014, x, y0 + h / 2, -0.431, grain='y', uvo=o))
ns = int(IW / 0.0277)
for k in range(ns):                                                                                # рейки к столовой (+Z)
    x = (k - (ns - 1) / 2) * IW / ns
    m.add('oak', rbox(0.0195, 0.80, 0.022, 0.0075, x, 0.495, 0.431, n=4, grain='y', uvo=ro()))
save(m, 'V7_Island')

# ================================================================ ТВ-стена: крупные плиты со швом 2 мм, подвесная тумба, телевизор
m = Mesh()
m.add('metal_black', rbox(2.79, 2.78, 0.02, 0.001, 0, 1.395, -0.016, n=1))
for j in range(3):
    for i in range(2):
        m.add('travertine', rbox(1.398, 0.9285, 0.03, 0.0012, (i - 0.5) * 1.4, 0.4655 + j * 0.9305, 0.008, uvo=(i * 1.9 + j * 0.8, j * 1.15 + 0.6 * i)))
cy, ch = 0.40, 0.30
for s in (-1, 1):
    m.add('smoked', rbox(2.3, 0.02, 0.43, 0.0014, 0, cy + s * (ch / 2 - 0.01), 0.238, grain='x', uvo=ro()))
    m.add('smoked', rbox(0.02, ch - 0.041, 0.43, 0.0014, s * 1.14, cy, 0.238, grain='y', uvo=ro()))
m.add('metal_black', rbox(2.255, ch - 0.045, 0.39, 0.001, 0, cy, 0.22, n=1))
o = ro()
for k in range(3):
    m.add('smoked', rbox(2.258 / 3 - 0.003, ch - 0.046, 0.02, 0.0014, (k - 1) * 2.258 / 3, cy, 0.428, grain='x', uvo=o))
m.add('metal_black', rbox(1.45, 0.835, 0.028, 0.004, 0, 1.33, 0.043, n=4))
m.add('screen', rbox(1.438, 0.818, 0.002, 0.0008, 0, 1.334, 0.0575, n=2))
save(m, 'V7_TVWall')

# ================================================================ журнальный стол и ковёр
m = Mesh()
m.add('travertine', rbox(1.2, 0.075, 0.72, 0.034, 0, 0.3025, 0, n=10))
m.add('travertine', rbox(0.86, 0.262, 0.38, 0.03, 0, 0.133, 0, n=8, uvo=(0.7, 0.4)))
save(m, 'V7_CoffeeTable')
m = Mesh()
gx, gz = np.meshgrid(np.linspace(-1.6, 1.6, 321), np.linspace(-1.15, 1.15, 231), indexing='ij')
edge = np.minimum(1.6 - np.abs(gx), 1.15 - np.abs(gz))
bump = gaussian_filter(rng.standard_normal(gx.shape), 9)
hgt = 0.016 * np.sqrt(np.clip(1 - (1 - np.clip(edge / 0.02, 0, 1)) ** 2, 0, 1)) + 0.0012 * bump / bump.std()
V = np.stack([gx, np.maximum(hgt, 0.0005), gz], -1).reshape(-1, 3)
T = orient(V, np.tile([0, 1.0, 0], (len(V), 1)), grid_tris(*gx.shape))
m.add('rug', (V, vertex_normals(V, T), np.stack([V[:, 0], -V[:, 2]], 1), T))
save(m, 'V7_Rug')


# ================================================================ шторы: складки разной ширины, раскрываются книзу, мнутся у пола
def curtain(width, height, folds, seed, amp=(0.028, 0.05), segs=16, rows=72, wrinkle=0.0022, spread=1.0):
    g = np.random.default_rng(seed)
    cols = folds * segs + 1
    s = np.linspace(0, 1, cols)
    fw = np.repeat(np.clip(g.normal(1, 0.22, folds), 0.55, 1.5), segs)                              # ширина каждой складки
    ph = np.concatenate([[0], np.cumsum(fw)])
    pos = ph / ph[-1]                                                                               # место по ширине
    phase = 2 * math.pi * folds * s
    af = gaussian_filter1d(np.repeat(np.clip(g.normal(1, 0.28, folds), 0.45, 1.6), segs), segs * 0.35, mode='nearest')
    af = np.concatenate([af, af[-1:]])
    y = np.linspace(0, 1, rows)                                                                     # 0 — пол, 1 — карниз
    Y = np.repeat(y[:, None], cols, 1)
    A = amp[0] + (amp[1] - amp[0]) * (1 - Y) ** 1.3
    drift = gaussian_filter(g.standard_normal((rows, cols)), (rows * 0.28, segs * 0.9))
    drift = drift / drift.std() * (1 - Y)
    ph2 = phase[None] + 0.55 * drift
    z = np.sin(ph2) * A * af[None] + 0.006 * np.sin(1.15 * phase[None] + 1.1) * (1 - Y)
    x = (pos[None] - 0.5) * width * (1 + 0.06 * spread * (1 - Y)) + 0.16 * A * np.sin(2 * ph2) + 0.008 * drift
    cr = gaussian_filter(g.standard_normal((rows, cols)), (2.2, 3.2))
    cr2 = gaussian_filter(g.standard_normal((rows, cols)), (5, 1.6))
    z = z + (cr / cr.std() * 0.6 + cr2 / cr2.std() * 0.4) * wrinkle * (0.4 + 0.9 * (1 - Y))
    z = z + np.exp(-(Y * height / 0.07) ** 2) * (0.012 + 0.010 * np.sin(ph2 * 0.5 + 0.8))           # излом у пола
    V = np.stack([x, Y * height, z], -1)
    V = np.stack([zoom(V[..., c], (2, 3), order=3, mode='nearest') for c in range(3)], -1)          # уплотнить сетку плавно
    V[..., 1] = np.clip(V[..., 1], 0, height)
    r, c = V.shape[:2]
    cloth = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(V[r // 2], axis=0), axis=1))])    # UV — по длине ткани
    U = np.stack(np.broadcast_arrays(cloth[None], -V[..., 1]), -1).reshape(-1, 2)
    V = V.reshape(-1, 3)
    T = grid_tris(r, c)
    N = vertex_normals(V, T)
    if N[:, 2].mean() > 0:                                                                          # лицом в комнату (-Z)
        T = T[:, [0, 2, 1]]
        N = -N
    return V, N, U, T


for i, (wd, fo) in enumerate(((0.62, 8), (0.66, 8), (0.60, 8))):
    m = Mesh()
    m.add('linen_curtain', curtain(wd, 2.775, fo, 40 + i))
    save(m, 'V7_Curtain_%d' % i)
for i, (wd, fo) in enumerate(((1.9, 21), (1.75, 19))):
    m = Mesh()
    m.add('sheer', curtain(wd, 2.775, fo, 60 + i, amp=(0.018, 0.030), wrinkle=0.0014, spread=0.5))
    save(m, 'V7_Sheer_%d' % i)
m = Mesh()
m.add('plaster_smooth', rbox(5.9, 0.018, 0.09, 0.002, 0, 0, 0))
for z in (-0.022, 0.022):
    m.add('metal_black', rbox(5.9, 0.002, 0.012, 0.0004, 0, -0.0095, z, n=1))
save(m, 'V7_Rail')

# ================================================================ картина в дубовой раме с теневым зазором (лицом +Z, начало — центр)
m = Mesh()
CW, CH = 0.96, 1.28
m.add('paper', rbox(CW, CH, 0.028, 0.0015, 0, 0, 0.018))
m.add('art', quad((-CW / 2, -CH / 2, 0.0324), (CW, 0, 0), (0, CH, 0), (0, 0, 1), uvs=[(0, 1), (0, 0), (1, 1), (1, 0)]))
FW, gap = 0.016, 0.008
for s in (-1, 1):
    m.add('oak', rbox(FW, CH + 2 * (FW + gap), 0.042, 0.0012, s * (CW / 2 + gap + FW / 2), 0, 0.021, grain='y', uvo=ro()))
    m.add('oak', rbox(CW + 2 * gap, FW, 0.042, 0.0012, 0, s * (CH / 2 + gap + FW / 2), 0.021, grain='x', uvo=ro()))
m.add('metal_black', rbox(CW + 0.02, CH + 0.02, 0.003, 0.0005, 0, 0, 0.0015, n=1))
save(m, 'V7_Art')

# ================================================================ потолочная чаша светильника (верх — в потолок, начало — центр верха)
m = Mesh()
m.add('metal_black', lathe(smooth_profile([(0.0, -0.024), (0.10, -0.024), (0.188, -0.024), (0.197, -0.021), (0.20, -0.014), (0.20, 0.0)], 5), 96))
save(m, 'V7_Canopy')

# ================================================================ декор: чаша с лимонами, полка, доски, посуда
BOWL = smooth_profile([(0.0, 0.0), (0.055, 0.0), (0.062, 0.004), (0.066, 0.010), (0.10, 0.026), (0.150, 0.062), (0.172, 0.094), (0.1735, 0.0985),
                       (0.170, 0.0995), (0.1665, 0.096), (0.145, 0.066), (0.098, 0.033), (0.05, 0.018), (0.0, 0.016)], 7)
CUP = smooth_profile([(0.0, 0.0), (0.024, 0.0), (0.028, 0.003), (0.036, 0.018), (0.040, 0.045), (0.0405, 0.070), (0.0395, 0.0722), (0.0375, 0.070),
                      (0.037, 0.045), (0.033, 0.020), (0.022, 0.0075), (0.0, 0.006)], 6)
PLATE = smooth_profile([(0.0, 0.0), (0.06, 0.0), (0.066, 0.003), (0.10, 0.010), (0.1285, 0.0185), (0.1300, 0.0200), (0.1285, 0.0212), (0.098, 0.0135),
                        (0.065, 0.0075), (0.0, 0.0065)], 6)
JAR = smooth_profile([(0.0, 0.0), (0.050, 0.0), (0.056, 0.004), (0.064, 0.03), (0.066, 0.075), (0.060, 0.118), (0.047, 0.136), (0.0445, 0.146),
                      (0.047, 0.150), (0.044, 0.151), (0.0405, 0.146), (0.042, 0.136), (0.0, 0.130)], 6)
BOTTLE = smooth_profile([(0.0, 0.0), (0.030, 0.0), (0.034, 0.004), (0.0345, 0.05), (0.0345, 0.16), (0.030, 0.190), (0.014, 0.215), (0.0125, 0.262),
                         (0.0145, 0.264), (0.0145, 0.272), (0.0, 0.2725)], 6)


def hand_made(geo, k=0.006, seed=0, axis=(0, 0)):
    """Лёгкая неровность «ручной работы»: радиус чуть гуляет."""
    V, N, U, T = geo
    g = np.random.default_rng(seed)
    th = np.arctan2(V[:, 2] - axis[1], V[:, 0] - axis[0])
    f = 1 + k * (np.sin(2 * th + g.uniform(0, 6)) + 0.6 * np.sin(3 * th + g.uniform(0, 6) + V[:, 1] * 9))
    W_ = V.copy()
    W_[:, 0] = axis[0] + (V[:, 0] - axis[0]) * f
    W_[:, 2] = axis[1] + (V[:, 2] - axis[1]) * f
    return W_, N, U, T


# чаша с лимонами (V7_LemonBowl) — из сканов Poly Haven, см. gen_ph_props.py
m = Mesh()                                                                                         # координаты кухонного ряда: столешница 0.91, верх полки 1.768
SH, sz = 1.768, -0.185
# ваза ceramic_vase_04 и разделочная доска wooden_cutting_board (Poly Haven) ставятся из furniture_slots.json
m.add('ceramic_sand', hand_made(lathe(JAR * [1.1, 1.0], 72, -0.98, SH, sz), 0.006, 3, (-0.98, sz)))
for k in range(4):
    m.add('ceramic_sand', hand_made(lathe(PLATE * [0.92, 1.0], 72, -0.34, SH + 0.0115 * k, sz), 0.003, 10 + k, (-0.34, sz)))
for k in range(2):
    m.add('ceramic_white', hand_made(lathe(BOWL * [0.44, 0.62], 72, -0.34, SH + 0.048 + 0.022 * k, sz), 0.004, 20 + k, (-0.34, sz)))
for k, x in enumerate((0.10, 0.205, 0.31)):
    zz = sz + 0.015 * (k % 2)
    m.add('ceramic_dark' if k == 1 else 'ceramic_white', hand_made(lathe(CUP, 64, x, SH, zz), 0.005, 30 + k, (x, zz)))
m.add('ceramic_dark', hand_made(lathe(JAR * [1.25, 1.25], 72, 1.2, SH, sz), 0.006, 5, (1.2, sz)))
for (w_, h_, t_), x, lean, zz, mat in (((0.19, 0.27, 0.018), 0.075, 14, -0.165, 'smoked'),):
    for cy_, sx, sy in ((h_ / 2, w_, h_), (h_ + 0.045, 0.045, 0.12)):                               # разделочные доски с ручкой, прислонены к фартуку
        m.add(mat, xform(rbox(sx, sy, t_, t_ * 0.32, 0, cy_, 0, n=4, grain='y', uvo=ro()), rx=-lean, t=(x, TOP + 0.002, zz)))
m.add('bottle', lathe(BOTTLE, 56, 0.27, TOP, -0.23))
m.add('metal_black', lathe([(0.009, 0), (0.009, 0.02), (0.004, 0.03), (0.003, 0.05), (0, 0.05)], 24, 0.27, TOP + 0.272, -0.23))
m.add('ceramic_white', hand_made(lathe(JAR * [0.85, 0.9], 64, 0.385, TOP, -0.205), 0.006, 7, (0.385, -0.205)))
spoon = lathe([(math.sin(q) * 0.022, 0.275 - math.cos(q) * 0.036) for q in np.linspace(0, math.pi, 25)], 32)
spoon = (spoon[0] * [1, 1, 0.22], spoon[1], spoon[2], spoon[3])
for dx, dz_, a_, b_ in ((0.012, 0.0, 8, 5), (-0.012, 0.01, -9, 3), (0.0, -0.014, 3, -8)):            # деревянные лопатки
    for q in (tube([(0, 0.115, 0), (0, 0.18, 0), (0, 0.25, 0)], 0.0048, 14), spoon):
        m.add('oak', xform(q, rx=a_, rz=b_, t=(0.385 + dx, TOP, -0.205 + dz_)))
save(m, 'V7_KitchenDecor')

m = Mesh()                                                                                         # на обеденный стол (верх стола = 0)
for k in range(3):
    m.add('ceramic_sand', hand_made(lathe(PLATE, 72, 0.0, 0.0115 * k, 0.0), 0.003, 50 + k))
m.add('ceramic_dark', hand_made(lathe(CUP, 64, 0.17, 0.0, 0.07), 0.005, 56, (0.17, 0.07)))
save(m, 'V7_TableDecor')


# ================================================================ дома за окном: утопленные окна, плиты перекрытий, балконы, шторы в окнах
def box(x0, x1, y0, y1, z0, z1):
    V, N, U, T = [], [], [], []
    c = np.array([[x0, y0, z0], [x1, y1, z1]], float)
    for k, ia, ib in ((0, 2, 1), (1, 0, 2), (2, 0, 1)):
        for s in (0, 1):
            b = len(V)
            for p in (0, 1):
                for q in (0, 1):
                    v_, n = [0, 0, 0], [0, 0, 0]
                    v_[k], v_[ia], v_[ib] = c[s, k], c[p, ia], c[q, ib]
                    n[k] = 1 if s else -1
                    V.append(v_)
                    N.append(n)
                    U.append([v_[ia], -v_[ib]])
            T += [[b, b + 1, b + 2], [b + 1, b + 3, b + 2]]
    V, N = np.array(V), np.array(N, float)
    return V, N, np.array(U), orient(V, N, np.array(T))


def city(name, W, D, floors, bay, seed, wall, fh=3.1):
    """Фасад лицом +Z: простенки и пояса вынесены вперёд, стекло утоплено на 30 см, часть окон со шторами, лоджии группами."""
    g = np.random.default_rng(seed)
    m = Mesh()
    nb = int(W // bay)
    W = nb * bay
    H = floors * fh + 4.2
    zf = D / 2
    m.add('city_frame', box(-W / 2, W / 2, 0, H, -D / 2, zf - 0.30))
    m.add('city_glass', box(-W / 2 + 0.1, W / 2 - 0.1, 0.2, 3.9, zf - 0.30, zf - 0.28))
    m.add(wall, box(-W / 2, W / 2, 3.9, 4.6, -D / 2 - 0.05, zf + 0.05))
    logg = {c for c in range(1, nb - 1) if (c // 2) % 3 == 1}
    for f in range(floors):
        y0 = 4.2 + f * fh
        m.add(wall, box(-W / 2, W / 2, y0 + fh - 0.42, y0 + fh + 0.28, zf - 0.30, zf))
        for c in range(nb):
            x = -W / 2 + (c + 0.5) * bay
            hw = bay * (0.42 if c in logg else 0.30)
            m.add('city_glass', box(x - hw, x + hw, y0 + 0.28, y0 + fh - 0.42, zf - 0.30, zf - 0.27))
            m.add('city_frame', box(x - 0.03, x + 0.03, y0 + 0.28, y0 + fh - 0.42, zf - 0.28, zf - 0.22))
            if g.random() < 0.45:
                q = g.uniform(0.25, 0.8) * hw
                sd = g.choice([-1, 1])
                a_, b_ = sorted((x + sd * hw, x + sd * (hw - q)))
                m.add('city_blind', box(a_, b_, y0 + 0.28, y0 + fh - 0.42, zf - 0.268, zf - 0.262))
            if c in logg:
                m.add(wall, box(x - bay / 2, x + bay / 2, y0 - 0.12, y0 + 0.10, zf, zf + 1.25))
                m.add('city_glass', box(x - bay / 2 + 0.05, x + bay / 2 - 0.05, y0 + 0.12, y0 + 1.08, zf + 1.20, zf + 1.22))
                m.add('city_frame', box(x - bay / 2, x + bay / 2, y0 + 1.08, y0 + 1.13, zf + 1.18, zf + 1.24))
    for c in range(nb + 1):
        x = -W / 2 + c * bay
        wd = bay * 0.20 if c not in logg and c - 1 not in logg else bay * 0.08
        m.add(wall, box(max(x - wd, -W / 2), min(x + wd, W / 2), 4.2, H, zf - 0.30, zf + 0.06))
    for s in (-1, 1):
        x = s * W / 2
        m.add(wall, box(min(x, x + s * 0.3), max(x, x + s * 0.3), 0, H + 0.6, -D / 2, zf + 0.06))
    m.add(wall, box(-W / 2, W / 2, H, H + 0.9, -D / 2, zf))
    m.add('city_frame', box(-W * 0.18, W * 0.10, H + 0.9, H + 3.2, -D / 4, D / 5))
    save(m, name)


city('V7_CityA', 46, 15, 9, 3.2, 1, 'city_stone')
city('V7_CityB', 26, 18, 16, 3.0, 2, 'city_stone2')
city('V7_CityC', 58, 14, 7, 3.4, 3, 'city_brick')
