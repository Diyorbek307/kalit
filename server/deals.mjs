// Продажи: сделки (бронь → продажа / отмена), платежи, график рассрочки, отчёты.
// Правило: пока у квартиры есть действующая сделка, её статус и цену меняет только сделка.
import { addColumn } from './team.mjs';

const DAY = 86400_000;
const TZ = 5 * 3600_000; // Узбекистан, UTC+5, без летнего времени

const bad = (msg, code = 400) => Object.assign(new Error(msg), { code });
const isDay = (s) => /^\d{4}-\d{2}-\d{2}$/.test(s) && !Number.isNaN(Date.parse(s + 'T00:00:00Z')) && new Date(s + 'T00:00:00Z').toISOString().startsWith(s);
const dayStart = (s) => Date.parse(s + 'T00:00:00Z') - TZ;
const dayOf = (ms) => new Date(ms + TZ).toISOString().slice(0, 10);

function parseDay(v, name) {
  if (!isDay(String(v ?? ''))) throw bad(`Проверьте дату: ${name}`);
  return String(v);
}
function parseMoney(v, name, min = 1) {
  const n = Math.round(Number(v));
  if (v === '' || v === null || v === undefined || !Number.isFinite(n) || n < min || n > 1e10) throw bad(`Проверьте сумму: ${name}`);
  return n;
}
const text = (v, max) => String(v ?? '').trim().slice(0, max);

// Дата через n месяцев; 31 января + 1 месяц = последний день февраля
export function addMonths(day, n) {
  const [y, m, d] = day.split('-').map(Number);
  const last = new Date(Date.UTC(y, m - 1 + n + 1, 0)).getUTCDate();
  return new Date(Date.UTC(y, m - 1 + n, Math.min(d, last))).toISOString().slice(0, 10);
}

// График: первый взнос в день договора, остаток равными частями; копейки округления в последнем платеже.
export function schedule(price, down, months, start) {
  if (!months) return [{ due: start, amount: price }];
  const rest = price - down;
  const part = Math.floor(rest / months);
  const rows = down ? [{ due: start, amount: down }] : [];
  for (let i = 1; i <= months; i++) rows.push({ due: addMonths(start, i), amount: i === months ? rest - part * (months - 1) : part });
  return rows;
}

