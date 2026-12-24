// Таблицы, аналитика, отделка, фото: node --test tests/catalog.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import zlib from 'node:zlib';
import { spawn } from 'node:child_process';
import { readApartments, readCsv, toNumber } from '../web/shared/table.mjs';
import { buildProject } from '../tools/novyj-zhk.mjs';
import { generateApartments } from '../web/shared/apartments.mjs';

function zip(files) {
  const parts = [], dir = []; let at = 0;
  for (const [name, body] of Object.entries(files)) {
    const n = Buffer.from(name), raw = zlib.deflateRawSync(Buffer.from(body)), h = Buffer.alloc(30), c = Buffer.alloc(46);
    h.writeUInt32LE(0x04034b50, 0); h.writeUInt16LE(8, 8); h.writeUInt32LE(raw.length, 18); h.writeUInt16LE(n.length, 26);
    c.writeUInt32LE(0x02014b50, 0); c.writeUInt16LE(8, 10); c.writeUInt32LE(raw.length, 20); c.writeUInt16LE(n.length, 28); c.writeUInt32LE(at, 42);
    parts.push(h, n, raw); dir.push(c, n); at += 30 + n.length + raw.length;
  }
  const d = Buffer.concat(dir), e = Buffer.alloc(22); e.writeUInt32LE(0x06054b50, 0); e.writeUInt16LE(dir.length / 2, 10); e.writeUInt32LE(d.length, 12); e.writeUInt32LE(at, 16);
  return Buffer.concat([...parts, d, e]);
}
const xlsx = zip({
  'xl/workbook.xml': '<workbook><sheets><sheet name="A" sheetId="1" r:id="rId7"/></sheets></workbook>',
  'xl/_rels/workbook.xml.rels': '<Relationships><Relationship Id="rId7" Type="x" Target="worksheets/list.xml"/></Relationships>',
  'xl/sharedStrings.xml': '<sst><si><t>Блок</t></si><si><t>Этаж</t></si><si><r><t>Ном</t></r><r><t>ер</t></r></si><si><t>Комнат</t></si><si><t>Площадь, м²</t></si><si><t>Цена</t></si><si><t>Статус</t></si><si><t>Блок A</t></si><si><t>Продана</t></si></sst>',
  'xl/worksheets/list.xml': `<sheetData><row r="1"><c r="A1" t="inlineStr"><is><t>Прайс &amp; цены</t></is></c></row><row r="3">${'ABCDEFG'.split('').map((c, i) => `<c r="${c}3" t="s"><v>${i}</v></c>`).join('')}</row>
   <row r="4"><c r="A4" t="s"><v>7</v></c><c r="B4"><v>1</v></c><c r="C4"><v>1</v></c><c r="D4"><v>2</v></c><c r="E4"><v>64.5</v></c><c r="F4"><v>70000</v></c><c r="G4" t="s"><v>8</v></c></row>
   <row r="5"><c r="A5" t="s"><v>7</v></c><c r="B5"><v>2</v></c><c r="C5"><v>2</v></c><c r="D5"><v>1</v></c><c r="E5"><v>40</v></c><c r="F5"><v>41000</v></c><c r="G5" s="2"/></row></sheetData>`,
});

test('таблицы: xlsx, csv, числа', async () => {
  const r = await readApartments(xlsx, 'a.xlsx');
  assert.deepEqual(r.map((x) => [x.id, x.line, x.rooms, x.area, x.price, x.status]), [['A-1-1', 4, 2, 64.5, 70000, 'sold'], ['A-2-2', 5, 1, 40, 41000, undefined]]);
  assert.deepEqual([toNumber('$44 100'), toNumber('64,5'), toNumber('1,234,567'), toNumber('1,234.5')], [44100, 64.5, 1234567, 1234.5]);
  assert.ok(Number.isNaN(toNumber('много')));
  assert.deepEqual(readCsv('a;b\r\n"x;""1""";2'), [['a', 'b'], ['x;"1"', '2']]);
  const c = await readApartments(Buffer.from('Квартира;Цена\nA-1-1;много\n'), 'a.csv');
  assert.equal(c[0].price, -1);
  await assert.rejects(readApartments(Buffer.from('foo;bar\n1;2'), 'a.csv'), /заголовки/);
});

test('новый ЖК из таблицы: нет лишних квартир', async () => {
  const p = buildProject(await readApartments(xlsx, 'a.xlsx'), 'Тест', 'Ташкент');
  const a = generateApartments(p);
  assert.deepEqual(a.map((x) => [x.id, x.area, x.price, x.status]), [['A-1-1', 64.5, 70000, 'sold'], ['A-2-2', 40, 41000, 'free']]);
  assert.throws(() => buildProject([{ line: 2, tower: 'A', floor: 1, num: 1, rooms: 1, area: 40, price: -1 }], 'x', 'y'), /строка 2/);
});

