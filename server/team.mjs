// Сотрудники (директор и менеджеры), личные ссылки покупателей и ежедневные напоминания в Telegram.
import crypto from 'node:crypto';

const bad = (msg, code = 400) => Object.assign(new Error(msg), { code });
const text = (v, max) => String(v ?? '').trim().slice(0, max);
const PHONE = /^[+\d][\d\s()-]{6,}$/;
const MAX_EVENTS = 2000; // на одну ссылку, чтобы её нельзя было забить мусором
const TZ = 5 * 3600_000;

export function addColumn(db, table, column, def) {
  if (!db.prepare(`PRAGMA table_info(${table})`).all().some((c) => c.name === column)) db.exec(`ALTER TABLE ${table} ADD COLUMN ${column} ${def}`);
}

export function setupTeam({ db, route, send, readJson, limited, ipOf, hashPassword, checkPassword, getProject, publicUrl }) {
  db.exec(`
    CREATE TABLE IF NOT EXISTS users (
      id INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL, login TEXT NOT NULL, name TEXT NOT NULL,
      role TEXT NOT NULL, hash TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1, created_at INTEGER NOT NULL, UNIQUE (project, login)
    );
    CREATE TABLE IF NOT EXISTS links (
      id INTEGER PRIMARY KEY AUTOINCREMENT, token TEXT NOT NULL UNIQUE, project TEXT NOT NULL, name TEXT NOT NULL, phone TEXT,
      manager TEXT NOT NULL, user_id INTEGER, active INTEGER NOT NULL DEFAULT 1, created_at INTEGER NOT NULL
    );
    CREATE TABLE IF NOT EXISTS link_events (
      id INTEGER PRIMARY KEY AUTOINCREMENT, link_id INTEGER NOT NULL, kind TEXT NOT NULL, apartment_id TEXT, seconds INTEGER NOT NULL DEFAULT 0, at INTEGER NOT NULL
    );
    CREATE INDEX IF NOT EXISTS link_events_link ON link_events (link_id);
  `);
  addColumn(db, 'sessions', 'user_id', 'INTEGER');

  // ---------- сотрудники ----------
  const userByLogin = (slug, login) => db.prepare('SELECT * FROM users WHERE project = ? AND login = ? AND active = 1').get(slug, login);
  const listUsers = (slug) => db.prepare('SELECT id, login, name, role, active FROM users WHERE project = ? ORDER BY active DESC, name').all(slug);
  const newPassword = (v) => { const s = String(v || ''); if (s.length < 8 || s.length > 200) throw bad('Пароль: минимум 8 символов'); return s; };

  route('GET', '/api/admin/users', (req, res, _, p) => send(res, 200, listUsers(p.slug)), { auth: true, director: true });
  route('POST', '/api/admin/users', async (req, res, _, p) => {
    const b = await readJson(req);
    const login = text(b.login, 40).toLowerCase(), name = text(b.name, 80);
    if (!/^[a-z0-9._-]{3,40}$/.test(login)) throw bad('Логин: от 3 латинских букв или цифр');
    if (name.length < 2) throw bad('Укажите имя сотрудника');
    if (!['manager', 'director'].includes(b.role)) throw bad('Выберите роль');
    const hash = hashPassword(newPassword(b.password));
    if (db.prepare('SELECT 1 FROM users WHERE project = ? AND login = ?').get(p.slug, login)) throw bad('Такой логин уже есть', 409);
    if (db.prepare('SELECT 1 FROM users WHERE project = ? AND name = ? AND active = 1').get(p.slug, name)) throw bad('Сотрудник с таким именем уже есть, добавьте фамилию', 409);
    db.prepare('INSERT INTO users (project, login, name, role, hash, created_at) VALUES (?, ?, ?, ?, ?, ?)').run(p.slug, login, name, b.role, hash, Date.now());
    send(res, 201, listUsers(p.slug));
  }, { auth: true, director: true });
  // отключить / включить / задать новый пароль; старые входы сотрудника сразу закрываются
  route('PATCH', '/api/admin/users/(\\d+)', async (req, res, [id], p) => {
    const b = await readJson(req);
    const u = db.prepare('SELECT * FROM users WHERE id = ? AND project = ?').get(Number(id), p.slug);
    if (!u) throw bad('Сотрудник не найден', 404);
    if (p.user?.id === u.id && b.active === false) throw bad('Нельзя отключить самого себя');
    if (b.password !== undefined) db.prepare('UPDATE users SET hash = ? WHERE id = ?').run(hashPassword(newPassword(b.password)), u.id);
    if (typeof b.active === 'boolean') db.prepare('UPDATE users SET active = ? WHERE id = ?').run(b.active ? 1 : 0, u.id);
    db.prepare('DELETE FROM sessions WHERE user_id = ?').run(u.id);
    send(res, 200, listUsers(p.slug));
  }, { auth: true, director: true });

  // ---------- личные ссылки ----------
  const urlOf = (l) => `${publicUrl}/?p=${l.project}&k=${l.token}`;
  function linkView(l) {
    const ev = db.prepare('SELECT kind, apartment_id, seconds, at FROM link_events WHERE link_id = ? ORDER BY id').all(l.id);
    const apts = new Map();
    for (const e of ev) {
      if (!e.apartment_id) continue;
      const a = apts.get(e.apartment_id) || { id: e.apartment_id, views: 0, seconds: 0, plan: 0, lead: 0 };
      if (e.kind === 'view') { a.views++; a.seconds += e.seconds; } else a[e.kind]++;
      apts.set(e.apartment_id, a);
    }
    return {
      id: l.id, name: l.name, phone: l.phone, manager: l.manager, active: l.active, created_at: l.created_at, url: urlOf(l),
      visits: ev.filter((e) => e.kind === 'open').length, last: ev.at(-1)?.at || null,
      apartments: [...apts.values()].sort((a, b) => b.lead - a.lead || b.seconds - a.seconds || b.views - a.views),
    };
  }
  const isManager = (p) => p.user?.role === 'manager';
  const getLink = (p, id) => {
    const l = db.prepare('SELECT * FROM links WHERE id = ? AND project = ?').get(Number(id), p.slug);
    if (!l || (isManager(p) && l.user_id !== p.user.id)) throw bad('Ссылка не найдена', 404);
    return l;
  };
  route('GET', '/api/admin/links', (req, res, _, p) => {
    const rows = isManager(p)
      ? db.prepare('SELECT * FROM links WHERE project = ? AND user_id = ? ORDER BY id DESC LIMIT 300').all(p.slug, p.user.id)
      : db.prepare('SELECT * FROM links WHERE project = ? ORDER BY id DESC LIMIT 300').all(p.slug);
    send(res, 200, rows.map(linkView));
  }, { auth: true });
  route('POST', '/api/admin/links', async (req, res, _, p) => {
    const b = await readJson(req);
    const name = text(b.name, 80), phone = text(b.phone, 30), manager = p.user?.name || text(b.manager, 80);
    if (name.length < 2) throw bad('Укажите имя покупателя');
    if (phone && !PHONE.test(phone)) throw bad('Проверьте номер телефона');
    if (manager.length < 2) throw bad('Укажите менеджера');
    const r = db.prepare('INSERT INTO links (token, project, name, phone, manager, user_id, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)')
      .run(crypto.randomBytes(12).toString('base64url'), p.slug, name, phone || null, manager, p.user?.id ?? null, Date.now());
    send(res, 201, linkView(getLink(p, r.lastInsertRowid)));
  }, { auth: true });
  route('POST', '/api/admin/links/(\\d+)/off', async (req, res, [id], p) => {
    await readJson(req);
    db.prepare('UPDATE links SET active = 0 WHERE id = ?').run(getLink(p, id).id);
    send(res, 200, { ok: true });
  }, { auth: true });

  const linkByToken = (slug, k) => (typeof k === 'string' && k.length <= 40 ? db.prepare('SELECT * FROM links WHERE token = ? AND project = ? AND active = 1').get(k, slug) : null);
  function addEvent(link, kind, aptId) {
    if (db.prepare('SELECT COUNT(*) AS n FROM link_events WHERE link_id = ?').get(link.id).n >= MAX_EVENTS) return;
    db.prepare('INSERT INTO link_events (link_id, kind, apartment_id, at) VALUES (?, ?, ?, ?)').run(link.id, kind, aptId, Date.now());
  }
  // публичное: что посмотрел покупатель по своей ссылке. Имя и телефон наружу не отдаём.
  route('POST', '/api/projects/([a-z0-9-]+)/track', async (req, res, [slug]) => {
    if (limited('track:' + ipOf(req), 300, 10 * 60_000)) throw bad('Слишком много запросов', 429);
    const b = await readJson(req);
    const link = linkByToken(slug, b.k);
    if (!link) throw bad('Ссылка не действует', 404);
    if (b.kind === 'open') { addEvent(link, 'open', null); return send(res, 200, { manager: link.manager }); }
    const apt = db.prepare('SELECT id FROM apartments WHERE project = ? AND id = ?').get(slug, text(b.apartment, 40));
    if (!apt) throw bad('Квартира не найдена');
    if (b.kind === 'view' || b.kind === 'plan') addEvent(link, b.kind, apt.id);
    else if (b.kind === 'time') {
      const sec = Math.round(Number(b.seconds));
      if (!Number.isFinite(sec) || sec < 1) throw bad('Неверное время');
      db.prepare(`UPDATE link_events SET seconds = MIN(seconds + ?, 1800) WHERE id =
        (SELECT id FROM link_events WHERE link_id = ? AND kind = 'view' AND apartment_id = ? ORDER BY id DESC LIMIT 1)`).run(Math.min(sec, 1800), link.id, apt.id);
    } else throw bad('Неизвестное событие');
    send(res, 200, { ok: true });
  });

  return {
    login: (slug, login, password) => { const u = userByLogin(slug, login); return u && checkPassword(password, u.hash) ? u : null; },
    userOf: (id) => db.prepare('SELECT id, name, role FROM users WHERE id = ? AND active = 1').get(id),
    findByName: (slug, name) => db.prepare('SELECT id FROM users WHERE project = ? AND name = ? AND active = 1').get(slug, name)?.id ?? null,
    names: (slug) => db.prepare('SELECT name FROM users WHERE project = ? AND active = 1 ORDER BY name').all(slug).map((u) => u.name),
    linkByToken, addEvent,
    changeOwn: (id, current, next) => {
      const u = db.prepare('SELECT * FROM users WHERE id = ?').get(id);
      if (!checkPassword(String(current || ''), u.hash)) throw bad('Текущий пароль неверный');
      db.prepare('UPDATE users SET hash = ? WHERE id = ?').run(hashPassword(newPassword(next)), id);
    },
  };
}

