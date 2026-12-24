# Kalit v7: текстуры, которые готовятся заранее (без Unreal): тон дерева, травертин, тюль, газон, картина.
# Берёт CC0-сканы Poly Haven из assets-inbox/surfaces (только читает) и пишет v7_*.jpg/png в папку вывода.
# Дерево — из 4K-сканов (assets-inbox/surfaces_4k), если они есть; травертин тоже 4096.
# Запуск: python -I gen_v7_textures.py <assets-inbox/surfaces> <SourceTextures/interior>
import os
import sys
import numpy as np
from PIL import Image, ImageFilter
from scipy.ndimage import gaussian_filter, map_coordinates

sys.stdout.reconfigure(encoding='utf-8')
SURF, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)


def to_lin(a):
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def to_srgb(a):
    a = np.clip(a, 0, 1)
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055)


def hexlin(h):
    h = h.lstrip('#')
    return to_lin(np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float64))


def save_color(a, name):
    Image.fromarray((to_srgb(a) * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, name), quality=95)
    print(name, 'среднее sRGB', (to_srgb(a.reshape(-1, 3).mean(0)) * 255).round().astype(int))


def save_gray(a, name):
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).convert('RGB').save(os.path.join(OUT, name), quality=95)


def retone(src, name, target, sat=0.5, contrast=0.8):
    """Скан → нужный средний тон: меньше желтизны (sat) и спокойнее рисунок (contrast), фактура остаётся родной."""
    big = os.path.join(SURF.rstrip('/\\') + '_4k', src.replace('_2k.jpg', '_4k.jpg'))
    path = big if os.path.exists(big) else os.path.join(SURF, src)
    a = to_lin(np.asarray(Image.open(path).convert('RGB'), np.float32) / 255).astype(np.float32)
    print(os.path.basename(path), a.shape[1], end=' → ')
    lum = a @ np.array([0.2126, 0.7152, 0.0722])
    m = a.reshape(-1, 3).mean(0)
    chroma = (a / np.maximum(lum[..., None], 1e-4)) / (m / lum.mean())         # отклонение оттенка от среднего
    l = np.exp((np.log(np.maximum(lum, 1e-4)) - np.log(lum.mean())) * contrast)
    out = l[..., None] * (1 + (chroma - 1) * sat)
    out *= hexlin(target) / out.reshape(-1, 3).mean(0)
    save_color(out, name)


def tile_noise(shape, beta, seed, sx=1.0, sy=1.0):
    """Бесшовный шум (спектр 1/f^beta); sx/sy растягивают рисунок по осям."""
    h, w = shape
    rng = np.random.default_rng(seed)
    fy, fx = np.fft.fftfreq(h)[:, None] * h * sy, np.fft.fftfreq(w)[None] * w * sx
    f = np.sqrt(fx * fx + fy * fy)
    f[0, 0] = 1
    s = np.fft.fft2(rng.standard_normal(shape)) / f ** beta
    s[0, 0] = 0
    n = np.fft.ifft2(s).real
    return (n - n.mean()) / n.std()


def warp(a, dx, dy):
    h, w = a.shape
    y, x = np.mgrid[0:h, 0:w].astype(np.float64)
    return map_coordinates(a, [y + dy, x + dx], order=1, mode='grid-wrap')


