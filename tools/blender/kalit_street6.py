# -*- coding: utf-8 -*-
"""Улица, версия 6: живые кроны, люди с фотоскана, асфальт со следами шин и латками. Открывает готовую сцену дома и меняет в ней только это.
run.ps1 kalit_street6.py <лог> blend=kalit_tower.blend out=kalit_street6.blend"""
import bpy, sys, os, math, glob, random
import numpy as np
from mathutils import Matrix, Vector
a = dict(x.split('=', 1) for x in sys.argv[sys.argv.index('--') + 1:]); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); INBOX = os.path.join(ROOT, 'assets-inbox')
ROW = a.get('row')
(bpy.ops.wm.read_factory_settings(use_empty=True) if ROW else bpy.ops.wm.open_mainfile(filepath=a['blend'], use_scripts=False)); sc = bpy.context.scene; RN = random.Random(11)
# ---------------- деревья
if ROW: bpy.ops.mesh.primitive_plane_add(size=200); ld = bpy.data.lights.new('Sun', 'SUN'); ld.angle = .01; o = bpy.data.objects.new('Sun', ld); sc.collection.objects.link(o); [o_.name for o_ in []]
TREES = []
for d in ('4c89fc98', 'e7032d9a'):
    for p in glob.glob(os.path.join(INBOX, 'blenderkit', d + '*', 'a.blend')):
        with bpy.data.libraries.load(p) as (src, dst): dst.objects = list(src.objects)
        ms = [o for o in dst.objects if o and o.type == 'MESH']
        if not ms: continue
        o = max(ms, key=lambda q: len(q.data.polygons)); me = o.data; me.transform(Matrix.Diagonal((*o.scale, 1))); c = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', c); c = c.reshape(-1, 3); lo, hi = c.min(0), c.max(0); base = c[c[:, 2] < lo[2] + .02 * (hi[2] - lo[2])].mean(0); me.transform(Matrix.Translation((-base[0], -base[1], -lo[2]))); TREES.append((me, float(hi[2] - lo[2]))); print('дерево', d, (hi - lo).round(1), len(me.polygons), [m.name for m in me.materials if m])
lp = glob.glob(os.path.join(INBOX, 'blenderkit', 'a1ced0a5*', 'a.blend'))[0]; LC = bpy.data.collections.new('Linden6')
with bpy.data.libraries.load(lp) as (src, dst): dst.objects = list(src.objects)
for o in dst.objects:
    if o and o.type == 'MESH' and ('canopy' in o.name or 'trunk' in o.name): LC.objects.link(o)
    elif o: print('липа, запас', o.name) if 'variant' not in o.name else None
