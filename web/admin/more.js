// Обзор дня, личные ссылки, аналитика, объект (отделка, стройка, загрузка), сотрудники, напоминания.
import { readApartments } from '../shared/table.mjs';

const $ = (id) => document.getElementById(id);
const local = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
const ago = (n) => { const d = new Date(); d.setDate(d.getDate() - n); return local(d); };
const when = (ms) => new Date(ms).toLocaleString('ru-RU', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
const spent = (s) => (s < 60 ? `${s} сек` : `${Math.round(s / 60)} мин`);
const STATUS_RU = { free: 'свободна', reserved: 'бронь', sold: 'продана' };
export const plural = (n, a, b, c) => (n % 10 === 1 && n % 100 !== 11 ? a : n % 10 >= 2 && n % 10 <= 4 && (n % 100 < 12 || n % 100 > 14) ? b : c);

export function setupMore({ api, esc, money, toast, state, sales, go, refresh, formSubmit }) {
  const boss = () => state.me().user.role === 'director';
  const guard = (fn) => async (...a) => { try { await fn(...a); } catch (e) { toast(e.message); } };

  // ---------- сегодня ----------
  async function home() {
    const from = ago(29), to = local(new Date()), month = to.slice(0, 8) + '01';
    const [deals, leads, an, rep] = await Promise.all([api('/deals'), api('/leads'),
      boss() ? api(`/analytics?from=${from}&to=${to}`) : null, boss() ? api(`/report?from=${month}&to=${to}`) : null]);
    const tasks = [
      ...leads.filter((l) => l.status === 'new').map((l) => ({ kind: 'Новая заявка', who: l.name, what: [l.apartment_id && 'квартира ' + l.apartment_id, l.phone].filter(Boolean).join(', '), lead: l.id })),
      ...deals.filter((d) => d.overdue > 0).map((d) => ({ kind: 'Платёж просрочен', bad: 1, who: d.buyer, what: `${d.apartment_id}, ${money(d.overdue)}`, deal: d.id })),
      ...deals.filter((d) => d.expired).map((d) => ({ kind: 'Срок брони вышел', bad: 1, who: d.buyer, what: d.apartment_id, deal: d.id })),
      ...deals.filter((d) => d.stage === 'reserved' && !d.expired && d.reserved_until <= ago(-1)).map((d) => ({ kind: 'Бронь скоро закончится', who: d.buyer, what: d.apartment_id, deal: d.id })),
    ];
    const n = { free: 0, reserved: 0, sold: 0 }; for (const a of state.apts()) n[a.status]++;
    const all = state.apts().length || 1, pc = (x) => (x / all) * 100;
    const h = new Date().getHours(), hi = h < 5 ? 'Доброй ночи' : h < 12 ? 'Доброе утро' : h < 18 ? 'Добрый день' : 'Добрый вечер', name = state.me().user.name;
    $('homeBody').innerHTML = `<div class="hello"><h1>${hi}${name ? ', ' + esc(name.split(' ')[0]) : ''}</h1>
        <p>${tasks.length ? `${tasks.length} ${plural(tasks.length, 'дело ждёт', 'дела ждут', 'дел ждут')} вашего ответа` : 'Срочных дел нет'}</p></div>
      <div class="home">
        <section class="tasks"><h2>Сделать сегодня</h2>${tasks.length ? tasks.slice(0, 8).map((t) => `<button class="task" ${t.deal ? `data-deal="${t.deal}"` : `data-lead="${t.lead}"`}><span class="${t.bad ? 'err' : ''}">${t.kind}</span><b>${esc(t.who)}</b><i>${esc(t.what)}</i></button>`).join('') + (tasks.length > 8 ? `<p class="muted">и ещё ${tasks.length - 8}</p>` : '') : '<div class="empty">Новые заявки, брони и просрочки появятся здесь.</div>'}</section>
        <section class="sold-card"><h2>Дом</h2><div class="big">${Math.round(pc(n.sold))}%<small>продано</small></div>
          <div class="stack" role="img" aria-label="Продано ${n.sold}, в брони ${n.reserved}, свободно ${n.free}"><i class="sold" style="width:${pc(n.sold)}%"></i><i class="reserved" style="width:${pc(n.reserved)}%"></i><i class="free" style="width:${pc(n.free)}%"></i></div>
          <ul class="key"><li><i class="sold"></i>Продано<b>${n.sold}</b></li><li><i class="reserved"></i>В брони<b>${n.reserved}</b></li><li><i class="free"></i>Свободно<b>${n.free}</b></li></ul>
          ${rep ? `<div class="month"><span>Продажи за месяц</span><b>${money(rep.sum)}</b><span>${rep.count} ${plural(rep.count, 'квартира', 'квартиры', 'квартир')}, получено ${money(rep.received)}</span></div>` : ''}</section>
        ${an ? `<section class="wide"><h2>Путь покупателя за 30 дней</h2>${funnel(an)}</section>` : ''}
      </div>`;
  }
  $('homeBody').onclick = (e) => {
    const b = e.target.closest('button.task'); if (!b) return;
    if (b.dataset.deal) sales.show(b.dataset.deal); else go('leads');
  };

  // ---------- аналитика ----------
  function funnel(a) {
    if (!a.opened) return '<div class="empty">Посещений пока нет. Отправьте ссылку на 3D-сайт первым покупателям.</div>';
    const st = [['Открыли сайт', a.opened], ['Посмотрели квартиру', a.viewed], ['Зашли в 3D', a.planned], ['Оставили заявку', a.lead]];
    return `<div class="funnel">${st.map(([t, v]) => `<div><span>${t}</span><b>${v}</b><i><u style="width:${(v / a.opened) * 100}%"></u></i><small>${Math.round((v / a.opened) * 100)}%</small></div>`).join('')}</div>`;
  }
  async function analytics(days = 30) {
    const a = await api(`/analytics?from=${days > 900 ? '2020-01-01' : ago(days - 1)}&to=${local(new Date())}`);
    const lost = a.opened ? [['после входа, не открыв ни одной квартиры', a.opened - a.viewed], ['посмотрев квартиры, но без заявки', a.viewed - a.lead]].sort((x, y) => y[1] - x[1])[0] : null;
    $('anBody').innerHTML = `<div class="card full">${funnel(a)}${lost && lost[1] > 0 ? `<p class="muted">Чаще всего уходят ${lost[0]}: ${lost[1]} из ${a.opened}.</p>` : ''}</div>
      ${a.apartments.length ? `<div class="table-wrap"><table class="leads"><thead><tr><th>Чаще смотрят</th><th>Квартира</th><th>Цена</th><th>Просмотры</th><th>Вход в 3D</th><th>Заявки</th></tr></thead><tbody>${a.apartments.map((x) => `<tr><td><b>${esc(x.id)}</b></td><td>${x.rooms} к., ${x.area} м², ${x.floor} этаж</td><td>${money(x.price)}</td><td>${x.viewed}</td><td>${x.planned}</td><td>${x.lead}</td></tr>`).join('')}</tbody></table></div>` : ''}
      <p class="muted small">Считаем вкладки браузера без имён и телефонов. Один человек с двух устройств считается дважды.</p>`;
  }
  $('anQuick').onclick = guard(async (e) => { const b = e.target.closest('button'); if (!b) return; $('anQuick').querySelectorAll('button').forEach((x) => x.classList.toggle('on', x === b)); await analytics(+b.dataset.d); });

  // ---------- личные ссылки ----------
  let links = [];
  async function loadLinks() {
    links = await api('/links');
    $('linkManager').classList.toggle('hidden', !!state.me().user.name);
    $('linkManager').querySelector('input').required = !state.me().user.name;
    $('linksBody').innerHTML = links.length ? links.map((l) => `<article class="person ${l.active ? '' : 'off'}">
      <header><div><b>${esc(l.name)}</b><span>${esc([l.phone, 'менеджер ' + l.manager].filter(Boolean).join(', '))}</span></div>
        <div class="row">${l.active ? `<button class="ghost" data-copy="${l.id}">Скопировать ссылку</button><button class="link" data-off="${l.id}">Отключить</button>` : '<span class="muted">Ссылка отключена</span>'}</div></header>
      <p class="muted">${l.visits ? `Заходов: ${l.visits}. Последний раз ${when(l.last)}` : 'Ещё не открывал ссылку'}</p>
      ${l.apartments.length ? `<table class="mini">${l.apartments.slice(0, 6).map((a) => `<tr><td><b>${esc(a.id)}</b></td><td>${a.views} ${plural(a.views, 'просмотр', 'просмотра', 'просмотров')}</td><td>${a.seconds ? spent(a.seconds) : ''}</td><td>${a.lead ? '<span class="ok">оставил заявку</span>' : a.plan ? 'заходил в 3D' : ''}</td></tr>`).join('')}</table>` : ''}</article>`).join('')
      : '<div class="empty">Создайте ссылку для покупателя и отправьте ему. Здесь появится, какие квартиры он смотрел и как долго.</div>';
  }
  formSubmit($('linkForm'), async (v) => { const l = await api('/links', { method: 'POST', body: v }); $('linkForm').reset(); await loadLinks(); await copy(l.url); });
  async function copy(url) {
    try { await navigator.clipboard.writeText(url); toast('Ссылка скопирована, отправьте её покупателю'); }
    catch { prompt('Скопируйте ссылку:', url); }
  }
  $('linksBody').onclick = guard(async (e) => {
    const c = e.target.closest('[data-copy]'), o = e.target.closest('[data-off]');
    if (c) await copy(links.find((l) => l.id === +c.dataset.copy).url);
    if (o) { await api(`/links/${o.dataset.off}/off`, { method: 'POST', body: {} }); await loadLinks(); }
  });

  // ---------- объект ----------
  const drawFinishes = (list) => { $('finBody').innerHTML = list.length ? `<table class="mini">${list.map((f) => `<tr><td><b>${esc(f.name)}</b><div class="muted small">${esc(f.note || '')}</div></td><td>+${money(f.per_m2)} за м²</td><td><button class="link" data-id="${f.id}">Убрать</button></td></tr>`).join('')}</table>` : '<p class="muted">Вариантов пока нет, покупатель видит только цену без отделки.</p>'; };
  const drawProgress = (list) => { $('progBody').innerHTML = list.map((p) => `<figure><img src="${p.url}" alt="${esc(p.caption || '')}" loading="lazy"><figcaption>${esc(new Date(p.month + '-15').toLocaleDateString('ru-RU', { month: 'long', year: 'numeric' }))}${p.caption ? '. ' + esc(p.caption) : ''}</figcaption><button class="link" data-id="${p.id}">Удалить</button></figure>`).join(''); };
  async function object() { $('progMonth').value ||= local(new Date()).slice(0, 7); drawFinishes(await api('/finishes')); drawProgress(await api('/progress')); }
  formSubmit($('finForm'), async (v) => { drawFinishes(await api('/finishes', { method: 'POST', body: v })); $('finForm').reset(); toast('Отделка появится на 3D-сайте'); });
  $('finBody').onclick = guard(async (e) => { const b = e.target.closest('[data-id]'); if (b) drawFinishes(await api(`/finishes/${b.dataset.id}/off`, { method: 'POST', body: {} })); });

  // фото уменьшаем в браузере: быстрее грузится и из файла пропадают координаты съёмки
  async function shrink(file) {
    const img = await createImageBitmap(file, { imageOrientation: 'from-image' }), k = Math.min(1, 1920 / Math.max(img.width, img.height));
    const c = document.createElement('canvas'); c.width = Math.round(img.width * k); c.height = Math.round(img.height * k);
    c.getContext('2d').drawImage(img, 0, 0, c.width, c.height); img.close();
    return new Promise((ok, no) => c.toBlob((b) => (b ? ok(b) : no(new Error('Не удалось прочитать фото'))), 'image/jpeg', 0.86));
  }
  formSubmit($('progForm'), async () => {
    const files = [...$('progFiles').files]; let list = null;
    for (const [i, f] of files.entries()) {
      $('progForm').querySelector('.msg').textContent = `Загружаю ${i + 1} из ${files.length}`;
      let blob; try { blob = await shrink(f); } catch { throw new Error(`${f.name}: это фото не открывается. Подойдут JPG, PNG, WebP`); }
      const r = await fetch(`/api/admin/progress?month=${$('progMonth').value}&caption=${encodeURIComponent($('progCaption').value)}`, { method: 'POST', headers: { 'Content-Type': 'image/jpeg' }, body: blob });
      list = await r.json(); if (!r.ok) throw new Error(list.error);
      drawProgress(list);
    }
    $('progFiles').value = ''; $('progCaption').value = ''; toast('Фото появятся на 3D-сайте');
  });
  $('progBody').onclick = guard(async (e) => { const b = e.target.closest('[data-id]'); if (b && confirm('Удалить фото? Вернуть его будет нельзя.')) drawProgress(await api('/progress/' + b.dataset.id, { method: 'DELETE' })); });

  // загрузка таблицы: сначала показываем, что изменится
  let rows = null;
  $('impFile').onchange = async (e) => {
    const f = e.target.files[0]; if (!f) return;
    rows = null; $('impBody').innerHTML = '<p class="muted">Читаю таблицу</p>';
    try {
      const data = await readApartments(await f.arrayBuffer(), f.name);
      const r = await api('/import', { method: 'POST', body: { rows: data, dry: true } });
      rows = data;
      const diff = (s) => ['price', 'area', 'rooms', 'status'].filter((k) => s.before[k] !== s.after[k]).map((k) => (k === 'price' ? `${money(s.before[k])} → ${money(s.after[k])}` : k === 'status' ? `${STATUS_RU[s.before[k]]} → ${STATUS_RU[s.after[k]]}` : `${k === 'area' ? 'площадь' : 'комнат'} ${s.before[k]} → ${s.after[k]}`)).join(', ');
      $('impBody').innerHTML = `<p><b>Изменится квартир: ${r.changed}</b>. Без изменений: ${r.same}. Пропустим: ${r.skipped}.</p>
        ${r.sample.length ? `<table class="mini">${r.sample.map((s) => `<tr><td><b>${esc(s.id)}</b></td><td>${diff(s)}</td></tr>`).join('')}</table>${r.changed > r.sample.length ? `<p class="muted small">Показаны первые ${r.sample.length}</p>` : ''}` : ''}
        ${r.errors.length ? `<details open><summary>Почему пропустим</summary><table class="mini">${r.errors.map((x) => `<tr><td>Строка ${x.line}</td><td>${esc(x.text)}</td></tr>`).join('')}</table></details>` : ''}
        ${r.changed ? `<button class="primary" id="impGo">Обновить ${r.changed} ${plural(r.changed, 'квартиру', 'квартиры', 'квартир')}</button>` : ''}`;
      if ($('impGo')) $('impGo').onclick = guard(async (ev) => { ev.target.disabled = true; const d = await api('/import', { method: 'POST', body: { rows } }); await refresh(); $('impBody').innerHTML = `<p class="ok">Готово, обновлено квартир: ${d.changed}</p>`; });
    } catch (err) { $('impBody').innerHTML = `<p class="err">${esc(err.message)}</p>`; }
    e.target.value = '';
  };
  $('impTemplate').onclick = () => {
    const csv = '\uFEFF' + [['Квартира', 'Комнат', 'Площадь', 'Цена', 'Статус'], ...state.apts().map((a) => [a.id, a.rooms, String(a.area).replace('.', ','), a.price, STATUS_RU[a.status]])].map((r) => r.join(';')).join('\r\n');
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv' })); a.download = `kvartiry-${state.me().slug}.csv`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000);
  };

  // ---------- сотрудники и напоминания ----------
  const drawUsers = (list) => { $('usersBody').innerHTML = list.length ? `<table class="mini">${list.map((u) => `<tr class="${u.active ? '' : 'dim'}"><td><b>${esc(u.name)}</b><div class="muted small">${esc(u.login)}, ${u.role === 'director' ? 'директор' : 'менеджер'}</div></td><td><button class="link" data-pass="${u.id}">Новый пароль</button></td><td><button class="link" data-act="${u.id}" data-on="${u.active}">${u.active ? 'Отключить' : 'Включить'}</button></td></tr>`).join('')}</table>` : '<p class="muted">Сотрудников пока нет, все входят по общему паролю проекта.</p>'; };
  formSubmit($('userForm'), async (v) => { drawUsers(await api('/users', { method: 'POST', body: v })); $('userForm').reset(); toast('Сотрудник добавлен'); });
  $('usersBody').onclick = guard(async (e) => {
    const p = e.target.closest('[data-pass]'), a = e.target.closest('[data-act]');
    if (a) drawUsers(await api('/users/' + a.dataset.act, { method: 'PATCH', body: { active: a.dataset.on !== '1' } }));
    if (p) { const pw = prompt('Новый пароль сотрудника, минимум 8 символов:'); if (pw) { drawUsers(await api('/users/' + p.dataset.pass, { method: 'PATCH', body: { password: pw } })); toast('Пароль изменён, сотруднику нужно войти заново'); } }
  });
  function drawRemind(r) {
    const tg = state.me().telegram;
    $('remBody').innerHTML = `<label class="switch"><input type="checkbox" id="remOn" ${r.enabled ? 'checked' : ''}> Присылать каждый день после 9:00</label>
      ${tg.botConfigured && tg.chatId ? '' : '<p class="muted">Начнут приходить, когда вы подключите Telegram выше.</p>'}
      <details><summary>Что пришло бы сегодня</summary><pre class="preview">${esc(r.text || 'Напоминать не о чем, сообщения не будет.')}</pre></details>`;
    $('remOn').onchange = guard(async (e) => drawRemind(await api('/reminders', { method: 'POST', body: { enabled: e.target.checked } })));
  }
  async function settings() { if (boss()) { drawUsers(await api('/users')); drawRemind(await api('/reminders')); } }

  return { home: guard(home), analytics: guard(() => analytics(+$('anQuick').querySelector('.on').dataset.d)), links: guard(loadLinks), object: guard(object), settings: guard(settings) };
}
