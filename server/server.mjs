// Сервер 3D-шоурума: сайт, API квартир, заявки → Telegram, админка.
// Без внешних зависимостей: Node.js 22.13+ (встроенный node:sqlite).
//   node server/server.mjs
import http from 'node:http';
import net from 'node:net';
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { DatabaseSync } from 'node:sqlite';
import { fileURLToPath } from 'node:url';
import { generateApartments, kindOf, unitName, roomsText } from '../web/shared/apartments.mjs';
import { setupDeals } from './deals.mjs';
import { setupTeam, setupReminders, addColumn } from './team.mjs';
import { setupCatalog } from './catalog.mjs';
import { setupLive } from './live.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
try { process.loadEnvFile(path.join(ROOT, '.env')); } catch { /* .env необязателен */ }

const PORT = +process.env.PORT || 5173;
const PUBLIC_URL = (process.env.PUBLIC_URL || process.env.RENDER_EXTERNAL_URL || `http://localhost:${PORT}`).replace(/\/$/, '');
const TG_TOKEN = process.env.TELEGRAM_BOT_TOKEN || '';
const TG_API = (process.env.TELEGRAM_API_BASE || 'https://api.telegram.org').replace(/\/$/, '');
const WEB = path.join(ROOT, 'web');
const DATA = process.env.KALIT_DATA ? path.resolve(process.env.KALIT_DATA) : path.join(ROOT, 'data'); // KALIT_DATA — для проверок на копии базы
const SECURE_COOKIE = PUBLIC_URL.startsWith('https://');
const SESSION_DAYS = 7;
const STATUSES = new Set(['free', 'reserved', 'sold']);
// Unreal Pixel Streaming: адрес сигнального сервера Epic (Wilbur), например http://127.0.0.1:8090.
// Плеер Epic отдаём через наш сервер по /ue/ — тогда он на том же домене, и сайт может с ним общаться.
const UE = (process.env.UE_SIGNALLING || '').replace(/\/$/, '');
const LEAD_STATUSES = new Set(['new', 'in_work', 'done', 'rejected']);

// ---------- база ----------
fs.mkdirSync(DATA, { recursive: true });
const db = new DatabaseSync(path.join(DATA, 'app.db'));
db.exec(`
  PRAGMA journal_mode = WAL;
  CREATE TABLE IF NOT EXISTS projects (
    slug TEXT PRIMARY KEY, name TEXT NOT NULL, config TEXT NOT NULL,
    admin_hash TEXT NOT NULL, tg_chat_id TEXT, tg_chat_title TEXT, created_at INTEGER NOT NULL
  );
  CREATE TABLE IF NOT EXISTS apartments (
    project TEXT NOT NULL, id TEXT NOT NULL, tower TEXT NOT NULL, floor INTEGER NOT NULL, num INTEGER NOT NULL,
    rooms INTEGER NOT NULL, area REAL NOT NULL, plan TEXT, price INTEGER NOT NULL, status TEXT NOT NULL,
    updated_at INTEGER NOT NULL, PRIMARY KEY (project, id)
  );
  CREATE TABLE IF NOT EXISTS leads (
    id INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL, apartment_id TEXT, name TEXT NOT NULL,
    phone TEXT NOT NULL, price INTEGER, status TEXT NOT NULL DEFAULT 'new', tg_sent INTEGER NOT NULL DEFAULT 0,
    tg_error TEXT, created_at INTEGER NOT NULL
  );
  CREATE TABLE IF NOT EXISTS sessions (token_hash TEXT PRIMARY KEY, project TEXT NOT NULL, expires INTEGER NOT NULL);
`);

function hashPassword(pw) {
  const salt = crypto.randomBytes(16);
  return salt.toString('hex') + ':' + crypto.scryptSync(pw, salt, 32).toString('hex');
}
function checkPassword(pw, stored) {
  const [salt, hash] = stored.split(':');
  const got = crypto.scryptSync(pw, Buffer.from(salt, 'hex'), 32);
  return crypto.timingSafeEqual(got, Buffer.from(hash, 'hex'));
}
const sha = (s) => crypto.createHash('sha256').update(s).digest('hex');

