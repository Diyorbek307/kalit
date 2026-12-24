# -*- coding: utf-8 -*-
"""Плед на оттоманке дивана: настоящая симуляция ткани → assets-inbox/blender_v9/interior/throw_chaise.glb (координаты плана)."""
import bpy, sys, math, random, time
from mathutils import Matrix, Vector, noise
a = dict(x.split('=', 1) for x in sys.argv[sys.argv.index('--') + 1:])
bpy.ops.wm.open_mainfile(filepath=a['blend'], use_scripts=False)
sc = bpy.context.scene
src = bpy.data.objects['sofa']
me = src.data.copy(); me.transform(src.matrix_world)
import bmesh
b = bmesh.new(); b.from_mesh(me)          # только оттоманка с подлокотником: меньше граней — быстрее расчёт
bmesh.ops.delete(b, geom=[f for f in b.faces if f.calc_center_median().y < -3.1 or f.calc_center_median().x < 2.6 or f.calc_center_median().z < .1], context='FACES')
bmesh.ops.remove_doubles(b, verts=b.verts, dist=.002)
b.to_mesh(me); print('граней дивана', len(me.polygons), flush=True)
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
sofa = bpy.data.objects.new('S', me); sc.collection.objects.link(sofa); bpy.context.view_layer.objects.active = sofa
sofa.select_set(True)
w = sofa.modifiers.new('w', 'WELD'); w.merge_threshold = .001
d = sofa.modifiers.new('d', 'DECIMATE'); d.ratio = min(1, 7000 / max(1, len(me.polygons)))
for m in ('w', 'd'):
    bpy.ops.object.modifier_apply(modifier=m)
sofa.modifiers.new('c', 'COLLISION')
sofa.collision.thickness_outer = .006; sofa.collision.cloth_friction = 25; sofa.collision.damping = .4
bpy.ops.mesh.primitive_plane_add(size=6, location=(3.7, -2, .012)); fl = bpy.context.object; fl.modifiers.new('c', 'COLLISION'); fl.collision.thickness_outer = .006
# высота сиденья под пледом
dg = bpy.context.evaluated_depsgraph_get()
def top(x, z):
    h = sc.ray_cast(dg, Vector((x, -z, 3)), Vector((0, 0, -1)))
    return round(h[1].z, 3) if h[0] else 0
for z in (1.5, 1.6, 1.7, 1.8, 2.0, 2.2, 2.4, 2.6, 2.8, 3.2):
    print('z', z, *[top(x, z) for x in (2.8, 3.0, 3.3, 3.6, 3.9, 4.0, 4.1)], flush=True)
# плед сложен полосой вдоль оттоманки: мягкие продольные складки заложены в форму, конец свисает спереди
LX, LZ, X0, Z0 = float(a.get('len', 1.14)), .78, float(a.get('x', 3.95)), float(a.get('z', 2.13))
nx, nz = 92, 64
V, F, UV = [], [], []
for j in range(nz + 1):
    for i in range(nx + 1):
        u, v = (i / nx - .5) * LX, (j / nz - .5) * LZ
        ph = 2 * math.pi * v / .17 + 1.1 * noise.noise(Vector((u * 1.6, v * 2, 3.1))) * 2
        amp = .019 * (.55 + .8 * noise.noise(Vector((u * 2.2, v * 5, 8.4))) + .25)
        n = amp * math.sin(ph) + noise.noise(Vector((u * 7, v * 6, 5))) * .009
        V.append((u + .012 * noise.noise(Vector((v * 6, 1, 1))), v * .83, .05 + n)); UV.append((u, v))
for j in range(nz):
    for i in range(nx):
        k = j * (nx + 1) + i
        F.append((k, k + 1, k + nx + 2, k + nx + 1))
m2 = bpy.data.meshes.new('Throw'); m2.from_pydata(V, [], F)
ul = m2.uv_layers.new(name='UVMap')
for l in m2.loops:
    ul.data[l.index].uv = UV[l.vertex_index]
