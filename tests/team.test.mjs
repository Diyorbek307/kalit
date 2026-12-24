// Сотрудники, личные ссылки, напоминания (Telegram поддельный): node --test tests/team.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import http from 'node:http';
import { spawn } from 'node:child_process';
import { DatabaseSync } from 'node:sqlite';

const ROOT = path.resolve(import.meta.dirname, '..');
const PORT = 5198, U = `http://127.0.0.1:${PORT}`;
const DATA = fs.mkdtempSync(path.join(os.tmpdir(), 'kalit-'));
const sent = [];
const fake = http.createServer(async (q, r) => { let b = ''; for await (const c of q) b += c; if (q.url.endsWith('sendMessage')) sent.push(JSON.parse(b)); r.end(JSON.stringify({ ok: true, result: { username: 'test' } })); });
await new Promise((r) => fake.listen(5197, '127.0.0.1', r));
const srv = spawn(process.execPath, ['server/server.mjs'], { cwd: ROOT, env: { ...process.env, PORT, HOST: '127.0.0.1', KALIT_DATA: DATA, PUBLIC_URL: U, TELEGRAM_BOT_TOKEN: 'test', TELEGRAM_API_BASE: 'http://127.0.0.1:5197' }, stdio: 'ignore' });
test.after(async () => { srv.kill(); fake.close(); await new Promise((r) => srv.once('exit', r)); fs.rmSync(DATA, { recursive: true, force: true }); });
const client = () => { let cookie = ''; return async (p, body, method = body ? 'POST' : 'GET') => {
  const r = await fetch(U + p, { method, headers: { cookie, ...(body ? { 'Content-Type': 'application/json' } : {}) }, body: body && JSON.stringify(body) });
  const c = r.headers.get('set-cookie'); if (c) cookie = c.split(';')[0];
  const t = await r.text(); let j; try { j = JSON.parse(t); } catch { j = t; } return { s: r.status, j };
}; };
const day = (n = 0) => new Date(Date.now() + 5 * 3600e3 + n * 86400e3).toISOString().slice(0, 10);
const A = '/api/admin';

