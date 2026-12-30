# -*- coding: utf-8 -*-
"""Настоящие ткани в комнатах: подушки надуты физикой, одеяло и плед упали на кровать и легли складками. Место, размер и материалы прежние.
run.ps1 kalit_soft.py <лог> src=сцена.blend out=копия.blend — исходник только читается."""
import bpy, bmesh, re, sys, math, time, random
import numpy as np
from mathutils import Matrix, Vector, noise
a = dict(x.split('=', 1) for x in sys.argv[sys.argv.index('--') + 1:]); assert a['src'].replace('\\', '/').lower() != a['out'].replace('\\', '/').lower()
bpy.ops.wm.open_mainfile(filepath=a['src'], use_scripts=False); sc = bpy.context.scene; OB = bpy.data.objects; T0 = time.time(); random.seed(7)
PIL = re.compile(r'(Cush\d+|Pl\d+|\w+_pl\d+)$')                          # подушки отдельных комнат и общей квартиры (B2_pl0…)
S0 = bpy.data.scenes.new('Sim'); S0.gravity = (0, 0, -9.81); S0.frame_start = 1      # считаем в пустой сцене: остальная комната не мешает


def verts(o):
    v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', v); M = np.array(o.matrix_world); return v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]


def density(o):                                                      # сколько единиц развёртки на метр: рисунок ткани останется того же размера
    uv = o.data.uv_layers.active
    if not uv: return 1.0
    A = sum(p.area for p in list(o.data.polygons)[::7]); q = np.empty(len(uv.data) * 2, np.float32); uv.data.foreach_get('uv', q); q = q.reshape(-1, 2); B = 0
    for p in list(o.data.polygons)[::7]: z = q[list(p.loop_indices)]; B += abs(sum(z[i - 1][0] * z[i][1] - z[i][0] * z[i - 1][1] for i in range(len(z)))) / 2
    return math.sqrt(B / A) if A and B else 1.0


def run(o, frames):
    m = next(x for x in o.modifiers if x.type == 'CLOTH'); m.point_cache.frame_start, m.point_cache.frame_end = 1, frames; S0.frame_end = frames
    w = bpy.context.window; w.scene = S0
    for f in range(1, frames + 1): S0.frame_set(f)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); S0.frame_set(1); return me


def cloth(o, mass, tens, bend, **k):
    m = o.modifiers.new('cloth', 'CLOTH'); s, c = m.settings, m.collision_settings; s.quality, s.mass, s.air_damping = 7, mass, 1.5; s.tension_stiffness = s.compression_stiffness = tens; s.shear_stiffness = tens / 4; s.bending_stiffness = bend
    s.tension_damping = s.compression_damping = 5; s.bending_damping = .6; c.distance_min = .006; c.collision_quality = 4
    for n, v in k.items(): setattr(s if hasattr(s, n) else c, n, v)
    return m


def pillow(w, h, seed, press):                                        # два слоя ткани сшиты по краю и надуты; пустота в углах даёт заломы у швов
    n = 44; b = bmesh.new(); G = {}; r = random.Random(seed)
    for sd in (0, 1):
        for i in range(n + 1):
            for j in range(n + 1):
                e = i in (0, n) or j in (0, n)
                if sd and e: G[1, i, j] = G[0, i, j]; continue
                u, v = i / n * 2 - 1, j / n * 2 - 1; g_ = lambda q, c: 1 - (.030 + .014 * noise.noise((seed * 3.1, c, q * 1.3))) * (1 - q * q); pin = g_(u, 1 if v > 0 else 2); piv = g_(v, 3 if u > 0 else 4)     # шов держит форму: край втянут к середине на 2–5 %
                z = (.012 + .010 * noise.noise(Vector((u * 2.2 + seed * 9, v * 2.2, sd * 5)))) * (1 - max(abs(u), abs(v)) ** 8) * (-1 if sd else 1)
                G[sd, i, j] = b.verts.new((u * w / 2 * piv, v * h / 2 * pin, z))
    L = b.loops.layers.uv.new('UV')
    for sd in (0, 1):
        for i in range(n):
            for j in range(n):
                q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; q = q[::-1] if sd else q; f = b.faces.new([G[(sd, *t)] for t in q]); f.smooth = True
                for l, t in zip(f.loops, q): l[L].uv = (t[0] / n * w, t[1] / n * h)
    me = bpy.data.meshes.new('PilSim'); b.to_mesh(me); b.free(); o = bpy.data.objects.new('PilSim', me); S0.collection.objects.link(o)
    vg = o.vertex_groups.new(name='shov'); vg.add([i * (n + 1) + j for i in range(n + 1) for j in range(n + 1) if i in (0, n) or j in (0, n)], 1, 'REPLACE')
    m = cloth(o, .25, 22, .35, use_pressure=True, uniform_pressure_force=press, shrink_min=-float(a.get('zapas', .05)), vertex_group_mass='shov'); m.settings.effector_weights.gravity = 0; me2 = run(o, 45); bpy.data.objects.remove(o); return me2


