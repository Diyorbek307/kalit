# -*- coding: utf-8 -*-
"""Машины и люди. Машины: два вида, краска по-машинно; колёса отдельными объектами — крутятся в ролике. Люди: Rocketbox (MIT) с походкой."""
FPS = 30; sc.render.fps = FPS; NF = int(a.get('frames', 180)); sc.frame_start, sc.frame_end = 1, NF
FR = int(a.get('frame', 40))


def carpaint(name, c, metal=.0, flake=.35):
    g = N(name); p = g.add('ShaderNodeBsdfPrincipled'); p.inputs['Base Color'].default_value = lin(c); p.inputs['Metallic'].default_value = metal; p.inputs['Roughness'].default_value = flake
    p.inputs['Coat Weight'].default_value, p.inputs['Coat Roughness'].default_value, p.inputs['Coat IOR'].default_value = 1, .015, 1.55
    v, tc, mp = g.add('ShaderNodeTexVoronoi'), g.add('ShaderNodeTexCoord'), g.add('ShaderNodeBump'); v.inputs['Scale'].default_value = 1400; g.link(tc.outputs['Object'], v.inputs['Vector']); g.link(v.outputs['Color'], mp.inputs['Height']); mp.inputs['Strength'].default_value, mp.inputs['Distance'].default_value = .05, .0002
    if metal:
        g.link(mp.outputs[0], p.inputs['Normal'])
    g.link(p.outputs[0], g.out.inputs[0]); return g.m


PAINT = {k: carpaint('paint_' + k, c, m, r0) for k, c, m, r0 in (('white', '#E9E8E4', 0, .4), ('graphite', '#33363A', .75, .38), ('blue', '#12233F', .6, .36), ('silver', '#A9ADB0', .85, .36), ('black', '#08090A', .2, .3), ('red', '#6E0F10', .45, .35), ('sand', '#8D8272', .8, .38), ('green', '#1B2C24', .6, .36))}
g = N('tyre'); p_ = g.add('ShaderNodeBsdfPrincipled'); p_.inputs['Base Color'].default_value = (.018, .018, .019, 1); p_.inputs['Roughness'].default_value = .78; g.link(p_.outputs[0], g.out.inputs[0]); MAT['tyre'] = g.m


def load_car(path, wheel_test, paint_mats, axis_rot, scale=1.0):
    """Возвращает (кузов [(меш, …)], колёса [(меши, центр)]) — длина вдоль X, перёд +X, низ на 0."""
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path, merge_vertices=False, import_shading='NORMALS'); new = [o for o in bpy.data.objects if o not in before]; bpy.context.view_layer.update()
    MS = [o for o in new if o.type == 'MESH']; R = Matrix.Rotation(axis_rot, 4, 'Z') @ Matrix.Scale(scale, 4); items = []
    for o in MS:
        me = o.data.copy() if o.data.users > 1 else o.data; me.transform(R @ o.matrix_world); q = o; nm = o.name
        while q.parent:
            q = q.parent; nm += '/' + q.name
        items.append((me, nm))
    P = [np.array([v.co for v in me.vertices]) for me, _ in items]; lo, hi = np.min([p.min(0) for p in P], 0), np.max([p.max(0) for p in P], 0); T = Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))
    body, wh = [], {}
    for (me, nm), p in zip(items, P):
        me.transform(T); c = (p.min(0) + p.max(0)) / 2 + np.array(T.translation)
        if wheel_test(nm, me, c, p.max(0) - p.min(0)):
            wh.setdefault((c[0] > 0, c[1] > 0), []).append((me, c, p.max(0) - p.min(0)))
        else:
            body.append(me)
    wheels = []
    for k, L_ in wh.items():
        big = max(L_, key=lambda t: t[2][2]); c = big[1]
        for me, _, _ in L_:
            me.transform(Matrix.Translation((-c[0], -c[1], -c[2])))
        Q_ = np.array([v.co for v in big[0].vertices]); th = min(np.radians(np.arange(-40, 40.5, .5)), key=lambda t: np.ptp(Q_[:, 0] * math.sin(t) + Q_[:, 1] * math.cos(t)))   # модель стояла с вывернутыми колёсами: выпрямляем
        for me, _, _ in L_:
            me.transform(Matrix.Rotation(th, 4, 'Z'))
        wheels.append(([t[0] for t in L_], tuple(c), big[2][2] / 2))
    for o in new:
        bpy.data.objects.remove(o)
    print('машина', os.path.basename(path), 'габарит', (hi - lo).round(2), 'деталей', len(body), 'колёс', [(len(w[0]), [round(v, 2) for v in w[1]], round(w[2], 3)) for w in wheels])
    return dict(body=body, wheels=wheels, paint=paint_mats)


