# -*- coding: utf-8 -*-
"""Гостиная Kalit, версия 6: просторная комната с камином, модульным диваном и мраморной стеной. run.ps1 kalit_living.py <лог> out=…
План: окно в торце z=0, камера у z≈7.6 смотрит на окно; x 0…7 слева направо; слева за камином (x<0.5) второй уголок отдыха."""
import os
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kalit_base.py'), encoding='utf-8').read(), 'kalit_base.py', 'exec'))
W, D, HC, HT = 7.0, 8.6, 3.0, 3.30
BK = lambda d, f: glob.glob(os.path.join(INBOX, 'blenderkit', d + '*', 'tex', f))[0]
WR = lambda u, v, h: (W - h, v, u)                                   # правая стена
Rn = np.random.default_rng(6)


def recolor(name, h):
    return lin(h)


# ------------------------------------------------------------------ материалы
MAT['viola6'] = surf('viola6', diff=BK('3ecfdd76', 'viola_big*'), nor=None, tile=2.9, r=(.05, .09), color='#F6F1EA', sat=.75, spec=.55)
MAT['viola_t'] = surf('viola_t', diff=BK('3ecfdd76', 'MB22*'), nor=None, tile=2.0, rot=35, r=(.05, .09), color='#F4F0EA', sat=.4, spec=.55)
MAT['trav6'] = surf('trav6', diff=BK('84d21ce2', '*BaseColor*'), nor=BK('84d21ce2', '*Normal*'), rough=BK('84d21ce2', '*Rough*'), tile=2.4, r=(.2, .46), color='#BDB4AA', sat=.5, ns=1.0)
MAT['boucle6'] = surf('boucle6', diff=BK('e57bf26e', '*BaseColor*'), nor=BK('e57bf26e', '*Normal*'), tile=.17, r=(.85, .95), color='#EAE4DA', sat=.22, ns=1.0, sheen=.2, bevel=0, spec=.2)

MAT['olive6'] = cloth4('olive6', 'velour_velvet', .5, '#5A5B36', bump=.0003, sheen=.55, sr=.3, rough=.55, nap=.12, gray=.13)
MAT['wall6'] = lime('wall6', '#B5AB9F', '#BDB3A7', tile=2.8, bump=.00015, grain=.08, amp=.6); MAT['trim6'] = plain('trim6', '#B7ADA1', .42, .55, 1.2)
MAT['ceil6'] = plain('ceil6', '#DDD6CC', .7, .85, 1.4); MAT['black6'] = plain('black6', '#0E0D0C', .35, .5, .5); MAT['blackw'] = plain('blackw', '#12100F', .38, .55, .25)
MAT['wood6'] = wood('wood6', 'white_oak_veneer', 1.6, (.56, .46, .385), rot=0, sat=.45, gamma=1.0, r=(.32, .5), ns=.5, island=False)
MAT['woodt'] = wood('woodt', 'white_oak_veneer', 1.3, (.56, .455, .37), rot=90, sat=.5, r=(.28, .42), ns=.5, island=False)
MAT['sand6'] = plain('sand6', '#B9AB99', .28, .4, .8); MAT['pot6'] = plain('pot6', '#A89A89', .6, .78, .3); MAT['soil6'] = plain('soil6', '#2A211A', .9, 1, .1)
MAT['drape6'] = curtain('drape6', '#AEA398', .14); MAT['drape_d'] = curtain('drape_d', '#3B2C22', .03); MAT['tulle6'] = curtain('tulle6', '#F2EDE4', .55, .42)
MAT['slat6'] = curtain('slat6', '#E9E4DA', .22, ns=.05); MAT['mir6'] = plain('mir6', '#A48F7C', .012, .03, 2.0, metal=1); MAT['shade6'] = opal('shade6', 1.6)


def alabaster():
    g = N('alab'); e, nz, tc, rp = (g.add('ShaderNode' + k) for k in ('BsdfPrincipled', 'TexNoise', 'TexCoord', 'ValToRGB')); nz.inputs['Scale'].default_value, nz.inputs['Detail'].default_value, nz.inputs['Distortion'].default_value = 5, 8, 2.2
    g.link(tc.outputs['Object'], nz.inputs['Vector']); g.link(nz.outputs[0], rp.inputs[0]); rp.color_ramp.elements[0].position, rp.color_ramp.elements[1].position = .36, .62
    rp.color_ramp.elements[0].color, rp.color_ramp.elements[1].color = lin('#B4793A'), lin('#FFE9C4'); g.link(rp.outputs[0], e.inputs['Base Color']); g.link(rp.outputs[0], e.inputs['Emission Color']); e.inputs['Emission Strength'].default_value = 2.6; e.inputs['Roughness'].default_value = .2; g.link(e.outputs[0], g.out.inputs[0]); return g.m