test('роли, ссылки, напоминания', async () => {
  for (let i = 0; i < 50; i++) { try { await fetch(U + '/api/projects/demo'); break; } catch { await new Promise((r) => setTimeout(r, 100)); } }
  const boss = client(), m1 = client(), m2 = client(), guest = client();
  const password = fs.readFileSync(path.join(DATA, 'credentials.txt'), 'utf8').split('demo: ')[1].split('\n')[0].trim();
  assert.equal((await boss(A + '/login', { project: 'demo', password })).s, 200);
  assert.equal((await boss(A + '/users', { login: 'one', name: 'Первый', role: 'manager', password: 'short' })).s, 400);
  for (const [login, name] of [['one', 'Первый'], ['two', 'Второй']]) assert.equal((await boss(A + '/users', { login, name, role: 'manager', password: 'parol-' + login + '1' })).s, 201);
  assert.equal((await m1(A + '/login', { project: 'demo', login: 'one', password: 'nope-nope' })).s, 401);
  await m1(A + '/login', { project: 'demo', login: 'one', password: 'parol-one1' });
  await m2(A + '/login', { project: 'demo', login: 'two', password: 'parol-two1' });
  assert.equal((await m1(A + '/me')).j.user.role, 'manager');
  // менеджеру закрыто
  for (const p of ['/users', '/report?from=2026-01-01&to=2026-12-31', '/leads.csv', '/reminders']) assert.equal((await m1(A + p)).s, 403, p);
  const apts = (await m1(A + '/apartments')).j.filter((a) => a.status === 'free');
  assert.equal((await m1(`${A}/apartments/${apts[0].id}`, { price: 1 }, 'PATCH')).s, 403);
  // сделка записывается на того, кто вошёл, и другому менеджеру не видна
  const deal = (i, o) => ({ apartment: apts[i].id, buyer: 'Покупатель', phone: '+998 90 000 00 00', manager: 'Чужое имя', price: apts[i].price, stage: 'reserved', reserved_until: day(1), ...o });
  const d = (await m1(A + '/deals', deal(0))).j;
  assert.equal(d.manager, 'Первый');
  assert.equal((await m2(`${A}/deals/${d.id}`)).s, 404);
  assert.equal((await m2(`${A}/deals/${d.id}/cancel`, { reason: 'чужая' })).s, 404);
  assert.equal((await m2(A + '/deals')).j.length, 0);
  assert.equal((await boss(A + '/deals')).j.length, 1);
  const s = (await m1(A + '/deals', deal(1, { stage: 'sold', months: 10, down: 1000 }))).j;
  assert.equal((await m1(`${A}/deals/${s.id}/cancel`, { reason: 'хочу' })).s, 403);
  // личная ссылка
  const l = (await m1(A + '/links', { name: 'Клиент', phone: '' })).j, k = new URL(l.url).searchParams.get('k');
  const T = '/api/projects/demo/track';
  assert.deepEqual((await guest(T, { k, kind: 'open' })).j, { manager: 'Первый' });
  await guest(T, { k, kind: 'view', apartment: apts[2].id });
  await guest(T, { k, kind: 'time', apartment: apts[2].id, seconds: 40 });
  assert.equal((await guest(T, { k: 'fake', kind: 'open' })).s, 404);
  assert.equal((await guest(T, { k, kind: 'view', apartment: 'нет' })).s, 400);
  assert.equal((await guest('/api/projects/demo/leads', { k, apartment: apts[2].id, name: 'Клиент', phone: '+998900000000' })).s, 201);
  const seen = (await m1(A + '/links')).j[0];
  assert.equal(seen.visits, 1); assert.deepEqual(seen.apartments, [{ id: apts[2].id, views: 1, seconds: 40, plan: 0, lead: 1 }]);
  assert.equal((await m2(A + '/links')).j.length, 0);
  assert.equal((await m1(A + '/leads')).j[0].manager, 'Первый');
  await m1(`${A}/links/${l.id}/off`, {});
  assert.equal((await guest(T, { k, kind: 'open' })).s, 404);
  // напоминание: бронь кончается завтра, платёж просрочен
  const db = new DatabaseSync(path.join(DATA, 'app.db')); db.exec('PRAGMA busy_timeout = 3000');
  db.prepare('UPDATE deals SET sold_day = ? WHERE id = ?').run(day(-5), s.id); db.close();
  const r = (await boss(A + '/reminders')).j;
  assert.match(r.text, /Бронь скоро закончится/); assert.match(r.text, /Платёж просрочен/); assert.match(r.text, /1 000|1\u00a0000/);
  assert.equal((await boss(A + '/reminders', { enabled: false })).j.enabled, false);
  // отключённый сотрудник теряет доступ сразу
  const id = (await boss(A + '/users')).j.find((u) => u.login === 'one').id;
  await boss(`${A}/users/${id}`, { active: false }, 'PATCH');
  assert.equal((await m1(A + '/deals')).s, 401);
});

test('напоминание уходит один раз в день', async () => {
  const { setupReminders } = await import('../server/team.mjs');
  const db = new DatabaseSync(':memory:');
  db.exec("CREATE TABLE projects (slug TEXT, name TEXT, config TEXT, tg_chat_id TEXT); INSERT INTO projects VALUES ('x','ЖК <1>','{}','1')");
  let n = 0, fail = true;
  const real = Date.now; Date.now = () => Date.parse('2027-01-10T06:00:00Z'); // 11:00 в Ташкенте
  const d = { apartment_id: 'A-1', buyer: '<b>', manager: 'М', reserved_until: '2027-01-09' };
  const { tick } = setupReminders({ db, route() {}, esc: (s) => String(s).replace(/</g, '&lt;'), publicUrl: 'http://x', digest: () => ({ expired: [d], ending: [], overdue: [], upcoming: [] }),
    tg: async (_, b) => { if (fail) throw new Error('нет сети'); n++; assert.ok(b.text.includes('&lt;b>')); } });
  const err = console.error; console.error = () => {};
  await tick(); fail = false; await tick(); await tick();
  console.error = err; Date.now = real;
  assert.equal(n, 1);
});
