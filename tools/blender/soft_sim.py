# -*- coding: utf-8 -*-
"""Мягкие вещи с физикой: подушка, упавшая в угол дивана, и полотенце на ручке духовки → blender_v9/interior/*.glb.
run.ps1 soft_sim.py <лог> blend=<сцена> dir=<папка> [only=pillow|towel]"""
import bpy, sys, math, time, os, random
from mathutils import Matrix, Vector, noise
a = dict(x.split('=', 1) for x in sys.argv[sys.argv.index('--') + 1:])
bpy.ops.wm.open_mainfile(filepath=a['blend'], use_scripts=False)
sc = bpy.context.scene
import bmesh
src = bpy.data.objects['sofa']
me = src.data.copy(); me.transform(src.matrix_world)
b = bmesh.new(); b.from_mesh(me)
bmesh.ops.delete(b, geom=[f for f in b.faces if f.calc_center_median().y < -2.75 or f.calc_center_median().x > 3.75 or f.calc_center_median().z < .3], context='FACES')
bmesh.ops.remove_doubles(b, verts=b.verts, dist=.002)
b.to_mesh(me); b.free()
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
sc.gravity = (0, 0, -9.81)


def cloth(o, frames, **kw):
    m = o.modifiers.new('cloth', 'CLOTH'); s, k = m.settings, m.collision_settings
    s.quality = 6; s.mass = .3; s.air_damping = 1
    s.tension_stiffness = s.compression_stiffness = 18; s.shear_stiffness = 6; s.bending_stiffness = .6
    s.tension_damping = s.compression_damping = 6; s.bending_damping = .5
    k.collision_quality = 3; k.distance_min = .003; k.use_self_collision = False
    for q, v in kw.items():
        setattr(s, q, v)
    m.point_cache.frame_end = frames; sc.frame_end = frames
    return m


def run(n):
    t = time.time()
    for f in range(1, n + 1):
        sc.frame_set(f)
    return round(time.time() - t, 1)


def result(o):
    dg = bpy.context.evaluated_depsgraph_get()
    return bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)


