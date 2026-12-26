// Живой Blender: посетитель остановился → сайт ставит камеру в очередь → Blender (tools/blender/kalit_live.py).
// На одной видеокарте помещается одна комната, поэтому держим ту, где сейчас люди: server/live-blender.mjs переключает.
// Blender сам забирает задание и возвращает кадр Cycles. Blender ходит к нам, поэтому может стоять на любой машине.
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';

const LIMIT = { x: [-60, 60], y: [0.05, 60], z: [-60, 60], yaw: [-1e4, 1e4], pitch: [-1.57, 1.57], fov: [20, 100], w: [160, 1920], h: [160, 1920] };
const MAX_PIXELS = 1920 * 1080, MAX_JPEG = 12e6, KEEP_MS = 90_000, QUEUE = 20;

export function setupLive({ route, send, readJson, limited, ipOf, dataDir, rooms, pollMs = 20_000, holdMs = 60_000, restMs = 10 * 60_000, freshMs = 25_000 }) {
  const ROOMS = new Set(rooms);
  const file = path.join(dataDir, 'live-key.txt');
  if (!fs.existsSync(file)) fs.writeFileSync(file, crypto.randomBytes(24).toString('base64url'));
  const KEY = Buffer.from(fs.readFileSync(file, 'utf8').trim());
  const jobs = new Map();       // id → { id, client, room, cam, at, taken, dead, img: Buffer[], last, wait: Set }
  const latest = new Map();     // посетитель → id его последнего кадра: старые отменяются
  const idle = new Map();       // комната → ждущие задания Blender
  const seen = new Map();       // комната → когда Blender был на связи

  const people = new Map();     // посетитель → { room, since, at }: кто сейчас в какой комнате
  let left = null;             // комната, которую только что закрыли: уступает очередь другим
  let cur = null, curAt = 0, lastSeen = Date.now(), load = null, bosses = new Set();   // cur — комната в видеопамяти, load — та, что загружается

  const isWorker = (req) => { const k = Buffer.from(String(req.headers['x-live-key'] || '')); return k.length === KEY.length && crypto.timingSafeEqual(k, KEY); };
  const online = (room) => (idle.get(room)?.size > 0) || Date.now() - (seen.get(room) || 0) < 45_000;
  const wake = (j) => { for (const f of [...j.wait]) f(); };
  const kill = (id) => { const j = jobs.get(id); if (j) { j.dead = true; jobs.delete(id); wake(j); if (latest.get(j.client) === id) latest.delete(j.client); } };
  const sweep = () => { for (const j of jobs.values()) if (Date.now() - j.at > KEEP_MS) kill(j.id); };
  const waiting = (room) => [...jobs.values()].filter((j) => j.room === room && !j.taken);
  const give = (room) => { const set = idle.get(room); if (!set?.size) return; const j = waiting(room)[0]; if (j) { const f = set.values().next().value; f(j); } };
  // какую комнату держать: пусто → прежнюю (или ничего, если давно никого), занято двумя → меняемся не чаще раза в holdMs
  function target() {
    const now = Date.now(), rooms = new Map();
    for (const [c, v] of people) { if (now - v.at > freshMs) { people.delete(c); continue; } lastSeen = now; rooms.set(v.room, Math.min(rooms.get(v.room) ?? 1 / 0, v.since)); }
    if (!rooms.size) return cur && now - lastSeen < restMs ? cur : null;
    const others = [...rooms].filter(([k]) => k !== (cur ?? left)).sort((a, b) => a[1] - b[1]);
    if (cur && rooms.has(cur) && (!others.length || now - curAt < holdMs)) return cur;
    return others[0]?.[0] ?? cur ?? left;
  }
  function here(client, room) {
    const v = people.get(client); people.set(client, { room, since: v?.room === room ? v.since : Date.now(), at: Date.now() }); steer();
  }
  function steer() {
    const t = target();
    if (cur && t !== cur) for (const f of [...(idle.get(cur) || [])]) f(null);
    if (t && !cur && !load) for (const f of [...bosses]) f(t);
  }
  const state = (room) => {
    if (cur === room && online(room)) return 'ready';
    if (load && Date.now() - load.at < 150_000) return load.room === room ? 'loading' : 'busy';
    if (cur && online(cur)) return target() === room ? 'loading' : 'busy';
    return bosses.size ? 'loading' : 'off';
  };
  setInterval(() => { sweep(); steer(); }, 5_000).unref();

  route('GET', '/api/live/status', (req, res) => {
    const q = new URL(req.url, 'http://x').searchParams, room = q.get('room') || '', client = q.get('client') || '';
    if (limited('live-st:' + ipOf(req), 120, 60_000)) return send(res, 429, { error: 'Слишком часто' });
    if (ROOMS.has(room) && /^[\w-]{8,64}$/.test(client) && people.size < 500) here(client, room);
    send(res, 200, { state: ROOMS.has(room) ? state(room) : 'off' }, { 'Cache-Control': 'no-store' });
  });

  route('POST', '/api/live/shot', async (req, res) => {
    if (limited('live:' + ipOf(req), 60, 60_000)) return send(res, 429, { error: 'Слишком часто, подождите минуту' });
    const b = await readJson(req), room = String(b.room || ''), client = String(b.client || '');
    if (!ROOMS.has(room) || !/^[\w-]{8,64}$/.test(client)) return send(res, 400, { error: 'Неверный запрос' });
    const cam = {};
    for (const [k, [lo, hi]] of Object.entries(LIMIT)) {
      if (typeof b[k] !== 'number' || !(b[k] >= lo && b[k] <= hi)) return send(res, 400, { error: 'Неверная камера: ' + k });
      cam[k] = b[k];
    }
    if (cam.w * cam.h > MAX_PIXELS) return send(res, 400, { error: 'Слишком большой кадр' });
    here(client, room);
    if (state(room) !== 'ready') return send(res, 503, { error: 'Blender сейчас занят другой комнатой' });
    kill(latest.get(client));
    if (waiting(room).length >= QUEUE) return send(res, 503, { error: 'Очередь занята' });
    const j = { id: crypto.randomUUID(), client, room, cam, at: Date.now(), taken: false, dead: false, img: [], last: 0, wait: new Set() };
    jobs.set(j.id, j); latest.set(client, j.id); give(room);
    send(res, 201, { id: j.id, ahead: waiting(room).filter((o) => o !== j).length });
  });

  // отмена: человек пошёл дальше
  route('POST', '/api/live/cancel/([0-9a-f-]{36})', (req, res, [id]) => { kill(id); send(res, 200, { ok: true }); });

  // кадр ступени N; ответ приходит, как только он готов
  route('GET', '/api/live/shot/([0-9a-f-]{36})/(\\d)', (req, res, [id, n]) => {
    const j = jobs.get(id); n = +n;
    if (!j) return send(res, 410, { error: 'Кадр отменён' });
    const done = () => {
      if (!j.img[n] && !j.dead) return;
      clearTimeout(t); j.wait.delete(done);
      if (res.headersSent || res.destroyed) return;
      if (!j.img[n]) return send(res, 410, { error: 'Кадр отменён' });
      res.writeHead(200, { 'Content-Type': 'image/jpeg', 'Content-Length': j.img[n].length, 'Cache-Control': 'no-store', 'X-Last': j.last && n === j.img.length - 1 ? '1' : '0' });
      res.end(j.img[n]);
    };
    const t = setTimeout(() => { j.wait.delete(done); if (!res.headersSent) send(res, 504, { error: 'Blender не ответил' }); }, KEEP_MS);
    res.on('close', () => { clearTimeout(t); j.wait.delete(done); });
    j.wait.add(done); done();
  });

  // ---- только для Blender, по ключу data/live-key.txt
  // запускающая программа спрашивает, какую комнату открыть; ответ приходит, когда в ней кто-то есть
  route('GET', '/api/live/want', (req, res) => {
    if (!isWorker(req)) return send(res, 403, { error: 'Нет доступа' });
    if (cur) { seen.delete(cur); for (const j of [...jobs.values()]) if (j.room === cur) kill(j.id); }
    cur = null; load = null;
    const off = () => { clearTimeout(t); bosses.delete(take); };
    const take = (room) => { off(); load = { room, at: Date.now() }; send(res, 200, { room }); };
    const t = setTimeout(() => { off(); if (!res.destroyed) { res.writeHead(204); res.end(); } }, pollMs);
    res.on('close', off);
    bosses.add(take); steer();
  });
  route('GET', '/api/live/next', (req, res) => {
    if (!isWorker(req)) return send(res, 403, { error: 'Нет доступа' });
    const room = new URL(req.url, 'http://x').searchParams.get('room') || '', set = idle.get(room) || idle.set(room, new Set()).get(room);
    if (!ROOMS.has(room)) return send(res, 400, { error: 'Нет такой комнаты' });
    seen.set(room, Date.now()); if (cur !== room) { cur = room; curAt = Date.now(); } load = null;
    const off = () => { clearTimeout(t); set.delete(take); };
    const take = (j) => { off(); if (!j) { seen.delete(room); left = room; cur = null; res.writeHead(205); return res.end(); } j.taken = true; seen.set(room, Date.now()); send(res, 200, { id: j.id, ...j.cam }); };
    const t = setTimeout(() => { off(); if (!res.destroyed) { res.writeHead(204); res.end(); } }, pollMs);
    res.on('close', off);
    set.add(take); steer(); if (set.has(take)) give(room);
  });
  route('POST', '/api/live/done', async (req, res) => {
    if (!isWorker(req)) return send(res, 403, { error: 'Нет доступа' });
    const q = new URL(req.url, 'http://x').searchParams, parts = []; let n = 0;
    for await (const c of req) { n += c.length; if (n > MAX_JPEG) return send(res, 413, { error: 'Кадр слишком большой' }); parts.push(c); }
    const j = jobs.get(q.get('id')), i = +q.get('stage');
    if (!j) { res.writeHead(205); return res.end(); }      // отменён: Blender бросает оставшиеся ступени
    seen.set(j.room, Date.now());
    if (!(i >= 0 && i < 5)) return send(res, 400, { error: 'Неверная ступень' });
    j.img[i] = Buffer.concat(parts); if (q.get('last') === '1') j.last = 1; wake(j);
    send(res, 200, { ok: true });
  });
}