print('липа: частей', len(LC.objects), [x.type for x in LC.objects[0].modifiers])
for m in bpy.data.materials:
    if m.name.startswith('Linden | leaf tone'):
        for p_ in [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']: print(m.name, [round(v, 3) for v in p_.inputs['Base Color'].default_value], 'связь', bool(p_.inputs['Base Color'].links), 'просвет', round(p_.inputs['Transmission Weight'].default_value, 2), [n.type for n in m.node_tree.nodes])
for m in list(bpy.data.materials):                                       # лист просвечивает, зелень спокойнее
    if m and m.use_nodes and (m.name.startswith('leaf_acer') or m.name.startswith('Linden | leaf')):
        for p_ in [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']:
            nt = m.node_tree; i = p_.inputs['Base Color']; tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); mx = nt.nodes.new('ShaderNodeMixShader'); hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = .66; hs.inputs['Value'].default_value = 1.05 if 'acer' in m.name else 1.15; oi = nt.nodes.new('ShaderNodeObjectInfo'); mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs[3].default_value, mr.inputs[4].default_value = .452, .484; nt.links.new(oi.outputs['Random'], mr.inputs[0]); nt.links.new(mr.outputs[0], hs.inputs['Hue'])
            if i.links: nt.links.new(i.links[0].from_socket, hs.inputs['Color'])
            else: hs.inputs['Color'].default_value = i.default_value
            nt.links.new(hs.outputs[0], i); nt.links.new(hs.outputs[0], tr.inputs['Color']); al = p_.inputs['Alpha']; o_ = [l for l in p_.outputs[0].links]
            mx.inputs[0].default_value = .42; nt.links.new(p_.outputs[0], mx.inputs[1])
            if al.links:                                     # прозрачность листа одна на оба шейдера
                asrc = al.links[0].from_socket; tp = nt.nodes.new('ShaderNodeBsdfTransparent'); m2 = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(asrc, m2.inputs[0]); nt.links.new(tp.outputs[0], m2.inputs[1]); nt.links.new(tr.outputs[0], m2.inputs[2]); nt.links.new(m2.outputs[0], mx.inputs[2])
            else: nt.links.new(tr.outputs[0], mx.inputs[2])
            for l in o_: t_ = l.to_socket; nt.links.new(mx.outputs[0], t_)
spots = {}
if ROW: spots = {(-6, 9, 0): False, (4, 9, 0): True, (14, 9, 0): True}
for o in [o for o in bpy.data.objects if o.name.startswith('Tree') and o.type == 'MESH']:
    k = tuple(round(v, 1) for v in o.matrix_world.translation); spots[k] = o.name.startswith('TreeF'); bpy.data.objects.remove(o)
for i, (k, far) in enumerate(sorted(spots.items())):
    if not far and abs(k[0]) < 30:                                    # ближние — липы с объёмным листом
        h = 13.5; s = RN.uniform(7.4, 8.6) / h; o = bpy.data.objects.new('Tree6_%d' % i, None); o.instance_type = 'COLLECTION'; o.instance_collection = LC; o['leaf'] = 1; o.matrix_world = Matrix.Translation(k) @ Matrix.Rotation(RN.uniform(0, 6.28), 4, 'Z') @ Matrix.Diagonal((s * RN.uniform(.9, 1.0), s * RN.uniform(.9, 1.0), s, 1)); sc.collection.objects.link(o); continue
    me, h = TREES[i % len(TREES)]; H_ = RN.uniform(7.2, 8.8) if not far else RN.uniform(8.5, 10.5); s = H_ / h; o = bpy.data.objects.new('Tree6_%d' % i, me); o['leaf'] = 1
    o.matrix_world = Matrix.Translation(k) @ Matrix.Rotation(RN.uniform(0, 6.28), 4, 'Z') @ Matrix.Diagonal((s * RN.uniform(.82, .96), s * RN.uniform(.82, .96), s, 1)); sc.collection.objects.link(o)
print('деревьев', len(spots))
# ---------------- люди
def drop(o):
    for c in list(o.children): drop(c)
    bpy.data.objects.remove(o)
near = [o for o in bpy.data.objects if o.name.startswith('P') and o.name[1:].isdigit() and o.type == 'EMPTY']; bpy.context.view_layer.update()
arms = {o: [m for m in bpy.data.objects if m.type == 'ARMATURE' and any(c.type == 'COPY_TRANSFORMS' and c.target and c.target.parent == o for c in m.constraints)] for o in near}
for o, ar in arms.items():
    for m in ar: drop(m)
    drop(o)
print('старых людей убрано', len(near))
P = os.path.join(INBOX, 'people_xoio', 'x'); before = set(bpy.data.objects); bpy.ops.wm.obj_import(filepath=glob.glob(P + '/*.obj')[0], use_split_groups=True, use_split_objects=True); new = [o for o in bpy.data.objects if o not in before]; bpy.context.view_layer.update(); SC = {}
for o in new:
    if not o.name.startswith('P_'): continue
    me = o.data; me.transform(o.matrix_world); o.matrix_world = Matrix(); c = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', c); c = c.reshape(-1, 3); lo, hi = c.min(0), c.max(0); SC[o.name] = (me, lo, hi)
hs_ = [hi[2] - lo[2] for me, lo, hi in SC.values()]; k = .01
for n, (me, lo, hi) in SC.items(): me.transform(Matrix.Scale(k, 4) @ Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))); print('скан', n, ((hi - lo) * k).round(2), len(me.polygons), [m.name for m in me.materials])
for o in new: bpy.data.objects.remove(o)
MAPS = {'P_Peter_Yellow001': 'Peter_Diffuse', 'P_Philip_Sitting_001': 'Philipp_Diffuse', 'P_Bettina_Reading_001': 'Bettina_sitting_Diffuse', 'P_Daniel_001': 'Daniel_Sitzend_Diffuse', 'P_Miguel_001': 'Miguel_Sitting_Diffuse', 'P_Miguel_001.001': 'Miguel_Scarf_Diffuse', 'P_Philipp_001': 'Philipp_Summer_Diffuse', 'P_Peter_Waiter_001': 'Peter_Waiter', 'P_Peter_Newspaper_001': 'Peter_Newspapers_Diffuse', 'P_Peter_Newspaper_002': 'Frankfurter_Allgemeine', 'P_Arnaud_001': 'Arnaud_Diffuse', 'P_Miguel_Kneeling_001': 'Miguel Kneeling_Diffuse', 'P_Peter_Thinking_001': 'Peter_Thinking_Diffuse', 'P_Steve_Walking_001': 'Steve Standing_Diffuse', 'P_Tereza_001': 'Tereza_Diffuse', 'P_Katrin_Standing_001': 'Katrin_Stripes_Diffuse'}
for n, (me, lo, hi) in SC.items():                                   # у каждого скана свой материал с его фотокожей
    if n not in MAPS: continue
    m = bpy.data.materials.new('Scan_' + n); m.use_nodes = True; nt = m.node_tree; p_ = [q for q in nt.nodes if q.type == 'BSDF_PRINCIPLED'][0]; t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(P, '01_maps', MAPS[n] + '.jpg'))
    bw, bp = nt.nodes.new('ShaderNodeRGBToBW'), nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = .6, .003; nt.links.new(t.outputs[0], bw.inputs[0]); nt.links.new(bw.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], p_.inputs['Normal']); nt.links.new(t.outputs[0], p_.inputs['Base Color']); me.materials.clear(); me.materials.append(m); me.polygons.foreach_set('material_index', [0] * len(me.polygons))