def lace():
    """Декоративная штукатурка с полустёртым кружевным рельефом."""
    g = N('lace6'); p, tc, n1, n2, bp = (g.add('ShaderNode' + k) for k in ('BsdfPrincipled', 'TexCoord', 'TexNoise', 'TexNoise', 'Bump')); uv = tc.outputs['UV']
    def ring(sc_, k):
        v = g.add('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value, v.inputs['Randomness'].default_value = sc_, .25; g.link(uv, v.inputs['Vector']); return g.math('SINE', g.math('MULTIPLY', v.outputs['Distance'], k))
    a_ = g.math('GREATER_THAN', g.math('ADD', ring(13, 34), g.math('MULTIPLY', ring(52, 9), .8)), .35)
    n1.inputs['Scale'].default_value, n1.inputs['Detail'].default_value = 2.1, 9; n2.inputs['Scale'].default_value, n2.inputs['Detail'].default_value = 60, 4
    g.link(uv, n1.inputs['Vector']); g.link(uv, n2.inputs['Vector']); m = mapr(g, n1.outputs[0], -4.2, 5.2); m = g.math('MINIMUM', g.math('MAXIMUM', m, 0), 1)
    hgt = g.math('ADD', g.math('MULTIPLY', a_, m), g.math('MULTIPLY', n2.outputs[0], .25)); g.link(hgt, bp.inputs['Height']); bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = 1, .0022
    mx = g.add('ShaderNodeMix', data_type='RGBA'); g.link(g.math('MULTIPLY', a_, m), mx.inputs[0]); mx.inputs[6].default_value, mx.inputs[7].default_value = lin('#A79D90'), lin('#7F766B'); g.link(mx.outputs[2], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = .62; g.link(bp.outputs[0], p.inputs['Normal']); g.link(p.outputs[0], g.out.inputs[0]); return g.m


def flame():
    g = N('flame6'); tc, sp, nz, em, tr, mx, rp = (g.add('ShaderNode' + k) for k in ('TexCoord', 'SeparateXYZ', 'TexNoise', 'Emission', 'BsdfTransparent', 'MixShader', 'ValToRGB')); mp = g.add('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (13, 13, 4.2)
    g.link(tc.outputs['Object'], mp.inputs[0]); g.link(mp.outputs[0], nz.inputs['Vector']); nz.inputs['Detail'].default_value, nz.inputs['Distortion'].default_value = 3, 1.3; g.link(tc.outputs['Generated'], sp.inputs[0]); z = sp.outputs[2]
    k = g.math('SUBTRACT', g.math('MULTIPLY', nz.outputs[0], 1.9), g.math('ADD', g.math('MULTIPLY', z, 1.15), .52)); g.link(k, rp.inputs[0]); e = rp.color_ramp.elements; e[0].position, e[1].position = 0, .5; e[0].color, e[1].color = lin('#C23B08'), lin('#FFC879'); g.link(rp.outputs[0], em.inputs[0]); em.inputs[1].default_value = 2.6
    g.link(g.math('MINIMUM', g.math('MAXIMUM', g.math('MULTIPLY', k, 3.0), 0), .85), mx.inputs[0]); g.link(tr.outputs[0], mx.inputs[1]); g.link(em.outputs[0], mx.inputs[2]); g.link(mx.outputs[0], g.out.inputs[0]); return g.m


MAT['alab'], MAT['lace6'], MAT['flame6'] = alabaster(), lace(), flame()


def knit(name, color, step, chev, dist, lo=.42, hard=0):
    """Крупное рельефное плетение подушек: ромбы или ёлочка, нить с неровностью."""
    g = N(name); p, tc, sp, nz, bp, mx = (g.add('ShaderNode' + k) for k in ('BsdfPrincipled', 'TexCoord', 'SeparateXYZ', 'TexNoise', 'Bump', 'Mix')); g.link(tc.outputs['UV'], sp.inputs[0]); nz.inputs['Scale'].default_value, nz.inputs['Detail'].default_value = 420, 3; g.link(tc.outputs['UV'], nz.inputs['Vector']); M_ = g.math; k = 2 * math.pi / step
    u, v = sp.outputs[0], sp.outputs[1]
    if chev: v = M_('ADD', v, M_('MULTIPLY', M_('PINGPONG', u, step * 4), .8)); h = M_('ABSOLUTE', M_('SINE', M_('MULTIPLY', v, k / 2)))
    else: h = M_('ABSOLUTE', M_('MULTIPLY', M_('SINE', M_('MULTIPLY', M_('ADD', u, v), k / 2)), M_('SINE', M_('MULTIPLY', M_('SUBTRACT', u, v), k / 2))))
    if hard: h = M_('MINIMUM', M_('MAXIMUM', M_('MULTIPLY', M_('SUBTRACT', h, hard), 7), 0), 1)
    h = M_('ADD', M_('POWER', h, .6), M_('MULTIPLY', M_('SUBTRACT', nz.outputs[0], .5), .5)); g.link(h, bp.inputs['Height']); bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = 1, dist
    mx.data_type = 'RGBA'; mx.inputs[6].default_value = [c * lo for c in lin(color)[:3]] + [1]; mx.inputs[7].default_value = lin(color); g.link(h, mx.inputs[0]); g.link(mx.outputs[2], p.inputs['Base Color']); p.inputs['Roughness'].default_value = .92; p.inputs['Specular IOR Level'].default_value = .15; p.inputs['Sheen Weight'].default_value = .25; g.link(bp.outputs[0], p.inputs['Normal']); g.link(p.outputs[0], g.out.inputs[0]); return g.m


def loops(name, color, cell, dist):
    """Букле: плотные петли около 5 мм, вытянутые по нити, редкие узелки крупнее."""
    g = N(name); p, tc, mp, v1, v2, nz, bp, mx, dn = (g.add('ShaderNode' + k) for k in ('BsdfPrincipled', 'TexCoord', 'Mapping', 'TexVoronoi', 'TexVoronoi', 'TexNoise', 'Bump', 'Mix', 'TexNoise')); M_ = g.math
    mp.inputs['Scale'].default_value = (1, 1, 1.5); g.link(tc.outputs['Object'], mp.inputs[0]); dn.inputs['Scale'].default_value = 1 / cell * .7; g.link(mp.outputs[0], dn.inputs['Vector']); ad = g.add('ShaderNodeVectorMath'); sc_ = g.add('ShaderNodeVectorMath'); sc_.operation = 'SCALE'; sc_.inputs['Scale'].default_value = cell * 1.4; g.link(dn.outputs[1], sc_.inputs[0]); g.link(mp.outputs[0], ad.inputs[0]); g.link(sc_.outputs[0], ad.inputs[1])
    for v, k in ((v1, 1), (v2, .45)): v.inputs['Scale'].default_value = 1 / cell * k; g.link(ad.outputs[0], v.inputs['Vector'])
    nz.inputs['Scale'].default_value, nz.inputs['Detail'].default_value = 3 / cell, 3; g.link(tc.outputs['Object'], nz.inputs['Vector'])
    h = M_('ADD', M_('ADD', M_('MULTIPLY', M_('SUBTRACT', 1, v1.outputs['Distance']), .75), M_('MULTIPLY', M_('SUBTRACT', 1, v2.outputs['Distance']), .35)), M_('MULTIPLY', nz.outputs[0], .22)); g.link(h, bp.inputs['Height']); bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = 1, dist
    mx.data_type = 'RGBA'; mx.inputs[6].default_value = [c * .66 for c in lin(color)[:3]] + [1]; mx.inputs[7].default_value = lin(color); g.link(M_('MINIMUM', M_('MAXIMUM', M_('MULTIPLY', M_('SUBTRACT', h, .42), 1.9), 0), 1), mx.inputs[0]); g.link(mx.outputs[2], p.inputs['Base Color']); p.inputs['Roughness'].default_value = .95; p.inputs['Specular IOR Level'].default_value = .12; p.inputs['Sheen Weight'].default_value = .25; g.link(bp.outputs[0], p.inputs['Normal']); g.link(p.outputs[0], g.out.inputs[0]); return g.m


MAT['boucle6'] = loops('boucle6', '#E8E0D4', .0058, .0030)
MAT['weave6'], MAT['rib6'] = knit('weave6', '#E3DBCE', .011, False, .0022), knit('rib6', '#D9CFC0', .010, True, .0024)


# ------------------------------------------------------------------ помощники формы
def gridmesh(name, P, mat, uv=None, smooth=True):
    """Сетка (ny, nx, 3) в координатах плана → меш."""
    ny, nx = P.shape[:2]; co = np.stack([P[..., 0], -P[..., 2], P[..., 1]], -1).reshape(-1, 3); i = (np.arange(ny - 1)[:, None] * nx + np.arange(nx - 1)[None]).ravel(); q = np.stack([i, i + 1, i + nx + 1, i + nx], 1)
    me = bpy.data.meshes.new(name); me.from_pydata(co.tolist(), [], q.tolist()); u = me.uv_layers.new(name='UVMap'); uv = P[..., :2] if uv is None else uv; u.data.foreach_set('uv', uv.reshape(-1, 2)[q.ravel()].astype(np.float32).ravel())
    if smooth: me.polygons.foreach_set('use_smooth', np.ones(len(q), bool))
    me.materials.append(MAT[mat]); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o


def fbm(x, y, seed, octs=5, f0=1.0):
    q = np.random.default_rng(seed); s = np.zeros_like(x); am = 1.0
    for _ in range(octs):
        for _k in range(5):
            t = q.uniform(0, 2 * np.pi); s += am * np.sin(2 * np.pi * f0 * q.uniform(.6, 1.4) * (x * np.cos(t) + y * np.sin(t)) + q.uniform(0, 6.3) + .8 * np.sin(2 * np.pi * f0 * .7 * (x * np.sin(t) - y * np.cos(t)) + q.uniform(0, 6.3)))
        am *= .55; f0 *= 2.05
    return s / 5


def pad(name, x, y, z, r=.07, crown=0.0, taper=0.0, puff=0.0, mat='boucle6', n=34, tuft=(), lean=(0, 0), seed=1, wr=.0025):
    """Мягкий блок: скруглённый брусок с выпуклым верхом, сужением книзу, поддутыми боками, утяжками и складками."""
    c = np.array([sum(q) / 2 for q in (x, y, z)]); h = np.array([(q[1] - q[0]) / 2 for q in (x, y, z)]); r = min(r, h.min() * .98); V, F, U = [], [], []; off = 0; t = np.linspace(-1, 1, n); t = np.sign(t) * np.abs(t) ** .8
    for ax in range(3):
        for s in (-1, 1):
            A, B = np.meshgrid(t, t); p = np.zeros((n, n, 3)); o_ = [k for k in range(3) if k != ax]; p[..., ax] = s; p[..., o_[0]], p[..., o_[1]] = A, B; p *= h
            inn = np.clip(p, -(h - r), h - r); d = p - inn; d /= np.linalg.norm(d, axis=-1, keepdims=True) + 1e-9; q = inn + d * r; u = q / h
            q[..., 1] += crown * np.clip(u[..., 1], 0, 1) * np.clip(1 - u[..., 0] ** 4, 0, 1) * np.clip(1 - u[..., 2] ** 4, 0, 1)
            for k in (0, 2):
                q[..., k] += puff * d[..., k] * (1 - np.clip(u[..., 1], -1, 1) ** 2); q[..., k] *= 1 - taper / h[k] * np.clip((1 - u[..., 1]) / 2, 0, 1) ** 1.5
            nrm = d
            q += nrm * (wr * fbm(q[..., 0] * 1.0 + q[..., 1] * .7 + seed, q[..., 2] + q[..., 1] * .6, seed, 4, 1.6))[..., None]
            for (ta, tb, tc_, depth, w_) in tuft:
                g_ = np.exp(-(((q - (np.array([ta, tb, tc_]) - c)) ** 2).sum(-1)) / w_ ** 2); q -= nrm * (g_ * depth)[..., None]
            q[..., 0] += lean[0] * (q[..., 1] + h[1]); q[..., 2] += lean[1] * (q[..., 1] + h[1])
            idx = off + np.arange(n * n).reshape(n, n); f = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4); V.append((q + c).reshape(-1, 3)); F.append(f if (s > 0) == (ax != 1) else f[:, ::-1]); U.append(p[..., o_].reshape(-1, 2) + c[o_]); off += n * n
    V, F, U = np.concatenate(V), np.concatenate(F), np.concatenate(U); me = bpy.data.meshes.new(name); me.from_pydata(np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1).tolist(), [], F.tolist()); uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', U[F.ravel()].astype(np.float32).ravel())
    b = bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b, verts=b.verts, dist=2e-4); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free(); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.append(MAT[mat]); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o


