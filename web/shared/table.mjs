// Чтение таблиц .xlsx и .csv без библиотек. Работает и в браузере, и в Node.js.
const dec = new TextDecoder();
const MAX = 60 * 1024 * 1024; // защита от «zip-бомбы»

async function inflate(bytes) {
  const rd = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('deflate-raw')).getReader();
  const out = []; let n = 0;
  for (;;) { const { done, value } = await rd.read(); if (done) break; n += value.length; if (n > MAX) throw new Error('Файл слишком большой'); out.push(value); }
  const all = new Uint8Array(n); let p = 0; for (const c of out) { all.set(c, p); p += c.length; }
  return all;
}
async function unzip(buf) {
  const v = new DataView(buf.buffer, buf.byteOffset, buf.byteLength), files = new Map();
  let e = buf.length - 22; while (e >= 0 && v.getUint32(e, true) !== 0x06054b50) e--;
  if (e < 0) throw new Error('Это не файл Excel (.xlsx)');
  let p = v.getUint32(e + 16, true);
  for (let i = v.getUint16(e + 10, true); i > 0; i--) {
    const method = v.getUint16(p + 10, true), size = v.getUint32(p + 20, true), nl = v.getUint16(p + 28, true), at = v.getUint32(p + 42, true);
    const name = dec.decode(buf.subarray(p + 46, p + 46 + nl));
    files.set(name, async () => {
      const s = at + 30 + v.getUint16(at + 26, true) + v.getUint16(at + 28, true), raw = buf.subarray(s, s + size);
      return dec.decode(method === 8 ? await inflate(raw) : raw);
    });
    p += 46 + nl + v.getUint16(p + 30, true) + v.getUint16(p + 32, true);
  }
  return files;
}
const unxml = (s) => s.replace(/&(?:#(\d+)|#x([\da-f]+)|(lt|gt|quot|apos|amp));/gi, (_, d, h, n) => (n ? { lt: '<', gt: '>', quot: '"', apos: "'", amp: '&' }[n] : String.fromCodePoint(d ? +d : parseInt(h, 16))));
const texts = (xml) => [...xml.replace(/<rPh[\s\S]*?<\/rPh>/g, '').matchAll(/<t(?:\s[^>]*)?>([\s\S]*?)<\/t>/g)].map((m) => unxml(m[1])).join('');

async function readXlsx(buf) {
  const z = await unzip(buf);
  const strings = z.has('xl/sharedStrings.xml') ? [...(await z.get('xl/sharedStrings.xml')()).matchAll(/<si>([\s\S]*?)<\/si>/g)].map((m) => texts(m[1])) : [];
  // первый лист книги (файлы внутри могут идти в другом порядке)
  let name = 'xl/worksheets/sheet1.xml';
  const wb = await z.get('xl/workbook.xml')?.(), rels = await z.get('xl/_rels/workbook.xml.rels')?.();
  const rid = wb?.match(/<sheet\s[^>]*r:id="([^"]+)"/)?.[1], rel = rid && rels?.match(new RegExp(`<Relationship\\s[^>]*Id="${rid}"[^>]*>`))?.[0].match(/Target="([^"]+)"/)?.[1];
  if (rel) name = rel.startsWith('/') ? rel.slice(1) : 'xl/' + rel;
  if (!z.has(name)) throw new Error('В файле нет листа с данными');
  const rows = [];
  for (const r of (await z.get(name)()).matchAll(/<row\s([^>]*)>([\s\S]*?)<\/row>/g)) {
    const row = [];
    for (const c of r[2].matchAll(/<c\s([^>]*?)(?:\/>|>([\s\S]*?)<\/c>)/g)) {
      const ref = c[1].match(/\br="([A-Z]+)/)?.[1], type = c[1].match(/\bt="(\w+)"/)?.[1], val = c[2]?.match(/<v>([\s\S]*?)<\/v>/)?.[1];
      const col = ref ? [...ref].reduce((n, ch) => n * 26 + ch.charCodeAt(0) - 64, 0) - 1 : row.length;
      if (col > 200) continue;
      row[col] = type === 's' ? strings[+val] ?? '' : type === 'inlineStr' ? texts(c[2] || '') : unxml(val ?? '');
    }
    rows[(+r[1].match(/\br="(\d+)"/)?.[1] || rows.length + 1) - 1] = Array.from(row, (x) => x ?? '');
  }
  return Array.from(rows, (r) => r ?? []);
}
export function readCsv(text) {
  text = text.replace(/^\uFEFF/, '');
  const head = text.split('\n', 1)[0], sep = [';', '\t', ','].sort((a, b) => head.split(b).length - head.split(a).length)[0];
  const rows = [[]]; let cell = '', q = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (q) { if (c === '"') { if (text[i + 1] === '"') { cell += '"'; i++; } else q = false; } else cell += c; }
    else if (c === '"') q = true;
    else if (c === sep) { rows.at(-1).push(cell); cell = ''; }
    else if (c === '\n') { rows.at(-1).push(cell.replace(/\r$/, '')); cell = ''; rows.push([]); }
    else cell += c;
  }
  rows.at(-1).push(cell.replace(/\r$/, ''));
  return rows;
}

export function toNumber(v) {
  let s = String(v ?? '').replace(/[\s\u00a0\u202f'$€]|сум|uzs|usd|м²|м2/gi, '');
  if (/,\d{3}(\D|$)/.test(s) && (s.includes('.') || (s.match(/,/g) || []).length > 1)) s = s.replace(/,/g, '');
  return /^-?\d+([.,]\d+)?$/.test(s) ? +s.replace(',', '.') : NaN;
}
const COLS = {
  id: /^(id|код|квартира|xonadon)$/i, tower: /блок|корпус|секци|подъезд|blok/i, floor: /этаж|qavat|floor/i, num: /номер|^№|на этаже|raqam/i,
  rooms: /комнат|xona(?!don)|rooms/i, area: /площад|maydon|area|м²|м2/i, price: /цена|стоимост|narx|price/i, status: /статус|состояни|holat|status/i,
};
const status = (v) => { const s = String(v).trim().toLowerCase(); return !s ? undefined : /^(своб|free|bo.?sh)/.test(s) ? 'free' : /^(брон|резерв|reserv|bron)/.test(s) ? 'reserved' : /^(прод|sold|sotil)/.test(s) ? 'sold' : 'unknown'; };

// → [{ line, id, tower, floor, num, rooms, area, price, status }]; пустая ячейка = undefined («не менять»)
export async function readApartments(bytes, fileName) {
  const buf = new Uint8Array(bytes);
  let rows;
  if (/\.xls$/i.test(fileName)) throw new Error('Старый формат .xls не подходит: сохраните файл как .xlsx');
  if (buf[0] === 0x50 && buf[1] === 0x4b) rows = await readXlsx(buf);
  else { let t; try { t = new TextDecoder('utf-8', { fatal: true }).decode(buf); } catch { t = new TextDecoder('windows-1251').decode(buf); } rows = readCsv(t); }
  let col = null, start = 0;
  for (let i = 0; i < Math.min(rows.length, 15) && !col; i++) {
    const c = {};
    for (const [k, re] of Object.entries(COLS)) { const n = rows[i].findIndex((h, j) => re.test(String(h).trim()) && !Object.values(c).includes(j)); if (n >= 0) c[k] = n; }
    if ('id' in c || ('floor' in c && 'num' in c)) { col = c; start = i + 1; }
  }
  if (!col) throw new Error('Не нашёл заголовки. Нужна колонка «Квартира» или колонки «Блок», «Этаж», «Номер»');
  const out = [];
  for (let i = start; i < rows.length; i++) {
    const r = rows[i]; if (!r.some((x) => String(x).trim())) continue;
    const s = (k) => (k in col ? String(r[col[k]] ?? '').trim() : ''), n = (k) => (s(k) === '' ? undefined : toNumber(s(k)));
    const o = { line: i + 1, tower: s('tower').replace(/^(блок|корпус|секция|подъезд|blok)\s*/i, ''), floor: n('floor'), num: n('num'), rooms: n('rooms'), area: n('area'), price: n('price'), status: status(s('status')) };
    o.id = s('id') || `${o.tower || 'A'}-${o.floor}-${o.num}`;
    out.push(o);
  }
  // NaN не переживает JSON (станет null и прочитается как «не менять»), поэтому отмечаем ошибку явно
  for (const o of out) for (const k of ['rooms', 'area', 'price']) if (Number.isNaN(o[k])) o[k] = -1;
  return out;
}