pairs = [] if a.get('only') else sorted({o.name[:-1] for o in OB if o.name[-1:] == 'a' and o.name[:-1] + 'b' in OB and PIL.match(o.name[:-1])}); k = 0
for nm in pairs:
    A, B = OB[nm + 'a'], OB[nm + 'b']; V = np.vstack([verts(A), verts(B)]); c = V.mean(0); _, E = np.linalg.eigh(np.cov((V - c).T)); N = Vector(E[:, 0]); up = Vector((0, 0, 1)); v = (up - N * N.dot(up)).normalized(); u = v.cross(N).normalized(); N = u.cross(v)
    R = np.array([u, v, N]); X = (V - c) @ R.T; w, h, t = X.max(0) - X.min(0); mid = c + ((X.max(0) + X.min(0)) / 2) @ R; dens = density(A)
    me = pillow(w * 1.05, h * 1.05, k, float(a.get('press', 2.4)) * (1 if w > .5 else .85)); P = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3); ex = P.max(0) - P.min(0)
    P = (P - (P.max(0) + P.min(0)) / 2) * [w / ex[0], h / ex[1], t * .97 / ex[2]]                                            # тот же габарит: подушка не войдёт в диван
    if a.get('test'): sys.exit()
    y = P[:, 1] / (h / 2); x = P[:, 0] / (w / 2); P[:, 1] -= .022 * h * np.exp(-(x / .38) ** 2) * np.clip(y, 0, 1) ** 2; P[:, 2] += .010 * (1 - y)                          # вмятина сверху и лёгкая посадка вниз
    ang = math.radians(random.uniform(-4, 4)); Rt = np.array([[math.cos(ang), -math.sin(ang), 0], [math.sin(ang), math.cos(ang), 0], [0, 0, 1]]); P = P @ Rt.T; W = P @ R + np.array(mid)
    W[:, 2] += V[:, 2].min() - W[:, 2].min(); me.vertices.foreach_set('co', W.astype(np.float32).ravel()); uv = me.uv_layers[0].data; q = np.empty(len(uv) * 2, np.float32); uv.foreach_get('uv', q); uv.foreach_set('uv', q * dens)
    me.uv_layers[0].name = A.data.uv_layers[0].name if A.data.uv_layers else 'UV'; me.materials.clear(); me.materials.append(A.data.materials[0]); o = bpy.data.objects.new(nm + 'S', me); A.users_collection[0].objects.link(o); s = o.modifiers.new('S', 'SUBSURF'); s.levels = s.render_levels = 1
    for z in (A, B): bpy.data.objects.remove(z)
    k += 1; print('подушка', nm, [round(float(z), 2) for z in (w, h, t)], round(dens, 2), round(time.time() - T0), 'с', flush=True)