def pillow(name, s, x, y, z, yaw, tilt, mat, seed, th=.15, roll=0.0, sy=1.0):
    """Подушка: заломы от углов, мягкие вмятины, кант по шву."""
    n = 90; t = np.linspace(-1, 1, n); A, B = np.meshgrid(t, t); k = 1 - .055 * (1 - B ** 2) ; X = A * (1 - .07 * (1 - B ** 2)) * s / 2; Y = B * (1 - .07 * (1 - A ** 2)) * s * sy / 2; base = np.clip((1 - A ** 4) * (1 - B ** 4), 0, 1) ** .55; w = fbm(A, B, seed, 4, .7); cr = np.exp(-((np.abs(A) - np.abs(B)) / .16) ** 2) * (np.abs(A * B)) ** .7
    obs = []
    for sg in (1, -1):
        Z = sg * th / 2 * base * (1 + .13 * w - .22 * cr * (1 + np.sin(24 * (A - B)))/2); P = np.stack([X, Z * 0 + Y, Z], -1); obs.append(gridmesh(name + ('a' if sg > 0 else 'b'), P, mat, uv=np.stack([X, Y], -1)))
    e = [(X[0, i], Y[0, i]) for i in range(0, n - 1, 3)] + [(X[i, -1], Y[i, -1]) for i in range(0, n - 1, 3)] + [(X[-1, -1 - i], Y[-1, -1 - i]) for i in range(0, n - 1, 3)] + [(X[-1 - i, 0], Y[-1 - i, 0]) for i in range(0, n - 1, 3)]; obs.append(tube(name + 'k', [(p, q, 0) for p, q in e], .0042, mat, cyclic=True))
    M = Matrix.Translation((x, -z, y)) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Rotation(math.radians(tilt), 4, 'X') @ Matrix.Rotation(math.radians(roll), 4, 'Y')
    for o in obs: o.matrix_world = M
    return obs


def drape(name, x0, x1, z, y0, y1, mat, pitch=.105, amp=.052, seed=3, plane='z', solid=True):
    """Штора: мягкие волны, книзу складки расходятся и чуть гуляют."""
    L = x1 - x0; nx, ny = int(L / .0065), 70; s = np.linspace(0, 1, nx); v = np.linspace(0, 1, ny) ** .8; q = np.random.default_rng(seed); ph = 2 * np.pi * (s * L / pitch + .32 * np.sin(2 * np.pi * s * L / .7 + q.uniform(0, 6)) + .18 * np.sin(2 * np.pi * s * L / .31 + q.uniform(0, 6)))
    S, V_ = np.meshgrid(s, v); PH = np.meshgrid(ph, v)[0] + .55 * (1 - V_) * np.sin(2 * np.pi * S * L / .9 + q.uniform(0, 6)); a_ = amp * (.62 + .38 * (1 - V_) ** .7) * (1 + .28 * np.sin(2 * np.pi * S * L / .43 + q.uniform(0, 6))); off = a_ * np.sin(PH) + .22 * a_ * np.sin(2 * PH + 1.1); xx = x0 + S * L + .30 * a_ * np.cos(PH); yy = y0 + V_ * (y1 - y0)
    P = np.stack([xx, yy, z + off], -1) if plane == 'z' else np.stack([z + off, yy, xx], -1); ar = np.cumsum(np.r_[0, np.hypot(np.diff(xx[0]), np.diff(off[0]))]); return gridmesh(name, P, mat, uv=np.stack([np.broadcast_to(ar, S.shape), yy], -1))


# ------------------------------------------------------------------ коробка
X0 = -3.4; wx0, wx1, wy0, wy1 = 2.05, 5.05, .32, 2.58
for n, x, y, z, m in (('Wz_l', (.3, wx0), (0, HC), (-.25, 0), 'wall6'), ('Wz_r', (wx1, W), (0, HC), (-.25, 0), 'wall6'), ('Wz_b', (wx0, wx1), (0, wy0), (-.25, 0), 'wall6'), ('Wz_t', (wx0, wx1), (wy1, HC), (-.25, 0), 'wall6'),
                      ('Wn_t', (X0, .3), (2.75, HC), (-.25, 0), 'wall6'), ('Wn_l', (X0, -2.95), (0, 2.75), (-.25, 0), 'wall6'), ('Wn_r', (-.35, .3), (0, 2.75), (-.25, 0), 'wall6'), ('Wn_s', (X0 - .2, X0), (0, HC), (-.25, 1.0), 'wall6'), ('Wn_s2', (X0 - .2, X0), (0, HC), (4.8, 5.4), 'wall6'), ('Wn_s3', (X0 - .2, X0), (2.8, HC), (1.0, 4.8), 'wall6'), ('W_r', (W, W + .25), (0, HT + .2), (-.25, D + .2), 'wall6'), ('W_b', (.1, W), (0, HT + .2), (D, D + .2), 'wall6'),
                      ('Art_w', (X0, .42), (0, HC), (5.2, D + .2), 'wall6')):
    box(n, x, y, z, m, .003)
hx0, hx1, hz0, hz1 = 1.95, 5.55, .95, 6.35
for n, x, z in (('C1', (X0, hx0), (-.25, D + .2)), ('C2', (hx1, W), (-.25, D + .2)), ('C3', (hx0, hx1), (-.25, hz0)), ('C4', (hx0, hx1), (hz1, D + .2))):
    box(n, x, (HC, HT + .1), z, 'ceil6', .0005)
box('C_top', (hx0 - .1, hx1 + .1), (HT, HT + .15), (hz0 - .1, hz1 + .1), 'ceil6', .0005)
hole = [(hx0, hz0), (hx1, hz0), (hx1, hz1), (hx0, hz1)]
COR = [(-.055, 0), (-.055, .012), (-.045, .016), (-.03, .016)] + [(d - .02, h) for d, h in arc(.0, -.004, .024, 90, 10, 6)] + [(.02, -.014), (.026, -.014)] + arc(.026, -.062, .042, 90, 0, 9) + [(.072, -.062), (.080, -.066), (.080, -.092), (.066, -.098), (.0, -.100)]
sweep('Tray', hole, COR, lambda u, v, h: (u, HC - h, v), 'ceil6'); sweep('Tray_in', [(hx0 + .02, hz0 + .02), (hx1 - .02, hz0 + .02), (hx1 - .02, hz1 - .02), (hx0 + .02, hz1 - .02)], [(0, 0), (.012, .004), (.03, .03), (.034, .036), (.034, .046), (0, .046)], lambda u, v, h: (u, HT - .05 + h, v), 'ceil6')
# пол: крупные плиты со своим рисунком у каждой, шов 1.2 мм
V_, F_, U_ = [], [], []; pw, pl = .60, 2.4
for i in range(int((W - X0) / pw) + 1):
    zz = -.25 - (i * .87) % pl
    while zz < D:
        xa, xb = X0 + i * pw + .0006, min(X0 + (i + 1) * pw, W) - .0006; k = len(V_); V_ += [(xa, 0, zz + .0006), (xb, 0, zz + .0006), (xb, 0, zz + pl - .0006), (xa, 0, zz + pl - .0006)]; F_.append((k, k + 3, k + 2, k + 1)); u0, v0 = Rn.uniform(0, 2.4, 2); U_ += [(u0, v0), (u0, v0 + pl), (u0 + pw, v0 + pl), (u0 + pw, v0)]; zz += pl
