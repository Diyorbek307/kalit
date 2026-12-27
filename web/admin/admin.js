import { setupSales, onSubmit } from './sales.js';
import { setupMore } from './more.js';
import { kindOf, roomsText, topFloor, unitName } from '../shared/apartments.mjs';

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const STATUS_RU = { free: 'Свободна', reserved: 'Бронь', sold: 'Продана' };
const LEAD_RU = { new: 'Новая', in_work: 'В работе', done: 'Сделка', rejected: 'Отказ' };

let me = null;
let apts = [];
let leads = [];
let selected = null;
let leadFilter = 'all';
const money = (v) => (me?.config.currency || '$') + Math.round(v).toLocaleString('ru-RU');

async function api(path, opts = {}) {
  const r = await fetch('/api/admin' + path, {
    method: opts.method || 'GET',
    headers: opts.body ? { 'Content-Type': 'application/json' } : {},
    body: opts.body ? JSON.stringify(opts.body) : undefined,
  });
  const j = await r.json().catch(() => ({}));
  if (r.status === 401 && path !== '/login') { showLogin(); throw new Error('Нужно войти'); }
  if (!r.ok) throw new Error(j.error || r.statusText);
  return j;
}

function toast(text) {
  const el = $('toast');
  el.textContent = text;
  el.classList.remove('hidden');
  clearTimeout(toast.t);
  toast.t = setTimeout(() => el.classList.add('hidden'), 2500);
}

const sales = setupSales({
  api, esc, money, toast,
  state: { me: () => me, apts: () => apts },
  refresh: async () => { apts = await api('/apartments'); renderChess(); await loadLeads(); if (!$('tab-home').classList.contains('hidden')) more.home(); },
});
const more = setupMore({
  api, esc, money, toast, sales, formSubmit: onSubmit, go: (tab) => openTab(tab),
  state: { me: () => me, apts: () => apts },
  refresh: async () => { apts = await api('/apartments'); renderChess(); },
});
const isBoss = () => me?.user.role === 'director';

// ---------- вход ----------
function showLogin() {
  $('app').classList.add('hidden');
  $('drawer').classList.add('hidden');
  sales.close();
  $('login').classList.remove('hidden');
  $('loginProject').value = new URLSearchParams(location.search).get('p') || 'demo';
}
$('loginForm').onsubmit = async (e) => {
  e.preventDefault();
  const fd = new FormData(e.target);
  $('loginErr').textContent = '';
  try {
    await api('/login', { method: 'POST', body: { project: fd.get('project').trim(), login: fd.get('login').trim(), password: fd.get('password') } });
    e.target.password.value = '';
    await start();
  } catch (err) { $('loginErr').textContent = err.message; }
};
$('logout').onclick = async () => { await api('/logout', { method: 'POST' }).catch(() => {}); showLogin(); };

// ---------- вкладки ----------
function openTab(tab) {
  $('tabs').querySelectorAll('button').forEach((x) => { const on = x.dataset.tab === tab; x.classList.toggle('on', on); if (on) { x.setAttribute('aria-current', 'page'); x.scrollIntoView({ block: 'nearest', inline: 'nearest' }); } else x.removeAttribute('aria-current'); });
  document.querySelectorAll('.tab').forEach((t) => t.classList.toggle('hidden', t.id !== 'tab-' + tab));
  $('drawer').classList.add('hidden');
  window.scrollTo(0, 0);
  if (tab === 'leads') loadLeads();
  if (tab === 'sales') sales.load();
  if (tab === 'report') sales.openReport();
  if (tab === 'settings') { if (isBoss()) renderTelegram(); more.settings(); }
  if (['home', 'links', 'analytics', 'object'].includes(tab)) more[tab]();
}
$('tabs').onclick = (e) => { const b = e.target.closest('button'); if (b) openTab(b.dataset.tab); };

// ---------- шахматка ----------
function renderSummary() {
  const c = { free: 0, reserved: 0, sold: 0 };
  let soldSum = 0;
  for (const a of apts) { c[a.status]++; if (a.status === 'sold') soldSum += a.price; }
  $('summary').innerHTML =
    `<div><b style="color:var(--free)">${c.free}</b><span>свободно</span></div>` +
    `<div><b style="color:var(--reserved)">${c.reserved}</b><span>в брони</span></div>` +
    `<div><b style="color:var(--sold)">${c.sold}</b><span>продано</span></div>` +
    `<div><b>${Math.round((c.sold / (apts.length || 1)) * 100)}%</b><span>распродано</span></div>` +
    `<div><b>${money(soldSum)}</b><span>сумма продаж</span></div>`;
}