def car(C, x, y, head, paint, speed=0.0, name='Car', steer=0.0):
    """head — куда смотрит (радианы), speed м/с: положение и колёса с ключами на весь ролик."""
    root = bpy.data.objects.new(name, None); sc.collection.objects.link(root); root.rotation_euler = (0, 0, head); z = -.14
    def link(me, par, loc=(0, 0, 0)):
        o = bpy.data.objects.new(name + '_p', me); sc.collection.objects.link(o); o.parent = par; o.location = loc
        for i, s_ in enumerate(o.material_slots):
            if s_.material and s_.material.name.split('.')[0] in C['paint']:
                s_.link = 'OBJECT'; s_.material = PAINT[paint]
        return o
    for me in C['body']:
        link(me, root)
    W = []
    for ms, c, rad in C['wheels']:
        e = bpy.data.objects.new(name + '_w', None); sc.collection.objects.link(e); e.parent = root; e.location = c; W.append((e, rad)); e.rotation_euler = (0, RN.uniform(0, 6), steer if c[0] > 0 else 0)
        for me in ms:
            link(me, e)
    if speed:
        for f_ in (1, NF):
            t = (f_ - FR) / FPS; root.location = (x + math.cos(head) * speed * t, y + math.sin(head) * speed * t, z); root.keyframe_insert('location', frame=f_)
            for e, rad in W:
                e.rotation_euler[1] = speed * t / rad; e.keyframe_insert('rotation_euler', index=1, frame=f_)
        for o in [root] + [w[0] for w in W]:
            for fc in o.animation_data.action.fcurves:
                fc.extrapolation = 'LINEAR'
                for kp in fc.keyframe_points:
                    kp.interpolation = 'LINEAR'
    else:
        root.location = (x, y, z)
    return root


def fix_car_mats(C):
    for me in C['body'] + [m for w in C['wheels'] for m in w[0]]:
        for i, m in enumerate(me.materials):
            if not m:
                continue
            n = m.name.split('.')[0]
            if n.startswith(('Glass_ext', 'Glass')) and 'Red' not in n and 'cg' not in m:
                m['cg'] = 1; me.materials[i] = MAT.setdefault('car_glass', window_glass('car_glass', (.30, .33, .33, 1) if 'tint' in n else (.45, .48, .48, 1), .0))
            elif n.startswith('Glass') and 'Red' not in n:
                me.materials[i] = MAT['car_glass']
            elif n in ('Brakelight',) and 'bl' not in m:
                m['bl'] = 1; [(p.inputs['Emission Color'].__setattr__('default_value', (1, .02, .01, 1)), p.inputs['Emission Strength'].__setattr__('default_value', 1.2)) for p in m.node_tree.nodes if p.type == 'BSDF_PRINCIPLED']


