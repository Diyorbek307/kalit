// Раздел «Продажи» и «Отчёт»: сделки, платежи, график, коммерческое предложение.
import { planSvg } from '../shared/plan.mjs';
import { kindOf, roomsText, slotOf, topFloor, unitName } from '../shared/apartments.mjs';

const $ = (id) => document.getElementById(id);
const STAGE_RU = { reserved: 'Бронь', sold: 'Продажа', cancelled: 'Отменена' };
const day = (d) => (d ? d.split('-').reverse().join('.') : '—');
const local = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
const today = () => local(new Date());

// Отправка формы: кнопка блокируется, чтобы двойной клик не создал второй платёж
export function onSubmit(form, fn) {
  form.onsubmit = async (e) => {
    e.preventDefault();
    const btn = form.querySelector('[type=submit]'), msg = form.querySelector('.msg');
    btn.disabled = true; msg.textContent = '';
    try { await fn(Object.fromEntries(new FormData(form))); msg.textContent = ''; }
    catch (err) { msg.textContent = err.message; }
    btn.disabled = false;
  };
}

export function setupSales({ api, esc, money, toast, state, refresh }) {
  let deals = [];
  let filter = 'active';
  const box = $('modalBody');
  const open = (html) => { box.innerHTML = html; $('modal').classList.remove('hidden'); box.querySelector('input, select, button')?.focus(); };
  const close = () => { $('modal').classList.add('hidden'); box.innerHTML = ''; };
  $('modalClose').onclick = close;
  $('modal').addEventListener('mousedown', (e) => { if (e.target === $('modal') && !box.querySelector('form.dirty')) close(); });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !box.querySelector('form.dirty')) close(); });
  box.addEventListener('input', (e) => e.target.closest('form')?.classList.add('dirty'));

  // ---------- список ----------
  async function load() { deals = await api('/deals'); render(); }
  function render() {
    const list = deals.filter((d) => filter === 'all' || (filter === 'active' ? d.stage !== 'cancelled' : filter === 'attention' ? d.expired || d.overdue > 0 : d.stage === filter));
    $('dealsEmpty').classList.toggle('hidden', list.length > 0);
    $('dealsBody').innerHTML = list.map((d) => `<tr data-id="${d.id}" tabindex="0">
      <td><b>${esc(d.apartment_id)}</b><div class="muted small">${roomsText(d)} · ${d.area} м²</div></td>
      <td>${esc(d.buyer)}<div class="muted small">${esc(d.phone)}</div></td>
      <td>${esc(d.manager)}</td>
      <td>${money(d.price)}</td>
      <td>${money(d.paid)}<div class="muted small">осталось ${money(d.left)}</div></td>
      <td><span class="tag ${d.stage}">${STAGE_RU[d.stage]}</span>
        ${d.expired ? '<div class="err">срок вышел</div>' : d.stage === 'reserved' ? `<div class="muted small">до ${day(d.reserved_until)}</div>` : ''}
        ${d.overdue ? `<div class="err">просрочено ${money(d.overdue)}</div>` : ''}</td></tr>`).join('');
    const n = deals.filter((d) => d.expired || d.overdue > 0).length;
    $('salesBadge').textContent = n; $('salesBadge').classList.toggle('hidden', !n);
  }
  $('dealFilter').onclick = (e) => {
    const b = e.target.closest('button'); if (!b) return;
    filter = b.dataset.f;
    $('dealFilter').querySelectorAll('button').forEach((x) => x.classList.toggle('on', x === b));
    render();
  };
  const openRow = (e) => { const tr = e.target.closest('tr[data-id]'); if (tr) show(tr.dataset.id); };
  $('dealsBody').onclick = openRow;
  $('dealsBody').onkeydown = (e) => { if (e.key === 'Enter') openRow(e); };
  $('dealNew').onclick = () => create({});

  // ---------- новая сделка ----------
  async function create({ apartment, lead }) {
    let finishes = []; try { finishes = await api('/finishes'); } catch { /* без отделки */ }
    const self = state.me().user.name;
    const free = state.apts().filter((a) => a.status !== 'sold' && !deals.some((d) => d.apartment_id === a.id && d.stage !== 'cancelled'));
    if (!free.length) return toast('Свободных квартир нет');
    const until = new Date(); until.setDate(until.getDate() + 3);
    const first = free.find((a) => a.id === apartment) || free[0];
    const manager = self || localStorage.getItem('kalit.manager') || '';
    open(`<h2>Новая сделка</h2><form class="form" id="dealForm">
      <label>Квартира<select name="apartment">${free.map((a) => `<option value="${esc(a.id)}"${a === first ? ' selected' : ''}>${esc(a.id)} · ${roomsText(a)} · ${a.area} м² · ${money(a.price)}</option>`).join('')}</select></label>
      <label>Что оформляем<select name="stage"><option value="reserved">Бронь</option><option value="sold">Продажа</option></select></label>
      <label>Покупатель<input name="buyer" required maxlength="120" value="${esc(lead?.name || '')}"></label>
      <label>Телефон<input name="phone" type="tel" required maxlength="30" value="${esc(lead?.phone || '')}" placeholder="+998"></label>
      <label>Менеджер<input name="manager" required maxlength="80" list="managers" value="${esc(manager)}"${state.me().user.role === 'manager' ? ' readonly' : ''}></label>
      <label id="fUntil">Бронь до<input name="reserved_until" type="date" min="${today()}" value="${local(until)}"></label>
      ${finishes.length ? `<label>Отделка<select name="finish"><option value="">Без отделки</option>${finishes.map((x) => `<option value="${x.id}"${lead?.finish === x.name ? ' selected' : ''}>${esc(x.name)}</option>`).join('')}</select></label>` : ''}
      <label>Цена продажи<input name="price" type="number" min="1" step="1" required value="${first.price}"></label>
      <label>Рассрочка, месяцев<input name="months" type="number" min="0" max="360" step="1" value="0"></label>
      <label id="fDown" class="hidden">Первый взнос<input name="down" type="number" min="0" step="1" value="0"></label>
      <label class="wide">Заметка<input name="note" maxlength="500"></label>
      <div class="wide muted small" id="fHint"></div>
      <div class="wide row"><button class="primary" type="submit">Оформить</button><span class="msg err"></span></div></form>`);
    const f = $('dealForm');
    const list = () => { const a = free.find((x) => x.id === f.apartment.value), fin = finishes.find((x) => x.id === +f.finish?.value); return a.price + (fin ? Math.round(fin.per_m2 * a.area) : 0); };
    const hint = () => {
      const a = free.find((x) => x.id === f.apartment.value), full = list(), p = +f.price.value, m = +f.months.value, d = +f.down.value;
      $('fUntil').classList.toggle('hidden', f.stage.value !== 'reserved');
      $('fDown').classList.toggle('hidden', !m);
      const parts = [`${money(p / a.area)} за м²`];
      if (p < full) parts.push(`скидка ${money(full - p)} (${((1 - p / full) * 100).toFixed(1)}%)`);
      if (p > full) parts.push(`дороже прайса на ${money(p - full)}`);
      if (m > 0 && p > d) parts.push(`${money((p - d) / m)} в месяц`);
      $('fHint').textContent = parts.join(' · ');
    };
    const reprice = () => { f.price.value = list(); };
    f.apartment.addEventListener('change', reprice); f.finish?.addEventListener('change', reprice); reprice();
    f.addEventListener('input', hint); f.addEventListener('change', hint); hint();
    onSubmit(f, async (v) => {
      const d = await api('/deals', { method: 'POST', body: { ...v, lead_id: lead?.id } });
      localStorage.setItem('kalit.manager', d.manager);
      await sync(); draw(d);
      toast(`${d.apartment_id}: ${STAGE_RU[d.stage].toLowerCase()} оформлена`);
    });
  }
  async function sync() { await Promise.all([load(), refresh()]); }

  // ---------- карточка сделки ----------
  async function show(id) { try { draw(await api('/deals/' + id)); } catch (e) { toast(e.message); } }
  function draw(d) {
    const live = d.stage !== 'cancelled';
    const logText = (t) => t.replace(/\d{4}-\d{2}-\d{2}/g, day).replace(/(цена|Платёж) (\d+)/g, (_, w, n) => `${w} ${money(+n)}`);
    open(`<h2>Квартира ${esc(d.apartment_id)} <span class="tag ${d.stage}">${STAGE_RU[d.stage]}</span></h2>
      <div class="facts">
        <div><span>Покупатель</span><b>${esc(d.buyer)}</b><a href="tel:${esc(d.phone.replace(/[^\d+]/g, ''))}">${esc(d.phone)}</a></div>
        <div><span>Менеджер</span><b>${esc(d.manager)}</b></div>
        <div><span>Цена</span><b>${money(d.price)}</b>${d.price !== d.list_price ? `<small class="muted">по прайсу ${money(d.list_price)}</small>` : ''}</div>
        <div><span>${live ? 'Оплачено' : 'Вернуть покупателю'}</span><b>${money(d.paid)}</b>${live ? `<small class="muted">осталось ${money(d.left)}</small>` : ''}</div>
        ${d.finish ? `<div><span>Отделка</span><b>${esc(d.finish)}</b><small class="muted">${money(d.finish_price)} в цене</small></div>` : ''}
        ${d.stage === 'reserved' ? `<div><span>Бронь до</span><b class="${d.expired ? 'err' : ''}">${day(d.reserved_until)}</b></div>` : ''}
        ${d.overdue ? `<div><span>Просрочено</span><b class="err">${money(d.overdue)}</b></div>` : ''}
      </div>
      ${d.note ? `<p class="muted">${esc(d.note)}</p>` : ''}
      ${live && d.left > 0 ? `<form class="form line" id="payForm"><label>Платёж<input name="amount" type="number" min="1" max="${d.left}" step="1" required></label>
        <label>Дата<input name="day" type="date" max="${today()}" value="${today()}" required></label>
        <button class="primary" type="submit">Записать платёж</button><span class="msg err"></span></form>` : ''}
      ${d.payments.length ? `<h3>Платежи</h3><table class="mini">${d.payments.map((x) => `<tr class="${x.voided ? 'void' : ''}"><td>${day(x.day)}</td><td>${money(x.amount)}</td><td>${x.voided ? 'отменён' : live && state.me().user.role === 'director' ? `<button class="link" data-void="${x.id}">Ошибка, отменить</button>` : ''}</td></tr>`).join('')}</table>` : ''}
      ${d.months ? `<details${d.overdue ? ' open' : ''}><summary>График рассрочки${d.stage === 'reserved' ? ' (предварительный)' : ''}</summary><table class="mini">${d.plan.map((r) => `<tr><td>${day(r.due)}</td><td>${money(r.amount)}</td><td>${r.paid >= r.amount ? '<span class="ok">оплачено</span>' : d.stage === 'sold' && r.due < today() ? `<span class="err">не хватает ${money(r.amount - r.paid)}</span>` : r.paid ? `внесено ${money(r.paid)}` : ''}</td></tr>`).join('')}</table></details>` : ''}
      <details><summary>История</summary><table class="mini">${d.log.map((l) => `<tr><td>${new Date(l.at).toLocaleString('ru-RU', { dateStyle: 'short', timeStyle: 'short' })}</td><td>${esc(logText(l.text))}</td></tr>`).join('')}</table></details>
      ${d.stage === 'reserved' ? `<div class="row acts"><button class="primary" id="aSell">Перевести в продажу</button></div>
        <form class="form line" id="extForm"><label>Новый срок брони<input name="reserved_until" type="date" min="${today()}" required></label><button class="ghost" type="submit">Продлить</button><span class="msg err"></span></form>` : ''}
      ${live && (d.stage === 'reserved' || state.me().user.role === 'director') ? `<details><summary>Отменить сделку</summary><form class="form line" id="canForm"><label>Причина<input name="reason" required minlength="3" maxlength="300"></label><button class="ghost danger" type="submit">Отменить, квартира станет свободной</button><span class="msg err"></span></form></details>` : ''}`);
    const act = async (path, body, text) => { const n = await api(`/deals/${d.id}/${path}`, { method: 'POST', body: body || {} }); await sync(); draw(n); toast(text); };
    if ($('payForm')) onSubmit($('payForm'), (v) => act('payments', v, 'Платёж записан'));
    if ($('extForm')) onSubmit($('extForm'), (v) => act('extend', v, 'Бронь продлена'));
    if ($('canForm')) onSubmit($('canForm'), (v) => act('cancel', v, 'Сделка отменена'));
    if ($('aSell')) $('aSell').onclick = async (e) => { e.target.disabled = true; try { await act('sell', {}, 'Продажа оформлена'); } catch (err) { toast(err.message); e.target.disabled = false; } };
    box.querySelectorAll('[data-void]').forEach((b) => { b.onclick = async () => { b.disabled = true; try { await act(`payments/${b.dataset.void}/void`, {}, 'Платёж отменён'); } catch (err) { toast(err.message); b.disabled = false; } }; });
  }

  // ---------- отчёт ----------
  function period(kind) {
    const n = new Date(), y = n.getFullYear(), m = n.getMonth();
    if (kind === 'month') return [new Date(y, m, 1), n];
    if (kind === 'prev') return [new Date(y, m - 1, 1), new Date(y, m, 0)];
    if (kind === 'year') return [new Date(y, 0, 1), n];
    return [new Date(2020, 0, 1), n];
  }
  function setPeriod(kind) { const [a, b] = period(kind); $('rFrom').value = local(a); $('rTo').value = local(b); return loadReport(); }
  async function loadReport() {
    const q = `?from=${$('rFrom').value}&to=${$('rTo').value}`;
    try {
      const r = await api('/report' + q);
      $('rCsv').href = '/api/admin/report.csv' + q;
      const kpi = (v, t, c = '') => `<div><b class="${c}">${v}</b><span>${t}</span></div>`;
      const table = (title, list, name) => (list.length ? `<div class="card rep"><h2>${title}</h2><table class="mini"><tr><th></th><th>Продано</th><th>Сумма</th><th>За м²</th></tr>${list.map((g) => `<tr><td>${esc(name(g.key))}</td><td>${g.count}</td><td>${money(g.sum)}</td><td>${money(g.perM2)}</td></tr>`).join('')}</table></div>` : '');
      $('rBody').innerHTML = `<h1 class="print-only">${esc(state.me().name)}: отчёт о продажах</h1><p class="muted">Период: ${day(r.from)} – ${day(r.to)}</p>
        <div class="summary">${kpi(r.count, 'продано квартир')}${kpi(money(r.sum), 'сумма продаж')}${kpi(money(r.received), 'получено денег')}${kpi(r.count ? money(r.perM2) : '—', 'средняя цена за м²')}${kpi(money(r.discount), r.discount < 0 ? 'разница с прайсом' : 'скидки')}</div>
        <h2>Сейчас</h2>
        <div class="summary">${kpi(r.stock.count, 'свободно квартир')}${kpi(money(r.stock.sum), 'стоимость остатка')}${kpi(r.reserved.count, 'в брони' + (r.reserved.expired ? `, у ${r.reserved.expired} вышел срок` : ''))}${kpi(money(r.debt), 'ещё должны покупатели')}${kpi(money(r.overdue), 'просрочено', r.overdue ? 'err' : '')}${r.refund ? kpi(money(r.refund), 'внесено по отменённым', 'err') : ''}</div>
        ${r.noDeal ? `<p class="muted">Ещё ${r.noDeal} кв. отмечены проданными или в брони без сделки. В сумму продаж они не входят.</p>` : ''}
        ${r.count ? '' : '<div class="empty">За этот период продаж через сделки не было.</div>'}
        <div class="reps">${table('По менеджерам', r.byManager, (k) => k)}${table('По комнатам', r.byRooms, (k) => `${k}-комнатные`)}</div>`;
    } catch (e) { $('rBody').innerHTML = `<p class="err">${esc(e.message)}</p>`; }
  }
  $('rQuick').onclick = (e) => { const b = e.target.closest('button'); if (!b) return; $('rQuick').querySelectorAll('button').forEach((x) => x.classList.toggle('on', x === b)); setPeriod(b.dataset.p); };
  $('rFrom').onchange = $('rTo').onchange = () => { $('rQuick').querySelectorAll('button').forEach((x) => x.classList.remove('on')); loadReport(); };
  $('rPrint').onclick = () => window.print();

  // ---------- коммерческое предложение (печать или «Сохранить как PDF») ----------
  const PLAN = { bath: 'С/у', hall: 'Холл', kitchen: 'Кухня', room: 'Комната', balcony: 'Балкон', salesHall: 'Торговый зал', living: 'Кухня-гостиная', master: 'Спальня', cabinet: 'Кабинет', terrace: 'Терраса', level: 'уровень', store: 'Склад', streetDoor: 'вход с улицы' };
  async function offer(a) {
    const w = window.open('', '_blank'); // открываем сразу, иначе браузер посчитает окно рекламой
    if (!w) return toast('Разрешите всплывающие окна для этого сайта');
    let finishes = []; try { finishes = await api('/finishes'); } catch { /* без отделки */ }
    const me = state.me(), tw = me.config.towers.find((t) => t.id === a.tower), slot = (tw && slotOf(tw, a)) || { w: 8, d: 7 }, m = me.config.mortgage;
    const row = (k, v) => `<div><dt>${k}</dt><dd>${esc(v)}</dd></div>`, o = location.origin;
    const P = a.price * (1 - m.downPayment / 100), i = m.rate / 1200, n = m.years * 12, monthly = i ? (P * i) / (1 - (1 + i) ** -n) : P / n;
    w.document.write(`<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Предложение: квартира ${esc(a.id)}</title>
      <link rel="stylesheet" href="${o}/brand/fonts/fonts.css"><style>
      *{box-sizing:border-box}body{font:14px/1.5 Inter,system-ui,sans-serif;color:#0e1320;max-width:794px;margin:0 auto;padding:36px 44px;-webkit-print-color-adjust:exact;print-color-adjust:exact}
      h1,h2,.price{font-family:Manrope,sans-serif;font-weight:800;letter-spacing:-.02em;margin:0}h1{font-size:32px;line-height:1.1}h2{font-size:17px;margin:26px 0 10px}
      header{display:flex;justify-content:space-between;align-items:flex-end;gap:24px;margin-bottom:20px}header p{margin:4px 0 0;color:#5c6475}.price{font-size:34px;white-space:nowrap}.price small{display:block;font:14px Inter,sans-serif;color:#5c6475;text-align:right;letter-spacing:0}
      .hero{width:100%;height:236px;object-fit:cover;object-position:50% 40%;border-radius:12px;display:block}.two{display:grid;grid-template-columns:1.05fr 1fr;gap:32px;align-items:start}svg{width:100%;height:auto;max-height:270px}
      dl{margin:0}dl div{display:flex;justify-content:space-between;gap:16px;padding:8px 0;border-bottom:1px solid #dcd7cb}dt{color:#5c6475}dd{margin:0;font-weight:600;text-align:right}
      .pics{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}.pics img{width:100%;height:118px;object-fit:cover;border-radius:8px;display:block}.note{color:#5c6475;font-size:12px}
      button{background:#F0B429;border:0;border-radius:12px;padding:13px 22px;font:700 16px Inter,sans-serif;cursor:pointer;margin-top:20px}@page{size:A4;margin:0}@media print{button{display:none}section{break-inside:avoid}}@media(max-width:600px){body{padding:20px}.two{grid-template-columns:1fr}header{display:block}.price small{text-align:left}}</style>
      <header><div><h1>${unitName(a)} ${esc(a.id)}</h1><p>${esc([me.name, me.config.city].filter(Boolean).join(', '))}</p></div><div class="price">${esc(money(a.price))}<small>${esc(money(a.price / a.area))} за м²</small></div></header>
      <img class="hero" src="${o}/renders/gostinaya.jpg" alt="">
      <section class="two"><div><h2>Планировка</h2>${planSvg({ rooms: a.rooms, w: slot.w, d: slot.d, kind: kindOf(a) }, (k) => PLAN[k] || k)}<p class="note">Схема без масштаба, точные размеры в договоре.</p></div>
      <div><h2>${kindOf(a) === 'shop' ? 'О помещении' : 'О квартире'}</h2><dl>${row('Блок', tw?.name || a.tower)}${row('Этаж', `${a.floor} из ${tw ? topFloor(tw) : '?'}`)}${kindOf(a) === 'shop' ? row('Назначение', 'магазин, вход с улицы') : row('Комнат', a.rooms)}${row('Площадь', `${a.area} м²`)}${row(`Ипотека, ${m.years} лет, взнос ${m.downPayment}%`, `около ${money(monthly)} в месяц`)}</dl>
      ${finishes.length ? `<h2>С отделкой</h2><dl>${finishes.map((f) => row(esc(f.name), money(a.price + f.per_m2 * a.area))).join('')}</dl>` : ''}</div></section>
      <section><h2>Образец отделки</h2><div class="pics">${['kuhnya', 'spalnya', 'vannaya'].map((n) => `<img src="${o}/renders/${n}.jpg" alt="">`).join('')}</div></section>
      <p class="note">Изображения: визуализация, не фотографии этой квартиры. Платёж посчитан примерно по ставке ${m.rate}%. Цена на ${day(today())}, предложение не является договором.<br>Посмотреть в 3D: ${esc(`${me.publicUrl}/?p=${me.slug}`)}${state.me().user.name ? `. Менеджер: ${esc(state.me().user.name)}` : ''}</p>
      <button id="go">Печать или PDF</button>`);
    w.document.close();
    w.document.getElementById('go').onclick = () => w.print();
  }

  return { load, create, show, offer, close, openReport: () => ($('rFrom').value ? loadReport() : setPeriod('month')), dealOf: (id) => deals.find((d) => d.apartment_id === id && d.stage !== 'cancelled') };
}