function renderChess() {
  const wrap = $('towers');
  wrap.innerHTML = '';
  for (const tw of me.config.towers) {
    const list = apts.filter((a) => a.tower === tw.id);
    const perFloor = tw.layout.length;
    const free = list.filter((a) => a.status === 'free').length;
    const box = document.createElement('div');
    box.className = 'tower';
    box.innerHTML = `<h3>${esc(tw.name)}</h3><div class="muted">${topFloor(tw)} этажей · свободно ${free} из ${list.length}</div>`;
    const grid = document.createElement('div');
    grid.className = 'grid';
    grid.style.gridTemplateColumns = `26px repeat(${perFloor}, auto)`;
    for (let f = topFloor(tw); f >= 1; f--) {
      const n = document.createElement('div');
      n.className = 'floor-n';
      n.textContent = f;
      grid.appendChild(n);
      for (let k = 1; k <= perFloor; k++) {
        const a = list.find((x) => x.floor === f && x.num === k);
        const cell = document.createElement('button');
        if (!a) { cell.style.visibility = 'hidden'; grid.appendChild(cell); continue; }
        cell.className = `cell ${a.status}` + (selected?.id === a.id ? ' sel' : '');
        cell.dataset.id = a.id;
        cell.title = `${a.id} — ${STATUS_RU[a.status]}`;
        cell.innerHTML = `<b>${{ shop: 'Маг.', ph: 'ПХ', apt: a.rooms + 'к ·' }[kindOf(a)]} ${a.area}м²</b>${money(a.price)}`;
        cell.onclick = () => openDrawer(a);
        grid.appendChild(cell);
      }
    }
    box.appendChild(grid);
    wrap.appendChild(box);
  }
  renderSummary();
}

let pickStatus = null;
function openDrawer(a) {
  selected = a;
  pickStatus = a.status;
  const tw = me.config.towers.find((t) => t.id === a.tower);
  $('dTitle').textContent = `${unitName(a)} ${a.id}`;
  $('dSub').textContent = `${tw?.name || a.tower} · ${a.floor} этаж · ${kindOf(a) === 'shop' ? 'вход с улицы' : roomsText(a)} · ${a.area} м²`;
  $('dPrice').value = a.price;
  $('dMsg').textContent = '';
  const deal = sales.dealOf(a.id);
  $('dDeal').textContent = deal ? 'Открыть сделку' : 'Оформить бронь или продажу';
  $('dDeal').classList.toggle('hidden', !deal && a.status === 'sold');
  $('dDeal').onclick = () => { $('drawer').classList.add('hidden'); if (deal) sales.show(deal.id); else sales.create({ apartment: a.id }); };
  $('dOffer').classList.toggle('hidden', a.status === 'sold');
  $('dOffer').onclick = () => sales.offer(a);
  updatePick();
  for (const el of [$('dStatus'), $('dSave')]) el.classList.toggle('hidden', !isBoss()); // статус и цену меняет директор, менеджер работает через сделку
  $('dPrice').disabled = !isBoss();
  $('drawer').classList.remove('hidden');
  document.querySelectorAll('.cell.sel').forEach((c) => c.classList.remove('sel'));
  document.querySelector(`.cell[data-id="${a.id}"]`)?.classList.add('sel');
}
function updatePick() {
  $('dStatus').querySelectorAll('button').forEach((b) => b.classList.toggle('on', b.dataset.s === pickStatus));
  const p = +$('dPrice').value;
  $('dPerM2').textContent = p && selected ? `${money(p / selected.area)} за м²` : '';
}
$('dStatus').onclick = (e) => { const b = e.target.closest('button'); if (b) { pickStatus = b.dataset.s; updatePick(); } };
$('dPrice').oninput = updatePick;
$('drawerClose').onclick = () => { $('drawer').classList.add('hidden'); selected = null; document.querySelectorAll('.cell.sel').forEach((c) => c.classList.remove('sel')); };
$('dSave').onclick = async () => {
  if (!selected) return;
  $('dSave').disabled = true;
  try {
    const upd = await api('/apartments/' + selected.id, { method: 'PATCH', body: { status: pickStatus, price: +$('dPrice').value } });
    Object.assign(selected, { status: upd.status, price: upd.price });
    renderChess();
    document.querySelector(`.cell[data-id="${selected.id}"]`)?.classList.add('flash');
    toast(`${selected.id}: ${STATUS_RU[upd.status]}, ${money(upd.price)}. На 3D-сайте обновится в течение 15 сек.`);
  } catch (err) { $('dMsg').textContent = err.message; $('dMsg').style.color = 'var(--sold)'; }
  finally { $('dSave').disabled = false; }
};