test('сервер: отделка, аналитика, фото, импорт', async (t) => {
  const ROOT = path.resolve(import.meta.dirname, '..'), PORT = 5196, U = `http://127.0.0.1:${PORT}`, DATA = fs.mkdtempSync(path.join(os.tmpdir(), 'kalit-'));
  const srv = spawn(process.execPath, ['server/server.mjs'], { cwd: ROOT, env: { ...process.env, PORT, HOST: '127.0.0.1', KALIT_DATA: DATA, PUBLIC_URL: U, TELEGRAM_BOT_TOKEN: '' }, stdio: 'ignore' });
  t.after(async () => { srv.kill(); await new Promise((r) => srv.once('exit', r)); fs.rmSync(DATA, { recursive: true, force: true }); });
  for (let i = 0; i < 50; i++) { try { await fetch(U + '/api/projects/demo'); break; } catch { await new Promise((r) => setTimeout(r, 100)); } }
  let cookie = '';
  const call = async (p, body, method = body ? 'POST' : 'GET') => { const r = await fetch(U + p, { method, headers: { cookie, ...(body ? { 'Content-Type': 'application/json' } : {}) }, body: body && JSON.stringify(body) }); const c = r.headers.get('set-cookie'); if (c) cookie = c.split(';')[0]; return { s: r.status, j: await r.json().catch(() => null) }; };
  const A = '/api/admin', S = '/api/projects/demo';
  await call(A + '/login', { project: 'demo', password: fs.readFileSync(path.join(DATA, 'credentials.txt'), 'utf8').split('demo: ')[1].split('\n')[0].trim() });
  const [a, b, c] = (await call(A + '/apartments')).j.filter((x) => x.status === 'free');
  // отделка входит в цену, при отмене сделки квартира возвращается к своей цене
  const f = (await call(A + '/finishes', { name: 'Белая', per_m2: 100 })).j[0];
  const deal = (await call(A + '/deals', { apartment: a.id, buyer: 'Тест', phone: '+998900000000', manager: 'Тест', stage: 'sold', price: a.price + a.area * 100, finish: f.id })).j;
  assert.equal(deal.finish, 'Белая'); assert.equal(deal.list_price, a.price + a.area * 100);
  await call(`${A}/deals/${deal.id}/cancel`, { reason: 'тест' });
  assert.equal((await call(S)).j.apartments.find((x) => x.id === a.id).price, a.price);
  assert.equal((await call(A + '/deals', { apartment: a.id, buyer: 'Тест', phone: '+998900000000', manager: 'Тест', stage: 'sold', price: 5, finish: 999 })).s, 400);
  // воронка считает посетителей, а не нажатия
  const s = 'abcdefghijklmnop1234', d = new Date(Date.now() + 5 * 3600e3).toISOString().slice(0, 10);
  await call(S + '/stat', { s, kind: 'open' }); await call(S + '/stat', { s, kind: 'open' });
  await call(S + '/stat', { s, kind: 'view', apartment: b.id }); await call(S + '/stat', { s, kind: 'view', apartment: b.id });
  await call(S + '/stat', { s: 'zzzzzzzzzzzzzzzzzz', kind: 'open' });
  assert.equal((await call(S + '/leads', { s, apartment: b.id, finish: f.id, name: 'Гость', phone: '+998900000000' })).s, 201);
  const an = (await call(`${A}/analytics?from=${d}&to=${d}`)).j;
  assert.deepEqual([an.opened, an.viewed, an.planned, an.lead], [2, 1, 0, 1]); assert.equal(an.apartments[0].viewed, 2);
  assert.equal((await call(A + '/leads')).j[0].price, b.price + b.area * 100);
  // фото: только настоящие картинки, без выхода из папки
  const up = (body, type) => fetch(`${U}${A}/progress?month=2026-12&caption=Фасад`, { method: 'POST', headers: { cookie, 'Content-Type': type }, body });
  assert.equal((await up('<script>', 'image/jpeg')).status, 400);
  assert.equal((await up('x', 'text/plain')).status, 415);
  const ph = (await (await up(Buffer.from([0xff, 0xd8, 0xff, 0xe0, 1, 2]), 'image/jpeg')).json())[0];
  assert.equal((await fetch(U + ph.url)).headers.get('content-type'), 'image/jpeg');
  assert.equal((await fetch(U + '/media/demo/..%2f..%2fapp.db')).status, 404);
  assert.equal((await call(`${A}/progress/${ph.id}`, null, 'DELETE')).j.length, 0);
  assert.equal((await fetch(U + ph.url)).status, 404);
  // импорт: проверка ничего не пишет, ошибки не мешают остальным строкам
  const rows = [{ line: 2, id: b.id, price: 50000 }, { line: 3, id: 'Z-9-9', price: 1 }, { line: 4, id: c.id, price: -1 }, { line: 5, id: a.id }];
  const dry = (await call(A + '/import', { rows, dry: true })).j;
  assert.deepEqual([dry.changed, dry.same, dry.skipped], [1, 1, 2]);
  const price = async () => (await call(S)).j.apartments.find((x) => x.id === b.id).price;
  assert.equal(await price(), b.price);
  await call(A + '/import', { rows }); assert.equal(await price(), 50000);
});