// Проекты лежат в projects/<slug>/project.json. Новый проект получает случайный пароль админки,
// он записывается в data/credentials.txt (этот файл не публикуется).
function syncProjects() {
  const dir = path.join(ROOT, 'projects');
  for (const slug of fs.readdirSync(dir)) {
    const file = path.join(dir, slug, 'project.json');
    if (!/^[a-z0-9-]+$/.test(slug) || !fs.existsSync(file)) continue;
    const config = JSON.parse(fs.readFileSync(file, 'utf8'));
    const exists = db.prepare('SELECT 1 FROM projects WHERE slug = ?').get(slug);
    if (exists) {
      db.prepare('UPDATE projects SET name = ?, config = ? WHERE slug = ?').run(config.name, JSON.stringify(config), slug);
    } else {
      const own = process.env.ADMIN_PASSWORD, pass = own || crypto.randomBytes(9).toString('base64url');   // свой пароль из настроек сервера или случайный
      db.prepare('INSERT INTO projects (slug, name, config, admin_hash, created_at) VALUES (?, ?, ?, ?, ?)')
        .run(slug, config.name, JSON.stringify(config), hashPassword(pass), Date.now());
      if (!own) fs.appendFileSync(path.join(DATA, 'credentials.txt'), `${slug}: ${pass}\n`);
      console.log(`Новый проект «${slug}»: пароль админки ${own ? 'взят из ADMIN_PASSWORD' : 'записан в data/credentials.txt'}`);
    }
    // добавляем новые квартиры, существующие (их статусы и цены) не трогаем
    const ins = db.prepare(`INSERT OR IGNORE INTO apartments (project, id, tower, floor, num, rooms, area, plan, price, status, updated_at)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`);
    const gen = generateApartments(config);
    // на этом месте теперь другое помещение (например, этаж отдали под магазины): обновляем, если по нему нет сделки
    const old = new Map(db.prepare('SELECT id, plan FROM apartments WHERE project = ?').all(slug).map((a) => [a.id, a.plan]));
    const hasDeals = !!db.prepare("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'deals'").get();
    const re = db.prepare('UPDATE apartments SET rooms = ?, area = ?, plan = ?, price = ?, status = ?, updated_at = ? WHERE project = ? AND id = ?');
    for (const a of gen) {
      if (old.has(a.id) && old.get(a.id) !== a.plan && !(hasDeals && db.prepare('SELECT 1 FROM deals WHERE project = ? AND apartment_id = ?').get(slug, a.id))) re.run(a.rooms, a.area, a.plan, a.price, a.status, Date.now(), slug, a.id);
      ins.run(slug, a.id, a.tower, a.floor, a.num, a.rooms, a.area, a.plan, a.price, a.status, Date.now());
    }
    // квартиры, которых больше нет в проекте (убрали этаж или блок), удаляем
    const keep = new Set(gen.map((a) => a.id));
    const del = db.prepare('DELETE FROM apartments WHERE project = ? AND id = ?');
    for (const { id } of db.prepare('SELECT id FROM apartments WHERE project = ?').all(slug)) if (!keep.has(id)) del.run(slug, id);
  }
}
syncProjects();

const getProject = (slug) => db.prepare('SELECT * FROM projects WHERE slug = ?').get(slug);
const listApartments = (slug) =>
  db.prepare('SELECT id, tower, floor, num, rooms, area, plan, price, status, updated_at FROM apartments WHERE project = ? ORDER BY tower, floor, num').all(slug);

// ---------- Telegram ----------
let botInfo = null;
async function tg(method, body = {}) {
  if (!TG_TOKEN) throw new Error('TELEGRAM_BOT_TOKEN не задан в .env');
  const r = await fetch(`${TG_API}/bot${TG_TOKEN}/${method}`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
    signal: AbortSignal.timeout(10000),
  });
  const j = await r.json().catch(() => ({}));
  if (!j.ok) throw new Error(j.description || `Telegram HTTP ${r.status}`);
  return j.result;
}
if (TG_TOKEN) tg('getMe').then((me) => { botInfo = me; console.log(`Telegram-бот: @${me.username}`); })
  .catch((e) => console.error('Telegram: не удалось проверить бота —', e.message));

const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const fmtMoney = (cur, v) => cur + Math.round(v).toLocaleString('ru-RU');

