# Kalit: мост «сайт ↔ Unreal» на Python — вместо ручного Blueprint.
# Подключается сам при открытии проекта (Content/Python/init_unreal.py) и работает в режиме Play (Alt+P),
# пока идёт Pixel Streaming. Протокол сообщений — в начале web/unreal.js.
#
#   сайт → Unreal: statuses / filter / select / time / slice
#   Unreal → сайт: {"type":"ready"}, {"type":"apartmentClicked","id":"A-3-2"}
#
# Камера: левая кнопка — вращать, правая — сдвигать, колесо — ближе/дальше, клик по квартире — карточка на сайте.
# Через 25 секунд без действий камера медленно облетает комплекс.

import json
import math
import unreal

COLORS = {
    'free': unreal.LinearColor(0.18, 0.75, 0.44, 1.0),
    'reserved': unreal.LinearColor(0.94, 0.71, 0.16, 1.0),
    'sold': unreal.LinearColor(0.90, 0.28, 0.30, 1.0),
}
OP_STATUS = 0.22     # подходят под узкий фильтр
FEW = 12             # «узкий» фильтр — столько квартир или меньше
OP_HOVER = 0.18      # под курсором
OP_SELECTED = 0.45   # выбранная
IDLE_ORBIT = 25.0    # сек без действий → облёт

_tick_handle = None
_session = None


def _key(name):
    k = unreal.Key()
    k.set_editor_property('key_name', name)
    return k


def _game_world():
    try:
        return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    except Exception:
        return None