export function setupDeals({ db, route, send, readJson, team, catalog }) {
  db.exec(`
    CREATE TABLE IF NOT EXISTS deals (
      id INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL, apartment_id TEXT NOT NULL, lead_id INTEGER,
      rooms INTEGER NOT NULL, area REAL NOT NULL, buyer TEXT NOT NULL, phone TEXT NOT NULL, manager TEXT NOT NULL,
      list_price INTEGER NOT NULL, price INTEGER NOT NULL, stage TEXT NOT NULL, reserved_until TEXT,
      down INTEGER NOT NULL DEFAULT 0, months INTEGER NOT NULL DEFAULT 0, note TEXT,
      created_at INTEGER NOT NULL, sold_day TEXT, cancelled_day TEXT
    );
    CREATE UNIQUE INDEX IF NOT EXISTS deals_one_active ON deals (project, apartment_id) WHERE stage != 'cancelled';
    CREATE TABLE IF NOT EXISTS payments (
      id INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL, deal_id INTEGER NOT NULL, amount INTEGER NOT NULL,
      day TEXT NOT NULL, note TEXT, voided INTEGER NOT NULL DEFAULT 0, created_at INTEGER NOT NULL
    );
    CREATE INDEX IF NOT EXISTS payments_deal ON payments (deal_id);
    CREATE TABLE IF NOT EXISTS deal_log (id INTEGER PRIMARY KEY AUTOINCREMENT, deal_id INTEGER NOT NULL, at INTEGER NOT NULL, text TEXT NOT NULL);
  `);

  addColumn(db, 'deals', 'user_id', 'INTEGER');
  addColumn(db, 'deals', 'finish', 'TEXT');
  addColumn(db, 'deals', 'finish_price', 'INTEGER NOT NULL DEFAULT 0'); // входит в list_price и в цену сделки

  const isManager = (p) => p.user?.role === 'manager'; // менеджер видит только свои сделки
  const today = () => dayOf(Date.now());
  const log = (id, t) => db.prepare('INSERT INTO deal_log (deal_id, at, text) VALUES (?, ?, ?)').run(id, Date.now(), t);
  const getApt = (slug, id) => db.prepare('SELECT * FROM apartments WHERE project = ? AND id = ?').get(slug, id);
  const setApt = (slug, id, status, price) =>
    db.prepare('UPDATE apartments SET status = ?, price = ?, updated_at = ? WHERE project = ? AND id = ?').run(status, price, Date.now(), slug, id);
  const activeDeal = (slug, aptId) =>
    db.prepare("SELECT * FROM deals WHERE project = ? AND apartment_id = ? AND stage != 'cancelled'").get(slug, aptId);
  const getDeal = (p, id) => {
    const d = db.prepare('SELECT * FROM deals WHERE project = ? AND id = ?').get(p.slug, Number(id));
    if (!d || (isManager(p) && d.user_id !== p.user.id)) throw bad('Сделка не найдена', 404);
    return d;
  };
  const paidOf = (id) => db.prepare('SELECT COALESCE(SUM(amount), 0) AS n FROM payments WHERE deal_id = ? AND voided = 0').get(id).n;
  function tx(fn) {
    db.exec('BEGIN IMMEDIATE');
    try { const r = fn(); db.exec('COMMIT'); return r; }
    catch (e) { db.exec('ROLLBACK'); throw e; }
  }

  function view(d) {
    const paid = paidOf(d.id);
    const now = today();
    let overdue = 0;
    if (d.stage === 'sold') {
      const due = schedule(d.price, d.down, d.months, d.sold_day).filter((r) => r.due < now).reduce((s, r) => s + r.amount, 0);
      overdue = Math.max(0, due - paid);
    }
    return { ...d, paid, left: d.stage === 'cancelled' ? 0 : d.price - paid, overdue, expired: d.stage === 'reserved' && d.reserved_until < now };
  }
  function full(d) {
    const v = view(d);
    let pool = v.paid;
    const plan = d.stage === 'cancelled' ? [] : schedule(d.price, d.down, d.months, d.sold_day || dayOf(d.created_at)).map((r) => {
      const covered = Math.min(pool, r.amount); pool -= covered;
      return { ...r, paid: covered };
    });
    return {
      ...v, plan,
      payments: db.prepare('SELECT id, amount, day, note, voided FROM payments WHERE deal_id = ? ORDER BY day, id').all(d.id),
      log: db.prepare('SELECT at, text FROM deal_log WHERE deal_id = ? ORDER BY id DESC').all(d.id),
    };
  }
  function terms(b, price) {
    const months = Number(b.months || 0);
    if (!Number.isInteger(months) || months < 0 || months > 360) throw bad('Срок рассрочки: от 0 до 360 месяцев');
    const down = months ? parseMoney(b.down || 0, 'первый взнос', 0) : 0;
    if (months && down >= price) throw bad('Первый взнос должен быть меньше цены');
    if (months && price - down < months) throw bad('Слишком длинный срок для такой суммы');
    return { months, down };
  }

  route('GET', '/api/admin/deals', (req, res, _, p) =>
    send(res, 200, db.prepare('SELECT * FROM deals WHERE project = ? ORDER BY id DESC').all(p.slug)
      .filter((d) => !isManager(p) || d.user_id === p.user.id).map(view)), { auth: true });

  route('GET', '/api/admin/deals/(\\d+)', (req, res, [id], p) => send(res, 200, full(getDeal(p, id))), { auth: true });

  route('POST', '/api/admin/deals', async (req, res, _, p) => {
    const b = await readJson(req);
    const buyer = text(b.buyer, 120), phone = text(b.phone, 30), manager = isManager(p) ? p.user.name : text(b.manager, 80);
    if (buyer.length < 2) throw bad('Укажите покупателя');
    if (!/^[+\d][\d\s()-]{6,}$/.test(phone)) throw bad('Проверьте номер телефона');
    if (manager.length < 2) throw bad('Укажите менеджера');
    if (!['reserved', 'sold'].includes(b.stage)) throw bad('Выберите: бронь или продажа');
    const price = parseMoney(b.price, 'цена продажи');
    const { months, down } = terms(b, price);
    const until = b.stage === 'reserved' ? parseDay(b.reserved_until, 'бронь до') : null;
    if (until && until < today()) throw bad('Срок брони уже прошёл');
    const id = tx(() => {
      const apt = getApt(p.slug, String(b.apartment || ''));
      if (!apt) throw bad('Квартира не найдена', 404);
      if (activeDeal(p.slug, apt.id)) throw bad('По этой квартире уже есть сделка', 409);
      if (apt.status === 'sold') throw bad('Квартира уже отмечена проданной. Сначала сделайте её свободной.', 409);
      const finish = catalog.finishFor(p.slug, b.finish, apt.area);
      let leadId = null;
      if (b.lead_id) {
        const lead = db.prepare('SELECT id FROM leads WHERE id = ? AND project = ?').get(Number(b.lead_id), p.slug);
        if (!lead) throw bad('Заявка не найдена', 404);
        leadId = lead.id;
        db.prepare("UPDATE leads SET status = 'done' WHERE id = ?").run(leadId);
      }
      const r = db.prepare(`INSERT INTO deals (project, apartment_id, lead_id, rooms, area, buyer, phone, manager, list_price, price, stage,
          reserved_until, down, months, note, created_at, sold_day, user_id, finish, finish_price) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`)
        .run(p.slug, apt.id, leadId, apt.rooms, apt.area, buyer, phone, manager, apt.price + (finish?.price || 0), price, b.stage, until, down, months,
          text(b.note, 500) || null, Date.now(), b.stage === 'sold' ? today() : null,
          isManager(p) ? p.user.id : team.findByName(p.slug, manager), finish?.name ?? null, finish?.price ?? 0);
      const dealId = Number(r.lastInsertRowid);
      setApt(p.slug, apt.id, b.stage, price);
      log(dealId, b.stage === 'sold' ? `Продажа оформлена, цена ${price}` : `Бронь до ${until}, цена ${price}`);
      return dealId;
    });
    send(res, 201, full(getDeal(p, id)));
  }, { auth: true });

  // действия: sell (бронь → продажа), extend (продлить бронь), cancel (отменить, квартира снова свободна)
  route('POST', '/api/admin/deals/(\\d+)/(sell|extend|cancel)', async (req, res, [id, action], p) => {
    const b = await readJson(req);
    tx(() => {
      const d = getDeal(p, id);
      if (d.stage === 'cancelled') throw bad('Сделка уже отменена', 409);
      if (action !== 'cancel' && d.stage !== 'reserved') throw bad('Это уже продажа', 409);
      if (action === 'sell') {
        db.prepare("UPDATE deals SET stage = 'sold', sold_day = ? WHERE id = ?").run(today(), d.id);
        setApt(p.slug, d.apartment_id, 'sold', d.price);
        log(d.id, 'Бронь переведена в продажу');
      } else if (action === 'extend') {
        const until = parseDay(b.reserved_until, 'бронь до');
        if (until < today()) throw bad('Срок брони уже прошёл');
        db.prepare('UPDATE deals SET reserved_until = ? WHERE id = ?').run(until, d.id);
        log(d.id, `Бронь продлена до ${until}`);
      } else {
        if (d.stage === 'sold' && isManager(p)) throw bad('Отменить продажу может только директор', 403);
        const reason = text(b.reason, 300);
        if (reason.length < 3) throw bad('Напишите причину отмены');
        db.prepare("UPDATE deals SET stage = 'cancelled', cancelled_day = ? WHERE id = ?").run(today(), d.id);
        setApt(p.slug, d.apartment_id, 'free', d.list_price - d.finish_price);
        log(d.id, `Отменена: ${reason}`);
      }
    });
    send(res, 200, full(getDeal(p, id)));
  }, { auth: true });

  route('POST', '/api/admin/deals/(\\d+)/payments', async (req, res, [id], p) => {
    const b = await readJson(req);
    const amount = parseMoney(b.amount, 'платёж');
    const day = parseDay(b.day, 'день платежа');
    if (day > today()) throw bad('Дата платежа ещё не наступила');
    tx(() => {
      const d = getDeal(p, id);
      if (d.stage === 'cancelled') throw bad('Сделка отменена', 409);
      if (paidOf(d.id) + amount > d.price) throw bad(`Платёж больше остатка: осталось ${d.price - paidOf(d.id)}`);
      db.prepare('INSERT INTO payments (project, deal_id, amount, day, note, created_at) VALUES (?, ?, ?, ?, ?, ?)')
        .run(p.slug, d.id, amount, day, text(b.note, 200) || null, Date.now());
      log(d.id, `Платёж ${amount} за ${day}`);
    });
    send(res, 201, full(getDeal(p, id)));
  }, { auth: true });

  // ошибочный платёж не удаляем, а помечаем отменённым: история остаётся
  route('POST', '/api/admin/deals/(\\d+)/payments/(\\d+)/void', async (req, res, [id, payId], p) => {
    await readJson(req);
    tx(() => {
      const d = getDeal(p, id);
      const pay = db.prepare('SELECT * FROM payments WHERE id = ? AND deal_id = ? AND voided = 0').get(Number(payId), d.id);
      if (!pay) throw bad('Платёж не найден', 404);
      db.prepare('UPDATE payments SET voided = 1 WHERE id = ?').run(pay.id);
      log(d.id, `Платёж ${pay.amount} за ${pay.day} отменён как ошибочный`);
    });
    send(res, 200, full(getDeal(p, id)));
  }, { auth: true, director: true });

  // ---------- отчёт ----------
  function range(url) {
    const q = new URL(url, 'http://x').searchParams;
    const from = parseDay(q.get('from'), 'с'), to = parseDay(q.get('to'), 'по');
    if (from > to) throw bad('Начало периода позже конца');
    return { from, to };
  }
  function report(slug, from, to) {
    const deals = db.prepare('SELECT * FROM deals WHERE project = ? ORDER BY id').all(slug).map(view);
    const sold = deals.filter((d) => d.stage === 'sold' && d.sold_day >= from && d.sold_day <= to);
    const sum = (list, k) => list.reduce((s, x) => s + x[k], 0);
    const group = (key) => {
      const m = new Map();
      for (const d of sold) {
        const g = m.get(d[key]) || { key: d[key], count: 0, sum: 0, area: 0 };
        g.count++; g.sum += d.price; g.area += d.area; m.set(d[key], g);
      }
      return [...m.values()].map((g) => ({ ...g, perM2: g.sum / g.area })).sort((a, b) => b.sum - a.sum);
    };
    const received = db.prepare(`SELECT COALESCE(SUM(x.amount), 0) AS n FROM payments x JOIN deals d ON d.id = x.deal_id
      WHERE x.project = ? AND x.voided = 0 AND d.stage != 'cancelled' AND x.day BETWEEN ? AND ?`).get(slug, from, to).n;
    const stock = db.prepare("SELECT COUNT(*) AS count, COALESCE(SUM(price), 0) AS sum, COALESCE(SUM(area), 0) AS area FROM apartments WHERE project = ? AND status = 'free'").get(slug);
    const noDeal = db.prepare(`SELECT COUNT(*) AS n FROM apartments a WHERE a.project = ? AND a.status != 'free' AND NOT EXISTS
      (SELECT 1 FROM deals d WHERE d.project = a.project AND d.apartment_id = a.id AND d.stage != 'cancelled')`).get(slug).n;
    const area = sum(sold, 'area'), total = sum(sold, 'price');
    const reserved = deals.filter((d) => d.stage === 'reserved');
    const cancelled = deals.filter((d) => d.stage === 'cancelled');
    return {
      from, to, count: sold.length, sum: total, area, perM2: area ? total / area : 0,
      discount: sum(sold, 'list_price') - total, received,
      debt: sum(deals.filter((d) => d.stage === 'sold'), 'left'), overdue: sum(deals, 'overdue'),
      reserved: { count: reserved.length, sum: sum(reserved, 'price'), expired: reserved.filter((d) => d.expired).length },
      cancelled: cancelled.filter((d) => d.cancelled_day >= from && d.cancelled_day <= to).length,
      refund: sum(cancelled, 'paid'), stock, noDeal,
      byManager: group('manager'), byRooms: group('rooms'), deals: sold,
    };
  }
  route('GET', '/api/admin/report', (req, res, _, p) => { const { from, to } = range(req.url); send(res, 200, report(p.slug, from, to)); }, { auth: true, director: true });

  route('GET', '/api/admin/report\\.csv', (req, res, _, p) => {
    const { from, to } = range(req.url);
    const cell = (v) => {
      let s = typeof v === 'number' ? String(v).replace('.', ',') : String(v ?? '');
      if (typeof v !== 'number' && /^[=+\-@\t\r]/.test(s) && !/^\+?\d[\d\s()-]*$/.test(s)) s = "'" + s; // защита от формул в Excel
      return '"' + s.replace(/"/g, '""') + '"';
    };
    const rows = [['Дата продажи', 'Квартира', 'Комнат', 'Площадь, м²', 'Покупатель', 'Телефон', 'Менеджер', 'Цена по прайсу', 'Цена продажи', 'Скидка', 'За м²', 'Оплачено', 'Осталось', 'Просрочено']];
    for (const d of report(p.slug, from, to).deals) {
      rows.push([d.sold_day, d.apartment_id, d.rooms, d.area, d.buyer, d.phone, d.manager, d.list_price, d.price, d.list_price - d.price, Math.round(d.price / d.area), d.paid, d.left, d.overdue]);
    }
    res.writeHead(200, { 'Content-Type': 'text/csv; charset=utf-8', 'Content-Disposition': `attachment; filename="sales-${p.slug}-${from}-${to}.csv"` });
    res.end('\uFEFF' + rows.map((r) => r.map(cell).join(';')).join('\r\n'));
  }, { auth: true, director: true });

  // что важно сегодня: для напоминаний
  function digest(slug) {
    const now = today(), soon = dayOf(Date.now() + 3 * DAY), tomorrow = dayOf(Date.now() + DAY);
    const list = db.prepare("SELECT * FROM deals WHERE project = ? AND stage != 'cancelled' ORDER BY id").all(slug).map((d) => full(d));
    const upcoming = [];
    for (const d of list) {
      const next = d.stage === 'sold' && d.plan.find((r) => r.paid < r.amount && r.due >= now && r.due <= soon);
      if (next) upcoming.push({ ...d, next: { due: next.due, amount: next.amount - next.paid } });
    }
    return {
      expired: list.filter((d) => d.expired), overdue: list.filter((d) => d.overdue > 0), upcoming,
      ending: list.filter((d) => d.stage === 'reserved' && d.reserved_until >= now && d.reserved_until <= tomorrow),
    };
  }

  return { activeDeal, digest };
}