me = bpy.data.meshes.new('Floor6'); me.from_pydata([(p[0], -p[2], p[1]) for p in V_], [], F_); uv = me.uv_layers.new(name='UVMap'); [setattr(uv.data[i], 'uv', q) for i, q in enumerate(U_)]; me.materials.append(MAT['trav6']); sc.collection.objects.link(bpy.data.objects.new('Floor6', me))
box('Sub', (X0, W), (-.2, -.0012), (-.3, D), 'soil6', .0005)
# плинтусы
BS = [(0, 0), (0, .020), (.085, .020), (.090, .016), (.10, .014), (.112, .006), (.115, 0)]
for i, (pl_, u0, u1) in enumerate(((WZ0, .3, wx0), (WZ0, wx0, wx1), (WZ0, wx1, W), (WR, 2.46, 4.72), (lambda u, v, h: (.42 + h, v, u), 5.2, D), (lambda u, v, h: (u, v, D - h), .42, .90), (lambda u, v, h: (u, v, D - h), 2.0, 3.4), (lambda u, v, h: (u, v, D - h), 4.5, W))):
    sweep('Base%d' % i, [(u0, 0), (u1, 0)], [(d, h) for d, h in BS], pl_, 'trim6', closed=False)

# ------------------------------------------------------------------ окно, жалюзи, шторы
MAT['pane6'] = thin_glass('pane6')
def window(tag, x0, x1, y0, y1, mull, z=-.12):
    for n, x, y in (('l', (x0, x0 + .06), (y0, y1)), ('r', (x1 - .06, x1), (y0, y1)), ('b', (x0, x1), (y0, y0 + .06)), ('t', (x0, x1), (y1 - .06, y1))) + tuple(('m%d' % i, (m - .045, m + .045), (y0, y1)) for i, m in enumerate(mull)):
        box('Fr%s_%s' % (tag, n), x, y, (z - .04, z + .035), 'black6', .003)
    xs = [x0] + list(mull) + [x1]
    for i in range(len(xs) - 1):
        gridmesh('Glass_%s%d' % (tag, i), np.array([[(xs[i], y0, z), (xs[i + 1], y0, z)], [(xs[i], y1, z), (xs[i + 1], y1, z)]], float), 'pane6', smooth=False)
window('A', wx0, wx1, wy0, wy1, [3.55]); window('B', -2.95, -.35, .02, 2.75, [-1.65]); box('Sill', (wx0 - .03, wx1 + .03), (wy0 - .03, wy0 + .002), (-.09, .045), 'trav6', .004)
def blind(tag, x0, x1, top, bot, tilt=28, z=-.045):
    n = int((top - .06 - bot) / .043); c_, s_ = math.cos(math.radians(tilt)), math.sin(math.radians(tilt)); w = .025; V_, F_ = [], []
    for i in range(n):
        y = top - .07 - i * .043 + Rn.normal(0, .0006); dt = Rn.normal(0, .02)
        for j in range(5):
            t = -1 + j / 2; cu = .0035 * (1 - t * t); V_ += [(x0, y + w * t * (s_ + dt) + cu, z + w * t * c_), (x1, y + w * t * (s_ + dt) + cu, z + w * t * c_)]
        k = len(V_) - 10; F_ += [(k + 2 * j, k + 2 * j + 1, k + 2 * j + 3, k + 2 * j + 2) for j in range(4)]
    mesh_obj('Slat_' + tag, V_, F_, 'slat6'); box('SlatT_' + tag, (x0, x1), (top - .05, top), (z - .03, z + .03), 'black6', .003); box('SlatB_' + tag, (x0, x1), (bot - .012, bot + .008), (z - .026, z + .026), 'slat6', .004)
    for x in (x0 + .18, (x0 + x1) / 2, x1 - .18):
        for dz in (-.024, .024): tube('SlatC_%s%.2f%.3f' % (tag, x, dz), [(x, bot, z + dz), (x, (top + bot) / 2, z + dz), (x, top, z + dz)], .0008, 'slat6')
blind('L', wx0 + .065, 3.50, wy1 - .06, 1.50); blind('R', 3.60, wx1 - .065, wy1 - .06, .78)
box('Rail', (.9, W - .02), (HC - .004, HC + .02), (.09, .30), 'black6', .001) if False else None
drape('Tulle_r', 3.52, 5.10, .13, .012, HC - .002, 'tulle6', .085, .034, 11); drape('Drape_l', 1.02, 2.12, .22, .010, HC - .002, 'drape6', .12, .055, 4); drape('Drape_r', 4.98, 6.02, .22, .010, HC - .002, 'drape6', .12, .055, 5); drape('Drape_d', 6.05, 6.72, .20, .010, HC - .002, 'drape_d', .11, .05, 6)
drape('Tulle_n', -2.9, -1.62, .13, .012, HC - .002, 'tulle6', .09, .036, 12); drape('Drape_n', -.42, .22, .24, .010, HC - .002, 'drape6', .12, .055, 7); drape('Drape_n2', -3.3, -2.5, .24, .010, HC - .002, 'drape6', .12, .055, 8)

# ------------------------------------------------------------------ правая стена: зеркало, мрамор, панели, волна
def slab(n, z0, z1, h, mat, y0=.0, y1=HC, bev=.003): return box(n, (W - h, W), (y0, y1), (z0, z1), mat, bev)
slab('Mir_a', .04, 1.22, .018, 'mir6'); slab('Vio_a', 1.225, 1.88, .045, 'viola6'); slab('Mir_b', 1.90, 2.24, .016, 'mir6'); slab('Vio_b', 2.26, 2.64, .045, 'viola6')
for i, z in enumerate((1.2225, 1.8855, 2.2545, 2.6455)): slab('Br%d' % i, z - .004, z + .004, .05, 'brass_brushed', bev=.001)
MAT['led6'] = glow('led6', '#FFD9A8', 7); box('Led_v', (W - .044, W - .040), (.02, HC - .02), (1.892, 1.898), 'led6', .0002); o = light('Led_a', 'AREA', W - .05, 1.93, 1.5, 5, (1, .78, .52), aim=(-.35, -1, 0), shape='RECTANGLE', size=.01, size_y=2.9); o.visible_camera = o.visible_glossy = False
z0_ = 2.70
for i in range(2):
    a0, a1 = z0_ + .06 + i * 1.02, z0_ + .06 + i * 1.02 + .94
    panel('Pan%d' % i, WR, a0, a1, .20, 2.90, 'trim6'); sweep('PanC%d' % i, rect(a0 + .12, a1 - .12, .32, 2.78), P_THIN, WR, 'trim6')
    for cz, sz in ((a0 + .035, 1), (a1 - .035, -1)):                  # лепной завиток в углах рамки
        for cy, sy in ((2.865, -1), (.235, 1)):
            for k, (r0, tn, ang, ln) in enumerate(((.034, 1.35, 0, .11), (.026, 1.25, 90, .085), (.020, 1.1, 45, .05))):
                pts = []
                for t in np.linspace(0, 1, 15):
                    r = r0 * (1 - .82 * t); th = math.radians(ang) + t * tn * 2 * math.pi; u, v = ln * (1 if ang == 0 else .35 if ang == 90 else .6) + r * math.sin(th) , ln * (.35 if ang == 0 else 1 if ang == 90 else .6) + r * math.cos(th); pts.append((W - .012 - .004 * t, cy + sy * v * .8, cz + sz * u * .8))
                tube('Orn%d_%d%d_%d' % (i, sz, sy, k), pts, .0062, 'trim6', list(np.linspace(1.15, .35, 15)))
            lathe('OrnB%d%d%d' % (i, sz, sy), [(0, 0), (.012, .001), (.009, .008), (0, .011)], 'trim6', 0, 0, 0, 20).matrix_world = Matrix.Translation((W - .008, -(cz + sz * .035), cy + sy * .035)) @ Matrix.Rotation(-math.pi / 2, 4, 'Y')