class Session:
    """Одна игровая сессия (нажали Play — новая)."""

    def __init__(self, world):
        self.world = world
        self.ok = False
        self.comp = None
        self.apts = {}         # id → [actor, mid, floor]
        self.status = {}       # id → free/reserved/sold
        self.match = None      # set id или None (фильтр не задан)
        self.selected = None
        self.hover = None
        self.slice = 99
        self.ready_sent = False
        self.idle = 0.0
        self.drag = None       # (кнопка, x, y, moved)
        self.keys = {n: _key(n) for n in ('LeftMouseButton', 'RightMouseButton', 'MouseScrollUp', 'MouseScrollDown')}
        try:
            self._setup()
            self.ok = True
            unreal.log('[Kalit] мост: сессия готова, квартир %d' % len(self.apts))
        except Exception as e:
            unreal.log_error('[Kalit] мост: %s' % e)

    # ---------- подготовка ----------
    def _setup(self):
        W = self.world
        GS = unreal.GameplayStatics
        bridge = GS.get_all_actors_with_tag(W, 'kalit_bridge')
        if bridge:
            self.comp = bridge[0].get_component_by_class(unreal.PixelStreaming2Input)
        if self.comp is None:
            unreal.log_warning('[Kalit] мост: нет компонента Pixel Streaming 2 Input (запусти kalit_scene.py)')
        else:
            self.comp.on_input_event.add_callable(self.on_input)
        lo = [1e18] * 3
        hi = [-1e18] * 3
        for a in GS.get_all_actors_with_tag(W, 'kalit_apt'):
            tags = [str(t) for t in a.tags]
            apt_id = tags[1] if len(tags) > 1 else None
            if not apt_id:
                continue
            mid = a.static_mesh_component.create_dynamic_material_instance(0)
            floor = int(apt_id.split('-')[1]) if apt_id.count('-') >= 2 else 0
            self.apts[apt_id] = [a, mid, floor]
            p = a.get_actor_location()
            for i, v in enumerate((p.x, p.y, p.z)):
                lo[i] = min(lo[i], v)
                hi[i] = max(hi[i], v)
        suns = GS.get_all_actors_with_tag(W, 'kalit_sun')
        self.sun = suns[0] if suns else None
        cams = GS.get_all_actors_with_tag(W, 'kalit_cam')
        self.cam = cams[0] if cams else None
        try:  # служебные надписи движка («Подготовка…») не должны попадать в стрим
            unreal.SystemLibrary.execute_console_command(W, 'DisableAllScreenMessages')
        except Exception:
            pass
        self.pc = GS.get_player_controller(W, 0)
        if self.pc:
            self.pc.set_editor_property('show_mouse_cursor', True)
            self.pc.set_editor_property('enable_click_events', True)
            try:
                unreal.WidgetBlueprintLibrary.set_input_mode_game_and_ui_ex(
                    self.pc, None, unreal.MouseLockMode.DO_NOT_LOCK, False, False)
            except Exception:
                pass
            if self.cam:
                self.pc.set_view_target_with_blend(self.cam, 0.0)
        if self.apts:
            self.center = unreal.Vector((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2 * 0.8)
            span = max(hi[0] - lo[0], hi[1] - lo[1], 6000.0)
        else:
            self.center = unreal.Vector(0, 0, 1500)
            span = 12000.0
        # орбита: текущая и целевая
        # стартовый кадр: со стороны улицы, низко — видно небо и облака
        self.o = {'yaw': 70.0, 'pitch': 9.0, 'dist': span * 1.25, 'target': self.center}
        self.goal = dict(self.o)
        self.home = dict(self.o)
        self.span = span
        self.paint_all()

    # ---------- покраска ----------
    def paint(self, apt_id):
        rec = self.apts.get(apt_id)
        if not rec:
            return
        actor, mid, floor = rec
        st = self.status.get(apt_id)
        color = COLORS.get(st, COLORS['free'])
        # Фасад чистый, как в архвизе: светится только выбранная квартира, квартира под курсором
        # и — если фильтр сузил выбор до нескольких — подходящие квартиры.
        if apt_id == self.selected:
            op = OP_SELECTED
            color = unreal.LinearColor(0.94, 0.71, 0.16, 1.0)
        elif apt_id == self.hover:
            op = OP_HOVER
            color = unreal.LinearColor(1.0, 0.95, 0.85, 1.0)
        elif self.match is not None and len(self.match) <= FEW and apt_id in self.match:
            op = OP_STATUS
        else:
            op = 0.0
        hidden = floor > self.slice
        actor.set_actor_hidden_in_game(hidden)
        actor.set_actor_enable_collision(not hidden)
        mid.set_vector_parameter_value('Color', color)
        mid.set_scalar_parameter_value('Opacity', op)

    def paint_all(self):
        for apt_id in self.apts:
            self.paint(apt_id)

    # ---------- сообщения с сайта ----------
    def send(self, obj):
        if self.comp:
            try:
                self.comp.send_pixel_streaming2_response(json.dumps(obj))
            except Exception as e:
                unreal.log_warning('[Kalit] не отправлено: %s' % e)

    def on_input(self, descriptor):
        try:
            msg = json.loads(str(descriptor))
        except Exception:
            return
        if not isinstance(msg, dict):
            return
        t = msg.get('type')
        try:
            if t == 'statuses':
                for pair in str(msg.get('data', '')).split(';'):
                    if '=' in pair:
                        k, v = pair.split('=', 1)
                        self.status[k] = v
                self.paint_all()
                if not self.ready_sent:
                    self.ready_sent = True
                    self.send({'type': 'ready'})
            elif t == 'filter':
                ids = [x for x in str(msg.get('data', '')).split(';') if x]
                self.match = set(ids) if len(ids) < len(self.apts) else None
                self.paint_all()
            elif t == 'select':
                self.select(msg.get('id'))
            elif t == 'time':
                self.set_time(float(msg.get('value', 12)))
            elif t == 'diag':   # служебное: состояние сцены в лог (камера, солнце, пост-обработка)
                self.diag()
            elif t == 'pp':     # служебное: включить/выключить пост-обработку Kalit (проверка картинки)
                for a in unreal.GameplayStatics.get_all_actors_of_class(self.world, unreal.PostProcessVolume):
                    a.set_editor_property('enabled', str(msg.get('value')) == '1')
                self.diag()
            elif t == 'slice':
                self.slice = int(float(msg.get('value', 99)))
                self.paint_all()
        except Exception as e:
            unreal.log_warning('[Kalit] сообщение %s: %s' % (t, e))

    def diag(self):
        GS = unreal.GameplayStatics
        out = []
        try:
            vt = self.pc.get_view_target() if self.pc else None
            out.append('view_target=%s' % (vt.get_name() if vt else None))
            out.append('cam=%s rot=%s' % (self.cam.get_actor_location(), self.cam.get_actor_rotation()))
            if self.sun:
                lc = self.sun.light_component
                out.append('sun rot=%s intensity=%s visible=%s' % (self.sun.get_actor_rotation(), lc.intensity, lc.is_visible()))
            for a in GS.get_all_actors_of_class(self.world, unreal.PostProcessVolume):
                s = a.settings
                out.append('pp enabled=%s unbound=%s bias=%s toe=%s wt=%s' % (
                    a.get_editor_property('enabled'), a.get_editor_property('unbound'),
                    s.auto_exposure_bias, s.film_toe, s.white_temp))
            for cls in (unreal.SkyLight, unreal.SkyAtmosphere, unreal.ExponentialHeightFog, unreal.VolumetricCloud):
                out.append('%s=%d' % (cls.__name__, len(GS.get_all_actors_of_class(self.world, cls))))
        except Exception as e:
            out.append('diag error: %s' % e)
        unreal.log('[Kalit] diag: ' + ' | '.join(out))

    def select(self, apt_id):
        prev, self.selected = self.selected, apt_id
        if prev:
            self.paint(prev)
        if not apt_id or apt_id not in self.apts:
            self.goal = dict(self.home)
            return
        self.paint(apt_id)
        p = self.apts[apt_id][0].get_actor_location()
        # смотрим на квартиру со стороны её фасада (от центра блока наружу)
        same = [r[0].get_actor_location() for k, r in self.apts.items() if k.split('-')[0] == apt_id.split('-')[0]]
        bx = sum(v.x for v in same) / len(same)
        by = sum(v.y for v in same) / len(same)
        yaw = math.degrees(math.atan2(p.y - by, p.x - bx)) if (abs(p.x - bx) + abs(p.y - by)) > 1 else self.o['yaw']
        self.goal = {'yaw': yaw, 'pitch': 16.0, 'dist': 9000.0, 'target': p}
        self.idle = 0.0

    def set_time(self, hour):
        if not self.sun:
            return
        if 6 <= hour <= 19:
            k = (hour - 6) / 13.0
            pitch = -58.0 * math.sin(math.pi * k) - 3.0
            yaw = 95.0 + 170.0 * k
            intensity = 10.0
        else:
            # вечер/ночь — «синий час»: солнце чуть под горизонтом, небо тёмно-синее, а не чёрное
            pitch, yaw, intensity = 3.5, 280.0, 2.0
        self.sun.set_actor_rotation(unreal.Rotator(roll=0, pitch=pitch, yaw=yaw), False)
        try:
            self.sun.light_component.set_intensity(intensity)
        except Exception:
            pass

    # ---------- камера и мышь ----------
    def mouse(self):
        try:
            r = self.pc.get_mouse_position()
            if isinstance(r, tuple) and len(r) >= 3 and r[-1] is True:
                return r[0], r[1]
            if isinstance(r, tuple) and len(r) == 2:
                return r
        except Exception:
            pass
        return None

    def pick(self):
        try:
            hit = self.pc.get_hit_result_under_cursor_by_channel(unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False)
            if isinstance(hit, tuple):
                hit = hit[-1] if not isinstance(hit[0], unreal.HitResult) else hit[0]
            for v in hit.to_tuple():
                if isinstance(v, unreal.Actor) and v.actor_has_tag('kalit_apt'):
                    return str(v.tags[1])
        except Exception:
            return None
        return None

    def tick(self, dt):
        if not self.ok or not self.pc or not self.cam:
            return
        dt = min(dt, 0.1)
        pc, K = self.pc, self.keys
        m = self.mouse()
        lmb = pc.is_input_key_down(K['LeftMouseButton'])
        rmb = pc.is_input_key_down(K['RightMouseButton'])
        if pc.was_input_key_just_pressed(K['MouseScrollUp']):
            self.goal['dist'] = max(1500.0, self.goal['dist'] * 0.85)
            self.idle = 0.0
        if pc.was_input_key_just_pressed(K['MouseScrollDown']):
            self.goal['dist'] = min(self.span * 4, self.goal['dist'] * 1.18)
            self.idle = 0.0
        if (lmb or rmb) and m:
            if self.drag is None:
                self.drag = ['L' if lmb else 'R', m[0], m[1], 0.0]
            else:
                dx, dy = m[0] - self.drag[1], m[1] - self.drag[2]
                self.drag[1], self.drag[2] = m[0], m[1]
                self.drag[3] += abs(dx) + abs(dy)
                if self.drag[0] == 'L':
                    self.goal['yaw'] += dx * 0.25
                    self.goal['pitch'] = max(3.0, min(80.0, self.goal['pitch'] + dy * 0.2))
                else:
                    yaw = math.radians(self.o['yaw'])
                    s = self.o['dist'] / 900.0
                    t = self.goal['target']
                    self.goal['target'] = unreal.Vector(t.x + (-math.sin(yaw) * dx - math.cos(yaw) * dy) * s,
                                                        t.y + (math.cos(yaw) * dx - math.sin(yaw) * dy) * s, t.z)
                self.idle = 0.0
        elif self.drag is not None:
            if self.drag[0] == 'L' and self.drag[3] < 6:
                apt = self.pick()
                if apt:
                    self.select(apt)
                    self.send({'type': 'apartmentClicked', 'id': apt})
            self.drag = None
        else:
            # подсветка под курсором
            h = self.pick() if m else None
            if h != self.hover:
                prev, self.hover = self.hover, h
                if prev:
                    self.paint(prev)
                if h:
                    self.paint(h)
            self.idle += dt
            if self.idle > IDLE_ORBIT and not self.selected:
                self.goal['yaw'] += dt * 4.0
        # плавное движение к цели
        a = 1.0 - math.exp(-dt * 5.0)
        for k in ('yaw', 'pitch', 'dist'):
            self.o[k] += (self.goal[k] - self.o[k]) * a
        t0, t1 = self.o['target'], self.goal['target']
        self.o['target'] = unreal.Vector(t0.x + (t1.x - t0.x) * a, t0.y + (t1.y - t0.y) * a, t0.z + (t1.z - t0.z) * a)
        yaw, pitch, d = math.radians(self.o['yaw']), math.radians(self.o['pitch']), self.o['dist']
        t = self.o['target']
        pos = unreal.Vector(t.x + d * math.cos(pitch) * math.cos(yaw),
                            t.y + d * math.cos(pitch) * math.sin(yaw),
                            max(300.0, t.z + d * math.sin(pitch)))
        rot = unreal.MathLibrary.find_look_at_rotation(pos, t)
        self.cam.set_actor_location_and_rotation(pos, rot, False, False)


def _tick(dt):
    global _session
    world = _game_world()
    if world is None:
        _session = None
        return
    if _session is None or _session.world != world:
        _session = Session(world)
    try:
        _session.tick(dt)
    except Exception as e:
        unreal.log_warning('[Kalit] мост, кадр: %s' % e)
        _session.ok = False


def install():
    global _tick_handle
    if _tick_handle is None:
        _tick_handle = unreal.register_slate_post_tick_callback(_tick)
        unreal.log('[Kalit] мост к сайту подключён — нажми Play, и стрим пойдёт на сайт')