for me, lo, hi in SC.values():
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    for m in me.materials:
        for p_ in [n for n in (m.node_tree.nodes if m and m.use_nodes else []) if n.type == 'BSDF_PRINCIPLED']:
            p_.inputs['Roughness'].default_value = .72; p_.inputs['Specular IOR Level'].default_value = .25; p_.inputs['Subsurface Weight'].default_value = .04; p_.inputs['Subsurface Radius'].default_value = (.012, .005, .003); p_.inputs['Metallic'].default_value = 0
PLAN = [tuple(q.split(',')) for q in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'street6_people.txt'), encoding='utf-8').read().split('\n') if q.strip() and q[0] != '#'] if not a.get('row') else [(n, i * 1.3, 3.2, 0, 0, 1) for i, n in enumerate(sorted(SC))]
for i, (n, x, y, z, rot, s) in enumerate(PLAN):
    if n not in SC: print('НЕТ', n); continue
    o = bpy.data.objects.new('Hum%d' % i, SC[n][0]); o.matrix_world = Matrix.Translation((float(x), float(y), float(z))) @ Matrix.Rotation(math.radians(float(rot)), 4, 'Z') @ Matrix.Scale(float(s), 4); sc.collection.objects.link(o)
if ROW: bpy.ops.wm.save_as_mainfile(filepath=a['out'], compress=False); print('ГОТОВО'); sys.exit(0)
for m in bpy.data.materials:                                       # тёплый свет в витринах и окнах
    for n in (m.node_tree.nodes if m.use_nodes else []):
        if n.type == 'EMISSION' and not n.inputs['Strength'].links: print('свечение', m.name, round(n.inputs['Strength'].default_value, 2), [round(v, 2) for v in n.inputs['Color'].default_value[:3]]); n.inputs['Strength'].default_value *= float(a.get('glow', 2.2)) if m.name.startswith(('in_', 'interior', 'shop', 'win')) else 1
        if n.type == 'BSDF_PRINCIPLED' and n.inputs['Emission Strength'].default_value > 0 and max(n.inputs['Emission Color'].default_value[:3]) > 0: print('свечение p', m.name, n.inputs['Emission Strength'].default_value, bool(n.inputs['Emission Color'].links))
print('ламп', [(o.name, round(o.data.energy, 1)) for o in bpy.data.objects if o.type == 'LIGHT'][:30])
for me in bpy.data.meshes:                                         # плита кровли углом торчала из-под скруглённого карниза
    if me.name.split('.')[0] == 'Roof':
        zs = [v.co.z for v in me.vertices]; lo, hi = min(zs), max(zs); print('кровля', len(zs), round(lo, 2), round(hi, 2))
        for v in me.vertices:
            if v.co.z < lo + .1: v.co.z = hi - .06
        xs, ys = [v.co.x for v in me.vertices], [v.co.y for v in me.vertices]; cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        for v in me.vertices: v.co.x -= math.copysign(.55, v.co.x - cx); v.co.y -= math.copysign(.55, v.co.y - cy)