o = bpy.data.objects.new('Throw', m2); sc.collection.objects.link(o)
o.data.transform(Matrix.Translation((X0, -Z0, top(3.75, 2.1) + .03)) @ Matrix.Rotation(math.radians(float(a.get('rot', 7))), 4, 'Z'))
c = o.modifiers.new('cloth', 'CLOTH'); s = c.settings
s.quality = 5; s.mass = .3; s.tension_stiffness = s.compression_stiffness = 12; s.shear_stiffness = 4; s.bending_stiffness = 1.1; s.air_damping = 2
s.tension_damping = s.compression_damping = 8; s.bending_damping = .6
k = c.collision_settings; k.collision_quality = 2; k.distance_min = .005; k.use_self_collision = True; k.self_distance_min = .005
N = int(a.get('frames', 60)); c.point_cache.frame_end = N; sc.frame_end = N
t = time.time()
for f in range(1, N + 1):
    sc.frame_set(f)
    if f % 10 == 0:
        print('кадр', f, round(time.time() - t, 1), flush=True)
print('sim', round(time.time() - t, 1))
dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg)
fin = bpy.data.meshes.new_from_object(ev, depsgraph=dg); zs = [v.co.z for v in fin.vertices]; xs = [v.co.x for v in fin.vertices]
print('z', round(min(zs), 3), round(max(zs), 3), 'x', round(min(xs), 3), round(max(xs), 3))
# бахрома: кручёные нити по двум коротким краям, лежат на сиденье или свисают
from mathutils.bvhtree import BVHTree
bv = BVHTree.FromObject(sofa, dg)
P = [v.co.copy() for v in fin.vertices]; rnd = random.Random(7)
fv, ff = [], []
for end, inn in ((nx, nx - 3), (0, 3)):
    row = [(P[j * (nx + 1) + end], P[j * (nx + 1) + inn]) for j in range(nz + 1)]
    for q in range(int(LZ / .0085)):
        t = min(nz - .001, (q + rnd.random() * .4) * .0085 / LZ * nz); j = int(t); t -= j
        p = row[j][0].lerp(row[j + 1][0], t); d = (p - row[j][1].lerp(row[j + 1][1], t)).normalized()
        d = (d + Vector((rnd.uniform(-.16, .16), rnd.uniform(-.22, .22), rnd.uniform(-.05, .1)))).normalized()
        pts = [p - d * .004]; L = rnd.uniform(.048, .06) / 7
        for k in range(7):
            d = (d + Vector((0, 0, -.30)) + Vector([rnd.uniform(-.07, .07) for _ in range(3)])).normalized()
            n = pts[-1] + d * L
            hit = bv.find_nearest(n, .03)
            if hit[0] is not None and (n - hit[0]).dot(hit[1]) < .004:
                n = hit[0] + hit[1] * .004; d = (n - pts[-1]).normalized()
            pts.append(n)
        for k, c0 in enumerate(pts):
            ax = (pts[min(k + 1, 7)] - pts[max(k - 1, 0)]).normalized(); e1 = ax.orthogonal().normalized(); e2 = ax.cross(e1)
            r = .0019 * (1 - .25 * k / 7) * (1.25 if k == 1 else 1)
            for m in range(6):
                an = m / 6 * 2 * math.pi + k * .7; fv.append(c0 + (e1 * math.cos(an) + e2 * math.sin(an)) * r)
        b0 = len(fv) - 48
        for k in range(7):
            for m in range(6):
                ff.append((b0 + k * 6 + m, b0 + k * 6 + (m + 1) % 6, b0 + k * 6 + 6 + (m + 1) % 6, b0 + k * 6 + 6 + m))
        ff.append(tuple(b0 + 42 + m for m in range(6)))
fr = bpy.data.meshes.new('fringe'); fr.from_pydata(fv, [], ff); fr.materials.append(bpy.data.materials.new('throw_fringe'))
fr.polygons.foreach_set('use_smooth', [True] * len(fr.polygons))
fo = bpy.data.objects.new('fringe', fr); sc.collection.objects.link(fo)
o2 = bpy.data.objects.new('throw_chaise', fin); sc.collection.objects.link(o2)
for x in (sofa, o, fl):
    bpy.data.objects.remove(x)
fin.materials.clear(); fin.materials.append(bpy.data.materials.new('throw_wool'))
bpy.context.view_layer.objects.active = o2; o2.select_set(True)
q = o2.modifiers.new('s', 'SOLIDIFY'); q.thickness = .007; q.offset = 1
q = o2.modifiers.new('u', 'SUBSURF'); q.levels = 2
bpy.ops.object.shade_smooth()
bpy.ops.export_scene.gltf(filepath=a['out'], export_format='GLB', export_apply=True, export_yup=True)
print('OK')
