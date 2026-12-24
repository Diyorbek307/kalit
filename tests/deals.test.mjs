// Проверка продаж на пустой временной базе: node --test tests/deals.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { schedule, addMonths } from '../server/deals.mjs';

const ROOT = path.resolve(import.meta.dirname, '..');
const PORT = 5199, URL_ = `http://127.0.0.1:${PORT}`;
const DATA = fs.mkdtempSync(path.join(os.tmpdir(), 'kalit-'));
const srv = spawn(process.execPath, ['server/server.mjs'], { cwd: ROOT, env: { ...process.env, PORT, HOST: '127.0.0.1', KALIT_DATA: DATA, PUBLIC_URL: URL_, TELEGRAM_BOT_TOKEN: '' }, stdio: 'ignore' });
let cookie = '';
const call = async (p, body, method = body ? 'POST' : 'GET') => {
  const r = await fetch(URL_ + p, { method, headers: { cookie, ...(body ? { 'Content-Type': 'application/json' } : {}) }, body: body && JSON.stringify(body) });
  const t = await r.text(); let j; try { j = JSON.parse(t); } catch { j = t; }
  return { s: r.status, j, h: r.headers };
};
const day = (n = 0) => new Date(Date.now() + 5 * 3600e3 + n * 86400e3).toISOString().slice(0, 10);
test.after(async () => { srv.kill(); await new Promise((r) => srv.once('exit', r)); fs.rmSync(DATA, { recursive: true, force: true }); });

test('график: сумма сходится, конец месяца не ломается', () => {
  assert.equal(addMonths('2027-01-31', 1), '2027-02-28');
  const s = schedule(100000, 30001, 12, '2026-12-31');
  assert.equal(s.length, 13);
  assert.equal(s.reduce((a, r) => a + r.amount, 0), 100000);
  assert.deepEqual(schedule(500, 0, 0, '2026-01-01'), [{ due: '2026-01-01', amount: 500 }]);
});

test('сделки, платежи, отчёт', async () => {
  for (let i = 0; i < 50; i++) { try { await fetch(URL_ + '/api/projects/demo'); break; } catch { await new Promise((r) => setTimeout(r, 100)); } }
  assert.equal((await call('/api/admin/deals')).s, 401);
  assert.equal((await call('/api/admin/report?from=2026-01-01&to=2026-12-31')).s, 401);
  const password = fs.readFileSync(path.join(DATA, 'credentials.txt'), 'utf8').split('demo: ')[1].split('\n')[0].trim();
  const l = await call('/api/admin/login', { project: 'demo', password });
  assert.equal(l.s, 200); cookie = l.h.get('set-cookie').split(';')[0];
  const free = (await call('/api/admin/apartments')).j.filter((a) => a.status === 'free');
  const [a, b] = free;
  const base = { apartment: a.id, buyer: '=Тест', phone: '+998 90 000 00 00', manager: 'Менеджер', price: a.price - 1000, stage: 'reserved', reserved_until: day(3), months: 10, down: 1000 };
  assert.equal((await call('/api/admin/deals', { ...base, price: 0 })).s, 400);
  assert.equal((await call('/api/admin/deals', { ...base, reserved_until: day(-1) })).s, 400);
  assert.equal((await call('/api/admin/deals', { ...base, down: a.price * 2 })).s, 400);
  // два менеджера одновременно: проходит только один
  const both = await Promise.all([call('/api/admin/deals', base), call('/api/admin/deals', base)]);
  assert.deepEqual(both.map((x) => x.s).sort(), [201, 409]);
  const d = both.find((x) => x.s === 201).j, P = `/api/admin/deals/${d.id}`;
  const site = async () => (await call('/api/projects/demo')).j.apartments.find((x) => x.id === a.id);
  assert.equal((await site()).status, 'reserved');
  assert.equal((await call(`/api/admin/apartments/${a.id}`, { status: 'free' }, 'PATCH')).s, 409);
  assert.equal((await call(P + '/payments', { amount: d.price + 1, day: day() })).s, 400);
  assert.equal((await call(P + '/payments', { amount: 100, day: day(1) })).s, 400);
  const pay = (await call(P + '/payments', { amount: 500, day: day() })).j;
  assert.equal(pay.paid, 500);
  assert.equal((await call(`${P}/payments/${pay.payments[0].id}/void`, {})).j.paid, 0);
  await call(P + '/payments', { amount: 700, day: day() });
  assert.equal((await call(P + '/sell', {})).j.stage, 'sold');
  assert.equal((await call(P + '/sell', {})).s, 409);
  const rep = (await call(`/api/admin/report?from=${day()}&to=${day()}`)).j;
  assert.equal(rep.count, 1); assert.equal(rep.sum, d.price); assert.equal(rep.discount, 1000);
  assert.equal(rep.received, 700); assert.equal(rep.debt, d.price - 700); assert.equal(rep.overdue, 0);
  const csv = (await call(`/api/admin/report.csv?from=${day()}&to=${day()}`)).j;
  assert.match(csv, /"'=Тест"/);
  assert.equal((await call('/api/admin/report?from=2026-02-31&to=2026-03-01')).s, 400);
  assert.equal((await call(P + '/cancel', { reason: 'Передумал' })).j.stage, 'cancelled');
  assert.deepEqual([(await site()).status, (await site()).price], ['free', a.price]);
  const after = (await call(`/api/admin/report?from=${day()}&to=${day()}`)).j;
  assert.equal(after.count, 0); assert.equal(after.refund, 700); assert.equal(after.received, 0);
  assert.equal((await call('/api/admin/deals', { ...base, apartment: a.id })).s, 201); // квартиру можно продать снова
  assert.equal((await call(`/api/admin/apartments/${b.id}`, { status: 'reserved' }, 'PATCH')).s, 200);
});