def save(o, mat, name, solid=0, lev=1):
    o.data.materials.clear(); o.data.materials.append(bpy.data.materials.new(mat))
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    if solid:
        q = o.modifiers.new('s', 'SOLIDIFY'); q.thickness, q.offset = solid, 1
    q = o.modifiers.new('u', 'SUBSURF'); q.levels = lev
    bpy.ops.object.shade_smooth()
    p = os.path.join(a['dir'], name + '.glb')
    bpy.ops.export_scene.gltf(filepath=p, export_format='GLB', export_apply=True, export_yup=True, use_selection=True)
    print('OK', name, os.path.getsize(p) // 1024, 'КБ', flush=True)


def pillow():
    """Два полотна, сшитые по краю; внутри давление подбирается под нужную пухлость."""
    N, S = 46, .47
    def mesh():
        V, F, UV, idx = [], [], [], {}
        for side in (1, -1):
            for j in range(N + 1):
                for i in range(N + 1):
                    if side < 0 and (i in (0, N) or j in (0, N)):
                        idx[side, i, j] = idx[1, i, j]; continue
                    u, v = (i / N - .5) * S, (j / N - .5) * S
                    e = 1 - max(abs(i / N * 2 - 1), abs(j / N * 2 - 1)) ** 2
                    idx[side, i, j] = len(V)
                    V.append((u, side * (.004 + .02 * e) + .003 * noise.noise(Vector((u * 14, v * 14, side))), v))
        for side in (1, -1):
            for j in range(N):
                for i in range(N):
                    q = [idx[side, i, j], idx[side, i + 1, j], idx[side, i + 1, j + 1], idx[side, i, j + 1]]
                    F.append(q if side < 0 else q[::-1])
        m = bpy.data.meshes.new('P'); m.from_pydata(V, [], F); m.validate()
        uv = m.uv_layers.new(name='UVMap')
        for l in m.loops:
            c = m.vertices[l.vertex_index].co; uv.data[l.index].uv = (c.x, c.z)
        return m
    sc.gravity = (0, 0, 0)
    P, best = float(a.get('p', 5)), None
    for _ in range(9):                           # подбор давления: толщина посередине 15–18 см
        o = bpy.data.objects.new('T', mesh()); sc.collection.objects.link(o)
        cloth(o, 24, use_pressure=True, uniform_pressure_force=P)
        t = run(24); r = result(o); ys = [v.co.y for v in r.vertices]; th = max(ys) - min(ys)
        print('давление %.1f → толщина %.3f (%.1f с)' % (P, th, t), flush=True)
        bpy.data.objects.remove(o)
        if .15 <= th <= .185:
            break
        P *= 2.6 if th < .1 else 1.5 if th < .15 else .7
    sc.gravity = (0, 0, -.9)                     # набивка держит форму: вес ткани уменьшен
    s = bpy.data.objects.new('S', me); sc.collection.objects.link(s)
    bpy.context.view_layer.objects.active = s; s.select_set(True)
    d = s.modifiers.new('d', 'DECIMATE'); d.ratio = min(1, 6000 / max(1, len(me.polygons)))
    bpy.ops.object.modifier_apply(modifier='d')
    s.modifiers.new('c', 'COLLISION'); s.collision.thickness_outer = .004; s.collision.cloth_friction = 80; s.collision.damping = .6
    m = mesh()
    # лицо подушки (ось −y модели) смотрит в комнату: к +x плана с небольшим доворотом, верх отклонён к спинке
    M = Matrix.Translation((float(a.get('px', 3.125)), -1.97, .46 + S / 2 + .006)) @ Matrix.Rotation(math.radians(90 - 12), 4, 'Z') @ Matrix.Rotation(math.radians(-13), 4, 'X')
    m.transform(M)
    o = bpy.data.objects.new('P', m); sc.collection.objects.link(o)
    cloth(o, 38, use_pressure=True, uniform_pressure_force=P * 1.15, use_internal_springs=True, internal_tension_stiffness=1.5, internal_compression_stiffness=3.5, internal_spring_max_length=.3)
    print('падение', run(38), 'с', flush=True)
    r = result(o); xs, ys, zs = ([v.co[i] for v in r.vertices] for i in range(3))
    print('подушка x %.3f…%.3f z %.3f…%.3f y %.3f…%.3f' % (min(xs), max(xs), -max(ys), -min(ys), min(zs), max(zs)), flush=True)
    f = bpy.data.objects.new('pillow_soft', r); sc.collection.objects.link(f)
    bpy.data.objects.remove(o); bpy.data.objects.remove(s)
    save(f, 'rust_linen', 'pillow_soft', lev=2)
    bpy.data.objects.remove(f)


def towel():
    """Льняное полотенце через ручку: ручка вдоль x на высоте 0, фасад — плоскость y = +0,045 (стена)."""
    W, L, nx, n = .36, .74, 40, 84
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=.008, depth=.6, rotation=(0, math.pi / 2, 0)); bar = bpy.context.object
    bpy.ops.mesh.primitive_plane_add(size=2, location=(0, .040, 0), rotation=(math.pi / 2, 0, 0)); wall = bpy.context.object
    for o in (bar, wall):
        o.modifiers.new('c', 'COLLISION'); o.collision.thickness_outer = .002; o.collision.cloth_friction = 20
    V, F, UV = [], [], []
    R, front = .0125, .41
    for j in range(n + 1):
        s = (j / n) * L - front                   # длина от верхней точки: перед — минус
        for i in range(nx + 1):
            u = (i / nx - .5) * W
            ang = max(-math.pi / 2, min(math.pi / 2, s / R))
            y, z = math.sin(ang) * R, math.cos(ang) * R
            z -= max(0, abs(s) - R * math.pi / 2)
            w = .010 * noise.noise(Vector((u * 9, 2.3, 0))) + .006 * math.sin(u * 34 + 1) * min(1, abs(s) / .1)
            if s < 0:
                y -= abs(w) * min(1, abs(s) / .12) * 1.4
            V.append((u * (.93 + .07 * abs(s) / .4), y, z)); UV.append((u, s))
    for j in range(n):
        for i in range(nx):
            k = j * (nx + 1) + i
            F.append((k, k + 1, k + nx + 2, k + nx + 1))
    m = bpy.data.meshes.new('T'); m.from_pydata(V, [], F)
    ul = m.uv_layers.new(name='UVMap')
    for l in m.loops:
        ul.data[l.index].uv = UV[l.vertex_index]
    o = bpy.data.objects.new('T', m); sc.collection.objects.link(o)
    cloth(o, 40, bending_stiffness=.25, mass=.15)
    print('полотенце', run(40), 'с', flush=True)
    r = result(o); zs = [v.co.z for v in r.vertices]; ys = [v.co.y for v in r.vertices]
    print('полотенце высота %.3f…%.3f глубина %.3f…%.3f' % (min(zs), max(zs), min(ys), max(ys)), flush=True)
    f = bpy.data.objects.new('tea_towel', r); sc.collection.objects.link(f)
    for x in (o, bar, wall):
        bpy.data.objects.remove(x)
    save(f, 'towel_linen', 'tea_towel', solid=.0013, lev=1)


if a.get('only', 'pillow') == 'pillow':
    pillow()
if a.get('only', 'towel') == 'towel':
    towel()