async function notifyLead(project, leadId) {
  const lead = db.prepare('SELECT * FROM leads WHERE id = ?').get(leadId);
  if (!project.tg_chat_id) return;
  const cfg = JSON.parse(project.config);
  const apt = lead.apartment_id ? db.prepare('SELECT * FROM apartments WHERE project = ? AND id = ?').get(project.slug, lead.apartment_id) : null;
  const tower = apt && cfg.towers.find((t) => t.id === apt.tower);
  const lines = [
    `🔑 <b>Новая заявка — ${esc(project.name)}</b>`,
    apt ? `${unitName(apt)} <b>${esc(apt.id)}</b> · ${kindOf(apt) === 'shop' ? 'вход с улицы' : roomsText(apt)} · ${apt.area} м² · ${esc(tower?.name || apt.tower)}, ${apt.floor} эт.` : null,
    lead.finish ? `Отделка: ${esc(lead.finish)}` : null,
    lead.price ? `Цена: <b>${fmtMoney(cfg.currency || '$', lead.price)}</b>` : null,
    `Имя: ${esc(lead.name)}`,
    `Телефон: ${esc(lead.phone)}`,
    lead.manager ? `Менеджер: ${esc(lead.manager)}` : null,
    '',
    `<a href="${esc(PUBLIC_URL)}/admin/?p=${project.slug}">Открыть заявки в Kalit</a>`,
  ].filter((l) => l !== null);
  try {
    await tg('sendMessage', { chat_id: project.tg_chat_id, text: lines.join('\n'), parse_mode: 'HTML', disable_web_page_preview: true });
    db.prepare('UPDATE leads SET tg_sent = 1, tg_error = NULL WHERE id = ?').run(leadId);
  } catch (e) {
    db.prepare('UPDATE leads SET tg_error = ? WHERE id = ?').run(e.message.slice(0, 300), leadId);
    console.error('Telegram: заявка не отправлена —', e.message);
  }
}

// ---------- помощники HTTP ----------
function send(res, code, data, headers = {}) {
  const body = typeof data === 'string' ? data : JSON.stringify(data);
  res.writeHead(code, { 'Content-Type': typeof data === 'string' ? 'text/plain; charset=utf-8' : 'application/json; charset=utf-8', ...headers });
  res.end(body);
}
async function readJson(req, max = 20_000) {
  if (!(req.headers['content-type'] || '').includes('application/json')) throw Object.assign(new Error('Нужен JSON'), { code: 415 });
  let size = 0; const chunks = [];
  for await (const c of req) { size += c.length; if (size > max) throw Object.assign(new Error('Слишком большой запрос'), { code: 413 }); chunks.push(c); }
  try { return JSON.parse(Buffer.concat(chunks).toString('utf8') || '{}'); }
  catch { throw Object.assign(new Error('Неверный JSON'), { code: 400 }); }
}
function cookies(req) {
  return Object.fromEntries((req.headers.cookie || '').split(';').map((c) => c.trim().split('=')).filter((p) => p[0]).map(([k, ...v]) => [k, decodeURIComponent(v.join('='))]));
}
const hits = new Map();
function limited(key, max, windowMs) {
  const now = Date.now();
  const h = hits.get(key);
  if (!h || h.reset < now) { hits.set(key, { n: 1, reset: now + windowMs }); return false; }
  return ++h.n > max;
}
// За прокси (Caddy/Nginx) все запросы приходят с 127.0.0.1 — тогда берём адрес клиента из X-Forwarded-For.
// Последний адрес в списке добавляет сам прокси, его нельзя подделать.
const TRUST_PROXY = process.env.TRUST_PROXY === '1';
const ipOf = (req) => {
  if (process.env.RENDER && req.headers['cf-connecting-ip']) return req.headers['cf-connecting-ip'];   // Render стоит за Cloudflare
  if (TRUST_PROXY && req.headers['x-forwarded-for']) return req.headers['x-forwarded-for'].split(',').pop().trim();
  return req.socket.remoteAddress || '?';
};