// ---------- напоминания: одно сообщение в день, с 9:00 по Ташкенту ----------
export function setupReminders({ db, route, send, readJson, digest, tg, esc, publicUrl }) {
  addColumn(db, 'projects', 'remind', 'INTEGER NOT NULL DEFAULT 1');
  addColumn(db, 'projects', 'remind_day', 'TEXT');
  const now = () => new Date(Date.now() + TZ).toISOString(); // «настенное» время Ташкента
  const ru = (d) => d.split('-').reverse().join('.');

  function message(p) {
    const cfg = JSON.parse(p.config), money = (v) => (cfg.currency || '$') + Math.round(v).toLocaleString('ru-RU');
    const g = digest(p.slug);
    const block = (title, list, line) => (list.length
      ? [`<b>${title}</b>`, ...list.slice(0, 10).map((d) => '• ' + line(d)), ...(list.length > 10 ? [`и ещё ${list.length - 10}`] : []), ''] : []);
    const who = (d) => `${esc(d.apartment_id)}, ${esc(d.buyer.slice(0, 60))} (${esc(d.manager.slice(0, 40))})`;
    const body = [
      ...block('Срок брони вышел', g.expired, (d) => `${who(d)}: был до ${ru(d.reserved_until)}`),
      ...block('Бронь скоро закончится', g.ending, (d) => `${who(d)}: до ${ru(d.reserved_until)}`),
      ...block('Платёж просрочен', g.overdue, (d) => `${who(d)}: ${money(d.overdue)}`),
      ...block('Скоро платёж', g.upcoming, (d) => `${who(d)}: ${money(d.next.amount)} до ${ru(d.next.due)}`),
    ];
    if (!body.length) return null;
    return [`⏰ <b>${esc(p.name)}: на сегодня</b>`, '', ...body, `<a href="${esc(publicUrl)}/admin/?p=${p.slug}">Открыть продажи</a>`].join('\n');
  }

  let busy = false;
  async function tick() {
    if (busy || +now().slice(11, 13) < 9) return;
    busy = true;
    const today = now().slice(0, 10);
    try {
      for (const p of db.prepare('SELECT * FROM projects WHERE remind = 1 AND tg_chat_id IS NOT NULL AND (remind_day IS NULL OR remind_day != ?)').all(today)) {
        try {
          const msg = message(p);
          if (msg) await tg('sendMessage', { chat_id: p.tg_chat_id, text: msg, parse_mode: 'HTML', disable_web_page_preview: true });
          db.prepare('UPDATE projects SET remind_day = ? WHERE slug = ?').run(today, p.slug); // отмечаем только после успеха
        } catch (e) { console.error('Напоминание не отправлено —', e.message); }
      }
    } finally { busy = false; }
  }
  setTimeout(tick, 5000).unref();
  setInterval(tick, 10 * 60_000).unref();

  const state = (p) => ({ enabled: !!p.remind, text: message(p)?.replace(/<a .*<\/a>/, '').replace(/<\/?b>/g, '').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&amp;/g, '&').trim() || null });
  route('GET', '/api/admin/reminders', (req, res, _, p) => send(res, 200, state(p)), { auth: true, director: true });
  route('POST', '/api/admin/reminders', async (req, res, _, p) => {
    const b = await readJson(req);
    db.prepare('UPDATE projects SET remind = ? WHERE slug = ?').run(b.enabled ? 1 : 0, p.slug);
    send(res, 200, state({ ...p, remind: b.enabled ? 1 : 0 }));
  }, { auth: true, director: true });
  return { tick };
}