def normal_from(h, k, name):
    """Карта нормалей OpenGL (зелёный вверх) из карты высот, бесшовно."""
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k
    n = np.stack([-gx, gy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    Image.fromarray(((n * 0.5 + 0.5) * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, name))


# ---------- дерево: светлый натуральный дуб (пол, мебель) и копчёный дуб (кухня) ----------
retone('herringbone_parquet/herringbone_parquet_diff_2k.jpg', 'v7_floor_diff.jpg', '#BCA78B', sat=0.35, contrast=0.6)
retone('oak_veneer_01/oak_veneer_01_diff_2k.jpg', 'v7_oak_diff.jpg', '#BEA88B', sat=0.4, contrast=0.55)
retone('oak_veneer_01/oak_veneer_01_diff_2k.jpg', 'v7_smoked_diff.jpg', '#57483D', sat=0.4, contrast=0.75)
retone('knitted_fleece/knitted_fleece_diff_2k.jpg', 'v7_rug_diff.jpg', '#C4BDB1', sat=0.3, contrast=0.9)

# ---------- травертин цельной плитой: слои, прожилки, поры (без швов плитки) ----------
S, q = 4096, 2                                                                 # q — во сколько раз крупнее прежних 2048
wx, wy = tile_noise((S, S), 2.0, 1) * 26 * q, tile_noise((S, S), 2.0, 2) * 26 * q
layers = warp(tile_noise((S, S), 1.15, 3, sx=9.0, sy=1.0), wx, wy)             # вытянуто по X — слои осадка
fine = warp(tile_noise((S, S), 0.75, 4, sx=7.0, sy=1.0), wx, wy)
cloud = tile_noise((S, S), 1.7, 5)
t = 0.55 * layers + 0.22 * fine + 0.35 * cloud
t = (t - t.mean()) / t.std()
c0, c1, c2 = hexlin('#C2B6A5'), hexlin('#D6CDBF'), hexlin('#E3DDD3')
k = np.clip(t * 0.22 + 0.5, 0, 1)[..., None]
col = np.where(k < 0.5, c0 + (c1 - c0) * k * 2, c1 + (c2 - c1) * (k * 2 - 1))
pf = tile_noise((S // q, S // q), 0.55, 6, sx=3.2, sy=1.0)                       # поры прежнего размера, но с чётким краем 4K
gy, gx = np.mgrid[0:S, 0:S] / q
pore_field = warp(map_coordinates(pf, [gy, gx], order=3, mode='grid-wrap'), wx, wy)
del gy, gx
zone = np.clip(gaussian_filter(layers, 6 * q, mode='wrap') * 0.5 + 0.3, 0, 1)
pores = np.clip((pore_field - (2.35 - 0.5 * zone)) * 2.4, 0, 1)
pores = gaussian_filter(pores, 0.9, mode='wrap')
col = col * (1 - 0.42 * pores[..., None]) * np.array([1.0, 0.99, 0.975]) ** pores[..., None]
save_color(col, 'v7_travertine_diff.jpg')
normal_from(-pores * 1.0 + 0.02 * fine, 1.1 * q * 0.8, 'v7_travertine_nor_gl.png')
save_gray(np.clip(0.42 + 0.12 * cloud / 2 + 0.05 * fine / 2 + 0.5 * pores, 0, 1), 'v7_travertine_rough.jpg')

# ---------- «жизнь» гладких поверхностей: едва заметные разводы блеска ----------
sm = tile_noise((1024, 1024), 1.5, 11) * 0.16 + tile_noise((1024, 1024), 0.8, 12, sx=0.5, sy=2.5) * 0.06
save_gray(0.5 + sm, 'v7_smudge_rough.jpg')

# ---------- тюль: маска плетения (белое — нить, чёрное — просвет) ----------
T, N = 512, 32
rng = np.random.default_rng(21)
p = T // N
y, x = np.mgrid[0:T, 0:T]
wv = rng.uniform(0.28, 0.44, N)
wh = rng.uniform(0.20, 0.34, N)
tv = np.abs((x % p) - p / 2 + 0.5) < (wv[x // p] * p / 2)
th = np.abs((y % p) - p / 2 + 0.5) < (wh[y // p] * p / 2)
mask = (tv | th).astype(np.float64)
save = Image.fromarray((mask * 255).astype(np.uint8)).convert('RGB')
save.save(os.path.join(OUT, 'v7_sheer_mask.png'))
print('тюль: закрыто', round(mask.mean(), 2))

# ---------- газон: тёмный и неяркий, чтобы не выгорал при «комнатной» экспозиции ----------
g = to_lin(np.asarray(Image.open(os.path.join(OUT, '..', 'leafy_grass_diff_1k.jpg')).convert('RGB'), np.float64) / 255)
g *= np.array([0.030, 0.046, 0.016]) / g.reshape(-1, 3).mean(0)
save_color(g, 'v7_lawn_diff.jpg')

# ---------- картина: своя абстракция — крупные мягкие формы, масляная фактура ----------
W, H = 1500, 2000
yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)
u, v = xx / W, yy / H
n1, n2, n3 = (gaussian_filter(np.random.default_rng(s).standard_normal((H, W)), b, mode='reflect') for s, b in ((31, 90), (32, 34), (33, 9)))
n1, n2, n3 = n1 / n1.std(), n2 / n2.std(), n3 / n3.std()
e = 0.010 * n1 + 0.0022 * n2 + 0.0008 * n3                                     # живой край формы
strokes = gaussian_filter(np.random.default_rng(34).standard_normal((H, W)), (1.2, 26)) * 8
strokes2 = gaussian_filter(np.random.default_rng(35).standard_normal((H, W)), (24, 1.2)) * 8
art = np.ones((H, W, 3)) * hexlin('#E6DFD3')
art *= (1 + 0.05 * n1 + 0.06 * strokes)[..., None]


def lay(inside, hexc, st, soft=0.0018, op=1.0):
    global art
    a = np.clip(inside / soft, 0, 1) * op
    dry = np.clip(1.1 + 0.28 * st + 0.12 * n2 - 0.25 * (np.clip(inside / 0.02, 0, 1) < 1), 0.35, 1)   # сухая кисть у края
    a = (a * dry)[..., None]
    art = art * (1 - a) + hexlin(hexc) * (1 + 0.10 * st + 0.07 * n2)[..., None] * a


lay(v - (0.70 + 0.05 * np.sin(u * 2.6 + 0.7)) + e, '#A88F76', strokes)                                   # земля
lay(0.235 - np.hypot((u - 0.36) * 0.75 * 1.0, (v - 0.36)) * 1.0 + e, '#B4633F', strokes2)                # терракотовый диск
lay(np.minimum(u - 0.49, np.minimum(0.86 - u, np.minimum(v - 0.22, 0.79 - v))) + e * 1.2, '#2E3233', strokes2)   # графитовая плоскость
lay(0.052 - np.abs(v - (0.62 + 0.10 * np.sin(u * 3.4 - 0.5))) + e, '#D9CDB9', strokes, op=0.94)            # светлая лента
save_color(art, 'v7_art_diff.jpg')
hh = 0.5 * strokes + 0.4 * strokes2 + 0.3 * n3
normal_from(gaussian_filter(hh, 0.7), 0.35, 'v7_art_nor_gl.png')