YF = float(a.get('yf', 6.4))
for i in range(9):                                                   # витрины светятся изнутри
    ld = bpy.data.lights.new('Shop%d' % i, 'AREA'); ld.shape = 'RECTANGLE'; ld.size, ld.size_y = 2.4, 1.4; ld.energy = float(a.get('shop', 170)); ld.color = (1, .66, .36); o = bpy.data.objects.new('Shop%d' % i, ld); o.location = ((i - 4) * 3.3, YF + 1.9, 3.3); o.rotation_euler = (math.radians(-18), 0, 0); o.visible_camera = o.visible_glossy = False; sc.collection.objects.link(o)
# ---------------- асфальт: накатанные полосы, латки, трещины
m = [m for m in bpy.data.materials if m.name.startswith('asphalt')][0]; nt = m.node_tree; L = nt.links.new; N_ = nt.nodes.new; p_ = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]; src = p_.inputs['Base Color'].links[0].from_socket
def M(op, x, y=None):
    n = N_('ShaderNodeMath'); n.operation = op
    for i, v in enumerate((x, y)):
        if v is None: continue
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: L(v, n.inputs[i])
    return n.outputs[0]
ge, sp = N_('ShaderNodeNewGeometry'), N_('ShaderNodeSeparateXYZ'); L(ge.outputs['Position'], sp.inputs[0]); X, Y = sp.outputs[0], sp.outputs[1]
def noise(scl, det=4, vec=None):
    n = N_('ShaderNodeTexNoise'); n.inputs['Scale'].default_value, n.inputs['Detail'].default_value = scl, det; L(vec or ge.outputs['Position'], n.inputs['Vector']); return n.outputs[0]
st = N_('ShaderNodeMapping'); st.inputs['Scale'].default_value = (.05, 1.6, 1); L(ge.outputs['Position'], st.inputs[0])
track = M('POWER', M('ABSOLUTE', M('COSINE', M('MULTIPLY', M('ADD', Y, .1), math.pi / 1.62))), 3); wear = M('MULTIPLY', track, M('ADD', M('MULTIPLY', noise(1.2, 5, st.outputs[0]), .9), .1))
v = N_('ShaderNodeTexVoronoi'); v.feature = 'DISTANCE_TO_EDGE'; v.inputs['Scale'].default_value = .22; dn = N_('ShaderNodeTexNoise'); dn.inputs['Scale'].default_value, dn.inputs['Detail'].default_value = 1.4, 6; L(ge.outputs['Position'], dn.inputs['Vector']); ad = N_('ShaderNodeVectorMath'); ad.operation = 'MULTIPLY_ADD'; L(dn.outputs[1], ad.inputs[0]); ad.inputs[1].default_value = (1.3, 1.3, 0); L(ge.outputs['Position'], ad.inputs[2]); L(ad.outputs[0], v.inputs['Vector'])
crack = M('MULTIPLY', M('LESS_THAN', v.outputs[0], .0022), M('GREATER_THAN', noise(.13, 2), .50)); big = noise(.35, 6); f = M('MULTIPLY', M('SUBTRACT', 1.10, M('MULTIPLY', wear, .42)), M('ADD', M('MULTIPLY', big, .50), .78)); f = M('MULTIPLY', f, M('SUBTRACT', 1, M('MULTIPLY', crack, .7)))
mx = N_('ShaderNodeVectorMath'); mx.operation = 'SCALE'; L(src, mx.inputs[0]); L(f, mx.inputs['Scale']); tn = N_('ShaderNodeVectorMath'); tn.operation = 'MULTIPLY'; tn.inputs[1].default_value = (1.12, 1.0, .84); L(mx.outputs[0], tn.inputs[0]); L(tn.outputs[0], p_.inputs['Base Color'])
r = p_.inputs['Roughness']; rs = r.links[0].from_socket if r.links else None
if rs: L(M('SUBTRACT', rs, M('MULTIPLY', wear, .24)), r)
bpy.ops.wm.save_as_mainfile(filepath=a['out'], compress=False); print('ГОТОВО')