// ---------- заявки ----------
async function loadLeads() {
  leads = await api('/leads');
  renderLeads();
}
function renderLeads() {
  const list = leadFilter === 'all' ? leads : leads.filter((l) => l.status === leadFilter);
  $('leadsEmpty').classList.toggle('hidden', list.length > 0);
  $('leadsBody').innerHTML = list.map((l) => {
    const tg = l.tg_sent ? '<span class="ok" title="Отправлено">✓</span>' : l.tg_error ? `<span class="err" title="${esc(l.tg_error)}">!</span>` : '<span class="muted" title="Telegram не подключён">—</span>';
    const opts = Object.entries(LEAD_RU).map(([k, v]) => `<option value="${k}"${k === l.status ? ' selected' : ''}>${v}</option>`).join('');
    return `<tr class="${l.status === 'new' ? 'is-new' : ''}">
      <td>${esc(new Date(l.created_at).toLocaleString('ru-RU', { dateStyle: 'short', timeStyle: 'short' }))}</td>
      <td>${esc(l.apartment_id || '—')}${l.finish ? `<div class="muted small">${esc(l.finish)}</div>` : ''}</td>
      <td>${esc(l.name)}${l.manager ? `<div class="muted small">по ссылке, ${esc(l.manager)}</div>` : ''}</td>
      <td><a href="tel:${esc(l.phone.replace(/[^\d+]/g, ''))}">${esc(l.phone)}</a></td>
      <td>${l.price ? money(l.price) : '—'}</td>
      <td><select data-id="${l.id}">${opts}</select></td>
      <td>${tg}</td>
      <td>${l.status === 'done' || l.status === 'rejected' ? '' : `<button class="ghost" data-deal="${l.id}">Оформить</button>`}</td></tr>`;
  }).join('');
  const n = leads.filter((l) => l.status === 'new').length;
  $('leadsBadge').textContent = n;
  $('leadsBadge').classList.toggle('hidden', !n);
}
$('leadsBody').onclick = (e) => {
  const b = e.target.closest('[data-deal]'); if (!b) return;
  const lead = leads.find((l) => l.id === +b.dataset.deal);
  sales.create({ apartment: lead.apartment_id, lead });
};
$('leadsBody').onchange = async (e) => {
  const s = e.target.closest('select'); if (!s) return;
  try {
    await api('/leads/' + s.dataset.id, { method: 'PATCH', body: { status: s.value } });
    leads.find((l) => l.id === +s.dataset.id).status = s.value;
    renderLeads();
  } catch (err) { toast(err.message); }
};
$('leadFilter').onclick = (e) => {
  const b = e.target.closest('button'); if (!b) return;
  leadFilter = b.dataset.f;
  $('leadFilter').querySelectorAll('button').forEach((x) => x.classList.toggle('on', x === b));
  renderLeads();
};