if 'cars' not in NOX:
    sed = load_car(os.path.join(INBOX, 'fab', 'car_sedan_mmcworks', 'generic_sedan_car.glb'), lambda nm, me, c, d: 'Name-Wheel.' in nm, ('Car_Paint_-_All_Colors',), float(a.get('sedrot', math.pi / 2)))
    con = load_car(os.path.join(INBOX, 'street_v5', 'car_concept', 'CarConcept.glb'), lambda nm, me, c, d: 'Wheel' in nm and 'Steering' not in nm and 'Pad' not in nm, ('Paint 1 Carmine',), float(a.get('conrot', math.pi / 2)))
    fix_car_mats(sed); fix_car_mats(con)
    car(sed, -9.5, -4.9, 0, 'graphite', 9.5, 'CarA'); car(con, 8.5, -4.9, 0, 'sand', 9.5, 'CarB'); car(sed, 30, -8.1, math.pi, 'white', 11, 'CarC'); car(sed, -30, -8.1, math.pi, 'blue', 11, 'CarD'); car(con, -46, -4.9, 0, 'black', 9.5, 'CarE'); car(sed, 52, -11.4, math.pi, 'silver', 10, 'CarH')
    for i, (x, p, C) in enumerate(((-31, 'silver', sed), (-20.5, 'white', sed), (-14.0, 'red', con), (10.5, 'blue', sed), (27.5, 'black', sed), (34.4, 'white', con), (41.0, 'graphite', sed))):   # припаркованы у бордюра
        car(C, x, -1.35 - (.05 if i % 2 else 0), 0 if i != 3 else 0, p, 0, 'Park%d' % i, steer=(.0, .12, 0, -.1, 0, .05, 0)[i])

# ------------------------------------------------------------------ люди
RBX = os.path.join(INBOX, 'street_v5', 'rocketbox'); PPL = {}