slab('Vert_e', 4.735, 4.765, .05, 'trim6'); s = np.linspace(4.765, D, 900); q = s - 4.765
off = .075 + .050 * np.sin(2 * np.pi * (q / .30 + .22 * np.sin(2 * np.pi * q / 1.35))) + .022 * np.sin(2 * np.pi * q / .155 + 1.3) ; ar = np.cumsum(np.r_[0, np.hypot(np.diff(s), np.diff(off))])
gridmesh('Wave', np.stack([np.stack([W - off, np.full_like(s, y), s], -1) for y in (0, HC)]), 'wood6', uv=np.stack([np.stack([np.full_like(ar, y), ar], -1) for y in (0, HC)]))
for i, (y0, y1, dz) in enumerate(((1.20, 1.78, -.028), (1.66, 2.30, .028))): box('Alab%d' % i, (W - .115, W - .062), (y0, y1), (1.55 + dz - .026, 1.55 + dz + .026), 'alab', .008)
box('AlabP', (W - .062, W - .044), (1.62, 1.88), (1.52, 1.58), 'brass_brushed', .002); light('AlabL', 'POINT', W - .20, 1.55, 1.75, 7, (1, .74, .46), shadow_soft_size=.10)

# ------------------------------------------------------------------ потолочный свет
for i, x in enumerate((1.36, 6.16)):
    box('Trk%d' % i, (x - .013, x + .013), (HC - .006, HC + .01), (1.0, 6.1), 'black6', .001)
    for j, z in enumerate((1.7, 3.1, 4.5, 5.7)):
        for dx in (-.024, .024):
            lathe('Hd%d%d%.2f' % (i, j, dx), [(0, 0), (.0165, 0), (.0170, -.001), (.0170, -.078), (.0145, -.079), (.013, -.07), (0, -.06)], 'black6', x + 0, z + dx, HC - .012, 32); lathe('HdL%d%d%.2f' % (i, j, dx), [(0, 0), (.0115, 0)], 'led_down', x, z + dx, HC - .078, 20)
        light('Spot_t%d%d' % (i, j), 'SPOT', x, z, HC - .10, 22, (1, .84, .66), aim=((.30 if i else -.10), 0, -1), spot_size=math.radians(62), spot_blend=.9, shadow_soft_size=.02)
for i, (x, z, y) in enumerate(((3.62, 3.2, HT), (3.88, 3.2, HT), (3.55, .62, HC), (3.95, .62, HC), (3.55, 7.2, HC), (3.95, 7.2, HC), (.9, 7.2, HC), (.9, .9, HC), (-1.6, 1.4, HC), (-1.6, 3.4, HC))):
    lathe('Dn%d' % i, [(.030, 0), (.042, 0), (.044, -.002), (.044, -.004), (.032, -.004), (.030, .0)], 'ceil6', x, z, y, 48); lathe('DnL%d' % i, [(0, 0), (.029, 0)], 'led_down', x, z, y - .001, 32); light('Spot_d%d' % i, 'SPOT', x, z, y - .02, 22, (1, .84, .66), aim=(0, 0, -1), spot_size=math.radians(80), spot_blend=.9, shadow_soft_size=.03)

# ------------------------------------------------------------------ камин и телевизор
fx0, fx1, fz0, fz1 = .30, .92, 1.55, 4.35
box('Fp_up', (fx0, fx1), (.66, HC), (fz0, fz1), 'lace6', .003); [box('Fp_j%d' % i, (fx1 - .002, fx1 + .0012), (.66, HC), (z - .002, z + .002), 'black6', .0002) for i, z in enumerate((2.02, 3.88))]
box('Fp_base', (fx0 - .02, fx1 + .30), (.0, .27), (fz0 - .06, fz1 + .10), 'viola_t', .003); box('Fp_back', (fx0 + .03, fx0 + .06), (.27, .66), (fz0, fz1), 'mir6', .002)
for i in range(26): box('Fp_rib%d' % i, (fx1 - .06 , fx1 - .02), (.27, .66), (1.62 + i * .030, 1.62 + i * .030 + .020), 'bronze_dark', .004)
box('Fp_box', (fx0 + .06, fx1 - .06), (.27, .66), (1.60, 2.42), 'black6', .002); box('Fp_tr', (.52, .74), (.265, .290), (2.62, 4.10), 'black6', .003)
for i, x in enumerate((.585, .63, .675)): gridmesh('Flame%d' % i, np.stack([np.stack([np.full(60, x), np.full(60, y), np.linspace(2.68, 4.04, 60)], -1) for y in np.linspace(.288, .56, 12)]), 'flame6')
for i, z in enumerate(np.linspace(2.75, 3.95, 4)): light('FireL%d' % i, 'POINT', .66, z, .40, 5, (1, .48, .17), shadow_soft_size=.06)
gridmesh('Glass_fp', np.array([[(fx1 - .012, .272, 2.45), (fx1 - .012, .272, fz1)], [(fx1 - .012, .658, 2.45), (fx1 - .012, .658, fz1)]], float), 'pane6', smooth=False)
box('Tv_n', (fx1, fx1 + .006), (.98, 1.98), (2.03, 3.87), 'mir6', .001); box('Tv_b', (fx1 + .03, fx1 + .060), (1.02, 1.90), (2.14, 3.70), 'black6', .004); MAT['tv6'] = plain('tv6', '#050505', .05, .09, 2.0); box('Tv_s', (fx1 + .0595, fx1 + .0612), (1.028, 1.892), (2.148, 3.692), 'tv6', .0005); box('Tv_a', (fx1, fx1 + .035), (1.3, 1.6), (2.7, 3.1), 'black6', .003)

# ------------------------------------------------------------------ левая стена: рифлёный фриз, подсветка, картина
LW = lambda u, v, h: (.42 + h, v, u)
for i in range(int((D - 5.2) / .036)): box('Fr_%d' % i, (.42, .455), (2.62, HC), (5.2 + i * .036, 5.2 + i * .036 + .024), 'trim6', .006)
box('Fr_l', (.42, .470), (2.605, 2.62), (5.2, D), 'trim6', .002); o = light('Fr_led', 'AREA', .468, 6.8, 2.598, 16, (1, .74, .46), aim=(-.25, 0, -1), shape='RECTANGLE', size=.012, size_y=3.3); o.visible_camera = o.visible_glossy = False
box('Pic_f', (.42, .452), (.75, 2.25), (5.95, 7.35), 'black6', .003); box('Pic_a', (.4495, .4535), (.77, 2.23), (5.97, 7.33), 'ink', .0005)