def cords():                                                          # старый кант висел по прежней форме; новый идёт точно по шву новой подушки
    n = 44
    for o in [o for o in OB if o.type == 'MESH' and o.name.endswith('S') and PIL.match(o.name[:-1])]:
        old = OB.get(o.name[:-1] + 'k')
        if not old: continue
        ix = [j for j in range(n)] + [i * (n + 1) + n for i in range(n)] + [n * (n + 1) + n - j for j in range(n)] + [(n - i) * (n + 1) for i in range(n)]; V = verts(o)
        c = bpy.data.curves.new(o.name + 'k', 'CURVE'); c.dimensions, c.bevel_depth, c.bevel_resolution, c.resolution_u = '3D', .0032, 2, 2; sp = c.splines.new('POLY'); sp.points.add(len(ix) - 1); sp.use_cyclic_u = True
        for q, k in zip(sp.points, ix): q.co = (*map(float, V[k]), 1)
        for m in old.data.materials: c.materials.append(m)
        z = bpy.data.objects.new(o.name[:-1] + 'kant', c); o.users_collection[0].objects.link(z); bpy.data.objects.remove(old); print('кант', z.name, flush=True)
    for q in ('Duvet', 'Throw'):
        if q not in OB and q + '.001' in OB: OB[q + '.001'].name = q
    for o in [o for o in OB if o.name.startswith('BenchSeam')]: bpy.data.objects.remove(o)      # петли швов торчали над банкеткой; канавка между подушками видна и так
    for o in [o for o in OB if o.name == 'Throw' or o.name.endswith('_thr')]:
        if not o.get('leg'): o.location.z -= .011; o['leg'] = 1      # зазор расчёта столкновений: плед ложится на одеяло без чёрной щели
    for d in [o for o in OB if o.name in ('Duvet', 'Throw') or o.name.endswith(('_duv', '_thr'))]:                      # плед мнётся по той же формуле: лежит на складках одеяла, а не протыкается ими
        if not d or d.get('myat') or not d.modifiers.get('S'): continue               # помятость прямо в сетке: мягкие волны и тонкие заломы, на свисающих краях они идут вниз
        if 'Melk' in d.modifiers: d.modifiers.remove(d.modifiers['Melk'])
        d.modifiers['S'].levels = d.modifiers['S'].render_levels = 2; me = bpy.data.meshes.new_from_object(d.evaluated_get(bpy.context.evaluated_depsgraph_get())); q = len(me.vertices)
        P = np.empty(q * 3, np.float32); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3); N = np.empty(q * 3, np.float32); me.vertex_normals.foreach_get('vector', N); N = N.reshape(-1, 3); D = np.empty(q, np.float32)
        for i in range(q):
            x, y, z = map(float, P[i]); wx, wy = .25 * noise.noise((x * 1.6, y * 1.6, 4)), .25 * noise.noise((x * 1.6, y * 1.6, 9)); v_ = (x + wx) * 3.0, (y + wy) * 2.2, z * 1.1
            r1 = 1 - abs(noise.noise(v_)) * 2.4; r2 = 1 - abs(noise.noise((v_[0] * 2.3 + 7, v_[1] * 2.0, v_[2] * 1.6))) * 2.4; D[i] = .010 * noise.noise((x * 4, y * 4, z * 2 + 3)) + .010 * max(r1, 0) ** 3 + .004 * max(r2, 0) ** 3
        me.vertices.foreach_set('co', (P + N * D[:, None]).ravel()); d.modifiers.clear(); d.data = me; d['myat'] = 1; assert q > 40000, q; print('помято', d.name, q, flush=True)



def solid(names):                                                     # твёрдые тела кровати для падения ткани
    out = []
    for n in names:
        me = OB[n].data.copy(); me.transform(OB[n].matrix_world); me.materials.clear(); o = bpy.data.objects.new('C_' + n, me); S0.collection.objects.link(o)
        if len(me.polygons) > 9000: d = o.modifiers.new('d', 'DECIMATE'); d.ratio = 9000 / len(me.polygons)
        o.modifiers.new('c', 'COLLISION'); o.collision.thickness_outer = .008; o.collision.cloth_friction = 40; o.collision.damping = .5; out.append(o)
    return out


def sheet(name, old, cx, cy, w, l, z, n, squeeze, wave, mass, bend, frames, thick, rot=0, cr=0):
    b = bmesh.new(); nx, ny = int(w / n), int(l / n); g = [[b.verts.new((0, 0, 0)) for j in range(ny + 1)] for i in range(nx + 1)]; L = b.loops.layers.uv.new('UV'); ca, sa = math.cos(rot), math.sin(rot)
    for i in range(nx + 1):
        for j in range(ny + 1):
            x, y = (i / nx - .5) * w, (j / ny - .5) * l
            if cr:                                                    # скруглённые углы у ног: квадратный угол ложился на пол острым «плавником»
                u, v = abs(x) - (w / 2 - cr), -y - (l / 2 - cr)
                if u > 0 and v > 0: q = max(u, v) / math.hypot(u, v); x, y = math.copysign(w / 2 - cr + u * q, x), -(l / 2 - cr + v * q)
            e = .02 * noise.noise(Vector((x * 1.7, y * 1.7, 3 + mass))); h = wave * (noise.noise(Vector((x * 2.1 + y * .8, y * 1.3, mass * 7))) + .5 * noise.noise(Vector((x * 5, y * 3.4, 1 + mass))))
            x1, y1 = x * squeeze + e, y * squeeze - e; g[i][j].co = (cx + x1 * ca - y1 * sa, cy + x1 * sa + y1 * ca, z + h)
    for i in range(nx):
        for j in range(ny):
            f = b.faces.new([g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]]); f.smooth = True
            for lp, (p, q) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): lp[L].uv = (p / nx * w, q / ny * l)
    me = bpy.data.meshes.new(name); b.to_mesh(me); b.free(); o = bpy.data.objects.new(name, me); S0.collection.objects.link(o)
    m = cloth(o, mass, 14, bend, shrink_min=-(1 / squeeze - 1), use_self_collision=False); m.settings.use_dynamic_mesh = False; r = run(o, frames); bpy.data.objects.remove(o)
    dens = density(OB[old[0]]); q = r.uv_layers[0].data; z_ = np.empty(len(q) * 2, np.float32); q.foreach_get('uv', z_); q.foreach_set('uv', z_ * dens); r.uv_layers[0].name = OB[old[0]].data.uv_layers[0].name if OB[old[0]].data.uv_layers else 'UV'
    r.materials.clear(); r.materials.append(OB[old[0]].data.materials[0]); col = OB[old[0]].users_collection[0]; c = bpy.data.objects.new(name + '_c', r.copy()); S0.collection.objects.link(c); c.modifiers.new('c', 'COLLISION'); c.collision.thickness_outer = thick + .006; c.collision.cloth_friction = 80
    o = bpy.data.objects.new(name, r); col.objects.link(o); d = o.modifiers.new('T', 'SOLIDIFY'); d.thickness, d.offset = thick, 1; s = o.modifiers.new('S', 'SUBSURF'); s.levels = s.render_levels = 1
    for z in old: bpy.data.objects.remove(OB[z])
    o.name = name                                                     # старое имя освободилось: без этого остаётся Duvet.001 и доводка его не находит
    V = verts(o); print('ткань', name, V.min(0).round(2), V.max(0).round(2), round(time.time() - T0), 'с', flush=True); return o