// ---------- Telegram ----------
function renderTelegram() {
  const t = me.telegram;
  const body = $('tgBody');
  if (!t.botConfigured) {
    body.innerHTML = `<p class="muted">Бот ещё не подключён к серверу. Это делается один раз для всей платформы:</p>
      <ol>
        <li>В Telegram откройте <b>@BotFather</b> → <code>/newbot</code>, придумайте имя.</li>
        <li>Скопируйте токен, который он пришлёт.</li>
        <li>В папке проекта создайте файл <code>.env</code> со строкой <code>TELEGRAM_BOT_TOKEN=ваш_токен</code> (образец — <code>.env.example</code>).</li>
        <li>Перезапустите сервер и обновите эту страницу.</li>
      </ol>`;
    return;
  }
  const bot = t.botUsername ? `<a href="https://t.me/${esc(t.botUsername)}" target="_blank" rel="noopener">@${esc(t.botUsername)}</a>` : 'ваш бот';
  body.innerHTML = `
    ${t.chatId
      ? `<p class="ok">✓ Заявки приходят в: <b>${esc(t.chatTitle || t.chatId)}</b></p>
         <div class="row"><button class="ghost" id="tgTest">Отправить тест</button><button class="ghost" id="tgOff">Отключить</button></div><hr style="border-color:var(--line);margin:16px 0">`
      : '<p class="muted">Куда присылать заявки? Выберите чат менеджера или группу отдела продаж:</p>'}
    <ol>
      <li>Откройте ${bot} и нажмите <b>Start</b> — или добавьте бота в группу отдела продаж и напишите там любое сообщение.</li>
      <li>Нажмите «Найти чаты» и выберите нужный.</li>
    </ol>
    <button class="primary" id="tgFind">Найти чаты</button>
    <div class="chats" id="tgChats"></div>
    <div class="msg" id="tgMsg"></div>`;
  $('tgFind').onclick = findChats;
  $('tgTest')?.addEventListener('click', async () => {
    try { await api('/telegram/test', { method: 'POST', body: {} }); toast('Тестовое сообщение отправлено'); }
    catch (err) { toast(err.message); }
  });
  $('tgOff')?.addEventListener('click', async () => {
    await api('/telegram', { method: 'POST', body: { chatId: null } });
    me.telegram.chatId = null; me.telegram.chatTitle = null; renderTelegram();
  });
}
async function findChats() {
  const box = $('tgChats');
  $('tgMsg').textContent = 'Ищу…';
  try {
    const chats = await api('/telegram/chats');
    $('tgMsg').textContent = chats.length ? '' : 'Чатов не найдено. Нажмите Start у бота (или напишите в группе) и попробуйте снова.';
    box.innerHTML = chats.map((c) => `<div class="chat"><span>${esc(c.title)} <span class="muted small">${c.type === 'private' ? 'личный' : 'группа'}</span></span>
      <button class="ghost" data-id="${esc(c.id)}" data-title="${esc(c.title)}">Выбрать</button></div>`).join('');
    box.onclick = async (e) => {
      const b = e.target.closest('button'); if (!b) return;
      await api('/telegram', { method: 'POST', body: { chatId: b.dataset.id, title: b.dataset.title } });
      me.telegram.chatId = b.dataset.id; me.telegram.chatTitle = b.dataset.title;
      renderTelegram();
      toast('Чат подключён. Нажмите «Отправить тест», чтобы проверить.');
    };
  } catch (err) { $('tgMsg').textContent = err.message; }
}

// ---------- прочее ----------
$('copyUrl').onclick = async () => { await navigator.clipboard.writeText($('shareUrl').value); toast('Ссылка скопирована'); };
$('pwForm').onsubmit = async (e) => {
  e.preventDefault();
  const fd = new FormData(e.target);
  try {
    await api('/password', { method: 'POST', body: { current: fd.get('current'), next: fd.get('next') } });
    e.target.reset();
    $('pwMsg').textContent = 'Пароль изменён'; $('pwMsg').style.color = 'var(--free)';
  } catch (err) { $('pwMsg').textContent = err.message; $('pwMsg').style.color = 'var(--sold)'; }
};

async function start() {
  me = await api('/me');
  apts = await api('/apartments');
  $('login').classList.add('hidden');
  $('app').classList.remove('hidden');
  $('pName').textContent = me.name;
  $('whoami').textContent = me.user.name || 'Директор';
  $('managers').innerHTML = me.managers.map((m) => `<option value="${esc(m)}">`).join('');
  document.querySelectorAll('[data-boss]').forEach((el) => el.classList.toggle('hidden', !isBoss()));
  const url = `${me.publicUrl}/?p=${me.slug}`;
  $('pLink').href = url;
  $('shareUrl').value = url;
  document.title = `${me.name} — Kalit`;
  await sales.load();
  renderChess();
  loadLeads();
  openTab('home');
}

// новые заявки — проверяем раз в 20 секунд
setInterval(async () => {
  if ($('app').classList.contains('hidden')) return;
  try {
    const before = leads.filter((l) => l.status === 'new').length;
    await loadLeads();
    const after = leads.filter((l) => l.status === 'new').length;
    if (after > before) toast('Новая заявка!');
  } catch { /* ignore */ }
}, 20000);

start().catch(() => showLogin());