# ------------------------------------------------------------------ диван
def sofa():
    B = lambda n, x, y, z, **k: pad('Sofa_' + n, x, y, z, **k)
    # вдоль окна
    B('b1', (1.78, 3.42), (.045, .335), (.92, 2.02), r=.055, taper=.03, puff=.006, seed=1); B('b2', (3.44, 5.02), (.045, .335), (.92, 2.02), r=.055, taper=.03, puff=.006, seed=2); B('b3', (5.04, 6.20), (.045, .335), (.92, 2.10), r=.055, taper=.03, puff=.006, seed=3)
    B('s1', (2.34, 3.40), (.325, .485), (1.16, 2.03), r=.065, crown=.035, puff=.012, seed=4, wr=.004); B('s2', (3.45, 5.01), (.325, .485), (1.16, 2.03), r=.065, crown=.035, puff=.012, seed=5, wr=.004); B('s3', (5.05, 5.98), (.325, .485), (1.16, 2.06), r=.065, crown=.035, puff=.012, seed=6, wr=.004)
    T = lambda x0, x1, z: [(x, .60, z, .022, .055) for x in np.linspace(x0, x1, 3)]
    B('k1', (2.36, 3.40), (.30, .76), (.90, 1.22), r=.115, puff=.01, tuft=T(2.62, 3.14, 1.22), lean=(0, -.10), seed=7, wr=.004); B('k2', (3.46, 5.00), (.30, .76), (.90, 1.22), r=.115, puff=.01, tuft=T(3.8, 4.7, 1.22), lean=(0, -.10), seed=8, wr=.004); B('k3', (5.06, 6.22), (.30, .76), (.90, 1.22), r=.115, puff=.01, tuft=T(5.3, 5.8, 1.22), lean=(0, -.10), seed=9, wr=.004)
    # вдоль правой стены
    B('b4', (5.10, 6.20), (.045, .335), (2.12, 3.72), r=.055, taper=.03, puff=.006, seed=11); B('b5', (5.10, 6.20), (.045, .335), (3.74, 5.70), r=.055, taper=.03, puff=.006, seed=12)
    B('s4', (5.09, 5.97), (.325, .485), (2.09, 3.71), r=.065, crown=.035, puff=.012, seed=13, wr=.004); B('s5', (5.09, 5.97), (.325, .485), (3.75, 5.40), r=.065, crown=.035, puff=.012, seed=14, wr=.004)
    TT = lambda z0, z1: [(5.90, .60, z, .022, .055) for z in np.linspace(z0, z1, 3)]
    B('k4', (5.90, 6.22), (.30, .76), (1.24, 2.50), r=.115, tuft=TT(1.5, 2.2), lean=(.10, 0), seed=15, wr=.004); B('k5', (5.90, 6.22), (.30, .76), (2.52, 3.72), r=.115, tuft=TT(2.75, 3.5), lean=(.10, 0), seed=16, wr=.004); B('k6', (5.90, 6.22), (.30, .76), (3.75, 5.69), r=.115, tuft=TT(4.1, 5.0), lean=(.10, 0), seed=17, wr=.004)
    B('k7', (5.14, 6.18), (.31, .74), (5.40, 5.71), r=.115, seed=18, lean=(0, .02), wr=.004)
    box('Tray_o', (1.83, 2.31), (.330, .352), (.99, 1.96), 'woodt', .006); box('Tray_b', (1.90, 2.22), (.352, .366), (1.36, 1.74), 'brass_brushed', .003)
sofa()
def pipe(n, x0, x1, z0, z1, y, r=.07):                               # кант по периметру блока
    P = [(cx + r * math.cos(math.radians(a_)), y, cz + r * math.sin(math.radians(a_))) for cx, cz, a0 in ((x1 - r, z1 - r, 0), (x0 + r, z1 - r, 90), (x0 + r, z0 + r, 180), (x1 - r, z0 + r, 270)) for a_ in (a0, a0 + 30, a0 + 60, a0 + 90)]
    tube('Pipe_' + n, P, .0042, 'weave6', cyclic=True)
for n, q in dict(b1=(1.78, 3.42, .92, 2.02), b2=(3.44, 5.02, .92, 2.02), b4=(5.10, 6.20, 2.12, 3.72), b5=(5.10, 6.20, 3.74, 5.70)).items(): pipe(n, *[v + d for v, d in zip(q, (.012, -.012, .012, -.012))], .322, .05)
MAT['gl6'] = real_glass('gl6', lin('#FFFFFF')); MAT['amber6'] = real_glass('amber6', lin('#E9B871'))
def tumbler(n, x, z, y, r, h, fill=.0):
    lathe(n, [(0, 0), (r * .93, 0), (r, .004), (r, h), (r - .0018, h), (r - .0018, .012), (0, .010)], 'gl6', x, z, y, 64)
    if fill: lathe(n + 'w', [(0, .0125), (r - .0022, .0125), (r - .0022, fill), (0, fill)], 'amber6', x, z, y, 64)
tumbler('Jar', 2.00, 1.50, .367, .046, .205, .09); tumbler('Gls', 2.11, 1.63, .367, .034, .075, .03)
for i, (s_, x, y, z, yw, tl, m, sy) in enumerate(((.56, 2.62, .775, 1.36, -12, -17, 'rib6', 1), (.48, 3.06, .735, 1.45, 10, -24, 'olive6', 1), (.54, 4.60, .765, 1.36, 4, -17, 'weave6', 1), (.52, 5.52, .755, 1.52, -42, -18, 'weave6', 1), (.56, 5.76, .775, 2.72, -86, -17, 'weave6', 1), (.55, 5.76, .770, 3.92, -95, -18, 'rib6', 1), (.47, 5.66, .730, 4.36, -78, -25, 'olive6', 1), (.54, 5.74, .765, 4.98, -99, -18, 'weave6', 1))):
    pillow('Cush%d' % i, s_, x, y, z, yw, tl, m, 30 + i, sy=sy)
lathe('Ball', [(.058 * math.sin(t), .058 - .058 * math.cos(t)) for t in np.linspace(.12, math.pi, 28)], 'brass_brushed', 6.05, 3.05, .765, 64) if False else None

