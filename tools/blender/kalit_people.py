# -*- coding: utf-8 -*-
"""Живые люди: фотоскан стоящего человека + запись движения актёра (Rocketbox, MIT).
Скан ставится в ту же позу, что и фигура-образец, берёт у неё веса костей и дальше повторяет её движение.
Запуск: scan=P_Philipp_001 map=Philipp_Summer_Diffuse av=Male_Adult_01 anim=m_walk_neutral_01 idle=m_idle_neutral_01 yaw=0 out=файл.npz [test=кадр.png]"""
import bpy, sys, os, glob, math
import numpy as np
from mathutils import Matrix, Vector, kdtree
a = dict(x.split('=', 1) for x in sys.argv[sys.argv.index('--') + 1:])
IN = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets-inbox'); RB = os.path.join(IN, 'street_v5', 'rocketbox'); PX = os.path.join(IN, 'people_xoio', 'x')
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = 30


def imp(p, **k):
    b, ac = set(bpy.data.objects), set(bpy.data.actions); bpy.ops.import_scene.fbx(filepath=p, **k)
    return [o for o in bpy.data.objects if o not in b], [x for x in bpy.data.actions if x not in ac]


av = a['av']; new, _ = imp(glob.glob(os.path.join(RB, 'Avatars', '*', av, 'Export', av + '.fbx'))[0], use_anim=False)
arm = [o for o in new if o.type == 'ARMATURE'][0]; ms = [o for o in new if o.type == 'MESH']; hi = [o for o in ms if 'hipoly' in o.name.lower()] or ms[:1]; body = hi[0]
for o in ms:
    if o is not body: bpy.data.objects.remove(o)


def pose(anim):
    """Матрицы костей в мире и вершины образца по кадрам записи."""
    new, acts = imp(os.path.join(RB, 'anim', anim + '.fbx')); ref = [o for o in new if o.type == 'ARMATURE'][0]; act = max(acts, key=lambda x: len(x.fcurves)); f0, f1 = map(int, act.frame_range); cs = []
    c = arm.constraints.new('COPY_TRANSFORMS'); c.target = ref; cs.append((arm, c))
    for pb in arm.pose.bones:
        if pb.name in ref.pose.bones: c = pb.constraints.new('COPY_ROTATION'); c.target = ref; c.subtarget = pb.name; cs.append((pb, c))
    def at(f):
        sc.frame_set(int(f)); bpy.context.view_layer.update(); return {pb.name: np.array(arm.matrix_world @ pb.matrix) for pb in arm.pose.bones}
    def verts():
        e = body.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = e.to_mesh(); q = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('co', q); q = q.reshape(-1, 3); M = np.array(e.matrix_world); return q @ M[:3, :3].T + M[:3, 3]
    def off():
        for o, c in cs: o.constraints.remove(c)
        for o in new: bpy.data.objects.remove(o)
    return at, verts, f0, f1, off


at, verts, f0, f1, off = pose(a['idle']); fi = f0 + int(a.get('if', 0)); M0 = at(fi); T0 = verts(); off()
G = [g.name for g in body.vertex_groups]; WT = np.zeros((len(body.data.vertices), len(G)))
for v in body.data.vertices:
    for g in v.groups: WT[v.index, g.group] = g.weight
WT /= np.maximum(WT.sum(1, keepdims=True), 1e-9)
b = set(bpy.data.objects); bpy.ops.wm.obj_import(filepath=glob.glob(PX + '/*.obj')[0], use_split_groups=True, use_split_objects=True)
for o in [o for o in bpy.data.objects if o not in b]:
    if o.name == a['scan']: scan = o
    else: bpy.data.objects.remove(o)
