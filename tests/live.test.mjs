// Живой Blender: очередь, ступени, отмена, ключ. node --test tests/live.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import http from 'node:http';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { setupLive } from '../server/live.mjs';

test('живой Blender', async (t) => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'live-')), routes = [];
  const send = (res, code, b, h = {}) => { res.writeHead(code, { 'Content-Type': 'application/json', ...h }); res.end(JSON.stringify(b)); };
  const readJson = async (req) => { let s = ''; for await (const c of req) s += c; return JSON.parse(s); };
  setupLive({ route: (m, p, h) => routes.push([m, new RegExp('^' + p + '$'), h]), send, readJson, limited: () => false, ipOf: () => 'x', dataDir: dir, pollMs: 150, rooms: ['liv', 'kit'], holdMs: 250, freshMs: 400 });
  const srv = http.createServer((q, s) => { const u = q.url.split('?')[0]; for (const [m, re, h] of routes) { const x = m === q.method && re.exec(u); if (x) return h(q, s, x.slice(1)); } send(s, 404, {}); }).listen(0, '127.0.0.1');
  await new Promise((r) => srv.once('listening', r)); t.after(() => { srv.closeAllConnections(); srv.close(); fs.rmSync(dir, { recursive: true }); });
  const B = `http://127.0.0.1:${srv.address().port}/api/live`, key = { 'X-Live-Key': fs.readFileSync(path.join(dir, 'live-key.txt'), 'utf8') };
  const cam = { room: 'liv', client: 'visitor-1', x: 1, y: 1.6, z: 2, yaw: 0, pitch: 0, fov: 66, w: 800, h: 450 };
  const ask = (o = {}) => fetch(B + '/shot', { method: 'POST', body: JSON.stringify({ ...cam, ...o }) });
  const next = () => fetch(B + '/next?room=liv', { headers: key });
  const done = (id, i, last, body) => fetch(`${B}/done?id=${id}&stage=${i}&last=${last}`, { method: 'POST', headers: key, body });

  assert.equal((await ask()).status, 503);                                   // Blender не запущен
  assert.equal((await fetch(B + '/next?room=liv')).status, 403);             // без ключа нельзя
  assert.equal((await next()).status, 204);
  assert.equal((await ask({ w: 1920, h: 1920 })).status, 400);
  assert.equal((await ask({ x: null })).status, 400);

  const wait = next(), a = await (await ask()).json(), j = await (await wait).json();
  assert.equal(j.id, a.id); assert.equal(j.z, 2);
  const s0 = fetch(`${B}/shot/${a.id}/0`); assert.equal((await done(a.id, 0, 0, 'черновик')).status, 200);
  const r0 = await s0; assert.equal(await r0.text(), 'черновик'); assert.equal(r0.headers.get('x-last'), '0');
  const s1 = fetch(`${B}/shot/${a.id}/1`), b = await (await ask({ x: 3 })).json();  // тот же посетитель пошёл дальше
  assert.equal((await s1).status, 410); assert.equal((await done(a.id, 1, 1, 'поздно')).status, 205);
  const c = await (await ask({ client: 'visitor-2' })).json(); assert.equal(c.ahead, 1);
  assert.equal((await (await next()).json()).id, b.id); assert.equal((await (await next()).json()).id, c.id);   // по очереди
  await done(c.id, 0, 1, 'готово'); const r = await fetch(`${B}/shot/${c.id}/0`); assert.equal(r.headers.get('x-last'), '1');
  await fetch(`${B}/cancel/${b.id}`, { method: 'POST' }); assert.equal((await fetch(`${B}/shot/${b.id}/0`)).status, 410);

  // комнаты: Blender держит ту, где люди
  const st = async (room, client = 'visitor-9') => (await (await fetch(`${B}/status?room=${room}&client=${client}`)).json()).state;
  const want = () => fetch(B + '/want', { headers: key }), pause = (ms) => new Promise((x) => setTimeout(x, ms));
  await pause(420);                                                          // прежние посетители ушли
  const n1 = next(); assert.equal(await st('liv'), 'ready'); await n1;
  const n2 = next(); await pause(20); await st('kit'); assert.equal((await n2).status, 205);   // человек перешёл на кухню
  const w = await want(); assert.equal((await w.json()).room, 'kit'); assert.equal(await st('kit'), 'loading');
  assert.equal((await ask({ room: 'kit', client: 'visitor-9' })).status, 503);
  const k = fetch(B + '/next?room=kit', { headers: key }); await pause(20); assert.equal(await st('kit'), 'ready');
  assert.equal(await st('liv', 'visitor-8'), 'busy'); assert.equal(await st('nope'), 'off'); assert.equal((await k).status, 204);   // двое в разных: сначала держим
  await pause(200); await st('kit'); await st('liv', 'visitor-8');
  assert.equal((await fetch(B + '/next?room=kit', { headers: key })).status, 205);                // потом уступаем
  assert.equal((await (await want()).json()).room, 'liv');
  assert.equal((await fetch(B + '/want')).status, 403);
});