# ------------------------------------------------------------------ ковёр
def rug6(x0, x1, z0, z1, step=.0062):
    nx, nz = int((x1 - x0) / step), int((z1 - z0) / step); X, Z = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(z0, z1, nz)); q = np.random.default_rng(5); wx, wz = .10 * fbm(X, Z, 61, 4, .9), .10 * fbm(X, Z, 62, 4, .9)
    f1 = fbm((X + wx) * .55, Z + wz, 63, 6, .42); f2 = fbm((X + wx) * .5, Z + wz, 64, 6, .55); fine = fbm(X, Z, 65, 3, 9); ed = .10 * fine
    pal = np.array([lin(h)[:3] for h in ('#C4B9AB', '#9C9084', '#4F4640', '#7A6E64')]); q1, q2, q3 = np.quantile(f1, (.60, .84)), np.quantile(f2, .86), 0; col = np.broadcast_to(pal[0], (nz, nx, 3)).copy(); sm = lambda v, t: 1 / (1 + np.exp(-(v + ed - t) / .018))
    for v, t, c in ((f1, q1[0], pal[1]), (f1, q1[1], pal[2]), (f2, q2, pal[3])): k = sm(v, t)[..., None]; col = col * (1 - k) + c * k
    col *= (1 + q.normal(0, .10, (nz, nx)))[..., None]; H_ = .008 + .010 * (.45 + .55 * q.uniform(0, 1, (nz, nx))) + .0014 * fbm(X, Z, 66, 3, 1.6); e = np.minimum(np.minimum(X - x0, x1 - X), np.minimum(Z - z0, z1 - Z)); H_ *= np.clip(e / .012, .15, 1); j = step * .22
    P = np.stack([X + q.normal(0, j, X.shape), H_, Z + q.normal(0, j, X.shape)], -1); o = gridmesh('Rug6', P, 'boucle6', uv=np.stack([X, Z], -1)); me = o.data; ca = np.ones((nx * nz, 4), np.float32); ca[:, :3] = np.clip(col, 0, 1).reshape(-1, 3); me.color_attributes.new('pile', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', ca.ravel())
    g = N('rug6'); p, vc = g.add('ShaderNodeBsdfPrincipled'), g.add('ShaderNodeVertexColor'); vc.layer_name = 'pile'; g.link(vc.outputs[0], p.inputs['Base Color']); p.inputs['Roughness'].default_value = .95; p.inputs['Specular IOR Level'].default_value = .15; p.inputs['Sheen Weight'].default_value = .35; g.link(p.outputs[0], g.out.inputs[0]); me.materials[0] = g.m
    box('Rug_b', (x0 + .004, x1 - .004), (.0005, .009), (z0 + .004, z1 - .004), 'sand6', .002)
rug6(1.55, 5.55, 1.55, 6.25)

# ------------------------------------------------------------------ стол и вещи
box('Tb_w', (2.42, 3.14), (.022, .30), (3.12, 5.02), 'woodt', .003); box('Tb_m', (2.86, 4.16), (.022, .425), (2.32, 3.36), 'viola_t', .003); box('Tb_s', (3.05, 3.86), (.022, .335), (3.72, 4.62), 'sand6', .010)
def stand(n, x, z, y, R, h): lathe(n, [(0, 0), (.055, 0), (.058, .006), (.052, .03), (.040, h * .45), (.036, h * .72), (.045, h - .035), (R * .75, h - .018), (R, h - .010), (R + .002, h + .012), (R - .006, h + .012), (R - .010, h - .002), (0, h - .006)], 'blackw', x, z, y, 96)
stand('St1', 3.36, 2.72, .425, .150, .20); stand('St2', 3.68, 2.98, .425, .165, .105)
VX, VZ = 2.76, 3.62; lathe('Vase', [(0, 0), (.058, 0), (.066, .008), (.070, .05), (.062, .14), (.052, .20), (.058, .232), (.0555, .232), (.049, .20), (.059, .14), (.066, .05), (.060, .014), (0, .012)], 'gl6', VX, VZ, .300, 80)
MAT['twig6'] = plain('twig6', '#2A211B', .6, .8, .2)
def twig(p, d, L, r, depth, tag):
    pts = [p]; n = 6
    for k in range(n): d = d + np.array([Rn.normal(0, .10), Rn.normal(.02, .06), Rn.normal(0, .10)]); d /= np.linalg.norm(d); pts.append(pts[-1] + d * L / n)
    tube(tag, [tuple(q) for q in pts], r, 'twig6', list(np.linspace(1, .35, n + 1)))
    if depth:
        for j in range(3): k = Rn.integers(2, n); dd = d + np.array([Rn.normal(0, .5), Rn.uniform(0, .4), Rn.normal(0, .5)]); twig(pts[k], dd / np.linalg.norm(dd), L * Rn.uniform(.35, .6), r * .55, depth - 1, tag + str(j))
for i in range(15): t = Rn.uniform(0, 6.28); twig(np.array([VX + .02 * math.cos(t), .325, VZ + .02 * math.sin(t)]), np.array([.42 * math.cos(t), 1, .42 * math.sin(t)]) / 1.08, Rn.uniform(.48, .72), .0021, 1, 'Twg%d' % i)
def bird(x, z, y, s, yaw):                                          # деревянная птичка: обтекаемое тело, хвост, головка
    n, m = 60, 40; t = np.linspace(0, 1, n); cx = -1 + 2.0 * t; r = .34 * np.sin(np.pi * np.clip(t, 0, 1) ** .72) ** .8 * (.25 + .75 * np.clip(t * 1.9, 0, 1)); cy = .36 + .20 * np.clip((t - .55) / .45, 0, 1) ** 1.6 + .10 * (1 - t) ** 2; th = np.linspace(0, 2 * np.pi, m); T, TH = np.meshgrid(t, th, indexing='ij'); R_ = np.interp(T, t, r); P = np.stack([np.interp(T, t, cx), np.interp(T, t, cy) + R_ * np.sin(TH), R_ * .82 * np.cos(TH)], -1) * s
    o = gridmesh('Bird', P, 'blackw'); o.matrix_world = Matrix.Translation((x, -z, y)) @ Matrix.Rotation(math.radians(yaw), 4, 'Z'); q = lathe('BirdH', [(0, -.2), (.12, -.17), (.2, -.05), (.2, .06), (.13, .16), (0, .2)], 'blackw', 0, 0, 0, 40); q.matrix_world = o.matrix_world @ Matrix.Translation((.80 * s, 0, .80 * s)) @ Matrix.Scale(s, 4); k = lathe('BirdN', [(0, 0), (.045, 0), (.03, .10), (0, .2)], 'blackw', 0, 0, 0, 24); k.matrix_world = o.matrix_world @ Matrix.Translation((.95 * s, 0, .80 * s)) @ Matrix.Rotation(math.pi / 2, 4, 'Y') @ Matrix.Scale(s, 4)
bird(3.48, 4.12, .335, .10, 62)

# ------------------------------------------------------------------ торшер, растение, второй уголок
lx, lz = 1.42, 1.28; lathe('Lm_b', [(0, 0), (.075, 0), (.075, .25), (.071, .255), (0, .255)], 'black6', lx, lz, 0, 64)
for i, (dx, dz) in enumerate(((-.17, .0), (.15, .03), (.0, -.12))): tube('Lm_l%d' % i, [(lx + dx * .25, .02, lz + dz * .3), (lx + dx * .65, .85, lz + dz * .6), (lx + dx, 1.66, lz + dz)], .0055, 'black6')
sh = lathe('Lm_s', [(0, .105), (.10, .098), (.19, .070), (.262, .020), (.272, .0), (.262, -.010), (.18, -.032), (.09, -.044), (0, -.048)], 'shade6', 0, 0, 0, 96); sh.matrix_world = Matrix.Translation((lx, -lz, 1.70)) @ Matrix.Rotation(math.radians(16), 4, 'Y') @ Matrix.Rotation(math.radians(-10), 4, 'X'); light('Lm_p', 'POINT', lx, lz, 1.74, 6, (1, .80, .56), shadow_soft_size=.06)
PX, PZ = 6.02, 6.62; lathe('Pot', [(0, .02), (.20, .02), (.24, .03), (.335, .12), (.372, .24), (.365, .33), (.300, .445), (.235, .490), (.225, .492), (.222, .47), (.235, .44), (0, .43)], 'pot6', PX, PZ, 0, 110); lathe('Pot_d', [(0, 0), (.26, 0), (.275, .012), (.275, .024), (.262, .02), (0, .016)], 'pot6', PX, PZ, 0, 96); lathe('Pot_s', [(0, .455), (.12, .452), (.228, .440)], 'soil6', PX, PZ, 0, 40)
g = N('leaf6'); p, tl, ad, ge, mx = (g.add('ShaderNode' + k) for k in ('BsdfPrincipled', 'BsdfTranslucent', 'MixShader', 'NewGeometry', 'Mix')); mx.data_type = 'RGBA'; mx.inputs[6].default_value, mx.inputs[7].default_value = lin('#1E2A17'), lin('#39452A'); g.link(ge.outputs['Random Per Island'], mx.inputs[0]); g.link(mx.outputs[2], p.inputs['Base Color']); p.inputs['Roughness'].default_value = .38; tl.inputs[0].default_value = lin('#4B6A25'); ad.inputs[0].default_value = .22; g.link(p.outputs[0], ad.inputs[1]); g.link(tl.outputs[0], ad.inputs[2]); g.link(ad.outputs[0], g.out.inputs[0]); MAT['leaf6'] = g.m; MAT['stem6'] = plain('stem6', '#4A3E30', .7, .85, .2)
LV, LF = [], []
def leaflet(o, d, L, w, droop):
    up = np.array([0, 1, 0.]); s_ = np.cross(d, up); s_ /= np.linalg.norm(s_) + 1e-9; n = 13; k0 = len(LV)
    for i in range(n):
        t = i / (n - 1); c_ = o + d * L * t + up * (-droop * L * t * t + .10 * L * t); wd = w * (np.sin(np.pi * min(1, t * .93 + .05)) ** .7) * (1 + .34 * (-1) ** i); nn = np.cross(s_, d)
        LV.extend([tuple(c_ - s_ * wd + nn * wd * .35), tuple(c_), tuple(c_ + s_ * wd + nn * wd * .35)])
    for i in range(n - 1): a_ = k0 + i * 3; LF.extend([(a_, a_ + 1, a_ + 4, a_ + 3), (a_ + 1, a_ + 2, a_ + 5, a_ + 4)])
for s_i, (ax, az, hh) in enumerate(((.02, -.03, 1.62), (-.17, .05, 1.28), (.14, .10, 1.05))):
    st = [np.array([PX + ax * .3 + ax * (t ** 1.3) + .02 * math.sin(5 * t + s_i), .44 + (hh) * t, PZ + az * .3 + az * t ** 1.3]) for t in np.linspace(0, 1, 9)]; tube('Stem%d' % s_i, [tuple(q) for q in st], .015, 'stem6', list(np.linspace(1.1, .5, 9)))
    for k in range(20):
        t = .38 + .62 * k / 19; b_ = np.array([np.interp(t, np.linspace(0, 1, 9), [q[j] for q in st]) for j in range(3)]); th = k * 2.4 + s_i; el = .15 + .85 * (t - .38); pd = np.array([math.cos(th) * math.cos(el), math.sin(el), math.sin(th) * math.cos(el)]); PL = Rn.uniform(.20, .32) * (1.1 - .35 * t); e_ = b_ + pd * PL; tube('Pet%d_%d' % (s_i, k), [tuple(b_), tuple((b_ + e_) / 2 + np.array([0, .02, 0])), tuple(e_)], .0026, 'stem6')
        sd = np.cross(pd, [0, 1, 0]); sd /= np.linalg.norm(sd)
        for j in range(8): ph = 2 * np.pi * j / 8; d = pd * (.35 + .55 * math.cos(ph)) + sd * .9 * math.sin(ph) + np.array([0, -.10, 0]); d /= np.linalg.norm(d); leaflet(e_, d, Rn.uniform(.17, .26) * (.8 + .2 * math.cos(ph)), Rn.uniform(.010, .014), Rn.uniform(.25, .6))
lm = bpy.data.meshes.new('Leaves6'); lm.from_pydata([(p_[0], -p_[2], p_[1]) for p_ in LV], [], LF); lm.polygons.foreach_set('use_smooth', [True] * len(LF)); lm.materials.append(MAT['leaf6']); sc.collection.objects.link(bpy.data.objects.new('Leaves6', lm))
pad('N_b', (-2.7, -.8), (.04, .42), (.75, 1.75), r=.16, crown=.03, puff=.03, seed=41); pad('N_k', (-2.6, -1.2), (.36, .74), (.72, 1.05), r=.15, seed=42); lathe('N_t', [(0, 0), (.24, 0), (.24, .02), (.20, .03), (.20, .30), (.36, .31), (.38, .33), (.38, .345), (0, .345)], 'bronze_dark', -.9, 2.7, 0, 90); box('N_r', (-3.1, -.1), (.001, .012), (.9, 4.2), 'sand6', .004)
put('Gold', imp(find('leafy_x')), -1.8, 1.0) if False else None
for n_, y_, z_ in (('a', (.0, 2.8), (1.0, 1.06)), ('b', (.0, 2.8), (4.74, 4.8)), ('c', (.0, .06), (1.0, 4.8)), ('d', (2.74, 2.8), (1.0, 4.8)), ('e', (0, 2.8), (2.86, 2.94))): box('FrW_' + n_, (X0 - .15, X0 - .08), y_, z_, 'black6', .003)
gridmesh('Glass_w', np.array([[(X0 - .12, 0, 1.0), (X0 - .12, 0, 4.8)], [(X0 - .12, 2.8, 1.0), (X0 - .12, 2.8, 4.8)]], float), 'pane6', smooth=False)
drape('Tulle_w', 1.0, 4.9, X0 + .12, .012, HC - .002, 'tulle6', .09, .036, 13, plane='x'); drape('Drape_w', 4.15, 5.12, X0 + .24, .010, HC - .002, 'drape6', .12, .055, 14, plane='x'); drape('Drape_w2', .35, 1.2, X0 + .24, .010, HC - .002, 'drape6', .12, .055, 15, plane='x')
# золотистое сухое деревце в кашпо
g = N('gold6'); p, tl, ad, ge, rp = (g.add('ShaderNode' + k) for k in ('BsdfPrincipled', 'BsdfTranslucent', 'MixShader', 'NewGeometry', 'ValToRGB')); e = rp.color_ramp.elements; e[0].color, e[1].color = lin('#5E3A18'), lin('#C08A45'); g.link(ge.outputs['Random Per Island'], rp.inputs[0]); g.link(rp.outputs[0], p.inputs['Base Color']); g.link(rp.outputs[0], tl.inputs[0]); p.inputs['Roughness'].default_value = .6; ad.inputs[0].default_value = .35; g.link(p.outputs[0], ad.inputs[1]); g.link(tl.outputs[0], ad.inputs[2]); g.link(ad.outputs[0], g.out.inputs[0]); MAT['gold6'] = g.m
GX, GZ = -2.55, 4.05; lathe('GPot', [(0, 0), (.15, 0), (.16, .01), (.205, .36), (.200, .37), (.19, .36), (.185, .33), (0, .33)], 'black6', GX, GZ, 0, 72); TV, TF = [], []
def gbranch(p, d, L, r, k, tag):
    pts = [p]
    for _ in range(5): d = d + Rn.normal(0, .13, 3) + np.array([0, .03, 0]); d /= np.linalg.norm(d); pts.append(pts[-1] + d * L / 5)
    tube('Gb' + tag, [tuple(q) for q in pts], r, 'twig6', [1, .9, .8, .7, .6, .5])
    if k:
        for j in range(4): dd = d + Rn.normal(0, .75, 3) + np.array([0, .15, 0]); gbranch(pts[2 + j % 4], dd / np.linalg.norm(dd), L * Rn.uniform(.5, .72), r * .6, k - 1, tag + str(j))
    if k < 2:
        for _ in range(34 if k == 0 else 14):
            c = pts[Rn.integers(1, 6)] + Rn.normal(0, .035, 3); u = Rn.normal(0, 1, 3); u /= np.linalg.norm(u); w = np.cross(u, Rn.normal(0, 1, 3)); w /= np.linalg.norm(w); n_ = np.cross(u, w); l, b = Rn.uniform(.022, .042), Rn.uniform(.010, .018); k0 = len(TV); TV.extend(tuple(q) for q in (c, c + u * l * .5 + w * b + n_ * .006, c + u * l * 1.0 + n_ * -.004, c + u * l * .5 - w * b + n_ * .006)); TF.append((k0, k0 + 1, k0 + 2)); TF.append((k0, k0 + 2, k0 + 3))
for i in range(3): gbranch(np.array([GX + .03 * i - .03, .33, GZ]), np.array([.16 * (i - 1), 1, .10 * (1 - i)]), .72, .013, 3, str(i))
lm = bpy.data.meshes.new('GLeaf'); lm.from_pydata([(p_[0], -p_[2], p_[1]) for p_ in TV], [], TF); lm.materials.append(MAT['gold6']); sc.collection.objects.link(bpy.data.objects.new('GLeaf', lm)); print('золотых листьев', len(TF) // 2)
# кресло: букле-валик и чёрные боковины
for i, (cx, cz) in enumerate(((-1.45, 4.55), (-1.75, 3.35))):
    pad('Ch_s%d' % i, (cx - .36, cx + .36), (.30, .47), (cz - .40, cz + .40), r=.075, crown=.02, seed=50 + i); pad('Ch_b%d' % i, (cx - .36, cx + .36), (.47, .74), (cz - .52 + i * .0, cz - .27), r=.12, seed=52 + i); [box('Ch_l%d%d' % (i, j), (cx + sx * .385 - .02, cx + sx * .385 + .02), (0, .50), (cz - .44, cz + .38), 'black6', .012) for j, sx in enumerate((-1, 1))]; box('Ch_u%d' % i, (cx - .37, cx + .37), (.14, .29), (cz - .38, cz + .36), 'black6', .01)
WZD = lambda u, v, h: (u, v, D - h); door('DoorHall', WZD, 1.0, 1.9, 1); door('DoorKit', WZD, 3.5, 4.4, -1)
light('Sun', 'SUN', 0, 0, 5, 8, (1, .87, .70), angle=math.radians(.8))
o = light('Fill6', 'AREA', 3.6, 8.3, 1.9, 5, (1, .93, .84), aim=(0, 1, 0), shape='RECTANGLE', size=5.5, size_y=2.2); o.visible_camera = o.visible_glossy = False
bpy.ops.wm.save_as_mainfile(filepath=a['out'], compress=False); print('объектов', len(bpy.data.objects)); print('ГОТОВО', round(time.time() - T0, 1), 'с')