def skin_fix(mats):
    """Материалы Rocketbox: кожа с подповерхностным рассеянием, ткань матовая, волосы через альфа-карту."""
    for m in mats:
        if not m or 'fx' in m:
            continue
        m['fx'] = 1; nm = m.name.lower()
        for p in [x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED']:
            p.inputs['Metallic'].default_value = 0; p.inputs['Specular IOR Level'].default_value = .35; L_ = p.inputs['Roughness'].links
            for l in list(L_):
                m.node_tree.links.remove(l)
            p.inputs['Roughness'].default_value = .5 if 'head' in nm else .8
            if 'head' in nm:
                p.inputs['Subsurface Weight'].default_value = .15; p.inputs['Subsurface Radius'].default_value = (.012, .005, .003); p.inputs['Subsurface Scale'].default_value = 1
            elif 'body' in nm:
                p.inputs['Sheen Weight'].default_value = .15
            if 'opacity' in nm:
                for t in m.node_tree.nodes:
                    if t.type == 'TEX_IMAGE' and t.image and 'opacity' in t.image.name.lower() and not p.inputs['Alpha'].links:
                        m.node_tree.links.new(t.outputs['Alpha'], p.inputs['Alpha'])


def walk_action(name):
    """Походка: действие и скелет-образец, с которого берутся повороты костей (у фигур другая исходная поза)."""
    if name not in PPL:
        before = set(bpy.data.objects); acts = set(bpy.data.actions); bpy.ops.import_scene.fbx(filepath=os.path.join(RBX, 'anim', name + '.fbx')); new = [o for o in bpy.data.objects if o not in before]
        act = max([x for x in bpy.data.actions if x not in acts], key=lambda x: len(x.fcurves)); act.use_fake_user = True; ref = [o for o in new if o.type == 'ARMATURE'][0]; ref.data.use_fake_user = True; PPL[name] = (act, ref.data)
        for o in new:
            bpy.data.objects.remove(o)
    return PPL[name]


def person(av, anim, x, y, head, phase=0.0, name='Man', speed=None):
    before = set(bpy.data.objects); p = glob.glob(os.path.join(RBX, 'Avatars', '*', av, 'Export', av + '.fbx'))[0]; bpy.ops.import_scene.fbx(filepath=p, use_anim=False, automatic_bone_orientation=False); new = [o for o in bpy.data.objects if o not in before]
    arm = [o for o in new if o.type == 'ARMATURE'][0]; ms = [o for o in new if o.type == 'MESH']; act = walk_action(anim)
    for o in ms:
        skin_fix([s_.material for s_ in o.material_slots])
        if o is not ms[0] and 'hipoly' not in o.name.lower() and any('hipoly' in q.name.lower() for q in ms):
            bpy.data.objects.remove(o)
    act, refd = act; ref = bpy.data.objects.new(name + '_ref', refd); sc.collection.objects.link(ref); ref.scale = arm.scale; ref.hide_render = True; bpy.context.view_layer.update()
    ref.animation_data_create(); ref.animation_data.action = act.copy(); ac = ref.animation_data.action; f0, f1 = ac.frame_range
    if getattr(ref.animation_data, 'action_slot', 1) is None and len(ac.slots):
        ref.animation_data.action_slot = ac.slots[0]
    for im_ in bpy.data.images:                                      # пути к текстурам в fbx чужие
        q = os.path.join(os.path.dirname(os.path.dirname(p)), 'Textures', os.path.basename(im_.filepath.replace('\\', '/')))
        if im_.filepath and not os.path.exists(bpy.path.abspath(im_.filepath)) and os.path.exists(q):
            im_.filepath = q; im_.reload()
    for fc in list(ac.fcurves):                                      # только кости; зациклить, корень — со сдвигом
        m = fc.modifiers.new('CYCLES'); rootloc = fc.data_path == 'location'; m.mode_before = m.mode_after = 'REPEAT_OFFSET' if rootloc else 'REPEAT'
        for kp in fc.keyframe_points:
            kp.co[0] -= phase * (f1 - f0); kp.handle_left[0] -= phase * (f1 - f0); kp.handle_right[0] -= phase * (f1 - f0)
    root = bpy.data.objects.new(name, None); sc.collection.objects.link(root); ref.parent = root
    c = arm.constraints.new('COPY_TRANSFORMS'); c.target = ref
    for pb in arm.pose.bones:
        if pb.name in ref.pose.bones:
            c = pb.constraints.new('COPY_ROTATION'); c.target = ref; c.subtarget = pb.name
    sc.frame_set(FR); bpy.context.view_layer.update()
    w0 = ref.matrix_world.translation.copy(); sc.frame_set(FR + 36); w1 = ref.matrix_world.translation.copy(); sc.frame_set(FR); d = w1 - w0
    an = head - math.atan2(d.y, d.x) if d.length > .1 else head; R = Matrix.Rotation(an, 4, 'Z'); q = R @ w0; root.rotation_euler = (0, 0, an); root.location = (x - q.x, y - q.y, 0)
    print('человек', av, anim, 'шаг м/с', round(d.length / (36 / FPS), 2), 'таз', round(w0.z, 2)); return root


if 'people' not in NOX:
    E, W_ = 0.0, math.pi
    for i, (av, an_, x, y, hd, ph) in enumerate((('Female_Adult_01', 'f_walk_neutral_01', -6.4, 3.6, E, .1), ('Male_Adult_01', 'm_walk_neutral_01', -5.9, 4.4, E, .45), ('Male_Adult_08', 'm_walk_stroll_01', 7.2, 3.9, W_, .2), ('Female_Adult_05', 'f_walk_stroll_01', 8.0, 3.2, W_, .7), ('Female_Adult_10', 'f_walk_neutral_03', 1.4, 5.0, 2.4, .3), ('Male_Adult_14', 'm_walk_neutral_02', 14.8, 4.2, E, .6),
                                                 ('Female_Adult_05', 'f_walk_neutral_01', -17.5, 3.5, E, .5), ('Male_Adult_01', 'm_walk_stroll_01', 20.4, -9.5, math.pi / 2, .15), ('Female_Adult_01', 'f_walk_neutral_03', 20.9, -5.4, math.pi / 2, .8), ('Male_Adult_14', 'm_walk_neutral_01', -26, 4.4, W_, .35))):
        person(av, an_, x, y, hd, ph, 'P%d' % i)
sc.frame_set(FR)