def floor():
    fl = bpy.data.meshes.new('F'); fl.from_pydata([(-1, -11, .02), (18, -11, .02), (18, 1, .02), (-1, 1, .02)], [], [(0, 1, 2, 3)]); fo = bpy.data.objects.new('F', fl); S0.collection.objects.link(fo); fo.modifiers.new('c', 'COLLISION')


if 'Duvet' in OB and not a.get('only'):
    solid(['Bed_base', 'Bed_mat']); floor()
    sheet('Duvet', ['Duvet', 'DuvFold'], 3.3, -1.80, 2.62, 2.45, .70, .034, .94, .05, .5, 1.6, 60, .034)
    sheet('Throw', ['Throw', 'Throw2'], 3.27, -2.02, 2.80, .95, .84, .028, .92, .06, .28, .5, 60, .008, math.radians(-3))
BEDS = [] if a.get('only') else [o.name[:-4] for o in OB if o.name.endswith('_duv')]
if BEDS: floor()
for q, t in enumerate(BEDS):                                          # кровати общей квартиры: изголовье там, где подушки; тумбы рядом — тоже препятствие
    m = verts(OB[t + '_mat']); lo, hi = m.min(0), m.max(0); c = (lo + hi) / 2; p = np.mean([verts(o).mean(0) for o in OB if o.type == 'MESH' and o.name.startswith(t + '_pl')], 0) - c; ax = 0 if abs(p[0]) > abs(p[1]) else 1; h = np.zeros(2); h[ax] = np.sign(p[ax])
    L_, w_ = (hi - lo)[ax], (hi - lo)[1 - ax]; at = lambda d: c[:2] + h * (L_ / 2 - d); rot = math.atan2(-h[0], h[1]); near = lambda o: o.name.startswith(('Nb', 'Nm', t + '_head')) and o.type == 'MESH' and np.abs(verts(o).mean(0)[:2] - c[:2]).max() < 2
    solid([t + '_base', t + '_mat'] + [o.name for o in list(OB) if near(o)]); print('кровать', t, 'изголовье', h, 'размер', round(float(w_), 2), round(float(L_), 2), flush=True)
    x, y = at(.21 + (L_ + .12) / 2); sheet(t + '_duv', [t + '_duv', t + '_fold'], x, y, (w_ + .50) / .94, (L_ + .12) / .94, .70, .034, .94, .05, .5 + q * .01, 1.6, 60, .034, rot, .42)
    x, y = at(L_ * .66); sheet(t + '_thr', [t + '_thr', t + '_thr2'], x, y, (w_ + .60) / .92, .90, .75, .028, .92, .06, .28 + q * .01, .5, 60, .008, rot + math.radians((-3, 2, -2)[q % 3]))
    for o in [o for o in OB if o.name.startswith(t + '_fr')]: bpy.data.objects.remove(o)      # бахрома стояла по старому краю пледа
bpy.context.window.scene = sc; bpy.context.view_layer.update()      # сначала вернуться в комнату: в чужой сцене толщина и сглаживание не считаются
if not a.get('nocords'): cords()
bpy.data.scenes.remove(S0)
bpy.ops.wm.save_as_mainfile(filepath=a['out'], compress=False, relative_remap=False); print('ГОТОВО', round(time.time() - T0), 'с')