me = scan.data; me.transform(scan.matrix_world); scan.matrix_world = Matrix(); V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3) * .01
H = float(a.get('h', 1.78)); V *= H / np.ptp(V[:, 2]); t = math.radians(float(a.get('yaw', 0))); V = V @ np.array([[math.cos(t), math.sin(t), 0], [-math.sin(t), math.cos(t), 0], [0, 0, 1]]); V[:, 2] -= V[:, 2].min()
kT = H / np.ptp(T0[:, 2]); T1 = T0 * kT; T1[:, 2] -= T1[:, 2].min()
mid = lambda Q: np.median(Q[(Q[:, 2] > H * .5) & (Q[:, 2] < H * .62)], 0); d = mid(T1) - mid(V); V[:, :2] += d[:2]; zoff = (T0 * kT)[:, 2].min()
print('рост образца', np.ptp(T0[:, 2]).round(3), 'ширина образца', np.ptp(T1, 0).round(2), 'скана', np.ptp(V, 0).round(2))
def legs(Q):
    """Середины ног по высоте: на каждом срезе две кучки точек, левая и правая."""
    zs = np.linspace(.03, .32, 20) * H; C = []; c = None
    for z in zs[::-1]:
        q = Q[np.argsort(np.abs(Q[:, 2] - z))[:max(24, int((np.abs(Q[:, 2] - z) < .014 * H).sum()))]][:, :2]
        if c is None: m_ = q.mean(0); c = np.array([m_ - [.09, 0], m_ + [.09, 0]])
        for _ in range(12): k = ((q[:, None] - c[None]) ** 2).sum(-1).argmin(1); c = np.array([q[k == i].mean(0) if (k == i).any() else c[i] for i in (0, 1)])
        C.append(c.copy())
    C = np.array(C[::-1]); K_ = np.ones(5) / 5
    return zs, np.stack([np.convolve(np.pad(C[:, i, j], 2, mode='edge'), K_, 'valid') for i in (0, 1) for j in (0, 1)], 1).reshape(-1, 2, 2)
if a.get('fit', '1') == '1':                                         # ноги скана ставим туда же, где стоят ноги образца
    zs, CS = legs(V); _, CT = legs(T1); z = V[:, 2]; cs, ct = [np.stack([[np.interp(z, zs, C[:, i, j]) for j in (0, 1)] for i in (0, 1)]).transpose(2, 0, 1) for C in (CS, CT)]
    if a.get('hipfit', '1') == '1': d2 = (CT[-5:] - CS[-5:]).mean((0, 1)); V[:, :2] += d2; CS = CS + d2; cs = cs + d2   # корпус ставим по бёдрам, а не по рукам
    side = ((V[:, None, :2] - cs) ** 2).sum(-1).argmin(1); k_ = np.clip((.53 * H - z) / (.16 * H), 0, 1); mv = (ct - cs)[np.arange(len(V)), side]; print('ноги сдвинуты до, см', (np.abs(mv[z < .2 * H]).max(0) * 100).round(1)); V[:, :2] += mv * k_[:, None]
V0 = V.copy(); V[:, 2] += zoff; T1[:, 2] += zoff
kd = kdtree.KDTree(len(T1)); [kd.insert(Vector(p), i) for i, p in enumerate(T1)]; kd.balance(); Ws = np.zeros((len(V), len(G))); D = []
for i, p in enumerate(V):
    n = kd.find_n(Vector(p), 6); w = np.array([1 / (q[2] + .004) ** 2 for q in n]); w /= w.sum(); D.append(n[0][2])
    for q, w_ in zip(n, w): Ws[i] += WT[q[1]] * w_
E_ = np.array([e.vertices[:] for e in me.edges]); deg = np.bincount(E_.ravel(), minlength=len(V))[:, None]
for _ in range(int(a.get('smooth', 8))):                             # мягкие переходы на суставах
    s = np.zeros_like(Ws); np.add.at(s, E_[:, 0], Ws[E_[:, 1]]); np.add.at(s, E_[:, 1], Ws[E_[:, 0]]); Ws = .5 * Ws + .5 * s / np.maximum(deg, 1)
ARM = np.array([any(k in g.lower() for k in ('arm', 'hand', 'finger', 'clavicle')) and 'clavicle' not in g.lower() for g in G]); ch = [i for i, g in enumerate(G) if g.lower().endswith('spine2')] or [i for i, g in enumerate(G) if 'spine' in g.lower()][-1:]
if a.get('arms') == 'body':                                          # руки сложены или на поясе: едут вместе с грудью
    Ws[:, ch[0]] += Ws[:, ARM].sum(1); Ws[:, ARM] = 0