function session(req) {
  const tok = cookies(req).adm;
  if (!tok) return null;
  const s = db.prepare('SELECT * FROM sessions WHERE token_hash = ?').get(sha(tok));
  if (!s || s.expires < Date.now()) return null;
  const p = getProject(s.project);
  if (!p || !s.user_id) return p; // общий пароль проекта = директор
  const user = team.userOf(s.user_id);
  return user ? { ...p, user } : null;
}
function sessionCookie(token, maxAge) {
  return `adm=${token}; Path=/; HttpOnly; SameSite=Strict; Max-Age=${maxAge}${SECURE_COOKIE ? '; Secure' : ''}`;
}

// ---------- статика ----------
const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8', '.json': 'application/json', '.glb': 'model/gltf-binary', '.gltf': 'model/gltf+json',
  '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.ico': 'image/x-icon', '.md': 'text/plain; charset=utf-8' };
function serveStatic(req, res, urlPath) {
  let rel = decodeURIComponent(urlPath);
  if (rel.endsWith('/')) rel += 'index.html';
  const file = path.resolve(WEB, '.' + rel);
  if (!file.startsWith(WEB + path.sep)) return send(res, 403, 'Forbidden');
  fs.stat(file, (err, st) => {
    if (err) return send(res, 404, 'Not found');
    if (st.isDirectory()) { res.writeHead(301, { Location: urlPath + '/' }); return res.end(); }
    // неизменившийся файл браузер берёт из своей памяти; на Render тяжёлые снимки час не спрашивает вовсе
    const tag = `"${st.size.toString(36)}-${Math.round(st.mtimeMs).toString(36)}"`, h = { ETag: tag, 'Cache-Control': process.env.RENDER && /^\/(walk\/data|textures|models|photo)\//.test(rel) ? 'public, max-age=3600' : 'no-cache' };
    if (req.headers['if-none-match']?.replace(/^W\//, '') === tag) { res.writeHead(304, h); return res.end(); }
    res.writeHead(200, { ...h, 'Content-Type': MIME[path.extname(file).toLowerCase()] || 'application/octet-stream', 'Content-Length': st.size });
    fs.createReadStream(file).pipe(res);
  });
}

// Главная страница 3D-сайта: подставляем название, описание и картинку проекта,
// чтобы ссылка в Telegram / Instagram показывала красивое превью (они не выполняют JS).
function serveShowroom(req, res, url) {
  const slug = url.searchParams.get('p') || 'demo';
  const p = /^[a-z0-9-]+$/.test(slug) ? getProject(slug) : null;
  const cfg = p ? JSON.parse(p.config) : null;
  const free = p ? db.prepare("SELECT COUNT(*) AS n FROM apartments WHERE project = ? AND status = 'free'").get(slug).n : 0;
  const ogFile = fs.existsSync(path.join(WEB, 'og', `${slug}.jpg`)) ? `og/${slug}.jpg` : 'og/demo.jpg';
  const vals = {
    TITLE: cfg ? `${cfg.name} — квартиры в 3D` : 'Kalit — квартиры в 3D',
    DESC: cfg ? `${cfg.city}. Выберите квартиру в 3D: планировки, цены и ипотека. Свободно квартир: ${free}.` : 'Выберите квартиру в 3D',
    OG_IMAGE: `${PUBLIC_URL}/${ogFile}`,
    URL: `${PUBLIC_URL}/?p=${encodeURIComponent(slug)}`,
    SLUG: p ? slug : 'demo',
  };
  const html = fs.readFileSync(path.join(WEB, 'index.html'), 'utf8').replace(/\{\{(\w+)\}\}/g, (m, k) => (k in vals ? esc(vals[k]) : m));
  res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-cache' });
  res.end(req.method === 'HEAD' ? undefined : html);
}

// Манифест «приложения»: у каждого ЖК своё имя и стартовая ссылка
function serveManifest(res, url) {
  const slug = url.searchParams.get('p') || 'demo';
  const p = /^[a-z0-9-]+$/.test(slug) ? getProject(slug) : null;
  const name = p ? p.name : '3D-шоурум ЖК';
  res.writeHead(200, { 'Content-Type': 'application/manifest+json; charset=utf-8', 'Cache-Control': 'no-cache' });
  res.end(JSON.stringify({
    name, short_name: name.length > 14 ? name.slice(0, 14) : name,
    description: 'Выберите квартиру в 3D: планировки, цены, статусы в реальном времени',
    id: `/?p=${slug}`, start_url: `/?p=${slug}`, scope: '/', display: 'standalone', orientation: 'any',
    background_color: '#0b0d12', theme_color: '#0b0d12',
    icons: [
      { src: '/icons/icon-192.png', sizes: '192x192', type: 'image/png' },
      { src: '/icons/icon-512.png', sizes: '512x512', type: 'image/png' },
      { src: '/icons/icon-512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' },
    ],
  }));
}

// ---------- прокси к Unreal Pixel Streaming ----------
function proxyUnreal(req, res, url) {
  if (!UE) return send(res, 503, 'Unreal-стрим не настроен (UE_SIGNALLING в .env)');
  const target = new URL((url.pathname.replace(/^\/ue/, '') || '/') + url.search, UE);
  const pr = http.request(target, { method: req.method, headers: { ...req.headers, host: target.host, ...(req.headers.origin ? { origin: target.origin } : {}) } }, (r) => {
    res.writeHead(r.statusCode || 502, r.headers);
    r.pipe(res);
  });
  pr.on('error', () => { if (!res.headersSent) send(res, 502, 'Unreal-стрим сейчас не запущен'); });
  req.pipe(pr);
}

// ---------- API ----------
const routes = [];
const route = (method, pattern, handler, opts = {}) => routes.push({ method, re: new RegExp('^' + pattern + '$'), handler, ...opts });

const team = setupTeam({ db, route, send, readJson, limited, ipOf, hashPassword, checkPassword, getProject, publicUrl: PUBLIC_URL });
const catalog = setupCatalog({ db, route, send, readJson, limited, ipOf, dataDir: DATA });
const deals = setupDeals({ db, route, send, readJson, team, catalog });
setupReminders({ db, route, send, readJson, digest: deals.digest, tg, esc, publicUrl: PUBLIC_URL });
setupLive({ route, send, readJson, limited, ipOf, dataDir: DATA, rooms: Object.keys(JSON.parse(fs.readFileSync(path.join(ROOT, 'tools/blender/live/rooms.json'), 'utf8'))) });
addColumn(db, 'leads', 'manager', 'TEXT'); // чей покупатель, если пришёл по личной ссылке

// публичное: данные ЖК для 3D-сайта
route('GET', '/api/projects/([a-z0-9-]+)', (req, res, [slug]) => {
  const p = getProject(slug);
  if (!p) return send(res, 404, { error: 'Проект не найден' });
  const config = JSON.parse(p.config);
  delete config.statusOverrides; delete config.apartments; delete config.exclude;
  config.unrealAvailable = !!UE && !!config.unreal;
  send(res, 200, { slug, config, finishes: catalog.finishes(slug), progress: catalog.progress(slug), apartments: listApartments(slug).map(({ updated_at, ...a }) => a) }, { 'Cache-Control': 'no-store' });
});

// публичное: заявка с сайта
route('POST', '/api/projects/([a-z0-9-]+)/leads', async (req, res, [slug]) => {
  const p = getProject(slug);
  if (!p) return send(res, 404, { error: 'Проект не найден' });
  if (limited('lead:' + ipOf(req), 5, 10 * 60_000)) return send(res, 429, { error: 'Слишком много заявок, попробуйте позже' });
  const b = await readJson(req);
  const name = String(b.name || '').trim().slice(0, 80);
  const phone = String(b.phone || '').trim().slice(0, 30);
  if (name.length < 2) return send(res, 400, { error: 'Укажите имя' });
  if (!/^[+\d][\d\s()-]{6,}$/.test(phone)) return send(res, 400, { error: 'Проверьте номер телефона' });
  let aptId = null, price = null, finish = null;
  if (b.apartment) {
    const apt = db.prepare('SELECT id, price, area, status FROM apartments WHERE project = ? AND id = ?').get(slug, String(b.apartment));
    if (!apt) return send(res, 400, { error: 'Квартира не найдена' });
    if (apt.status === 'sold') return send(res, 409, { error: 'Квартира уже продана' });
    aptId = apt.id; price = apt.price;
    const f = catalog.finishFor(slug, b.finish, apt.area);
    if (f) { finish = f.name; price += f.price; }
  }
  const link = team.linkByToken(slug, b.k);
  const r = db.prepare('INSERT INTO leads (project, apartment_id, name, phone, price, manager, finish, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)')
    .run(slug, aptId, name, phone, price, link?.manager ?? null, finish, Date.now());
  catalog.stat(slug, b.s, 'lead', aptId);
  if (link && aptId) team.addEvent(link, 'lead', aptId);
  notifyLead(p, Number(r.lastInsertRowid)); // не ждём Telegram — посетителю отвечаем сразу
  send(res, 201, { ok: true });
});

// заявка застройщика с лендинга продукта → в Telegram владельцу платформы (TELEGRAM_OWNER_CHAT_ID)
route('POST', '/api/b2b-leads', async (req, res) => {
  if (limited('b2b:' + ipOf(req), 5, 10 * 60_000)) return send(res, 429, { error: 'Слишком много заявок, попробуйте позже' });
  const b = await readJson(req);
  const name = String(b.name || '').trim().slice(0, 80);
  const company = String(b.company || '').trim().slice(0, 120);
  const phone = String(b.phone || '').trim().slice(0, 30);
  if (name.length < 2) return send(res, 400, { error: 'Укажите имя' });
  if (!/^[+\d][\d\s()-]{6,}$/.test(phone)) return send(res, 400, { error: 'Проверьте номер телефона' });
  const r = db.prepare('INSERT INTO leads (project, apartment_id, name, phone, created_at) VALUES (?, ?, ?, ?, ?)')
    .run('_platform', company || null, name, phone, Date.now());
  const owner = process.env.TELEGRAM_OWNER_CHAT_ID;
  if (owner && TG_TOKEN) {
    tg('sendMessage', { chat_id: owner, parse_mode: 'HTML', text: `💼 <b>Заявка застройщика</b>\n${esc(name)}${company ? ' · ' + esc(company) : ''}\nТелефон: ${esc(phone)}` })
      .then(() => db.prepare('UPDATE leads SET tg_sent = 1 WHERE id = ?').run(Number(r.lastInsertRowid)))
      .catch((e) => console.error('Telegram (b2b):', e.message));
  }
  console.log(`Заявка застройщика: ${name}${company ? ' / ' + company : ''}`);
  send(res, 201, { ok: true });
});

// вход в админку
route('POST', '/api/admin/login', async (req, res) => {
  if (limited('login:' + ipOf(req), 10, 15 * 60_000)) return send(res, 429, { error: 'Слишком много попыток, подождите 15 минут' });
  const b = await readJson(req);
  const p = getProject(String(b.project || ''));
  const login = String(b.login || '').trim().toLowerCase();
  const user = p && login ? team.login(p.slug, login, String(b.password || '')) : null;
  if (!p || (login ? !user : !checkPassword(String(b.password || ''), p.admin_hash))) return send(res, 401, { error: 'Неверный проект, логин или пароль' });
  const token = crypto.randomBytes(32).toString('base64url');
  db.prepare('DELETE FROM sessions WHERE expires < ?').run(Date.now());
  db.prepare('INSERT INTO sessions (token_hash, project, expires, user_id) VALUES (?, ?, ?, ?)').run(sha(token), p.slug, Date.now() + SESSION_DAYS * 86400_000, user?.id ?? null);
  send(res, 200, { ok: true }, { 'Set-Cookie': sessionCookie(token, SESSION_DAYS * 86400) });
});
route('POST', '/api/admin/logout', (req, res) => {
  const tok = cookies(req).adm;
  if (tok) db.prepare('DELETE FROM sessions WHERE token_hash = ?').run(sha(tok));
  send(res, 200, { ok: true }, { 'Set-Cookie': sessionCookie('', 0) });
});

// всё ниже — только после входа (p = проект этой сессии)
route('GET', '/api/admin/me', (req, res, _, p) => {
  const newLeads = db.prepare("SELECT COUNT(*) AS n FROM leads WHERE project = ? AND status = 'new'").get(p.slug).n;
  send(res, 200, {
    slug: p.slug, name: p.name, config: JSON.parse(p.config), newLeads, publicUrl: PUBLIC_URL,
    user: { name: p.user?.name || '', role: p.user?.role || 'director' }, managers: team.names(p.slug),
    telegram: { botConfigured: !!TG_TOKEN, botUsername: botInfo?.username || null, chatId: p.tg_chat_id, chatTitle: p.tg_chat_title },
  });
}, { auth: true });

route('GET', '/api/admin/apartments', (req, res, _, p) => send(res, 200, listApartments(p.slug)), { auth: true });

route('PATCH', '/api/admin/apartments/([A-Za-z0-9-]+)', async (req, res, [id], p) => {
  const b = await readJson(req);
  const apt = db.prepare('SELECT * FROM apartments WHERE project = ? AND id = ?').get(p.slug, id);
  if (!apt) return send(res, 404, { error: 'Квартира не найдена' });
  const status = b.status ?? apt.status;
  const price = b.price === undefined ? apt.price : Math.round(Number(b.price));
  if (!STATUSES.has(status)) return send(res, 400, { error: 'Неверный статус' });
  if (!Number.isFinite(price) || price <= 0 || price > 1e10) return send(res, 400, { error: 'Неверная цена' });
  if ((status !== apt.status || price !== apt.price) && deals.activeDeal(p.slug, id)) return send(res, 409, { error: 'По квартире есть сделка: статус и цену меняйте в разделе «Продажи»' });
  db.prepare('UPDATE apartments SET status = ?, price = ?, updated_at = ? WHERE project = ? AND id = ?').run(status, price, Date.now(), p.slug, id);
  send(res, 200, db.prepare('SELECT * FROM apartments WHERE project = ? AND id = ?').get(p.slug, id));
}, { auth: true, director: true });

route('GET', '/api/admin/leads', (req, res, _, p) =>
  send(res, 200, db.prepare('SELECT * FROM leads WHERE project = ? ORDER BY id DESC LIMIT 1000').all(p.slug)), { auth: true });

route('PATCH', '/api/admin/leads/(\\d+)', async (req, res, [id], p) => {
  const b = await readJson(req);
  if (!LEAD_STATUSES.has(b.status)) return send(res, 400, { error: 'Неверный статус' });
  const r = db.prepare('UPDATE leads SET status = ? WHERE id = ? AND project = ?').run(b.status, Number(id), p.slug);
  if (!r.changes) return send(res, 404, { error: 'Заявка не найдена' });
  send(res, 200, { ok: true });
}, { auth: true });

route('GET', '/api/admin/leads\\.csv', (req, res, _, p) => {
  const rows = db.prepare('SELECT * FROM leads WHERE project = ? ORDER BY id DESC').all(p.slug);
  const cell = (v) => {
    let s = String(v ?? '');
    if (/^[=+\-@]/.test(s) && !/^\+?\d[\d\s()-]*$/.test(s)) s = "'" + s; // защита от формул в Excel
    return '"' + s.replace(/"/g, '""') + '"';
  };
  const lines = [['Дата', 'Квартира', 'Имя', 'Телефон', 'Цена', 'Статус'].map(cell).join(';')];
  for (const l of rows) lines.push([new Date(l.created_at).toLocaleString('ru-RU'), l.apartment_id, l.name, l.phone, l.price, l.status].map(cell).join(';'));
  res.writeHead(200, { 'Content-Type': 'text/csv; charset=utf-8', 'Content-Disposition': `attachment; filename="leads-${p.slug}.csv"` });
  res.end('﻿' + lines.join('\r\n'));
}, { auth: true, director: true });

// Telegram: найти чаты, где боту написали /start или куда его добавили
route('GET', '/api/admin/telegram/chats', async (req, res) => {
  const updates = await tg('getUpdates', { limit: 100, allowed_updates: ['message', 'my_chat_member'] });
  const chats = new Map();
  for (const u of updates) {
    const c = u.message?.chat || u.my_chat_member?.chat;
    if (c) chats.set(c.id, { id: String(c.id), type: c.type, title: c.title || [c.first_name, c.last_name].filter(Boolean).join(' ') + (c.username ? ` (@${c.username})` : '') });
  }
  send(res, 200, [...chats.values()]);
}, { auth: true, director: true });

route('POST', '/api/admin/telegram', async (req, res, _, p) => {
  const b = await readJson(req);
  const chatId = b.chatId === null ? null : String(b.chatId || '').trim();
  if (chatId !== null && !/^-?\d{3,20}$/.test(chatId)) return send(res, 400, { error: 'Неверный chat ID' });
  db.prepare('UPDATE projects SET tg_chat_id = ?, tg_chat_title = ? WHERE slug = ?').run(chatId, chatId ? String(b.title || '').slice(0, 120) : null, p.slug);
  send(res, 200, { ok: true });
}, { auth: true, director: true });

route('POST', '/api/admin/telegram/test', async (req, res, _, p) => {
  if (!p.tg_chat_id) return send(res, 400, { error: 'Сначала выберите чат' });
  await tg('sendMessage', { chat_id: p.tg_chat_id, text: `✅ Kalit подключён к «${p.name}». Сюда будут приходить заявки с 3D-сайта.` });
  send(res, 200, { ok: true });
}, { auth: true, director: true });

route('POST', '/api/admin/password', async (req, res, _, p) => {
  const b = await readJson(req);
  if (p.user) { team.changeOwn(p.user.id, b.current, b.next); return send(res, 200, { ok: true }); }
  if (!checkPassword(String(b.current || ''), p.admin_hash)) return send(res, 400, { error: 'Текущий пароль неверный' });
  const next = String(b.next || '');
  if (next.length < 8) return send(res, 400, { error: 'Новый пароль — минимум 8 символов' });
  db.prepare('UPDATE projects SET admin_hash = ? WHERE slug = ?').run(hashPassword(next), p.slug);
  send(res, 200, { ok: true });
}, { auth: true });

// ---------- сервер ----------
const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, 'http://x');
  try {
    if (url.pathname.startsWith('/api/')) {
      for (const r of routes) {
        if (r.method !== req.method) continue;
        const m = r.re.exec(url.pathname);
        if (!m) continue;
        let p = null;
        if (r.auth) { p = session(req); if (!p) return send(res, 401, { error: 'Нужно войти' }); }
        if (r.director && p.user?.role === 'manager') return send(res, 403, { error: 'Это доступно только директору' });
        return await r.handler(req, res, m.slice(1), p);
      }
      return send(res, 404, { error: 'Нет такого API' });
    }
    if (req.method !== 'GET' && req.method !== 'HEAD') return send(res, 405, 'Method not allowed');
    if (url.pathname === '/admin') { res.writeHead(301, { Location: '/admin/' + url.search }); return res.end(); }
    if (url.pathname === '/' || url.pathname === '/index.html') return serveShowroom(req, res, url);
    if (url.pathname.startsWith('/media/')) return catalog.serveMedia(res, url.pathname);
    if (url.pathname === '/manifest.webmanifest') return serveManifest(res, url);
    if (url.pathname === '/ue' || url.pathname.startsWith('/ue/')) return proxyUnreal(req, res, url);
    serveStatic(req, res, url.pathname);
  } catch (e) {
    if (!res.headersSent) send(res, e.code >= 400 && e.code < 600 ? e.code : 500, { error: e.code ? e.message : 'Ошибка сервера: ' + e.message });
    if (!e.code) console.error(e);
  }
});
// WebSocket плеера (сигнализация WebRTC) — тоже через наш сервер
server.on('upgrade', (req, socket, head) => {
  if (!UE || !req.url.startsWith('/ue')) return socket.destroy();
  const t = new URL(req.url.replace(/^\/ue/, '') || '/', UE);
  const up = net.connect(+t.port || 80, t.hostname, () => {
    // сигнальный сервер Epic пускает только «свои» Origin — представляемся им (проверку делаем мы: путь /ue/ наш)
    const headers = { ...req.headers, host: t.host, origin: t.origin };
    const CRLF = '\r\n';
    up.write(`${req.method} ${t.pathname}${t.search} HTTP/1.1${CRLF}` +
      Object.entries(headers).map(([k, v]) => `${k}: ${v}`).join(CRLF) + CRLF + CRLF);
    if (head?.length) up.write(head);
    socket.pipe(up).pipe(socket);
  });
  up.on('error', () => socket.destroy());
  socket.on('error', () => up.destroy());
});

server.listen(PORT, process.env.HOST || (TRUST_PROXY ? '127.0.0.1' : '0.0.0.0'), () => console.log(`Шоурум: ${PUBLIC_URL}/?p=demo · Админка: ${PUBLIC_URL}/admin/`));
