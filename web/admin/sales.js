// Раздел «Продажи» и «Отчёт»: сделки, платежи, график, коммерческое предложение.
const $ = (id) => document.getElementById(id);
const STAGE_RU = { reserved: 'Бронь', sold: 'Продажа', cancelled: 'Отменена' };
const day = (d) => (d ? d.split('-').reverse().join('.') : '—');
const local = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
const today = () => local(new Date());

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

  // Отправка формы: кнопка блокируется, чтобы двойной клик не создал второй платёж
  function onSubmit(form, fn) {
    form.onsubmit = async (e) => {
      e.preventDefault();
      const btn = form.querySelector('[type=submit]'), msg = form.querySelector('.msg');
      btn.disabled = true; msg.textContent = '';
      try { await fn(Object.fromEntries(new FormData(form))); }
      catch (err) { msg.textContent = err.message; btn.disabled = false; }
    };
  }

  // ---------- список ----------
  async function load() { deals = await api('/deals'); render(); }
  function render() {
    const list = deals.filter((d) => filter === 'all' || (filter === 'active' ? d.stage !== 'cancelled' : filter === 'attention' ? d.expired || d.overdue > 0 : d.stage === filter));
    $('dealsEmpty').classList.toggle('hidden', list.length > 0);
    $('dealsBody').innerHTML = list.map((d) => `<tr data-id="${d.id}" tabindex="0">
      <td><b>${esc(d.apartment_id)}</b><div class="muted small">${d.rooms} к. · ${d.area} м²</div></td>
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
  function create({ apartment, lead }) {
    const free = state.apts().filter((a) => a.status !== 'sold' && !deals.some((d) => d.apartment_id === a.id && d.stage !== 'cancelled'));
    if (!free.length) return toast('Свободных квартир нет');
    const until = new Date(); until.setDate(until.getDate() + 3);
    const first = free.find((a) => a.id === apartment) || free[0];
    const manager = localStorage.getItem('kalit.manager') || '';
    open(`<h2>Новая сделка</h2><form class="form" id="dealForm">
      <label>Квартира<select name="apartment">${free.map((a) => `<option value="${esc(a.id)}"${a === first ? ' selected' : ''}>${esc(a.id)} · ${a.rooms} к. · ${a.area} м² · ${money(a.price)}</option>`).join('')}</select></label>
      <label>Что оформляем<select name="stage"><option value="reserved">Бронь</option><option value="sold">Продажа</option></select></label>
      <label>Покупатель<input name="buyer" required maxlength="120" value="${esc(lead?.name || '')}"></label>
      <label>Телефон<input name="phone" type="tel" required maxlength="30" value="${esc(lead?.phone || '')}" placeholder="+998"></label>
      <label>Менеджер<input name="manager" required maxlength="80" value="${esc(manager)}"></label>
      <label id="fUntil">Бронь до<input name="reserved_until" type="date" min="${today()}" value="${local(until)}"></label>
      <label>Цена продажи<input name="price" type="number" min="1" step="1" required value="${first.price}"></label>
      <label>Рассрочка, месяцев<input name="months" type="number" min="0" max="360" step="1" value="0"></label>
      <label id="fDown" class="hidden">Первый взнос<input name="down" type="number" min="0" step="1" value="0"></label>
      <label class="wide">Заметка<input name="note" maxlength="500"></label>
      <div class="wide muted small" id="fHint"></div>
      <div class="wide row"><button class="primary" type="submit">Оформить</button><span class="msg err"></span></div></form>`);
    const f = $('dealForm');
    const hint = () => {
      const a = free.find((x) => x.id === f.apartment.value), p = +f.price.value, m = +f.months.value, d = +f.down.value;
      $('fUntil').classList.toggle('hidden', f.stage.value !== 'reserved');
      $('fDown').classList.toggle('hidden', !m);
      const parts = [`${money(p / a.area)} за м²`];
      if (p < a.price) parts.push(`скидка ${money(a.price - p)} (${((1 - p / a.price) * 100).toFixed(1)}%)`);
      if (p > a.price) parts.push(`дороже прайса на ${money(p - a.price)}`);
      if (m > 0 && p > d) parts.push(`${money((p - d) / m)} в месяц`);
      $('fHint').textContent = parts.join(' · ');
    };
    f.apartment.addEventListener('change', () => { f.price.value = free.find((x) => x.id === f.apartment.value).price; });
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
        ${d.stage === 'reserved' ? `<div><span>Бронь до</span><b class="${d.expired ? 'err' : ''}">${day(d.reserved_until)}</b></div>` : ''}
        ${d.overdue ? `<div><span>Просрочено</span><b class="err">${money(d.overdue)}</b></div>` : ''}
      </div>
      ${d.note ? `<p class="muted">${esc(d.note)}</p>` : ''}
      ${live && d.left > 0 ? `<form class="form line" id="payForm"><label>Платёж<input name="amount" type="number" min="1" max="${d.left}" step="1" required></label>
        <label>Дата<input name="day" type="date" max="${today()}" value="${today()}" required></label>
        <button class="primary" type="submit">Записать платёж</button><span class="msg err"></span></form>` : ''}
      ${d.payments.length ? `<h3>Платежи</h3><table class="mini">${d.payments.map((x) => `<tr class="${x.voided ? 'void' : ''}"><td>${day(x.day)}</td><td>${money(x.amount)}</td><td>${x.voided ? 'отменён' : live ? `<button class="link" data-void="${x.id}">Ошибка, отменить</button>` : ''}</td></tr>`).join('')}</table>` : ''}
      ${d.months ? `<details${d.overdue ? ' open' : ''}><summary>График рассрочки${d.stage === 'reserved' ? ' (предварительный)' : ''}</summary><table class="mini">${d.plan.map((r) => `<tr><td>${day(r.due)}</td><td>${money(r.amount)}</td><td>${r.paid >= r.amount ? '<span class="ok">оплачено</span>' : d.stage === 'sold' && r.due < today() ? `<span class="err">не хватает ${money(r.amount - r.paid)}</span>` : r.paid ? `внесено ${money(r.paid)}` : ''}</td></tr>`).join('')}</table></details>` : ''}
      <details><summary>История</summary><table class="mini">${d.log.map((l) => `<tr><td>${new Date(l.at).toLocaleString('ru-RU', { dateStyle: 'short', timeStyle: 'short' })}</td><td>${esc(logText(l.text))}</td></tr>`).join('')}</table></details>
      ${d.stage === 'reserved' ? `<div class="row acts"><button class="primary" id="aSell">Перевести в продажу</button></div>
        <form class="form line" id="extForm"><label>Новый срок брони<input name="reserved_until" type="date" min="${today()}" required></label><button class="ghost" type="submit">Продлить</button><span class="msg err"></span></form>` : ''}
      ${live ? `<details><summary>Отменить сделку</summary><form class="form line" id="canForm"><label>Причина<input name="reason" required minlength="3" maxlength="300"></label><button class="ghost danger" type="submit">Отменить, квартира станет свободной</button><span class="msg err"></span></form></details>` : ''}`);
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
  function offer(a) {
    const me = state.me(), tw = me.config.towers.find((t) => t.id === a.tower);
    const w = window.open('', '_blank');
    if (!w) return toast('Разрешите всплывающие окна для этого сайта');
    const row = (k, v) => `<tr><td>${k}</td><td><b>${esc(v)}</b></td></tr>`;
    w.document.write(`<!doctype html><html lang="ru"><meta charset="utf-8"><title>Предложение: квартира ${esc(a.id)}</title>
      <style>body{font:16px/1.5 system-ui,"Segoe UI",sans-serif;color:#141821;max-width:720px;margin:48px auto;padding:0 24px}h1{font-size:30px;margin:0}p{color:#5b6475}
      .price{font-size:38px;font-weight:700;margin:28px 0 0}table{width:100%;border-collapse:collapse;margin:24px 0}td{padding:11px 0;border-bottom:1px solid #dfe3ea}td+td{text-align:right}
      button{background:#F0B429;border:0;border-radius:10px;padding:12px 20px;font:inherit;font-weight:700;cursor:pointer}@media print{button{display:none}body{margin:0 auto}}</style>
      <h1>${esc(me.name)}</h1><p>${esc(me.config.city || '')}</p><div class="price">${esc(money(a.price))}</div><p>${esc(money(a.price / a.area))} за м²</p>
      <table>${row('Квартира', a.id)}${row('Блок', tw?.name || a.tower)}${row('Этаж', `${a.floor} из ${tw?.floors || '—'}`)}${row('Комнат', a.rooms)}${row('Площадь', `${a.area} м²`)}</table>
      <p>Цена действительна на ${day(today())}. Предложение не является договором.</p><p>Посмотреть в 3D: ${esc(`${me.publicUrl}/?p=${me.slug}`)}</p>
      <button id="go">Печать или PDF</button>`);
    w.document.close();
    w.document.getElementById('go').onclick = () => w.print();
  }

  return { load, create, show, offer, close, openReport: () => ($('rFrom').value ? loadReport() : setPeriod('month')), dealOf: (id) => deals.find((d) => d.apartment_id === id && d.stage !== 'cancelled') };
}
