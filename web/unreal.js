// Режим «Фотореализм»: видеопоток из Unreal Engine (Pixel Streaming) поверх шоурума.
// Официальный плеер Epic открывается в iframe с нашего домена (/ue/ проксирует сервер),
// поэтому сайт напрямую говорит со стримом через window.pixelStreaming.
//
// Сайт → Unreal (emitUIInteraction). Все поля — строки, чтобы в Blueprint их читала нода «Get Json String Value»:
//   { type: 'statuses', data: 'A-1-1=free;A-1-2=sold;...' }  — перекрасить квартиры
//   { type: 'filter',   data: 'A-1-1;B-4-2;...' }             — какие квартиры подходят под фильтр
//   { type: 'select',   id: 'A-3-2' }                         — подлететь к квартире
//   { type: 'time',     value: '18.5' }                       — время суток (часы)
//   { type: 'slice',    value: '7' }                          — срез по этажам ('99' = без среза)
// Unreal → сайт (Send Pixel Streaming Response, JSON-строка):
//   {"type":"apartmentClicked","id":"A-3-2"}                  — открыть карточку квартиры
//   {"type":"ready"}                                          — сцена загружена

export function createUnrealMode({ host, statusEl, onApartment, onReady, onFail }) {
  let iframe = null, ps = null, queue = [], timer = null, closed = true;

  const setStatus = (text) => { statusEl.textContent = text || ''; statusEl.classList.toggle('hidden', !text); };

  function send(msg) {
    if (ps && typeof ps.emitUIInteraction === 'function') {
      try { ps.emitUIInteraction(msg); } catch (e) { console.warn('Unreal: не отправлено', e); }
    } else queue.push(msg);
  }

  function onResponse(data) {
    let msg = data;
    try { if (typeof data === 'string') msg = JSON.parse(data); } catch { return; }
    if (msg?.type === 'apartmentClicked' && msg.id) onApartment(msg.id);
    if (msg?.type === 'ready') { setStatus(''); onReady?.(); }
  }

  function attach() {
    const w = iframe?.contentWindow;
    ps = w && w.pixelStreaming;
    if (!ps) return false;
    ps.addResponseEventListener('kalit', onResponse);
    // видео пошло — отправляем всё, что накопилось (статусы, время, выбор)
    ps.addEventListener?.('videoInitialized', () => {
      setStatus('');
      const q = queue; queue = [];
      q.forEach(send);
    });
    try {
      // прячем служебные панели плеера Epic — управление у нас свои
      const st = w.document.createElement('style');
      st.textContent = '#uiFeatures, #controls, #connection, #settingsPanel, #statsPanel { display: none !important; }';
      w.document.head.appendChild(st);
    } catch { /* стиль необязателен */ }
    return true;
  }

  function open() {
    closed = false;
    host.classList.remove('hidden');
    setStatus('Подключаемся к Unreal…');
    const params = new URLSearchParams({
      ss: `${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ue/`,
      AutoConnect: 'true', AutoPlayVideo: 'true', StartVideoMuted: 'true', HoveringMouse: 'true', FakeMouseWithTouches: 'true',
    });
    iframe = document.createElement('iframe');
    iframe.className = 'ue-frame';
    iframe.allow = 'autoplay; fullscreen';
    iframe.src = `/ue/player.html?${params}`;
    host.prepend(iframe);
    let tries = 0;
    clearInterval(timer);
    timer = setInterval(() => {
      if (closed) return clearInterval(timer);
      tries++;
      let ok = false;
      try { ok = attach(); } catch { ok = false; }
      if (ok) { clearInterval(timer); setStatus('Загружаем сцену…'); }
      else if (tries > 40) { clearInterval(timer); setStatus(''); onFail?.('Unreal-стрим сейчас недоступен'); }
    }, 500);
  }

  function close() {
    closed = true;
    clearInterval(timer);
    try { ps?.disconnect?.(); } catch { /* ignore */ }
    ps = null; queue = [];
    iframe?.remove(); iframe = null;
    host.classList.add('hidden');
    setStatus('');
  }

  return { open, close, send, get active() { return !closed; } };
}