elif a.get('arms') == 'skin':                                        # голые руки отделяем от одежды по цвету фотокожи
    im = bpy.data.images.load(os.path.join(PX, '01_maps', a['map'] + '.jpg')); w_, h_ = im.size; px = np.empty(w_ * h_ * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(h_, w_, 4)[..., :3]; L_ = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', L_); q = np.empty(len(L_) * 2); me.uv_layers.active.data.foreach_get('uv', q); q = q.reshape(-1, 2) % 1
    C = px[(q[:, 1] * (h_ - 1)).astype(int), (q[:, 0] * (w_ - 1)).astype(int)]; sk = np.zeros(len(V)); np.add.at(sk, L_, ((C[:, 0] > C[:, 2] * 1.45) & (C[:, 0] > .16)).astype(float)); sk /= np.maximum(np.bincount(L_, minlength=len(V)), 1)
    x = V[:, 0] - np.median(V[:, 0]); z = V0[:, 2] / H; zone = (z > .40) & (z < .74) & (np.abs(x) > .10); 
    for _ in range(6): s = np.zeros(len(V)); np.add.at(s, E_[:, 0], sk[E_[:, 1]]); np.add.at(s, E_[:, 1], sk[E_[:, 0]]); sk = .5 * sk + .5 * s / np.maximum(deg[:, 0], 1)
    hand = zone & (sk > .42); TA = [i for i in range(len(T1)) if WT[i, ARM].sum() > .9]; k2 = kdtree.KDTree(len(TA)); [k2.insert(Vector(T1[i]), i) for i in TA]; k2.balance()
    for i in np.where(hand)[0]: n = k2.find_n(Vector(V[i]), 6); Ws[i] = np.mean([WT[q_[1]] for q_ in n], 0)
    no = ~hand & (z < .60) & (z > .2); TB = [i for i in range(len(T1)) if WT[i, ARM].sum() < .05]; k3 = kdtree.KDTree(len(TB)); [k3.insert(Vector(T1[i]), i) for i in TB]; k3.balance()   # бедро рядом с ладонью берёт веса только у ноги
    for i in np.where(no)[0]: Ws[i] = np.mean([WT[q_[1]] for q_ in k3.find_n(Vector(V[i]), 6)], 0)
    HAND = hand; print('вершин рук', hand.sum())
bad = Ws.sum(1) < 1e-6; Ws[bad, ch[0]] = 1
Ws /= Ws.sum(1, keepdims=True); print('расстояние до образца, см', (np.percentile(D, [50, 90, 99]) * 100).round(1))
S_ = np.diag([kT, kT, kT, 1]); Si = np.linalg.inv(S_); V4 = np.c_[V, np.ones(len(V))]
at, verts, f0, f1, off = pose(a['anim']); n = int(a.get('n', 0)) or f1 - f0; fr = np.linspace(f0, f1, n, endpoint=False).round().astype(int); P = []; TT = []
for f in fr:
    M = at(f); q = np.zeros_like(V)
    for j, g in enumerate(G):
        if g in M: q += Ws[:, j:j + 1] * (V4 @ (S_ @ M[g] @ np.linalg.inv(M0[g]) @ Si).T)[:, :3]
    P.append(q); TT.append(verts() * kT)
P = np.array(P); P[..., 2] -= np.percentile(P[..., 2].min(1), 50); hip = P.mean(1); print('кадров', n, 'сдвиг за цикл', (hip[-1] - hip[0]).round(2), f0, f1)
np.savez_compressed(a['out'], P=P.astype(np.float32), V=V0.astype(np.float32), hip=hip)
ed = np.linalg.norm(P[:, E_[:, 0]] - P[:, E_[:, 1]], axis=2).max(0); e0 = np.linalg.norm(V0[E_[:, 0]] - V0[E_[:, 1]], axis=1); tear = {tuple(sorted(e)) for e, k_ in zip(E_.tolist(), (ed > e0 * 2.6 + .012)) if k_}
F = [tuple(p.vertices) for p in me.polygons]; keep = [not any(tuple(sorted((f[i], f[i - 1]))) in tear for i in range(len(f))) for f in F]; 
if 'HAND' in globals(): keep = [k_ and not (0 < sum(HAND[list(f)]) < len(f) and V0[f[0], 2] < .53 * H) for f, k_ in zip(F, keep)]
par = list(range(len(V0)))                                           # отдельные клочки меньше 150 граней выбрасываем
def root(i):
    while par[i] != i: par[i] = par[par[i]]; i = par[i]
    return i
for f, k_ in zip(F, keep):
    if k_:
        for j in f[1:]: par[root(j)] = root(f[0])
cnt = {}
for f, k_ in zip(F, keep):
    if k_: cnt[root(f[0])] = cnt.get(root(f[0]), 0) + 1
keep = [k_ and cnt[root(f[0])] > 150 for f, k_ in zip(F, keep)]; print('порванных граней убрано', len(F) - sum(keep)); lk = np.repeat(np.array(keep), [len(f) for f in F]); F = [f for f, k_ in zip(F, keep) if k_]; uv = me.uv_layers.active.data; m2 = bpy.data.meshes.new('man'); m2.from_pydata([tuple(p) for p in V0], [], F); u2 = m2.uv_layers.new(); q = np.empty(len(uv) * 2); uv.foreach_get('uv', q); q = q.reshape(-1, 2)[lk].ravel(); u2.data.foreach_set('uv', q); m2.polygons.foreach_set('use_smooth', [True] * len(F))
m = bpy.data.materials.new('Scan'); m.use_nodes = True; nt = m.node_tree; p_ = nt.nodes['Principled BSDF']; tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(os.path.abspath(os.path.join(PX, '01_maps', a['map'] + '.jpg'))); nt.links.new(tx.outputs[0], p_.inputs['Base Color']); p_.inputs['Roughness'].default_value = .75; p_.inputs['Specular IOR Level'].default_value = .25; m2.materials.append(m)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.data.libraries.write(a['out'].replace('.npz', '.blend'), {m2}, fake_user=True)
if a.get('test'):                                                   # контрольный лист: поза скана, образец поверх, кадры шага
    def add(pts, x, faces=F, mesh=None):
        k = m2.copy() if faces is F else bpy.data.meshes.new('t')
        if faces is not F: k.from_pydata([tuple(p) for p in pts], [], faces)
        else: k.vertices.foreach_set('co', pts.ravel())
        o = bpy.data.objects.new('t', k); o.location = (x, 0, 0); sc.collection.objects.link(o)
    c0 = V0.mean(0); add(V0 - [c0[0], c0[1], 0], 0)
    for i in range(6): q = P[i * n // 6]; c_ = q.mean(0); add(q - [c_[0], c_[1], 0], 1.1 + i)
    cd = bpy.data.cameras.new('c'); cd.type = 'ORTHO'; cd.ortho_scale = 8.2; c = bpy.data.objects.new('c', cd); sc.collection.objects.link(c); sc.camera = c; sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.color_type = 'TEXTURE'; sh.light = 'FLAT'; sc.view_settings.view_transform = 'Standard'; sc.world = bpy.data.worlds.new('w'); sc.world.color = (.35, .35, .35); sc.render.resolution_x, sc.render.resolution_y = 1800, 460
    for s, (loc, rot) in enumerate((((3.5, -9, .95), 0), ((3.5, 9, .95), math.pi))): c.location = loc; c.rotation_euler = (math.pi / 2, 0, rot); sc.render.filepath = a['test'].replace('.png', '%d.png' % s); bpy.ops.render.render(write_still=True)
    for o in bpy.data.objects:
        if o.type == 'MESH': o.rotation_euler = (0, 0, math.pi / 2)
    c.location, c.rotation_euler = (3.5, -9, .95), (math.pi / 2, 0, 0); sc.render.filepath = a['test'].replace('.png', '2.png'); bpy.ops.render.render(write_still=True)
print('ГОТОВО')
