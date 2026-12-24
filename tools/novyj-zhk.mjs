// Новый ЖК из таблицы Excel/CSV:
//   node tools/novyj-zhk.mjs kvartiry.xlsx slug "Название ЖК" "Город"
// Колонки: Блок, Этаж, Номер (на этаже), Комнат, Площадь, Цена, Статус.
import fs from 'node:fs';
import path from 'node:path';
import { readApartments } from '../web/shared/table.mjs';

export function buildProject(rows, name, city) {
  const errors = [], by = new Map(), ids = new Set();
  for (const r of rows) {
    const tower = r.tower || 'A';
    if (!/^[A-Za-z0-9]{1,8}$/.test(tower)) { errors.push(`строка ${r.line}: блок «${tower}» — нужны латинские буквы или цифры`); continue; }
    if (![r.floor, r.num].every((n) => Number.isInteger(n) && n > 0) || r.floor > 100 || r.num > 40) { errors.push(`строка ${r.line}: проверьте этаж и номер`); continue; }
    if (!Number.isInteger(r.rooms) || r.rooms < 0 || !(r.area > 0) || !(r.price > 0) || r.status === 'unknown') { errors.push(`строка ${r.line}: проверьте комнаты, площадь, цену и статус`); continue; }
    const id = `${tower}-${r.floor}-${r.num}`;
    if (ids.has(id)) { errors.push(`строка ${r.line}: ${id} уже была`); continue; }
    ids.add(id);
    if (!by.has(tower)) by.set(tower, []);
    by.get(tower).push({ ...r, id });
  }
  if (errors.length) throw new Error(errors.slice(0, 20).join('\n'));
  const types = {}, towers = [], apartments = {}, exclude = []; let x = 0;
  for (const [id, list] of by) {
    const floors = Math.max(...list.map((a) => a.floor)), per = Math.max(...list.map((a) => a.num)), front = Math.ceil(per / 2);
    const layout = Array.from({ length: per }, (_, i) => {
      const a = list.find((r) => r.num === i + 1) || list[0], type = `${a.rooms}K${a.area}`;
      types[type] = { rooms: a.rooms, area: a.area };
      const row = i < front ? 0 : 1, k = row ? i - front : i, n = row ? per - front : front;
      return { type, x: (k - (n - 1) / 2) * 8, z: row ? -3.5 : 3.5, w: 8, d: 7 };
    });
    const w = front * 8;
    towers.push({ id, name: `Блок ${id}`, x: x + w / 2, z: 0, floors, layout });
    x += w + 22;
    for (let f = 1; f <= floors; f++) for (let n = 1; n <= per; n++) if (!ids.has(`${id}-${f}-${n}`)) exclude.push(`${id}-${f}-${n}`);
    for (const a of list) apartments[a.id] = { rooms: a.rooms, area: a.area, price: Math.round(a.price), status: a.status || 'free' };
  }
  const mid = (x - 22) / 2; for (const t of towers) t.x -= mid;
  return { name, city, currency: '$', pricePerM2: 1000, floorHeight: 3, model: null, leadEndpoint: null, mortgage: { downPayment: 30, years: 15, rate: 18 }, types, towers, exclude, apartments };
}

if (process.argv[1] && path.resolve(process.argv[1]) === import.meta.filename) {
  const [file, slug, name, city = 'Ташкент'] = process.argv.slice(2);
  if (!file || !/^[a-z0-9-]+$/.test(slug || '') || !name) { console.error('node tools/novyj-zhk.mjs файл.xlsx slug "Название" "Город"'); process.exit(1); }
  const dir = path.resolve(import.meta.dirname, '..', 'projects', slug);
  if (fs.existsSync(dir)) { console.error(`Папка projects/${slug} уже есть`); process.exit(1); }
  try {
    const p = buildProject(await readApartments(fs.readFileSync(file), file), name, city);
    fs.mkdirSync(dir); fs.writeFileSync(path.join(dir, 'project.json'), JSON.stringify(p, null, 2));
    console.log(`Готово: ${Object.keys(p.apartments).length} квартир, блоков ${p.towers.length}. Перезапустите сервер: сайт /?p=${slug}, пароль в data/credentials.txt`);
  } catch (e) { console.error(e.message); process.exit(1); }
}
