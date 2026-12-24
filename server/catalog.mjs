// Аналитика сайта, варианты отделки, ход стройки, загрузка квартир из таблицы.
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { addColumn } from './team.mjs';

const bad = (msg, code = 400) => Object.assign(new Error(msg), { code });
const text = (v, max) => String(v ?? '').trim().slice(0, max);
const isDay = (s) => /^\d{4}-\d{2}-\d{2}$/.test(s || '') && new Date(s + 'T00:00:00Z').toString() !== 'Invalid Date' && new Date(s + 'T00:00:00Z').toISOString().startsWith(s);
const today = () => new Date(Date.now() + 5 * 3600_000).toISOString().slice(0, 10); // Ташкент
const STEP = { open: 'opened', view: 'viewed', plan: 'planned', lead: 'lead' };
const MAX_PHOTO = 8 * 1024 * 1024;

function imageType(b) {
  if (b[0] === 0xff && b[1] === 0xd8 && b[2] === 0xff) return 'jpg';
  if (b.subarray(0, 8).equals(Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]))) return 'png';
  if (b.toString('latin1', 0, 4) === 'RIFF' && b.toString('latin1', 8, 12) === 'WEBP') return 'webp';
  return null;
}

export function setupCatalog({ db, route, send, readJson, limited, ipOf, dataDir }) {
  db.exec(`
    CREATE TABLE IF NOT EXISTS visits (
      project TEXT NOT NULL, sid TEXT NOT NULL, day TEXT NOT NULL, opened INTEGER NOT NULL DEFAULT 0, viewed INTEGER NOT NULL DEFAULT 0,
      planned INTEGER NOT NULL DEFAULT 0, lead INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (project, day, sid)
    );
    CREATE TABLE IF NOT EXISTS apt_stats (
      project TEXT NOT NULL, apartment_id TEXT NOT NULL, day TEXT NOT NULL, viewed INTEGER NOT NULL DEFAULT 0,
      planned INTEGER NOT NULL DEFAULT 0, lead INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (project, day, apartment_id)
    );
    CREATE TABLE IF NOT EXISTS finishes (
      id INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL, name TEXT NOT NULL, per_m2 INTEGER NOT NULL, note TEXT, active INTEGER NOT NULL DEFAULT 1
    );
    CREATE TABLE IF NOT EXISTS progress (
      id INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL, month TEXT NOT NULL, caption TEXT, file TEXT NOT NULL, created_at INTEGER NOT NULL
    );
  `);
  addColumn(db, 'leads', 'finish', 'TEXT');

  // ---------- аналитика: без имён и адресов, только случайный номер вкладки ----------
  const goodSid = (s) => typeof s === 'string' && /^[A-Za-z0-9_-]{16,40}$/.test(s);
  function stat(slug, sid, kind, aptId) {
    const col = STEP[kind];
    if (!col || !goodSid(sid)) return;
    const d = today();
    db.prepare(`INSERT INTO visits (project, sid, day, ${col}) VALUES (?, ?, ?, 1) ON CONFLICT DO UPDATE SET ${col} = 1`).run(slug, sid, d);
    if (aptId && col !== 'opened') db.prepare(`INSERT INTO apt_stats (project, apartment_id, day, ${col}) VALUES (?, ?, ?, 1) ON CONFLICT DO UPDATE SET ${col} = ${col} + 1`).run(slug, aptId, d);
  }
  route('POST', '/api/projects/([a-z0-9-]+)/stat', async (req, res, [slug]) => {
    if (limited('stat:' + ipOf(req), 300, 10 * 60_000)) throw bad('Слишком много запросов', 429);
    const b = await readJson(req);
    if (!['open', 'view', 'plan'].includes(b.kind) || !goodSid(b.s)) throw bad('Неверное событие');
    const apt = db.prepare('SELECT id FROM apartments WHERE project = ? AND id = ?').get(slug, text(b.apartment, 40));
    if (b.kind === 'open' ? !db.prepare('SELECT 1 FROM projects WHERE slug = ?').get(slug) : !apt) throw bad('Не найдено', 404);
    stat(slug, b.s, b.kind, apt?.id);
    send(res, 200, { ok: true });
  });
  route('GET', '/api/admin/analytics', (req, res, _, p) => {
    const q = new URL(req.url, 'http://x').searchParams, from = q.get('from'), to = q.get('to');
    if (!isDay(from) || !isDay(to) || from > to) throw bad('Проверьте период');
    const f = db.prepare(`SELECT COALESCE(SUM(MAX(opened, viewed, planned, lead)), 0) AS opened, COALESCE(SUM(MAX(viewed, planned, lead)), 0) AS viewed,
      COALESCE(SUM(planned), 0) AS planned, COALESCE(SUM(lead), 0) AS lead FROM visits WHERE project = ? AND day BETWEEN ? AND ?`).get(p.slug, from, to);
    const apts = db.prepare(`SELECT s.apartment_id AS id, a.rooms, a.area, a.floor, a.price, a.status, SUM(s.viewed) AS viewed, SUM(s.planned) AS planned, SUM(s.lead) AS lead
      FROM apt_stats s JOIN apartments a ON a.project = s.project AND a.id = s.apartment_id WHERE s.project = ? AND s.day BETWEEN ? AND ?
      GROUP BY s.apartment_id ORDER BY viewed DESC, lead DESC LIMIT 15`).all(p.slug, from, to);
    const days = db.prepare('SELECT day, COUNT(*) AS n FROM visits WHERE project = ? AND day BETWEEN ? AND ? GROUP BY day ORDER BY day').all(p.slug, from, to);
    send(res, 200, { ...f, apartments: apts, days });
  }, { auth: true, director: true });

  // ---------- отделка ----------
  const finishes = (slug) => db.prepare('SELECT id, name, per_m2, note FROM finishes WHERE project = ? AND active = 1 ORDER BY per_m2, id').all(slug);
  const finishFor = (slug, id, area) => {
    if (!id) return null;
    const f = finishes(slug).find((x) => x.id === Number(id));
    if (!f) throw bad('Такой отделки нет');
    return { name: f.name, price: Math.round(f.per_m2 * area) };
  };
  route('GET', '/api/admin/finishes', (req, res, _, p) => send(res, 200, finishes(p.slug)), { auth: true });
  route('POST', '/api/admin/finishes', async (req, res, _, p) => {
    const b = await readJson(req);
    const name = text(b.name, 60), per = Math.round(Number(b.per_m2));
    if (name.length < 2) throw bad('Назовите отделку');
    if (b.per_m2 === '' || !Number.isFinite(per) || per < 0 || per > 1e7) throw bad('Проверьте цену за м²');
    if (finishes(p.slug).length >= 12) throw bad('Не больше 12 вариантов');
    db.prepare('INSERT INTO finishes (project, name, per_m2, note) VALUES (?, ?, ?, ?)').run(p.slug, name, per, text(b.note, 200) || null);
    send(res, 201, finishes(p.slug));
  }, { auth: true, director: true });
  route('POST', '/api/admin/finishes/(\\d+)/off', async (req, res, [id], p) => {
    await readJson(req);
    db.prepare('UPDATE finishes SET active = 0 WHERE id = ? AND project = ?').run(Number(id), p.slug);
    send(res, 200, finishes(p.slug));
  }, { auth: true, director: true });

  // ---------- ход стройки ----------
  const media = path.join(dataDir, 'media');
  const progress = (slug) => db.prepare('SELECT id, month, caption, file FROM progress WHERE project = ? ORDER BY month DESC, id').all(slug)
    .map(({ file, ...r }) => ({ ...r, url: `/media/${slug}/${file}` }));
  route('GET', '/api/admin/progress', (req, res, _, p) => send(res, 200, progress(p.slug)), { auth: true });
  route('POST', '/api/admin/progress', async (req, res, _, p) => {
    const q = new URL(req.url, 'http://x').searchParams, month = q.get('month') || '';
    if (!/^20\d{2}-(0[1-9]|1[0-2])$/.test(month)) throw bad('Выберите месяц');
    if (!/^image\//.test(req.headers['content-type'] || '')) throw bad('Нужна фотография', 415); // чужой сайт такой запрос без разрешения не отправит
    if (db.prepare('SELECT COUNT(*) AS n FROM progress WHERE project = ?').get(p.slug).n >= 500) throw bad('Не больше 500 фотографий');
    let size = 0; const chunks = [];
    for await (const c of req) { size += c.length; if (size > MAX_PHOTO) throw bad('Фото больше 8 МБ', 413); chunks.push(c); }
    const buf = Buffer.concat(chunks), ext = imageType(buf);
    if (!ext) throw bad('Подойдут JPG, PNG или WebP');
    const file = crypto.randomBytes(12).toString('hex') + '.' + ext;
    fs.mkdirSync(path.join(media, p.slug), { recursive: true });
    fs.writeFileSync(path.join(media, p.slug, file), buf);
    db.prepare('INSERT INTO progress (project, month, caption, file, created_at) VALUES (?, ?, ?, ?, ?)').run(p.slug, month, text(q.get('caption'), 160) || null, file, Date.now());
    send(res, 201, progress(p.slug));
  }, { auth: true, director: true });
  route('DELETE', '/api/admin/progress/(\\d+)', (req, res, [id], p) => {
    const r = db.prepare('SELECT file FROM progress WHERE id = ? AND project = ?').get(Number(id), p.slug);
    if (!r) throw bad('Фото не найдено', 404);
    db.prepare('DELETE FROM progress WHERE id = ?').run(Number(id));
    fs.rmSync(path.join(media, p.slug, r.file), { force: true });
    send(res, 200, progress(p.slug));
  }, { auth: true, director: true });
  function serveMedia(res, pathname) {
    const m = /^\/media\/([a-z0-9-]+)\/([a-f0-9]{24}\.(jpg|png|webp))$/.exec(pathname);
    const file = m && path.join(media, m[1], m[2]);
    if (!file || !fs.existsSync(file)) return send(res, 404, 'Not found');
    res.writeHead(200, { 'Content-Type': m[3] === 'jpg' ? 'image/jpeg' : `image/${m[3]}`, 'Cache-Control': 'public, max-age=31536000, immutable', 'X-Content-Type-Options': 'nosniff' });
    fs.createReadStream(file).pipe(res);
  }

  // ---------- загрузка квартир: сначала проверка (dry), потом запись целиком или никак ----------
  route('POST', '/api/admin/import', async (req, res, _, p) => {
    const b = await readJson(req, 4 * 1024 * 1024);
    if (!Array.isArray(b.rows) || !b.rows.length || b.rows.length > 20000) throw bad('В таблице нет строк с квартирами');
    const known = new Map(db.prepare('SELECT * FROM apartments WHERE project = ?').all(p.slug).map((a) => [a.id, a]));
    const busy = new Set(db.prepare("SELECT apartment_id FROM deals WHERE project = ? AND stage != 'cancelled'").all(p.slug).map((d) => d.apartment_id));
    const errors = [], changes = [], seen = new Set(); let same = 0;
    b.rows.forEach((r, i) => {
      const line = Number(r?.line) || i + 2, id = text(r?.id, 40), a = known.get(id);
      const err = (m) => errors.push({ line, text: m });
      if (!a) return err(`Квартиры ${id || '(без номера)'} нет в этом ЖК`);
      if (seen.has(id)) return err(`${id} встречается дважды`);
      seen.add(id);
      const n = { price: r.price ?? a.price, area: r.area ?? a.area, rooms: r.rooms ?? a.rooms, status: r.status ?? a.status };
      if (!Number.isFinite(n.price) || n.price <= 0 || n.price > 1e10) return err(`${id}: неверная цена`);
      if (!Number.isFinite(n.area) || n.area <= 0 || n.area > 5000) return err(`${id}: неверная площадь`);
      if (!Number.isInteger(n.rooms) || n.rooms < 0 || n.rooms > 20) return err(`${id}: неверное число комнат`);
      if (!['free', 'reserved', 'sold'].includes(n.status)) return err(`${id}: неизвестный статус`);
      n.price = Math.round(n.price);
      if (['price', 'area', 'rooms', 'status'].every((k) => n[k] === a[k])) { same++; return; }
      if (busy.has(id)) return err(`${id}: по квартире есть сделка, пропущена`);
      changes.push({ id, before: { price: a.price, area: a.area, rooms: a.rooms, status: a.status }, after: n });
    });
    if (!b.dry && changes.length) {
      const up = db.prepare('UPDATE apartments SET price = ?, area = ?, rooms = ?, status = ?, updated_at = ? WHERE project = ? AND id = ?');
      db.exec('BEGIN IMMEDIATE');
      try { for (const { id, after: n } of changes) up.run(n.price, n.area, n.rooms, n.status, Date.now(), p.slug, id); db.exec('COMMIT'); }
      catch (e) { db.exec('ROLLBACK'); throw e; }
    }
    send(res, 200, { changed: changes.length, same, skipped: errors.length, errors: errors.slice(0, 50), sample: changes.slice(0, 8) });
  }, { auth: true, director: true });

  return { stat, finishes, finishFor, progress, serveMedia };
}
